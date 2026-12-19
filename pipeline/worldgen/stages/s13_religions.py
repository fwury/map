"""Stage 13: religions, a first distribution (planning/religions-brainstorm.md).

Runs on the regions graph (Stage 10), the peoples (Stage 11) and the languages (Stage 12).
It gives where traditions are followed today, not their doctrines; those are for the
religions write-up.

1. **Local traditions.** Every inhabited region has a local tradition, a cluster on the
   travel graph that is cheaper to cross within one language family and one way of life,
   so local religion follows language and ecology loosely. Each local tradition gets a
   character (ancestor-tending, place-power covenants, shamanic bargaining, rain
   contracts, mask societies, ...) from the land, the livelihood and how strong local
   powers are there (substrate density and mana).
2. **Ways of other peoples.** Peoples with languages of their own keep spiritualities of
   their own and convert little. Khēhol peoples away from their core, and the hidden
   peoples, follow the religion of the humans they live among.
3. **Great traditions.** About eighteen traditions that spread beyond their homelands:
   pilgrimage faiths of the bright springs, state cults of the great farming hearths, a
   caravan faith, a contemplative school on a high plateau, a sea-lane cult, an eclipse
   faith, a herders' prophet movement, the godless Quiet of the Emptied Land, and others.
   Oldest first, each spreads over the graph from its homeland. Crossing into another
   language family costs more (much more for state cults, little for trade and maritime
   faiths); strong local powers resist; land already held by an earlier great tradition
   resists. Conversion is partial: the share falls off with distance, cities convert more
   than the countryside, and where local powers are strong more of the old practice stays.

Outputs (build/stages/s13): traditions.json, region_religions.json (per region, the
traditions followed and their shares), dominant.npy (main tradition), folk.npy (local
tradition type), stats.json.
"""
from __future__ import annotations

import json
import math
import time

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from .. import sphere
from ..planet import BUILD, load_planet
from .s11_peoples import (STEPPE, FSTEPPE, SAVANNA, COLDD, XERIC, HOTD, TUNDRA, TAIGA, POLARD, ICE, TRAINF, CANOPY,
                          CLOUD, MANGROVE, MARSH, SALT, GYPSUM, FOGD, SINGING, BASALT, FOREST, TRAIN, TDRY,
                          RIPARIAN, LILY, up)
from .s12_languages import HOST

ST = BUILD / "stages"
OUT = ST / "s13"

# ---------------------------------------------------------------- local tradition types
FOLK = [
    ("ancestors", "Ancestor-tending", "household and lineage rites for the recent dead, whose remnants answer"),
    ("hearth", "Hearth and field powers", "small powers of house, field and granary, fed at the seasons"),
    ("place", "Place-power covenants", "kin-like covenants with the strong powers of forest, spring and hill"),
    ("shamanic", "Shamanic bargaining", "specialists who travel the substrate to bargain with the keepers of game"),
    ("sky", "Sky and ancestors", "a sky power over the herds and the lineage dead, kept by shamans"),
    ("rains", "Rain contracts", "yearly contracts with the weather powers, argued by specialist advocates"),
    ("masks", "Mask societies", "initiates who wear the faces of forest powers and are ridden by them"),
    ("sea", "Sea and weather powers", "offerings to the powers of sea, storm and shoal"),
    ("taboo", "Taboo and navigator lore", "a web of prohibitions that keeps powers and people apart"),
    ("sacrifice", "Sacrificial covenants", "powers fed with captured death, animal and sometimes human"),
    ("peaks", "Peak and pass powers", "the powers of peaks and passes, met in trance and ordeal"),
    ("sites", "Sacred-site memory", "a memorised map of holy places, each with its story and keeper"),
    ("gift", "Gift-feast", "feasts that give wealth away to powers and guests alike"),
    ("custom", "Custom without powers", "on thin ground, where powers are weak: custom, remembrance and craft"),
    ("waters", "River and marsh powers", "the powers of floods, rivers and marshes, placated and married"),
]
FI = {k: i for i, (k, _, _) in enumerate(FOLK)}

# ---------------------------------------------------------------- other peoples' ways
SPECIES_WAYS = {
    "gulikhe": "cave-shrines of the deep powers", "berkapkhe": "lineage rites", "nukhkhe": "craft-philosophies, few gods, no ghosts",
    "nahkhe": "tide and current powers", "hirkhe": "herd-ancestor rites", "alakapkhe": "forest bargains",
    "talkhe": "witness-keeping of the Gnosiclysm", "haneinkhe": "local rites", "lamhankhe": "slow powers and the Lake Court archives",
    "alawankhe": "coupling with the forest's power", "dalkhe": "local rites", "galkhe": "local rites",
    "hanekhe": "local rites", "gawikhe": "the glacier dead, consulted", "hunkhe": "tomb-keeping and scent of remnants",
    "mulpik": "ascetic peak orders", "yappakhkhe": "canopy rites", "watsipik": "harmony: a chord of powers",
    "hapkap": "bargains with marsh powers", "berepkhe": "sky-burial, easing dissolution", "gorder": "ground-song rites",
    "mukpik": "night-forest rites", "hanegawi": "forest-call rites", "khemguli": "being worshipped",
    "gawipakh": "cave-echo rites", "jerin": "pack rites", "dohak": "scent-memory of the colony",
    "pumiin": "drum rites", "senahip": "the mana-born, between person and power", "hittup": "herd-lineage and sky powers",
    "hemgawi": "the pelt as self; the drowned go to the sea", "talin": "colour rites",
}

