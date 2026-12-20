"""Stage 14: polities, a present-day snapshot (planning/polities-brainstorm.md).

Runs on the regions graph (Stage 10), peoples (11), languages (12) and religions (13).

1. **Seats.** Polities start from seats: the cities with the largest hinterlands become
   the cores of about a dozen great powers, then mid-sized and small states; herding
   confederations start in the middle of the herding lands; the larger non-human peoples
   get holds of their own in their heartlands; a few special polities sit at named places
   (the refuge of the Emptied Land, domains on land claimed by powers).
2. **Growth.** All seats grow at once over the travel graph, each claiming land until it
   meets another or runs out of reach (competitive flooding: a stronger polity's frontier
   moves faster). Crossing into another language family or religion costs more; thinly
   peopled land costs more; herding confederations move easily over grassland; human
   polities move slowly into land where other peoples are the majority, and holds the
   other way round. Land no one reaches is stateless.
3. **Shape of the map.** Small states inside or beside a great power may be its vassals
   or tributaries; neighbouring coastal city-states may form leagues; a few great powers
   hold colonies across the sea.
4. **What each polity is.** Structure, government, capital and central cities, state
   language and religion, peoples, relations and a special feature, chosen to fit its
   land, peoples and history.
5. **Fallen empires.** Several large empires of the past, with their greatest extent,
   dates, capital, cause of fall and successors.
6. **Vertical realms.** The realms of peoples who live in another layer from the surface
   states: the cavern and cave peoples below, the canopy people above.

Outputs (build/stages/s14): polities.json, empires.json, realms.json, polity.npy (per
region), region_polities.json (for the inspect tool), stats.json.
"""
from __future__ import annotations

import heapq
import json
import math
import time

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree

from .. import sphere
from .. import cultures as CU
from .. import species_politics as SPP
from ..planet import BUILD, load_planet
from .s11_peoples import STEPPE, FSTEPPE, SAVANNA, COLDD, HOTD, XERIC, TUNDRA, TAIGA, POLARD, FOREST, up
from .s12_languages import HOST

ST = BUILD / "stages"
OUT = ST / "s14"
CONT = {"Bēsadō": (24.3, -100.5), "Ēkudō": (-35.2, 134.9), "Selidō": (-39.7, -123.8), "Nuzudō": (19.4, 20.8)}

# peoples who live in another layer from the surface states
VERTICAL = {"haneinkhe": ("below", "cavern kingdom"), "gawipakh": ("below", "cave hold"),
            "dohak": ("below", "mound colony"), "yappakhkhe": ("above", "canopy realm")}

# tiers: (count, separation km, strength, reach in travel days)
TIERS = {"great": (14, 2400, 1.0, 160.0), "mid": (62, 800, 0.6, 85.0), "small": (20, 400, 0.4, 28.0)}
# zones: patchworks of many small states, written up as one entry each
N_ZONES = 30
BIOME_MIN_POP = 2e6          # biomes with at least this many people get a state of their own
N_COLONIAL = 3               # great maritime empires with colonies
ZONE_REACH = 120.0
THIN_K, THIN_LO, THIN_HI = 4.5, 0.2, 1.7     # thinly peopled land is costly to hold
ZONE_UNIT = {"free cities": 0.6e6, "petty kingdoms": 1.2e6, "hill lordships": 0.1e6, "chiefdoms": 0.3e6,
             "herding clans": 0.3e6, "scattered holds": 0.3e6, "temple lands": 0.5e6, "rival temple-cities": 0.5e6,
             "clan lordships": 0.5e6, "sea chieftaincies": 0.3e6}
# culture types (worldgen/cultures.py): how hard each is for an ordinary kingdom to absorb
CULT_COST = {"canal": 2.5, "terrace": 2.5, "olive": 1.2, "clan": 1.0, "plateau": 2.2, "horse": 1.6, "caravan": 1.2,
             "oasis": 1.6, "salmon": 1.6, "archipelago": 1.8, "navigators": 2.5, "coldsea": 1.4,
             "cattle": 3.0, "dryforage": 4.0, "canopy": 3.5, "riverforest": 3.0, "reed": 3.5, "taiga": 3.0,
             "icecoast": 4.0, "reef": 4.0}
# no ordinary kingdom has its seat in these
NO_SEAT = {"canal", "terrace", "plateau", "archipelago", "navigators", "cattle", "dryforage", "canopy",
           "riverforest", "reed", "taiga", "icecoast", "reef"}
# kinds of polity the cultures call for: (kind, number, separation km, strength, reach)
CULT_SEATS = {
    "canal": ("citystate", 5, 120, 0.5, 9.0),          # rival temple-cities, never unified
    "olive": ("citystate", 6, 300, 0.5, 12.0),         # merchant republics (some form leagues)
    "oasis": ("citystate", 4, 300, 0.5, 8.0),          # oasis towns
    "coldsea": ("chiefdom", 4, 400, 0.5, 25.0),        # sea chieftaincies (some form leagues)
    "navigators": ("chiefdom", 3, 800, 0.5, 25.0),     # island chiefdoms
    "salmon": ("chiefdom", 2, 500, 0.5, 15.0),         # house chiefdoms of the plank towns
    "caravan": ("caravan", 3, 1500, 0.8, 120.0),       # caravan kingdoms and empires
    "plateau": ("monastic", 2, 1000, 0.8, 140.0),      # monastic realms of the high plateaus
    "archipelago": ("thalassocracy", 2, 1500, 1.0, 140.0),
}
N_FREE_PORTS = 2
REL_MIN = 5e6        # great traditions with this many followers get at least one state
REL_SHARE = 0.15     # ...where at least this share of the state follows them
ZONE_FEATURES = [
    ("an annual peace-fair where all its lords meet, trade and settle feuds", "any"),
    ("a common law court that every member obeys and no single ruler controls", "any"),
    ("a sacred grove at its heart where no war may be fought", "any"),
    ("two great houses whose feud divides every town in it", "any"),
    ("a shared trade tongue, spoken by everyone and native to no one", "any"),
    ("every lord in it claims the crown of the same fallen empire", "empire"),
    ("mercenary companies that hire out to the great powers on every side", "border"),
    ("a buffer between great powers, each bribing its lords against the other", "border2"),
    ("a common temple whose priests arbitrate between its rulers", "any"),
    ("a league that forms only in war and dissolves when peace returns", "any"),
    ("its rulers are chosen by a power that favours none of them for long", "any"),
    ("pirate harbours that every navy hunts and none has cleared", "coast"),
    ("a moving war: some part of it is always fighting, never the same part twice", "any"),
    ("its towns pay one another in hostages, not coin", "any"),
    ("a single great market town that everyone shares and nobody rules", "city"),
    ("refugees from every neighbouring war, who brought their own laws", "any"),
    ("a road of shrines that pilgrims walk end to end, protected by custom", "any"),
    ("an old marriage web: every ruling family is cousin to every other", "any"),
    ("an outlaw country where the great powers send their exiles", "any"),
    ("its villages elect a new war-leader each spring and depose them each autumn", "rural"),
    ("a borderland of forts abandoned by an empire, now held by their garrisons' heirs", "border"),
    ("a mana-rich ground that no state has held for long", "mana"),
    ("its peoples keep a calendar of truces, and break it only on fixed days", "any"),
    ("every valley is its own realm, and their councils meet once a generation", "mountain"),
]

GOVERNMENTS = {   # name: base weight
    "hereditary monarchy": 10, "elective monarchy": 3, "sacred monarchy": 4, "aristocracy": 4,
    "oligarchy of great houses": 3, "merchant republic": 2, "council of elders": 3, "theocracy": 2,
    "temple state": 1, "military state": 1.5, "magocracy": 0.8, "academy state": 0.4, "guild state": 0.6,
    "citizens' democracy": 0.6, "rule by judges": 0.3, "rule by lot": 0.3, "communal federation": 0.3,
    "communal commune": 0.2, "rule by the dead": 0.15, "rule by a power": 0.3, "pact of founding houses": 0.6,
    "memory council": 0.4, "rotating crown": 0.4, "rule by creditors": 0.25, "diarchy": 0.6,
    "regency for a child ruler": 0.4, "chief and council": 3, "paramount chief": 2, "khan and kurultai": 0.1,
}

