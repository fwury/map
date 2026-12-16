"""Export CubeFields as viewer tile pyramids (Cesium GeographicTilingScheme).

Level z has 2*2^z x 2^z tiles of TILE px; tile (x, y) has y = 0 at the north.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

TILE = 256

# Palette modelled on Google Maps' terrain style: mint lowlands, pale grey-white
# highlands, flat light-cyan water; relief carried mostly by slope shading.
LAND_STOPS = [
    (0, (192, 235, 209)), (600, (198, 236, 212)), (1500, (214, 237, 220)),
    (2500, (232, 239, 230)), (3500, (242, 243, 238)), (5000, (249, 249, 247)), (9000, (252, 252, 252)),
]
SEA_STOPS = [
    (0, (128, 216, 236)), (-200, (112, 210, 233)), (-2000, (100, 202, 229)),
    (-6000, (90, 194, 224)), (-11000, (82, 186, 220)),
]


def _ramp(v, stops):
    xs = np.array([s[0] for s in stops], dtype=np.float64)
    cs = np.array([s[1] for s in stops], dtype=np.float64)
    order = np.argsort(xs)
    xs, cs = xs[order], cs[order]
    return np.stack([np.interp(v, xs, cs[:, i]) for i in range(3)], axis=-1)


def hillshade(elev, radius_km, azimuth=315.0, altitude=40.0, z=1.0):
    h, w = elev.shape
    lat = np.radians(90.0 - (np.arange(h) + 0.5) / h * 180.0)
    dy = np.pi * radius_km * 1000.0 / h
    dx = 2 * np.pi * radius_km * 1000.0 / w * np.clip(np.cos(lat), 0.05, 1)[:, None]
    gy, gx = np.gradient(elev * z)
    gx = gx / dx
    gy = -gy / dy  # row index increases southward
    az = np.radians(azimuth)
    alt = np.radians(altitude)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    return np.clip(shade, 0, 1)


TUNDRA = np.array([226, 230, 222.0])


def cold_factor(temp_c):
    """0 for temperate land, 1 for cold tundra / polar desert (mean annual temp)."""
    return np.clip((4.0 - temp_c) / 12.0, 0, 1)


def encode_ice_temp(ice, temp_c):
    """Blue channel of the elevation tiles: ice class * 64 + (mean temp + 40 degC, 0-63)."""
    return (ice.astype(np.uint8) * 64 + np.clip(np.round(temp_c + 40), 0, 63).astype(np.uint8)).astype(np.uint8)


def render_relief(elev, land, radius_km, ice=None, z=7.0, temp=None):
    """Terrain-style tint + slope shading, RGB uint8. ice: 0 none, 1 sheet, 2 glacier, 3 sea ice."""
    col = np.where(land[..., None], _ramp(elev, LAND_STOPS), _ramp(elev, SEA_STOPS))
    if temp is not None:   # cold land fades to pale tundra, so ice margins are not green-to-white jumps
        k = (cold_factor(temp) * 0.85 * land)[..., None]
        col = col * (1 - k) + TUNDRA * k
    if ice is not None:
        col = np.where((ice == 1)[..., None] | (ice == 2)[..., None], np.array([250, 251, 252.0]), col)
        col = np.where((ice == 3)[..., None], np.array([236, 243, 247.0]), col)
    hs = hillshade(np.where(land, elev, 0), radius_km, altitude=45.0, z=z)
    flat = np.sin(np.radians(45.0))
    dark = np.clip(flat - hs, 0, 1) / flat          # shadowed slopes
    lite = np.clip(hs - flat, 0, 1) / (1 - flat)     # sunlit slopes
    shade_col = np.array([96, 112, 104.0])           # grey-green shadow tone
    col = col * (1 - 0.85 * dark[..., None]) + shade_col * (0.85 * dark[..., None])
    col = col + (255 - col) * (0.35 * lite[..., None])
    return np.clip(col, 0, 255).astype(np.uint8)


def encode_elevation_rg16(elev):
    """Metres as unsigned 16-bit with offset: h = R*256 + G - 32768; B = ice class * 64 + (mean annual temp + 40 C).
    Whole-metre precision is ample at T1 resolution and compresses far better
    than 0.1 m Terrain-RGB."""
    v = np.clip(np.round(elev) + 32768, 0, 65535).astype(np.uint32)
    z = np.zeros_like(v)
    return np.stack([v >> 8, v & 255, z], axis=-1).astype(np.uint8)


def write_pyramid(img: np.ndarray, out_dir: Path, max_z: int, fmt: str = "png",
                  quality: int = 88, resample=Image.LANCZOS):
    """img: (H, W[, C]) uint8 with W = 2*H = TILE*2*2^max_z."""
    h, w = img.shape[:2]
    assert w == TILE * 2 * 2**max_z and h * 2 == w, (w, h, max_z)
    base = Image.fromarray(img)
    count = 0
    for z in range(max_z, -1, -1):
        tw, th = TILE * 2 * 2**z, TILE * 2**z
        level = base if z == max_z else base.resize((tw, th), resample)
        for y in range(2**z):
            for x in range(2 * 2**z):
                tile = level.crop((x * TILE, y * TILE, (x + 1) * TILE, (y + 1) * TILE))
                p = out_dir / str(z) / str(x) / f"{y}.{fmt}"
                p.parent.mkdir(parents=True, exist_ok=True)
                if fmt == "jpg":
                    tile.save(p, quality=quality, optimize=True)
                else:
                    tile.save(p, optimize=True)
                count += 1
    return count


def write_manifest(path: Path, manifest: dict):
    path.write_text(json.dumps(manifest, indent=2))


def write_float_pyramid(field: np.ndarray, out_dir: Path, max_z: int, encode, aux=None) -> int:
    """Pyramid for scalar data: downsample by 2x2 mean in float, encode per level.
    aux: optional uint8 class grid stored in the blue channel (decimated)."""
    h, w = field.shape
    assert w == TILE * 2 * 2**max_z and h * 2 == w
    level = field.astype(np.float64)
    count = 0
    for z in range(max_z, -1, -1):
        rgb = encode(level)
        if aux is not None:
            rgb[..., 2] = aux
        for y in range(2**z):
            for x in range(2 * 2**z):
                tile = rgb[y * TILE:(y + 1) * TILE, x * TILE:(x + 1) * TILE]
                p = out_dir / str(z) / str(x) / f"{y}.png"
                p.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(tile).save(p, optimize=True)
                count += 1
        if z:
            level = level.reshape(level.shape[0] // 2, 2, level.shape[1] // 2, 2).mean(axis=(1, 3))
            if aux is not None:
                aux = aux[::2, ::2]
    return count
