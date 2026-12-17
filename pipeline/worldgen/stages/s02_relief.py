"""Stage 2 — elevation and bathymetry (pre-erosion relief).

Inputs : build/stages/s01 structural fields (plates, boundaries, crust, land field,
         author masks), world/landmass/intents.yaml (lake intents)
Outputs: build/stages/s02/*.npy CubeFields (elevation, provinces, seafloor age,
         sediment, provisional ice and temperature, lake districts) + stats.json

Method (PLAN.md §4 P2):
- Land: uplift envelopes from boundary type and convergence rate (collision belts
  with plateaus behind them and foreland basins in front, Andean cordilleras,
  island arcs, rift shoulders and grabens), old orogens worn down, low shields
  with broad intracratonic basins. A fold-and-thrust ridge texture gives belts many
  parallel crests. Stratovolcano chains on volcanic arcs.
- Ocean: seafloor age and depth from the plate-cooling curve, ridge axes,
  abyssal-hill fabric, fracture zones, sediment and continental rises, margins
  by type, oceanic plateaus, trenches with outer rises, hotspot chains with atolls
  and guyots, seamounts (worldgen/bathymetry.py, worldgen/volcanic.py).
- Heights capped for 1.2 g (mountains ~1/g as high as Earth's at the same stress).
The relief is structural; erosion (Stage 4) carves valleys, fjords and coasts.
"""
from __future__ import annotations

import json
import time

import numpy as np
import yaml
from scipy import ndimage as ndi

from .. import bathymetry, noise, sphere
from ..planet import BUILD, WORLD, load_planet
from .s01_tectonics import PROVINCES

S1 = BUILD / "stages" / "s01"
OUT = BUILD / "stages" / "s02"


def hypsometry(elev, area):
    """Earth-comparable summary of the height distribution."""
    land = elev > 0
    a = area / area.sum()
    al = a[land]; el = elev[land]
    ao = a[~land]; eo = elev[~land]
    o = np.argsort(el); c = np.cumsum(al[o]) / al.sum()
    return {
        "land_mean_m": round(float((el * al).sum() / al.sum())),
        "land_median_m": round(float(el[o][np.searchsorted(c, 0.5)])),
        "land_above_1000m": round(float(al[el > 1000].sum() / al.sum()), 3),
        "land_above_2000m": round(float(al[el > 2000].sum() / al.sum()), 3),
        "land_above_4000m": round(float(al[el > 4000].sum() / al.sum()), 3),
        "ocean_mean_depth_m": round(float(-(eo * ao).sum() / ao.sum())),
        "ocean_shelf_0_200m": round(float(ao[eo > -200].sum() / ao.sum()), 3),
        "ocean_deeper_6000m": round(float(ao[eo < -6000].sum() / ao.sum()), 3),
        "max_m": int(elev.max()), "min_m": int(elev.min()),
    }


EARTH_HYPSOMETRY = {"land_mean_m": 840, "land_median_m": 440, "land_above_1000m": 0.28,
                    "land_above_2000m": 0.11, "land_above_4000m": 0.022, "ocean_mean_depth_m": 3700,
                    "ocean_shelf_0_200m": 0.075, "ocean_deeper_6000m": 0.015}