# special features: (key, text, test name). Tests are evaluated per polity (see `tests` in run).
SPECIAL = [
    # magical places (only where the place lies inside the polity)
    ("bright-spring", "holds a bright spring: a fortress-temple, a pilgrim economy and centuries of wars over it", "f:Bright Spring"),
    ("godfall", "built on a godfall: the dead god's body is quarry and relic, and mourners keep its gates", "f:Godfall"),
    ("folded-pass", "owns a folded pass, whose tolls fund a state far beyond its size", "f:Folded Pass"),
    ("mana-sink", "keeps the neutral ground of a mana sink: the treaty hall and prison of half a continent", "f:Mana Sink"),
    ("living-stone", "its capital is living stone, grown rather than built over centuries", "f:Living Stone"),
    ("witness", "its courts call the meadow grass as witness", "f:Witness Meadow"),
    ("unrotting", "sells timber from the unrotting forest that never decays", "f:Unrotting Forest"),
    ("fish-rain", "its calendar is set by the fish-rains, and its taxes are paid in fallen fish", "f:Fish-Rain Coast"),
    ("emptied", "the refuge of the godless: no state cult, no gods and no ghosts", "f:Emptied Land"),
    ("grave-fog", "the visible dead of the valley keep a voice in its government", "f:Grave-Fog Valley"),
    ("mirage", "guards the roads to the mirage city, holy to the caravan faith", "f:Mirage Country"),
    ("charnel", "its temples on the charnel terraces feed the powers with captured death", "f:Charnel Terraces"),
    ("halted", "rules a valley where a season has stood still for centuries", "f:Halted Season"),
    ("wrong-tides", "keeps the tide-readers of the lake of wrong tides", "f:Lake of Wrong Tides"),
    ("night-pool", "trades the pale crops of the night-pool for medicine across the continent", "f:Night-Pool"),
    ("sky-meadow", "claims the floating sky-meadow isles, and its herders travel between them", "f:Sky-Meadow Isles"),
    ("standing-storm", "lives on the rim of the standing storm, and reads its moods as omens", "f:Standing Storm"),
    ("eclipse", "lies on an eclipse track; its law turns on the eclipses, when oaths and debts end", "eclipse"),
    ("mana-well", "its rulers hold a mana well, and the well's rent pays for everything", "manawell"),
    ("claimed", "a power holds its land, and the state pays the power tribute", "claimed"),
    # peoples
    ("lamhankhe", "Lamhankhē advisers have served every dynasty for two thousand years", "p:lamhankhe"),
    ("hittup", "the relay stations of Hittup couriers are the backbone of its rule", "p:hittup"),
    ("hanekhe", "a Hanëkhē guild runs its locks, canals and river traffic", "p:hanekhe"),
    ("berepkhe", "the Berepkhē funeral guild is its highest office", "p:berepkhe"),
    ("watsipik", "decides in harmony assemblies, where a decision is a chord that resolves", "p:watsipik"),
    ("nukhkhe", "its craft-quarters of Nukhkhē make the finest instruments of the continent", "p:nukhkhe"),
    ("oruinkhe", "its courts employ Oruinkhē to ask the dead for testimony", "p:oruinkhe"),
    ("talkhe", "its Talkhē elders remember the Gnosiclysm, and the state keeps their testimony", "p:talkhe"),
    ("gulikhe", "its royal house claims descent from a Gulikhē princess, and may be right", "p:gulikhe"),
    ("multi", "rules many peoples under one law, each with its own courts", "multi"),
    # economy
    ("goods", "holds most of the world's {good}, and its wealth rests on it", "goods"),
    ("mint", "its coins are the trade currency of half a continent", "trade"),
    ("shipyards", "builds the ships that every navy buys", "coast"),
    ("bankers", "a banking republic that holds its neighbours' debts", "trade"),
    ("wells", "owns nothing but the wells and the right to water", "dry"),
    ("river-tolls", "lives on the tolls of a great river", "river"),
    ("library", "a library state whose wealth is copying fees", "city"),
    # institutions and law
    ("lot", "its rulers are chosen by lot from all citizens, once in a lifetime", "any"),
    ("alternate", "a queen and a king rule in alternate years", "any"),
    ("moving-capital", "by law the capital moves to a new city every generation", "cities"),
    ("sung-law", "its constitution is sung, not written, kept by a choir of law-singers", "any"),
    ("attention-tax", "taxes are paid in attention: days at the state's festivals", "any"),
    ("forgetting", "an office of forgetting removes names from records and from memory", "any"),
    ("militia", "has no standing army: every adult serves one month a year", "any"),
    ("foreign-judges", "hires its judges from a neighbouring state, so that none are local", "any"),
    ("craft-rulers", "every citizen must learn a craft, its rulers included", "any"),
    ("no-written-law", "has no written law, and a famous memory of judgements", "any"),
    ("exile", "exiles instead of executing, and its exiles form colonies abroad", "any"),
    ("duel", "duelling is the court of last appeal", "any"),
    ("guest-right", "guest-right so strict that enemies may visit in safety", "any"),
    ("servant-day", "once a year its ruler serves the poorest at table", "any"),
    ("calendar", "keeps a calendar unlike any neighbour's, which makes treaties hard", "any"),
    ("two-languages", "two official languages for two halves of its people, with translators as a ruling caste", "bilingual"),
    ("child-ruler", "its ruler has been a child for three reigns running", "any"),
    ("throne-power", "its throne has become a power, and its rulers grow alike", "old"),
    ("chamber-dead", "has a chamber of the dead, consulted through mediums", "any"),
    ("oracle-veto", "an oracle holds a veto, unreliable and known to be", "any"),
    # history
    ("successor", "claims to continue a fallen empire, and keeps its ruined capital as a shrine", "successor"),
    ("restored", "a restored state, reborn after centuries under foreign rule", "any"),
    ("revolt", "founded by a revolt of slaves, who still keep the day", "any"),
    ("refugees", "founded by refugees from a fallen state across the sea", "coast"),
    ("unrecognised", "recognised by none of its neighbours, and governing well", "small"),
    ("frozen-war", "has fought a frozen war with a neighbour for three hundred years, behind a fortified line", "neighbour"),
    ("hostage", "a buffer state whose heirs are raised at its neighbours' courts", "small"),
    ("one-building", "the city-state is one enormous building", "citystate"),
    ("ship-capital", "its capital is a fleet that never comes to harbour", "coast"),
    ("shifting-borders", "its borders follow a power's will, not boundary stones, and they move", "claimed"),
    ("hostage-court", "keeps the heirs of six neighbours as honoured hostages at its court", "old"),
    ("census-dead", "counts its dead in the census, and taxes their families for their upkeep", "any"),
    ("bridge-city", "its capital stands on a bridge, and the bridge is the oldest building in the land", "river"),
    ("walls", "a wall runs the length of its frontier, manned by every family in turn", "neighbour"),
    ("salt-roads", "taxes the salt roads that cross it, and its officials are paid in salt", "dry"),
    ("observatory", "its rulers are astronomers, and its great observatory sets the calendar of its neighbours", "city"),
    ("weavers", "its tapestries record its laws, and a judge must be able to read the weave", "any"),
    ("bells", "rings the hours from bell towers in every village, and the bells carry the law", "any"),
    ("horse-law", "measures wealth and fines in horses", "herd"),
    ("cattle-law", "counts its people by their cattle, and a census is a great festival", "herd"),
    ("river-court", "its court travels by barge, and the river is its only road", "river"),
    ("harbour-chain", "closes its harbour with a great chain, and every ship pays to pass", "coast"),
    ("pirate-heirs", "its ruling houses descend from pirates, and still keep their flags", "coast"),
    ("pearl-divers", "its pearl divers form the senate", "coast"),
    ("oasis-law", "water is apportioned by an ancient law, kept by blind water-judges", "dry"),
    ("terraces", "its hill terraces are older than its kingdom, and their keepers outrank its nobles", "mountain"),
    ("passes", "holds the passes, and every caravan pays it tribute", "mountain"),
    ("mountain-refuge", "its mountain fortresses have never fallen, and exiles of every nation shelter there", "mountain"),
    ("canals", "a land of canals, where every village is reached by boat", "river"),
    ("floods", "its year is counted from the flood, and the flood-priests set the taxes", "river"),
    ("schools", "every child is schooled at the state's expense, and the schools are its pride", "city"),
    ("poets", "its officials are chosen by a poetry examination", "any"),
    ("games", "settles disputes between its towns by annual games", "cities"),
    ("market-peace", "its great market is under a peace that no war may break", "trade"),
    ("mercenaries", "lives by hiring out its soldiers to its neighbours", "any"),
    ("horse-breeders", "breeds the war horses that its neighbours' armies ride", "herd"),
    ("beasts", "rides war-beasts that no neighbour has tamed", "any"),
    ("seers", "its rulers consult a college of seers before every war", "any"),
    ("tattoo-law", "a citizen's rank and history are tattooed, and the tattoo is the record", "any"),
    ("masks-office", "its officials wear masks in office, and are known only by the office", "any"),
    ("women-rule", "only women may hold office", "any"),
    ("elders-rule", "no one under sixty may hold office", "any"),
    ("youth-rule", "its rulers are chosen among the young and retire at thirty", "any"),
    ("twin-cities", "two rival cities share its rule and alternate its capital", "cities"),
    ("vow-silence", "its high council deliberates in silence, by written tablets", "any"),
    ("ritual-war", "fights ritual wars with its neighbours by agreed rules, in a set season", "neighbour"),
    ("tribute-ritual", "pays a tribute each year that is a ritual, not a burden", "small"),
    ("famine-stores", "keeps granaries for seven years, and has not known famine in centuries", "any"),
    ("plague-memory", "a plague once emptied it, and its laws of quarantine are famous", "any"),
    ("pilgrim-hosts", "hosts pilgrims of every faith, and lives by their gifts", "any"),
    ("heresy-refuge", "shelters heretics expelled from its neighbours' faiths", "any"),
    ("mixed-faith", "its rulers must belong to a different faith from the majority, by law", "any"),
    ("ancestor-halls", "its ancestors' halls are the seats of government", "any"),
    ("dragon-bones", "its capital is built among the bones of a giant beast", "any"),
    ("glass", "makes glass that no one else can make, and guards the secret by law", "city"),
    ("iron", "its iron is the best on the continent, and its smiths are a noble estate", "mountain"),
    ("paper", "invented its own paper and keeps the method secret", "city"),
    ("ice-trade", "sells ice from its mountains to the cities of the plain", "mountain"),
    ("road-builders", "builds roads for its neighbours in return for their tolls", "any"),
    ("timber-rafts", "floats great timber rafts down its rivers to the sea", "river"),
    ("fishing-law", "its fishing grounds are shared by a treaty older than the state", "coast"),
    ("letters", "writes in a script that no neighbour can read", "any"),
    ("open-borders", "has no border guards at all, by long custom", "small"),
    ("feuds", "its noble houses settle feuds by marriage, never by blood", "any"),
    ("debt-jubilee", "forgives all debts every fiftieth year", "any"),
    ("guild-council", "its guild masters sit as its parliament", "city"),
    ("assembly-rock", "its assembly meets at a great rock, under open sky", "any"),
    ("winter-capital", "moves its court to a winter capital each year", "cities"),
    ("orphan-heirs", "its rulers adopt their heirs from among orphans", "any"),
    ("living-saint", "a living saint advises its rulers, and has outlived several", "any"),
]


