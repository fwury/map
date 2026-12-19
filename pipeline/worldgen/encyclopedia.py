"""Writes a starter article for every named feature in the gazetteer that has no
article yet. Existing articles are never touched: once a file exists it belongs
to whoever edits it.

    python -m worldgen.encyclopedia                      # add stubs for new features
    python -m worldgen.encyclopedia trash ID [ID ...]    # move articles to encyclopedia/trash/
    python -m worldgen.encyclopedia trash --kind island --below 5000
                                                         # every island article under 5,000 km2
    python -m worldgen.encyclopedia restore ID [ID ...]  # move them back

Articles live in encyclopedia/ at the repository root (see its README). A file
in encyclopedia/trash/ hides its feature from the map and the encyclopedia but
keeps the text; moving it back out (by hand or with `restore`) brings it back.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

from .planet import ROOT

ENC = ROOT / "encyclopedia"
TRASH = ENC / "trash"

FOLDER = {
    "ocean": "oceans-and-seas", "sea": "oceans-and-seas", "gulf": "oceans-and-seas", "bay": "oceans-and-seas",
    "lake": "lakes", "salt-lake": "lakes", "river": "rivers",
    "continent": "continents", "island": "islands", "islands": "islands",
    "mountains": "mountains", "peak": "mountains/summits", "plateau": "plateaus-and-basins", "basin": "plateaus-and-basins",
    "ice-sheet": "ice", "ice-cap": "ice",
    "desert": "regions", "rainforest": "regions", "savanna": "regions", "steppe": "regions", "taiga": "regions",
    "tundra": "regions", "scrubland": "regions", "forest": "regions", "marshes": "regions",
    "delta": "rivers/deltas",
    "volcano": "volcanoes", "volcanic-field": "volcanoes",
}


LORE_FILES = ("landscapes.md", "magical-biomes.md", "biomes-and-geography.md")
GROUP_FOLDER = {"landscape": "wonders/natural", "magic": "wonders/magical", "human": "wonders/shaped"}


def _norm(name):
    t = re.sub(r"[^a-z0-9]", "", name.lower())
    return t[:-1] if t.endswith("s") else t


_LORE = None
ALIAS = {"Basalt Cliff Country": "Basalt Cliff and Lava-River Country"}
PLACEHOLDER: dict[str, str] = {}


def lore(name):
    """The user's own description of a place, from docs/lore/, matched by name."""
    global _LORE
    if _LORE is None:
        _LORE = {}
        for fn in LORE_FILES:
            p = ROOT / "docs" / "lore" / fn
            if not p.exists():
                continue
            for m in re.finditer(r"^\*\*(.+?)\.\*\*\s*(.+)$", p.read_text(encoding="utf-8"), re.M):
                _LORE.setdefault(_norm(m.group(1)), m.group(2).strip())
    k = _norm(ALIAS.get(name, name))
    if k in _LORE:
        return _LORE[k]
    for key, text in _LORE.items():                 # "Thousand Falls Escarpment" -> "Thousand Falls"
        if len(key) > 6 and (k.startswith(key) or key.startswith(k)):
            return text
    return None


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
    """A link to another article. A bare [[id]] shows the article's current title, so it
    follows renames; text is kept only when it says something other than the name."""
    if fid in by:
        name = by[fid]["name"]
        if not text or text == name:
            return f"[[{fid}]]"
        if text.lower() == f"the {name}".lower():
            return f"{text[:4]}[[{fid}]]"
        return f"[[{fid}|{text}]]"
    return text or fid


