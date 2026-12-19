"""Stage 11: where the peoples live (planning/species-distribution-plan.md, next-steps.md part 2).

Runs on the natural-regions graph of Stage 10 (~40,000 regions):

1. **Habitat**: a suitability 0..1 per people and region, from biome, climate, height,
   relief, coast, rivers, mana, substrate and the magical places.
2. **Early spread**: each people spreads from its heartland(s) over the land edges (and,
   for seafarers, the sea edges), at a cost in days that grows where the land suits it
   badly. How far it gets is its reach (days); outposts exist only where a route does.
3. **Farmers' expansion**: later farmers (mostly humans) took the best farmland. Peoples
   marked as relict keep only a fraction of it and survive in their refuges: rugged
   ground, marshes, small islands, forest, their own magical ground.
4. **Population**: each region's Stage 9 population is shared among the peoples present,
   weighted by presence x habitat. The weight of every people is scaled until its total
   matches its target (targets set so humans are ~70 % of all sapient beings).
5. **Ancestry** (only within the genus Khēhol): each people's share diffuses across land
   borders in proportion to how open they are (crests and deserts close them), more in
   regions with cities, plus a low background everywhere.
6. **Lineages**: separate pieces of a people's range.
7. **Cities**: each settlement's mix of peoples, from its region and how urban each
   people is (Wimkhē court-dwellers, Nukhkhē quarters, hidden Tsutkhē; some never).

Outputs (build/stages/s11): shares.npy (people x region), ancestry.npy, peoples.json,
regions_top.json, settlements.json (with peoples), stats.json.
"""
from __future__ import annotations

import json
import math
import time

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components

from .. import noise, sphere
from ..pins import load_pins
from ..planet import BUILD, load_planet
from .s09_settlements import N, _down

ST = BUILD / "stages"
OUT = ST / "s11"

WORLD_TOTAL = 2.5e9

# Stage 7 biome codes
ICE, POLARD, TUNDRA, ALPINE, TAIGA, TCONIF, TBROAD, TRAIN, MEDIT, STEPPE, COLDD, HOTD, XERIC, SAVANNA, \
    TDRY, TRAINF, CLOUD, MANGROVE, MARSH, CANOPY, CORAL, SALT, RIPARIAN, FSTEPPE, DUSK, VIOLET, GOLD, RUST, \
    GYPSUM, ICEBLADE, STONEF, LILY, BASALT, FOGD, SINGING, SUBTROP, TWOOD, KELP = range(1, 39)
FOREST = [TAIGA, TCONIF, TBROAD, TRAIN, TRAINF, TDRY, CLOUD, SUBTROP, TWOOD, DUSK, VIOLET, GOLD, RUST, CANOPY,
          RIPARIAN, MANGROVE]
DRY = [HOTD, COLDD, XERIC, SALT, GYPSUM, BASALT, FOGD, SINGING]


def _isin(b, codes):
    return np.isin(b, codes).astype(np.float32)


def band(x, lo, hi, soft):
    """1 inside [lo, hi], falling smoothly to 0 over `soft` outside."""
    a = np.clip((x - (lo - soft)) / soft, 0, 1)
    c = np.clip(((hi + soft) - x) / soft, 0, 1)
    return np.minimum(a, c)


def up(x, lo, hi):
    return np.clip((x - lo) / (hi - lo), 0, 1)


