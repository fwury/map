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
import os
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

def make_plates(rng, n_major=8, n_medium=10, n_minor=30):
    """Seeds with weights (small weight = big plate), Euler poles, buoyancy.
    Earth-like power-law sizes: a few giants, some medium plates, many microplates."""
    seeds = []
    def far_enough(p, min_ang):
        return all(np.arccos(np.clip(np.dot(p, s), -1, 1)) > min_ang for s in seeds)
    for count, sep in ((n_major, 0.75), (n_medium, 0.38), (n_minor, 0.16)):
        target = len(seeds) + count
        while len(seeds) < target:
            p = rng.normal(size=3); p /= np.linalg.norm(p)
            if far_enough(p, sep):
                seeds.append(p)
    n_major = n_major  # keep name for the 'major' flag below
    seeds = np.array(seeds)
    weights = np.concatenate([rng.uniform(0.8, 1.05, n_major), rng.uniform(1.3, 1.7, n_medium), rng.uniform(2.3, 3.4, n_minor)])
    poles = rng.normal(size=(len(seeds), 3))
    poles /= np.linalg.norm(poles, axis=1, keepdims=True)
    rate_deg_myr = np.concatenate([rng.uniform(0.12, 0.42, n_major), rng.uniform(0.15, 0.5, n_medium), rng.uniform(0.2, 0.7, n_minor)])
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
    """Returns (bias, archipelago, uplift_m) arrays. Pass *warped* points so the
    discs/capsules never show through as geometric shapes."""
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
    q = noise.warp(q, 0.02, 22.0, 4, perm, 13.0)    # fractal wiggle at all scales
    q = noise.warp(q, 0.007, 75.0, 3, perm, 17.0)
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

    # ---- ridge segmentation: mid-ocean ridges are offset by transform faults
    # into a staircase; the offsets continue across the flanks as fracture zones.
    div = btype == 2
    idx = np.flatnonzero(div)
    lo = np.minimum(p1[idx], p2[idx]).astype(np.int64)
    hi = np.maximum(p1[idx], p2[idx]).astype(np.int64)
    sgn = np.where(p1[idx] == lo, 1.0, -1.0)
    signed = gap[idx] * sgn                                   # + on the lower-index plate
    axis = seeds[lo] - seeds[hi]
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    ref = np.where(np.abs(axis[:, 2:3]) < 0.9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    u = np.cross(axis, ref); u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(axis, u)
    pp = pts[idx].astype(np.float64)
    s_km = np.arctan2(np.einsum("ij,ij->i", pp, v), np.einsum("ij,ij->i", pp, u)) * R
    s_km += 45 * noise.fbm(pts[idx], 9.0, 3, 2.0, 0.5, 141.0, perm, False)
    L = 420.0                                                 # mean ridge segment length (km)
    kseg = np.floor(s_km / L).astype(np.int64)
    def seg_off(k):
        h = (k * 73856093) ^ (lo * 19349663) ^ (hi * 83492791)
        h = (h ^ (h >> 13)) * 1274126177
        return (((h >> 8) & 0xFFFF) / 65535.0 * 2 - 1) * 230.0    # km offset of this segment
    dom = np.clip((-conv[idx] - 0.45 * shear[idx]) / 8.0, 0, 1)   # fade out where ridge turns transform/convergent
    off = seg_off(kseg) * dom
    signed2 = signed + off / R
    flip = np.sign(signed2) != np.sign(signed)
    a1 = p1[idx].copy()
    p1[idx[flip]] = p2[idx[flip]]
    p2[idx[flip]] = a1[flip]
    gap[idx] = np.abs(signed2).astype(np.float32)
    # transform faults: the step between neighbouring segments
    frac = s_km / L - kseg
    nb_off = np.where(frac < 0.5, seg_off(kseg - 1), seg_off(kseg + 1)) * dom
    d_edge = np.minimum(frac, 1 - frac) * L
    lo_o, hi_o = np.minimum(-off, -nb_off), np.maximum(-off, -nb_off)
    on_tf = (d_edge < 14.0) & (signed * R > lo_o) & (signed * R < hi_o)
    btype[idx[on_tf]] = 3
    gap[idx[on_tf]] = np.minimum(gap[idx[on_tf]], (d_edge[on_tf] / R).astype(np.float32))
    del idx, dom, lo, hi, sgn, signed, axis, u, v, pp, s_km, kseg, off, signed2, frac, nb_off, d_edge
    log("ridge-transform segmentation")

    # ------------------------------------------------------------ landmasses
    rgb = np.asarray(Image.open(SKETCH).convert("RGB"))
    soft, _, _ = classify_sketch(rgb)
    guide_eq = ndi.gaussian_filter(soft, 9.0, mode=("nearest", "wrap"))  # ~230 km blur: shapes only
    guide = sphere.sample_equirect(guide_eq, lat_deg, np.degrees(np.arctan2(pts[:, 1], pts[:, 0])))
    guide = (guide.astype(np.float32) * 2 - 1)

    intents = yaml.safe_load((WORLD / "landmass" / "intents.yaml").read_text()) or []
    q_int = noise.warp(pts, 0.07, 2.5, 4, perm, 151.0)
    q_int = noise.warp(q_int, 0.025, 9.0, 3, perm, 157.0)
    q_int = noise.warp(q_int, 0.006, 40.0, 3, perm, 163.0)   # wiggly straits and island outlines
    bias, arch, upl_int = intent_fields(q_int, intents)
    del q_int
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

    thr = land_threshold(f, planet.target_land_fraction * 0.88)  # arcs/hotspots/islands add the rest
    # archipelago zones: structured synthesis (shelves, big islands, fragments,
    # volcanic arcs, deep basins) - see worldgen/archipelago.py
    from .. import archipelago
    a_w = np.clip(arch * 1.8, 0, 1).astype(np.float32)
    v_arch, arch_trench = archipelago.archipelago_value(pts, a_w, perm, np.random.default_rng(seed + 11))
    f0 = f - thr
    # floor blends toward the deep basin; islands thin out toward the region edge
    floor = (1 - a_w) * f0 + a_w * -0.75 + 2.2 * a_w * (1 - a_w) * detail   # no smooth ring at the region edge
    f = (thr + np.maximum(floor, v_arch - 0.5 * (1 - a_w) - 1.2 * (1 - a_w) ** 3)
         + a_w * np.minimum(bias, 0) * 0.8).astype(np.float32)   # sea intents (passages) still cut through
    arch_trench *= a_w
    if os.environ.get("WG_DEBUG"):
        for nm, arr in (("dbg_f0", f0), ("dbg_v", v_arch), ("dbg_aw", a_w)):
            np.save(OUT / f"{nm}.npy", arr.reshape(shape))
    # fringing islets and coastal intricacy everywhere: high-frequency noise
    # concentrated around the coastline (stronger offshore -> islets, skerries)
    c0 = f - thr
    hf = noise.fbm(w1, 110.0, 5, 2.1, 0.6, 251.0, perm, False)
    hf2 = noise.fbm(w1, 35.0, 4, 2.0, 0.55, 257.0, perm, True)
    near = np.exp(-(c0 / 0.16) ** 2).astype(np.float32)
    patch = noise.fbm(w1, 5.0, 3, 2.0, 0.5, 263.0, perm, False)   # skerry coasts only in places
    f = (f + near * (0.10 * hf + 0.09 * (hf2 - 0.45)) * (1 + 0.8 * rug)
         + np.exp(-((c0 + 0.12) / 0.07) ** 2) * 0.10 * np.maximum(hf2 - 0.62, 0) * 2
         * np.clip(patch * 2.5, 0, 1)).astype(np.float32)
    # author-drawn masks override the coastline exactly (relief stays procedural)
    from .. import masks
    lon_deg = np.degrees(np.arctan2(pts[:, 1], pts[:, 0]))
    mask_w, mask_sd, mask_rough, mask_keep = masks.apply(lat_deg, lon_deg, R)
    mask_sd = (mask_sd + 16.0 * detail).astype(np.float32)   # few-km fractal wiggle on drawn coasts
    sub = mask_rough > 0
    if sub.any():   # coarse drawings: fractal coast noise (headlands, coves, nearshore islets)
        cn = noise.fbm(w1[sub], 45.0, 6, 2.1, 0.62, 311.0, perm, False)
        mask_sd[sub] += (2.2 * mask_rough[sub] * cn).astype(np.float32)
    if mask_w.any():
        cont_t = np.clip(mask_sd / 300.0, -1.2, 1.0)          # ~66 km to the shelf edge
        tgt = thr + cont_t
        kd = mask_keep & (mask_sd < 0)                         # keep generated sea depth
        tgt[kd] = np.maximum(np.minimum(f[kd], thr - 0.03), np.minimum(tgt[kd], thr - 0.03))
        f = (f * (1 - mask_w) + tgt * mask_w).astype(np.float32)
        log(f"author masks: {float((mask_w > 0.5).mean()) * 100:.2f}% of cells")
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
    belt = np.exp(-(km / 230.0) ** 2) * 5600 * np.clip(cr, 0, 1.2) * (0.25 + 0.75 * seg) * fade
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
    sea_floor = sea_floor + trench + arc_h + arch_trench

    # land
    interior = np.clip(cont / 0.6, 0, 1)
    land_e = (40 + 380 * interior + 260 * detail + 220 * (tex - 0.35) * interior
              + upl_cc + upl_oc + 0.6 * rift + upl_int * (0.8 + 0.2 * rough))
    # old eroded orogens: low rounded ridges along fossil sutures (ridged noise belts)
    old_env = np.clip((ridged - 0.62) / 0.2, 0, 1) * np.clip((interior - 0.15) / 0.3, 0, 1)
    old_env = blur(old_env, 3.0)
    old_oro = old_env > 0.25
    land_e += old_env * 1300 * mtex
    # uplifted belts are land even where the land field dipped (no sea-level holes in ranges)
    raised = (upl_cc + upl_oc + upl_int) > 500 * np.clip(-cont / 0.25, 0, 1.0) + 250
    is_land = (cont > 0) | (raised & (cont > -0.25))
    elev = np.where(is_land, np.maximum(land_e, 3), np.minimum(sea_floor, -5)).astype(np.float32)
    # arcs may break the surface even where the land field says sea
    elev = np.where((cont <= 0) & (sea_floor > 0), sea_floor, elev)
    # cap to gravity-scaled maximum (~7.4 km)
    elev = np.clip(elev, -10500, 7400 + 300 * detail)
    log("relief")

    # ------------------------------------------------------------- hotspots
    from .. import volcanic
    nz = noise.fbm(pts, 260.0, 3, 2.0, 0.5, 301.0, perm, False).astype(np.float32)
    elev6, swell, chains, vstats = volcanic.build(
        elev.reshape(shape), xyz, nz.reshape(shape), p1.reshape(shape), omega,
        lat_deg.reshape(shape).astype(np.float32), R, np.random.default_rng(seed + 7))
    bump = elev6.reshape(-1) - elev - swell.reshape(-1)   # volcanic edifice relief
    elev = np.clip(elev6.reshape(-1), -10500, 7500)
    del nz, elev6
    log(f"volcanics {vstats}")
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
    f_l = np.maximum(t * t * (3 - 2 * t), np.clip(bump / 1500.0, 0, 1))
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

    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "elevation.npy", elev.reshape(shape))
    np.save(OUT / "plate.npy", p1.reshape(shape).astype(np.uint8))
    np.save(OUT / "boundary.npy", btype_near.reshape(shape))
    np.save(OUT / "province.npy", prov.reshape(shape))
    np.save(OUT / "ice.npy", ice.reshape(shape))
    np.save(OUT / "temperature.npy", t_mean.astype(np.float32).reshape(shape))
    np.save(OUT / "lake_district.npy", lake_w.reshape(shape))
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
            "id": k, "major": bool(k < 8),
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
