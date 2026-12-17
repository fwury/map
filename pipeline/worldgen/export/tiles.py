"""Export CubeFields as viewer tile pyramids (Cesium GeographicTilingScheme).

Level z has 2*2^z x 2^z tiles of TILE px; tile (x, y) has y = 0 at the north.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

TILE = 256

# Palette modelled on Google Maps' terrain style: mint lowlands that stay green up
# the mountain sides, flat light-cyan water; relief carried mostly by slope shading.
# Bare rock and snow come from temperature (with lapse rate), not from height alone,
# so only the cold high ground is grey/white and the snowline rises towards the equator.
LAND_STOPS = [
    (0, (192, 235, 209)), (600, (196, 234, 208)), (1500, (203, 231, 206)),
    (2500, (208, 226, 204)), (4000, (212, 221, 206)), (9000, (214, 216, 210)),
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


WATER = np.array([52, 104, 146], np.uint8)             # lakes and rivers (satellite v1)
WATER_EPHEMERAL = (186, 172, 140)                      # dry-country wadis: pale sandy beds
TUNDRA = np.array([226, 230, 222.0])   # cold lowland
ROCK = np.array([206, 202, 196.0])     # bare ground above the tree line
SNOW = np.array([248, 249, 250.0])     # perennial snow on cold high ground


def cold_factor(temp_c):
    """0 at +4 degC mean annual, 1 at -6 degC and below (tree line ~0 degC)."""
    return np.clip((4.0 - temp_c) / 10.0, 0.0, 1.0)


def land_tint(col, elev, temp):
    """Cold land: tundra in lowlands, bare rock in highlands, snow where high and very cold.
    Keep in sync with viewer/src/detail/worker.ts."""
    k = (cold_factor(temp) * 0.9)[..., None]
    hk = np.clip((elev - 600.0) / 1400.0, 0, 1)[..., None]
    col = col * (1 - k) + (TUNDRA * (1 - hk) + ROCK * hk) * k
    ks = (np.clip((-6.0 - temp) / 4.0, 0, 1) * np.clip((elev - 500.0) / 1000.0, 0, 1))[..., None]
    return col * (1 - ks) + SNOW * ks


def encode_ice_temp(ice, temp_c):
    """Blue channel of the elevation tiles: ice class * 64 + (mean temp + 40 degC, 0-63)."""
    return (ice.astype(np.uint8) * 64 + np.clip(np.round(temp_c + 40), 0, 63).astype(np.uint8)).astype(np.uint8)


# "satellite v1" water: deep navy oceans, brighter shelves, turquoise in warm clear
# shallows; lakes and rivers a clear mid blue
SAT_SEA_STOPS = [
    (0, (50, 112, 150)), (-20, (46, 106, 146)), (-120, (36, 90, 136)), (-600, (28, 74, 122)),
    (-2500, (24, 62, 110)), (-6000, (19, 50, 96)), (-11000, (15, 40, 82)),
]
SAT_WATER = np.array([52, 104, 146], np.uint8)
SAT_WATER_EPHEMERAL = (176, 164, 132)
TURQ = np.array([64, 182, 196.0])


def sea_colour(elev, temp, special=None):
    col = _ramp(elev, SAT_SEA_STOPS)
    if temp is not None:   # warm clear shallows: turquoise over sand and reef
        k = (0.85 * np.clip((temp - 20.0) / 7.0, 0, 1) * np.exp(np.minimum(elev, 0) / 22.0))[..., None]
        if special is not None:
            k = np.maximum(k, (special == 2)[..., None] * 0.75 * np.exp(np.minimum(elev, 0) / 160.0)[..., None])
        col = col * (1 - k) + TURQ * k
    return col


def shade(col, hs, flat):
    """Relief shading shared with the deep-zoom renderer: shadowed slopes darken
    (multiplicative, so dark forest stays dark), sunlit ones lighten a little."""
    dark = np.clip(flat - hs, 0, 1) / flat
    lite = np.clip(hs - flat, 0, 1) / (1 - flat)
    col = col * (1 - 0.72 * dark[..., None])
    return col + (255 - col) * (0.28 * lite[..., None])


def render_relief(elev, land, radius_km, ice=None, z=7.0, temp=None, veg=None):
    """Tint + slope shading, RGB uint8. ice: 0 none, 1 sheet, 2 glacier, 3 sea ice.
    veg: Stage 7 fields (equirect) -> satellite-v1 look; otherwise the terrain palette."""
    if veg is not None:
        from . import veg as V
        lc = np.empty(elev.shape + (3,), np.float32)
        for r0 in range(0, elev.shape[0], 256):          # in row bands, to bound memory
            sl = slice(r0, r0 + 256)
            rip = veg.get("rip")
            lc[sl] = V.land_colour(veg["W"][sl], veg["B"][sl], veg["G"][sl], veg["tw"][sl], veg["tc"][sl],
                                   veg["soil_rgb"][sl], veg["special"][sl], None if rip is None else rip[sl])
        col = np.where(land[..., None], lc, sea_colour(elev, temp, veg["special"]))
    else:
        col = np.where(land[..., None], _ramp(elev, LAND_STOPS), _ramp(elev, SEA_STOPS))
        if temp is not None:   # cold land fades to pale tundra, so ice margins are not green-to-white jumps
            col = np.where(land[..., None], land_tint(col, elev, temp), col)
    if ice is not None:
        col = np.where((ice == 1)[..., None] | (ice == 2)[..., None], np.array([244, 247, 250.0]), col)
        col = np.where((ice == 3)[..., None], np.array([226, 236, 242.0]), col)
    hs = hillshade(np.where(land, elev, 0), radius_km, altitude=45.0, z=z)
    flat = np.sin(np.radians(45.0))
    if veg is not None:
        col = shade(col, hs, flat)
    else:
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
                  quality: int = 88, resample=Image.LANCZOS, overlay=None, min_z: int = 0):
    """img: (H, W[, C]) uint8 with W = 2*H = TILE*2*2^max_z.
    overlay(z, array) -> array: per-level drawing (e.g. rivers at that level's width)."""
    h, w = img.shape[:2]
    assert w == TILE * 2 * 2**max_z and h * 2 == w, (w, h, max_z)
    base = Image.fromarray(img)
    count = 0
    for z in range(max_z, min_z - 1, -1):
        tw, th = TILE * 2 * 2**z, TILE * 2**z
        level = base if z == max_z else base.resize((tw, th), resample)
        if overlay is not None:
            level = Image.fromarray(overlay(z, np.asarray(level).copy()))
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
