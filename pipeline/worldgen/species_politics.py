"""Politics of the non-human peoples, from the subgroups in their encyclopedia articles
(encyclopedia/peoples/species/*.md).

Each subgroup gets the landscape it lives in (a test on the region's features) and the
political form its article describes. Only some form states:

  empire        one large state
  kingdoms      a few mid-sized states
  principalities, cities   small states: principalities, city-states, town councils
  confederacy   one loose state
  commons       a patchwork of assemblies, guilds or clans: a zone, not a state
  stateless     bands, lineages, clans, nomads, hermitages: no state
  embedded      lives inside other peoples' states and cities (guilds, hidden lineages)

A subgroup forms states only if at least STATE_MIN people of it live in its own heartland
(where they are 30 % or more of the population). The peoples who live in another layer
(below the ground, in the canopy) keep their own realms (VERTICAL in the states stage).
"""
from __future__ import annotations

import numpy as np

STATE_MIN = 1.2e6

# biomes (Stage 7 numbering)
(POLARD, TUNDRA, ALPINE, TAIGA, TCONIF, TBROAD, TRAIN, MEDIT, STEPPE, COLDD, HOTD, XERIC, SAVANNA, TDRY, TRAINF,
 CLOUD, MANGROVE, MARSH, CANOPY, CORAL, SALT, RIPARIAN, FSTEPPE, DUSK, VIOLET, GOLD, RUST, GYPSUM, ICEBLADE, STONEF,
 LILY, BASALT, FOGD, SINGING, SUBTROP, TWOOD, KELP) = range(2, 39)


def _b(F, *bs):
    return np.isin(F.b, bs).astype(float)


def _near(F, *bs):
    """Closeness to the nearest region of these biomes: 1 there, falling off over 1,500 km."""
    return 1.0 - np.clip(F.dist(bs) / 1500.0, 0, 1)


def _dry(F):
    return 1.0 - np.clip(F.p / 1500.0, 0, 1)


def _rel(F):
    return np.clip(F.relief / 2000.0, 0, 1)


def _shore(F):
    return 1.0 - np.clip(F.dcoast / 300.0, 0, 1)