# ---------------------------------------------------------------- spreading traditions
# Named traditions anchored at real places, then many more generated from CATALOGUE.
# `powers`: the role powers play (None: not about powers at all).
# kind, mode, homeland, start (years ago), budget (travel days), peak share, liturgical language
GREAT = [
    dict(key="dissolution", kind="contemplative school", powers="starvation", mode="monastic", home=("plateau",),
         start=(2600, 3400), budget=330, peak=0.5, liturgy=True,
         note="teaches that no self survives and that powers are parasites to be starved"),
    dict(key="spring-crown", kind="spring pilgrimage faith", powers="union", mode="pilgrimage", home=("place", 9.24, -102.81),
         start=(3000, 4500), budget=220, peak=0.75, liturgy=False, place="the Bright Spring of the Crowned Plain",
         note="the power of the bright spring, fed by pilgrims; its faithful dead are absorbed into it"),
    dict(key="spring-west", kind="spring-keepers' covenant", powers="contract", mode="pilgrimage", home=("place", -0.56, -145.61),
         start=(2500, 4500), budget=200, peak=0.75, liturgy=False, place="a bright spring",
         note="a fortified spring whose keepers sell its power's favours by contract"),
    dict(key="spring-east", kind="spring pilgrimage faith", powers="worship", mode="pilgrimage", home=("place", 1.80, 113.05),
         start=(2500, 4500), budget=200, peak=0.75, liturgy=False, place="a bright spring",
         note="the power of the bright spring, fed by pilgrims"),
    dict(key="caravan", kind="caravan founder-faith", powers="ascended founder", mode="trade", home=("place", 35.35, -102.15),
         start=(1300, 1900), budget=680, peak=0.85, liturgy=True, place="Mirage Country", centres_n=4,
         denominations=6,
         note="an ascended merchant-lawgiver, portable because he belongs to no place; its holy city is the mirage"),
    dict(key="state-1", kind="state god-husbandry", powers="husbandry", mode="state", home=("hearth", 0), start=(2500, 4200),
         budget=260, peak=0.75, liturgy=True,
         note="an imperial priesthood that keeps a few great powers in shape by keeping their myths"),
    dict(key="state-2", kind="bound-god wardens", powers="captivity", mode="state", home=("hearth", 1), start=(2000, 3800),
         budget=260, peak=0.75, liturgy=True, note="a state that holds its gods in wards and feeds them just enough"),
    dict(key="state-3", kind="ancestor-state cult", powers="ascended ancestors", mode="state", home=("hearth", 2),
         start=(1800, 3500), budget=250, peak=0.75, liturgy=True,
         note="the king's ancestors are the state's powers; court history is ritual"),
    dict(key="state-4", kind="temple pantheon and oracles", powers="worship", mode="state", home=("hearth", 3),
         start=(1500, 3200), budget=250, peak=0.75, liturgy=False,
         note="a crowded pantheon, each power with its temple, oracle and masked festival"),
    dict(key="god-king", kind="god-king conduit", powers="conduit", mode="state", home=("rice",), start=(1000, 2000),
         budget=200, peak=0.85, liturgy=False, note="a living king through whom a great power acts"),
    dict(key="sea-lane", kind="sea-lane cult", powers="patronage", mode="maritime", home=("archipelago",),
         start=(1200, 2600), budget=220, peak=0.45, liturgy=False,
         note="strait and storm powers fed by sailors of many nations"),
    dict(key="eclipse", kind="eclipse-hour faith", powers="avoidance", mode="pilgrimage", home=("eclipse",),
         start=(800, 1600), budget=200, peak=0.6, liturgy=False,
         note="the hours when powers weaken are holy; oaths and debts end in the dark"),
    dict(key="quiet", kind="the godless Quiet", powers=None, mode="pilgrimage", home=("place", 31.96, 144.51),
         start=(400, 900), budget=140, peak=0.7, liturgy=False, place="the Emptied Land",
         note="settled where nothing persists; no gods and no ghosts, and an ethic of presence"),
    dict(key="grave-fog", kind="cult of the visible dead", powers=None, mode="pilgrimage", home=("place", 37.21, 105.62),
         start=(1500, 2500), budget=180, peak=0.7, liturgy=False, place="Grave-Fog Valley",
         note="the dead tended until they are visible, and consulted"),
    dict(key="godfall", kind="mourning cult of a fallen god", powers="oblivion refused", mode="pilgrimage",
         home=("godfall",), start=(700, 2000), budget=200, peak=0.65, liturgy=False, place="a Godfall",
         note="mourners of a power that was killed, who keep its name from being taken"),
    dict(key="prophet", kind="herders' prophet movement", powers=None, mode="prophetic", home=("herders",),
         start=(300, 900), budget=260, peak=0.65, liturgy=False, note="a young movement of prophets among the cattle peoples"),
    dict(key="civic", kind="civic philosophy", powers=None, mode="elite", home=("city",), start=(1800, 2600), budget=380,
         peak=0.4, liturgy=True, note="an ethic of coherence held by townspeople and officials"),
    dict(key="charnel", kind="sacrificial temple cult", powers="feeding with death", mode="state",
         home=("place", -4.73, -41.07), start=(1200, 2200), budget=180, peak=0.75, liturgy=False,
         place="the Charnel Terraces", note="the powers of the terraces, fed with captured death"),
    dict(key="witness", kind="witness and oath faith", powers=None, mode="pilgrimage", home=("place", 31.52, -93.85),
         start=(900, 2200), budget=220, peak=0.6, liturgy=False, place="Witness Meadow",
         note="oaths sworn where the grass remembers; the recently dead as witnesses"),
]

