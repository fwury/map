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

    # ----------------------------------------------------------------- save
    # Structural fields for Stage 2 (relief and bathymetry).
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / "struct.npz", seeds=seeds, omega=omega, buoyancy=buoyancy)
    for nm, arr, dt in (("p1", p1, np.uint8), ("p2", p2, np.uint8), ("gap", gap, np.float32),
                        ("conv", conv, np.float32), ("shear", shear, np.float32), ("btype", btype, np.uint8),
                        ("cont", cont, np.float32), ("crust_here", crust_here, bool), ("crust_far", crust_far, bool),
                        ("upl_int", upl_int, np.float32), ("arch_trench", arch_trench, np.float32),
                        ("mask_w", mask_w, np.float32), ("mask_sd", mask_sd, np.float32)):
        np.save(OUT / f"{nm}.npy", np.asarray(arr).astype(dt).reshape(shape))
    np.save(OUT / "plate.npy", p1.reshape(shape).astype(np.uint8))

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
    (OUT / "plates.json").write_text(json.dumps({"plates": plates}, indent=1))
    stats = {
        "stage": "s01_tectonics", "cube_n": n,
        "km_per_cell_approx": round(planet.circumference_km / (4 * n), 2),
        "plates": len(plates),
        "land_field_fraction": round(float((area * (cont > 0)).sum() / area.sum()), 4),
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2))
    log("saved")
    return stats