# people key -> list of (subgroup, form, structure name, government, share, score). Each
# subgroup in turn takes the regions that score highest for it among those not yet taken,
# until it holds its share of the people (the shares are from the article). The last entry
# takes the rest. Scores are rough and smooth, so subgroups come out as coherent areas.
SUBGROUPS = {
    "gulikhe": [
        ("The Lily-Sea Folk", "stateless", None, None, 0.11, lambda F: _near(F, LILY) + 0.3 * _b(F, MARSH)),
        ("The Terrace Serpent-Clans", "commons", "serpent-clans", None, 0.12, lambda F: _rel(F)),
        ("The Marsh Clans", "stateless", None, None, 0.11, lambda F: _near(F, MARSH, MANGROVE)),
        ("The Monsoon Port-Principalities", "principalities", "port principality", "merchant princes", 0.135,
         lambda F: _shore(F) + 0.3 * F.city),
        ("The Stilt-City Kingdoms", "kingdoms", "stilt-city kingdom",
         "sacred monarchy bound by oaths to the swamp powers (deposed if the floods fail)", 0.17,
         lambda F: _near(F, TRAINF, MANGROVE, MARSH) + 0.3 * _b(F, TRAINF)),
        ("The Coiled Throne", "empire", "delta empire",
         "hereditary court with a priesthood of river powers and a corps of hydraulic engineers", None, None),
    ],
    "berkapkhe": [
        ("The Red Cities", "cities", "red city", "merchant council", 0.25, lambda F: _dry(F) + 0.4 * F.city),
        ("The Thorn-Country Herders", "stateless", None, None, 0.155,
         lambda F: _dry(F) + 0.3 * (F.live == 3) + 0.2 * _b(F, MEDIT, XERIC, SAVANNA)),
        ("The Valley Clans", "commons", "valley clan assemblies", None, 0.25, lambda F: _rel(F)),
        ("The Iron Khanates", "kingdoms", "iron khanate", "khan with a fortress nobility", None, None),
    ],
    "nukhkhe": [
        ("The Dust Wanderers", "stateless", None, None, 0.05, lambda F: -F.mana),
        ("The Harbour Guild-Towns", "embedded", None, None, 0.16, lambda F: _shore(F) + 0.6 * F.city),
        ("City Nukhkhē", "embedded", None, None, 0.115, lambda F: F.city + np.clip(F.dens / 300.0, 0, 1)),
        ("The Pumice Drifters", "stateless", None, None, 0.1, lambda F: _shore(F) + 0.5 * F.island),
        ("The Ash-Isle Commons", "confederacy", "island commonwealth",
         "village assemblies and craft guilds, with no king", 0.19,
         lambda F: 0.5 * F.island + _shore(F) + (1 - np.clip(F.dvolc / 800.0, 0, 1))),
        ("The Rift Smith-Clans", "commons", "smith-clans", None, 0.16, lambda F: _rel(F)),
        ("The Fault-Line Farmers", "commons", "rebuilding communes", None, None, None),
    ],
    "nahkhe": [
        ("The Kelp Coast Clans", "stateless", None, None, 0.2, lambda F: np.abs(F.lat) / 60.0 + 0.3 * _near(F, KELP)),
        ("The Upwelling Fleets", "stateless", None, None, 0.12, lambda F: _dry(F)),
        ("The Coral-Tower Peoples", "stateless", None, None, 0.2, lambda F: _near(F, CORAL)),
        ("The Lagoon Kingdoms", "kingdoms", "lagoon kingdom", "king chosen from the families of the best divers", 0.2,
         lambda F: 0.6 * F.island + (1 - np.abs(F.lat) / 60.0)),
        ("The Pearl Houses", "principalities", "pearl house", "great family house headed by its best divers",
         None, None),
    ],
    "hirkhe": [
        ("The Singing Stone Clans", "stateless", None, None, 0.136, lambda F: _near(F, SINGING)),
        ("The Mirrorflat Pilgrim Towns", "cities", "pilgrim town", "shrine priesthood", 0.136,
         lambda F: _near(F, SALT, GYPSUM) + 0.3 * F.city),
        ("The Lava-Country Forges", "principalities", "forge principality", "forge-masters' council", 0.27,
         lambda F: (1 - np.clip(F.dvolc / 1500.0, 0, 1)) + 0.5 * _near(F, BASALT)),
        ("The Ember Steppe Herders", "stateless", None, None, 0.18,
         lambda F: -F.t / 30.0 + 0.3 * _b(F, STEPPE, FSTEPPE, COLDD) + 0.2 * (F.live == 3)),
        ("The Salt Caravaneers", "stateless", None, None, None, None),
    ],
    "alakapkhe": [
        ("The Root-Bridge Builders", "stateless", None, None, 0.2,
         lambda F: (1 - _b(F, CANOPY)) + np.clip(F.p / 3000.0, 0, 1)),
        ("The Upper-Crown Towns", "cities", "crown-town", "council of elders", 0.35,
         lambda F: _b(F, CANOPY) + np.clip(F.dens / 100.0, 0, 1) + 0.3 * F.city),
        ("The Deck Lineages", "stateless", None, None, None, None),
    ],
    "hunkhe": [
        ("River Hunkhē", "embedded", None, None, 0.4, lambda F: np.log1p(F.river) / 8.0 + 0.3 * F.city),
        ("Savanna Hunkhē", "kingdoms", "hunting kingdom", "king chosen by tests of tracking", None, None),
    ],
    "lamhankhe": [
        # the elves: courts that rule their own lakes and nothing beyond, so no state
        ("The Lake Courts", "commons", "lake courts", None, 0.48,
         lambda F: F.lake_near.astype(float) + F.mana),
        ("The Valley Retreats", "stateless", None, None, 0.2, lambda F: _rel(F)),
        ("The Forest Holds", "stateless", None, None, None, None),
    ],
    "mulpik": [
        ("Storm Mulpik", "stateless", None, None, 0.29, lambda F: _shore(F) - _rel(F)),
        ("Mountain Mulpik", "principalities", "martial order", "grand master of a martial order", None, None),
    ],
    "talkhe": [
        ("The Pinnacle Refuges", "stateless", None, None, 0.215, lambda F: _rel(F) + 0.5 * _near(F, STONEF)),
        ("The Crystal Wardens", "stateless", None, None, 0.35,
         lambda F: _dry(F) + 0.3 * (F.live == 3) + 0.3 * _b(F, STEPPE, COLDD, FSTEPPE)),
        ("The Grown Cities", "cities", "grown city", "council of the eldest", None, None),
    ],
    "dalkhe": [
        ("The Isle-Crossers", "stateless", None, None, 0.1, lambda F: F.island + _shore(F)),
        ("The Cloudsea Herders", "stateless", None, None, 0.5, lambda F: F.e / 3000.0),
        ("The Summit Hermitages", "commons", "summit hermitages", None, None, None),
    ],
    "alawankhe": [
        ("Duskleaf Alawankhē", "confederacy", "forest confederacy", "council of the forest clans", 0.375,
         lambda F: _near(F, DUSK)),
        ("Turning-Wood Alawankhē", "stateless", None, None, 0.25, lambda F: _near(F, VIOLET, GOLD, RUST)),
        ("Old-Growth Alawankhē", "stateless", None, None, None, None),
    ],
    "hanekhe": [
        ("The Herd-Keepers", "stateless", None, None, 0.375, lambda F: _dry(F) + 0.3 * (F.live == 3)),
        ("The Basin Farmers", "principalities", "giants' basin realm", "assembly of the basin towns", None, None),
    ],
    "hittup": [
        ("Hittup herd-lineages", "commons", "herd-lineages", None, None, None),
    ],
}
FORM_STATE = {"empire", "kingdoms", "principalities", "cities", "confederacy"}
# (strength, reach in travel days, seats per million of heartland people, max seats)
FORM_GROW = {"empire": (1.0, 150.0, 0.0, 1), "kingdoms": (0.7, 60.0, 1 / 12e6, 4),
             "principalities": (0.5, 14.0, 1 / 3e6, 6), "cities": (0.5, 8.0, 1 / 2.5e6, 6),
             "confederacy": (0.6, 80.0, 0.0, 1)}


