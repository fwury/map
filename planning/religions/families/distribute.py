"""Planning draft: distribute the provisional religious families over the map.

Reads Stage 10/11/13-15 outputs (read-only) and writes, next to this file:
  assignment.json, summary.json, and PNG maps in maps/.

Method (see distribution.md):
  1. Each of the 80 Stage 15 great traditions is assigned to a family (TRAD_FAMILY).
     Non-human "ways" become non-human families; tiny peoples' ways count as folk.
  2. Each region's local (folk) share is split: part stays folk, by an isolation index
     (density, livelihood, remoteness); the rest is folk practice absorbed into the
     region's host family (local saints, spirits and rites inside a great religion).
  3. The host family is a mix of the region's language family prior and a
     neighbourhood diffusion of family shares over the travel graph.
  4. Primary = largest share; secondary = next family if >= BLEND_MIN.
  5. Branch = by the region's top in-family tradition (or caravan denomination),
     with conversion branches where the family is held by speakers of a foreign
     language family; regions held only through absorbed folk inherit the branch
     from their neighbours.

Run: .venv/bin/python planning/religions/families/distribute.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import scipy.sparse as sp

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
ST = ROOT / "build" / "stages"
sys.path.insert(0, str(ROOT / "pipeline"))

BLEND_MIN = 0.20

FAMILIES = {
    "A": "North-western wardens (NW Ēkudō, Nuzudō)",
    "B": "Four Mothers (NE Ēkudō)",
    "C": "Northern forgetters (N Ēkudō)",
    "D": "Monsoon faiths (SW Ēkudō)",
    "E": "Southern delta faiths (S and SE Ēkudō)",
    "F": "Spring and temple faiths (W Bēsadō)",
    "G": "Caravan faith (NW Bēsadō, worldwide)",
    "H": "Custody faiths (equatorial Bēsadō)",
    "I": "Southern contemplatives (SE Bēsadō)",
    "J": "Selidōn faiths (Selidō)",
    "K": "Sea faiths (central sea and islands)",
}
TRAD_FAMILY = {}
for fam, codes in {
    "A": [14, 9, 21, 39, 34, 54, 26, 62, 80, 33, 51, 70, 65, 64, 66],
    "B": [6, 7, 5, 13, 38, 37, 77, 55],
    "C": [20, 25, 52, 48, 41],
    "D": [4, 3, 36, 67, 58, 68],
    "E": [10, 11, 27, 24, 30, 16, 35, 42, 59, 60, 73, 63, 72],
    "F": [19, 40, 8, 12, 18],
    "G": [1, 22, 61, 74, 71, 31],
    "H": [44, 43, 46, 79, 49],
    "I": [15, 32, 50, 53],
    "J": [2, 17, 69, 29, 76, 45, 56, 57, 47],
    "K": [23, 28, 75, 78],
}.items():
    for c in codes:
        TRAD_FAMILY[c] = fam
assert len(TRAD_FAMILY) == 80

# non-human peoples large enough to carry a family of their own
NONHUMAN = {
    "gulikhe": "Gulikhē", "berkapkhe": "Berkapkhē", "nukhkhe": "Nukhkhē", "nahkhe": "Nahkhē",
    "hirkhe": "Hirkhē", "hunkhe": "Hunkhē", "alakapkhe": "Alakapkhē", "lamhankhe": "Lamhankhē",
    "hittup": "Hittup", "haneinkhe": "Hanëinkhē", "mulpik": "Mulpik", "talkhe": "Talkhē",
}
for k, v in NONHUMAN.items():
    FAMILIES["N-" + k] = f"{v} ways"
FOLK = "folk"

# language family code -> family prior (where history makes it clear)
LANG_PRIOR = {1: "A", 7: "A", 3: "B", 18: "B", 10: "C", 6: "D", 4: "E", 12: "E", 25: "E",
              2: "F", 15: "G", 24: "G", 8: "H", 13: "I", 20: "I", 29: "I", 37: "H",
              5: "J", 27: "J", 34: "K", 38: "K"}

# Branches: (family, key) -> label. Keys are tradition codes, caravan denominations
# ("d1".."d6") or conversion keys ("conv-<lang>").
BRANCHES = {
    "A": {14: "Warden heartland (FE3 country)", 80: "Warden heartland (FE3 country)",
          9: "Festival leagues of the interior", 51: "Festival leagues of the interior",
          70: "Festival leagues of the interior", 66: "Festival leagues of the interior",
          21: "Lineage-law west", 39: "Lineage-law west",
          34: "Nuzudō wanderers and civic schools", 54: "Nuzudō wanderers and civic schools",
          33: "Equatorial mask-feeders and memory schools", 65: "Equatorial mask-feeders and memory schools",
          64: "Equatorial mask-feeders and memory schools",
          26: "Overseas conquest (SE Bēsadō)", 62: "Overseas conquest (SE Bēsadō)"},
    "B": {6: "Crown husbandry (Fallen empire 1 core)", 38: "Crown husbandry (Fallen empire 1 core)",
          7: "Diviners of the interior", 13: "Rebirth lineages of the west",
          5: "Law-keepers of the north", 37: "Absorption cults of the south coast",
          77: "Absorption cults of the south coast", 55: "Peace communes"},
    "C": {20: "Diviners of the river plains", 25: "Name-forgetters", 41: "Name-forgetters",
          52: "Beast-veneration of the south", 48: "Grave-Fog keepers"},
    "D": {4: "Monsoon keepers", 3: "Rebirth lineages", 36: "Healers and initiates of the south",
          67: "Healers and initiates of the south", 58: "Healers and initiates of the south",
          68: "Healers and initiates of the south"},
    "E": {10: "Festival leagues of the southern plain", 27: "Festival leagues of the southern plain",
          11: "Ancestor ladders of the far south", 42: "Ancestor ladders of the far south",
          24: "God-king conduit (equatorial south)", 59: "God-king conduit (equatorial south)",
          60: "God-king conduit (equatorial south)", 73: "God-king conduit (equatorial south)",
          72: "God-king conduit (equatorial south)", 30: "Delta leagues of the southeast",
          16: "Godfall mourners", 35: "Eastern ladders and island millenarians",
          63: "Eastern ladders and island millenarians"},
    "F": {19: "Crowned Spring pilgrims", 40: "Western spring covenant",
          8: "Temple pantheon (Fallen empire 2 core)", 12: "Power-married lineages",
          18: "Selidōn memory schools (overseas)"},
    "G": {"d1": "Homeland caravan faith", "d2": "Northwestern Ēkudō caravan faith",
          "d3": "Frontier caravan faith of the west", "d4": "Northern Ēkudō caravan faith",
          "d5": "Southern trade-city caravan faith", "d6": "Southern trade-city caravan faith",
          22: "Old steppe dreamers and star-reckoners", 74: "Old steppe dreamers and star-reckoners",
          61: "Old steppe dreamers and star-reckoners", 71: "Witness and oath faith",
          31: "North-west coast ancestor ladder"},
    "H": {44: "Dream readers of the uplands", 79: "Dream readers of the uplands",
          43: "Eastern dream readers and memory schools", 46: "Eastern dream readers and memory schools",
          49: "Charnel faith (the kept dead)"},
    "I": {15: "Dissolution contemplatives", 53: "Dissolution contemplatives",
          32: "Steppe diviners and city-powers", 50: "Steppe diviners and city-powers"},
    "J": {2: "Ancestor-state cult", 47: "Ancestor-state cult", 69: "Ancestor-state cult",
          17: "Mask-feeders of the centre", 76: "Mask-feeders of the centre",
          45: "Mask-feeders of the centre", 29: "Clean-death schools of the south",
          57: "Clean-death schools of the south", 56: "Clean-death schools of the south"},
    "K": {23: "Sea-lane cult", 28: "Storm-oath brotherhood", 75: "Eclipse-hour and millenarians",
          78: "Eclipse-hour and millenarians"},
}


def load(p):
    return json.load(open(ST / p))


def main():
    regions = load("s10/regions.json")
    n = len(regions)
    pop = np.array([r["pop"] for r in regions], float)
    area = np.array([r["area_km2"] for r in regions], float)
    lat = np.array([r["lat"] for r in regions])
    lon = np.array([r["lon"] for r in regions])
    live = np.array([r["livelihood"] for r in regions])
    dens = pop / np.maximum(area, 1)

    trads = load("s15/traditions.json")
    rr = load("s15/region_religions.json")
    byid = {t["id"]: t for t in trads}
    tlist = [byid[i] for i in rr["ids"]]
    rl = load("s15/region_langs.json")
    lang_codes = []
    for lab in rl["families"]:
        try:
            lang_codes.append(int(lab.split()[1]))
        except Exception:
            lang_codes.append(-1)
    peoples = load("s11/peoples.json")
    pshare = np.load(ST / "s11/shares.npy")  # (39, n)
    polity = np.load(ST / "s14/polity.npy")
    edges = load("s10/edges.json")

    fam_keys = list(FAMILIES) + [FOLK]
    fi = {k: i for i, k in enumerate(fam_keys)}
    F = len(fam_keys)

    # 1. raw shares
    S = np.zeros((n, F))
    local = np.zeros(n)
    trad_top = {}       # region -> {family: (key, share)}
    for r, entries in enumerate(rr["regions"]):
        tops = {}
        for e in entries:
            t = tlist[e[0]]
            s = e[1] / 100.0
            if t["group"] == "great":
                fam = TRAD_FAMILY[t["code"]]
                key = t["code"]
                if t["code"] == 1 and len(e) > 2 and e[2]:
                    key = "d" + e[2].split()[-1]
            elif t["group"] == "people":
                fam = "N-" + t["key"] if ("N-" + t["key"]) in fi else FOLK
                key = t["key"]
            else:
                local[r] += s
                continue
            S[r, fi[fam]] += s
            k0 = tops.get(fam)
            if k0 is None or k0[1] < s:
                tops[fam] = (key, s)
        trad_top[r] = tops

    # region dominant language family code
    rlang = np.full(n, -1)
    for r, entries in enumerate(rl["regions"]):
        if entries:
            best = max(entries, key=lambda e: e[2])
            rlang[r] = lang_codes[best[0]]

    # 2. isolation index (0 connected and dense .. 1 isolated)
    gap = np.load(ST / "s10/gap_days.npy")
    rid = np.load(ST / "s10/regions.npy")
    m = rid >= 0
    gsum = np.bincount(rid[m], weights=np.nan_to_num(gap[m], nan=0.0), minlength=n)
    gcnt = np.bincount(rid[m], minlength=n)
    gapr = gsum / np.maximum(gcnt, 1)
    iso_d = np.clip((np.log10(40) - np.log10(np.maximum(dens, 0.05))) / (np.log10(40) - np.log10(0.5)), 0, 1)
    iso_l = np.select([live == 4, live == 6, live == 5, live == 3], [1.0, 0.9, 0.5, 0.35], 0.0)
    iso_g = np.clip((np.log10(np.maximum(gapr, 1)) - 1.0) / 1.2, 0, 1)
    iso = np.clip(0.45 * iso_d + 0.35 * iso_l + 0.20 * iso_g, 0, 1)

    # 3. host family: diffusion over the travel graph + language prior
    a = np.array([e["a"] for e in edges])
    b = np.array([e["b"] for e in edges])
    w = np.array([1.0 / max(e["days"], 0.5) * (0.4 if e["kind"] == "sea" else 1.0) for e in edges])
    W = sp.coo_matrix((np.r_[w, w], (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
    deg = np.asarray(W.sum(1)).ravel()
    Wn = sp.diags(1 / np.maximum(deg, 1e-9)) @ W
    great_cols = [fi[k] for k in FAMILIES if not k.startswith("N-")]
    G0 = S[:, great_cols] * np.sqrt(pop + 1)[:, None]
    G = G0.copy()
    for _ in range(25):
        G = 0.5 * G0 + 0.5 * (Wn @ G)
    G = G / np.maximum(G.sum(1, keepdims=True), 1e-9)
    prior = np.zeros_like(G)
    gk = [k for k in FAMILIES if not k.startswith("N-")]
    for r in range(n):
        f = LANG_PRIOR.get(int(rlang[r]))
        if f:
            prior[r, gk.index(f)] = 1.0
    hostmix = 0.6 * G + 0.4 * prior
    host = np.array([gk[i] for i in hostmix.argmax(1)], dtype=object)
    hasneigh = hostmix.sum(1) > 0.05

    # non-human host: if the region's majority people is a non-human with a family,
    # absorbed folk goes to that people's ways
    pmaj = pshare.argmax(0)
    pmaj_share = pshare.max(0)
    for r in range(n):
        key = peoples[pmaj[r]]["key"]
        if key in NONHUMAN and pmaj_share[r] > 0.5:
            host[r] = "N-" + key

    folk_keep = local * (0.25 + 0.75 * iso)
    absorbed = local - folk_keep
    for r in range(n):
        if absorbed[r] > 0:
            if hasneigh[r] or host[r].startswith("N-"):
                S[r, fi[host[r]]] += absorbed[r]
            else:
                folk_keep[r] += absorbed[r]
    S[:, fi[FOLK]] += folk_keep
    empty = S.sum(1) <= 1e-9
    S[empty, fi[FOLK]] = 1.0
    S = S / np.maximum(S.sum(1, keepdims=True), 1e-9)

    order = np.argsort(-S, 1)
    prim = order[:, 0]
    ps = S[np.arange(n), prim]
    # secondary: the strongest *other organised family* (folk share is reported separately)
    S2 = S.copy()
    S2[np.arange(n), prim] = -1
    S2[:, fi[FOLK]] = -1
    sec = S2.argmax(1)
    ss = S[np.arange(n), sec]
    ss = np.where(prim == fi[FOLK], 0, ss)
    populated = pop > 0

    # 5. branches
    branch = [None] * n
    for r in range(n):
        if not populated[r]:
            continue
        fam = fam_keys[prim[r]]
        if fam == FOLK or fam.startswith("N-"):
            continue
        top = trad_top[r].get(fam)
        if top:
            lab = BRANCHES.get(fam, {}).get(top[0])
            if lab:
                home = LANG_PRIOR.get(int(rlang[r]))
                if fam not in ("G",) and home and home != fam and top[1] < 0.5:
                    lab = lab  # mixed region; keep tradition branch
                branch[r] = lab
    # inherit branch for absorbed-only regions
    nbrs = [[] for _ in range(n)]
    for e in edges:
        nbrs[e["a"]].append(e["b"])
        nbrs[e["b"]].append(e["a"])
    from collections import deque
    for fam in FAMILIES:
        if fam.startswith("N-"):
            continue
        j = fi[fam]
        lab = {r: branch[r] for r in range(n) if branch[r] and prim[r] == j}
        dq = deque(lab)
        while dq:
            r = dq.popleft()
            for q in nbrs[r]:
                if q not in lab:
                    lab[q] = lab[r]
                    dq.append(q)
        for r in range(n):
            if branch[r] is None and populated[r] and prim[r] == j and r in lab:
                branch[r] = lab[r]
    for r in range(n):
        if branch[r] is None and populated[r]:
            fam = fam_keys[prim[r]]
            if not (fam == FOLK or fam.startswith("N-")):
                branch[r] = "(unbranched)"

    # split very large branches into geographic halves, so that internal diversity has a place
    lat_r, lon_r = np.radians(lat), np.radians(lon)
    xyz = np.c_[np.cos(lat_r) * np.cos(lon_r), np.cos(lat_r) * np.sin(lon_r), np.sin(lat_r)]
    for _round in range(1):
        tot = defaultdict(float)
        for r in range(n):
            if branch[r] and populated[r]:
                tot[(prim[r], branch[r])] += pop[r]
        for (j, b_), v in tot.items():
            if v < 30e6 or fam_keys[j] == "G":
                continue
            ids = [r for r in range(n) if populated[r] and prim[r] == j and branch[r] == b_]
            X = xyz[ids]
            wts = pop[ids]
            c0 = (X * wts[:, None]).sum(0)
            d = X - c0 / np.linalg.norm(c0)
            u, s_, vt = np.linalg.svd(d * np.sqrt(wts)[:, None], full_matrices=False)
            proj = d @ vt[0]
            cut = np.median(np.repeat(proj, 1)) if False else weighted_median(proj, wts)
            side = proj > cut
            for half in (True, False):
                sel = [ids[i] for i in range(len(ids)) if side[i] == half]
                la = np.average(lat[sel], weights=pop[sel])
                lo = np.average(lon[sel], weights=pop[sel])
                other = [ids[i] for i in range(len(ids)) if side[i] != half]
                la2 = np.average(lat[other], weights=pop[other])
                lo2 = np.average(lon[other], weights=pop[other])
                dlat, dlon = la - la2, (lo - lo2 + 540) % 360 - 180
                word = ("north" if dlat > 0 else "south") if abs(dlat) >= abs(dlon) * np.cos(np.radians(la)) \
                    else ("east" if dlon > 0 else "west")
                for r in sel:
                    branch[r] = f"{b_}, {word}"

    # folk sub-labels by dominant people / setting
    folk_label = [None] * n
    for r in range(n):
        if populated[r] and fam_keys[prim[r]] == FOLK:
            key = peoples[pmaj[r]]["key"]
            if key != "humans":
                folk_label[r] = f"{peoples[pmaj[r]]['name']} local ways"
            else:
                x = regions[r]
                setting = ("polar and tundra" if abs(x["lat"]) > 58 or x["biome"] in (1, 2)
                           else "highland" if x["elev_m"] > 1800
                           else "island" if x.get("coast") and live[r] == 5
                           else "forest" if live[r] in (4, 6) and x["biome"] in (13, 14, 15, 16, 12, 9, 10)
                           else ["farming-village", "wet-rice", "oasis", "herder", "forager", "fisher",
                                 "remote"][live[r]])
                folk_label[r] = f"{setting} folk, {continent(x['lat'], x['lon'])}"
        if populated[r] and fam_keys[prim[r]].startswith("N-"):
            key = fam_keys[prim[r]][2:]
            pe = next(x for x in peoples if x["key"] == key)
            hearts = [(l["lat"], l["lon"]) for l in pe.get("lineages") or []] or \
                     [(h[0], h[1]) for h in pe.get("heart") or []]
            if len(hearts) > 1:
                d = [np.hypot(lat[r] - h[0], ((lon[r] - h[1] + 540) % 360 - 180) * np.cos(np.radians(lat[r])))
                     for h in hearts]
                k = int(np.argmin(d))
                folk_label[r] = f"{pe['name']} lineage {k + 1} ({hearts[k][0]:.0f}, {hearts[k][1]:.0f})"
            else:
                # split by host-family contact: the strongest organised neighbour religion
                folk_label[r] = f"{pe['name']} ways" + (f", with {fam_keys[sec[r]]}" if ss[r] >= 0.15 else ", unmixed")

    # outputs
    blend = populated & (ss >= BLEND_MIN)
    assign = {}
    for r in range(n):
        if not populated[r]:
            continue
        assign[r] = {
            "primary": fam_keys[prim[r]], "p": round(float(ps[r]), 3),
            "secondary": fam_keys[sec[r]] if ss[r] >= BLEND_MIN else None,
            "s": round(float(ss[r]), 3) if ss[r] >= BLEND_MIN else None,
            "folk": round(float(S[r, fi[FOLK]]), 3),
            "branch": branch[r] or folk_label[r],
            "iso": round(float(iso[r]), 2),
        }
    json.dump(assign, open(OUT / "assignment.json", "w"), ensure_ascii=False, separators=(",", ":"))

    # summary
    summ = {}
    folk_total = float((S[:, fi[FOLK]] * pop).sum())
    for k in fam_keys:
        j = fi[k]
        fol = float((S[:, j] * pop).sum())
        regs = int(((prim == j) & populated).sum())
        cont = defaultdict(float)
        for r in np.nonzero((S[:, j] > 0) & populated)[0]:
            cont[continent(lat[r], lon[r])] += S[r, j] * pop[r]
        tot = sum(cont.values()) or 1
        br = defaultdict(float)
        for r in np.nonzero((prim == j) & populated)[0]:
            br[branch[r] or folk_label[r] or "-"] += pop[r] * S[r, j]
        polc = Counter()
        for r in np.nonzero((prim == j) & populated)[0]:
            if polity[r] >= 0:
                polc[int(polity[r]) + 1] += pop[r]
        summ[k] = {
            "label": FAMILIES.get(k, "Folk and local religion"),
            "followers_M": round(fol / 1e6, 1), "majority_regions": regs,
            "continents": {c: round(v / tot, 2) for c, v in sorted(cont.items(), key=lambda x: -x[1]) if v / tot >= 0.01},
            "branches_M": {b: round(v / 1e6, 1) for b, v in sorted(br.items(), key=lambda x: -x[1])},
            "top_polities": [p for p, _ in polc.most_common(8)],
        }
    # blend zones: pairs
    pairs = Counter()
    for r in np.nonzero(blend)[0]:
        pa = tuple(sorted((fam_keys[prim[r]], fam_keys[sec[r]])))
        pairs[pa] += pop[r]
    summ["_blends"] = [[a_, b_, round(v / 1e6, 1)] for (a_, b_), v in pairs.most_common(40)]
    summ["_world"] = {"pop_M": round(pop.sum() / 1e6, 1), "folk_M": round(folk_total / 1e6, 1),
                      "folk_majority_pop_M": round(pop[(prim == fi[FOLK]) & populated].sum() / 1e6, 1),
                      "blend_regions": int(blend.sum()), "blend_pop_M": round(pop[blend].sum() / 1e6, 1)}
    json.dump(summ, open(OUT / "summary.json", "w"), ensure_ascii=False, indent=1)

    render(rid, prim, sec, ss, populated, fam_keys, [b_ or f_ for b_, f_ in zip(branch, folk_label)],
           folk_label, polity, lat, lon)
    print(json.dumps(summ["_world"]))
    for k in fam_keys:
        s = summ[k]
        print(f"{k:12s} {s['followers_M']:7.1f}M {s['majority_regions']:5d}  {s['continents']}")
        for b_, v in list(s["branches_M"].items())[:9]:
            print(f"      {v:7.1f}  {b_}")
    print("blends", summ["_blends"][:25])


def weighted_median(v, w):
    o = np.argsort(v)
    c = np.cumsum(w[o])
    return v[o][np.searchsorted(c, c[-1] / 2)]


def continent(la, lo):
    if lo < -60 and la < -25 and lo < -95:
        return "Selidō"
    if lo < 0:
        return "Bēsadō"
    if 0 <= lo <= 45 and -5 <= la <= 40:
        return "Nuzudō"
    return "Ēkudō"


PALETTE = {
    "A": (196, 78, 82), "B": (232, 150, 60), "C": (150, 110, 190), "D": (70, 150, 120),
    "E": (60, 120, 190), "F": (210, 190, 70), "G": (190, 90, 160), "H": (120, 80, 50),
    "I": (110, 170, 200), "J": (150, 190, 90), "K": (40, 70, 120), "folk": (200, 200, 190),
}
NH = [(95, 95, 95), (130, 130, 160), (160, 120, 120), (120, 160, 140), (150, 150, 110), (110, 140, 170),
      (170, 140, 170), (140, 110, 90), (90, 120, 110), (180, 160, 140), (120, 100, 140), (100, 100, 70)]


def render(rid, prim, sec, ss, populated, fam_keys, branch, folk_label, polity, lat, lon):
    from PIL import Image, ImageDraw, ImageFont
    from worldgen import sphere
    W = 4096
    eq = sphere.cube_to_equirect_nearest(rid, W)
    H = W // 2
    np.save(OUT / "maps" / "_eq_regions.npy", eq) if False else None
    cols = {}
    nh = [k for k in fam_keys if k.startswith("N-")]
    for k in fam_keys:
        cols[k] = PALETTE.get(k) or NH[nh.index(k) % len(NH)]
    n = len(prim)
    rgb = np.zeros((n + 1, 3), np.uint8)
    rgb2 = np.zeros((n + 1, 3), np.uint8)
    for r in range(n):
        if populated[r]:
            rgb[r] = cols[fam_keys[prim[r]]]
            rgb2[r] = cols[fam_keys[sec[r]]] if ss[r] >= BLEND_MIN else rgb[r]
        else:
            rgb[r] = rgb2[r] = (236, 236, 228)
    rgb[n] = rgb2[n] = (205, 218, 230)  # sea
    idx = np.where(eq >= 0, eq, n)
    img = rgb[idx]
    # hatch blends: diagonal stripes show the secondary colour
    yy, xx = np.mgrid[0:H, 0:W]
    stripe = ((xx + yy) // 6) % 2 == 0
    img = np.where(stripe[..., None], rgb2[idx], img)
    # polity borders
    pol = np.where(eq >= 0, polity[np.clip(eq, 0, n - 1)], -2)
    bd = np.zeros((H, W), bool)
    bd[:, 1:] |= pol[:, 1:] != pol[:, :-1]
    bd[1:, :] |= pol[1:, :] != pol[:-1, :]
    bd &= eq >= 0
    img[bd] = (img[bd] * 0.45).astype(np.uint8)
    (OUT / "maps").mkdir(exist_ok=True)
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 28)
    except Exception:
        font = ImageFont.load_default()
    y = 40
    for k in fam_keys:
        dr.rectangle([30, y, 70, y + 28], fill=cols[k], outline=(0, 0, 0))
        dr.text((80, y), f"{k}  {FAMILIES.get(k, 'Folk and local religion')}", fill=(0, 0, 0), font=font)
        y += 36
    dr.text((30, y + 10), "Stripes: second family >= 20% (blend zone). Thin dark lines: polity borders.",
            fill=(0, 0, 0), font=font)
    im.save(OUT / "maps" / "families-world.png", optimize=True)
    im.resize((2048, 1024)).save(OUT / "maps" / "families-world-small.png", optimize=True)

    # branch maps per continent
    blabs = sorted({b for b in branch if b})
    rng = np.random.default_rng(7)
    bcol = {}
    for fam in fam_keys:
        fb = sorted({branch[r] for r in range(n) if branch[r] and fam_keys[prim[r]] == fam})
        base = np.array(cols[fam], float)
        for i, b_ in enumerate(fb):
            t = (i + 1) / (len(fb) + 1)
            c = base * (0.55 + 0.9 * t) if t < 0.5 else base + (255 - base) * (t - 0.4)
            c = np.clip(c + rng.integers(-18, 18, 3), 0, 255)
            bcol[(fam, b_)] = tuple(int(v) for v in c)
    rgb3 = np.zeros((n + 1, 3), np.uint8)
    for r in range(n):
        if populated[r]:
            fam = fam_keys[prim[r]]
            rgb3[r] = bcol.get((fam, branch[r]), cols[fam])
        else:
            rgb3[r] = (236, 236, 228)
    rgb3[n] = (205, 218, 230)
    bimg = rgb3[idx]
    fbd = np.zeros((H, W), bool)
    pf = np.where(eq >= 0, prim[np.clip(eq, 0, n - 1)], -2)
    fbd[:, 1:] |= pf[:, 1:] != pf[:, :-1]
    fbd[1:, :] |= pf[1:, :] != pf[:-1, :]
    fbd &= eq >= 0
    bimg[fbd] = (0, 0, 0)
    boxes = {"besado": (-180, -20, 72, -70), "ekudo": (20, 180, 72, -60), "selido": (-165, -95, -20, -62),
             "nuzudo": (-15, 60, 45, -25)}
    for name, (lo0, lo1, la0, la1) in boxes.items():
        x0, x1 = int((lo0 + 180) / 360 * W), int((lo1 + 180) / 360 * W)
        y0, y1 = int((90 - la0) / 180 * H), int((90 - la1) / 180 * H)
        mapim = Image.fromarray(bimg[y0:y1, x0:x1].copy())
        crop = Image.new("RGB", (mapim.width + 640, max(mapim.height, 1000)), (255, 255, 255))
        crop.paste(mapim, (640, 0))
        d2 = ImageDraw.Draw(crop)
        # legend: branches present in this box, by population
        inbox = [r for r in range(n) if populated[r] and lo0 <= lon[r] <= lo1 and la1 <= lat[r] <= la0]
        c = Counter()
        for r in inbox:
            fam = fam_keys[prim[r]]
            c[(fam, branch[r])] += 1
        yy0 = 10
        for (fam, b_), cnt in sorted(c.items(), key=lambda kv: (kv[0][0], -kv[1])):
            if cnt < 15:
                continue
            col = bcol.get((fam, b_), cols[fam])
            d2.rectangle([10, yy0, 34, yy0 + 20], fill=col, outline=(0, 0, 0))
            d2.text((40, yy0), f"{fam}: {b_ or FAMILIES.get(fam, 'folk')}", fill=(0, 0, 0),
                    font=ImageFont.truetype("DejaVuSans.ttf", 18) if font != ImageFont.load_default() else font)
            yy0 += 24
        crop.save(OUT / "maps" / f"branches-{name}.png", optimize=True)


if __name__ == "__main__":
    main()
