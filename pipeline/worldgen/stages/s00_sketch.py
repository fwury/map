"""Stage 0 — digitise the author's continent sketch onto the cube-sphere.

Input : reference/continent-sketch-v1.jpg (equirectangular, x: -180..180, y: +90..-90)
Output: build/stages/s00/{land.npy, elevation.npy}  CubeFields of shape (6, N, N)

This is a *faithful import* of a rough sketch, not a world design. The colour ramp
of the sketch (green -> yellow -> pink/brown) is read as a crude relief proxy; ocean
depth is faked from distance to coast. Stage 1 replaces all of this with a
tectonics-driven design.
"""
from __future__ import annotations

import json

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from .. import sphere
from ..planet import BUILD, ROOT, load_planet

SKETCH = ROOT / "reference" / "continent-sketch-v1.jpg"
OUT = BUILD / "stages" / "s00"


def classify_sketch(rgb: np.ndarray):
    """Return (land_soft in 0..1, relief_t in 0..1) at sketch resolution."""
    r, g, b = (rgb[..., i].astype(np.float64) for i in range(3))
    # Ocean in the sketch is light blue / white; land is green, yellow or pink-brown.
    land = ((g - b) > 6) | ((r - b) > 10)
    land = ndi.median_filter(land.astype(np.uint8), 5).astype(bool)
    # Drop specks smaller than ~6 px (JPEG / outline noise) but keep real islets.
    lab, n = ndi.label(land)
    sizes = ndi.sum(land, lab, range(1, n + 1))
    land &= np.isin(lab, 1 + np.flatnonzero(sizes >= 6))
    soft = ndi.gaussian_filter(land.astype(np.float64), 1.0, mode=("nearest", "wrap"))
    # Relief proxy: green (r<g) low, yellow mid, pink/brown (r>g) high.
    t = np.clip((r - g + 35.0) / 65.0, 0, 1)
    t = ndi.gaussian_filter(np.where(land, t, 0.0), 2.0, mode=("nearest", "wrap"))
    return soft, t, land


def ocean_depth_from_coast(land: np.ndarray, km_per_px_eq: float):
    """Fake bathymetry: shelf near coasts, slope, abyssal plain."""
    h, w = land.shape
    lat = 90.0 - (np.arange(h) + 0.5) / h * 180.0
    # distance transform in pixel units, roughly corrected for latitude by
    # sampling (good enough for a preview)
    dist_px = ndi.distance_transform_edt(~land)
    coslat = np.clip(np.cos(np.radians(lat)), 0.2, 1)[:, None]
    d_km = dist_px * km_per_px_eq * (0.5 + 0.5 * coslat)
    shelf = -60 - 140 * np.clip(d_km / 120.0, 0, 1)
    slope = np.clip((d_km - 120.0) / 380.0, 0, 1)
    depth = shelf + slope**0.8 * (-4300 - shelf)
    return depth


def run(n: int = 1024) -> dict:
    planet = load_planet()
    rgb = np.asarray(Image.open(SKETCH).convert("RGB"))
    h, w = rgb.shape[:2]
    soft, relief_t, land_hard = classify_sketch(rgb)
    km_per_px_eq = planet.circumference_km / w

    depth = ocean_depth_from_coast(land_hard, km_per_px_eq)
    elev_land = 15 + 3200.0 * relief_t**1.6
    elev = np.where(land_hard, elev_land, depth)
    elev = ndi.gaussian_filter(elev, 0.7, mode=("nearest", "wrap"))

    land_c = sphere.equirect_to_cube(soft, n)
    elev_c = sphere.equirect_to_cube(elev, n)
    # make elevation sign agree with the smooth coastline
    is_land = land_c >= 0.5
    elev_c = np.where(is_land, np.maximum(elev_c, 5 + 40 * (land_c - 0.5)),
                      np.minimum(elev_c, -20 - 80 * (0.5 - land_c)))

    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "land.npy", land_c.astype(np.float32))
    np.save(OUT / "elevation.npy", elev_c.astype(np.float32))

    area = sphere.cube_cell_area(n)[None].repeat(6, 0)
    stats = {
        "stage": "s00_sketch",
        "cube_n": n,
        "km_per_cell_approx": round(planet.circumference_km / (4 * n), 2),
        "land_fraction_area": round(float((area * is_land).sum() / area.sum()), 4),
        "sketch_size": [w, h],
    }
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2))
    return stats