class Feat:
    """Region features the subgroup scores use."""
    def __init__(self, **kw):
        self.__dict__.update(kw)
        self.n = len(kw["b"])
        self._dist = {}

    def dist(self, bs):
        """Distance in km to the nearest region of these biomes (inf if there is none)."""
        key = tuple(sorted(bs))
        if key not in self._dist:
            from scipy.spatial import cKDTree
            m = np.isin(self.b, bs)
            if not m.any():
                self._dist[key] = np.full(self.n, np.inf)
            else:
                d = cKDTree(self.xyz[m]).query(self.xyz)[0]
                self._dist[key] = 2 * self.R_km * np.arcsin(np.clip(d / 2, 0, 1))
        return self._dist[key]


def assign(F, key, w):
    """Subgroup index per region for one people. w: that people's population per region."""
    sg = SUBGROUPS[key]
    out = np.full(F.n, len(sg) - 1)
    free = w > 0
    T = float(w.sum())
    for k, (_, _, _, _, share, score) in enumerate(sg[:-1]):
        sc = np.asarray(score(F), float)
        idx = np.where(free)[0]
        idx = idx[np.argsort(-sc[idx], kind="stable")]
        take = idx[: int(np.searchsorted(np.cumsum(w[idx]), share * T)) + 1]
        out[take] = k
        free[take] = False
    return out
