"""Stage 1 — plates, boundaries, landmasses, geologic provinces, rough relief.

Inputs : world/planet.yaml, world/tectonics/plates.yaml (optional overrides),
         world/landmass/intents.yaml, the sketch (heavily blurred, as a guide only)
Outputs: build/stages/s01/*.npy CubeFields + plates.json + stats.json

Method (PLAN.md §4 P1–P2, first pass):
1. Plates: weighted spherical Voronoi on a domain-warped sphere, so boundaries
   wander like real ones. Each plate rotates about its own Euler pole.
2. Boundary classification from relative plate velocity: convergent /
   divergent / transform, crossed with crust type on each side.
3. Landmass field = blurred sketch guide + design intents + multi-octave,
   domain-warped fractal noise (down to the grid scale, ~6 km), with extra
   coastal roughness where coasts are active or high-latitude. Thresholded to
   the target land fraction.
4. Tectonic features added: cordilleras, collision belts and plateaus, island
   arcs + trenches, rifts, mid-ocean ridges, hotspot chains (age-graded).
5. Province map: shield, platform, young orogen, plateau, rift, arc, shelf,
   ridge, trench, abyssal basin, hotspot volcanics.
The relief here is *structural* only; erosion (Stage 4) carves the real terrain.
"""
from __future__ import annotations

import json
import time

import numpy as np
import yaml
from numba import njit, prange
from PIL import Image
from scipy import ndimage as ndi

from .. import noise, sphere
from ..planet import BUILD, ROOT, WORLD, load_planet
from .s00_sketch import SKETCH, classify_sketch

OUT = BUILD / "stages" / "s01"

PROVINCES = [
    "Abyssal basin", "Mid-ocean ridge", "Trench", "Continental shelf", "Island arc / volcanic",
    "Young orogen", "High plateau", "Rift", "Shield (craton)", "Platform lowland",
    "Hotspot volcanics", "Old orogen (eroded)",
]
BOUNDARY_TYPES = ["none", "convergent", "divergent", "transform"]


# ------------------------------------------------------------------ plates ---

def make_plates(rng, n_major=13, n_minor=22):
    """Seeds with weights (small weight = big plate), Euler poles, buoyancy."""
    seeds = []
    def far_enough(p, min_ang):
        return all(np.arccos(np.clip(np.dot(p, s), -1, 1)) > min_ang for s in seeds)
    while len(seeds) < n_major:
        p = rng.normal(size=3); p /= np.linalg.norm(p)
        if far_enough(p, 0.62):
            seeds.append(p)
    while len(seeds) < n_major + n_minor:
        p = rng.normal(size=3); p /= np.linalg.norm(p)
        if far_enough(p, 0.22):
            seeds.append(p)
    seeds = np.array(seeds)
    weights = np.concatenate([rng.uniform(0.85, 1.15, n_major), rng.uniform(1.7, 2.6, n_minor)])
    poles = rng.normal(size=(len(seeds), 3))
    poles /= np.linalg.norm(poles, axis=1, keepdims=True)
    rate_deg_myr = np.concatenate([rng.uniform(0.12, 0.42, n_major), rng.uniform(0.2, 0.6, n_minor)])
    omega = poles * np.radians(rate_deg_myr)[:, None]   # rad / Myr
    buoyancy = rng.uniform(0, 1, len(seeds))             # decides who overrides in ocean-ocean
    return seeds.astype(np.float64), weights, omega, buoyancy


@njit(parallel=True, cache=True)
def assign_plates(q, seeds, weights):
    n = q.shape[0]
    k = seeds.shape[0]
    p1 = np.empty(n, np.int16)
    p2 = np.empty(n, np.int16)
    gap = np.empty(n, np.float32)
    for i in prange(n):
        b1 = 1e9; b2 = 1e9; i1 = 0; i2 = 0
        for j in range(k):
            d = q[i, 0] * seeds[j, 0] + q[i, 1] * seeds[j, 1] + q[i, 2] * seeds[j, 2]
            d = min(1.0, max(-1.0, d))
            a = np.arccos(d) * weights[j]
            if a < b1:
                b2 = b1; i2 = i1; b1 = a; i1 = j
            elif a < b2:
                b2 = a; i2 = j
        p1[i] = i1; p2[i] = i2
        gap[i] = (b2 - b1) * 0.5   # ~ angular distance to the boundary (radians)
    return p1, p2, gap


