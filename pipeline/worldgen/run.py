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
from .stages import s00_sketch

MAX_Z = 4  # baked tile levels 0..4 -> 8192 px equirect master (~5.9 km/px at equator)


def git_rev() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       text=True).strip()
    except Exception:
        return "dev"


def export(out, planet):
    t0 = time.time()
    land_c = np.load(BUILD / "stages" / "s00" / "land.npy")
    elev_c = np.load(BUILD / "stages" / "s00" / "elevation.npy")
    width = tiles.TILE * 2 * 2**MAX_Z
    land = sphere.cube_to_equirect(land_c, width) >= 0.5
    elev = sphere.cube_to_equirect(elev_c, width)
    elev = np.where(land, np.maximum(elev, 1.0), np.minimum(elev, -1.0))
    print(f"  resampled to equirect {width}x{width//2} in {time.time()-t0:.1f}s")

    if out.exists():
        shutil.rmtree(out)
    (out / "tiles").mkdir(parents=True)
    relief = tiles.render_relief(elev, land, planet.radius_km)
    n1 = tiles.write_pyramid(relief, out / "tiles" / "relief", MAX_Z, fmt="jpg")
    n2 = tiles.write_float_pyramid(elev, out / "tiles" / "elevation", MAX_Z,
                                   tiles.encode_elevation_rg16)
    print(f"  wrote {n1} relief + {n2} elevation tiles in {time.time()-t0:.1f}s")

    # Inspect grid: small int16 elevation raster for click-to-inspect.
    iw = 2048
    small = elev.reshape(iw // 2, width // iw, iw, width // iw).mean(axis=(1, 3))
    (out / "inspect").mkdir()
    np.clip(np.round(small), -32768, 32767).astype("<i2").tofile(out / "inspect" / "elevation.i16")

    shutil.copy(ROOT / "reference" / "continent-sketch-v1.jpg", out / "sketch.jpg")
    notes = WORLD / "notes.geojson"
    if notes.exists():
        shutil.copy(notes, out / "notes.geojson")

    stats = json.loads((BUILD / "stages" / "s00" / "stats.json").read_text())
    manifest = {
        "build": git_rev(),
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "stage": 0,
        "stageName": "Foundations: sketch import",
        "planet": planet.summary(),
        "stats": stats,
        "tiles": {"tileSize": tiles.TILE, "maxZoom": MAX_Z, "scheme": "geographic"},
        "layers": [
            {"id": "relief", "name": "Shaded relief (sketch-derived)", "kind": "imagery",
             "url": "tiles/relief/{z}/{x}/{y}.jpg", "maxZoom": MAX_Z, "show": True},
            {"id": "sketch", "name": "Original sketch", "kind": "single",
             "url": "sketch.jpg", "show": False, "alpha": 0.7},
            {"id": "elevation", "name": "Elevation (terrain)", "kind": "terrain",
             "url": "tiles/elevation/{z}/{x}/{y}.png", "maxZoom": MAX_Z,
             "encoding": "rg16"},
        ],
        "inspect": {"elevation": {"url": "inspect/elevation.i16", "width": iw,
                                  "height": iw // 2, "type": "int16"}},
        "notes": "notes.geojson" if notes.exists() else None,
    }
    tiles.write_manifest(out / "manifest.json", manifest)
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(BUILD / "site-data"))
    ap.add_argument("--cube-n", type=int, default=1024)
    args = ap.parse_args()
    from pathlib import Path
    planet = load_planet()
    t0 = time.time()
    print("stage 0: sketch import")
    print(" ", s00_sketch.run(args.cube_n), f"({time.time()-t0:.1f}s)")
    print("export")
    m = export(Path(args.out), planet)
    print(f"done: build {m['build']} in {time.time()-t0:.1f}s -> {args.out}")


if __name__ == "__main__":
    main()
