"""Continental drainage architecture (Stage 4, before erosion).

Real drainage is organised at the scale of continents: broad, smooth lowlands
tilt gently towards a few great trunk rivers (Amazon, Mississippi, Congo, Ob),
mountain belts shed short steep rivers and are crossed by antecedent rivers in
gorges (Indus, Brahmaputra, Danube's Iron Gates), and dry interiors drain to
closed basins (Caspian, Tarim, Lake Eyre). Erosion on a 6 km grid alone cannot
produce that hierarchy: it routes every bump of the relief noise and the result
is a web of similar-sized streams.

So, before erosion:
1. lowlands lose most of their mid-scale (20-200 km) relief, keep the small-
   scale hills, and get broad swells and sags (cratonic basins and arches);
2. water is routed on a coarse grid (~24 km), with arid depressions kept as
   closed basins, giving continental basins and trunk rivers;
3. each trunk gets a concave stream-power long profile (gentle on plains, steep
   in mountains, never cut more than a little below plateaus and plains), and
   its smoothed course is carved into the fine relief as a valley: a flat
   floodplain that widens with drainage area, gentle bluffs on plains, gorge
   walls in mountains.
Fine-scale erosion then grows the tributaries into these valleys.
"""
from __future__ import annotations

import numpy as np
from numba import njit
from scipy import ndimage as ndi

from . import erosion, hydro, noise, sphere


def _blur(a, sig):
    return np.stack([ndi.gaussian_filter(np.asarray(a[f], np.float32), sig, mode="nearest") for f in range(a.shape[0])])


def cube_edt_nearest(mask, pad=16):
    """Distance (cells) to, and flat index of, the nearest True cell, exact up
    to `pad` cells across face edges."""
    mask = np.asarray(mask, bool)
    n = mask.shape[1]
    c = (np.arange(-pad, n + pad) + 0.5) / n * 2 - 1
    a, b = np.meshgrid(c, c)
    dist = np.empty(mask.shape, np.float32)
    near = np.empty(mask.shape, np.int64)
    for f in range(6):
        xyz = sphere.face_ab_to_xyz(f, a, b)
        ff, aa, bb = sphere.xyz_to_face_ab(xyz)
        ix = np.clip(np.floor((aa + 1) / 2 * n).astype(np.int64), 0, n - 1)
        iy = np.clip(np.floor((bb + 1) / 2 * n).astype(np.int64), 0, n - 1)
        gidx = ff * n * n + iy * n + ix
        gidx[pad:-pad, pad:-pad] = f * n * n + np.arange(n * n).reshape(n, n)
        m = mask.reshape(6, n, n)[ff, iy, ix]
        m[pad:-pad, pad:-pad] = mask[f]
        d, (iy2, ix2) = ndi.distance_transform_edt(~m, return_indices=True)
        dist[f] = d[pad:-pad, pad:-pad]
        near[f] = gidx[iy2, ix2][pad:-pad, pad:-pad]
    return dist, near


@njit(cache=True)
def long_profile(stack, rec, sink, A, dist_m, ks, bound, base):
    """River-bed elevation from the mouth upstream: each step rises by the
    steady-state stream-power slope ks * A^-0.45, but the bed never lies more
    than allowed below the surrounding land (bound). Monotone by construction."""
    N = stack.shape[0]
    z = np.zeros(N)
    for t in range(N):
        c = stack[t]
        r = rec[c]
        if r == c:
            z[c] = base[c] if sink[c] else 0.0
            continue
        step = ks[c] * max(A[c], 1e6) ** -0.45 * dist_m[c]
        z[c] = max(z[r] + step, bound[c], 1.0)
    return z


def _chaikin(P, F, A, it=3):
    for _ in range(it):
        if len(P) < 3:
            break
        q = 0.75 * P[:-1] + 0.25 * P[1:]; r = 0.25 * P[:-1] + 0.75 * P[1:]
        P2 = np.empty((2 * len(P) - 2, 3)); P2[0::2] = q; P2[1::2] = r
        fq = 0.75 * F[:-1] + 0.25 * F[1:]; fr = 0.25 * F[:-1] + 0.75 * F[1:]
        F2 = np.empty(2 * len(F) - 2); F2[0::2] = fq; F2[1::2] = fr
        aq = 0.75 * A[:-1] + 0.25 * A[1:]; ar = 0.25 * A[:-1] + 0.75 * A[1:]
        A2 = np.empty(2 * len(A) - 2); A2[0::2] = aq; A2[1::2] = ar
        P = np.vstack([P[:1], P2, P[-1:]]); F = np.concatenate([F[:1], F2, F[-1:]])
        A = np.concatenate([A[:1], A2, A[-1:]])
        P /= np.linalg.norm(P, axis=1, keepdims=True)
    return P, F, A


