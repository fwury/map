"""Author-drawn land/sea masks (world/landmass/masks.yaml).

A mask is an edited screenshot of the map: land and sea are told apart by colour,
the drawn coastline becomes a signed distance field, and inside the mask's
footprint that field replaces the generated land field. Relief, sea depth and
shelves still come from the generator, so the author's coastline is used exactly
while the terrain stays procedural.
"""
from __future__ import annotations

import numpy as np
import yaml
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from .planet import ROOT, WORLD


def classify(rgb: np.ndarray):
    """(land, known) from an RGB screenshot of the terrain-style map. Works for the
    viewer palette and for recoloured edits: water is cyan/blue (blue >= green),
    land is green/beige/white-ish with blue clearly below green."""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    sea = (b - g >= -1) & (b - r > 12) & (b > 150)
    land = (g - b > 10) | ((r > 225) & (g > 225) & (b > 225) & (b - r < 8))   # incl. snow/ice
    land &= ~sea
    return land, sea | land


def _by_outline(img, land, known, valid):
    """The author's thin dark coastline stroke is the authority: split the image into
    regions bounded by the stroke and give each region its majority colour class.
    Painted-over leftovers (land colour, no stroke around them) then follow the sea
    region they sit in. Graticule lines and excluded areas act as extra walls."""
    s = img.astype(int).sum(axis=2)
    stroke = (s < 560) | ~valid
    barrier = ndi.binary_dilation(stroke, iterations=2)   # seal small gaps in the stroke
    lab, n = ndi.label(~barrier)
    nl = np.bincount(lab.ravel(), weights=(land & known & ~barrier).ravel(), minlength=n + 1)
    ns = np.bincount(lab.ravel(), weights=(~land & known & ~barrier).ravel(), minlength=n + 1)
    frac = nl / np.maximum(nl + ns, 1)
    # clear regions take their majority; mixed ones (a leak in the stroke joined
    # land and sea) keep per-pixel colours
    out = np.where(frac[lab] > 0.75, True, np.where(frac[lab] < 0.25, False, land))
    k = (lab > 0) & ((nl + ns)[lab] > 0)
    return out, k


def land_mask(cfg):
    """Final boolean land mask of a mask image (for checks and previews)."""
    sd, _ = _load(cfg)
    return sd > 0


def _load(cfg):
    img = np.asarray(Image.open(ROOT / cfg["image"]).convert("RGB"))
    h, w = img.shape[:2]
    land, known = classify(img)
    # pure magenta = "not part of the edit": the generator decides there
    valid = ~((img[..., 0] > 200) & (img[..., 1] < 60) & (img[..., 2] > 200))
    for poly in cfg.get("exclude_polygons", []):
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).polygon([tuple(p) for p in poly], fill=1)
        valid &= ~np.asarray(m, bool)
    if cfg.get("outline_defines_coast"):
        land, known = _by_outline(img, land, known, valid)
    known &= valid
    # unknown pixels (coastline strokes, labels, graticule lines) take the nearest known class
    _, (iy, ix) = ndi.distance_transform_edt(~known, return_indices=True)
    land = land[iy, ix]
    sd = np.where(land, ndi.distance_transform_edt(land), -ndi.distance_transform_edt(~land)).astype(np.float32)
    # weight: 1 inside, fading to 0 over feather_px towards the image border / excluded parts
    v = valid.copy()
    v[0, :] = v[-1, :] = v[:, 0] = v[:, -1] = False
    wgt = np.clip(ndi.distance_transform_edt(v) / float(cfg.get("feather_px", 40)), 0, 1).astype(np.float32)
    return sd, wgt


def apply(lat_deg: np.ndarray, lon_deg: np.ndarray, radius_km: float):
    """Returns (weight, signed_distance_km, roughen_km) at the given points (0 weight
    outside all masks). signed distance: + on land, - at sea. roughen_km: amplitude of
    fractal coast noise the caller adds (for masks drawn on coarse screenshots).
    keep: the mask's sea keeps the generator's depth (only forced below sea level, with
    a shelf around the mask's land), so edits leave no seams in the sea floor."""
    path = WORLD / "landmass" / "masks.yaml"
    n = len(lat_deg)
    weight = np.zeros(n, np.float32)
    sd_km = np.zeros(n, np.float32)
    rough = np.zeros(n, np.float32)
    keep = np.zeros(n, bool)
    if not path.exists():
        return weight, sd_km, rough, keep
    for cfg in yaml.safe_load(path.read_text()) or []:
        sd, wgt = _load(cfg)
        h, w = sd.shape
        x = (lon_deg - cfg["lon_left"]) * cfg["px_per_deg_lon"]
        y = cfg["y_equator"] - lat_deg * cfg["px_per_deg_lat"]
        inside = (x >= 0) & (x <= w - 1) & (y >= 0) & (y <= h - 1)
        if not inside.any():
            continue
        coords = np.stack([y[inside], x[inside]])
        wi = ndi.map_coordinates(wgt, coords, order=1)
        km_per_px = radius_km * np.pi / 180.0 / cfg["px_per_deg_lat"]
        si = ndi.map_coordinates(sd, coords, order=1) * km_per_px
        cur = weight[inside]
        take = wi > cur
        idx = np.flatnonzero(inside)[take]
        weight[idx] = wi[take]
        sd_km[idx] = si[take]
        rough[idx] = float(cfg.get("roughen_km", 0.0))
        keep[idx] = cfg.get("sea", "") == "keep_depth"
    return weight, sd_km, rough, keep