# Kinds for the generated traditions: (key, kind, powers, mode, where it tends to arise, note).
# Where: tags scored at the homeland (see `tags` in run).
CATALOGUE = [
    # powers that exist, in many roles
    ("river-covenant", "river covenant", "contract", "pilgrimage", "river farm",
     "a yearly covenant with the river power, renewed by the riverside towns"),
    ("power-marriage", "lineage married to a power", "marriage", "state", "strongS farm",
     "a ruling lineage wedded to a local power; its children half-belong to it"),
    ("god-farmers", "god-farmers' guild", "husbandry", "elite", "city",
     "a guild that raises young powers to order, for towns and patrons that can pay"),
    ("name-forgetters", "name-forgetters", "oblivion", "pilgrimage", "any",
     "a discipline of forgetting a dangerous power's name so that it starves"),
    ("power-hunters", "god-hunters' order", "hunting", "monastic", "mountain weakS",
     "an order that hunts and true-kills powers it judges dangerous"),
    ("mask-feeders", "mask-feeders", "deception", "pilgrimage", "forest strongS",
     "a mask-power fed in public while the true power is kept hungry"),
    ("fever-placation", "fever placation", "process power", "pilgrimage", "rainforest wet",
     "rites to placate the returning fever, a process-power that comes with the rains"),
    ("monsoon-keepers", "monsoon keepers", "process power", "state", "rice wet",
     "a calendar priesthood that feeds the monsoon power at its turnings"),
    ("self-ascenders", "self-ascension sect", "self-ascension", "elite", "city",
     "adepts who try to make themselves powers by compelling attention"),
    ("city-power", "city-power cult", "patronage", "elite", "city dense",
     "a city's own power, fed by its citizens, rival to the next city's"),
    ("absorption", "absorption cult", "union", "pilgrimage", "strongS",
     "the faithful dead are given to the god so as to become part of it"),
    ("strange-mediums", "mediums of a strange power", "never-alive power", "monastic", "strongS mountain",
     "mediums of a power that was never alive and does not think like a person"),
    ("beast-gods", "veneration of living beings", "worshipped beings", "pilgrimage", "forest",
     "great beasts, Hempelar or Khemguli honoured as living gods"),
    ("herd-power", "herd-migration power", "process power", "prophetic", "herd",
     "the power of the great migration, followed and fed by the herding clans"),
    ("storm-oath", "storm-oath brotherhood", "patronage", "maritime", "coast cold",
     "sailors bound by oath to a storm power that spares its own"),
    ("ancestor-ladder", "ancestor ladder", "ascended ancestors", "state", "farm dense",
     "lineage founders raised step by step into small powers by their descendants"),
    ("power-tithers", "tithe to the strongest", "patronage", "trade", "dry",
     "traders who tithe to whichever power rules the road ahead"),
    ("bargain-courts", "bargain courts", "contract", "elite", "city strongS",
     "advocates who argue cases before powers and enforce their contracts"),
    # not about powers
    ("coherence", "philosophy of coherence", None, "elite", "city",
     "an ethic of a sharp, consistent self, which also helps the dead persist"),
    ("rebirth-lineage", "rebirth lineages", None, "pilgrimage", "farm",
     "families that track old souls through children marked by the dead"),
    ("trance-dance", "ecstatic trance-dance", None, "prophetic", "any",
     "night dances to trance; no gods are needed, only the dance"),
    ("law-keepers", "law-keeping community", None, "trade", "city dry",
     "a people defined by a law of purity, food and sabbath, kept wherever they live"),
    ("star-reckoners", "star reckoners", None, "elite", "dry city",
     "astronomers whose calendar orders the year and reads the eclipses"),
    ("craft-mystery", "craft mystery", None, "elite", "city",
     "a guild initiation: the smiths' or scribes' secret knowledge as a way of life"),
    ("guest-right", "guest-right covenant", None, "prophetic", "dry herd",
     "hospitality as the holiest law, binding host, guest and enemy alike"),
    ("wanderers", "ascetic wanderers", None, "monastic", "any",
     "renouncers who own nothing and walk until they dissolve"),
    ("millenarian", "millenarian movement", None, "prophetic", "dense farm",
     "a young movement awaiting the end of the age, led by a prophet"),
    ("memory-school", "memory school", None, "pilgrimage", "any",
     "keeping the names and deeds of the dead without calling them back"),
    ("sceptics", "sceptic school", None, "elite", "city weakS",
     "teaches that every power is a made thing, and refuses to feed any"),
    ("dreamers", "dream readers", None, "pilgrimage", "forest",
     "revelation by dreams, read and shared among the dreamers' lodges"),
    ("healers", "healing order", None, "monastic", "dense",
     "a medicine of the body and its pattern, taught as a way of life"),
    ("festival-league", "festival league", None, "trade", "farm coast",
     "towns bound together by a shared calendar of festivals and games"),
    ("initiates", "mystery initiation", None, "elite", "farm city",
     "initiates who are ritually killed and reborn, and keep the secret"),
    ("warrior-code", "warrior brotherhood", None, "prophetic", "herd",
     "a martial ethic and brotherhood, with a good death as its aim"),
    ("pacifists", "peace communes", None, "monastic", "farm",
     "communes that refuse violence and live by shared labour"),
    ("diviners", "diviners' network", None, "pilgrimage", "any",
     "oracle sites joined in a network; divination is unreliable, and they know it"),
    ("clean-death", "school of the clean death", None, "monastic", "weakS",
     "training to die whole and dissolve cleanly, leaving nothing to be absorbed"),
    ("lineage-law", "lineage law", None, "state", "farm",
     "religion as the law of the lineage: rites, inheritance, purity of descent"),
]
N_GEN = 62          # generated traditions

MODES = {   # language-border cost, sea multiplier, local-power resistance
    "pilgrimage": dict(lang=1.0, sea=1.5, res=1.2),
    "state": dict(lang=2.5, sea=2.0, res=1.0),
    "trade": dict(lang=0.3, sea=0.6, res=1.0),
    "monastic": dict(lang=0.6, sea=1.5, res=2.5),
    "maritime": dict(lang=0.4, sea=0.25, res=1.0),
    "prophetic": dict(lang=0.8, sea=3.0, res=1.0),
    "elite": dict(lang=0.7, sea=0.8, res=0.6),
}

CONT = {"Bēsadō": (24.3, -100.5), "Ēkudō": (-35.2, 134.9), "Selidō": (-39.7, -123.8), "Nuzudō": (19.4, 20.8)}


