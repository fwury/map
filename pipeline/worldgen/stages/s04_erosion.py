"""Stage 4: erosion, glacial sculpting and coasts (PLAN.md section 4, P4).

* Fluvial: implicit stream-power erosion on the T1 cube grid (worldgen.erosion),
  depressions filled as sediment-floored plains, runoff from the Stage 3
  precipitation, erodibility by geologic province (soft platform sediments go
  fastest, shields slowest), hillslope diffusion between valleys.
* Glacial: inside the LGM ice footprint valleys are deepened and widened
  (ice erodes with a larger exponent of its discharge), and where glacial
  troughs reach the sea they are overdeepened below sea level: fjords.
  Terminal moraines are left along the LGM ice-sheet margin.
* Coasts: every coastal cell is classified (fjord, skerry, ria, cliffed,
  delta, estuary, barrier/lagoon, tidal flat, mangrove, coral reef, volcanic,
  dune coast, ice coast, plain coast) from tectonic setting, glacial history,
  relief, shelf width, sediment supply (river discharge), wave exposure and
  climate.
* Landforms: dune seas, karst and badlands flagged where their conditions hold.
"""
from __future__ import annotations

import json
import time

import numpy as np
from scipy import ndimage as ndi

from .. import drainage, erosion, noise, sphere
from ..planet import BUILD, load_planet

S1 = BUILD / "stages" / "s01"
S2 = BUILD / "stages" / "s02"
S3 = BUILD / "stages" / "s03"
OUT = BUILD / "stages" / "s04"

COAST_TYPES = ["none", "Fjord", "Skerry / strandflat", "Ria", "Cliffed", "Delta", "Estuary",
               "Barrier island & lagoon", "Tidal flat", "Mangrove", "Coral reef", "Volcanic",
               "Dune coast", "Ice coast", "Plain / beach"]
COAST_COLORS = [(0, 0, 0), (40, 70, 200), (110, 150, 230), (60, 170, 170), (150, 60, 40), (120, 80, 30),
                (180, 130, 60), (240, 210, 120), (150, 140, 120), (30, 120, 60), (250, 110, 160),
                (60, 30, 40), (245, 180, 60), (230, 240, 255), (200, 190, 160)]
LANDFORMS = ["none", "Dune sea (erg)", "Karst", "Badlands", "Glacial scour", "Moraine belt"]

# erodibility (relative) by Stage 2 province
ERODIBILITY = {0: 1.0, 1: 1.0, 2: 1.0, 3: 1.0, 4: 0.9, 5: 1.0, 6: 0.8, 7: 1.0,
               8: 0.45, 9: 1.25, 10: 0.8, 11: 0.75}


