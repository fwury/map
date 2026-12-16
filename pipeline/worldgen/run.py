"""Pipeline entry point.

    python -m worldgen.run            # run all implemented stages + export
    python -m worldgen.run --out DIR  # where the viewer data goes
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import time

import numpy as np

from . import sphere
from .export import tiles
from .planet import BUILD, ROOT, WORLD, load_planet
from PIL import Image

from .stages import s00_sketch, s01_tectonics

MAX_Z = 4  # baked tile levels 0..4 -> 8192 px equirect master (~5.9 km/px at equator)


def git_rev() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       text=True).strip()
    except Exception:
        return "dev"


PLATE_COLORS = None


def _palette(k, seed=5):
    rng = np.random.default_rng(seed)
    hues = (np.arange(k) * 0.61803398875 + rng.random()) % 1.0
    import colorsys
    return np.array([colorsys.hsv_to_rgb(h, 0.55, 0.95) for h in hues]) * 255


PROVINCE_COLORS = np.array([
    (24, 48, 96), (90, 170, 220), (10, 14, 40), (120, 190, 215), (230, 70, 60),
    (200, 90, 40), (180, 120, 200), (250, 200, 40), (150, 110, 70), (160, 200, 120),
    (255, 120, 170), (120, 150, 100),
], dtype=np.uint8)
BOUNDARY_COLORS = {1: (255, 60, 50), 2: (60, 200, 255), 3: (120, 255, 120)}


def export(out, planet):
    from .stages.s01_tectonics import BOUNDARY_TYPES, PROVINCES
    t0 = time.time()
    S = BUILD / "stages" / "s01"
    elev_c = np.load(S / "elevation.npy")
    width = tiles.TILE * 2 * 2**MAX_Z
    elev = sphere.cube_to_equirect(elev_c, width)
    land = elev > 0
    plate = sphere.cube_to_equirect_nearest(np.load(S / "plate.npy"), width)
    prov = sphere.cube_to_equirect_nearest(np.load(S / "province.npy"), width)
    bnd = sphere.cube_to_equirect_nearest(np.load(S / "boundary.npy"), width)
    ice = sphere.cube_to_equirect_nearest(np.load(S / "ice.npy"), width)
    temp = sphere.cube_to_equirect(np.load(S / "temperature.npy"), width)
    print(f"  resampled to equirect {width}x{width//2} in {time.time()-t0:.1f}s")

    if out.exists():
        shutil.rmtree(out)
    (out / "tiles").mkdir(parents=True)
    relief = tiles.render_relief(elev, land, planet.radius_km, ice, temp=temp)
    tiles.write_pyramid(relief, out / "tiles" / "relief", MAX_Z, fmt="jpg")
    tiles.write_float_pyramid(elev, out / "tiles" / "elevation", MAX_Z, tiles.encode_elevation_rg16,
                              aux=tiles.encode_ice_temp(ice, temp))

    # plates overlay (RGBA): tinted plates, boundaries coloured by type
    pal = _palette(int(plate.max()) + 1).astype(np.uint8)
    rgba = np.zeros(plate.shape + (4,), np.uint8)
    rgba[..., :3] = pal[plate]
    rgba[..., 3] = 90
    for k, c in BOUNDARY_COLORS.items():
        m = bnd == k
        rgba[m, :3] = c
        rgba[m, 3] = 255
    tiles.write_pyramid(rgba, out / "tiles" / "plates", MAX_Z, fmt="png", resample=Image.NEAREST)
    # provinces overlay
    rgba = np.zeros(prov.shape + (4,), np.uint8)
    rgba[..., :3] = PROVINCE_COLORS[prov]
    rgba[..., 3] = 200
    tiles.write_pyramid(rgba, out / "tiles" / "provinces", MAX_Z, fmt="png", resample=Image.NEAREST)
    print(f"  wrote tiles in {time.time()-t0:.1f}s")

    iw = 2048
    f = width // iw
    (out / "inspect").mkdir()
    small = elev.reshape(iw // 2, f, iw, f).mean(axis=(1, 3))
    np.clip(np.round(small), -32768, 32767).astype("<i2").tofile(out / "inspect" / "elevation.i16")
    plate[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "plate.u8")
    prov[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "province.u8")
    ice[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "ice.u8")
    # boundary type within ~50 km: dilate before decimating so thin lines survive
    from scipy import ndimage as ndi
    bd = ndi.maximum_filter(bnd, size=f * 2 + 1)
    bd[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "boundary.u8")

    # glacial lake districts for the deep-zoom renderer (weight 0..255)
    lk = sphere.cube_to_equirect(np.load(S / "lake_district.npy"), iw)
    Image.fromarray(np.clip(lk * 255 + 0.5, 0, 255).astype(np.uint8)).save(out / "lakes.png")
    shutil.copy(ROOT / "reference" / "continent-sketch-v1.jpg", out / "sketch.jpg")
    shutil.copy(S / "plates.json", out / "plates.json")
    notes = WORLD / "notes.geojson"
    if notes.exists():
        shutil.copy(notes, out / "notes.geojson")

    stats = json.loads((S / "stats.json").read_text())
    pdata = json.loads((S / "plates.json").read_text())
    grid = {"width": iw, "height": iw // 2}
    manifest = {
        "build": git_rev(),
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "stage": 1,
        "stageName": "Continents & tectonics (structural relief, pre-erosion)",
        "planet": planet.summary(),
        "stats": stats,
        "tiles": {"tileSize": tiles.TILE, "maxZoom": MAX_Z, "scheme": "geographic"},
        "layers": [
            {"id": "relief", "name": "Shaded relief (structural)", "kind": "imagery",
             "url": "tiles/relief/{z}/{x}/{y}.jpg", "maxZoom": MAX_Z, "show": True,
             "refine": "relief"},
            {"id": "plates", "name": "Tectonic plates & boundaries", "kind": "imagery",
             "url": "tiles/plates/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
             "legend": [["Convergent", "#ff3c32"], ["Divergent", "#3cc8ff"], ["Transform", "#78ff78"]]},
            {"id": "provinces", "name": "Geologic provinces", "kind": "imagery",
             "url": "tiles/provinces/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False, "alpha": 0.75,
             "legend": [[n, "#%02x%02x%02x" % tuple(PROVINCE_COLORS[i])] for i, n in enumerate(PROVINCES)]},
            {"id": "sketch", "name": "Original sketch (v1)", "kind": "single",
             "url": "sketch.jpg", "show": False, "alpha": 0.6},
            {"id": "elevation", "name": "Elevation (terrain)", "kind": "terrain",
             "url": "tiles/elevation/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "encoding": "rg16", "detailMaxZoom": 13,
             "lakes": "lakes.png"},
        ],
        "inspect": {
            "elevation": {"url": "inspect/elevation.i16", "type": "int16", **grid},
            "plate": {"url": "inspect/plate.u8", "type": "uint8", **grid},
            "province": {"url": "inspect/province.u8", "type": "uint8", **grid, "labels": PROVINCES},
            "ice": {"url": "inspect/ice.u8", "type": "uint8", **grid,
                    "labels": ["none", "Ice sheet", "Glacier / ice cap", "Sea ice (perennial)"]},
            "boundary": {"url": "inspect/boundary.u8", "type": "uint8", **grid, "labels": BOUNDARY_TYPES},
        },
        "plates": "plates.json",
        "plateCount": len(pdata["plates"]),
        "notes": "notes.geojson" if notes.exists() else None,
    }
    tiles.write_manifest(out / "manifest.json", manifest)
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(BUILD / "site-data"))
    ap.add_argument("--cube-n", type=int, default=2048)
    args = ap.parse_args()
    from pathlib import Path
    planet = load_planet()
    t0 = time.time()
    print("stage 1: continents & tectonics")
    st = s01_tectonics.run(args.cube_n)
    print("  land fraction", st["land_fraction_area"], f"({time.time()-t0:.1f}s)")
    print("export")
    m = export(Path(args.out), planet)
    print(f"done: build {m['build']} in {time.time()-t0:.1f}s -> {args.out}")


if __name__ == "__main__":
    main()