# ----------------------------------------------------------------- intents ---

def _ang(p, c):
    return np.arccos(np.clip(p @ c, -1, 1))


def _capsule_dist(p, a, b):
    """Angular distance from points p to the great-circle arc a-b (approx)."""
    n = np.cross(a, b); n /= np.linalg.norm(n)
    # projection of p onto the great circle
    d_plane = p @ n
    proj = p - d_plane[:, None] * n
    proj /= np.maximum(np.linalg.norm(proj, axis=1, keepdims=True), 1e-9)
    # inside the arc if proj lies between a and b
    ab = _ang(a[None], b)[0]
    inside = (_ang(proj, a) <= ab + 1e-6) & (_ang(proj, b) <= ab + 1e-6)
    d_arc = np.abs(np.arcsin(np.clip(d_plane, -1, 1)))
    return np.where(inside, d_arc, np.minimum(_ang(p, a), _ang(p, b)))


def intent_fields(pts, intents):
    """Returns (bias, archipelago, uplift_m) arrays."""
    bias = np.zeros(len(pts), np.float32)
    arch = np.zeros(len(pts), np.float32)
    upl = np.zeros(len(pts), np.float32)
    for it in intents:
        s = float(it.get("strength", 1.0))
        if "at" in it:
            d = _ang(pts, sphere.latlon_to_xyz(*it["at"]))
            r = np.radians(it["radius"])
        else:
            d = _capsule_dist(pts, sphere.latlon_to_xyz(*it["from"]), sphere.latlon_to_xyz(*it["to"]))
            r = np.radians(it["width"])
        w = np.clip(1 - d / r, 0, 1)
        w = (w * w * (3 - 2 * w)).astype(np.float32)   # smoothstep falloff
        kind = it["kind"]
        if kind == "land":
            bias += s * 1.3 * w
        elif kind == "sea":
            bias -= s * 1.3 * w
        elif kind == "archipelago":
            arch = np.maximum(arch, s * w)
        elif kind == "uplift":
            upl += s * float(it["height"]) * w
    return bias, arch, upl


# --------------------------------------------------------------------- run ---

