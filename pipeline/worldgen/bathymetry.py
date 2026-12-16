"""Ocean floor for Stage 2 (PLAN.md §4 P2).

- Seafloor age: distance from each oceanic cell to its own plate's mid-ocean ridge,
  divided by that ridge's half-spreading rate. Plates with no ridge carry old crust.
- Depth from age with the GDH1 plate-cooling curve (Stein & Stein 1992):
  ~2.6 km at the ridge, ~4.2 km at 20 Myr, flattening towards ~5.7 km.
  Thermal subsidence depends on mantle density, expansion and temperature, not on
  gravity, so Earth's curve carries over to the 1.2 g world.
- Ridge axes: rift valleys on slow ridges, smooth axial highs on fast ones.
- Abyssal-hill fabric parallel to the ridge (rougher on slow ridges), buried as
  sediment accumulates. Fracture zones where the age jumps across old transforms.
- Sediment: pelagic (grows with age) plus terrigenous aprons off passive margins.
  Loading raises the floor and builds continental rises.
- Continental margins by type: wide shelves on passive margins, narrow on active
  ones, deep troughed shelves where ice sheets reached the shelf edge. Shelf
  break, slope, then rise. Submerged continental crust forms plateaus.
- A few oceanic plateaus (large igneous provinces).
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from . import noise, sphere


def depth_from_age(age):
    """GDH1: metres below sea level (positive) from crust age in Myr."""
    a = np.maximum(age, 0)
    return np.where(a < 20, 2600 + 365 * np.sqrt(a), 5651 - 2473 * np.exp(-0.0278 * a))


def seafloor_age(pts, p1, btype, gap_km, conv, oceanic, R, rng):
    """Returns (age Myr, half-rate of the nearest ridge mm/yr, distance to it km)."""
    N = len(pts)
    age = np.full(N, np.nan, np.float32)
    vhalf = np.full(N, 25.0, np.float32)
    dist = np.full(N, 3000.0, np.float32)
    ridge = (btype == 2) & oceanic & (gap_km < 25)
    # global ridge network, for plates that have lost their own ridge (subducted,
    # like the Pacific's Farallon remnant): their crust is older than anything a
    # ridge on the far side of their boundary produced, growing with distance
    rall = np.flatnonzero(ridge)
    if len(rall) > 120000:
        rall = rall[:: len(rall) // 120000 + 1]
    gtree = cKDTree(pts[rall].astype(np.float64)) if len(rall) else None
    for k in np.unique(p1[oceanic]):
        ok = np.flatnonzero(oceanic & (p1 == k))
        rk = np.flatnonzero(ridge & (p1 == k))
        if len(rk) < 30:          # no ridge of its own: old ocean floor
            if gtree is None:
                age[ok] = 120.0
                continue
            d, _ = gtree.query(pts[ok].astype(np.float64), workers=-1)
            d_km = 2 * np.arcsin(np.clip(d / 2, 0, 1)) * R
            v = rng.uniform(16, 30)
            age[ok] = rng.uniform(25, 50) + d_km / v
            dist[ok] = d_km
            continue
        if len(rk) > 60000:
            rk = rk[:: len(rk) // 60000 + 1]
        tree = cKDTree(pts[rk].astype(np.float64))
        d, j = tree.query(pts[ok].astype(np.float64), workers=-1)
        d_km = 2 * np.arcsin(np.clip(d / 2, 0, 1)) * R
        v = np.clip(-conv[rk][j] / 2.0, 9.0, 90.0)          # half rate, km/Myr
        age[ok] = d_km / v
        vhalf[ok] = v
        dist[ok] = d_km
    return np.minimum(np.nan_to_num(age, nan=150.0), 185.0), vhalf, dist


def ocean_floor(pts, w1, perm, shape, R, n, age, vhalf, ridge_km, oceanic, d_land_km, crust_here,
                cont, active, lat_deg, ice_shelf, rng, log=print, land_big=None, bnd_km=None):
    """Sea-floor elevation (m, negative) everywhere; callers use it where there is sea."""
    blur = lambda a, s: np.stack([ndi.gaussian_filter(a.reshape(shape)[i], s, mode="nearest")
                                  for i in range(6)]).reshape(-1)
    km_cell = R * np.pi / 2 / n

    # ---- thermal subsidence of oceanic crust
    z_age = -depth_from_age(age).astype(np.float32)
    if bnd_km is not None:
        # transforms and trenches juxtapose crust of different ages, but flexure and
        # sediment soften the step: blend towards the smoothed depth near boundaries
        sm = blur(z_age, 60.0 / km_cell)
        wb = np.exp(-(bnd_km / 90.0) ** 2) * (ridge_km > 40)
        z_age = z_age * (1 - wb) + sm * wb
    slow = np.clip((22.0 - vhalf) / 14.0, 0, 1)                  # slow-spreading: rugged, rift valley
    axis = np.exp(-(ridge_km / 14.0) ** 2)
    z_age += axis * (-900.0 * slow + 250.0 * (1 - slow))
    # flanks: block-faulted, rougher on slow ridges
    z_age += (1 - 0.5 * np.clip(age / 40, 0, 1)) * 260 * slow * noise.fbm(w1, 120.0, 3, 2.0, 0.5, 401.0, perm, True)

    # ---- abyssal-hill fabric: lineations parallel to the ridge (iso-age lines)
    phase = 9.0 * noise.fbm(pts, 30.0, 4, 2.0, 0.55, 403.0, perm, False)
    brk = np.clip(0.55 + noise.fbm(pts, 60.0, 3, 2.0, 0.5, 407.0, perm, False) * 1.6, 0, 1)
    fabric = np.cos(2 * np.pi * ridge_km / 19.0 + phase) * brk
    amp_f = 45 + 130 * slow

    # ---- sediment (m): pelagic rain grows with age; terrigenous aprons off passive margins
    passive = 1 - active
    # big landmasses shed big sediment aprons; small volcanic islands shed almost none
    big = np.ones(len(pts), np.float32) if land_big is None else np.clip(land_big * 3.0, 0, 1)
    sed = 80 + 2.8 * age + 2400 * np.exp(-d_land_km / 220.0) * (0.35 + 0.65 * passive) * big
    sed *= 0.7 + 0.6 * np.clip(noise.fbm(w1, 4.0, 3, 2.0, 0.5, 409.0, perm, False) + 0.5, 0, 1)
    bury = np.exp(-sed / 550.0)
    z_ocean = z_age + 0.55 * sed + amp_f * fabric * bury
    log("ocean: age, fabric, sediment")

    # ---- fracture zones: troughs where the age jumps across old transform offsets
    a6 = age.reshape(shape)
    jump = np.stack([ndi.maximum_filter(a6[i], 3) - ndi.minimum_filter(a6[i], 3) for i in range(6)]).reshape(-1)
    fz = np.clip((jump - 2.5) / 6.0, 0, 1) * oceanic * (ridge_km > 30)
    if bnd_km is not None:             # age steps at plate boundaries are not fracture zones
        fz = fz * np.clip((bnd_km - 40) / 60.0, 0, 1)
    z_ocean -= 450 * blur(fz.astype(np.float32), 1.0) * bury ** 0.5

    # ---- oceanic plateaus (large igneous provinces)
    z_lip = np.full(len(pts), -1e4, np.float32)
    cands = np.flatnonzero(oceanic & (age > 30) & (d_land_km > 700))
    centres = []
    for _ in range(400):
        if len(centres) == 5 or len(cands) == 0:
            break
        c = pts[cands[rng.integers(len(cands))]]
        if all(np.dot(c, o) < np.cos(np.radians(25)) for o, _ in centres):
            centres.append((c, rng.uniform(350, 900)))
    for c, r0 in centres:
        dd = np.arccos(np.clip(pts @ c, -1, 1)) * R
        m = dd < r0 * 3
        # elongated, lobate outline (Ontong Java, Kerguelen are far from round)
        ax = rng.normal(size=3); ax -= np.dot(ax, c) * c; ax /= np.linalg.norm(ax)
        along = (pts[m] @ ax) * R
        across = np.sqrt(np.maximum(dd[m] ** 2 - along ** 2, 0))
        el = rng.uniform(1.6, 2.6)
        dn = np.sqrt((along / el) ** 2 + across ** 2) / (r0 / np.sqrt(el))
        dn = dn * (1 + 0.45 * noise.fbm(w1[m], 4.0, 4, 2.0, 0.55, 411.0 + r0, perm, False))
        top = -2000 + 450 * noise.fbm(w1[m], 7.0, 3, 2.0, 0.5, 413.0 + r0, perm, False)
        s_ = np.clip((dn - 0.55) / 0.6, 0, 1)
        z_lip[m] = np.maximum(z_lip[m], top - 3200 * s_ * s_ * (3 - 2 * s_))
    z_ocean = np.maximum(z_ocean, z_lip)
    log(f"ocean: fracture zones, {len(centres)} oceanic plateaus")

    # ---- continental margins: shelf, shelf break, slope, (rise comes from sediment)
    wn = noise.fbm(w1, 5.0, 3, 2.0, 0.5, 421.0, perm, False)
    width = (70 + 170 * np.clip(wn + 0.5, 0, 1.2)) * (1 - 0.8 * active)      # km
    width = width * (0.1 + 0.9 * big)                  # volcanic islands: narrow insular shelves
    polar = np.clip((np.abs(lat_deg) - 52) / 10, 0, 1) * np.maximum(ice_shelf, 0.4)
    brk_d = (130 + 70 * np.clip(wn + 0.5, 0, 1)) * (1 + 2.0 * polar)          # shelf-break depth
    trough = polar * np.clip(noise.fbm(w1, 40.0, 4, 2.0, 0.5, 423.0, perm, True) - 0.55, 0, 1) * 900
    x = d_land_km / np.maximum(width, 5)
    z_shelf = -(5 + (brk_d - 5) * np.clip(x, 0, 1) ** 1.3) - trough * np.clip(x * 1.5, 0, 1)
    slope_w = 35 + 30 * np.clip(wn + 0.5, 0, 1)                                # km
    s = np.clip((d_land_km - width) / slope_w, 0, 1)
    foot = 2800 + 600 * active
    z_margin = np.where(x <= 1, z_shelf, -brk_d - (foot - brk_d) * (s * s * (3 - 2 * s))
                        - 4000 * np.clip((d_land_km - width - slope_w) / 250, 0, None))
    # submerged continental crust well away from land: continental plateaus/banks
    z_cc = np.where(crust_here, -500 - 1500 * np.clip((-cont - 0.04) / 0.18, 0, 1), -1e4)
    z = np.maximum(np.maximum(z_ocean, z_margin), z_cc).astype(np.float32)
    log("margins: shelves, slopes, rises")
    stats = {"oceanic_plateaus": len(centres)}
    return z, sed.astype(np.float32), stats