# --------------------------------------------------------------------------- the peoples
# heart: [(lat, lon, radius_km)]; target: people (the Phase-2 decision: humans ~70 %);
# reach: days of early spread; relict: pushed back by later farmers; urban: pull of
# cities (0 = never in them); sea: can cross the sea edges; nomad: herders or caravaneers
# (spread faster). hab: suitability from the region fields (F).
def _peoples():
    P = []

    def add(key, name, article, genus, target, heart, hab, reach, relict=True, urban=0.3, sea=False,
            nomad=False, mob=1.0, cap=1.0, note="", follow=None):
        P.append(dict(key=key, name=name, article=key, genus=genus, target=target, heart=heart, hab=hab,
                      reach=reach, relict=relict, urban=urban, sea=sea, nomad=nomad, mob=mob, cap=cap, note=note,
                      follow=follow))

    K = "Khēhol"
    # --- Khēhol
    add("gulikhe", "Gulikhē", "scaled-people", K, 90e6, [(2.0, 108.0, 900)],
        lambda F: band(F.t, 19, 40, 5) * np.maximum.reduce([up(F.p, 1200, 2400), _isin(F.b, [MARSH, MANGROVE, RIPARIAN]),
                                                            up(F.riv, 800, 5000)]) * (0.5 + 0.5 * up(400 - F.e, 0, 300)),
        reach=45, relict=False, urban=0.5, sea=True)
    add("berkapkhe", "Berkapkhē", "horned-people", K, 90e6, [(42.6, 26.3, 350)],
        lambda F: band(F.e, 350, 1800, 300) * up(F.p, 600, 1000) * band(F.t, 3, 15, 4)
        * np.maximum(_isin(F.b, [TBROAD, TRAIN, TCONIF, MEDIT, TWOOD, RUST, ALPINE]), 0.3),
        reach=42, urban=0.4)
    add("nukhkhe", "Nukhkhē", "low-people", K, 90e6, [(3.3, -123.5, 450)],
        lambda F: np.maximum(up(F.rug, 400, 1400), up(F.e, 900, 2200)) * (1.15 - 0.8 * F.sub) * band(F.t, -4, 28, 6),
        reach=80, urban=0.8, nomad=True, note="communities migrate along the ranges")
    add("nahkhe", "Nahkhē", "swimmers", K, 60e6, [(2.0, 137.2, 600), (31.9, 127.9, 900)],
        lambda F: F.coast * np.maximum(band(F.t, 14, 40, 8), _isin(F.b, [KELP])) * (0.6 + 0.4 * F.small)
        * np.maximum(_isin(F.b, [CORAL, MANGROVE, KELP]), 0.6),
        reach=60, relict=False, urban=0.3, sea=True, mob=0.7)
    add("hirkhe", "Hirkhē", "heat-people", K, 55e6, [(-17.9, -53.5, 800)],
        lambda F: np.maximum(_isin(F.b, DRY), 0.25 * _isin(F.b, [STEPPE, SAVANNA])) * band(F.t, 12, 45, 8)
        + 0.5 * _isin(F.b, [BASALT]),
        reach=55, relict=False, urban=0.5, nomad=True, mob=0.6, note="caravaneers")
    add("alakapkhe", "Alakapkhē", "canopy-people", K, 35e6, [(-0.7, 95.9, 900), (-21.4, 77.7, 500)],
        lambda F: np.maximum.reduce([_isin(F.b, [CANOPY]), 0.55 * _isin(F.b, [TRAINF, CLOUD]), 0.2 * _isin(F.b, [TDRY, SUBTROP])]),
        reach=30, urban=0.1)
    add("talkhe", "Talkhē", "stone-people", K, 8e6, [(28.8, -92.7, 250), (30.2, -93.4, 200)],
        lambda F: np.maximum(_isin(F.b, [COLDD, STEPPE, FSTEPPE, XERIC, TBROAD]), 0.3) * band(F.t, 0, 24, 6),
        reach=8, urban=0.2)
    add("haneinkhe", "Hanëinkhē", "great-eyed-people", K, 15e6, [(-2.0, -101.2, 300)],
        lambda F: band(F.t, 18, 40, 6) * np.maximum(_isin(F.b, [TRAINF, TDRY, XERIC, SAVANNA, STONEF]), 0.3),
        reach=8, urban=0.6)
    add("lamhankhe", "Lamhankhē", "long-lived-people", K, 25e6, [(49.2, 19.2, 600)],
        lambda F: (0.3 + 0.7 * up(F.mana, 0.2, 0.8)) * (0.5 + 0.5 * up(F.sub, 0.3, 0.7))
        * np.maximum(_isin(F.b, [TAIGA, TCONIF, TBROAD, TRAIN, TWOOD, DUSK, VIOLET, GOLD, RUST, FSTEPPE, ALPINE]), 0.05),
        reach=320, urban=0.0, cap=0.3, note="thin and widespread")
    add("alawankhe", "Alawankhē", "grove-people", K, 4e6, [(49.2, 19.2, 260)],
        lambda F: _isin(F.b, FOREST), reach=3, urban=0.0)
    add("dalkhe", "Dalkhē", "high-people", K, 4.5e6, [(-23.6, 131.4, 250)],
        lambda F: up(F.e, 1500, 3000) + 0.4 * F.isles, reach=8, urban=0.0)
    add("galkhe", "Galkhē", "hill-folk", K, 6e6, [(-35.0, -142.0, 500)],
        lambda F: band(F.rug, 80, 700, 150) * (0.4 + 0.6 * up(F.sub, 0.3, 0.7)), reach=18, urban=0.1)
    add("tsutkhe", "Tsutkhē", "changers", K, 12e6, [], None, reach=0, relict=False, urban=0.5,
        note="no heartland: a small hidden share wherever humans live",
        follow=lambda F, nz: 0.5 + np.clip(nz + 0.5, 0, 1))
    add("oruinkhe", "Oruinkhē", "oruinkhe", K, 6e6, [(5.0, -105.0, 700), (-35.0, 135.0, 600)],
        lambda F: up(F.sub, 0.62, 0.92) * (0.6 + 0.4 * up(F.mana, 0.2, 0.8)), reach=22, urban=0.4,
        note="dense substrate")
    add("hartsapkhe", "Hartsapkhē", "hartsapkhe", K, 10e6,
        [(-5.0, 115.0, 700), (-45.0, -125.0, 500), (5.0, -125.0, 500), (55.0, 165.0, 400)],
        lambda F: 0.15 + up(F.claim, 0.05, 0.5), reach=60, relict=False, urban=0.7, sea=True, cap=0.3,
        note="from Claimed and Torn ground; city minorities and mercenaries")
    add("hanekhe", "Hanëkhē", "giants", K, 2e6, [(-6.3, 12.8, 300)], lambda F: up(F.mana, 0.4, 0.9), reach=2, urban=0.0)
    add("gawikhe", "Gawikhē", "furred-people", K, 1e6, [(-60.0, -117.0, 600)],
        lambda F: band(F.t, -14, 4, 4) * (0.5 + 0.5 * F.coast), reach=12, urban=0.1)
    add("wimkhe", "Wimkhē", "shining-people", K, 2e6, [(33.0, 92.0, 2000)], None, reach=0, relict=False, urban=1.0,
        note="court cities of the great river valley")
    # --- other genera
    add("hunkhe", "Hunkhē", "muzzled-people", "Tsathol", 45e6, [(2.0, -70.0, 1200), (-30.0, -52.0, 500)],
        lambda F: np.maximum.reduce([_isin(F.b, [SAVANNA, TDRY]), 0.6 * _isin(F.b, [STEPPE, XERIC, FSTEPPE]),
                                     0.15 * _isin(F.b, [TRAINF, HOTD])]),
        reach=34, urban=0.4, nomad=True, note="savanna herders; a second core on the steppe")
    add("mulpik", "Mulpik", "crow-people", "Pik'hol", 12e6, [(44.7, 141.3, 400)],
        lambda F: up(F.rug, 300, 1200) * np.maximum(_isin(F.b, FOREST + [ALPINE]), 0.3) * up(F.p, 700, 1400),
        reach=16, urban=0.2)
    add("yappakhkhe", "Yappakhkhē", "weavers", "Tsaphol", 6e6, [(-20.3, -59.3, 400)],
        lambda F: up(F.rug, 200, 900) * np.maximum(_isin(F.b, DRY + [STEPPE]), 0.3), reach=14, urban=0.2)
    add("watsipik", "Watsipik", "song-people", "Pik'hol", 2e6, [(-23.6, 131.4, 250)],
        lambda F: 0.5 + 0.5 * F.isles, reach=5, urban=0.3)
    add("hapkap", "Hapkap", "stream-keepers", "Ortsihol", 3e6, [(33.0, 92.0, 300)],
        lambda F: up(F.riv, 300, 3000) * np.maximum(F.farm, 0.4), reach=24, relict=False, urban=0.1)
    add("berepkhe", "Berepkhē", "grave-eaters", "Harhol", 1.5e6, [(34.0, 102.0, 700)],
        lambda F: up(F.e, 2000, 3500) + 0.2, reach=8, urban=0.3)
    add("gorder", "Gordër", "one-legged-folk", "Kanderhol", 0.3e6, [(34.7, 106.7, 180), (37.2, 105.6, 120)],
        lambda F: band(F.e, 500, 3000, 500), reach=2, urban=0.0)
    add("mukpik", "Mukpik", "night-owls", "Pik'hol", 1.2e6, [(32.0, 144.6, 300)], lambda F: _isin(F.b, FOREST) + 0.3,
        reach=4, urban=0.0)
    add("hanegawi", "Hanëgawi", "wild-folk", "Alahol", 0.6e6, [(49.0, 148.0, 300)],
        lambda F: _isin(F.b, FOREST) * up(F.rug, 200, 900), reach=4, urban=0.0)
    add("khemguli", "Khemguli", "serpent-folk", "Gulihol", 0.8e6, [(-1.8, 80.0, 500)],
        lambda F: np.maximum(up(F.riv, 300, 3000), 0.5 * F.coast) + 0.1, reach=3, urban=0.0)
    add("gawipakh", "Gawipakh", "cave-bats", "Muk'hol", 0.9e6, [(-2.0, -101.2, 250)],
        lambda F: _isin(F.b, [TRAINF, TDRY, XERIC, STONEF]) + 0.2, reach=3, urban=0.0)
    add("jerin", "Jerin", "jaguar-folk", "Rahhol", 0.5e6, [(-6.0, -112.0, 500)],
        lambda F: _isin(F.b, [TRAINF, MANGROVE, MARSH, TDRY]), reach=6, urban=0.0)
    add("dohak", "Dōhak", "mound-builders", "Dichihol", 2e6, [(-17.0, 121.0, 900)],
        lambda F: _isin(F.b, [STEPPE, FSTEPPE, SAVANNA, XERIC]), reach=4, urban=0.0)
    add("pumiin", "Pumiin", "chest-faced-people", "Pumihol", 0.4e6, [(22.0, 18.0, 300)],
        lambda F: _isin(F.b, [XERIC, MEDIT, HOTD, SAVANNA]) * (0.3 + 0.7 * up(F.rug, 100, 600)), reach=3, urban=0.0)
    add("senahip", "Senahip", "haze-people", "Hiphol", 0.3e6, [(35.3, -102.2, 200)], lambda F: F.one, reach=2, urban=0.0)
    add("hittup", "Hittup", "hittup", "Tuphol", 20e6, [(-17.0, 125.0, 900), (-33.0, 125.0, 600)],
        lambda F: np.maximum(_isin(F.b, [STEPPE, FSTEPPE]), 0.35 * _isin(F.b, [SAVANNA, XERIC, COLDD])),
        reach=40, relict=False, urban=0.15, nomad=True, mob=0.6, note="steppe herders and couriers of Ēkudō")
    add("hemgawi", "Hemgawi", "hemgawi", "Lophol", 1.5e6, [(58.0, 38.0, 900), (57.0, 165.0, 500)],
        lambda F: F.coast * band(F.t, -14, 6, 4), reach=20, sea=True, urban=0.05, mob=0.7,
        note="cold northern coasts")
    add("lomep", "Lomep", "lomep", "Lomhol", 1e6, [], None, reach=0, relict=False, urban=0.8,
        note="no heartland: among humans, mostly in towns",
        follow=lambda F, nz: (0.2 + up(np.log10(F.city_pop + 1), 4.0, 6.5)) * (0.6 + 0.4 * np.clip(nz + 0.5, 0, 1)))
    add("aruseli", "Aruseli", "aruseli", "Sotahol", 0.8e6, [], None, reach=0, relict=False, urban=0.5,
        note="no heartland: in the old houses of long-settled farmland",
        follow=lambda F, nz: F.farm * up(F.dens, 10, 120) * (0.4 + np.clip(nz + 0.5, 0, 1)))
    add("talin", "Talin", "stone-gazers", "Inhol", 0.3e6, [(-20.8, -58.4, 150)], lambda F: F.one, reach=2, urban=0.0)
    return P