def architecture(h, prov, P, T, R_km, seed, log, F=8, smooth_keep=0.3, sag_amp=300.0,
                 carve_A_km2=1e4):
    """h: (6,n,n) Stage 2 relief. Returns the conditioned, trunk-carved relief
    (6,n,n) and a dict of diagnostics."""
    shape = h.shape
    nf = shape[1]
    n = nf // F
    land = h > 0
    cell_km_f = R_km * np.pi / 2 / nf
    # ---------------------------------------------------- 1. lowland conditioning
    mt = np.isin(prov, [4, 5, 6, 7, 10, 11]).astype(np.float32)
    mt = np.clip(_blur(mt, 6) * 1.5, 0, 1)
    plat = np.clip(_blur((prov == 6).astype(np.float32), 6) * 1.5, 0, 1)
    g3 = _blur(np.where(land, h, 0), 3)
    reg = _blur(np.where(land, h, 0), 30)
    perm = noise.make_perm(seed + 404)
    pts = sphere.cube_xyz(nf).reshape(-1, 3).astype(np.float32)
    sag = noise.fbm(pts, 3.0, 3, 2.0, 0.5, 7.0, perm, False).reshape(shape)
    del pts
    dsea = sphere.cube_edt(~land, pad=40) * cell_km_f
    coastw = np.clip(dsea / 300.0, 0, 1)
    low = 1 - mt
    hn = mt * h + low * (reg + smooth_keep * (g3 - reg) + (h - g3)) + low * coastw * sag_amp * sag
    hn = np.where(land, np.maximum(hn, 2.0 + 0.05 * dsea), h)
    del g3, reg, sag, coastw
    log("drainage: lowlands conditioned")

    # ---------------------------------------------------- 2. coarse routing
    blk = lambda a: a.reshape(6, n, F, n, F).sum((2, 4))
    cnt = blk(land.astype(np.float64))
    lc = (cnt > F * F * 0.5).reshape(-1)
    hc = (blk(np.where(land, hn, 0.0)) / np.maximum(cnt, 1)).reshape(-1)
    mt_c = (blk(mt.astype(np.float64)) / (F * F)).reshape(-1)
    pl_c = (blk(plat.astype(np.float64)) / (F * F)).reshape(-1)
    P_c = (blk(P.reshape(shape).astype(np.float64)) / (F * F)).reshape(-1)
    T_c = (blk(T.reshape(shape).astype(np.float64)) / (F * F)).reshape(-1)
    pad = erosion.padded_index(n)
    sea = ~lc
    hc = np.where(lc, hc, -1.0)
    # arid depressions stay closed: their lowest point is a sink
    hf0 = erosion.priority_flood(hc, sea, pad, n, 0.0)
    dep = lc & (hf0 - hc > 1.0)
    lab, nl = sphere.cube_label(dep.reshape(6, n, n))
    lab = lab.reshape(-1) - 1
    sink = np.zeros(hc.size, bool)
    if nl:
        idx = np.nonzero(lab >= 0)[0]
        o = idx[np.lexsort((hc[idx], lab[idx]))]
        first = np.searchsorted(lab[o], np.arange(nl))
        low_cell = o[first]
        depth = np.bincount(lab[idx], weights=(hf0 - hc)[idx], minlength=nl) / np.maximum(np.bincount(lab[idx], minlength=nl), 1)
        Pd = np.bincount(lab[idx], weights=P_c[idx], minlength=nl) / np.maximum(np.bincount(lab[idx], minlength=nl), 1)
        Td = np.bincount(lab[idx], weights=T_c[idx], minlength=nl) / np.maximum(np.bincount(lab[idx], minlength=nl), 1)
        arid = (Pd < 260 + 12 * np.clip(Td, 0, 30)) & ((hf0[low_cell] - hc[low_cell]) > 25)
        sink[low_cell[arid]] = True
        log(f"drainage: {int(arid.sum())} closed arid basins of {nl} coarse depressions")
    rng = np.random.default_rng(seed + 405)
    wn = np.stack([ndi.gaussian_filter(rng.standard_normal((n, n)), 2) for _ in range(6)]).reshape(-1)
    eps = (0.05 * np.exp(0.7 * rng.standard_normal(hc.size) + 1.5 * wn / wn.std())).astype(np.float32)
    stop = sea | sink
    # Scheidegger-style perturbation for routing only: on slopes, random noise of
    # the size of the local drop lets paths meet and merge (dendritic trees)
    # instead of running in parallel straight down every flank
    drop = np.maximum(hc - erosion.nb_min(hc, pad, n), 0)
    hr = np.where(lc, hc + 0.45 * drop * rng.standard_normal(hc.size), hc)
    hcf = erosion.priority_flood_w(hr, stop, pad, n, eps)
    rec, dist = erosion.receivers(hcf, stop, pad, n)
    stack = erosion.stack_order(rec)
    ca = (sphere.cube_cell_area(n, R_km * 1000)[None] * np.ones((6, 1, 1))).reshape(-1)
    A = erosion.accumulate(stack, rec, np.where(lc, ca, 0.0))
    cell_m_c = R_km * 1000 * np.pi / 2 / n
    ks = 6.0 + 150.0 * mt_c
    hc_s = _blur(hc.reshape(6, n, n), 1.0).reshape(-1)
    dmax = 60.0 + 340.0 * pl_c + 4000.0 * np.clip(mt_c - pl_c, 0, 1)
    bound = np.where(lc, hc_s - dmax, 0.0)
    zbed = long_profile(stack, rec, sink, A, dist * cell_m_c, ks, bound, hc)
    mouths = lc & ~sink & (rec != np.arange(hc.size)) & sea[rec]
    basins = np.sort(A[mouths | sink])[::-1] / 1e6
    log(f"drainage: coarse basins > 1 Mkm2: {int((basins > 1e6).sum())}, largest "
        f"{', '.join(f'{b / 1e6:.1f}' for b in basins[:6])} Mkm2")

    # ---------------------------------------------------- 3. carve the trunks
    # trunks on plains; in mountains also the main valleys of smaller rivers
    thr = carve_A_km2 * 1e6 * (1 - 0.85 * np.clip(mt_c / 0.4, 0, 1))
    ch = lc & (A > thr)
    ndon = hydro.count_channel_donors(rec, ch)
    cells, offs = hydro.trace_links(stack, rec, ch, ndon)
    xyz_c = sphere.cube_xyz(n).reshape(-1, 3)
    cl_floor = np.full(6 * nf * nf, np.inf)
    cl_A = np.zeros(6 * nf * nf)
    step_u = 1.5 / R_km                                    # 1.5 km sample spacing
    for i in range(len(offs) - 1):
        cc = cells[offs[i]:offs[i + 1]]
        if len(cc) < 2:
            continue
        Pp, Ff, Aa = _chaikin(xyz_c[cc].astype(np.float64), zbed[cc].astype(np.float64), A[cc].astype(np.float64))
        seg = np.linalg.norm(np.diff(Pp, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(seg)])
        m = max(int(s[-1] / step_u), 2)
        t = np.linspace(0, s[-1], m)
        Q = np.stack([np.interp(t, s, Pp[:, k]) for k in range(3)], 1)
        Q /= np.linalg.norm(Q, axis=1, keepdims=True)
        fz = np.interp(t, s, Ff); fa = np.interp(t, s, Aa)
        f, a, b = sphere.xyz_to_face_ab(Q)
        ix = np.clip(np.floor((a + 1) / 2 * nf).astype(np.int64), 0, nf - 1)
        iy = np.clip(np.floor((b + 1) / 2 * nf).astype(np.int64), 0, nf - 1)
        k = f * nf * nf + iy * nf + ix
        np.minimum.at(cl_floor, k, fz)
        np.maximum.at(cl_A, k, fa)
    line = np.isfinite(cl_floor)
    d_cells, near = cube_edt_nearest(line.reshape(shape), pad=18)
    d_km = d_cells.reshape(-1) * cell_km_f
    near = near.reshape(-1)
    fl = cl_floor[near]; fa = cl_A[near] / 1e6
    mtf = mt.reshape(-1)
    W = np.clip(0.04 * np.sqrt(fa), 0, 60) * (1 - 0.85 * mtf)          # floodplain width (km)
    side = 6.0 + 120.0 * mtf                                            # valley-side slope (m/km)
    # floodplain floor dips gently towards the channel line; valley sides above it
    carve = fl + 0.6 * np.minimum(d_km, W / 2) + np.maximum(d_km - W / 2, 0) * side
    hv = hn.reshape(-1)
    lf = land.reshape(-1)
    out = np.where(lf, np.maximum(np.minimum(hv, carve), 1.0), hv)
    carved = float(((hv - out) > 1).sum()) / lf.sum()
    log(f"drainage: {len(offs) - 1} trunk links carved, {carved:.1%} of land lowered")
    diag = {"coarse_basins_Mkm2": [round(float(b / 1e6), 2) for b in basins[:20]],
            "closed_arid_basins": int(sink.sum()), "trunk_links": int(len(offs) - 1),
            "carved_land_fraction": round(carved, 4)}
    return out.reshape(shape).astype(np.float64), diag
