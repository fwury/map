"""Human culture types of the culture palette (docs/lore/cultures.md), placed region by region.

Each inhabited region gets the culture type its landscape and way of life call for: biome,
livelihood, height and relief, distance to the coast, islands, volcanoes and nearby deserts.
The states stage reads the political form of each type (rival city-states, feuding
lordships, confederations, caravan states, stateless bands ...) and builds the map to match.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.spatial import cKDTree

# key: (name, political form, how the states stage treats it)
#   form: "state"      kingdoms and empires grow here as usual
#         "patchwork"  rival small polities; large states find it costly, city-states or zones
#         "special"    a political form of its own, seeded by the states stage
#         "stateless"  bands, age-sets, kin groups; states avoid it
CULTURES = {
    "canal":      ("Canal Cities", "patchwork"),
    "temple":     ("Temple-Kingdoms", "state"),
    "clan":       ("Clan Kingdoms", "patchwork"),
    "courtly":    ("Courtly Rice States", "state"),
    "olive":      ("Olive Republics", "patchwork"),
    "terrace":    ("Terrace Patchwork", "patchwork"),
    "plateau":    ("Plateau Monasteries", "special"),
    "ash":        ("Ash-Soil Farmers", "state"),
    "horse":      ("Horse Confederations", "special"),
    "cattle":     ("Cattle Age-Sets", "stateless"),
    "bronze":     ("Bronze Kingdoms", "state"),
    "caravan":    ("Caravan Empires", "special"),
    "oasis":      ("Tent-and-Oasis Peoples", "special"),
    "dryforage":  ("Dryland Foragers", "stateless"),
    "canopy":     ("Canopy Peoples", "stateless"),
    "riverforest": ("River-Forest Horticulturalists", "stateless"),
    "oracle":     ("Oracle Towns", "state"),
    "reed":       ("Reed-Marsh Folk", "stateless"),
    "taiga":      ("Taiga Herder-Hunters", "stateless"),
    "icecoast":   ("Ice-Coast Hunters", "stateless"),
    "salmon":     ("Salmon Coast", "special"),
    "archipelago": ("Archipelago Traders", "special"),
    "navigators": ("Ocean Navigators", "special"),
    "coldsea":    ("Cold-Sea Raiders", "special"),
    "reef":       ("Reef-Builders", "stateless"),
}
KEYS = list(CULTURES)
IDX = {k: i for i, k in enumerate(KEYS)}

# biomes (Stage 7 numbering)
POLARD, TUNDRA, ALPINE, TAIGA, TCONIF, TBROAD, TRAIN, MEDIT, STEPPE, COLDD, HOTD, XERIC, SAVANNA, \
    TDRY, TRAINF, CLOUD, MANGROVE, MARSH, CANOPY, CORAL, SALT, RIPARIAN, FSTEPPE, DUSK, VIOLET, GOLD, RUST, \
    GYPSUM, ICEBLADE, STONEF, LILY, BASALT, FOGD, SINGING, SUBTROP, TWOOD, KELP = range(2, 39)
DESERT = [COLDD, HOTD, SALT, GYPSUM, FOGD, SINGING]
# livelihoods (Stage 9)
RAIN, RICE, IRRIG, HERD, FORAGE, FISH, NICHE = range(7)


def classify(regs, xyz, R_km, cont_lm, volcanoes):
    """Culture index per region (-1 where nobody lives).
    cont_lm: landmass ids of the four continents. volcanoes: list of {lat, lon}."""
    NR = len(regs)
    col = lambda k: np.array([r[k] for r in regs], np.float64)
    lat, pop, t, p, e, emax = col("lat"), col("pop"), col("t_c"), col("precip_mm"), col("elev_m"), col("elev_max_m")
    area, river = col("area_km2"), col("river_m3s")
    b = col("biome").astype(int); live = col("livelihood").astype(int); lm = col("landmass").astype(int)
    coast = col("coast") > 0
    dens = pop / np.maximum(area, 1)
    chord = lambda km_: 2 * math.sin(km_ / R_km / 2)
    tokm = lambda d_: 2 * R_km * np.arcsin(np.clip(d_ / 2, 0, 1))

    def dist_to(mask):
        if not mask.any():
            return np.full(NR, np.inf)
        d_, _ = cKDTree(xyz[mask]).query(xyz)
        return tokm(d_)
    d_coast = dist_to(coast)
    d_hotd = dist_to(np.isin(b, [HOTD, GYPSUM, FOGD, SINGING]))
    d_sav = dist_to(np.isin(b, [SAVANNA]))
    if volcanoes:
        vx = np.array([[math.cos(math.radians(v["lat"])) * math.cos(math.radians(v["lon"])),
                        math.cos(math.radians(v["lat"])) * math.sin(math.radians(v["lon"])),
                        math.sin(math.radians(v["lat"]))] for v in volcanoes])
        d_volc = tokm(cKDTree(vx).query(xyz)[0])
    else:
        d_volc = np.full(NR, np.inf)
    island = ~np.isin(lm, list(cont_lm))
    kdt = cKDTree(xyz)
    # distance to each continent: the bridging archipelago lies near two of them
    dc = np.stack([dist_to(lm == c) for c in cont_lm], 1)
    dc.sort(1)
    bridge = island & (dc[:, 0] + dc[:, 1] < 7500) & (np.abs(lat) < 40) & (dc[:, 0] > 150)
    # the canal cities: irrigated land in dry basins, where it forms a real core (with the
    # farmland between its canals)
    canal0 = (live == IRRIG) & ((p < 700) | np.isin(b, DESERT))
    w0 = np.where(canal0, pop, 0.0)
    core = np.zeros(NR, bool)
    for r in np.where(canal0)[0]:
        nb = kdt.query_ball_point(xyz[r], chord(400))
        core[r] = w0[nb].sum() > 0.25 * pop[nb].sum() and w0[nb].sum() > 1.5e6
    canal = np.zeros(NR, bool)
    if core.any():
        dcore = tokm(cKDTree(xyz[core]).query(xyz)[0])
        canal = (dcore < 120) & np.isin(live, [RAIN, IRRIG, RICE]) & ((p < 900) | np.isin(b, DESERT))
    relief = emax - e
    cu = np.full(NR, -1)
    for r in range(NR):
        if pop[r] <= 0:
            continue
        bb, lv, la = b[r], live[r], abs(lat[r])
        if bb == CORAL:
            k = "reef"
        elif bb == CANOPY:
            k = "canopy"
        elif bb in (MARSH, LILY, MANGROVE):
            k = "reed"
        elif island[r] and la > 45:
            k = "coldsea"
        elif bridge[r]:
            k = "archipelago"
        elif island[r] and dc[r, 0] > 700:
            k = "navigators"
        elif e[r] >= 3000 or (e[r] >= 2400 and relief[r] < 1500 and bb in (COLDD, ALPINE, STEPPE, TUNDRA, POLARD, XERIC, FSTEPPE)):
            k = "plateau"
        elif lv == FORAGE and bb in DESERT + [XERIC]:
            k = "dryforage"
        elif bb in (POLARD, TUNDRA, ICEBLADE):
            k = "icecoast"
        elif bb == TAIGA:
            k = ("coldsea" if (coast[r] and la > 50 and dens[r] > 4) else
                 "clan" if dens[r] > 12 else "taiga")
        elif canal[r]:
            k = "canal"
        elif bb in DESERT:
            k = "oasis"
        elif lv == RICE:
            k = "temple" if t[r] >= 20 else "courtly"
        elif lv == HERD or bb in (STEPPE, FSTEPPE) and dens[r] < 8:
            k = ("horse" if t[r] < 14 else
                 "caravan" if d_hotd[r] < 500 else "cattle")
        elif lv in (RAIN, IRRIG, NICHE) and e[r] >= 800 and d_volc[r] < 250 and t[r] >= 12:
            k = "ash"
        elif relief[r] > 1600 or (e[r] > 1800 and relief[r] > 900):
            k = "terrace"
        elif bb == MEDIT:
            k = "olive" if d_coast[r] < 300 else "clan"
        elif bb == TRAIN:
            k = "salmon" if d_coast[r] < 250 else "clan"
        elif bb in (TCONIF, TBROAD, TWOOD, DUSK, GOLD, RUST, STEPPE, FSTEPPE):
            k = "coldsea" if (d_coast[r] < 120 and la > 50) else "clan"
        elif bb == SUBTROP:
            k = "courtly"
        elif bb in (SAVANNA, XERIC):
            k = "caravan" if d_hotd[r] < 600 else ("cattle" if lv == HERD else "bronze")
        elif bb == TDRY:
            k = "caravan" if d_hotd[r] < 400 else "bronze"
        elif bb in (TRAINF, CLOUD, VIOLET, RIPARIAN, STONEF, BASALT, KELP):
            k = "oracle" if (dens[r] >= 14 or d_sav[r] < 300) else "riverforest"
        else:
            k = "taiga" if t[r] < 3 else ("clan" if t[r] < 15 else "bronze")
        cu[r] = IDX[k]
    return cu