def run(n: int = 2048) -> dict:
    t0 = time.time()
    planet = load_planet()
    seed = planet.seed
    rng = np.random.default_rng(seed + 1)
    perm = noise.make_perm(seed)
    R = planet.radius_km
    log = lambda m: print(f"    [{time.time()-t0:6.1f}s] {m}", flush=True)

    xyz = sphere.cube_xyz(n).astype(np.float32)
    shape = xyz.shape[:3]
    pts = xyz.reshape(-1, 3)
    N = len(pts)
    area = np.broadcast_to(sphere.cube_cell_area(n)[None], shape).reshape(-1).astype(np.float64)
    lat_deg = np.degrees(np.arcsin(np.clip(pts[:, 2], -1, 1)))
    log(f"grid {n} ({N/1e6:.1f}M cells)")

    # ---------------------------------------------------------------- plates
    seeds, weights, omega, buoyancy = make_plates(rng)
    plates_cfg = WORLD / "tectonics" / "plates.yaml"
    if plates_cfg.exists():  # optional manual overrides: {index: {pole: [lat,lon], rate: deg/Myr, weight: w}}
        for k, ov in (yaml.safe_load(plates_cfg.read_text()) or {}).items():
            k = int(k)
            if "weight" in ov: weights[k] = ov["weight"]
            if "pole" in ov:
                omega[k] = sphere.latlon_to_xyz(*ov["pole"]) * np.radians(ov.get("rate", 0.5))
    q = noise.warp(pts, 0.26, 1.6, 4, perm, 3.0)
    q = noise.warp(q, 0.07, 6.0, 3, perm, 9.0)
    p1, p2, gap = assign_plates(q.astype(np.float64), seeds, weights)
    log("plates assigned")

    # boundary geometry: normal from plate A towards plate B, relative velocity of B wrt A
    sA, sB = seeds[p1], seeds[p2]
    t = sB - sA
    nrm = t - np.einsum("ij,ij->i", t, pts)[:, None] * pts
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    vrel = np.cross(omega[p2] - omega[p1], pts) * R  # km/Myr == mm/yr
    vn = np.einsum("ij,ij->i", vrel, nrm)
    conv = (-vn).astype(np.float32)                   # >0 : plates approaching
    shear = np.linalg.norm(vrel - vn[:, None] * nrm, axis=1).astype(np.float32)
    del sA, sB, t, vrel
    btype = np.where(np.abs(conv) < 0.45 * shear, 3, np.where(conv > 0, 1, 2)).astype(np.uint8)
    log("boundaries classified")

    # ------------------------------------------------------------ landmasses
    rgb = np.asarray(Image.open(SKETCH).convert("RGB"))
    soft, _, _ = classify_sketch(rgb)
    guide_eq = ndi.gaussian_filter(soft, 9.0, mode=("nearest", "wrap"))  # ~230 km blur: shapes only
    guide = sphere.sample_equirect(guide_eq, lat_deg, np.degrees(np.arctan2(pts[:, 1], pts[:, 0])))
    guide = (guide.astype(np.float32) * 2 - 1)

    intents = yaml.safe_load((WORLD / "landmass" / "intents.yaml").read_text()) or []
    bias, arch, upl_int = intent_fields(pts, intents)
    log("guide + intents")

    w1 = noise.warp(pts, 0.22, 1.3, 3, perm, 21.0)
    w1 = noise.warp(w1, 0.06, 5.0, 3, perm, 33.0)
    large = noise.fbm(w1, 2.2, 3, 2.0, 0.5, 41.0, perm, False)          # continental-scale shapes
    detail = noise.fbm(w1, 9.0, 9, 2.05, 0.56, 57.0, perm, False)        # down to grid scale
    fine = noise.fbm(w1, 60.0, 6, 2.1, 0.6, 71.0, perm, False)           # extra coastal ruggedness
    ridged = noise.fbm(w1, 7.0, 6, 2.0, 0.5, 89.0, perm, True)
    log("fractal noise")

    # ruggedness: high latitudes (glaciated -> fjords/skerries) and active margins
    rug = (0.55 + 0.6 * np.clip((np.abs(lat_deg) - 45) / 20, 0, 1)
           + 0.5 * np.exp(-(gap / 0.03) ** 2) * (btype == 1)).astype(np.float32)
    f = (0.50 * guide + bias + 0.80 * large + 1.10 * detail * (1 + 0.6 * arch)
         + 0.20 * fine * rug * (1 + 2.0 * arch)).astype(np.float32)
    # archipelago zones: compress toward the threshold so they shatter into islands
    def land_threshold(field, frac):
        o = np.argsort(field)[::-1]
        c = np.cumsum(area[o])
        return field[o[np.searchsorted(c, frac * area.sum())]]

    thr = land_threshold(f, planet.target_land_fraction * 0.95)  # arcs/hotspots/islands add the rest
    # archipelago zones: pull toward the final coastline level, then let
    # island-scale noise break them into many islands (~40 % land)
    isl = noise.fbm(w1, 30.0, 6, 2.0, 0.55, 97.0, perm, False)
    f_arch = thr - 0.05 + 1.7 * isl + 0.5 * detail
    a_w = np.clip(arch * 1.6, 0, 1)
    f = (f * (1 - a_w) + f_arch * a_w).astype(np.float32)
    cont = f - thr                      # >0 land, continental crust extends a bit below
    crust_c = (cont > -0.22).astype(np.float32)   # continental crust incl. shelves
    log(f"land threshold {thr:.3f}")

    # crust type on the far side of the boundary: sample a step across it
    far = pts + nrm * (2 * gap + 0.02)[:, None]
    far /= np.linalg.norm(far, axis=1, keepdims=True)
    crust_far = sphere.sample_cube(crust_c.reshape(shape), far) > 0.5
    del far
    crust_here = crust_c > 0.5
    log("crust sides")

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

    # continental collision: broad high belt, plateau on the overriding side
    belt = np.exp(-(km / 210.0) ** 2) * 5200 * np.clip(cr, 0, 1.2) * (0.3 + 0.7 * ridged) * (0.25 + 0.75 * seg) * fade
    plateau = np.exp(-(np.maximum(km - 250, 0) / 650.0) ** 2) * (km < 1400) * 3300 * np.clip(cr, 0, 1) * (buoyancy[p1] > buoyancy[p2]) * (0.8 + 0.2 * rough) * (0.4 + 0.6 * seg) * fade
    upl_cc = np.where(cc, np.maximum(belt, plateau * (0.85 + 0.15 * rough)), 0)
    # cordillera: range 100-250 km inland of the trench + volcanic arc
    cord = np.exp(-((km - 160) / 95.0) ** 2) * 4600 * np.clip(cr, 0.3, 1.2) * (0.3 + 0.7 * ridged) * (0.3 + 0.7 * seg) * fade
    upl_oc = np.where(oc_cont, cord, 0)
    # trenches
    trench = np.where(oc_ocean | oo_sub, -np.exp(-(km / 70.0) ** 2) * 4500 * np.clip(cr, 0.3, 1.5) * (0.35 + 0.65 * seg) * fade, 0)
    # island arcs on the overriding oceanic plate, ~150 km behind the trench
    arc_h = np.where(oo_over, np.exp(-((km - 160) / 55.0) ** 2) * 6200 * np.clip(cr, 0.4, 1.3) * seg * fade
                     * (0.35 + 0.9 * np.clip(detail * 2 + 0.5, 0, 1)), 0)
    # rifts: graben with shoulders
    rift = np.where(div_c, (-np.exp(-(km / 35.0) ** 2) * 1800 + np.exp(-((km - 70) / 45.0) ** 2) * 1300)
                    * np.clip(-conv / 18.0, 0.3, 1.2), 0)
    rift = rift * seg * 0.6
    # soften partner/type switches so boundaries don't show as crisp seams
    def blur(a, sig):
        a6 = np.asarray(a, np.float32).reshape(shape)
        return np.stack([ndi.gaussian_filter(a6[i], sig, mode="nearest") for i in range(6)]).reshape(-1)
    upl_cc = blur(upl_cc, 3.0); upl_oc = blur(upl_oc, 2.5); rift = blur(rift, 2.0)
    trench = blur(trench, 3.0); arc_h = blur(arc_h, 1.5)
    log("uplift fields")

    # ocean floor: depth by (proxy) age from ridges, abyssal elsewhere
    ridge_depth = -2600 - 2700 * np.sqrt(np.clip(km / 2600.0, 0, 1))
    ocean = np.where(div_o, ridge_depth, -5000 - 300 * large).astype(np.float32)
    ocean += 250 * detail * rough
    # smooth plate-partner discontinuities in the abyssal floor (per face)
    o6 = ocean.reshape(shape)
    ocean = np.stack([ndi.gaussian_filter(o6[i], 6.0, mode="nearest") for i in range(6)]).reshape(-1)
    ocean += 180 * detail
    # shelf + slope from the land field
    shelf_t = np.clip(-cont / 0.22, 0, 1)                      # 0 at coast, 1 at shelf edge
    active = np.exp(-(gap / 0.025) ** 2) * (btype == 1)
    shelf_t = np.clip(shelf_t * (1 + 3 * active), 0, 1)       # narrow shelves on active margins
    shelf_depth = -20 - 160 * shelf_t
    slope_t = np.clip((-cont - 0.22) / 0.25, 0, 1)
    sea_floor = np.where(cont > -0.22, shelf_depth, shelf_depth + (ocean - shelf_depth) * slope_t ** 0.7)
    sea_floor = sea_floor + trench + arc_h

    # land
    interior = np.clip(cont / 0.6, 0, 1)
    land_e = (40 + 380 * interior + 260 * detail + 180 * ridged * interior
              + upl_cc + upl_oc + 0.6 * rift + upl_int * (0.8 + 0.2 * rough))
    # old eroded orogens: low rounded ridges along fossil sutures (ridged noise belts)
    old_oro = (ridged > 0.72) & (interior > 0.25)
    land_e += np.where(old_oro, (ridged - 0.72) * 3500, 0)
    elev = np.where(cont > 0, np.maximum(land_e, 3), np.minimum(sea_floor, -5)).astype(np.float32)
    # arcs may break the surface even where the land field says sea
    elev = np.where((cont <= 0) & (sea_floor > 0), sea_floor, elev)
    # cap to gravity-scaled maximum (~7.4 km)
    elev = np.clip(elev, -10500, 7400 + 300 * detail)
    log("relief")

    # ------------------------------------------------------------- hotspots
    hot = []
    hrng = np.random.default_rng(seed + 7)
    while len(hot) < 16:
        p = hrng.normal(size=3); p /= np.linalg.norm(p)
        hot.append(p)
    hot = np.array(hot)
    hp_plate = sphere.sample_cube(p1.reshape(shape).astype(np.float32), hot)  # approx plate under hotspot
    bump = np.zeros(N, np.float32)
    chains = []
    for h, pl in zip(hot, np.rint(hp_plate).astype(int)):
        w = omega[pl]; wn = np.linalg.norm(w)
        axis = w / wn
        chain = []
        for age in range(0, 70, 3):
            ang = wn * age  # plate carries old volcanoes away from the hotspot
            c, s = np.cos(ang), np.sin(ang)
            pos = h * c + np.cross(axis, h) * s + axis * np.dot(axis, h) * (1 - c)
            height = 6800 * np.exp(-age / 14.0) + 1200 * np.exp(-age / 60.0)
            rad = (55 + 25 * hrng.random()) / R * (1.0 if age < 6 else 0.7)
            chain.append((pos, height, rad, age))
        chains.append({"lat": float(np.degrees(np.arcsin(h[2]))),
                       "lon": float(np.degrees(np.arctan2(h[1], h[0]))), "plate": int(pl)})
        for pos, height, rad, age in chain:
            dd = 1 - pts @ pos.astype(np.float32)   # ~ ang^2/2
            m = dd < (3 * rad) ** 2 / 2
            if m.any():
                a2 = 2 * dd[m]
                bump[m] = np.maximum(bump[m], height * np.exp(-a2 / rad**2))
    on_ocean = elev < 0
    elev = np.where(on_ocean, np.where(elev + bump > 0, np.maximum(elev + bump, 3) * 0.8 + 0.2 * bump, elev + bump), elev + 0.25 * bump)
    elev = np.clip(elev, -10500, 7500)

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
    sheet = (elev > 0) & (t_mean < -12.5 + 2.5 * detail)
    s6 = sheet.astype(np.float32).reshape(shape)
    core = np.stack([ndi.distance_transform_edt(s6[i]) for i in range(6)]).reshape(-1)
    thick = np.where(sheet, 3200.0 * np.sqrt(np.clip(core * (R * np.pi / 2 / n) / 900.0, 0, 1)), 0)
    glaciers = (elev > 0) & ~sheet & (t_mean < -4.0)        # ice caps / mountain glaciers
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

    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "elevation.npy", elev.reshape(shape))
    np.save(OUT / "plate.npy", p1.reshape(shape).astype(np.uint8))
    np.save(OUT / "boundary.npy", btype_near.reshape(shape))
    np.save(OUT / "province.npy", prov.reshape(shape))
    np.save(OUT / "ice.npy", ice.reshape(shape))
    np.save(OUT / "gap_km.npy", km.astype(np.float32).reshape(shape))

    # plate table for the viewer (centroid, velocity at centroid)
    plates = []
    for k in range(len(seeds)):
        m = p1 == k
        if not m.any():
            continue
        c = (pts[m] * area[m, None]).sum(0); c /= np.linalg.norm(c)
        v = np.cross(omega[k], c) * R
        east = np.array([-c[1], c[0], 0.0]); east /= max(np.linalg.norm(east), 1e-9)
        north = np.cross(c, east)
        a_frac = float(area[m].sum() / area.sum())
        plates.append({
            "id": k, "major": bool(k < 13),
            "lat": round(float(np.degrees(np.arcsin(c[2]))), 2),
            "lon": round(float(np.degrees(np.arctan2(c[1], c[0]))), 2),
            "vEast": round(float(v @ east), 1), "vNorth": round(float(v @ north), 1),
            "areaFraction": round(a_frac, 4),
            "continentalFraction": round(float((area[m] * crust_here[m]).sum() / area[m].sum()), 3),
        })
    (OUT / "plates.json").write_text(json.dumps({"plates": plates, "hotspots": chains}, indent=1))

    stats = {
        "stage": "s01_tectonics", "cube_n": n,
        "km_per_cell_approx": round(planet.circumference_km / (4 * n), 2),
        "land_fraction_area": round(float((area * land).sum() / area.sum()), 4),
        "plates": len(plates), "hotspots": len(chains),
        "max_elevation_m": int(elev.max()), "min_elevation_m": int(elev.min()),
        "province_area_fraction": {PROVINCES[i]: round(float(area[prov == i].sum() / area.sum()), 4)
                                   for i in range(len(PROVINCES))},
        "ice_sheet_fraction": round(float(area[ice == 1].sum() / area.sum()), 4),
        "sea_ice_fraction": round(float(area[ice == 3].sum() / area.sum()), 4),
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2))
    log("saved")
    return stats