class _F:
    pass


def _region_index(lat, lon, reg):
    """Region id of the cell containing each (lat, lon), at the regions grid (N)."""
    n = reg.shape[1]
    face, a, b = sphere.xyz_to_face_ab(sphere.latlon_to_xyz(np.asarray(lat), np.asarray(lon)))
    x = np.clip(((a + 1) / 2 * n).astype(int), 0, n - 1)
    y = np.clip(((b + 1) / 2 * n).astype(int), 0, n - 1)
    return reg[face, y, x]


def run(n: int = 2048) -> dict:
    t0 = time.time()
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    planet = load_planet()
    R_km = planet.radius_km
    pins = load_pins()
    OUT.mkdir(parents=True, exist_ok=True)
    S10 = ST / "s10"
    regs = json.loads((S10 / "regions.json").read_text())
    edges = json.loads((S10 / "edges.json").read_text())
    reg = np.load(S10 / "regions.npy")
    NR = len(regs)
    col = lambda k: np.array([r[k] for r in regs], np.float64)

    # ------------------------------------------------------------------ region fields
    F = _F()
    F.lat, F.lon = col("lat"), col("lon")
    F.area, F.pop = col("area_km2"), col("pop")
    F.e, F.t, F.p = col("elev_m"), col("t_c"), col("precip_mm")
    F.rug = col("elev_max_m") - F.e
    F.mana, F.ice = col("mana"), col("ice")
    F.b = col("biome").astype(int)
    F.coast = col("coast").astype(np.float32)
    F.riv = col("river_m3s")
    F.live = col("livelihood").astype(int)
    F.farm = np.isin(F.live, [0, 1, 2]).astype(np.float32)
    F.one = np.ones(NR, np.float32)
    lm = col("landmass").astype(int)
    lm_area = np.bincount(lm, weights=F.area)
    F.small = (lm_area[lm] < 60_000).astype(np.float32)
    sub = _down(np.load(ST / "s08" / "substrate.npy").astype(np.float32) / 255.0)
    ok = reg >= 0
    F.sub = np.bincount(reg[ok], weights=sub[ok], minlength=NR) / np.maximum(np.bincount(reg[ok], minlength=NR), 1)
    special = _down(np.load(ST / "s08" / "special.npy"), "nearest")
    F.isles = (np.bincount(reg[ok], weights=(special[ok] == 46), minlength=NR)
               / np.maximum(np.bincount(reg[ok], minlength=NR), 1) > 0.2).astype(np.float32)
    F.dens = F.pop / np.maximum(F.area, 1)
    cond = _down(np.load(ST / "s08" / "conditions.npy"), "nearest")
    F.claim = np.bincount(reg[ok], weights=np.isin(cond[ok], [4, 5]), minlength=NR) / np.maximum(np.bincount(reg[ok], minlength=NR), 1)
    xyz = sphere.latlon_to_xyz(F.lat, F.lon).reshape(-1, 3)
    livable = (F.ice < 0.8) & (F.pop > 0)
    log(f"{NR} regions, population {F.pop.sum() / 1e9:.2f} billion")

    # ------------------------------------------------------------------ graphs
    ea = np.array([e["a"] for e in edges]); eb = np.array([e["b"] for e in edges])
    days = np.array([e["days"] for e in edges], np.float64)
    is_sea = np.array([e["kind"] == "sea" for e in edges])
    crest = np.array([e.get("crest_m", 0) for e in edges], np.float64)

    def graph(w, use_sea):
        m = np.isfinite(w) & (use_sea | ~is_sea)
        g = csr_matrix((np.r_[w[m], w[m]], (np.r_[ea[m], eb[m]], np.r_[eb[m], ea[m]])), shape=(NR, NR))
        return g

    def heart_regions(heart):
        out = []
        for lat, lon, rad in heart:
            c = sphere.latlon_to_xyz(lat, lon)
            d = R_km * np.arccos(np.clip(xyz @ c, -1, 1))
            sel = np.where((d < rad) & livable)[0]
            if len(sel) == 0:
                sel = np.array([int(np.argmin(np.where(livable, d, np.inf)))])
            out.append((sel, d[sel], rad))
        return out

    # refuges from later farmers: rugged, marsh, small islands, forest off the farmland,
    # magic ground, dry ground nobody farms
    refuge = np.clip(np.maximum.reduce([up(F.rug, 300, 1500), _isin(F.b, [MARSH, MANGROVE, LILY]), F.small,
                                        0.7 * _isin(F.b, FOREST) * (1 - F.farm), (special_r := (
                                            np.bincount(reg[ok], weights=(special[ok] > 0), minlength=NR)
                                            / np.maximum(np.bincount(reg[ok], minlength=NR), 1))) * 1.5,
                                        _isin(F.b, DRY + [TUNDRA, ALPINE, POLARD])]), 0, 1)
    farmland = F.farm * up(F.dens, 5, 60)

    PE = _peoples()
    pin_h = pins["peoples"]["heartlands"] or {}
    for p in PE:
        if p["name"] in pin_h or p["key"] in pin_h:
            h = pin_h.get(p["name"]) or pin_h.get(p["key"])
            p["heart"] = [(h["lat"], h["lon"], h.get("radius_km", 300))]
    K = len(PE)
    pres = np.zeros((K, NR), np.float64)
    habs = np.zeros((K, NR), np.float64)
    reachd = np.full((K, NR), np.inf)
    for k, p in enumerate(PE):
        if p["hab"] is None:
            continue
        h = np.clip(np.nan_to_num(p["hab"](F).astype(np.float64)), 0, 1.5) * livable
        habs[k] = h
        # early spread: poor ground is slow to cross; nomads move faster
        hb = 0.5 * (h[ea] + h[eb])
        w = days * p["mob"] * (0.6 if p["nomad"] else 1.0) * (1 + 3.0 * np.clip(1 - hb, 0, 1))
        g = graph(w, p["sea"])
        src, d0 = [], []
        for sel, dist0, rad in heart_regions(p["heart"]):
            src += list(sel); d0 += list(dist0 / rad * 0.25 * max(p["reach"], 1))   # the core is reached at once
        # a super-source joined to every heartland region at its start offset
        gg = g.tocoo()
        rows = np.r_[gg.row, np.full(len(src), NR)]; cols = np.r_[gg.col, src]
        vals = np.r_[gg.data, np.maximum(d0, 1e-6)]
        G2 = csr_matrix((vals, (rows, cols)), shape=(NR + 1, NR + 1))
        dist = dijkstra(G2, indices=NR, directed=True)[:NR]
        reachd[k] = dist
        r = max(p["reach"], 0.5)
        pres[k] = np.exp(-(dist / r) ** 2) * h
        log(f"{p['name']:12s} heart {sum(len(s) for s, _, _ in heart_regions(p['heart'])):5d} regions, "
            f"range {(pres[k] > 0.05).sum():6d} regions")

    # ------------------------------------------------------------------ competition
    # weight of a people in a region = presence x farmers' pressure; humans have weight 1
    w = pres.copy()
    for k, p in enumerate(PE):
        if p["relict"]:
            w[k] *= 1 - 0.85 * farmland * (1 - refuge)
    # Wimkhē: in the big court cities near their valley
    sett = json.loads((ST / "s09" / "settlements.json").read_text())
    s_lat = np.array([s["lat"] for s in sett]); s_lon = np.array([s["lon"] for s in sett])
    s_pop = np.array([s["pop"] for s in sett], np.float64)
    s_reg = _region_index(s_lat, s_lon, reg)
    city_pop = np.bincount(np.maximum(s_reg, 0), weights=s_pop * (s_reg >= 0), minlength=NR)
    kw = next(k for k, p in enumerate(PE) if p["key"] == "wimkhe")
    lat0, lon0, rad = PE[kw]["heart"][0]
    dW = R_km * np.arccos(np.clip(xyz @ sphere.latlon_to_xyz(lat0, lon0), -1, 1))
    w[kw] = 0
    s_d = R_km * np.arccos(np.clip(sphere.latlon_to_xyz(s_lat, s_lon).reshape(-1, 3) @ sphere.latlon_to_xyz(lat0, lon0), -1, 1))
    wim_city = s_pop * up(s_pop, 4e4, 1e6) * np.exp(-(s_d / (0.5 * rad)) ** 2) * (s_d < rad) * (s_reg >= 0)
    F.city_pop = city_pop
    kt = next(k for k, p in enumerate(PE) if p["key"] == "tsutkhe")
    kf = [k for k, p in enumerate(PE) if p["follow"] is not None]

    target = np.array([p["target"] for p in PE])
    A = np.ones(K)
    # cap on a people's local weight relative to humans (share <= cap when alone with humans)
    capw = np.array([p["cap"] / max(1 - p["cap"], 1e-6) if p["cap"] < 1 else np.inf for p in PE])
    ksolve = [k for k in range(K) if k not in kf and k != kw]
    for it in range(200):
        Aw = np.minimum(A[:, None] * w, np.where(w > 0, capw[:, None], 0.0))
        tot_w = 1.0 + Aw.sum(0)
        popk = F.pop * Aw / tot_w
        got = popk.sum(1)
        ratio = np.where(got > 0, target / np.maximum(got, 1), 1)
        A[ksolve] *= np.clip(ratio[ksolve], 0.2, 5) ** 0.8
        if np.all(np.abs(ratio[ksolve] - 1) < 0.01):
            break
    Aw = np.minimum(A[:, None] * w, np.where(w > 0, capw[:, None], 0.0))
    tot_w = 1.0 + Aw.sum(0)
    share = Aw / tot_w
    human = 1.0 / tot_w
    # peoples without a heartland (Tsutkhē and others): a small share of the humans, varying smoothly
    ts = np.zeros(NR)
    for j, k in enumerate(kf):
        perm = noise.make_perm(planet.seed + 1101 + 17 * j)
        nz = noise.fbm(xyz.astype(np.float32), 3.0, 3, 2.0, 0.5, 0.0, perm, False).astype(np.float64)
        sk = np.clip(np.nan_to_num(PE[k]["follow"](F, nz)), 0, None) * human * livable
        sk *= target[k] / max((F.pop * sk).sum(), 1)
        share[k] = sk
        if PE[k]["genus"] == "Khēhol":
            ts += sk
        pres[k] = sk > 0
    human = human - share[kf].sum(0)
    # Wimkhē: a few per cent of each court city near their valley
    for _ in range(30):            # at most 15 % of any city, and only near their valley
        wim_city = np.minimum(wim_city * target[kw] / max(wim_city.sum(), 1), 0.15 * s_pop)
    wr = np.bincount(np.maximum(s_reg, 0), weights=wim_city, minlength=NR) / np.maximum(F.pop, 1)
    capr = np.minimum(wr, 0.8 * human)
    fix = np.where(wr > 0, capr / np.maximum(wr, 1e-12), 1.0)        # the region could not hold them all
    wim_city = wim_city * fix[np.maximum(s_reg, 0)]
    wr = capr
    share[kw] = wr
    human = human - wr
    pres[kw] = wr > 0
    popk = F.pop * share
    pop_h = F.pop * human
    shortfall = {PE[k]["name"]: round(float(popk[k].sum() / target[k]), 3) for k in ksolve
                 if abs(popk[k].sum() / target[k] - 1) > 0.02}
    log(f"calibrated in {it + 1} rounds; humans {pop_h.sum() / F.pop.sum():.3f} of all; off-target {shortfall}")

    # ------------------------------------------------------------------ ancestry (Khēhol only)
    kh = [k for k, p in enumerate(PE) if p["genus"] == "Khēhol"]
    land_e = ~is_sea
    # openness of a border: crests and dry ground close it
    dry = _isin(F.b, DRY)
    open_ = np.exp(-crest / 1200.0) * (1 - 0.6 * 0.5 * (dry[ea] + dry[eb]))
    open_[is_sea] *= 0.15
    Wm = csr_matrix((np.r_[open_, open_], (np.r_[ea, eb], np.r_[eb, ea])), shape=(NR, NR))
    deg = np.asarray(Wm.sum(1)).ravel() + 1e-9
    mix = np.clip(0.25 + 0.5 * up(city_pop, 1e5, 3e6), 0, 0.75)          # cities mix more
    anc = np.zeros((len(kh) + 1, NR))
    anc[0] = human + ts                                                      # humans (Tsutkhē breed true? no: counted with hosts)
    for i, k in enumerate(kh):
        anc[i + 1] = share[k] if k not in kf else 0
    anc = anc / np.maximum(anc.sum(0), 1e-9)
    base = anc.copy()
    for _ in range(25):
        nb = (Wm @ anc.T).T / deg
        anc = (1 - mix) * base + mix * nb
    # low background: a few per cent from the genus everywhere it reaches
    glob_mean = (anc * F.pop).sum(1) / F.pop.sum()
    anc = 0.97 * anc + 0.03 * glob_mean[:, None]
    anc /= anc.sum(0)

    # ------------------------------------------------------------------ lineages
    lineages = {}
    gl_land = graph(days, False); gl_sea = graph(days, True)
    for k, p in enumerate(PE):
        if k in kf or k == kw:
            continue
        core = popk[k] > max(2000.0, 0.002 * popk[k].max())
        if core.sum() == 0:
            continue
        idx = np.where(core)[0]
        sub_g = (gl_sea if p["sea"] else gl_land)[idx][:, idx]
        ncomp, lab = connected_components(sub_g, directed=False)
        pieces = []
        for c in range(ncomp):
            ii = idx[lab == c]
            pp = popk[k][ii].sum()
            if pp < max(0.06 * popk[k].sum(), 20000):
                continue
            v = (xyz[ii] * popk[k][ii, None]).sum(0); v /= np.linalg.norm(v)
            la_, lo_ = sphere.xyz_to_latlon(v)
            pieces.append({"pop": int(pp), "regions": int(len(ii)), "lat": round(float(la_), 1),
                           "lon": round(float(lo_), 1)})
        pieces.sort(key=lambda d: -d["pop"])
        lineages[p["key"]] = pieces

    # ------------------------------------------------------------------ cities
    names = ["Humans"] + [p["name"] for p in PE]
    urb = np.array([p["urban"] for p in PE])
    city_out = []
    # migrants: each city draws on the peoples within some days' travel, more the larger
    # it is, weighted by how urban each people is
    gd = graph(days, True)
    s_r = np.maximum(s_reg, 0)
    ur, inv = np.unique(s_r, return_inverse=True)
    dmat = dijkstra(gd, indices=ur, limit=60.0)
    allp = np.vstack([pop_h[None], popk])
    urb1 = np.r_[1.0, urb]
    for si, (s, r) in enumerate(zip(sett, s_reg)):
        if r < 0:
            continue
        tau = 4.0 + 10.0 * up(np.log10(max(s["pop"], 1)), 4.5, 6.7)
        wgt = np.exp(-np.nan_to_num(dmat[inv[si]], posinf=1e9) / tau)
        catch = (allp * wgt).sum(1) * urb1
        catch = catch / max(catch.sum(), 1e-9)
        here = np.r_[human[r], share[:, r]] * np.where(urb1 > 0, 1.0, 0.0)
        here = here / max(here.sum(), 1e-9)
        mixw = 0.35 + 0.4 * up(np.log10(max(s["pop"], 1)), 4.5, 6.7)
        v0 = (1 - mixw) * here + mixw * catch
        loc = v0[1:].copy()
        loc[kf] = share[kf, r]
        hshare = v0[0]
        v = np.r_[hshare, loc]
        v[1 + kw] = 0
        v = v / v.sum() * (1 - wim_city[si] / max(s["pop"], 1))
        v[1 + kw] = wim_city[si] / max(s["pop"], 1)
        top = np.argsort(-v)[:5]
        s2 = dict(s)
        s2["region"] = int(r)
        s2["peoples"] = [[names[i], round(float(v[i]), 3)] for i in top if v[i] >= 0.005]
        city_out.append(s2)

    # ------------------------------------------------------------------ save
    np.save(OUT / "shares.npy", np.vstack([human[None], share]).astype(np.float32))
    np.save(OUT / "ancestry.npy", anc.astype(np.float32))
    np.save(OUT / "presence.npy", pres.astype(np.float32))
    top_r = []
    allsh = np.vstack([human[None], share])
    for r in range(NR):
        o = np.argsort(-allsh[:, r])[:4]
        top_r.append([[int(i), round(float(allsh[i, r]) * 100, 1)] for i in o if allsh[i, r] >= 0.01])
    (OUT / "regions_top.json").write_text(json.dumps({"names": names, "regions": top_r}, separators=(",", ":")))
    (OUT / "settlements.json").write_text(json.dumps(city_out, separators=(",", ":")))
    cont = {}
    for nm, (la_, lo_) in {"Vēsadō": (24.3, -100.5), "Ēkudō": (-35.2, 134.9), "Selidō": (-39.7, -123.8),
                           "Nuzudō": (19.4, 20.8)}.items():
        rr = int(_region_index(np.array([la_]), np.array([lo_]), reg)[0])
        cont[nm] = lm == lm[rr]
    out_p = [{"key": "humans", "name": "Humans", "article": "humans", "genus": "Khēhol",
              "pop": int(pop_h.sum()), "urban_share": None}]
    for k, p in enumerate(PE):
        tot = float(popk[k].sum())
        heart = p["heart"]
        by_c = {nm: round(float(popk[k][m].sum() / max(tot, 1)), 3) for nm, m in cont.items()}
        if k in kf:      # too thin to be listed in a city's mix, but there all the same
            in_city = float((s_pop * share[k, np.maximum(s_reg, 0)] * (s_reg >= 0)).sum())
        else:
            in_city = sum(c["pop"] * dict(c["peoples"]).get(p["name"], 0) for c in city_out)
        rng = popk[k] > (50 if k in kf else 1000)
        out_p.append({"key": p["key"], "name": p["name"], "article": p["article"], "genus": p["genus"],
                      "pop": int(tot), "target": int(p["target"]), "heart": heart, "reach_days": p["reach"],
                      "relict": p["relict"], "urban": p["urban"], "nomad": p["nomad"], "seafaring": p["sea"],
                      "range_regions": int(rng.sum()),
                      "range_km2": int(F.area[rng].sum()),
                      "max_share": round(float(share[k].max()), 3),
                      "majority_regions": int(((share[k] > human) & (share[k] >= share.max(0))).sum()),
                      "in_settlements": int(in_city), "by_continent": by_c,
                      "lineages": lineages.get(p["key"], []), "note": p["note"]})
    out_p[0]["by_continent"] = {nm: round(float(pop_h[m].sum() / pop_h.sum()), 3) for nm, m in cont.items()}
    (OUT / "peoples.json").write_text(json.dumps(out_p, ensure_ascii=False, indent=1))
    main = np.argmax(allsh, 0)
    hshare = pop_h.sum() / F.pop.sum()
    stats = {"humans_share": round(float(hshare), 3), "peoples": K + 1,
             "regions_with_non_human_majority": int((main > 0).sum()),
             "off_target": shortfall,
             "population": {p["name"]: p["pop"] for p in out_p}}
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1))
    log(json.dumps(stats, ensure_ascii=False)[:400])
    return stats