def prose(f, by):
    k = f["kind"]
    lon, lat = f["anchor"]
    ns, band = _hemi(lat, lon)
    F = f.get("facts", {})
    cont = F.get("Continent")
    on = (f" on {'the ' if by.get(cont, {}).get('name') == 'Continent' else ''}{_link(cont, by)}"
          if cont else "")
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
        return f"The {name} is the highest summit of the {_link(rng, by)}, at {F.get('Elevation')}."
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
    if k in ("wonder", "magic"):
        text = lore(f["name"])
        where = f" It lies in the {ns} {band} latitudes."
        if text is None:
            text = PLACEHOLDER.get(f["name"])
        if text is None:
            text = f"The {f['name']} is a {f['type'].lower()}. Its description has not been written yet."
        return text + where
    if k == "volcano":
        t = f.get("type", "Volcano").lower()
        act = F.get("Activity", "").lower()
        state = {"active": "It is active: it steams constantly and has erupted within living memory.",
                 "dormant": "It is dormant: quiet for centuries, but not dead.",
                 "extinct": "It is extinct, its fires long cold and its slopes cut by gullies."}.get(act, "")
        t = "caldera volcano" if t == "caldera" else t
        where = "an island volcano" if F.get("Setting") else f"a {t}"
        cal = f" Its summit collapsed into a caldera about {F['Caldera diameter'][1:]} across" + \
            (", now holding a crater lake." if F.get("Crater lake") else ".") if F.get("Caldera diameter") else ""
        orig = {"Subduction arc": "It stands on a volcanic arc above a subducting plate.",
                "Hotspot": "It was built by a mantle hotspot beneath the moving plate.",
                "Oceanic island": "It rose from the deep sea floor as a lone volcanic island."}.get(F.get("Origin"), "")
        if where == "an island volcano":
            where = f"an island {t}"
        return f"The {name} is {where} in the {ns} {band} latitudes, rising to {F.get('Summit elevation')}.{cal} " \
               f"{orig} {state}".strip()
    if k == "volcanic-field":
        return (f"The {name} is a field of {F.get('Cinder cones')} small cinder cones and lava flows spread over "
                f"{F.get('Extent')} of a continental rift in the {ns} {band} latitudes. "
                f"Each cone grew in a single eruption; new ones still appear."
                + (" The field is active." if F.get("Activity") == "Active" else ""))
    if k in ("city", "town"):
        setting = {"Market town": "a market centre", "River port": "a river port", "Confluence": "a city where two rivers meet",
                   "Seaport": "a seaport", "River-mouth port": "a port at a river mouth", "Lake port": "a lake port",
                   "Oasis": "an oasis city", "Pass town": "a city guarding a mountain pass",
                   "Mana well": "a city over a mana well", "Highland town": "a highland city"}.get(F.get("Setting"), "a city")
        riv = F.get("River")
        on_r = f" on the {_link(riv, by)}" if riv else ""
        live = {"Rain-fed farming": "rain-fed fields", "Wet-rice farming": "wet-rice paddies",
                "Irrigated farming": "irrigated fields", "Herding": "herding country", "Foraging": "foraging lands",
                "Fishing": "fishing grounds", "Niche peoples": "lands only some peoples can live in"}.get(F.get("Hinterland"), "farmland")
        return (f"The {name} is {setting}{on_r}, in the {ns} {band} latitudes{on}, with roughly "
                f"{F.get('Population (suggested)', '').lstrip('~')} people. Its hinterland is {live}, "
                f"set in {F.get('Surroundings', 'open country').lower()} at {F.get('Elevation')}. "
                f"(A suggested site: give it a name, a people and a history, or trash it.)")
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
    if f["kind"] in ("ice-cap", "ice-sheet"):     # labelled on the map, no article
        return False
    if f["cat"] != "poi":
        return True
    if f["kind"] in ("wonder", "magic"):
        return True
    if f["kind"] in ("volcano", "volcanic-field", "city"):
        return bool(f.get("notable"))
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


def _files():
    """id -> article path, for every article outside the trash."""
    out = {}
    for p in ENC.rglob("*.md"):
        if TRASH in p.parents or p.name == "README.md":
            continue
        head = p.read_text(encoding="utf-8").split("---", 2)
        if len(head) >= 3:
            for line in head[1].splitlines():
                if line.startswith("id:"):
                    out[line[3:].strip()] = p
    return out


def trash(ids):
    files = _files()
    n = 0
    for i in ids:
        p = files.get(i)
        if not p:
            print(f"  no article {i}")
            continue
        dst = TRASH / p.relative_to(ENC)
        dst.parent.mkdir(parents=True, exist_ok=True)
        p.rename(dst)
        n += 1
    print(f"encyclopedia: {n} articles moved to the trash")


def restore(ids):
    want = set(ids)
    n = 0
    for p in TRASH.rglob("*.md") if TRASH.exists() else []:
        if p.stem in want or not want:
            dst = ENC / p.relative_to(TRASH)
            dst.parent.mkdir(parents=True, exist_ok=True)
            p.rename(dst)
            n += 1
    print(f"encyclopedia: {n} articles restored")


def select(feats, kind=None, below=None, below_len=None):
    """Feature ids of a kind under an area (km2) or length (km)."""
    out = []
    for f in feats:
        if kind and f["kind"] != kind:
            continue
        if below is not None and (f.get("area_km2") or 0) >= below:
            continue
        if below_len is not None and (f.get("len_km") or 0) >= below_len:
            continue
        out.append(f["id"])
    return out


def cli(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="worldgen.encyclopedia")
    ap.add_argument("cmd", nargs="?", default="stubs", choices=["stubs", "trash", "restore"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--kind")
    ap.add_argument("--below", type=float, help="area under this many km2")
    ap.add_argument("--below-len", type=float, help="length under this many km")
    ap.add_argument("--gazetteer", default=str(ROOT / "viewer" / "public" / "data" / "gazetteer.json"))
    a = ap.parse_args(argv)
    if a.cmd == "stubs":
        return main(a.gazetteer)
    ids = list(a.ids)
    if a.kind or a.below is not None or a.below_len is not None:
        feats = json.loads(Path(a.gazetteer).read_text())["features"]
        ids += select(feats, a.kind, a.below, a.below_len)
    (trash if a.cmd == "trash" else restore)(ids)


def main(path=None):
    path = Path(path) if path else ROOT / "viewer" / "public" / "data" / "gazetteer.json"
    feats = json.loads(path.read_text())["features"]
    by = {f["id"]: f for f in feats}
    have = existing_ids()
    n = 0
    for f in feats:
        if not wanted(f) or f["id"] in have:
            continue
        d = ENC / "geography" / (GROUP_FOLDER.get(f.get("group")) or FOLDER.get(f["kind"], "other"))
        if f["kind"] in ("city", "town"):
            d = ENC / "places" / "settlements"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{f['id']}.md").write_text(stub(f, by), encoding="utf-8")
        n += 1
    orphans = sorted(have - set(by))
    print(f"encyclopedia: {n} new stubs, {len(have)} existing articles")
    geo = [i for i in orphans if (ENC / "geography").exists() and any((ENC / "geography").rglob(f"{i}.md"))]
    if geo:
        print(f"  {len(geo)} geography articles no longer match a feature: {', '.join(geo[:10])}")


if __name__ == "__main__":
    cli(sys.argv[1:])