def run(n: int = 2048) -> dict:
    t0 = time.time()
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    planet = load_planet()
    R_km = planet.radius_km
    rng = np.random.default_rng(planet.seed + 1401)
    OUT.mkdir(parents=True, exist_ok=True)
    regs = json.loads((ST / "s10" / "regions.json").read_text())
    edges = json.loads((ST / "s10" / "edges.json").read_text())
    NR = len(regs)
    col = lambda k: np.array([r[k] for r in regs], np.float64)
    lat, lon, area, pop = col("lat"), col("lon"), col("area_km2"), col("pop")
    t, p, e, emax = col("t_c"), col("precip_mm"), col("elev_m"), col("elev_max_m")
    river = col("river_m3s")
    b = col("biome").astype(int)
    live = col("livelihood").astype(int)
    coast = col("coast") > 0
    lm = col("landmass").astype(int)
    lm_area = np.bincount(lm, weights=area)
    small_isl = lm_area[lm] < 60_000
    dens = pop / np.maximum(area, 1)
    xyz = sphere.latlon_to_xyz(lat, lon).reshape(-1, 3)
    kd = cKDTree(xyz)
    livable = pop > 0
    goods = [set(r.get("goods", [])) for r in regs]
    farm = np.isin(live, [0, 1, 2]).astype(float) + 0.6 * (live == 6)
    herd = (live == 3).astype(float)
    grass = np.isin(b, [STEPPE, FSTEPPE, SAVANNA, COLDD]).astype(float)

    def km(a_, b_):
        return R_km * math.acos(max(-1.0, min(1.0, float(xyz[a_] @ xyz[b_]))))

    def ball(rad_km):
        return kd.query_ball_point(xyz, 2 * math.sin(rad_km / R_km / 2))

    # peoples, languages, religions
    sh = np.load(ST / "s11" / "shares.npy").astype(np.float64)
    pres = np.load(ST / "s11" / "presence.npy").astype(np.float64)
    peo = json.loads((ST / "s11" / "peoples.json").read_text())
    keys = [pp.get("key", "humans") for pp in peo]
    popk = sh * pop
    setl = json.loads((ST / "s11" / "settlements.json").read_text())
    lfams = json.loads((ST / "s12" / "families.json").read_text())
    rl = json.loads((ST / "s12" / "region_langs.json").read_text())["regions"]
    lfam = np.full(NR, -1)
    lcode = [""] * NR
    for r_, ent in enumerate(rl):
        for fi_, code, _ in ent:
            if lfams[fi_]["carrier"] == "humans":
                lfam[r_] = fi_; lcode[r_] = code
                break
    gap = (lfam < 0) & livable
    if gap.any():
        hv = np.where(lfam >= 0)[0]
        _, j = cKDTree(xyz[hv]).query(xyz[gap])
        lfam[gap] = lfam[hv[j]]
    # culture types of the culture palette
    c_lm0 = [int(lm[int(np.argmax(xyz @ sphere.latlon_to_xyz(la_, lo_).reshape(3)))]) for la_, lo_ in CONT.values()]
    vjs = json.loads((ST / "s08" / "volcanoes.json").read_text())["volcanoes"] if (ST / "s08" / "volcanoes.json").exists() else []
    cu = CU.classify(regs, xyz, R_km, c_lm0, vjs)
    ckey = np.array([CU.KEYS[c] if c >= 0 else "" for c in cu])
    cmul = np.array([CULT_COST.get(k, 1.0) for k in ckey])
    no_seat = np.isin(ckey, list(NO_SEAT))
    isl_r = ~np.isin(lm, c_lm0)
    # non-human peoples: subgroups and their politics (from the species articles)
    tokm_ = lambda d_: 2 * R_km * np.arcsin(np.clip(d_ / 2, 0, 1))
    d_coast_ = tokm_(cKDTree(xyz[coast]).query(xyz)[0])
    d_volc_ = (tokm_(cKDTree(sphere.latlon_to_xyz(np.array([v["lat"] for v in vjs]), np.array([v["lon"] for v in vjs])).reshape(-1, 3)).query(xyz)[0])
               if vjs else np.full(NR, np.inf))
    lk_ = [x for x in json.loads((ST / "s06" / "lakes.json").read_text()) if x["area_km2"] > 300]
    lake_near_ = (tokm_(cKDTree(sphere.latlon_to_xyz(np.array([x["lat"] for x in lk_]), np.array([x["lon"] for x in lk_])).reshape(-1, 3)).query(xyz)[0]) < 150) if lk_ else np.zeros(NR, bool)
    city_any = np.zeros(NR, bool)
    for s_ in setl:
        city_any[s_["region"]] = True
    SF = SPP.Feat(b=b, live=live, coast=coast, dcoast=d_coast_, relief=emax - e, island=isl_r, lm_area=lm_area[lm],
                  mana=col("mana"), city=city_any, p=p, t=t, e=e, lat=lat, dens=dens, dvolc=d_volc_, lake_near=lake_near_,
                  river=col("river_m3s"), xyz=xyz, R_km=R_km)
    SGI = {k: SPP.assign(SF, k, popk[keys.index(k)]) for k in SPP.SUBGROUPS}
    trads = json.loads((ST / "s13" / "traditions.json").read_text())
    rdom = np.load(ST / "s13" / "dominant.npy")
    gshare = np.load(ST / "s13" / "great_share.npy").astype(np.float32)
    NG = gshare.shape[1]
    rtop = np.where(gshare.max(1) >= 0.2, gshare.argmax(1), -1)        # main spreading tradition
    feats = json.loads((ST / "s08" / "features.json").read_text())
    grid = np.load(ST / "s10" / "regions.npy")
    g = grid.shape[1]
    cond = np.load(ST / "s08" / "conditions.npy")
    ecl = np.load(ST / "s08" / "eclipse_belt.npy").astype(np.float32)
    f_ = cond.shape[1] // g

    def per_region(a):
        a = a.reshape(6, g, f_, g, f_).mean((2, 4)) if f_ > 1 else a
        m = grid >= 0
        return np.bincount(grid[m], weights=a[m], minlength=NR) / np.maximum(np.bincount(grid[m], minlength=NR), 1)
    claimed = per_region((cond == 5).astype(np.float32))
    eclr = per_region(ecl)

    # human (surface-state) population fraction
    vert_rows = [i for i, k in enumerate(keys) if k in VERTICAL]
    nonh = np.zeros(NR)
    for i, k in enumerate(keys):
        if i == 0 or k in HOST:
            continue
        if peo[i]["genus"] == "Khēhol":
            core = (sh[i] >= 0.06) | (pres[i - 1] > 0.5)
        else:
            core = np.ones(NR, bool)
        nonh += np.where(core, popk[i], 0)
    hfrac = 1 - nonh / np.maximum(pop, 1)
    log(f"{NR} regions, {len(setl)} settlements")

    # ------------------------------------------------------------------ graph
    ea = np.array([x["a"] for x in edges]); eb = np.array([x["b"] for x in edges])
    days = np.array([x["days"] for x in edges], np.float64)
    is_sea = np.array([x["kind"] == "sea" for x in edges])
    crest = np.array([x.get("crest_m", 0) or 0 for x in edges], np.float64)
    border_km = np.array([x.get("border_km", 0) or 0 for x in edges], np.float64)
    base_w = days * (1 + crest / 1200.0) * np.where(is_sea, 2.5, 1.0)
    lang_b = (lfam[ea] != lfam[eb])
    rel_b = (rtop[ea] != rtop[eb])
    ew = base_w * (1 + 1.0 * lang_b) * (1 + 0.35 * rel_b)
    nbrs = [[] for _ in range(NR)]
    for k_, (a_, b_) in enumerate(zip(ea, eb)):
        if livable[a_] and livable[b_]:
            nbrs[a_].append((int(b_), k_)); nbrs[b_].append((int(a_), k_))
    # land that is hard to rule: thinly peopled
    thin = 1 + THIN_K * (1 - up(np.log10(dens + 0.01), THIN_LO, THIN_HI))

    # ------------------------------------------------------------------ seats
    city_r = np.zeros(NR)
    for s_ in setl:
        city_r[s_["region"]] += s_["pop"]
    hin = {rad: np.array([pop[i].sum() for i in ball(rad)]) for rad in (250, 600)}
    seats = []
    used = []

    def far(r, sep):
        return all(km(r, q) > sep for q in used)

    def add(r, tier, kind, **kw):
        used.append(r)
        seats.append(dict(r=int(r), tier=tier, kind=kind, **kw))

    hum_ok = livable & (hfrac > 0.5)
    # great powers: cities with the largest hinterland
    order = np.argsort(-(hin[600] * (1 + up(city_r, 0, 2e6))))
    n, sep, _, _ = TIERS["great"]
    for r in order:
        if len([s_ for s_ in seats if s_["tier"] == "great"]) >= n:
            break
        if hum_ok[r] and city_r[r] > 0 and far(r, sep) and not no_seat[r]:
            add(r, "great", "state")
    # herding confederations
    # (horse peoples of the cold grassland, tent peoples of the deserts); the strongest horse
    # confederation has fused into a steppe empire
    B1000 = ball(1000)
    hsc = np.array([herd[i].mean() for i in ball(500)]) * np.log10(pop + 10)
    horse_pop = np.array([pop[ii][ckey[ii] == "horse"].sum() for ii in B1000])
    for want_k, n_k in (("horse", 4), ("oasis", 2)):
        got = 0
        order_h = np.argsort(-(horse_pop if want_k == "horse" else hsc))
        for r in order_h[:6000]:
            if got >= n_k:
                break
            if hum_ok[r] and herd[r] > 0 and ckey[r] == want_k and far(r, 1400):
                great_h = want_k == "horse" and got == 0
                add(r, "great" if great_h else "mid", "confederation", steppe_empire=great_h)
                got += 1
    # the non-human peoples: only subgroups whose articles describe states form them, and
    # only where enough of them live in their own heartland
    for i, k in enumerate(keys):
        if k not in SPP.SUBGROUPS:
            continue
        heart = (sh[i] >= 0.3) & livable
        for sgk, (sgname, form, sname, gov, _, _) in enumerate(SPP.SUBGROUPS[k]):
            if form not in SPP.FORM_STATE:
                continue
            core = heart & (SGI[k] == sgk)
            P_ = popk[i][core].sum()
            if P_ < SPP.STATE_MIN:
                continue
            _, _, per_m, mx = SPP.FORM_GROW[form]
            nh = int(np.clip(round(P_ * per_m), 1, mx)) if per_m else 1
            sep_h = {"kingdoms": 500, "principalities": 250, "cities": 150}.get(form, 800)
            if form == "cities":
                cand_h = [s_["region"] for s_ in sorted(setl, key=lambda s_: -s_["pop"]) if core[s_["region"]]]
                cand_h += [int(r) for r in np.argsort(-np.where(core, popk[i], 0))[:200] if core[r]]
            else:
                cand_h = [int(r) for r in np.argsort(-np.where(core, popk[i], 0))[:3000] if core[r]]
            mine = []
            for r in cand_h:
                if len(mine) >= nh:
                    break
                if all(km(r, q) > sep_h for q in mine) and far(r, 120):
                    add(r, "mid" if form in ("empire", "kingdoms", "confederacy") else "small", "hold",
                        people=k, sub=sgk, form=form, sname=sname, gov=gov, subgroup=sgname)
                    mine.append(r)
    # special places
    for nm in ("Emptied Land",):
        for x in feats:
            if x["name"] == nm:
                v = sphere.latlon_to_xyz(x["lat"], x["lon"]).reshape(3)
                d = R_km * np.arccos(np.clip(xyz @ v, -1, 1))
                c = np.where(livable & (d < 300))[0]
                if len(c):
                    r = int(c[np.argmax(pop[c])])
                    if far(r, 200):
                        add(r, "small", "refuge")
    csc = np.array([claimed[i].mean() for i in ball(250)]) * np.log10(pop + 10)
    for r in np.argsort(-csc)[:3000]:
        if len([s_ for s_ in seats if s_["kind"] == "domain"]) >= 2 or csc[r] <= 0.15:
            break
        if livable[r] and far(r, 600):
            add(r, "small", "domain")
    # the political forms of the culture palette
    setl_by_r = {}
    for s_ in setl:
        setl_by_r.setdefault(s_["region"], []).append(s_)
    for ck, (kind_, n_k, sep_k, _, _) in CULT_SEATS.items():
        mine = []
        if kind_ in ("citystate",) or (kind_ == "chiefdom" and ck == "coldsea"):
            cs_ = [s_ for s_ in setl if ckey[s_["region"]] == ck and
                   (ck != "olive" or s_["setting"] in ("Seaport", "River-mouth port")) and
                   (ck != "oasis" or s_["setting"] in ("Oasis", "Market town", "River port", "Confluence"))]
            cand_r = [s_["region"] for s_ in sorted(cs_, key=lambda s_: -s_["pop"])]
        else:
            m_ = (ckey == ck) & livable
            sc_c = np.array([pop[ii][m_[ii]].sum() for ii in ball(400 if ck != "archipelago" else 900)])
            sc_c = np.where(m_ & (city_r > 0 if ck in ("caravan", "archipelago") else True), sc_c, -1)
            cand_r = [int(r) for r in np.argsort(-sc_c)[:3000] if sc_c[r] > 2e5]
        for r in cand_r:
            if len(mine) >= n_k:
                break
            if all(km(r, q) > sep_k for q in mine) and far(r, 100 if kind_ in ("citystate",) else 300):
                add(r, "mid" if kind_ in ("caravan", "monastic", "thalassocracy") else "small", kind_, culture=ck)
                mine.append(r)
    # free ports of the archipelago
    fp = 0
    for s_ in sorted([s_ for s_ in setl if ckey[s_["region"]] == "archipelago" and s_["setting"] in ("Seaport", "River-mouth port")],
                     key=lambda s_: -s_["pop"]):
        if fp >= N_FREE_PORTS:
            break
        if far(s_["region"], 450):
            add(s_["region"], "small", "citystate", culture="archipelago")
            fp += 1
    log("culture seats: " + ", ".join(f"{k} {sum(1 for s_ in seats if s_['kind'] == k)}"
                                      for k in ("citystate", "chiefdom", "caravan", "monastic", "thalassocracy", "confederation")))
    # mid and small states
    n, sep, _, _ = TIERS["mid"]
    order = np.argsort(-(hin[250] * (1 + up(city_r, 0, 1e6))) * np.exp(rng.normal(0, 0.3, NR)))
    for r in order:
        if len([s_ for s_ in seats if s_["tier"] == "mid" and s_["kind"] == "state"]) >= n:
            break
        if hum_ok[r] and city_r[r] > 0 and far(r, sep) and not no_seat[r] and \
                all(km(r, s_["r"]) > 1300 for s_ in seats if s_["tier"] == "great" and s_["kind"] == "state"):
            add(r, "mid", "state")
    n, sep, _, _ = TIERS["small"]
    sc_ = (np.log10(city_r + 1) + 0.8 * np.log10(dens + 1)) * np.exp(rng.normal(0, 0.4, NR))
    sc_[~hum_ok | (dens < 3) | no_seat] = -1
    for r in np.argsort(-sc_):
        if len([s_ for s_ in seats if s_["tier"] == "small" and s_["kind"] == "state"]) >= n or sc_[r] < 0:
            break
        if far(r, sep):
            add(r, "small", "state")
    log(f"{len(seats)} seats: " + ", ".join(f"{k} {sum(1 for s_ in seats if s_['tier'] == k)}" for k in TIERS))

    # ------------------------------------------------------------------ growth (competitive flooding)
    NP = len(seats)
    owner = np.full(NR, -1)
    best = np.full(NR, np.inf)
    heap = []
    strength = np.zeros(NP); reach = np.zeros(NP)
    for i, s_ in enumerate(seats):
        _, _, st, rc = TIERS[s_["tier"]]
        st *= float(np.exp(rng.normal(0, 0.15)))
        rc *= float(np.exp(rng.normal(0, 0.25)))
        if s_["kind"] == "confederation":
            st, rc = 0.8, 70.0 * float(np.exp(rng.normal(0, 0.2)))
            if s_.get("steppe_empire"):
                st, rc = 1.0, 150.0
        if s_["kind"] == "hold":
            st, rc = SPP.FORM_GROW[s_["form"]][:2]
        if s_.get("culture") in CULT_SEATS:
            _, _, _, st, rc = CULT_SEATS[s_["culture"]]
            if s_["kind"] == "citystate" and s_["culture"] == "archipelago":
                st, rc = 0.5, 6.0
        if s_["kind"] in ("refuge", "domain"):
            rc = 9.0
        strength[i], reach[i] = st, rc
        heapq.heappush(heap, (0.0, 0.0, int(s_["r"]), i))

    SEA_F = {"thalassocracy": 0.2, "chiefdom": 0.45, "citystate": 0.7, "confederation": 3.0, "caravan": 3.0,
             "monastic": 3.0}

    def node_cost(i, v):
        s_ = seats[i]
        c = thin[v]
        k = s_["kind"]
        ck = s_.get("culture")
        if k == "confederation":
            c *= 0.45 if (herd[v] > 0 or grass[v] > 0) else 2.2
            if ckey[v] in ("cattle", "taiga", "icecoast"):
                c *= 2.0
        elif k == "hold":
            row = keys.index(s_["people"])
            c = min(c, 2.5) * ((0.5 if SGI[s_["people"]][v] == s_["sub"] else 1.5) if sh[row][v] >= 0.2 else 12.0)
        elif k == "caravan":
            c *= 0.5 if ckey[v] in ("caravan", "oasis") else 2.5
        elif k == "monastic":
            c = min(c, 2.0) * (0.3 if ckey[v] == "plateau" else 4.0)
        elif k == "thalassocracy":
            c = min(c, 2.5) * (0.6 if ckey[v] in ("archipelago", "navigators") else 3.0)
        elif k in ("citystate", "chiefdom"):
            c = min(c, 2.5) * (1.0 if ckey[v] == ck else 2.5)
        else:
            c *= (1.0 + 2.5 * (1 - hfrac[v])) * cmul[v]
        return c

    while heap:
        pr, raw, v, i = heapq.heappop(heap)
        if owner[v] >= 0:
            continue
        owner[v] = i
        for u, k_ in nbrs[v]:
            if owner[u] >= 0:
                continue
            w = ew[k_]
            if is_sea[k_]:
                w *= SEA_F.get(seats[i]["kind"], 1.0)
            nr_ = raw + w * node_cost(i, u)
            if nr_ > reach[i]:
                continue
            npr = nr_ / strength[i]
            if npr < best[u]:
                best[u] = npr
                heapq.heappush(heap, (npr, nr_, u, i))
    log(f"grown: {int((owner >= 0).sum())} of {int(livable.sum())} inhabited regions held")

    # biome round: every biome with real population gets at least one state of its own
    # (desert oasis states, tundra herders, highland and marsh realms ...)
    def dominant_biomes():
        dm = {}
        for i in set(owner[owner >= 0].tolist()):
            m_ = owner == i
            if pop[m_].sum() < 1e5:
                continue
            bb = np.bincount(b[m_], weights=area[m_], minlength=64)
            dm[int(bb.argmax())] = dm.get(int(bb.argmax()), 0) + 1
        return dm
    B300 = ball(300)
    n0 = len(seats)
    for rnd in range(2):
        dm = dominant_biomes()
        new = []
        for bi in np.unique(b[livable]):
            bi = int(bi)
            if bi in (0, 1, 2) or dm.get(bi) or pop[livable & (b == bi)].sum() < BIOME_MIN_POP:
                continue
            mb = livable & (b == bi)                 # biomes of stateless peoples keep their freedom
            if pop[mb & np.isin(ckey, [k for k, v in CU.CULTURES.items() if v[1] == "stateless"])].sum() > 0.5 * pop[mb].sum():
                continue
            free = livable & (b == bi) & (owner < 0) & ~no_seat
            if not free.any():
                continue
            cand_ = np.where(free)[0]
            sc_b = np.array([pop[ii][free[ii]].sum() for ii in (B300[c] for c in cand_)])
            r = int(cand_[np.argmax(sc_b)])
            if any(km(r, s_["r"]) < 150 for s_ in seats):
                continue
            seats.append(dict(r=r, tier="small", kind="biome", biome=bi))
            new.append(len(seats) - 1)
        if not new:
            break
        strength = np.r_[strength, np.full(len(new), 0.5)]
        reach = np.r_[reach, np.full(len(new), 40.0)]
        heap = [(0.0, 0.0, int(seats[i]["r"]), i) for i in new]
        best_b = np.full(NR, np.inf)
        while heap:
            pr, raw, v, i = heapq.heappop(heap)
            if owner[v] >= 0:
                continue
            owner[v] = i
            for u, k_ in nbrs[v]:
                if owner[u] >= 0:
                    continue
                nr_ = raw + ew[k_] * min(thin[u], 3.0) * min(cmul[u], 2.5) * (0.35 if b[u] == seats[i]["biome"] else 4.0)
                if nr_ <= reach[i] and nr_ < best_b[u]:
                    best_b[u] = nr_
                    heapq.heappush(heap, (nr_, nr_, u, i))
    NP = len(seats)
    log(f"biome round: {NP - n0} states for biomes without one")

    # drop polities too small to count
    pol_pop = np.bincount(owner[owner >= 0], weights=pop[owner >= 0], minlength=NP)
    pol_n = np.bincount(owner[owner >= 0], minlength=NP)
    for i in range(NP):
        lim_ = (40_000 if (seats[i]["kind"] in ("refuge", "domain", "citystate") or seats[i].get("form") == "cities") else
                0.1e6 if seats[i].get("form") == "principalities" else
                0.3e6 if seats[i].get("form") in ("kingdoms", "confederacy") else
                0.1e6 if seats[i]["kind"] in ("biome", "chiefdom") else
                0.2e6 if seats[i]["kind"] in ("monastic",) else
                0.3e6 if (seats[i]["tier"] == "small" or seats[i]["kind"] == "confederation") else 0.8e6)
        if pol_pop[i] < lim_ or (pol_n[i] < 2 and seats[i]["kind"] != "citystate" and seats[i].get("form") != "cities"):
            owner[owner == i] = -1

    # ------------------------------------------------------------------ colonies
    # A few coastal great powers are maritime empires: trading posts, colonies and colonial
    # provinces on far coasts, and protectorates over small overseas states.
    alive = [i for i in range(NP) if (owner == i).any()]
    pol_pop = np.bincount(owner[owner >= 0], weights=pop[owner >= 0], minlength=NP)
    cfrac = {i: float(pop[(owner == i) & coast].sum() / max(pol_pop[i], 1)) for i in alive}
    ranked = sorted([i for i in alive if seats[i]["tier"] == "great" and cfrac[i] > 0.03],
                    key=lambda i: -cfrac[i] * pol_pop[i] * float(np.exp(rng.normal(0, 0.3))))
    greats = []
    for i in ranked:                       # at most two seafaring empires per landmass
        if len(greats) < N_COLONIAL and sum(lm[seats[j]["r"]] == lm[seats[i]["r"]] for j in greats) < 2:
            greats.append(i)
    cand = [s_ for s_ in setl if s_["setting"] in ("Seaport", "River-mouth port")]
    G_ew = csr_matrix((np.r_[ew, ew], (np.r_[ea, eb], np.r_[eb, ea])), shape=(NR, NR))
    n_col = 0
    col_sites = []
    protect = {}
    for gi in greats:
        home = seats[gi]["r"]
        want = int(rng.integers(4, 8))
        got = 0
        opts = []
        for s_ in cand:
            r = s_["region"]
            if owner[r] >= 0 or km(r, home) < 2000 or (lm[r] == lm[home] and km(r, home) < 4000):
                continue
            opts.append((s_["pop"] * float(np.exp(rng.normal(0, 0.6))), r))
        for _, r in sorted(opts, reverse=True):
            if got >= want:
                break
            if owner[r] >= 0 or any(km(r, q) < 700 for q in col_sites):
                continue
            ci = len(seats)
            size = str(rng.choice(["trading post", "trading post", "colony", "colony", "colonial province"]))
            lim = {"trading post": 2.5, "colony": 8.0, "colonial province": 25.0}[size]
            d = dijkstra(G_ew, indices=r, limit=lim)
            take = np.isfinite(d) & livable & (owner < 0) & (lm == lm[r])
            if not take.any() or pop[take].sum() < 5e4:
                continue
            seats.append(dict(r=int(r), tier="small", kind="colony", colony_of=gi, colony_size=size))
            strength = np.r_[strength, 0.5]; reach = np.r_[reach, 0]
            owner[take] = ci
            col_sites.append(r)
            got += 1
            n_col += 1
        # protectorates: small coastal states overseas
        prot = [j for j in alive if j != gi and seats[j]["tier"] != "great" and seats[j]["kind"] != "colony"
                and j not in protect and cfrac.get(j, 0) > 0.1 and pol_pop[j] < 0.15 * pol_pop[gi]
                and km(seats[j]["r"], home) > 2500 and lm[seats[j]["r"]] != lm[home]]
        rng.shuffle(prot)
        for j in prot[:int(rng.integers(1, 3))]:
            protect[j] = gi
    NP = len(seats)
    log(f"{len(greats)} colonial empires, {n_col} colonies, {len(protect)} protectorates")

    # ------------------------------------------------------------------ leagues of city-states
    alive = [i for i in range(NP) if (owner == i).any()]
    adj = {}
    m = (owner[ea] >= 0) & (owner[eb] >= 0) & (owner[ea] != owner[eb])
    for a_, b_, w_ in zip(owner[ea][m], owner[eb][m], border_km[m] + is_sea[m] * 30):
        adj.setdefault(int(a_), {}); adj.setdefault(int(b_), {})
        adj[int(a_)][int(b_)] = adj[int(a_)].get(int(b_), 0) + w_
        adj[int(b_)][int(a_)] = adj[int(b_)].get(int(a_), 0) + w_
    pol_pop = np.bincount(owner[owner >= 0], weights=pop[owner >= 0], minlength=NP)
    pol_area = np.bincount(owner[owner >= 0], weights=area[owner >= 0], minlength=NP)
    league_of = {}
    city_states = [i for i in alive if seats[i].get("culture") in ("olive", "coldsea")
                   and seats[i]["kind"] in ("citystate", "chiefdom")]
    rng.shuffle(city_states)
    n_league = 0
    for i in city_states:
        if n_league >= 3 or i in league_of:
            continue
        mem = [i]
        for j in sorted(city_states, key=lambda j: km(seats[i]["r"], seats[j]["r"])):
            if j != i and j not in league_of and len(mem) < 6 and seats[j]["culture"] == seats[i]["culture"] \
                    and km(seats[i]["r"], seats[j]["r"]) < 1100:
                mem.append(j)
        if len(mem) >= 3 and rng.random() < 0.8:
            for j in mem:
                league_of[j] = i
            n_league += 1
    for j, lead in league_of.items():
        if j != lead:
            owner[owner == j] = lead
    seats_league = {lead: sorted({j for j, l in league_of.items() if l == lead}) for lead in set(league_of.values())}
    log(f"{n_league} leagues")

    # ------------------------------------------------------------------ vassals
    alive = [i for i in range(NP) if (owner == i).any()]
    pol_pop = np.bincount(owner[owner >= 0], weights=pop[owner >= 0], minlength=NP)
    pol_area = np.bincount(owner[owner >= 0], weights=area[owner >= 0], minlength=NP)
    adj = {}
    m = (owner[ea] >= 0) & (owner[eb] >= 0) & (owner[ea] != owner[eb])
    for a_, b_, w_ in zip(owner[ea][m], owner[eb][m], border_km[m] + is_sea[m] * 30):
        adj.setdefault(int(a_), {}); adj.setdefault(int(b_), {})
        adj[int(a_)][int(b_)] = adj[int(a_)].get(int(b_), 0) + w_
        adj[int(b_)][int(a_)] = adj[int(b_)].get(int(a_), 0) + w_
    overlord = {}
    for i in alive:
        if seats[i]["tier"] == "great" or i in seats_league or seats[i]["kind"] in ("colony",) or i in protect:
            continue
        nb_ = adj.get(i, {})
        if not nb_:
            continue
        tot = sum(nb_.values())
        big = max(nb_, key=lambda j: pol_pop[j])
        if seats[big]["tier"] != "great" or pol_pop[big] < 4 * pol_pop[i]:
            continue
        frac_b = nb_[big] / tot
        pr_ = 0.9 if frac_b > 0.8 else (0.35 if frac_b > 0.3 else 0.1)
        if seats[i]["kind"] == "hold":
            pr_ *= 0.5
        if rng.random() < pr_:
            overlord[i] = (big, "vassal" if frac_b > 0.6 else "tributary")
    for j, gi in protect.items():
        overlord[j] = (gi, "protectorate")
    log(f"{len(overlord)} vassals, tributaries and protectorates")

    # ------------------------------------------------------------------ where, in words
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
        ew_ = "east" if dlo > 12 else ("west" if dlo < -12 else "")
        return f"{ns + ew_ if ns or ew_ else 'central'} {cnames[j]}"

    # ------------------------------------------------------------------ fallen empires
    G_all = csr_matrix((np.r_[ew * thin[eb], ew * thin[ea]], (np.r_[ea, eb], np.r_[eb, ea])), shape=(NR, NR))
    emp = []
    eused = []
    order = np.argsort(-hin[600] * np.exp(rng.normal(0, 0.5, NR)))
    for r in order:
        if len(emp) >= 8:
            break
        if not (hum_ok[r] and city_r[r] > 0):
            continue
        if any(km(r, q) < 2000 for q in eused):
            continue
        eused.append(int(r))
        lim = 140 * float(np.exp(rng.normal(0, 0.25)))
        d = dijkstra(G_all, indices=int(r), limit=lim)
        ext = np.isfinite(d) & livable & (hfrac > 0.3)
        if area[ext].sum() < 1.2e6:          # too small to have been an empire
            eused.pop()
            continue
        fell = int(rng.uniform(250, 3800) // 50 * 50)
        dur = int(rng.uniform(150, 900) // 10 * 10)
        cause = rng.choice(["civil war over the succession", "invasion from the steppe", "plague and famine",
                            "its state power starved when the cult was abandoned",
                            "its state power grew too strong and turned on it",
                            "a magical disaster at its capital", "the trade routes moved away",
                            "over-extension and revolt of the provinces", "a long drought",
                            "a Godfall in its heartland"])
        emp.append(dict(r=int(r), ext=ext, fell=fell, rise=fell + dur, cause=str(cause)))
    emp.sort(key=lambda x: -x["rise"])
    log(f"{len(emp)} fallen empires")

    # ------------------------------------------------------------------ attributes
    goods_tot = {}
    for r in range(NR):
        for gd in goods[r]:
            goods_tot[gd] = goods_tot.get(gd, 0) + pop[r]
    RARE = {"Pearls", "Silk", "Ivory", "Spices", "Incense and resins", "Furs", "Wine and oil", "Dyes", "Fine woods"}
    feat_r = {}
    for x in feats:
        if x["group"] == "landscape":
            continue
        v = sphere.latlon_to_xyz(x["lat"], x["lon"]).reshape(3)
        feat_r.setdefault(x["name"], []).append(int(np.argmax(xyz @ v)))
    mana_well_r = {s_["region"] for s_ in setl if s_["setting"] == "Mana well"}
    alive = [i for i in range(NP) if (owner == i).any()]
    pol_pop = np.bincount(owner[owner >= 0], weights=pop[owner >= 0], minlength=NP)
    order_p = sorted(alive, key=lambda i: -pol_pop[i])
    num = {i: k + 1 for k, i in enumerate(order_p)}
    used_feat = {}
    polities = []
    adj_final = {}
    m = (owner[ea] >= 0) & (owner[eb] >= 0) & (owner[ea] != owner[eb])
    for a_, b_, w_ in zip(owner[ea][m], owner[eb][m], border_km[m] + is_sea[m] * 30):
        adj_final.setdefault(int(a_), {}); adj_final.setdefault(int(b_), {})
        adj_final[int(a_)][int(b_)] = adj_final[int(a_)].get(int(b_), 0) + w_
        adj_final[int(b_)][int(a_)] = adj_final[int(b_)].get(int(a_), 0) + w_

    def wchoice(d):
        ks = list(d); w = np.array([max(d[k], 0) for k in ks], float)
        return ks[int(rng.choice(len(ks), p=w / w.sum()))]

    trad_home_r = [int(np.argmax(xyz @ sphere.latlon_to_xyz(t_["homeland"]["lat"], t_["homeland"]["lon"]).reshape(3)))
                   for t_ in trads if t_.get("homeland")]
    n_colonies = {}
    for s_ in seats:
        if s_["kind"] == "colony" and (owner == seats.index(s_)).any():
            n_colonies[s_["colony_of"]] = n_colonies.get(s_["colony_of"], 0) + 1
    for i in order_p:
        S_ = seats[i]
        mem = owner == i
        P = float(pop[mem].sum()); A = float(area[mem].sum())
        wpop = pop[mem]
        frac = lambda v: float((v[mem] * wpop).sum() / max(P, 1))
        f_farm, f_herd, f_coast = frac(farm), frac(herd), frac(coast.astype(float))
        f_isl = frac(isl_r.astype(float)); f_rice = frac((live == 1).astype(float))
        cw = np.bincount(cu[mem & (cu >= 0)], weights=pop[mem & (cu >= 0)], minlength=len(CU.KEYS))
        main_c = CU.KEYS[int(cw.argmax())] if cw.sum() > 0 else ""
        f_main_c = float(cw.max() / max(cw.sum(), 1))
        seat_c = S_.get("culture") or main_c
        f_temp = frac(((t > 4) & (t < 16)).astype(float))
        f_hum = frac(hfrac)
        fams_ = np.bincount(lfam[mem], weights=wpop, minlength=len(lfams))
        n_fam = int((fams_ > 0.12 * P).sum())
        # peoples
        pk = popk[:, mem].sum(1)
        top_pe = [(peo[q]["name"], round(float(pk[q] / max(P, 1)), 3)) for q in np.argsort(-pk)[:5] if pk[q] > 0.01 * P]
        n_pe = sum(1 for _, s in top_pe if s > 0.1)
        # capital
        cap_r = S_["r"]
        cits = sorted([s_ for s_ in setl if mem[s_["region"]]], key=lambda s_: -s_["pop"])
        cap = next((s_ for s_ in cits if s_["region"] == cap_r), None)
        if cits and (cap is None or cap["pop"] < 0.35 * cits[0]["pop"]):
            cap = cits[0]   # the court went where the people and money are
        tier = "great" if (S_["tier"] == "great" or P >= 30e6) else ("mid" if P >= 1.5e6 else "small")
        kind = S_["kind"]
        f_dry = frac(((p < 300) | np.isin(b, CU.DESERT)).astype(float))
        f_mtn = frac(up(emax - e, 800, 2500))
        f_cold = frac(np.isin(b, [TUNDRA, TAIGA, POLARD]).astype(float))
        f_marsh = frac(np.isin(b, [19, 18]).astype(float))
        f_jungle = frac(np.isin(b, [16, 20]).astype(float))
        land_kind = (("oasis state", "desert kingdom") if f_dry > 0.5 else
                     ("mountain principality", "highland kingdom") if f_mtn > 0.5 else
                     ("marsh realm", "marsh kingdom") if f_marsh > 0.3 else
                     ("tundra chiefdom", "northern realm") if f_cold > 0.6 and dens[mem].mean() < 5 else
                     ("forest chiefdom", "forest kingdom") if f_jungle > 0.7 and cap is None else None)
        # structure
        if i in seats_league:
            structure = ("league of city-states" if seats[i].get("culture") == "olive" else "trading league")
        elif kind == "citystate":
            structure = {"canal": "temple-city", "oasis": "oasis city", "archipelago": "free port"}.get(seat_c, "city-state")
        elif kind == "chiefdom":
            structure = {"navigators": "island chiefdom", "salmon": "house chiefdom"}.get(seat_c, "sea chieftaincy")
        elif kind == "caravan":
            structure = "caravan empire" if (tier == "great" or P > 10e6) else "caravan kingdom"
        elif kind == "monastic":
            structure = "monastic realm"
        elif kind == "thalassocracy":
            structure = "thalassocracy"
        elif kind == "colony":
            structure = S_.get("colony_size", "colony")
        elif kind == "hold":
            structure = f"{peo[keys.index(S_['people'])]['name']} {S_['sname']}"
        elif kind == "refuge":
            structure = "refuge settlement"
        elif kind == "domain":
            structure = "domain of a power"
        elif kind == "confederation" or f_herd > 0.5:
            structure = ("tent confederation" if seat_c == "oasis" else
                         "pastoral confederation" if tier != "great" else "steppe empire")
        elif tier == "great" and n_colonies.get(i, 0) >= 3:
            structure = "maritime empire"
        elif tier == "great":
            structure = ("mandala empire" if (f_rice > 0.35 or (main_c == "temple" and f_main_c > 0.4)) else
                         "thalassocracy" if f_isl > 0.4 else
                         "empire" if (n_fam >= 2 or A > 2.5e6 or n_pe >= 2) else "great kingdom")
        elif land_kind and (tier == "small" or rng.random() < 0.7):
            structure = land_kind[0] if tier == "small" else land_kind[1]
        elif tier == "mid":
            nb_big = [j for j in adj_final.get(i, {}) if pol_pop[j] > 5 * P and seats[j]["tier"] == "great"]
            emp_core = any(x["ext"][S_["r"]] and mem[x["r"]] for x in emp)
            holy = any(mem[r_] for r_ in trad_home_r)
            structure = ("mandala kingdom" if f_rice > 0.35 else "island realm" if f_isl > 0.5 else
                         "rump empire" if (emp_core and rng.random() < 0.8) else
                         "temple realm" if (holy and rng.random() < 0.6) else
                         "federation of peoples" if (n_pe >= 2 and rng.random() < 0.7) else
                         "march" if (nb_big and rng.random() < 0.5) else
                         "sea kingdom" if (f_coast > 0.35 and rng.random() < 0.6) else
                         "dual kingdom" if (n_fam >= 2 and rng.random() < 0.5) else
                         "feudal kingdom" if (f_temp > 0.6 and rng.random() < 0.5) else
                         "corridor state" if (frac(up(river, 3000, 20000)) > 0.4 and rng.random() < 0.6) else
                         "principality" if (P < 3e6 and rng.random() < 0.5) else
                         "elective kingdom" if rng.random() < 0.15 else "kingdom")
        else:
            if cap is not None and (A < 40_000 or (A < 150_000 and cap["pop"] > 0.12 * P)):
                structure = "city-state"
            elif cap is None:
                structure = "chiefdom" if P < 4e5 else "paramount chiefdom"
            else:
                structure = "principality" if (P > 4e5 or rng.random() < 0.6) else "chiefdom"
        # government
        gw = dict(GOVERNMENTS)
        CHIEFLY = ("chiefdom", "paramount chiefdom", "island chiefdom", "house chiefdom", "sea chieftaincy")
        if structure in CHIEFLY:
            gw = {"chief and council": 5, "paramount chief": 3, "council of elders": 3, "sacred monarchy": 1,
                  "rule by the dead": 0.3, "communal federation": 0.3}
        elif structure == "temple-city":
            gw = {"temple state": 5, "theocracy": 2, "oligarchy of great houses": 1, "hereditary monarchy": 1}
        elif structure == "monastic realm":
            gw = {"theocracy": 5, "rule by the dead": 0.5, "academy state": 1}
        elif structure == "thalassocracy":
            gw = {"merchant republic": 3, "oligarchy of great houses": 2, "hereditary monarchy": 2, "diarchy": 1}
        elif structure in ("caravan kingdom", "caravan empire"):
            gw = {"hereditary monarchy": 4, "military state": 1, "merchant republic": 1, "elective monarchy": 1}
        elif structure in ("oracle kingdom", "fire-temple realm"):
            gw = {"sacred monarchy": 3, "theocracy": 2, "hereditary monarchy": 2, "temple state": 1}
        elif structure in ("pastoral confederation", "steppe empire", "tent confederation"):
            gw = {"khan and kurultai": 6, "elective monarchy": 2, "council of elders": 1, "rotating crown": 1,
                  "military state": 1}
        elif structure in ("city-state", "league of city-states", "trading league", "free port", "oasis city",
                           "maritime republic"):
            gw = {"merchant republic": 5, "oligarchy of great houses": 3, "citizens' democracy": 1.5,
                  "guild state": 1.5, "hereditary monarchy": 1.5, "rule by lot": 0.6, "academy state": 0.5,
                  "temple state": 1, "magocracy": 0.6, "rule by judges": 0.4, "communal commune": 0.4}
        elif kind == "hold":
            gw = {"council of elders": 3, "memory council": 2, "hereditary monarchy": 2, "aristocracy": 1,
                  "pact of founding houses": 1}
        elif structure == "domain of a power":
            gw = {"rule by a power": 1}
        elif structure == "refuge settlement":
            gw = {"communal federation": 2, "citizens' democracy": 1, "council of elders": 1}
        elif structure in ("colony", "colonial province"):
            gw = {"governor of the home state": 3, "charter company": 2}
        elif structure == "trading post":
            gw = {"charter company": 3, "governor of the home state": 1}
        if structure not in CHIEFLY:
            gw.pop("chief and council", None); gw.pop("paramount chief", None)
        if structure.startswith("mandala") or structure == "god-king":
            gw["sacred monarchy"] = gw.get("sacred monarchy", 0) + 6
        if any(r_ in mana_well_r for r_ in np.where(mem)[0]):
            gw["magocracy"] = gw.get("magocracy", 0) + 2
        tr_ = rtop[mem]
        tw = np.bincount(tr_[tr_ >= 0], weights=wpop[tr_ >= 0], minlength=NG) if (tr_ >= 0).any() else np.zeros(NG)
        top_t = int(np.argmax(tw)) if tw.sum() > 0.25 * P else -1
        if top_t >= 0 and trads[top_t]["homeland"] and mem[int(np.argmin(((lat - trads[top_t]["homeland"]["lat"]) ** 2
                                                                         + (lon - trads[top_t]["homeland"]["lon"]) ** 2)))]:
            gw["theocracy"] = gw.get("theocracy", 0) + 4
        lam = sum(s for nm_, s in top_pe if nm_ in ("Lamhankhē", "Hanëkhē", "Nukhkhē"))
        if lam > 0.15:
            gw["memory council"] = gw.get("memory council", 0) + 3
        government = wchoice(gw)
        if kind == "hold" and S_.get("gov"):
            government = S_["gov"]
        # mixed forms now and then
        if tier != "small" and kind != "hold" and rng.random() < 0.25:
            extra = rng.choice(["with a magocratic council", "with a council of the dead", "with an oracle's veto",
                                "with a citizens' assembly", "with a priestly senate", "with a merchants' chamber"])
            clash = {"with a magocratic council": "magocracy", "with a council of the dead": "rule by the dead",
                     "with a priestly senate": "theocracy", "with a merchants' chamber": "merchant republic",
                     "with a citizens' assembly": "citizens' democracy"}
            if clash.get(str(extra)) != government:
                government = f"{government} {extra}"
        # central cities
        central = []
        if cap is not None:
            central.append(cap)
        n_cent = 1 if tier == "small" else int(np.clip(A / 5e5, 1, 8))
        for s_ in cits:
            if len(central) >= n_cent:
                break
            if all(km(s_["region"], c_["region"]) > 500 for c_ in central):
                central.append(s_)
        if i in seats_league:
            central = []
            for j in seats_league[i]:
                cj = sorted([s_ for s_ in setl if s_["region"] in set(np.where(mem)[0])
                             and km(s_["region"], seats[j]["r"]) < 150], key=lambda s_: -s_["pop"])
                if cj and cj[0] not in central:
                    central.append(cj[0])
        if structure in ("pastoral confederation", "steppe empire", "tent confederation"):
            capital_kind = "moving court" if rng.random() < 0.5 else "seasonal seat"
        elif structure in ("league of city-states", "trading league"):
            capital_kind = "member cities (council rotates)"
        elif cap is None:
            capital_kind = "seat (a chief's town)"
        elif tier != "small" and rng.random() < 0.12:
            capital_kind = "twin capitals"
        else:
            capital_kind = "capital"
        if capital_kind == "twin capitals" and len(central) < 2:
            capital_kind = "capital"
        # language and religion of the state
        cap_reg = cap["region"] if cap else cap_r
        st_lang = lfams[lfam[cap_reg]]["label"] if lfam[cap_reg] >= 0 else None
        if kind == "hold":
            own_f = [fi_ for fi_, _, _ in rl[cap_reg] if lfams[fi_]["carrier"] == S_["people"]]
            if not own_f:
                own_f = [k2 for k2, fo in enumerate(lfams) if fo["carrier"] == S_["people"]][:1]
            if own_f:
                st_lang = lfams[own_f[0]]["label"]
        maj_f = int(np.argmax(fams_))
        st_rel = trads[rtop[cap_reg]]["label"] if rtop[cap_reg] >= 0 else (
            trads[rdom[cap_reg]]["label"] if rdom[cap_reg] >= 0 else None)
        if government in ("theocracy", "temple state") and top_t >= 0:
            st_rel = trads[top_t]["label"]
        rel_policy = "favours one tradition"
        if rng.random() < 0.2:
            rel_policy = "patronises several traditions to balance them"; st_rel = None
        elif structure == "refuge settlement":
            rel_policy = "keeps no state cult"; st_rel = None
        # tests for special features
        tests = {"any": True, "small": tier == "small", "coast": f_coast > 0.2, "dry": frac((p < 400).astype(float)) > 0.4,
                 "river": frac(up(river, 2000, 15000)) > 0.3, "city": cap is not None and cap["pop"] > 200_000,
                 "cities": len(central) >= 2, "trade": cap is not None and cap["setting"] in ("Seaport", "River-mouth port", "Market town", "Oasis"),
                 "bilingual": n_fam >= 2, "multi": n_pe >= 3, "old": tier == "great",
                 "neighbour": bool(adj_final.get(i)), "citystate": structure == "city-state",
                 "eclipse": frac(eclr) > 0.25, "manawell": any(r_ in mana_well_r for r_ in np.where(mem)[0]),
                 "claimed": frac(claimed) > 0.2, "successor": any(x["ext"][cap_reg] for x in emp),
                 "mountain": frac(up(emax - e, 800, 2500)) > 0.3, "herd": f_herd > 0.3}
        for nm_ in feat_r:
            tests[f"f:{nm_}"] = any(mem[r_] for r_ in feat_r[nm_])
        for q, k in enumerate(keys):
            tests[f"p:{k}"] = bool(pk[q] > 0.04 * P and pk[q] > 50_000)
        gd_best = None
        for gd in RARE:
            v = sum(pop[r_] for r_ in np.where(mem)[0] if gd in goods[r_])
            if goods_tot.get(gd) and v / goods_tot[gd] > 0.25:
                gd_best = gd
        tests["goods"] = gd_best is not None
        specific = [x for x in SPECIAL if x[2] not in ("any",) and tests.get(x[2], False)]
        prio = [x for x in specific if x[2].startswith(("f:", "p:")) or x[2] in ("eclipse", "manawell", "claimed", "goods")]
        cands_ = [x for x in prio if used_feat.get(x[0], 0) < 1]
        if not cands_:
            pool = [x for x in SPECIAL if tests.get(x[2], False) and not used_feat.get(x[0])] or \
                   [x for x in SPECIAL if tests.get(x[2], False)]
            w_ = np.array([1 / (1 + 6 * used_feat.get(x[0], 0)) ** 2 for x in pool])
            cands_ = [pool[int(rng.choice(len(pool), p=w_ / w_.sum()))]]
        fx = cands_[int(rng.integers(len(cands_)))]
        used_feat[fx[0]] = used_feat.get(fx[0], 0) + 1
        special = fx[1].format(good=(gd_best or "").lower())
        gcount = {}
        for r_ in np.where(mem)[0]:
            for gd in goods[r_]:
                gcount[gd] = gcount.get(gd, 0) + pop[r_]
        known_for = [gd.lower() for gd, _ in sorted(gcount.items(), key=lambda kv: -kv[1] / max(goods_tot.get(kv[0], 1), 1))[:2]]
        # relations
        nb_ = adj_final.get(i, {})
        rel = dict(neighbours=[num[j] for j in sorted(nb_, key=lambda j: -nb_[j])[:8]])
        if i in overlord:
            rel[overlord[i][1] + "_of"] = num.get(overlord[i][0])
        if kind == "colony":
            rel["colony_of"] = num.get(S_["colony_of"])
        vass = [num[j] for j, (o, _) in overlord.items() if o == i and j in num]
        if vass:
            rel["vassals_and_tributaries"] = vass
        if seats_league.get(i):
            rel["league_members"] = len(seats_league[i])
        rivals = [j for j in nb_ if 0.4 < pol_pop[j] / max(P, 1) < 2.5 and j not in overlord and i not in overlord]
        if rivals:
            rel["rival"] = num[max(rivals, key=lambda j: nb_[j])]
        succ = [k for k, x in enumerate(emp) if x["ext"][cap_reg]]
        founded = int(rng.uniform(80, 1400 if tier == "small" else 900) // 10 * 10)
        polities.append(dict(
            code=num[i], _i=i, tier=tier, structure=structure, government=government,
            population=int(P), area_km2=int(A), where=where(cap_reg),
            capital_kind=capital_kind,
            central_cities=[dict(lat=c_["lat"], lon=c_["lon"], pop=c_["pop"], tier=c_["tier"], setting=c_["setting"])
                            for c_ in central],
            seat={"lat": round(float(lat[cap_reg]), 2), "lon": round(float(lon[cap_reg]), 2)},
            state_language=st_lang, majority_language=lfams[maj_f]["label"],
            court_language_differs=bool(st_lang and st_lang != lfams[maj_f]["label"]),
            language_families=n_fam, state_religion=st_rel, religion_policy=rel_policy,
            peoples=top_pe, culture=CU.CULTURES[main_c][0] if main_c else None,
            subgroup=(f"{S_['subgroup']} ({peo[keys.index(S_['people'])]['name']})" if kind == "hold" else None),
            special=special, special_key=fx[0], known_for=known_for, founded_years_ago=founded,
            claims_empires=succ, relations=rel))
    # labels
    for x in polities:
        x["label"] = f"Polity {x['code']} ({x['structure']}, {x['where']})"
        x["id"] = (f"polity-{abs(x['seat']['lat']) * 10:03.0f}{'n' if x['seat']['lat'] >= 0 else 's'}-"
                   f"{abs(x['seat']['lon']) * 10:04.0f}{'e' if x['seat']['lon'] >= 0 else 'w'}")
    idx = {x["_i"]: k for k, x in enumerate(polities)}
    pid = np.full(NR, -1, np.int32)
    for i, k in idx.items():
        pid[owner == i] = k
    for x in polities:
        x.pop("_i")

    # state religions, second pass: a non-human state favours its own people's ways where
    # most of its people follow them, and every great tradition with REL_MIN followers or
    # more is the favoured faith of at least one state (where it is strongest, taking the
    # state from a tradition that keeps another state, or from a state that balances several)
    rr_ = json.loads((ST / "s13" / "region_religions.json").read_text())["regions"]
    fol = [dict() for _ in polities]
    for r in range(NR):
        if pid[r] >= 0 and pop[r] > 0:
            for e_ in rr_[r]:
                fol[pid[r]][e_[0]] = fol[pid[r]].get(e_[0], 0.0) + pop[r] * e_[1] / 100.0
    lab_t = {t["label"]: j for j, t in enumerate(trads)}
    ways_of = {t.get("key"): j for j, t in enumerate(trads) if t["group"] == "people"}
    name_key = {pp["name"]: keys[i_] for i_, pp in enumerate(peo)}
    fixed = set()

    def set_rel(k, j):
        polities[k]["state_religion"] = trads[j]["label"]
        polities[k]["religion_policy"] = "favours one tradition"
        fixed.add(k)

    for k, x in enumerate(polities):
        if not x.get("subgroup"):
            continue
        j = ways_of.get(name_key.get(x["subgroup"].rsplit("(", 1)[1][:-1]))
        tot = sum(fol[k].values())
        if j is not None and tot > 0 and (fol[k].get(j, 0) >= 0.5 * tot or fol[k].get(j, 0) >= max(fol[k].values())):
            set_rel(k, j)
    n_states = lambda j: sum(1 for x in polities if lab_t.get(x["state_religion"]) == j)
    big = sorted((j for j, t in enumerate(trads) if t["group"] == "great" and int(t["followers"]) >= REL_MIN),
                 key=lambda j: -int(trads[j]["followers"]))
    for floor, allow_fixed in ((REL_SHARE, False), (0.05, True)):     # then a fallback where it is strongest
        for j in big:
            if n_states(j):
                continue
            best, bs = None, floor
            for k, x in enumerate(polities):
                tot = sum(fol[k].values())
                if (k in fixed and not allow_fixed) or tot <= 0 or x["structure"] == "refuge settlement":
                    continue
                cur = lab_t.get(x["state_religion"])
                if cur is not None and n_states(cur) < 2:
                    continue
                sj = fol[k].get(j, 0) / tot
                if sj > bs:
                    best, bs = k, sj
            if best is not None:
                set_rel(best, j)
    for k, x in enumerate(polities):                      # a faith few of the people share
        j, tot = lab_t.get(x["state_religion"]), sum(fol[k].values())
        if j is not None and tot > 0 and fol[k].get(j, 0) < REL_SHARE * tot:
            x["religion_policy"] = "favours the court's faith, held by few of its people"

    # empires: attributes
    emp_out = []
    for k, x in enumerate(emp):
        ext = x["ext"]
        succ = sorted({int(pid[r]) for r in np.where(ext)[0] if pid[r] >= 0})
        succ = [s_ for s_ in succ if (pid[ext] == s_).sum() > 0.25 * (pid == s_).sum()]
        cap_today = pid[x["r"]]
        alive_cap = any(abs(c_["lat"] - lat[x["r"]]) < 0.6 and abs(c_["lon"] - lon[x["r"]]) < 0.6
                        for po in polities for c_ in po["central_cities"])
        fams_ = np.bincount(lfam[ext], weights=pop[ext], minlength=len(lfams))
        emp_out.append(dict(code=k + 1, label=f"Fallen empire {k + 1} ({where(x['r'])}, fell ~{x['fell']} years ago)",
                            capital={"lat": round(float(lat[x["r"]]), 2), "lon": round(float(lon[x["r"]]), 2),
                                     "today": "a capital still" if alive_cap else "a ruin or a provincial town"},
                            rose_years_ago=x["rise"], fell_years_ago=x["fell"], cause_of_fall=x["cause"],
                            area_km2=int(area[ext].sum()), people_today=int(pop[ext].sum()),
                            court_language=lfams[lfam[x["r"]]]["label"],
                            language_families=int((fams_ > 0.08 * pop[ext].sum()).sum()),
                            successors=[polities[s_]["label"] for s_ in succ][:10]))
    emp_of = [[] for _ in range(NR)]
    for k, x in enumerate(emp):
        for r in np.where(x["ext"])[0]:
            emp_of[r].append(k)

    # ------------------------------------------------------------------ zones
    # Populous land outside the states is grouped into patchwork zones: many small states,
    # city leagues, chiefdoms or clan holds, written up as one entry each. The rest stays
    # stateless: bands, villages and wilderness, described by its peoples.
    zfree = (pid < 0) & livable
    B250 = ball(250)
    hz = np.array([pop[ii][zfree[ii]].sum() for ii in B250])
    zmul = np.where(np.isin(ckey, ["canal", "terrace", "clan", "olive", "coldsea"]), 2.0,
                    np.where(np.isin(ckey, [k for k, v in CU.CULTURES.items() if v[1] == "stateless"]), 0.4, 1.0))
    zsc = np.where(zfree & (dens >= 6), hz * zmul * np.exp(rng.normal(0, 0.3, NR)), -1)
    zseeds = []
    for r in np.argsort(-zsc):
        if zsc[r] < 0 or len(zseeds) >= 3 * N_ZONES:
            break
        if all(km(r, q) > 800 for q in zseeds):
            zseeds.append(int(r))
    zown = np.full(NR, -1)
    zbest = np.full(NR, np.inf)
    heap = [(0.0, r, k) for k, r in enumerate(zseeds)]
    while heap:
        c0, v, k = heapq.heappop(heap)
        if zown[v] >= 0:
            continue
        zown[v] = k
        for u, k_ in nbrs[v]:
            if zown[u] >= 0 or not zfree[u] or dens[u] < 2:
                continue
            nc_ = c0 + ew[k_] * thin[u]
            if nc_ < ZONE_REACH and nc_ < zbest[u]:
                zbest[u] = nc_
                heapq.heappush(heap, (nc_, u, k))
    zpop = np.bincount(zown[zown >= 0], weights=pop[zown >= 0], minlength=len(zseeds))
    patch_seed = np.array([ckey[r] in ("canal", "terrace") for r in zseeds])
    keep = [k for k in np.argsort(-zpop * np.where(patch_seed, 2.0, 1.0)) if zpop[k] >= (1.5e6 if patch_seed[k] else 3e6)][:N_ZONES]
    # the terrace country: each mountain pocket of valley lordships is a zone of its own; so
    # is each heartland of a non-human people that lives in assemblies, clans or communes
    extra_label = {}
    patch_sets = [((ckey == "terrace"), None, 10)]
    for i_, k_ in enumerate(keys):
        for sgk, (sgname, form, sname, _, _, _) in enumerate(SPP.SUBGROUPS.get(k_, [])):
            if form == "commons":
                patch_sets.append(((sh[i_] >= 0.3) & (SGI[k_] == sgk), f"{sname} ({peo[i_]['name']})", 4))
    for mask_, lab_, nmax in patch_sets:
        free_t = mask_ & zfree & ~np.isin(zown, keep)
        me_t = free_t[ea] & free_t[eb] & ~is_sea
        _, comp_t = connected_components(csr_matrix((np.ones(int(me_t.sum())), (ea[me_t], eb[me_t])), shape=(NR, NR)),
                                         directed=False)
        ct_pop = np.bincount(comp_t[free_t], weights=pop[free_t], minlength=comp_t.max() + 1)
        for c_ in np.argsort(-ct_pop)[:nmax]:
            if ct_pop[c_] < 0.8e6:
                break
            mm = free_t & (comp_t == c_)
            zseeds.append(int(np.where(mm)[0][np.argmax(pop[mm])]))
            zown[mm] = len(zseeds) - 1
            keep.append(len(zseeds) - 1)
            if lab_:
                extra_label[len(zseeds) - 1] = lab_
    zone_of = np.full(NR, -1, np.int32)
    zones = []
    zfeat = list(rng.permutation(len(ZONE_FEATURES)))
    used_zf = set()

    def zone_feature(mem, zc, nbz):
        ok = {"any": True, "coast": coast[mem].mean() > 0.15, "mountain": up(emax - e, 800, 2500)[mem].mean() > 0.3,
              "mana": claimed[mem].mean() > 0.1 or any(s_["region"] in mana_well_r for s_ in zc),
              "border": len(nbz) >= 1, "border2": len({polities[j]["code"] for j in nbz}) >= 2,
              "rural": len(zc) <= 2, "empire": any(x["ext"][mem].mean() > 0.3 for x in emp),
              "city": len(zc) >= 1 and zc[0]["pop"] > 100_000}
        pool = [k2 for k2 in zfeat if ZONE_FEATURES[k2][1] != "any" and ok[ZONE_FEATURES[k2][1]] and k2 not in used_zf]
        pool += [k2 for k2 in zfeat if ZONE_FEATURES[k2][1] == "any" and k2 not in used_zf]
        k2 = pool[0] if pool else zfeat[0]
        used_zf.add(k2)
        return ZONE_FEATURES[k2][0]
    home_r = [int(np.argmax(xyz @ sphere.latlon_to_xyz(t_["homeland"]["lat"], t_["homeland"]["lon"]).reshape(3)))
              for t_ in trads if t_.get("homeland")]
    for zi, k in enumerate(keep):
        mem = zown == k
        zone_of[mem] = zi
    for zi, k in enumerate(keep):
        mem = zone_of == zi
        P = float(pop[mem].sum()); A = float(area[mem].sum())
        wpop = pop[mem]
        frac = lambda v: float((v[mem] * wpop).sum() / max(P, 1))
        zc = sorted([s_ for s_ in setl if mem[s_["region"]]], key=lambda s_: -s_["pop"])
        pk = popk[:, mem].sum(1)
        top_pe = [(peo[q]["name"], round(float(pk[q] / max(P, 1)), 3)) for q in np.argsort(-pk)[:4] if pk[q] > 0.02 * P]
        surf = [q for q in np.argsort(-pk) if q > 0 and keys[q] not in VERTICAL and keys[q] not in HOST]
        if k in extra_label:
            kind = "scattered holds"; kind_label = extra_label[k]
        elif frac(hfrac) < 0.5 and surf and pk[surf[0]] > 0.3 * P:
            q = int(surf[0])
            kind = "scattered holds"; kind_label = f"scattered {peo[q]['name']} holds"
            if keys[q] in SPP.SUBGROUPS:                 # named for the people's main subgroup there
                sgw = np.bincount(SGI[keys[q]][mem], weights=popk[q][mem], minlength=len(SPP.SUBGROUPS[keys[q]]))
                sgk = int(sgw.argmax())
                sgname, form, sname, _, _, _ = SPP.SUBGROUPS[keys[q]][sgk]
                kind_label = f"{sname or sgname} ({peo[q]['name']})" if form == "commons" else \
                    f"{sgname} ({peo[q]['name']}, {'no states' if form in ('stateless', 'embedded') else 'small polities'})"
        else:
            urban = sum(c_["pop"] for c_ in zc) / max(P, 1)
            sc_k = {"free cities": frac(coast.astype(float)) * min(len(zc) / 3, 1.0) * 1.6,
                    "hill lordships": frac(up(emax - e, 600, 2200)) * 1.3,
                    "herding clans": frac(herd) * 1.6,
                    "temple lands": frac(claimed) * 3 + 0.4 * any(mem[r_] for r_ in home_r),
                    "chiefdoms": 1 - min(urban * 25, 1.0),
                    "petty kingdoms": frac(farm) * 0.7}
            cwz = np.bincount(cu[mem & (cu >= 0)], weights=pop[mem & (cu >= 0)], minlength=len(CU.KEYS))
            zc_k = CU.KEYS[int(cwz.argmax())] if cwz.sum() > 0 else ""
            pref = {"canal": "rival temple-cities", "olive": "free cities", "terrace": "hill lordships",
                    "clan": "clan lordships", "coldsea": "sea chieftaincies", "horse": "herding clans",
                    "cattle": "herding clans", "oasis": "herding clans", "oracle": "temple lands"}.get(zc_k)
            if pref:
                sc_k[pref] = sc_k.get(pref, 0) + 1.2
            used_k = [z_["kind"] for z_ in zones]
            kind = max(sc_k, key=lambda k2: sc_k[k2] / (1 + 0.6 * used_k.count(k2)))
            kind_label = kind
        units = int(np.clip(round(P / ZONE_UNIT[kind]), 4, 120))
        seed = zseeds[k]
        fams_ = np.bincount(lfam[mem], weights=wpop, minlength=len(lfams))
        tr_ = rtop[mem]
        tw = np.bincount(tr_[tr_ >= 0], weights=wpop[tr_ >= 0], minlength=NG) if (tr_ >= 0).any() else np.zeros(NG)
        nbz = sorted({int(pid[u]) for r_ in np.where(mem)[0] for u, _ in nbrs[r_] if pid[u] >= 0})
        zones.append(dict(
            code=zi + 1, kind=kind_label, population=int(P), area_km2=int(A), where=where(seed),
            small_states=units,
            main_cities=[dict(lat=c_["lat"], lon=c_["lon"], pop=c_["pop"], tier=c_["tier"], setting=c_["setting"])
                         for c_ in zc[:4]],
            seat={"lat": round(float(lat[seed]), 2), "lon": round(float(lon[seed]), 2)},
            language_families=[lfams[f]["label"] for f in np.argsort(-fams_)[:3] if fams_[f] > 0.1 * P],
            main_traditions=[trads[t_]["label"] for t_ in np.argsort(-tw)[:3] if tw[t_] > 0.1 * P],
            peoples=top_pe, feature=zone_feature(mem, zc, nbz),
            bordering_states=[polities[j]["label"] for j in nbz][:8],
            claims_empires=[k2 + 1 for k2, x in enumerate(emp) if x["ext"][mem].mean() > 0.3]))
    for x in zones:
        x["label"] = f"Zone {x['code']} ({x['kind']}, {x['where']})"
        x["id"] = (f"zone-{abs(x['seat']['lat']) * 10:03.0f}{'n' if x['seat']['lat'] >= 0 else 's'}-"
                   f"{abs(x['seat']['lon']) * 10:04.0f}{'e' if x['seat']['lon'] >= 0 else 'w'}")
    log(f"{len(zones)} zones")

    # ------------------------------------------------------------------ vertical realms
    realms = []
    realm_of = np.full(NR, -1, np.int32)
    for q, k in enumerate(keys):
        if k not in VERTICAL:
            continue
        layer, kindname = VERTICAL[k]
        core = (sh[q] >= 0.05) & (popk[q] > 2000) & livable
        if popk[q][core].sum() < 2e5:
            continue
        me = core[ea] & core[eb]
        sub = csr_matrix((np.ones(int(me.sum())), (ea[me], eb[me])), shape=(NR, NR))
        nc, comp = connected_components(sub, directed=False)
        for c_ in np.unique(comp[core]):
            mm = core & (comp == c_)
            P = popk[q][mm].sum()
            if P < 1e5:
                continue
            nreal = int(np.clip(round(P / 2.5e6), 1, 6))
            idx_ = np.where(mm)[0]
            if nreal > 1:
                seeds_ = [int(idx_[np.argmax(popk[q][idx_])])]
                for _ in range(nreal - 1):
                    dd = np.min([R_km * np.arccos(np.clip(xyz[idx_] @ xyz[s_], -1, 1)) for s_ in seeds_], 0)
                    seeds_.append(int(idx_[np.argmax(dd)]))
                lab = np.argmax(xyz[idx_] @ xyz[seeds_].T, 1)
            else:
                seeds_ = [int(idx_[np.argmax(popk[q][idx_])])]
                lab = np.zeros(len(idx_), int)
            for z, s_ in enumerate(seeds_):
                rr = idx_[lab == z]
                if not len(rr):
                    continue
                Pz = popk[q][rr].sum()
                if Pz < 5e4:
                    continue
                gov = rng.choice({"haneinkhe": ["hereditary monarchy", "council of elders", "oracle court"],
                                  "gawipakh": ["council of elders", "roost assembly", "matriarchy"],
                                  "dohak": ["colony consensus by scent", "queen-mother and council"],
                                  "yappakhkhe": ["troop council", "elder of the high branches"]}[k])
                realms.append(dict(code=len(realms) + 1, people=peo[q]["name"], layer=layer, kind=kindname,
                                   government=str(gov), population=int(Pz), area_km2=int(area[rr].sum()),
                                   seat={"lat": round(float(lat[s_]), 2), "lon": round(float(lon[s_]), 2)},
                                   where=where(s_),
                                   beneath_or_above=sorted({polities[int(pid[r])]["label"] for r in rr if pid[r] >= 0})[:6]))
                realm_of[rr] = len(realms) - 1
    for x in realms:
        x["label"] = f"Realm {x['code']} ({x['people']} {x['kind']}, {x['where']})"
    log(f"{len(realms)} vertical realms")

    # ------------------------------------------------------------------ save
    held = pid >= 0
    tiers_n = {k: sum(1 for x in polities if x["tier"] == k) for k in TIERS}
    stats = {"polities": len(polities), **{f"{k}_polities": v for k, v in tiers_n.items()},
             "held_population_share": round(float(pop[held].sum() / pop.sum()), 3),
             "held_land_share": round(float(area[held].sum() / area[livable].sum()), 3),
             "zones": len(zones),
             "zone_population_share": round(float(pop[zone_of >= 0].sum() / pop.sum()), 3),
             "zone_land_share": round(float(area[zone_of >= 0].sum() / area[livable].sum()), 3),
             "stateless_population_share": round(float(pop[(~held) & (zone_of < 0)].sum() / pop.sum()), 3),
             "stateless_land_share": round(float(area[livable & (~held) & (zone_of < 0)].sum() / area[livable].sum()), 3),
             "vassals_and_tributaries": len(overlord), "leagues": n_league, "colonies": n_col,
             "fallen_empires": len(emp_out), "vertical_realms": len(realms),
             "largest": [[x["label"], x["population"], x["area_km2"]] for x in polities[:15]],
             "structures": {s: sum(1 for x in polities if x["structure"] == s) for s in sorted({x["structure"] for x in polities})},
             "governments": {s: sum(1 for x in polities if x["government"].split(" with ")[0] == s)
                             for s in sorted({x["government"].split(" with ")[0] for x in polities})}}
    cult_out = []
    for q, k in enumerate(CU.KEYS):
        m_ = cu == q
        Pq = float(pop[m_].sum())
        sts = {}
        for kk in set(pid[m_ & (pid >= 0)].tolist()):
            if pop[m_ & (pid == kk)].sum() > 0.1 * pop[pid == kk].sum():
                sts[polities[kk]["structure"]] = sts.get(polities[kk]["structure"], 0) + 1
        cult_out.append(dict(key=k, name=CU.CULTURES[k][0], politics=CU.CULTURES[k][1], population=int(Pq),
                             regions=int(m_.sum()),
                             in_states=round(float(pop[m_ & held].sum() / max(Pq, 1)), 3),
                             in_zones=round(float(pop[m_ & ~held & (zone_of >= 0)].sum() / max(Pq, 1)), 3),
                             stateless=round(float(pop[m_ & ~held & (zone_of < 0)].sum() / max(Pq, 1)), 3),
                             structures=dict(sorted(sts.items(), key=lambda kv: -kv[1]))))
    stats["cultures"] = {x["name"]: [x["population"], x["in_states"], x["in_zones"], x["stateless"]] for x in cult_out}
    # the non-human subgroups: where they live, their political form and what they hold
    sub_out = []
    for i_, k_ in enumerate(keys):
        if k_ not in SPP.SUBGROUPS:
            continue
        T_ = float(popk[i_].sum())
        groups = []
        for sgk, (sgname, form, sname, gov, _, _) in enumerate(SPP.SUBGROUPS[k_]):
            m_ = SGI[k_] == sgk
            w_ = popk[i_] * m_
            P_ = float(w_.sum())
            own = [kk for kk, x in enumerate(polities) if x.get("subgroup") == f"{sgname} ({peo[i_]['name']})"]
            groups.append(dict(name=sgname, form=form, structure=sname, government=gov, population=int(P_),
                               in_own_states=round(float(w_[np.isin(pid, own)].sum() / max(P_, 1)), 3),
                               in_other_states=round(float(w_[(pid >= 0) & ~np.isin(pid, own)].sum() / max(P_, 1)), 3),
                               in_zones=round(float(w_[(pid < 0) & (zone_of >= 0)].sum() / max(P_, 1)), 3),
                               states=[polities[kk]["code"] for kk in own]))
        sub_out.append(dict(key=k_, name=peo[i_]["name"], population=int(T_), subgroups=groups))
    sg_arr = np.full((len(keys), NR), -1, np.int8)        # subgroup per region, by people (-1: none)
    for i_, k_ in enumerate(keys):
        if k_ in SGI:
            sg_arr[i_] = SGI[k_]
    np.save(OUT / "subgroup.npy", sg_arr)
    (OUT / "subgroups.json").write_text(json.dumps(sub_out, ensure_ascii=False, indent=1))
    np.save(OUT / "culture.npy", cu.astype(np.int16))
    (OUT / "cultures.json").write_text(json.dumps(cult_out, ensure_ascii=False, indent=1))
    np.save(OUT / "polity.npy", pid)
    np.save(OUT / "realm.npy", realm_of)
    ext_arr = np.zeros((len(emp), NR), bool)
    for k, x in enumerate(emp):
        ext_arr[k] = x["ext"]
    np.save(OUT / "empires.npy", ext_arr)
    (OUT / "polities.json").write_text(json.dumps(polities, ensure_ascii=False, indent=1))
    (OUT / "empires.json").write_text(json.dumps(emp_out, ensure_ascii=False, indent=1))
    (OUT / "realms.json").write_text(json.dumps(realms, ensure_ascii=False, indent=1))
    (OUT / "zones.json").write_text(json.dumps(zones, ensure_ascii=False, indent=1))
    np.save(OUT / "zone.npy", zone_of)
    overl = {}
    for x in polities:
        for kk in ("vassal_of", "tributary_of", "colony_of", "protectorate_of"):
            if kk in x["relations"] and x["relations"][kk]:
                overl[x["code"]] = (kk.split("_")[0], x["relations"][kk])
    (OUT / "region_polities.json").write_text(json.dumps(
        {"polities": [f"{x['label']}: {x['government']}" + (f"; {overl[x['code']][0]} of Polity {overl[x['code']][1]}"
                                                            if x["code"] in overl else "") for x in polities],
         "realms": [x["label"] for x in realms], "empires": [x["label"] for x in emp_out],
         "zones": [f"{x['label']}: about {x['small_states']} small polities" for x in zones],
         "cultures": [f"{x['name']} ({x['politics']})" for x in cult_out],
         "regions": [[int(pid[r]), int(realm_of[r]), emp_of[r], int(zone_of[r]), int(cu[r])] for r in range(NR)]},
        ensure_ascii=False, separators=(",", ":")))
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1))
    log(json.dumps({k: v for k, v in stats.items() if k not in ("largest", "structures", "governments", "cultures")}))
    for x in cult_out:
        log(f"  {x['name']:32s} {x['population'] / 1e6:6.0f}M  states {x['in_states']:.0%} zones {x['in_zones']:.0%} "
            f"none {x['stateless']:.0%}  {x['structures']}")
    for x in zones:
        log(f"  {x['label']}: {x['population'] / 1e6:.1f}M, {x['area_km2'] / 1e6:.2f}M km2, ~{x['small_states']}")
    for row in stats["largest"]:
        log(f"  {row}")
    log(json.dumps(stats["structures"], ensure_ascii=False))
    log(json.dumps(stats["governments"], ensure_ascii=False))
    return stats