def run(n: int = 2048) -> dict:
    t0 = time.time()
    planet = load_planet()
    seed = planet.seed
    perm = noise.make_perm(seed)
    R = planet.radius_km
    log = lambda m: print(f"    [{time.time()-t0:6.1f}s] {m}", flush=True)

    xyz = sphere.cube_xyz(n).astype(np.float32)
    shape = xyz.shape[:3]
    pts = xyz.reshape(-1, 3)
    N = len(pts)
    area = np.broadcast_to(sphere.cube_cell_area(n)[None], shape).reshape(-1).astype(np.float64)
    lat_deg = np.degrees(np.arcsin(np.clip(pts[:, 2], -1, 1)))

    st = np.load(S1 / "struct.npz")
    seeds, omega, buoyancy = st["seeds"], st["omega"], st["buoyancy"]
    ld = lambda nm: np.load(S1 / f"{nm}.npy").reshape(-1)
    p1 = ld("p1").astype(np.int32); p2 = ld("p2").astype(np.int32)
    gap = ld("gap"); conv = ld("conv"); btype = ld("btype")
    cont = ld("cont"); crust_here = ld("crust_here"); crust_far = ld("crust_far")
    upl_int = ld("upl_int"); arch_trench = ld("arch_trench")
    mask_w = ld("mask_w"); mask_sd = ld("mask_sd")
    intents = yaml.safe_load((WORLD / "landmass" / "intents.yaml").read_text()) or []
    # the same warped coordinates and noise fields as Stage 1 (deterministic)
    w1 = noise.warp(pts, 0.22, 1.3, 3, perm, 21.0)
    w1 = noise.warp(w1, 0.06, 5.0, 3, perm, 33.0)
    large = noise.fbm(w1, 2.2, 3, 2.0, 0.5, 41.0, perm, False)
    detail = noise.fbm(w1, 9.0, 9, 2.05, 0.56, 57.0, perm, False)
    ridged = noise.fbm(w1, 7.0, 6, 2.0, 0.5, 89.0, perm, True)
    log("loaded stage 1")

    # ------------------------------------------------------- structural relief
    elev = np.zeros(N, np.float32)
    km = gap * R  # distance to boundary in km
    cr = np.clip(conv / 25.0, 0, 1.6)  # convergence strength (25 mm/yr ~ 1)
    over_oo = buoyancy[p1] > buoyancy[p2]  # this side overrides in ocean-ocean

    cc = (btype == 1) & crust_here & crust_far
    oc_cont = (btype == 1) & crust_here & ~crust_far      # continental side of subduction
    oc_ocean = (btype == 1) & ~crust_here & crust_far     # oceanic side (trench)
    oo_over = (btype == 1) & ~crust_here & ~crust_far & over_oo
    oo_sub = (btype == 1) & ~crust_here & ~crust_far & ~over_oo
    div_c = (btype == 2) & crust_here
    div_o = (btype == 2) & ~crust_here
    rough = 0.55 + 0.45 * ridged
    # Real belts are segmented, vary in width and wander: jitter the distance to
    # the boundary and switch features on/off along strike with low-freq noise.
    jit = 1.0 + 0.55 * noise.fbm(pts, 3.5, 4, 2.0, 0.5, 127.0, perm, False)
    off = 140.0 * noise.fbm(pts, 6.0, 3, 2.0, 0.5, 131.0, perm, False)
    km = np.maximum(km * jit + off, 0).astype(np.float32)
    seg = np.clip(0.5 + 1.6 * noise.fbm(pts, 4.5, 4, 2.0, 0.5, 113.0, perm, False), 0.0, 1.0)
    seg = seg * seg * (3 - 2 * seg)
    # weak convergence -> little relief (fades the boundary out)
    fade = np.clip((np.abs(conv) - 4.0) / 14.0, 0, 1)
    # microplates (< ~1 Mkm2) are carried along by their neighbours: no ring of
    # trenches and arcs around them, only the faint trace of their boundary
    p_area = np.bincount(p1, weights=area, minlength=int(p1.max()) + 1) * R * R
    # an island plate wholly enclosed by one neighbour is treated the same way
    edge = (km < 30) & (p1 != p2)
    npl = int(p1.max()) + 1
    pair = np.bincount(p1[edge] * npl + p2[edge], minlength=npl * npl).reshape(npl, npl).astype(np.float64)
    encl = pair.max(1) / np.maximum(pair.sum(1), 1) > 0.85
    p_eff = np.where(encl, p_area * 0.25, p_area)
    small = np.minimum(np.clip((p_eff[p1] - 5e5) / 1.5e6, 0, 1), np.clip((p_eff[p2] - 5e5) / 1.5e6, 0, 1))
    fade = fade * small

    # ---- mountain texture: real ranges are belts of many parallel, eroded ridges
    # and valleys (fold-and-thrust structure), not smooth humps. Ridged noise is
    # stretched along strike in a frame local to each plate pair.
    lo = np.minimum(p1, p2).astype(np.int64); hi = np.maximum(p1, p2).astype(np.int64)
    ax = seeds[lo] - seeds[hi]
    ax /= np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-9)
    ref = np.where(np.abs(ax[:, 2:3]) < 0.9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    u = np.cross(ax, ref); u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(ax, u)
    along = np.arctan2(np.einsum("ij,ij->i", pts, v), np.einsum("ij,ij->i", pts, u)) * R
    across = np.einsum("ij,ij->i", pts, ax) * R            # signed distance from the bisector
    del ax, ref, u, v
    across = across + 35.0 * noise.fbm(pts, 14.0, 4, 2.0, 0.5, 171.0, perm, False)   # bend the ridges
    fold_pts = np.stack([across / 24.0, along / 110.0, (lo * 7.31 + hi * 3.17) % 97.0], axis=1).astype(np.float32)
    fold = noise.fbm(fold_pts, 1.0, 5, 2.0, 0.55, 0.0, perm, True)
    del fold_pts, lo, hi, along, across
    iso = noise.fbm(w1, 140.0, 5, 2.0, 0.55, 181.0, perm, True)          # dissection at all angles
    tex = np.clip(0.45 * fold + 0.55 * iso, 0, 1).astype(np.float32)
    mtex = (0.28 + 0.95 * tex ** 1.3)                                     # deep valleys, sharp crests
    log("mountain texture")

    # smooth envelopes first (width wanders, belt segmented along strike)
    # continental collision: broad high belt, plateau on the overriding side
    over_cc = buoyancy[p1] > buoyancy[p2]          # overriding side carries the plateau
    belt = np.exp(-(km / np.where(over_cc, 230.0, 150.0)) ** 2) * 5600 * np.clip(cr, 0, 1.2) * (0.25 + 0.75 * seg) * fade
    plateau = np.exp(-(np.maximum(km - 250, 0) / 650.0) ** 2) * (km < 1400) * 3300 * np.clip(cr, 0, 1) * (buoyancy[p1] > buoyancy[p2]) * (0.4 + 0.6 * seg) * fade
    upl_cc = np.where(cc, np.maximum(belt, plateau), 0)
    # cordillera: range 100-250 km inland of the trench + volcanic arc
    cord = np.exp(-((km - 170) / 120.0) ** 2) * 4800 * np.clip(cr, 0.3, 1.2) * (0.3 + 0.7 * seg) * fade
    upl_oc = np.where(oc_cont, cord, 0)
    # trenches
    trench = np.where(oc_ocean | oo_sub, -np.exp(-(km / 70.0) ** 2) * 4500 * np.clip(cr, 0.3, 1.5) * (0.35 + 0.65 * seg) * fade, 0)
    # island arcs on the overriding oceanic plate, ~150 km behind the trench
    arc_h = np.where(oo_over, np.exp(-((km - 160) / 55.0) ** 2) * 6200 * np.clip(cr, 0.4, 1.3) * seg * fade
                     * (0.35 + 0.9 * np.clip(detail * 2 + 0.5, 0, 1)), 0)
    # rifts: a broad sag with block-faulted margins (texture added below)
    rift = np.where(div_c, (-np.exp(-(km / 45.0) ** 2) * 700 + np.exp(-((km - 80) / 70.0) ** 2) * 500)
                    * np.clip(-conv / 18.0, 0.3, 1.2), 0)
    rift = rift * seg * 0.6
    # soften partner/type switches so boundaries don't show as crisp seams
    def blur(a, sig):
        a6 = np.asarray(a, np.float32).reshape(shape)
        return np.stack([ndi.gaussian_filter(a6[i], sig, mode="nearest") for i in range(6)]).reshape(-1)
    upl_cc = blur(upl_cc, 4.0); upl_oc = blur(upl_oc, 3.5); rift = blur(rift, 3.0)
    trench = blur(trench, 3.0); arc_h = blur(arc_h, 1.5)
    # texture after blurring so ridges stay sharp; plateaus keep a calmer surface
    plat_frac = np.clip(plateau / np.maximum(upl_cc, 1), 0, 1) * (belt < plateau)
    upl_cc = upl_cc * (mtex * (1 - 0.6 * plat_frac) + 0.6 * plat_frac * (0.85 + 0.25 * tex))
    upl_oc = upl_oc * mtex
    rift = np.where(rift > 0, rift * mtex, rift)
    log("uplift fields")

    # land
    interior = np.clip(cont / 0.6, 0, 1)
    land_e = (40 + 380 * interior + 260 * detail + 220 * (tex - 0.35) * interior
              + upl_cc + upl_oc + 0.6 * rift + upl_int * (0.8 + 0.2 * rough))
    # old eroded orogens: low rounded ridges along fossil sutures (ridged noise belts)
    old_env = np.clip((ridged - 0.62) / 0.2, 0, 1) * np.clip((interior - 0.15) / 0.3, 0, 1)
    old_env = blur(old_env, 3.0)
    old_oro = old_env > 0.25
    land_e += old_env * 1300 * mtex
    # foreland basins: broad low plains in front of collision belts on the down-going
    # plate (Ganges, Po, Persian Gulf type), filled by the debris of the range
    fl = np.where(cc & ~over_cc, np.exp(-((km - 300) / 130.0) ** 2) * np.clip(cr, 0, 1.2)
                  * (0.3 + 0.7 * seg) * fade, 0).astype(np.float32)
    fl = np.clip(blur(fl, 3.0), 0, 1)
    land_e = land_e - 0.85 * fl * np.maximum(land_e - 60, 0)
    # intracratonic basins: broad shallow sags in stable interiors (Michigan, Paris, Congo)
    upl_all = upl_cc + upl_oc + upl_int
    bas = (np.clip((-noise.fbm(w1, 3.2, 3, 2.0, 0.5, 431.0, perm, False) - 0.18) / 0.2, 0, 1)
           * np.clip((interior - 0.3) / 0.3, 0, 1) * np.clip(1 - upl_all / 800.0, 0, 1))
    land_e = land_e * (1 - 0.55 * bas)
    # uplifted belts are land even where the land field dipped (no sea-level holes in ranges)
    raised = (upl_cc + upl_oc + upl_int) > 500 * np.clip(-cont / 0.25, 0, 1.0) + 250
    is_land = (cont > 0) | (raised & (cont > -0.25))

    # ------------------------------------------------------- ocean floor
    oceanic = ~crust_here
    rng_b = np.random.default_rng(seed + 13)
    age, vhalf, ridge_km = bathymetry.seafloor_age(pts, p1, btype, gap * R, conv, oceanic, R, rng_b)
    log(f"seafloor age (mean {float(age[oceanic].mean()):.0f} Myr)")
    km_cell = R * np.pi / 2 / n
    d_land = sphere.cube_edt(is_land.reshape(shape), pad=48).reshape(-1) * km_cell
    act = np.clip(1.5 * blur((np.exp(-((gap * R) / 300.0) ** 2) * (btype == 1)).astype(np.float32), 6.0), 0, 1)
    floor, sed, bstats = bathymetry.ocean_floor(pts, w1, perm, shape, R, n, age, vhalf, ridge_km, oceanic,
                                                d_land, crust_here, cont, act, lat_deg, 1.0, rng_b, log,
                                                land_big=blur(is_land.astype(np.float32), 300.0 / km_cell), bnd_km=km)
    # trenches with the outer rise where the down-going plate flexes up before it bends in
    outer = np.where(oc_ocean | oo_sub, np.exp(-((km - 170) / 70.0) ** 2) * 450 * np.clip(cr, 0.3, 1.2)
                     * (0.35 + 0.65 * seg) * fade, 0)
    sea_floor = floor + trench + blur(outer, 3.0) + arc_h + arch_trench
    del d_land, act
    elev = np.where(is_land, np.maximum(land_e, 3), np.minimum(sea_floor, -5)).astype(np.float32)
    # arcs may break the surface even where the land field says sea
    elev = np.where((cont <= 0) & (sea_floor > 0), sea_floor, elev)
    # cap to gravity-scaled maximum (~7.4 km)
    elev = np.clip(elev, -10500, 7400 + 300 * detail)
    log("relief")

    # ------------------------------------------------------------- hotspots
    from .. import volcanic
    volcanic.RECORD.clear()
    nz = noise.fbm(pts, 260.0, 3, 2.0, 0.5, 301.0, perm, False).astype(np.float32)
    elev6, swell, chains, vstats = volcanic.build(
        elev.reshape(shape), xyz, nz.reshape(shape), p1.reshape(shape), omega,
        lat_deg.reshape(shape).astype(np.float32), R, np.random.default_rng(seed + 7))
    bump = elev6.reshape(-1) - elev - swell.reshape(-1)   # volcanic edifice relief
    elev = np.clip(elev6.reshape(-1), -10500, 7500)
    del nz, elev6
    log(f"volcanics {vstats}")
    # stratovolcano chains on the volcanic front of cordilleras and island arcs
    front = (((oc_cont & (np.abs(km - 200) < 18)) | (oo_over & (np.abs(km - 160) < 15)))
             & (seg > 0.35) & (fade > 0.3) & (cr > 0.3))
    e6 = elev.reshape(shape).copy()
    n_arc = volcanic.arc_volcanoes(e6, xyz, detail.reshape(shape).astype(np.float32), front.reshape(shape),
                                   R, np.random.default_rng(seed + 17))
    vb_arc = e6.reshape(-1) - elev
    elev = np.minimum(e6.reshape(-1), 7450 + 150 * np.clip(detail, -1, 1))     # gravity cap (~7.5 km at 1.2 g)
    log(f"arc volcanoes: {n_arc}")
    if mask_w.any():   # the author's coastline wins over arcs, uplift and seamounts
        m_in = mask_w > 0.5
        m_land = mask_sd > 0
        elev = np.where(m_in & m_land & (elev <= 0), np.maximum(land_e, 3), elev)
        elev = np.where(m_in & ~m_land & (elev > 0), np.minimum(sea_floor, -5), elev).astype(np.float32)

    # -------------------------------------------- landlocked seas
    # A sea with no connection to the world ocean is an artefact of the noise
    # unless it is big (a Caspian). Small ones become land; lakes proper come
    # from hydrology in Stage 5.
    lab, nlab = sphere.cube_label((elev <= 0).reshape(shape))
    lab = lab.reshape(-1)
    comp_area = np.bincount(lab, weights=area, minlength=nlab + 1) * R * R
    comp_area[0] = 0
    ocean_id = int(np.argmax(comp_area))
    keep = {ocean_id}
    lab6 = lab.reshape(shape)
    for it in intents:
        if it.get("lake") and "at" in it:
            f_, a_, b_ = sphere.xyz_to_face_ab(sphere.latlon_to_xyz(*it["at"])[None])
            keep.add(int(lab6[int(f_[0]), int(np.clip((b_[0] + 1) / 2 * n, 0, n - 1)), int(np.clip((a_[0] + 1) / 2 * n, 0, n - 1))]))
    if mask_w.any():   # seas the author drew are kept even if landlocked
        in_mask = np.bincount(lab, weights=area * (mask_w > 0.5), minlength=nlab + 1) * R * R
        keep.update(int(i) for i in np.flatnonzero(in_mask > 0.5 * comp_area) if i > 0)
    big = [i for i in range(1, nlab + 1) if i not in keep and comp_area[i] >= 3e6]
    if big:
        print(f"    WARNING: landlocked seas over 3M km2 kept: {[round(comp_area[i] / 1e6, 1) for i in big]}")
    keep.update(big)
    fill_ids = np.array([i for i in range(1, nlab + 1) if i not in keep and comp_area[i] > 0], dtype=np.int64)
    fill = np.isin(lab, fill_ids)
    # a filled basin is ordinary lowland (not a sheet a few metres above the sea,
    # which deep-zoom detail would riddle with puddles)
    elev = np.where(fill, np.maximum(land_e, 40) + 25, elev).astype(np.float32)
    lakes = [round(float(comp_area[i]) / 1e3) for i in keep if i != ocean_id]
    log(f"landlocked seas: filled {len(fill_ids)}, kept {len(lakes)} ({lakes} thousand km2)")
    del lab

    # ---------------------------------------------------- coastal taper
    # Land meets the sea at sea level: without this every coast is a cliff as high
    # as the terrain behind it (a dark rim in the shading, and ringing in the deep-
    # zoom upsampling). Land rises to full height over ~3 cells (~18 km: steep
    # where mountains reach the coast), the sea floor deepens over ~2.5 cells.
    # Volcanic edifices keep their own profiles.
    land_m = (elev > 0).reshape(shape)
    d_sea = sphere.cube_edt(~land_m, pad=8).reshape(-1)
    d_land = sphere.cube_edt(land_m, pad=8).reshape(-1)
    t = np.clip((d_sea - 0.5) / 3.0, 0, 1)
    f_l = np.maximum(t * t * (3 - 2 * t), np.clip((bump + vb_arc) / 1500.0, 0, 1))
    t = np.clip((d_land - 0.5) / 2.5, 0, 1)
    f_s = t * t * (3 - 2 * t)
    elev = np.where(elev > 0, 1.0 + (elev - 1.0) * f_l,
                    np.minimum(elev * (0.08 + 0.92 * f_s), -2.0)).astype(np.float32)
    del d_sea, d_land, land_m

    # ---------------------------------------------------- provisional ice
    # Earth-like interglacial. Rough mean-annual temperature from latitude and
    # height (replaced by the real climate model in Stage 3): ice sheets where
    # land is cold enough, perennial sea ice on cold oceans.
    # Earth zonal-mean sea-level temperature curve (deg C), colder south pole
    lat_tab = [0, 20, 30, 40, 50, 60, 70, 80, 90]
    t_tab = [27, 25, 20, 14, 7, 0, -9, -17, -22]
    alat = np.abs(lat_deg)
    t_mean = (np.interp(alat, lat_tab, t_tab) - np.where(lat_deg < -62, 0.4 * (alat - 62), 0.0)
              - planet.lapse_rate_K_per_km * np.maximum(elev, 0) / 1000.0 + 2.0 * large)
    # Ice sheets need a cold core (high and/or polar); from there ice flows out to
    # the coast through merely cold country. Elsewhere cold lowland stays tundra.
    land_now = elev > 0
    core_ice = land_now & (t_mean < -17.0 + 3.0 * detail)
    d_core = np.stack([ndi.distance_transform_edt(~core_ice.reshape(shape)[i]) for i in range(6)]).reshape(-1)
    d_core_km = d_core * (R * np.pi / 2 / n)
    sheet = core_ice | (land_now & (t_mean < -10.0 + 3.0 * detail + 2.0 * large) & (d_core_km < 350 + 200 * detail))
    s6 = sheet.astype(np.float32).reshape(shape)
    core = np.stack([ndi.distance_transform_edt(s6[i]) for i in range(6)]).reshape(-1)
    thick = np.where(sheet, 3200.0 * np.sqrt(np.clip(core * (R * np.pi / 2 / n) / 900.0, 0, 1)), 0)
    glaciers = (elev > 400) & ~sheet & (t_mean < -9.0 + 2.0 * detail)   # ice caps / mountain glaciers
    sea_ice = (elev <= 0) & (t_mean < -12.0 + 3.0 * large + 4.0 * detail)
    elev = np.where(sheet, elev + thick, elev)
    ice = np.zeros(N, np.uint8)
    ice[glaciers] = 2
    ice[sheet] = 1
    ice[sea_ice] = 3
    log("hotspots")

    # ------------------------------------------------------------- provinces
    prov = np.full(N, 9, np.uint8)  # platform lowland
    land = elev > 0
    prov[~land] = 0
    prov[~land & (elev > -400) & crust_here] = 3
    prov[div_o & (km < 300)] = 1
    prov[(trench < -1500)] = 2
    prov[(arc_h > 800) | ((upl_oc > 1500) & land)] = 4
    prov[land & ((upl_cc > 2000) | (upl_oc > 2500))] = 5
    prov[land & (upl_cc > 0) & (plateau > 2000) & (belt < 2500)] = 6
    prov[land & (upl_int > 2500)] = 6
    prov[div_c & (km < 120) & land] = 7
    shield_noise = large + 0.4 * detail
    prov[land & (gap > 0.11) & (shield_noise > 0.12) & (prov == 9)] = 8
    prov[land & old_oro & (prov == 9)] = 11
    prov[(bump > 1500)] = 10

    btype_near = np.where(km < 25, btype, 0).astype(np.uint8)

    # ------------------------------------------------ glacial lake districts
    # Ice-scoured lake country (Canadian Shield, Fennoscandia, NW Russia, Scottish
    # Highlands) where ice sheets retreated most recently: hard old rock at high
    # latitude that is ice-free today. One large district plus a few smaller ones;
    # the deep-zoom renderer draws the lakes, weighted by this field.
    cand = (land & (ice == 0) & (np.abs(lat_deg) > 47) & (t_mean > -14) & (t_mean < 5)
            & (elev < 1800) & ((prov == 8) | (prov == 11) | (prov == 9) & (shield_noise > 0.05)))
    labd, nd = sphere.cube_label(cand.reshape(shape))
    labd = labd.reshape(-1)
    d_area = np.bincount(labd, weights=area, minlength=nd + 1) * R * R
    d_area[0] = 0
    order = [int(i) for i in np.argsort(-d_area) if d_area[i] > 2.0e4][:5]
    lake_w = np.zeros(N, np.float32)
    if order:
        lake_w[np.isin(labd, order)] = 1.0
        lake_w = np.clip(blur(lake_w, 4.0) * 1.6 - 0.3, 0, 1) * land
        lake_w *= np.clip(0.75 + 1.5 * (shield_noise - 0.05), 0.35, 1)    # patchy inside
    log("lake districts: " + ", ".join(f"{d_area[i] / 1e3:.0f}k km2" for i in order))
    del labd


    # ----------------------------------------------------------------- save
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "elevation.npy", elev.reshape(shape))
    np.save(OUT / "boundary.npy", btype_near.reshape(shape))
    np.save(OUT / "province.npy", prov.reshape(shape))
    np.save(OUT / "ice.npy", ice.reshape(shape))
    np.save(OUT / "temperature.npy", t_mean.astype(np.float32).reshape(shape))
    np.save(OUT / "lake_district.npy", lake_w.reshape(shape))
    np.save(OUT / "gap_km.npy", km.astype(np.float32).reshape(shape))
    np.save(OUT / "seafloor_age.npy", np.where(oceanic & (elev < 0), age, -1).astype(np.float32).reshape(shape))
    np.save(OUT / "sediment.npy", np.where(elev < 0, sed, 0).astype(np.float32).reshape(shape))
    pdata = json.loads((S1 / "plates.json").read_text())
    pdata["hotspots"] = chains
    (OUT / "plates.json").write_text(json.dumps(pdata, indent=1))
    (OUT / "volcanoes.json").write_text(json.dumps(volcanic.RECORD))
    land = elev > 0
    stats = {
        "stage": "s02_relief", "cube_n": n,
        "land_fraction_area": round(float((area * land).sum() / area.sum()), 4),
        "hotspots": len(chains), "arc_volcanoes": int(n_arc), **vstats, **bstats,
        "hypsometry": hypsometry(elev, area), "earth_hypsometry": EARTH_HYPSOMETRY,
        "seafloor_age_mean_myr": round(float((age * area)[oceanic & ~land].sum() / area[oceanic & ~land].sum()), 1),
        "province_area_fraction": {PROVINCES[i]: round(float(area[prov == i].sum() / area.sum()), 4)
                                   for i in range(len(PROVINCES))},
        "ice_sheet_fraction": round(float(area[ice == 1].sum() / area.sum()), 4),
        "sea_ice_fraction": round(float(area[ice == 3].sum() / area.sum()), 4),
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2))
    log("saved; hypsometry " + json.dumps(stats["hypsometry"]))
    return stats
