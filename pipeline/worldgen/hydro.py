"""Hydrology kernels (Stage 6): water balance, routing with lakes, river networks.

Works on flat arrays of 6*n*n cube cells like worldgen.erosion, and reuses its
padded seam index, priority flood, receivers and stack order.

Water balance (per cell, per month): snow pack with degree-day melt, a soil
bucket (Thornthwaite-Mather style) and a slow groundwater store, driven by the
Stage 5 monthly temperature and precipitation and a Thornthwaite potential
evapotranspiration (day length from the 28 degree tilt).

Routing: discharge accumulates down the D8 tree. In drylands channels lose
water to their beds (transmission losses), so wadis die out. Each closed
depression is a lake: if its inflow exceeds the net evaporation from its full
surface it spills and the river continues; otherwise it is a terminal
(endorheic) lake that shrinks until evaporation balances inflow.
"""
from __future__ import annotations

import numpy as np
from numba import njit

from .erosion import DD, _nb

SEC_MONTH = 365.25 * 86400 / 12


# ---------------------------------------------------------------- climate
def day_length_h(lat_deg, month, tilt_deg=28.0):
    """Mean day length (hours of a 24 h-normalised day) for mid-month."""
    doy = 15 + 30.4 * month
    decl = np.radians(tilt_deg) * np.sin(2 * np.pi * (doy - 80) / 365.25)
    phi = np.radians(np.clip(lat_deg, -89.5, 89.5))
    x = np.clip(-np.tan(phi) * np.tan(decl), -1, 1)
    return 24 * np.arccos(x) / np.pi


def thornthwaite(Tm, lat, tilt):
    """Monthly PET (mm) from 12 monthly temperatures (12, N)."""
    Tp = np.maximum(Tm, 0)
    I = ((Tp / 5.0) ** 1.514).sum(0)
    I = np.maximum(I, 1e-3)
    a = 6.75e-7 * I ** 3 - 7.71e-5 * I ** 2 + 1.792e-2 * I + 0.49239
    pet = np.zeros_like(Tm)
    for m in range(12):
        L = day_length_h(lat, m, tilt)
        T = Tp[m]
        base = 16.0 * (10 * T / I) ** a
        hot = -415.85 + 32.24 * T - 0.43 * T * T
        v = np.where(T > 26.5, hot, base)
        pet[m] = np.where(Tm[m] > 0, v * L / 12.0 * 30.4 / 30.0, 0)
    return pet


@njit(cache=True)
def bucket(P, T, PET, ice, smax, years):
    """Monthly water balance. P, T, PET: (12, N). ice: 0 none, 1 sheet, 2 glacier.
    Returns runoff (12, N) mm/month, AET annual (N), snow max (N)."""
    M, N = P.shape
    R = np.zeros((M, N), np.float32)
    aet = np.zeros(N, np.float32)
    swe_max = np.zeros(N, np.float32)
    for c in range(N):
        s = smax[c] * 0.5
        snow = 0.0
        g = 0.0
        for y in range(years):
            last = y == years - 1
            for m in range(12):
                p = P[m, c]
                t = T[m, c]
                fs = min(1.0, max(0.0, (2.0 - t) / 4.0))     # snow share: all below -2, none above 2
                snow += p * fs
                rain = p * (1 - fs)
                melt = 0.0
                if t > 0:
                    melt = min(snow, 120.0 * t)              # degree-day ~4 mm/K/day
                    snow -= melt
                w = rain + melt
                if ice[c] == 2 and t > 0:
                    w += 60.0 * t                           # glacier ice melt (retreating)
                if ice[c] > 0:
                    q = w + (snow * 0.08 if ice[c] == 1 else 0.0)   # ice sheets: flow + calving
                    if ice[c] == 1:
                        snow *= 0.92
                    if last:
                        R[m, c] = q
                    continue
                s += w
                e = min(PET[m, c], s * min(1.0, s / (0.7 * smax[c] + 1e-6)))
                s -= e
                exc = max(0.0, s - smax[c])
                s -= exc
                # excess: 60% quick runoff, 40% recharges groundwater (released 1/5 per month)
                g += 0.4 * exc
                bf = g * 0.2
                g -= bf
                if last:
                    R[m, c] = 0.6 * exc + bf
                    aet[c] += e
                    if snow > swe_max[c]:
                        swe_max[c] = snow
    return R, aet, swe_max