def run(n: int = 2048, iters: int = 26) -> dict:
    t0 = time.time()
    planet = load_planet()
    R = planet.radius_km
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    perm = noise.make_perm(planet.seed + 4)

    elev0 = np.load(S2 / "elevation.npy")
    shape = elev0.shape
    n = shape[1]
    prov = np.load(S2 / "province.npy").reshape(-1)
    P = np.load(S3 / "precip.npy").reshape(-1)
    t_ann = np.load(S3 / "temperature.npy").reshape(-1)
    lgm = np.load(S3 / "lgm_ice.npy").reshape(-1)
    lgm_h = np.load(S3 / "lgm_ice_thick.npy").astype(np.float32).reshape(-1)
    ice = np.load(S3 / "ice.npy").reshape(-1)
    xyz = sphere.cube_xyz(n).astype(np.float32)
    pts = xyz.reshape(-1, 3)
    lat, lon = sphere.cube_latlon(n)
    lat = lat.reshape(-1)
    pad = erosion.padded_index(n)
    dx_m = R * 1000 * np.pi / 2 / n
    cell_m2 = (sphere.cube_cell_area(n, R * 1000)[None] * np.ones((6, 1, 1))).reshape(-1)
    log("loaded")

    h = elev0.reshape(-1).astype(np.float64)
    sea = h <= 0
    land = ~sea
    # continental drainage architecture: smooth lowlands, trunk rivers, gorges
    h6, drain_diag = drainage.architecture(elev0.astype(np.float64), prov.reshape(shape), P, t_ann,
                                           R, planet.seed, log)
    h = h6.reshape(-1)
    del h6
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "elevation_pre.npy", h.astype(np.float32).reshape(shape))
    # runoff-weighted cell contribution (m2); dry land contributes little
    runoff = np.clip((P - 0.45 * np.clip(t_ann, 0, 30) * 20 - 150) / 1000.0, 0.03, 3.0)
    w = cell_m2 * runoff
    rough = noise.fbm(pts, 30.0, 4, 2.0, 0.5, 901.0, perm, False)
    kprov = np.vectorize(ERODIBILITY.get)(prov).astype(np.float64)
    glac = (lgm == 1) | (lgm == 2)
    Kdt = 0.03 * kprov * (1 + 0.35 * rough)
    Kdt = np.where(glac, Kdt * 1.8, Kdt)            # ice erodes faster than rivers
    kd = np.where(land, 0.015, 0.0)
    floor = np.where(land, 1.0, -1e9)

    # random flat-fill steps: rivers crossing filled flats take wandering,
    # branching first-passage paths instead of ruler-straight parallel lines
    rng_f = np.random.default_rng(planet.seed + 44)
    wn_ = np.stack([ndi.gaussian_filter(rng_f.standard_normal((n, n)), 3) for _ in range(6)]).reshape(-1)
    eps_f = np.exp(rng_f.standard_normal(N_ := h.size) + 2.5 * wn_ / wn_.std())
    # capped: the lognormal tail reaches tens of km, and chains of such steps across a
    # filled flat built needle spikes (716 km at one cube corner)
    eps_f = np.minimum(0.02 * eps_f / np.median(eps_f), 2.0).astype(np.float32)
    del wn_, N_
    A = None
    A_crit = 3.0 * float(np.median(cell_m2)) * 0.6       # channels start at ~3 wet cells
    for it in range(iters):
        if it % 8 == 0:
            hf = erosion.priority_flood_w(h, sea, pad, n, eps_f)
            filled = (hf - h) > 0.5
            h = np.where(land, hf, h)
            log(f"iter {it}: filled {filled.sum()} cells")
        rec, dist = erosion.receivers_rand(h, sea, pad, n, 0.9, 4041)
        stack = erosion.stack_order(rec)
        A = erosion.accumulate(stack, rec, w)
        h = erosion.spl_implicit(h, stack, rec, dist * dx_m, A, Kdt, 0.55, floor, A_crit)
        h = erosion.diffuse(h, land, pad, n, kd)
    log(f"fluvial erosion: {iters} iterations")
    hf = erosion.priority_flood_w(h, sea, pad, n, eps_f)
    h = np.where(land, hf, h)
    rec, dist = erosion.receivers_rand(h, sea, pad, n, 0.9, 4041)
    stack = erosion.stack_order(rec)
    A = erosion.accumulate(stack, rec, w)
    Q = A.copy()                                   # runoff-weighted discharge proxy (m2)
    A_geo = erosion.accumulate(stack, rec, cell_m2)

    # ------------------------------------------------------------- glacial
    # U-shaped troughs: ice fills the valley, so the floor widens towards the mean
    # of its neighbours' minimum; strongest in thick ice and big valleys.
    valley = np.clip((np.log10(np.maximum(A_geo, 1)) - 9.3) / 1.2, 0, 1)
    gw = glac * valley * np.clip(np.maximum(lgm_h, 300) / 1500.0, 0, 1)
    hmin = erosion.nb_min(h, pad, n)
    h = np.where(land, h - 0.35 * gw * (h - hmin), h)
    # fjords: glacial troughs overdeepened below sea level where they reach the coast
    km_cell = dx_m / 1000
    d_sea = sphere.cube_edt(sea.reshape(shape), pad=40).reshape(-1) * km_cell
    hi_relief = ndi.maximum_filter(np.maximum(h, 0).reshape(shape), size=(1, 9, 9)).reshape(-1)
    fj = (glac & land & (d_sea < 140) & (A_geo > 2.5e9) & (hi_relief > 700)
          & (np.abs(lat) > 38))
    depth = (250 + 500 * np.clip((np.log10(A_geo) - 9.4) / 1.5, 0, 1)) * np.clip(1 - d_sea / 140, 0, 1)
    fj = fj & (depth > 40)
    h = np.where(fj, np.minimum(h, -depth * (0.6 + 0.4 * (rough + 0.5))), h)
    # keep only fjord cells connected to the sea (inland overdeepenings refill)
    lab, _ = ndi.label((h <= 0).reshape(shape))
    lab = lab.reshape(-1)
    ok = np.unique(lab[sea])
    h = np.where(fj & ~np.isin(lab, ok), 2.0, h)
    n_fjord = int((fj & (h <= 0)).sum())
    # terminal moraines along the LGM ice-sheet margin
    sheet = (lgm == 1).reshape(shape)
    ring = (ndi.binary_dilation(sheet, np.ones((1, 5, 5))) & ~sheet).reshape(-1) & land & (ice == 0)
    h = np.where(ring, h + 35 + 30 * noise.fbm(pts, 120.0, 3, 2.0, 0.5, 911.0, perm, False), h)
    log(f"glacial: troughs, {n_fjord} fjord cells, moraines")

    # ------------------------------------------------------------- coasts
    land = h > 0
    land6 = land.reshape(shape)
    coastal = (land6 & ndi.binary_dilation(~land6, np.ones((1, 3, 3)))).reshape(-1)
    # shelf width: distance offshore to 200 m depth, sampled back on the coast
    deep = (h < -200).reshape(shape)
    shelf_w = sphere.cube_edt(deep, pad=40).reshape(-1) * km_cell
    relief_c = ndi.maximum_filter(np.maximum(h, 0).reshape(shape), size=(1, 7, 7)).reshape(-1)
    slope_c = np.abs(h - erosion.nb_min(np.where(land, h, 0), pad, n)) / dx_m
    Tsea = t_ann
    exposure = np.clip(ndi.uniform_filter((~land6).astype(np.float32), size=(1, 41, 41)).reshape(-1) * 1.6 - 0.2, 0, 1)
    p_prov = prov
    big_river = Q > 4e10
    mid_river = Q > 6e9
    coast = np.zeros(h.shape[0], np.uint8)
    c = coastal
    warm = Tsea > 21
    dry = P < 300
    is_volc = (p_prov == 10) | (p_prov == 4)
    active = (p_prov == 5) | (p_prov == 4) | (relief_c > 1500)
    glaciated_c = glac
    coast[c] = 14                                                       # plain / beach
    coast[c & (shelf_w > 110) & (relief_c < 110) & ~dry & (rough < -0.1)] = 8   # tidal flat (very wide shelves, macrotidal)
    # barrier islands need a wide, sandy shelf and a low coastal plain, and come
    # in chains broken by inlets and headlands (patchy noise)
    coast[c & (shelf_w > 40) & (relief_c < 180) & (exposure > 0.5) & (rough > 0.05)] = 7   # barrier & lagoon
    coast[c & dry & (relief_c < 400)] = 12                              # dune coast
    # rocky / cliffed: steep hilly coasts anywhere, and active margins
    coast[c & (((relief_c > 450) & (rough > -0.2)) | (active & (relief_c > 200)) | (slope_c > 0.02))] = 4   # cliffed
    coast[c & (relief_c > 350) & ~glaciated_c & (shelf_w > 15) & (P > 500) & (slope_c < 0.03)
          & (rough > -0.15)] = 3                                        # ria
    coast[c & is_volc] = 11
    coast[c & warm & (relief_c < 300) & (P > 1000) & (exposure < 0.5)] = 9                 # mangrove
    coast[c & warm & (Tsea > 23) & (shelf_w < 60) & ~mid_river & ((p_prov == 10) | (exposure > 0.6))] = 10  # reef
    coast[c & mid_river & ~big_river] = 6                               # estuary
    coast[c & big_river & (relief_c < 600)] = 5                         # delta
    coast[c & glaciated_c & (relief_c < 500)] = 2                       # skerry / strandflat
    fj6 = ndi.binary_dilation((fj & (h <= 0)).reshape(shape), np.ones((1, 5, 5))).reshape(-1)
    coast[c & glaciated_c & (fj6 | (relief_c > 500))] = 1               # fjord
    coast[c & ((ice == 1) | (ice == 2))] = 13
    counts = {COAST_TYPES[k]: int((coast == k).sum()) for k in range(1, len(COAST_TYPES))}
    log("coasts classified")

    # ------------------------------------------------------------- landforms
    lf = np.zeros(h.shape[0], np.uint8)
    erg_n = noise.fbm(pts, 6.0, 3, 2.0, 0.5, 921.0, perm, False)
    lf[land & (P < 120) & (relief_c < 900) & (t_ann > 8) & (erg_n > -0.05)] = 1
    karst_n = noise.fbm(pts, 9.0, 4, 2.0, 0.5, 923.0, perm, False)
    lf[land & (p_prov == 9) & (P > 900) & (karst_n > 0.28) & (relief_c < 2500)] = 2
    bad_n = noise.fbm(pts, 14.0, 3, 2.0, 0.5, 925.0, perm, False)
    lf[land & (P > 200) & (P < 450) & (p_prov == 9) & (relief_c > 300) & (bad_n > 0.3)] = 3
    lf[land & (lgm == 1) & (ice == 0) & (relief_c < 900) & ((p_prov == 8) | (p_prov == 11) | (p_prov == 9))] = 4
    lf[ring] = 5

    # ------------------------------------------------------------- save
    h = h.astype(np.float32)
    dh = h - elev0.reshape(-1)
    t_new = t_ann - planet.lapse_rate_K_per_km * (np.maximum(h, 0) - np.maximum(elev0.reshape(-1), 0)) / 1000.0
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "elevation.npy", h.reshape(shape))
    np.save(OUT / "temperature.npy", t_new.astype(np.float32).reshape(shape))
    np.save(OUT / "coast.npy", coast.reshape(shape))
    np.save(OUT / "landform.npy", lf.reshape(shape))
    np.save(OUT / "discharge.npy", np.log10(np.maximum(Q, 1)).astype(np.float16).reshape(shape))
    np.save(OUT / "drainage_area.npy", np.log10(np.maximum(A_geo, 1)).astype(np.float16).reshape(shape))
    landA = cell_m2[land].sum()
    st = {
        "stage": "s04_erosion", "iterations": iters,
        "mean_erosion_land_m": round(float(-(dh * cell_m2)[land].sum() / landA), 1),
        "max_erosion_m": int(-dh.min()), "max_elevation_m": int(h.max()),
        "land_mean_m": int((h * cell_m2)[land].sum() / landA),
        "fjord_cells": n_fjord,
        "drainage": drain_diag,
        "coast_cells": counts,
        "landform_cells": {LANDFORMS[k]: int((lf == k).sum()) for k in range(1, len(LANDFORMS))},
        "largest_basins_Mkm2": sorted([round(float(a / 1e12), 2) for a in A_geo[sea & (A_geo > 3e11)]], reverse=True)[:10],
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "stats.json").write_text(json.dumps(st, indent=2))
    log("saved")
    return st
