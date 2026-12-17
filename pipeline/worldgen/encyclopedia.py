"""Writes a starter article for every named feature in the gazetteer that has no
article yet. Existing articles are never touched: once a file exists it belongs
to whoever edits it.

    python -m worldgen.encyclopedia [path/to/gazetteer.json]

Articles live in encyclopedia/ at the repository root (see its README).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from .planet import ROOT

ENC = ROOT / "encyclopedia"

FOLDER = {
    "ocean": "oceans-and-seas", "sea": "oceans-and-seas", "gulf": "oceans-and-seas", "bay": "oceans-and-seas",
    "lake": "lakes", "salt-lake": "lakes", "river": "rivers",
    "continent": "continents", "island": "islands", "islands": "islands",
    "mountains": "mountains", "peak": "mountains/summits", "plateau": "plateaus-and-basins", "basin": "plateaus-and-basins",
    "ice-sheet": "ice", "ice-cap": "ice",
    "desert": "regions", "rainforest": "regions", "savanna": "regions", "steppe": "regions", "taiga": "regions",
    "tundra": "regions", "scrubland": "regions", "forest": "regions", "marshes": "regions",
    "delta": "rivers/deltas",
}


def _hemi(lat, lon):
    ns = "northern" if lat >= 0 else "southern"
    a = abs(lat)
    band = ("equatorial" if a < 10 else "tropical" if a < 28 else "subtropical" if a < 38
            else "temperate" if a < 55 else "subpolar" if a < 66 else "polar")
    return ns, band


def _dir(path):
    """Compass direction of a label path (start -> end)."""
    (x0, y0), (x1, y1) = path[0], path[-1]
    dx = (x1 - x0) * math.cos(math.radians((y0 + y1) / 2))
    dy = y1 - y0
    ang = (math.degrees(math.atan2(dx, dy)) + 360) % 180          # 0 = north-south
    return ("north to south" if ang < 22.5 or ang >= 157.5 else
            "north-east to south-west" if ang < 67.5 else
            "east to west" if ang < 112.5 else "north-west to south-east")


def _link(fid, by, text=None):
    if fid in by:
        return f"[[{fid}|{text or by[fid]['name']}]]"
    return text or fid


def prose(f, by):
    k = f["kind"]
    lon, lat = f["anchor"]
    ns, band = _hemi(lat, lon)
    F = f.get("facts", {})
    cont = F.get("Continent")
    on = f" on {_link(cont, by, 'the Continent')}" if cont else ""
    run = f", running roughly {_dir(f['path'])}" if f.get("path") else ""
    area = F.get("Area")
    veg = F.get("Main vegetation")
    clim = ""
    if F.get("Mean temperature") and F.get("Annual precipitation"):
        clim = (f" The climate averages {F['Mean temperature']} over the year, with about "
                f"{F['Annual precipitation']} of precipitation.")
    vegs = f" The dominant cover is {veg.lower()}." if veg else ""
    name = f"**{f['name']}**"
    if k == "ocean":
        return (f"The {name} is one of the world's great oceans, centred in the {ns} {band} latitudes. "
                f"It covers about {area} with a mean depth of {F.get('Mean depth')} and soundings to {F.get('Max depth')}.")
    if k in ("sea", "gulf", "bay"):
        what = {"sea": "a sea", "gulf": "a gulf", "bay": "a bay"}[k]
        return (f"The {name} is {what} of the {ns} {band} latitudes, covering about {area}. "
                f"Its mean depth is {F.get('Mean depth')}, reaching {F.get('Max depth')} at its deepest.")
    if k in ("lake", "salt-lake"):
        return (f"The {name} is a {F.get('Type', 'lake').lower()} of about {area} in the {ns} {band} latitudes. "
                f"Its surface lies at {F.get('Surface elevation')} and it is up to {F.get('Max depth')} deep. "
                f"Rivers bring in about {F.get('Inflow')}; outflow: {F.get('Outflow')}.")
    if k == "river":
        return (f"The {name} is a major river of the {ns} {band} latitudes, about {F.get('Length')} long. "
                f"It drains a basin of {F.get('Drainage basin')} and carries about {F.get('Discharge at mouth')} "
                f"at its mouth ({F.get('Mouth')}).")
    if k == "continent":
        return (f"The {name} is one of the world's continents, covering about {area}. "
                f"Its highest point reaches {F.get('Highest point')} and its mean elevation is {F.get('Mean elevation')}."
                + vegs + clim)
    if k == "island":
        return f"The {name} is an island of about {area}{on}, in the {ns} {band} latitudes{run}. " \
               f"It rises to {F.get('Highest point')}." + vegs + clim
    if k == "islands":
        return f"The {name} are a group of {F.get('Islands')} islands with a combined land area of {F.get('Land area')}, " \
               f"in the {ns} {band} latitudes{run}." + vegs + clim
    if k == "mountains":
        return (f"The {name} are a mountain range{on} in the {ns} {band} latitudes, about {F.get('Length')} long{run}. "
                f"The highest summit reaches {F.get('Highest summit')}." + vegs + clim)
    if k == "peak":
        rng = F.get("Range")
        return f"The {name} is the highest summit of the {_link(rng, by, 'Mountains')}, at {F.get('Elevation')}."
    if k == "plateau":
        return f"The {name} is a high plateau{on} of about {area}, with a mean elevation of {F.get('Mean elevation')}." + vegs + clim
    if k == "basin":
        return (f"The {name} is a closed basin{on} of about {area} whose rivers never reach the sea. "
                f"Its lowest point lies at {F.get('Lowest point')}." + vegs + clim)
    if k in ("ice-sheet", "ice-cap"):
        what = "an ice sheet" if k == "ice-sheet" else "an ice cap"
        return f"The {name} is {what}{on} of about {area}, rising to {F.get('Highest point')}." + clim
    if k == "delta":
        return f"The {name} is a river delta where a river of {F.get('River discharge', 'large flow')} spreads into " \
               f"{F.get('Channels', 'several')} channels before reaching the sea."
    # biome regions
    part = F.get("Part of")
    po = f" It forms part of the larger {_link(part, by)}." if part else ""
    what = {"desert": "a desert", "rainforest": "a rainforest", "savanna": "a savanna", "steppe": "a steppe",
            "taiga": "a belt of boreal forest", "tundra": "a tundra", "scrubland": "a scrubland",
            "forest": "a forest region", "marshes": "a wetland"}.get(k, "a region")
    return f"The {name} is {what}{on} of about {area} in the {ns} {band} latitudes{run}." + po + vegs + clim


def stub(f, by):
    fm = ["---", f"id: {f['id']}", f"title: {f['name']}", f"type: {f['type']}", f"feature: {f['id']}", "---", ""]
    return "\n".join(fm) + prose(f, by) + "\n"


def wanted(f):
    if f["cat"] != "poi":
        return True
    return f["kind"] in ("delta", "peak")


def existing_ids():
    ids = set()
    for p in ENC.rglob("*.md"):
        head = p.read_text(encoding="utf-8").split("---", 2)
        if len(head) >= 3:
            for line in head[1].splitlines():
                if line.startswith("id:"):
                    ids.add(line[3:].strip())
    return ids


def main(path=None):
    path = Path(path) if path else ROOT / "viewer" / "public" / "data" / "gazetteer.json"
    feats = json.loads(path.read_text())["features"]
    by = {f["id"]: f for f in feats}
    have = existing_ids()
    n = 0
    for f in feats:
        if not wanted(f) or f["id"] in have:
            continue
        d = ENC / "geography" / FOLDER.get(f["kind"], "other")
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{f['id']}.md").write_text(stub(f, by), encoding="utf-8")
        n += 1
    orphans = sorted(have - set(by))
    print(f"encyclopedia: {n} new stubs, {len(have)} existing articles")
    geo = [i for i in orphans if (ENC / "geography").exists() and any((ENC / "geography").rglob(f"{i}.md"))]
    if geo:
        print(f"  {len(geo)} geography articles no longer match a feature: {', '.join(geo[:10])}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