# ---------------------------------------------------------------- routing
@njit(cache=True)
def route(stack, rec, q_local, loss, lake_out, lake_evap, lake_qin, lake_fixed,
          lake_mean, lake_alpha):
    """Accumulate discharge (m3/s) down the tree.
    q_local: local runoff per cell (m3/s); loss: transmission-loss coefficient
    (lost = loss * sqrt(Q) per cell); lake_out: lake id at each lake's outlet
    cell, else -1; lake_evap: net evaporation from each full lake (m3/s).
    Writes each lake's inflow into lake_qin; lake_fixed >= 0 replaces a lake's
    outflow (big lakes buffer the seasons): the outflow is lake_fixed + alpha * (inflow - lake_mean), a damped seasonal signal. Returns Q."""
    Q = np.zeros(stack.shape[0], np.float64)
    for t in range(stack.shape[0] - 1, -1, -1):
        c = stack[t]
        q = Q[c] + q_local[c]
        if loss[c] > 0 and q > 0:
            q = max(0.0, q - loss[c] * np.sqrt(q))
        k = lake_out[c]
        if k >= 0:
            lake_qin[k] += q
            q = max(0.0, q - lake_evap[k])
            if lake_fixed[k] >= 0:
                q = lake_fixed[k] + lake_alpha[k] * (lake_qin[k] - lake_mean[k])
        if q < 0:
            q = 0.0
        Q[c] = q
        r = rec[c]
        if r != c:
            Q[r] += q
    return Q


@njit(cache=True)
def lost_water(stack, rec, q_local, loss):
    """Water lost from channels to their beds (m3/s per cell): groundwater recharge."""
    Q = np.zeros(stack.shape[0], np.float64)
    L = np.zeros(stack.shape[0], np.float64)
    for t in range(stack.shape[0] - 1, -1, -1):
        c = stack[t]
        q = Q[c] + q_local[c]
        if loss[c] > 0 and q > 0:
            d = min(q, loss[c] * np.sqrt(q))
            L[c] = d
            q -= d
        Q[c] = q
        r = rec[c]
        if r != c:
            Q[r] += q
    return L


@njit(cache=True)
def strahler(stack, rec, ch, thru):
    """Strahler order of channel cells; orders carry on through `thru` cells
    (lakes), so the river leaving a lake continues the rivers that fed it."""
    N = stack.shape[0]
    order = np.zeros(N, np.int8)
    mx = np.zeros(N, np.int8)
    cnt = np.zeros(N, np.int8)
    for t in range(N - 1, -1, -1):
        c = stack[t]
        if not ch[c] and not (thru[c] and mx[c] > 0):
            continue
        if mx[c] == 0:
            o = 1
        elif cnt[c] >= 2:
            o = mx[c] + 1
        else:
            o = mx[c]
        if ch[c]:
            order[c] = o
        r = rec[c]
        if r != c and (ch[r] or thru[r]):
            if o > mx[r]:
                mx[r] = o
                cnt[r] = 1
            elif o == mx[r]:
                cnt[r] += 1
    return order


@njit(cache=True)
def mainstems(stack, rec, ch, Q, dist):
    """River ids: each channel follows its largest-discharge donor upstream
    (Hack's main stem). Also distance from the river's mouth (m)."""
    N = stack.shape[0]
    best = np.full(N, -1, np.int64)
    for c in range(N):
        if not ch[c]:
            continue
        r = rec[c]
        if r != c and ch[r]:
            b = best[r]
            if b < 0 or Q[c] > Q[b]:
                best[r] = c
    rid = np.full(N, -1, np.int64)
    s = np.zeros(N, np.float64)
    nid = 0
    for t in range(N):
        c = stack[t]
        if not ch[c]:
            continue
        r = rec[c]
        if r != c and ch[r]:
            s[c] = s[r] + dist[c]
            if best[r] == c:
                rid[c] = rid[r]
                continue
        rid[c] = nid
        nid += 1
    return rid, s


@njit(cache=True)
def trace_links(stack, rec, ch, ndon):
    """Split the channel network into links (head/junction -> next junction or
    mouth). Returns flat cell list and offsets; a link's last cell is the
    junction (or the sea/lake cell) it ends in."""
    N = stack.shape[0]
    cells = np.empty(N + N // 4 + 16, np.int64)
    offs = [0]
    k = 0
    for t in range(N - 1, -1, -1):
        c = stack[t]
        if not ch[c] or ndon[c] == 1:
            continue
        cells[k] = c
        k += 1
        x = c
        while True:
            r = rec[x]
            if r == x:
                break
            if k >= cells.shape[0]:
                break
            cells[k] = r
            k += 1
            if not ch[r] or ndon[r] != 1:
                break
            x = r
        offs.append(k)
    return cells[:k], np.array(offs, np.int64)


@njit(cache=True)
def count_channel_donors(rec, ch):
    N = rec.shape[0]
    nd = np.zeros(N, np.int32)
    for c in range(N):
        if ch[c]:
            r = rec[c]
            if r != c:
                nd[r] += 1
    return nd


@njit(cache=True)
def neighbour_max(v, pad, n):
    out = v.copy()
    for c in range(v.shape[0]):
        for k in range(8):
            x = v[_nb(pad, c, k, n)]
            if x > out[c]:
                out[c] = x
    return out


@njit(cache=True)
def slope_to_receiver(h, rec, dist):
    s = np.zeros(h.shape[0], np.float32)
    for c in range(h.shape[0]):
        r = rec[c]
        if r != c:
            s[c] = (h[c] - h[r]) / dist[c]
    return s