def run(n: int = 2048) -> dict:
    t0 = time.time()
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    planet = load_planet()
    R_km = planet.radius_km
    rng = np.random.default_rng(planet.seed + 1301)
    OUT.mkdir(parents=True, exist_ok=True)
    regs = json.loads((ST / "s10" / "regions.json").read_text())
    edges = json.loads((ST / "s10" / "edges.json").read_text())
    NR = len(regs)
    col = lambda k: np.array([r[k] for r in regs], np.float64)
    lat, lon, area, pop = col("lat"), col("lon"), col("area_km2"), col("pop")
    t, p, e, emax = col("t_c"), col("precip_mm"), col("elev_m"), col("elev_max_m")
    mana = col("mana")
    rug = emax - e
    b = col("biome").astype(int)
    live = col("livelihood").astype(int)
    coast = col("coast") > 0
    ice = col("ice")
    river = col("river_m3s")
    lm = col("landmass").astype(int)
    lm_area = np.bincount(lm, weights=area)
    small_isl = lm_area[lm] < 60_000
    dens = pop / np.maximum(area, 1)
    xyz = sphere.latlon_to_xyz(lat, lon).reshape(-1, 3)
    livable = (pop > 0) & (ice < 0.8)

    # how strong local powers are: substrate density, mana, and the Stage 8 conditions
    grid = np.load(ST / "s10" / "regions.npy")
    g = grid.shape[1]
    sub = np.load(ST / "s08" / "substrate.npy").astype(np.float32) / 255
    cond = np.load(ST / "s08" / "conditions.npy")
    ecl = np.load(ST / "s08" / "eclipse_belt.npy").astype(np.float32)
    f = sub.shape[1] // g

    def per_region(a):
        a = a.reshape(6, g, f, g, f).mean((2, 4)) if f > 1 else a
        m = grid >= 0
        s = np.bincount(grid[m], weights=a[m], minlength=NR)
        c = np.bincount(grid[m], minlength=NR)
        return s / np.maximum(c, 1)
    subr = per_region(sub)
    weak = per_region(np.isin(cond, [2, 3]).astype(np.float32))      # fading, drained
    claimed = per_region((cond == 5).astype(np.float32))
    eclr = per_region(ecl)
    S = np.clip(0.65 * up(subr, 0.15, 0.85) + 0.35 * mana, 0, 1) * (1 - 0.6 * weak) + 0.5 * claimed
    # as a rank among inhabited regions, so the types spread over the whole range
    order_ = np.argsort(np.where(livable, S, np.inf))
    rank = np.empty(NR); rank[order_] = np.arange(NR)
    S = np.clip(rank / max(livable.sum() - 1, 1), 0, 1)

    # cities
    setl = json.loads((ST / "s11" / "settlements.json").read_text())
    city = np.zeros(NR)
    for s_ in setl:
        city[s_["region"]] += s_["pop"]
    urb = np.clip(city / np.maximum(pop, 1), 0, 1)

    # peoples and languages
    sh = np.load(ST / "s11" / "shares.npy").astype(np.float64)
    pres = np.load(ST / "s11" / "presence.npy").astype(np.float64)
    peo = json.loads((ST / "s11" / "peoples.json").read_text())
    popk = sh * pop
    lfams = json.loads((ST / "s12" / "families.json").read_text())
    rl = json.loads((ST / "s12" / "region_langs.json").read_text())["regions"]
    # the main human language family of each region (religion follows the human languages)
    lfam = np.full(NR, -1)
    for r_, ent in enumerate(rl):
        for fi_, _, _ in ent:
            if lfams[fi_]["carrier"] == "humans":
                lfam[r_] = fi_
                break
    gap = (lfam < 0) & (pop > 0)                     # held by other peoples: the nearest human family
    if gap.any():
        hv = np.where(lfam >= 0)[0]
        xyz0 = sphere.latlon_to_xyz(lat, lon).reshape(-1, 3)
        _, j = cKDTree(xyz0[hv]).query(xyz0[gap])
        lfam[gap] = lfam[hv[j]]
    log(f"{NR} regions; local-power strength median {np.median(S[livable]):.2f}")

    # who follows the regional (human) religion, and who keeps their own ways
    reg_pop = np.zeros(NR)
    own = []
    for i, pp in enumerate(peo):
        key = pp.get("key", "humans")
        if i == 0 or key in HOST:
            reg_pop += popk[i]
            continue
        if pp["genus"] == "Khēhol":
            dom = ((sh[i] >= 0.06) | (pres[i - 1] > 0.5)) & (popk[i] > 200) & livable
        else:
            dom = (popk[i] > 300) & livable
        spk = np.where(dom, popk[i], 0.0)
        reg_pop += popk[i] - spk
        if spk.sum() >= 1000:
            own.append(dict(key=key, name=pp["name"], genus=pp["genus"], pop=spk,
                            conv=0.35 if pp["genus"] == "Khēhol" else 0.05))
    hfrac = reg_pop / np.maximum(pop, 1)

    ea = np.array([x["a"] for x in edges]); eb = np.array([x["b"] for x in edges])
    days = np.array([x["days"] for x in edges], np.float64)
    is_sea = np.array([x["kind"] == "sea" for x in edges])
    crest = np.array([x.get("crest_m", 0) or 0 for x in edges], np.float64)
    base_w = days * (1 + crest / 1500.0) * np.where(is_sea, 3.0, 1.0)
    lang_border = (lfam[ea] != lfam[eb]).astype(float)
    LC = np.select([np.isin(live, [0, 1, 2]), live == 3, live == 5], [0, 1, 2], 3)
    live_border = (LC[ea] != LC[eb]).astype(float)

    def digraph(dom, node_cost, edge_mult, sea_mult=1.0):
        m = dom[ea] & dom[eb] & np.isfinite(base_w)
        w = base_w[m] * np.where(is_sea[m], sea_mult, 1.0) * edge_mult[m]
        a, bb = ea[m], eb[m]
        rows = np.r_[a, bb]; cols = np.r_[bb, a]
        vals = np.r_[w * node_cost[bb], w * node_cost[a]]
        return csr_matrix((np.maximum(vals, 1e-6), (rows, cols)), shape=(NR, NR))

    # ------------------------------------------------------------------ local traditions
    wet_warm = up(t, 12, 24) * up(p, 900, 2200)
    div = (0.35 + 1.4 * up(rug, 200, 1600) + 1.3 * wet_warm + 0.6 * small_isl)
    div *= np.where(np.isin(b, [STEPPE, FSTEPPE, SAVANNA, COLDD, XERIC, HOTD, SALT, GYPSUM, FOGD, SINGING,
                                TUNDRA, POLARD, TAIGA]), 0.35, 1.0)
    Gf = digraph(livable, np.ones(NR), 1 + 1.5 * lang_border + 0.5 * live_border)
    n_folk = 1200
    pw = np.where(livable, area * div, 0)
    seeds = rng.choice(NR, size=n_folk, replace=False, p=pw / pw.sum())
    _, _, src = dijkstra(Gf, indices=seeds, min_only=True, return_predecessors=True)
    # stray pieces (unconnected land): nearest seed
    stray = livable & (src < 0)
    if stray.any():
        hv = np.where(livable & (src >= 0))[0]
        _, j = cKDTree(xyz[hv]).query(xyz[stray])
        src[stray] = src[hv[j]]
    sid = {int(s): i for i, s in enumerate(seeds)}
    folk_id = np.where(livable & (src >= 0), [sid.get(int(s), -1) for s in src], -1)

    farm = np.isin(live, [0, 1, 2]).astype(float) + 0.6 * (live == 6)
    herd = (live == 3).astype(float); forage = (live == 4).astype(float); fish = (live == 5).astype(float)
    cold = np.isin(b, [TUNDRA, TAIGA, POLARD]).astype(float) + (t < 0)
    dry = np.isin(b, [HOTD, COLDD, XERIC, SALT, GYPSUM, BASALT, FOGD, SINGING]).astype(float)
    rainf = np.isin(b, [TRAIN, TRAINF, CANOPY, CLOUD]).astype(float)
    forest = np.isin(b, FOREST).astype(float)
    grass = np.isin(b, [STEPPE, FSTEPPE]).astype(float)
    sav = np.isin(b, [SAVANNA, TDRY]).astype(float)
    wetl = np.isin(b, [MARSH, MANGROVE, RIPARIAN, LILY]).astype(float) + up(river, 2000, 15000)
    ld = up(np.log10(dens + 1), 0.5, 2.2)
    feat = {
        "ancestors": farm * (0.4 + ld) * (1 - 0.5 * S),
        "hearth": farm * (0.6 + 0.4 * up(t, 2, 10) * (1 - up(t, 18, 24))) * (0.5 + 0.5 * S),
        "place": (0.4 + forest) * up(S, 0.6, 0.95) * 1.2 * (1 - 0.5 * ld * up(t, 14, 24)),
        "shamanic": cold * (forage + herd + fish + 0.3) * 1.2,
        "sky": herd * (grass + 0.3) * (1 - 0.5 * sav) * 1.6,
        "rains": (sav + 0.7 * dry * farm + 0.4 * dry * herd) * up(t, 14, 22),
        "masks": rainf * (1.0 + forage) * up(S, 0.2, 0.6) * 1.1,
        "sea": (fish + 0.6 * coast * (1 - 0.5 * farm)) * (1 - 0.6 * small_isl) * 1.4,
        "taboo": small_isl * up(t, 12, 22) * 1.4,
        "sacrifice": up(S, 0.6, 0.95) * (0.3 + ld) * up(t, 14, 24) * (0.3 + up(rug, 400, 2000)) * 2.2,
        "peaks": up(rug, 500, 2000) * (0.5 + 0.5 * S) * 1.6,
        "sites": (forage + 0.3 * herd) * (dry + 0.3) * 2.4,
        "gift": (fish + coast) * forest * up(p, 700, 1800) * (1 - up(t, 10, 16)) * 2.2,
        "custom": (1 - up(S, 0.04, 0.15)) * 1.6,
        "waters": wetl * (0.5 + farm) * 0.9,
    }
    FM = np.stack([feat[k] for k, _, _ in FOLK], 1)
    w = np.where(folk_id >= 0, reg_pop + 1, 0)
    acc = np.zeros((n_folk, len(FOLK)))
    m = folk_id >= 0
    for j in range(len(FOLK)):
        acc[:, j] = np.bincount(folk_id[m], weights=(FM[m, j] * w[m]), minlength=n_folk)
    tot = np.bincount(folk_id[m], weights=w[m], minlength=n_folk)
    acc /= np.maximum(tot, 1)[:, None]
    acc *= np.exp(rng.normal(0, 0.25, acc.shape))
    folk_type = np.argmax(acc, 1)
    folk = np.where(folk_id >= 0, folk_type[np.maximum(folk_id, 0)], -1)
    log(f"{n_folk} local traditions: " + ", ".join(
        f"{FOLK[j][0]} {(folk_type == j).sum()}" for j in range(len(FOLK))))

    # ------------------------------------------------------------------ homelands
    kd = cKDTree(xyz)

    def nb_mean(v, rad_km):
        idx = kd.query_ball_point(xyz, 2 * math.sin(rad_km / R_km / 2))
        return np.array([(v[i] * area[i]).sum() / max(area[i].sum(), 1) for i in idx])

    used = []

    def far(r, km):
        return all(R_km * math.acos(min(1, float(xyz[r] @ xyz[q]))) > km for q in used)

    def best(score, mask, sep=1500):
        order = np.argsort(-np.where(mask, score, -np.inf))
        for r in order[:5000]:
            if mask[r] and np.isfinite(score[r]) and far(r, sep):
                return int(r)
        return None

    def near_pop(la, lo, km=400):
        v = sphere.latlon_to_xyz(la, lo).reshape(3)
        d = R_km * np.arccos(np.clip(xyz @ v, -1, 1))
        cand = livable & (d < km) & (dens > 1) & (hfrac > 0.5)
        if not cand.any():
            return None
        return int(np.argmax(np.where(cand, np.log10(pop + 1) - d / 150, -np.inf)))

    hearth_sc = nb_mean(farm * np.log10(dens + 1), 350)
    hearths = []
    for _ in range(4):
        r = best(hearth_sc, livable & (farm > 0) & (lm_area[lm] > 5e4), sep=3500)
        if r is None:
            break
        hearths.append(r); used.append(r)
    used.clear()

    def homeland(spec):
        h = spec["home"]
        if h[0] == "place":
            return near_pop(h[1], h[2])
        if h[0] == "hearth":
            return hearths[h[1]] if h[1] < len(hearths) else None
        if h[0] == "plateau":
            return best(nb_mean((e > 2500) * np.log10(dens + 1), 300), livable & (e > 2500))
        if h[0] == "rice":
            return best(nb_mean((live == 1) * np.log10(dens + 1), 300), livable & (live == 1), sep=2500)
        if h[0] == "archipelago":
            return best(nb_mean(coast * np.log10(dens + 1), 600) * (0.5 + nb_mean(small_isl.astype(float), 600)),
                        livable & coast, sep=2000)
        if h[0] == "eclipse":
            return best(nb_mean(eclr, 300) * np.log10(dens + 1), livable & (eclr > 0.2))
        if h[0] == "godfall":
            gf = [x for x in json.loads((ST / "s08" / "features.json").read_text()) if x["name"] == "Godfall"]
            cands = [near_pop(x["lat"], x["lon"], 300) for x in gf]
            cands = [c for c in cands if c is not None and far(c, 1500)]
            return max(cands, key=lambda c: nb_mean(np.log10(pop + 1), 300)[c]) if cands else None
        if h[0] == "herders":
            return best(nb_mean(herd * sav, 500) * np.log10(dens + 2), livable & (herd > 0) & (lm_area[lm] > 1e6), sep=2000)
        if h[0] == "city":
            return best(city, livable & (city > 0), sep=2000)
        return None

    # where, in words
    cxyz = np.array([sphere.latlon_to_xyz(la_, lo_) for la_, lo_ in CONT.values()]).reshape(-1, 3)
    cnames = list(CONT)
    c_lm = [int(lm[int(np.argmax(xyz @ v))]) for v in cxyz]
    cont_of = np.full(NR, -1)
    for j in range(len(cnames)):
        cands = [q for q in range(len(cnames)) if c_lm[q] == c_lm[j]]
        mm = lm == c_lm[j]
        bst = np.array(cands)[np.argmax(xyz[mm] @ cxyz[cands].T, 1)]
        cont_of[np.where(mm)[0][bst == j]] = j
    cent = {}
    for j in range(len(cnames)):
        mm = cont_of == j
        v = (xyz[mm] * area[mm, None]).sum(0); v /= np.linalg.norm(v)
        cent[j] = (math.degrees(math.asin(v[2])), math.degrees(math.atan2(v[1], v[0])))

    def where(r):
        j = int(cont_of[r])
        if j < 0:
            return "large-island" if lm_area[lm[r]] > 4e5 else "island"
        la0, lo0 = cent[j]
        dla = lat[r] - la0
        dlo = (lon[r] - lo0 + 540) % 360 - 180
        ns = "north" if dla > 8 else ("south" if dla < -8 else "")
        ew = "east" if dlo > 12 else ("west" if dlo < -12 else "")
        return f"{ns + ew if ns or ew else 'central'} {cnames[j]}"

    # ------------------------------------------------------------------ spread
    Gsea = digraph(livable, np.ones(NR), np.ones(len(ea)), 0.3)
    great = []
    skipped = []
    for spec in GREAT:
        r = homeland(spec)
        if r is None or not far(r, 600):
            log(f"  no homeland for {spec['key']}")
            skipped.append(spec["key"])
            continue
        used.append(r)
        g_ = dict(spec)
        g_["home_r"] = r
        g_["start_y"] = int(rng.uniform(*spec["start"]) // 50 * 50)
        g_["budget_d"] = float(spec["budget"] * np.exp(rng.normal(0, 0.2)))
        great.append(g_)
    named = list(used)                  # the named traditions' homelands
    # many more, generated: homelands spread over the inhabited world (weighted by people),
    # each with a kind that suits its land, no kind repeated much
    tags = {
        "river": up(river, 1000, 10000), "farm": np.clip(farm, 0, 1), "dense": ld, "rice": (live == 1).astype(float),
        "wet": up(p, 1500, 2500), "rainforest": rainf, "forest": forest, "herd": herd,
        "dry": np.clip(dry + (1 - up(p, 300, 700)), 0, 1), "cold": np.clip(cold, 0, 1), "coast": coast.astype(float),
        "mountain": up(rug, 600, 2000), "city": up(urb, 0.02, 0.3), "strongS": up(S, 0.6, 0.95),
        "weakS": 1 - up(S, 0.05, 0.35), "any": np.full(NR, 0.5),
    }
    MPEAK = {"state": 0.75, "pilgrimage": 0.65, "prophetic": 0.65, "monastic": 0.45, "trade": 0.6, "elite": 0.4,
             "maritime": 0.45}
    MBUD = {"trade": 1.3, "elite": 1.4, "monastic": 1.2, "maritime": 1.2}
    cand = np.where(livable & (hfrac > 0.5) & (dens > 2))[0]
    pw_ = reg_pop[cand] ** 0.6
    pw_ /= pw_.sum()
    count = {}
    tries = 0
    n_gen = 0
    while n_gen < N_GEN and tries < 20000:
        tries += 1
        r = int(rng.choice(cand, p=pw_))
        if not far(r, 650):
            continue
        sc = []
        for (k_, kind, pr, mode, where_, note) in CATALOGUE:
            v = np.mean([tags[t_][r] for t_ in where_.split()])
            sc.append((v + 0.15) ** 2 / (1 + 1.5 * count.get(k_, 0)))
        sc = np.array(sc); sc /= sc.sum()
        k_, kind, pr, mode, where_, note = CATALOGUE[int(rng.choice(len(CATALOGUE), p=sc))]
        count[k_] = count.get(k_, 0) + 1
        used.append(r)
        n_gen += 1
        bud = float(np.clip(170 * np.exp(rng.normal(0, 0.45)), 70, 380) * MBUD.get(mode, 1.0))
        great.append(dict(key=f"{k_}-{count[k_]}", kind=kind, powers=pr, mode=mode, note=note, home_r=r,
                          start_y=int(rng.uniform(200, 3500) // 50 * 50), budget_d=bud,
                          peak=MPEAK[mode] * float(rng.uniform(0.85, 1.1)), liturgy=bool(rng.random() < 0.3)))
    log(f"{len(great)} spreading traditions ({n_gen} generated)")
    great.sort(key=lambda x: -x["start_y"])
    NG = len(great)
    share = np.zeros((NR, NG))          # of the regional (human-religion) population
    for gi, G in enumerate(great):
        md = MODES[G["mode"]]
        hfam = lfam[G["home_r"]]
        held = share.sum(1)
        node = (1 + md["res"] * S) * (1 + 1.5 * held) * (1 + 3 * (1 - hfrac))
        if G["mode"] == "trade":
            node *= np.where(dry + herd > 0, 0.6, 1.0) * (1.4 - 0.8 * up(urb, 0, 0.3)) * np.where(rainf > 0, 2.5, 1)
        elif G["mode"] == "state":
            node *= np.where(farm > 0, 1.0 - 0.3 * ld, 3.0)
        elif G["mode"] == "maritime":
            node *= np.where(coast, 1.0 + 1.5 * ld, 8.0)
        elif G["mode"] == "prophetic":
            node *= np.where(herd > 0, 1.0, 2.5)
        elif G["mode"] == "monastic":
            node *= 1.3 - 0.6 * up(rug, 300, 1500)
        elif G["mode"] == "elite":
            node *= 1.4 - 0.8 * up(urb, 0, 0.3)
        # crossing into another language family; less from within the faith's own family
        emult = 1 + md["lang"] * lang_border * np.where(lfam[ea] == hfam, 0.5, 1.0)
        Gr = digraph(livable, node, emult, md["sea"])
        bud = G["budget_d"]
        d = dijkstra(Gr, indices=G["home_r"], limit=bud * 5)
        reach = 1 / (1 + np.exp((d / bud - 1) * 6))
        reach[~np.isfinite(d)] = 0
        # second centres: far trading cities where the faith took root and spread again
        # (trade, sea lanes, missions), and colonies of a state cult across the sea
        n2 = G.get("centres_n", {"trade": 2, "maritime": 2, "monastic": 1, "elite": 1, "state": 1}.get(G["mode"], 0))
        G["centres"] = []
        if n2:
            if G["mode"] == "state":
                dsea = dijkstra(Gsea, indices=G["home_r"], limit=bud * 4)
                ok = coast & (city > 2e5) & (dsea > 1.2 * bud) & (dsea < 4 * bud) & ~(d < 2 * bud)
                kind2 = "colony"
            else:
                ok = (city > 2e5) & (d > 1.6 * bud) & (d < 5 * bud)
                kind2 = "mission" if G["mode"] == "monastic" else "trading city"
            ok &= share.sum(1) < (0.6 if G.get("denominations") else 0.3)
            cand = np.where(ok)[0]
            cand = cand[np.argsort(-city[cand] * np.exp(rng.normal(0, 0.7, len(cand))))]
            for c_ in cand:
                if len(G["centres"]) >= n2:
                    break
                if all(R_km * math.acos(min(1, float(xyz[c_] @ xyz[q]))) > 1200
                       for q in G["centres"] + [G["home_r"]]) and \
                        all(R_km * math.acos(min(1, float(xyz[c_] @ xyz[q]))) > 1200 for q in named):
                    G["centres"].append(int(c_))
            if G["centres"]:
                d2 = dijkstra(Gr, indices=G["centres"], min_only=True, limit=bud)
                frac2 = 0.3 if G["mode"] == "state" else (0.6 if G.get("denominations") else 0.4)
                r2 = 0.8 / (1 + np.exp((d2 / (frac2 * bud) - 1) * 6))
                r2[~np.isfinite(d2)] = 0
                reach = np.maximum(reach, r2)
        peak = G["peak"] * (1 - 0.45 * S * (1 - urb))          # strong local powers keep more of the old
        if G["mode"] in ("trade", "maritime"):
            peak = peak * (0.75 + 0.25 * up(urb, 0, 0.3))      # towns and ports first
        if G["mode"] == "elite":
            peak = G["peak"] * (0.12 + 0.88 * up(urb, 0, 0.35))
        if G["key"] == "quiet":
            peak = peak * (1.3 - S)                             # thin ground suits the godless
        new = np.clip(reach * peak, 0, 0.95)
        new[new < 0.02] = 0
        share *= (1 - new)[:, None]
        share[:, gi] += new
        G["d"] = d
        G["G"] = Gr
        log(f"  {G['key']:12s} {G['start_y']:5d} y  home {lat[G['home_r']]:6.1f},{lon[G['home_r']]:7.1f}  "
            f"regions {(new > 0.05).sum():5d}  followers {(new * reg_pop).sum() / 1e6:6.1f}M  centres {len(G['centres'])}")

    # ------------------------------------------------------------------ assemble
    folk_share = 1 - share.sum(1)
    NS = len(own)
    # tradition ids: great 0..NG-1, other peoples' ways NG..NG+NS-1, local types after
    T_FOLK0 = NG + NS
    reg = []
    gp = (share * reg_pop[:, None])
    gp_people = np.zeros(NG)
    sp_pop = np.zeros(NS)
    folk_pop = np.zeros(len(FOLK))
    dominant = np.full(NR, -1, np.int32)
    for k, o in enumerate(own):
        gp += share * (o["pop"] * o["conv"])[:, None]
        sp_pop[k] = (o["pop"] * (1 - share.sum(1) * o["conv"])).sum()
    # denominations of the larger faiths: regional churches around the homeland, the second
    # centres and the farthest reaches, split on the faith's own travel graph
    denom = {}
    for gi, G in enumerate(great):
        nd = G.get("denominations")
        if not nd:
            continue
        mem = share[:, gi] > 0.03
        seeds_ = [G["home_r"]] + [c_ for c_ in G["centres"] if mem[c_]]
        dd = dijkstra(G["G"], indices=seeds_, min_only=True)
        while len(seeds_) < nd:
            cand_ = np.where(mem & np.isfinite(dd), dd * np.sqrt(gp[:, gi] + 1), -1)
            nx = int(np.argmax(cand_))
            if cand_[nx] <= 0:
                break
            seeds_.append(nx)
            dd = np.minimum(dd, dijkstra(G["G"], indices=nx))
        _, _, src_ = dijkstra(G["G"], indices=seeds_, min_only=True, return_predecessors=True)
        fol_ = [float(gp[mem & (src_ == q), gi].sum()) for q in seeds_]
        rank_ = np.argsort(-np.array(fol_))
        num_ = {seeds_[q]: i + 1 for i, q in enumerate(rank_)}
        dl = np.full(NR, -1)
        dl[mem] = [num_.get(int(q), -1) for q in src_[mem]]
        denom[gi] = dl
        G["denoms"] = [dict(code=num_[seeds_[q]], centre={"lat": round(float(lat[seeds_[q]]), 2),
                                                        "lon": round(float(lon[seeds_[q]]), 2), "where": where(seeds_[q])},
                            seat="homeland" if seeds_[q] == G["home_r"] else
                            ("trading city" if seeds_[q] in G["centres"] else "frontier"),
                            followers=int(fol_[q]),
                            main_language=lfams[int(np.bincount(np.maximum(lfam[mem & (src_ == seeds_[q])], 0),
                                                                weights=gp[mem & (src_ == seeds_[q]), gi]).argmax())]["label"])
                       for q in rank_]
    for r in range(NR):
        if pop[r] <= 0:
            reg.append([]); continue
        ent = {}
        for gi in np.where(share[r] > 0)[0]:
            ent[int(gi)] = gp[r, gi]
        fp = reg_pop[r] * folk_share[r]
        if fp > 0 and folk[r] >= 0:
            ent[T_FOLK0 + int(folk[r])] = ent.get(T_FOLK0 + int(folk[r]), 0) + fp
        for k, o in enumerate(own):
            if o["pop"][r] > 0:
                ent[NG + k] = o["pop"][r] * (1 - share[r].sum() * o["conv"])
        tt = sum(ent.values())
        if tt <= 0:
            reg.append([]); continue
        top = sorted(ent.items(), key=lambda kv: -kv[1])
        dominant[r] = top[0][0]
        reg.append([[k_, round(v / tt * 100, 1)] + ([f"denomination {denom[k_][r]}"] if k_ in denom and denom[k_][r] > 0 else [])
                    for k_, v in top[:5] if v / tt >= 0.01])
    gp_people = gp.sum(0)
    for j in range(len(FOLK)):
        mm = folk == j
        folk_pop[j] = (reg_pop[mm] * folk_share[mm]).sum()

    # language correlation: share of each faith's followers whose main language family is
    # that of the homeland; and the number of language families it reaches
    trads = []
    for gi, G in enumerate(great):
        h = G["home_r"]
        fol = gp[:, gi]
        hf = lfam[h]
        if hf < 0:                                  # homeland held by another people: nearest human family
            hv = np.where(lfam >= 0)[0]
            hf = lfam[hv[np.argmax(xyz[hv] @ xyz[h])]]
        same = float(fol[lfam == hf].sum() / max(fol.sum(), 1))
        fams_r = np.bincount(np.maximum(lfam, 0), weights=fol * (lfam >= 0), minlength=len(lfams))
        n_f = int((fams_r > 0.02 * fol.sum()).sum())
        top_f = [[lfams[q]["label"], round(float(fams_r[q] / max(fol.sum(), 1)), 3)]
                 for q in np.argsort(-fams_r)[:5] if fams_r[q] > 0]
        conts = {}
        for j in range(len(cnames)):
            v = float(fol[cont_of == j].sum())
            if v > 0.01 * fol.sum():
                conts[cnames[j]] = round(v / fol.sum(), 3)
        isl = float(fol[cont_of < 0].sum())
        if isl > 0.01 * fol.sum():
            conts["islands"] = round(isl / fol.sum(), 3)
        majority = int(((dominant == gi)).sum())
        la, lo = float(lat[h]), float(lon[h])
        trads.append(dict(
            id=f"relig-{abs(la) * 10:03.0f}{'n' if la >= 0 else 's'}-{abs(lo) * 10:04.0f}{'e' if lo >= 0 else 'w'}",
            key=G["key"], group="great", kind=G["kind"], powers=G.get("powers"), mode=G["mode"], note=G["note"],
            homeland={"lat": round(la, 2), "lon": round(lo, 2), "where": where(h), "place": G.get("place")},
            start_years_ago=G["start_y"], followers=int(fol.sum()),
            regions_majority=majority,
            denominations=G.get("denoms"),
            second_centres=[{"lat": round(float(lat[c_]), 2), "lon": round(float(lon[c_]), 2), "where": where(c_),
                             "kind": "colony" if G["mode"] == "state" else
                             ("mission" if G["mode"] == "monastic" else "trading city")} for c_ in G["centres"]], regions_present=int((share[:, gi] > 0.05).sum()),
            homeland_language=lfams[hf]["label"] if hf >= 0 else None,
            liturgical_language=bool(G["liturgy"]),
            followers_in_homeland_family=round(same, 3), language_families_reached=n_f,
            top_language_families=top_f, by_continent=conts))
    order = np.argsort([-x["followers"] for x in trads])
    for i, q in enumerate(order):
        x = trads[q]
        x["code"] = i + 1
        x["label"] = f"Tradition {i + 1} ({x['kind']}, {x['homeland']['where']})"
    for k, o in enumerate(own):
        trads.append(dict(id=f"ways-{o['key']}", key=o["key"], group="people", kind=SPECIES_WAYS.get(o["key"], "local rites"),
                          label=f"{o['name']} ways ({SPECIES_WAYS.get(o['key'], 'local rites')})",
                          people=o["name"], followers=int(sp_pop[k]),
                          regions_majority=int((dominant == NG + k).sum())))
    for j, (k_, nm, note) in enumerate(FOLK):
        trads.append(dict(id=f"local-{k_}", key=k_, group="local", kind=nm, label=f"Local: {nm.lower()}",
                          note=note, followers=int(folk_pop[j]), traditions=int((folk_type == j).sum()),
                          regions_majority=int((dominant == T_FOLK0 + j).sum())))

    # syncretism: where a great tradition is the main one but local practice is strong
    great_main = (dominant >= 0) & (dominant < NG)
    total = pop.sum()
    stats = {
        "great_traditions": NG, "local_traditions": n_folk, "peoples_ways": NS,
        "followers_great_share": round(float(gp_people.sum() / total), 3),
        "followers_local_share": round(float(folk_pop.sum() / total), 3),
        "followers_peoples_share": round(float(sp_pop.sum() / total), 3),
        "regions_great_main": int(great_main.sum()),
        "no_human_homeland": skipped,
        "great": [[trads[q]["label"], trads[q]["followers"], trads[q]["followers_in_homeland_family"],
                   trads[q]["language_families_reached"]] for q in order],
        "local": {FOLK[j][0]: int(folk_pop[j]) for j in range(len(FOLK))},
    }
    np.save(OUT / "dominant.npy", dominant)
    np.save(OUT / "folk.npy", folk.astype(np.int16))
    np.save(OUT / "great_share.npy", share.astype(np.float16))
    (OUT / "traditions.json").write_text(json.dumps(trads, ensure_ascii=False, indent=1))
    (OUT / "region_religions.json").write_text(json.dumps(
        {"traditions": [x["label"] for x in trads], "ids": [x["id"] for x in trads], "regions": reg},
        ensure_ascii=False, separators=(",", ":")))
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1))
    log(json.dumps({k: v for k, v in stats.items() if k not in ("great", "local")}))
    for row in stats["great"]:
        log(f"  {row}")
    return stats
