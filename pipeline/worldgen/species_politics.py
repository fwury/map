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
    return np.isin(F.b, bs)


# people key -> list of (subgroup, form, structure name, government, test). The first test
# that a region passes decides its subgroup; the last entry is the default.
SUBGROUPS = {
    "gulikhe": [
        ("The Lily-Sea Folk", "stateless", None, None, lambda F: _b(F, LILY)),
        ("The Marsh Clans", "stateless", None, None, lambda F: _b(F, MARSH) & ~F.coast),
        ("The Terrace Serpent-Clans", "commons", "serpent-clans", None, lambda F: F.relief > 900),
        ("The Monsoon Port-Principalities", "principalities", "port principality",
         "merchant princes", lambda F: F.coast & (F.dcoast < 60)),
        ("The Stilt-City Kingdoms", "kingdoms", "stilt-city kingdom",
         "sacred monarchy bound by oaths to the swamp powers (deposed if the floods fail)",
         lambda F: _b(F, MANGROVE, TRAINF, SUBTROP) & (F.live != 1)),
        ("The Coiled Throne", "empire", "delta empire",
         "hereditary court with a priesthood of river powers and a corps of hydraulic engineers",
         lambda F: np.ones(F.n, bool)),
    ],
    "berkapkhe": [
        ("The Thorn-Country Herders", "stateless", None, None, lambda F: _b(F, XERIC, SAVANNA) | (F.live == 3)),
        ("The Red Cities", "cities", "red city", "merchant council",
         lambda F: (F.p < 650) | _b(F, COLDD, HOTD, STEPPE)),
        ("The Valley Clans", "commons", "valley clan assemblies", None, lambda F: F.relief > 1300),
        ("The Iron Khanates", "kingdoms", "iron khanate", "khan with a fortress nobility",
         lambda F: np.ones(F.n, bool)),
    ],
    "nukhkhe": [
        ("The Dust Wanderers", "stateless", None, None, lambda F: F.mana < 0.15),
        ("The Harbour Guild-Towns", "embedded", None, None, lambda F: F.city & F.coast & ~F.island),
        ("The Pumice Drifters", "stateless", None, None, lambda F: F.island & (F.lm_area < 2e4)),
        ("The Ash-Isle Commons", "confederacy", "island commonwealth",
         "village assemblies and craft guilds, with no king", lambda F: F.island),
        ("The Rift Smith-Clans", "commons", "smith-clans", None, lambda F: F.relief > 900),
        ("The Fault-Line Farmers", "commons", "rebuilding communes", None, lambda F: np.ones(F.n, bool)),
    ],
    "nahkhe": [
        ("The Coral-Tower Peoples", "stateless", None, None, lambda F: _b(F, CORAL)),
        ("The Kelp Coast Clans", "stateless", None, None, lambda F: (np.abs(F.lat) > 38) | _b(F, KELP)),
        ("The Upwelling Fleets", "stateless", None, None, lambda F: F.p < 500),
        ("The Lagoon Kingdoms", "kingdoms", "lagoon kingdom", "king chosen from the families of the best divers",
         lambda F: F.island | (F.dcoast < 40)),
        ("The Pearl Houses", "principalities", "pearl house", "great family house headed by its best divers",
         lambda F: np.ones(F.n, bool)),
    ],
    "hirkhe": [
        ("The Singing Stone Clans", "stateless", None, None, lambda F: _b(F, SINGING)),
        ("The Mirrorflat Pilgrim Towns", "cities", "pilgrim town", "shrine priesthood",
         lambda F: _b(F, SALT, GYPSUM)),
        ("The Lava-Country Forges", "principalities", "forge principality", "forge-masters' council",
         lambda F: _b(F, BASALT) | (F.dvolc < 200)),
        ("The Ember Steppe Herders", "stateless", None, None, lambda F: _b(F, STEPPE, FSTEPPE, COLDD) | (F.t < 14)),
        ("The Salt Caravaneers", "stateless", None, None, lambda F: np.ones(F.n, bool)),
    ],
    "alakapkhe": [
        ("The Root-Bridge Builders", "stateless", None, None, lambda F: ~_b(F, CANOPY) & (F.p > 2200)),
        ("The Upper-Crown Towns", "cities", "crown-town", "council of elders",
         lambda F: _b(F, CANOPY) & (F.dens > 25)),
        ("The Deck Lineages", "stateless", None, None, lambda F: np.ones(F.n, bool)),
    ],
    "hunkhe": [
        ("Savanna Hunkhē", "kingdoms", "hunting kingdom", "king chosen by tests of tracking",
         lambda F: _b(F, SAVANNA, XERIC, TDRY, STEPPE, FSTEPPE)),
        ("River Hunkhē", "embedded", None, None, lambda F: np.ones(F.n, bool)),
    ],
    "lamhankhe": [
        ("The Lake Courts", "kingdoms", "lake court", "monarch who reigns three or four centuries",
         lambda F: (F.lake_near) & (F.mana > 0.5)),
        ("The Valley Retreats", "stateless", None, None, lambda F: F.relief > 1200),
        ("The Forest Holds", "stateless", None, None, lambda F: np.ones(F.n, bool)),
    ],
    "mulpik": [
        ("Storm Mulpik", "stateless", None, None, lambda F: F.coast | (F.relief < 500)),
        ("Mountain Mulpik", "principalities", "martial order", "grand master of a martial order",
         lambda F: np.ones(F.n, bool)),
    ],
    "talkhe": [
        ("The Pinnacle Refuges", "stateless", None, None, lambda F: _b(F, STONEF) | (F.relief > 1200)),
        ("The Crystal Wardens", "stateless", None, None, lambda F: _b(F, STEPPE, COLDD, FSTEPPE) | (F.live == 3)),
        ("The Grown Cities", "cities", "grown city", "council of the eldest", lambda F: np.ones(F.n, bool)),
    ],
    "dalkhe": [
        ("The Cloudsea Herders", "stateless", None, None, lambda F: F.e > 2500),
        ("The Summit Hermitages", "commons", "summit hermitages", None, lambda F: np.ones(F.n, bool)),
    ],
    "alawankhe": [
        ("Duskleaf Alawankhē", "confederacy", "forest confederacy", "council of the forest clans",
         lambda F: _b(F, DUSK)),
        ("Old-Growth Alawankhē", "stateless", None, None, lambda F: np.ones(F.n, bool)),
    ],
    "hanekhe": [
        ("The Herd-Keepers", "stateless", None, None, lambda F: _b(F, STEPPE, FSTEPPE, SAVANNA) | (F.live == 3)),
        ("The Basin Farmers", "principalities", "giants' basin realm", "assembly of the basin towns",
         lambda F: np.ones(F.n, bool)),
    ],
    "hittup": [
        ("Hittup herd-lineages", "commons", "herd-lineages", None, lambda F: np.ones(F.n, bool)),
    ],
}
FORM_STATE = {"empire", "kingdoms", "principalities", "cities", "confederacy"}
# (strength, reach in travel days, seats per million of heartland people, max seats)
FORM_GROW = {"empire": (1.0, 150.0, 0.0, 1), "kingdoms": (0.7, 60.0, 1 / 12e6, 4),
             "principalities": (0.5, 14.0, 1 / 3e6, 6), "cities": (0.5, 8.0, 1 / 2.5e6, 6),
             "confederacy": (0.6, 80.0, 0.0, 1)}


class Feat:
    """Region features the subgroup tests use."""
    def __init__(self, **kw):
        self.__dict__.update(kw)
        self.n = len(kw["b"])


def assign(F, key):
    """Subgroup index per region for one people (all regions; mask by its presence)."""
    sg = SUBGROUPS[key]
    out = np.full(F.n, len(sg) - 1)
    done = np.zeros(F.n, bool)
    for k, (_, _, _, _, test) in enumerate(sg):
        m = test(F) & ~done
        out[m] = k
        done |= m
    return out
