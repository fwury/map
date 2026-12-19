"""Stage 12: language families, indigenous layer (next-steps.md part 3, era-table.md).

Runs on the natural-regions graph of Stage 10 and the peoples of Stage 11, over the
~9,000 years that today's families come from.

1. **Speech communities.** Humans, and each people that keeps languages of its own, are
   simulated separately on the regions where they live. Khēhol peoples outside their own
   core, and the peoples who live hidden among others (Tsutkhē, Oruinkhē, Hartsapkhē,
   Wimkhē, Lomep, Aruseli), speak the human language of the region they live in.
   Non-Khēhol peoples always keep their own families; several of them are not vocal.
2. **Background mosaic.** Before the window every inhabited region already has languages:
   a dense Voronoi mosaic on the travel graph, densest where Earth's languages are
   (long growing seasons, rugged ground, rainforest), sparse on steppe, desert and tundra.
   The mosaic languages are grouped into small old families.
3. **Expansions.** A few dozen families spread with a way of life (farming from the
   farming hearths, herding from the steppes and savannas, seafaring from the
   archipelagos, early resettlement of emptied land), oldest first, so later ones re-sweep
   earlier ones. Each spreads over the graph from its homeland with a budget; crossing land
   that does not suit its way of life, or dense farmers, costs more. Larger non-human
   peoples get one expansion of their own.
4. **Branches.** Each family's area is split into branches and sub-branches by
   farthest-point sampling on its own part of the graph: older and larger families split
   more; land cut off by sea or high crests splits first.

Outputs (build/stages/s12): families.json, events.json, region_langs.json (per region,
the families spoken and their shares), dominant.npy, stats.json.
"""
from __future__ import annotations

import json
import math
import time

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree

from .. import sphere
from ..pins import load_pins
from ..planet import BUILD, load_planet
from .s11_peoples import (STEPPE, FSTEPPE, SAVANNA, COLDD, XERIC, HOTD, TUNDRA, TAIGA, POLARD, ICE, TRAINF, CANOPY,
                          CLOUD, MANGROVE, MARSH, SALT, GYPSUM, FOGD, SINGING, BASALT, FOREST, up)

ST = BUILD / "stages"
OUT = ST / "s12"
WINDOW = 9000                      # years: the age of the oldest families on today's map

# peoples who speak the language of the humans they live among
HOST = {"tsutkhe", "oruinkhe", "hartsapkhe", "wimkhe", "lomep", "aruseli"}
# how each people's languages are carried (vocal unless listed)
MODALITY = {
    "yappakhkhe": "throat clicks and four-handed sign", "mukpik": "quiet hoots, trills and clicks",
    "berepkhe": "sign, scent and touch", "hapkap": "croaks and clicks", "watsipik": "polyphonic song",
    "dohak": "scent and antenna touch", "talin": "crest colour and movement", "gawipakh": "ultrasonic calls",
    "senahip": "mind-coupling", "pumiin": "chest drumming", "gorder": "stamping through the ground, and hand signs",
    "hanegawi": "long calls, whistles and wood-knocking, with gesture close up", "jerin": "growls and rumbling calls",
}
# the one expansion of each larger non-human people: way of life
OWN_KIND = {"gulikhe": "farming", "berkapkhe": "farming", "nukhkhe": "foraging", "nahkhe": "seafaring",
            "hirkhe": "herding", "alakapkhe": "foraging", "lamhankhe": "foraging", "hunkhe": "herding",
            "hittup": "herding"}
KIND_WORD = {"farming": "farmers", "herding": "herders", "seafaring": "seafarers", "foraging": "resettlers"}


def _km(xyz, a, b, R):
    return R * np.arccos(np.clip((xyz[a] * xyz[b]).sum(-1), -1, 1))


def run(n: int = 2048) -> dict:
    t0 = time.time()
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    planet = load_planet()
    R_km = planet.radius_km
    rng = np.random.default_rng(planet.seed + 1201)
    pins = load_pins()
    OUT.mkdir(parents=True, exist_ok=True)
    regs = json.loads((ST / "s10" / "regions.json").read_text())
    edges = json.loads((ST / "s10" / "edges.json").read_text())
    NR = len(regs)
    col = lambda k: np.array([r[k] for r in regs], np.float64)
    lat, lon, area, pop = col("lat"), col("lon"), col("area_km2"), col("pop")
    t, p, e, emax = col("t_c"), col("precip_mm"), col("elev_m"), col("elev_max_m")
    rug = emax - e
    b = col("biome").astype(int)
    live = col("livelihood").astype(int)
    coast = col("coast") > 0
    ice = col("ice")
    lm = col("landmass").astype(int)
    lm_area = np.bincount(lm, weights=area)
    small_isl = lm_area[lm] < 60_000
    dens = pop / np.maximum(area, 1)
    xyz = sphere.latlon_to_xyz(lat, lon).reshape(-1, 3)
    kd = cKDTree(xyz)
    livable = (pop > 0) & (ice < 0.8)

    sh = np.load(ST / "s11" / "shares.npy").astype(np.float64)
    pres = np.load(ST / "s11" / "presence.npy").astype(np.float64)
    peo = json.loads((ST / "s11" / "peoples.json").read_text())
    popk = sh * pop
    log(f"{NR} regions, {len(peo)} peoples")

    ea = np.array([x["a"] for x in edges]); eb = np.array([x["b"] for x in edges])
    days = np.array([x["days"] for x in edges], np.float64)
    is_sea = np.array([x["kind"] == "sea" for x in edges])
    crest = np.array([x.get("crest_m", 0) or 0 for x in edges], np.float64)
    border = np.array([x.get("border_km", 0) or 0 for x in edges], np.float64)
    base_w = days * (1 + crest / 1500.0) * np.where(is_sea, 3.0, 1.0)

    def digraph(dom, node_cost, sea_mult=1.0):
        """Directed graph on the regions in dom: a->b costs base x node_cost[b]."""
        m = dom[ea] & dom[eb] & np.isfinite(base_w)
        w = base_w[m] * np.where(is_sea[m], sea_mult, 1.0)
        a, bb = ea[m], eb[m]
        rows = np.r_[a, bb]; cols = np.r_[bb, a]
        vals = np.r_[w * node_cost[bb], w * node_cost[a]]
        return csr_matrix((np.maximum(vals, 1e-6), (rows, cols)), shape=(NR, NR))

    # ------------------------------------------------------------------ speech communities
    # Khēhol peoples keep their own speech only in their core; elsewhere they speak the
    # humans' language of the region.
    rows = {pp.get("key", "humans"): i for i, pp in enumerate(peo)}
    spk_h = popk[0].copy()
    carriers = []
    for i, pp in enumerate(peo):
        if i == 0:
            continue
        key = pp["key"]
        if key in HOST:
            spk_h += popk[i]
            continue
        if pp["genus"] == "Khēhol":
            dom = ((sh[i] >= 0.06) | (pres[i - 1] > 0.5)) & (popk[i] > 200) & livable
        else:
            dom = (popk[i] > 300) & livable
        spk = np.where(dom, popk[i], 0.0)
        spk_h += popk[i] - spk                    # the rest speak the regional human language
        if spk.sum() < 1000:
            continue
        carriers.append(dict(key=key, name=pp["name"], genus=pp["genus"], spk=spk, dom=dom,
                             pop=float(spk.sum()), modality=MODALITY.get(key, "speech")))
    carriers.insert(0, dict(key="humans", name="Humans", genus="Khēhol", spk=spk_h, dom=livable & (spk_h > 0),
                            pop=float(spk_h.sum()), modality="speech"))
    log(f"{len(carriers)} speech communities; human-language speakers {spk_h.sum() / 1e9:.2f} billion")

    # diversity of the background: Earth's language density follows long growing seasons,
    # rugged ground and rainforest, and is low on open grassland, desert and in the cold
    wet_warm = up(t, 12, 24) * up(p, 900, 2200)
    div = (0.35 + 1.4 * up(rug, 200, 1600) + 1.3 * wet_warm + 0.6 * small_isl)
    div *= np.where(np.isin(b, [STEPPE, FSTEPPE, SAVANNA, COLDD, XERIC, HOTD, SALT, GYPSUM, FOGD, SINGING,
                                TUNDRA, POLARD, TAIGA]), 0.35, 1.0)

    def farthest(sub_nodes, G, k, first):
        """k centres by farthest-point sampling on G restricted to sub_nodes (disconnected
        pieces are picked first, since they are infinitely far)."""
        cents = [first]
        d = dijkstra(G, indices=first)
        for _ in range(k - 1):
            dd = np.where(sub_nodes, d, -1)
            nxt = int(np.argmax(dd))
            if dd[nxt] <= 0:
                break
            cents.append(nxt)
            d = np.minimum(d, dijkstra(G, indices=nxt))
        while True:                      # every piece gets a centre
            dd = np.where(sub_nodes, d, -1)
            nxt = int(np.argmax(dd))
            if not np.isinf(dd[nxt]):
                break
            cents.append(nxt)
            d = np.minimum(d, dijkstra(G, indices=nxt))
        return cents

    def voronoi(G, cents):
        _, _, src = dijkstra(G, indices=cents, min_only=True, return_predecessors=True)
        return src

    # ------------------------------------------------------------------ expansions (events)
    def pick(score, n, sep_km, mask):
        order = np.argsort(-np.where(mask, score, -np.inf))
        out = []
        for r in order:
            if not mask[r] or not np.isfinite(score[r]) or score[r] <= 0:
                break
            if all(_km(xyz, r, q, R_km) > sep_km for q in out):
                out.append(int(r))
            if len(out) >= n:
                break
        return out

    def nb_mean(v, rad_km):
        idx = kd.query_ball_point(xyz, 2 * math.sin(rad_km / R_km / 2))
        w = area
        return np.array([(v[i] * w[i]).sum() / max(w[i].sum(), 1) for i in idx])

    farm = np.isin(live, [0, 1, 2]).astype(float)
    herd = (live == 3).astype(float)
    events = []
    # farming hearths: the best, densest farmland
    sc = nb_mean(farm * np.log10(dens + 1), 350)
    for r in pick(sc, 13, 2200, livable & (farm > 0) & (lm_area[lm] > 5e4)):
        events.append(dict(carrier="humans", kind="farming", home=r))
    # herding: the middle of the large herding lands
    sc = nb_mean(herd, 600) * (herd > 0)
    for r in pick(sc, 9, 2000, livable & (herd > 0) & (lm_area[lm] > 1e6)):
        events.append(dict(carrier="humans", kind="herding", home=r))
    # seafaring: warm archipelagos
    sc = (small_isl & coast).astype(float) * up(t, 10, 22) * nb_mean(small_isl.astype(float), 500)
    for r in pick(sc, 6, 2500, livable):
        events.append(dict(carrier="humans", kind="seafaring", home=r))
    # resettlement of thinly held land after the long recovery
    sc = rng.random(NR) * area * (dens < 15)
    for r in pick(sc, 6, 2500, livable & (dens < 15) & (dens > 0.3)):
        events.append(dict(carrier="humans", kind="foraging", home=r))
    for ev in events:
        k = ev["kind"]
        ev["start"] = int({"farming": rng.uniform(3000, 8800), "herding": rng.uniform(1500, 6500),
                           "seafaring": rng.uniform(2500, 7000), "foraging": rng.uniform(7600, 9000)}[k] // 50 * 50)
        ev["budget"] = float(np.exp(rng.normal(math.log({"farming": 620, "herding": 600, "seafaring": 380,
                                                          "foraging": 260}[k]), 0.6)))
        ev["budget"] *= float(np.clip(ev["budget"] / {"farming": 620, "herding": 600, "seafaring": 380,
                                                       "foraging": 260}[k], 0.45, 1.6)) / (ev["budget"] / {
            "farming": 620, "herding": 600, "seafaring": 380, "foraging": 260}[k])          # no runaway
    # pinned expansions
    for nm, h in (pins["languages"]["homelands"] or {}).items():
        r = int(np.argmin(np.where(livable, -(xyz @ sphere.latlon_to_xyz(h["lat"], h["lon"])), np.inf)))
        events.append(dict(carrier=h.get("carrier", "humans"), kind=h.get("kind", "farming"), home=r,
                           start=int(h.get("start", 5000)), budget=float(h.get("budget", 450)), pinned=nm))
    for c in carriers[1:]:
        if c["key"] in OWN_KIND and c["pop"] >= 15e6:
            r = int(np.argmax(c["spk"]))
            events.append(dict(carrier=c["key"], kind=OWN_KIND[c["key"]], home=r,
                               start=int(rng.uniform(3500, 7000) // 50 * 50), budget=500.0))
    events.sort(key=lambda ev: -ev["start"])
    for i, ev in enumerate(events):
        ev["id"] = i
    log(f"{len(events)} expansions")

    # ------------------------------------------------------------------ simulate each community
    fams = []          # one record per family: carrier, kind, home, start, ...
    langs = []         # per carrier: (fam per region, branch per region, sub per region)
    for ci, c in enumerate(carriers):
        dom = c["dom"]
        # paths may cross land the community does not hold (at a cost), so scattered
        # pieces of one people still join up
        off = np.where(dom, 1.0, 3.0)
        G0 = digraph(livable, off)
        nreg = int(dom.sum())
        human = c["key"] == "humans"
        if human:
            n_lang, n_fam = 3500, 900
        else:
            n_fam = 1 + int(math.log2(max(c["pop"] / 2e6, 1)))
            n_lang = n_fam * 3
        n_lang = min(n_lang, nreg)
        n_fam = min(n_fam, n_lang)
        pw = np.where(dom, area * div, 0)
        seeds = list(rng.choice(NR, size=n_lang, replace=False, p=pw / pw.sum()))
        # every separate piece of land gets a language of its own
        ncomp, comp = connected_components(G0, directed=False)
        have = set(comp[seeds])
        big = {cc for cc in np.unique(comp[dom]) if c["spk"][(comp == cc) & dom].sum() >= (0 if human else 0.05 * c["pop"])}
        for cc in np.unique(comp[dom]):
            if cc not in have and cc in big:
                mem = np.where((comp == cc) & dom)[0]
                seeds.append(int(mem[np.argmax(c["spk"][mem])]))
        lang_src = voronoi(G0, seeds)
        fcent = list(rng.choice(seeds, size=n_fam, replace=False))
        have = set(comp[fcent])
        for s in seeds:
            if comp[s] not in have:
                fcent.append(s); have.add(comp[s])
        fam_src = voronoi(G0, fcent)
        fam_of_seed = {s: fam_src[s] for s in seeds}
        fid = {}
        fam = np.full(NR, -1)
        for s in seeds:
            f = fam_of_seed[s]
            if f not in fid:
                fid[f] = len(fams)
                fams.append(dict(carrier=c["key"], kind="background", home=int(f), start=None, event=None))
        ok = dom & (lang_src >= 0)
        if not human:            # a stray piece with no family: join the nearest family
            stray = dom & (lang_src < 0)
            if stray.any():
                hv = np.where(ok)[0]
                _, j = cKDTree(xyz[hv]).query(xyz[stray])
                lang_src = lang_src.copy(); lang_src[stray] = lang_src[hv[j]]
                ok = dom & (lang_src >= 0)
        fam[ok] = [fid[fam_of_seed[s]] for s in lang_src[ok]]
        lang = np.where(ok, lang_src, -1)              # background language (seed) per region
        kind_now = np.zeros(NR, int)                    # 0 background, 1 farming, 2 herding, 3 sea, 4 forage
        KI = {"farming": 1, "herding": 2, "seafaring": 3, "foraging": 4}
        for ev in [ev for ev in events if ev["carrier"] == c["key"]]:
            k = ev["kind"]
            if not dom[ev["home"]]:
                continue
            ld = up(np.log10(dens + 1), 0.3, 2.2)
            if k == "farming":
                hab = np.where(farm > 0, 1.0, np.where(live == 5, 2.0, np.where(herd > 0, 4.0, 3.0))) * np.where(t < 0, 4, 1)
                res = 1 + 1.5 * ld + np.where(kind_now == 1, 1.5 + 3 * ld, 0) + np.where(kind_now == 2, 0.8, 0)
                sea_m = 1.0
            elif k == "herding":
                forest = np.isin(b, FOREST)
                hab = np.where(herd > 0, 1.0, np.where(farm > 0, 2.5 + 3 * up(dens, 20, 100), 2.0)) * np.where(forest, 4, 1)
                res = 1 + 0.8 * ld + np.where(kind_now == 2, 1.5, 0) + np.where(kind_now == 1, 1 + 2 * ld, 0)
                sea_m = 2.0
            elif k == "seafaring":
                # islands and thinly held shores; a continent's coast is someone's farmland
                hab = np.where(small_isl, 1.0, np.where(coast & (dens < 2), 4.0, 25.0))
                res = 1 + 1.2 * ld + np.where(kind_now > 0, 1.5, 0)
                sea_m = 0.3
            else:
                hab = np.full(NR, 1.2)
                res = 1 + 0.6 * ld + np.where(kind_now > 0, 2.0, 0)
                sea_m = 0.8
            if not human:                        # a people's own range suits it by definition
                hab = np.minimum(hab, 2.0)
            G = digraph(livable, hab * res * off, sea_m)
            d = dijkstra(G, indices=ev["home"], limit=ev["budget"])
            conv = dom & (d <= ev["budget"])
            if conv.sum() < 2:
                continue
            fi = len(fams)
            fams.append(dict(carrier=c["key"], kind=k, home=int(ev["home"]), start=ev["start"], event=ev["id"]))
            ev["family"] = fi
            ev["regions_reached"] = int(conv.sum())
            fam[conv] = fi
            lang[conv] = -1
            kind_now[conv] = KI[k]
        langs.append(dict(fam=fam, lang=lang))
        log(f"{c['name']:12s} {nreg:6d} regions, {len(seeds):5d} background languages; "
            f"families now {len(np.unique(fam[fam >= 0]))}")

    # where a homeland lies, in words: "northeast Ēkudō", "an island"
    CONT = {"Vēsadō": (24.3, -100.5), "Ēkudō": (-35.2, 134.9), "Selidō": (-39.7, -123.8), "Nuzudō": (19.4, 20.8)}
    # a continent is the part of its landmass nearest its centre point (two pairs of
    # continents are joined by land)
    cxyz = np.array([sphere.latlon_to_xyz(la_, lo_) for la_, lo_ in CONT.values()]).reshape(-1, 3)
    cnames = list(CONT)
    c_lm = [int(lm[int(np.argmax(xyz @ v))]) for v in cxyz]
    near = np.argmax(xyz @ cxyz.T, 1)
    cont_of = np.full(NR, -1)
    for j in range(len(cnames)):
        cands = [q for q in range(len(cnames)) if c_lm[q] == c_lm[j]]
        mm = lm == c_lm[j]
        best = np.array(cands)[np.argmax(xyz[mm] @ cxyz[cands].T, 1)]
        cont_of[np.where(mm)[0][best == j]] = j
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
        d = ns + ew if ns or ew else "central"
        return f"{d} {cnames[j]}"

    # ------------------------------------------------------------------ speakers and branches
    NF = len(fams)
    spk_f = np.zeros(NF)
    for c, L in zip(carriers, langs):
        f = L["fam"]
        m = f >= 0
        np.add.at(spk_f, f[m], c["spk"][m])
    alive = np.where(spk_f > 0)[0]
    order = alive[np.argsort(-spk_f[alive])]
    num = {int(f): i + 1 for i, f in enumerate(order)}            # Family 1 = most speakers

    branch_of = [np.full(NR, -1) for _ in carriers]
    sub_of = [np.full(NR, -1) for _ in carriers]
    cidx = {c["key"]: i for i, c in enumerate(carriers)}
    fam_out = []
    for f in order:
        F = fams[f]
        ci = cidx[F["carrier"]]
        c = carriers[ci]
        L = langs[ci]
        mem = (L["fam"] == f)
        G = digraph(mem, np.ones(NR))
        age = WINDOW if F["start"] is None else F["start"]
        a_f = float(area[mem].sum())
        k = int(np.clip(round(age / 1800 * (a_f / 4e5) ** 0.35), 1, 12))
        first = int(np.where(mem)[0][np.argmax(c["spk"][mem])])
        cents = farthest(mem, G, k, first)
        src = voronoi(G, cents)
        bspk = {s: float(c["spk"][mem & (src == s)].sum()) for s in cents}
        border_ = sorted(cents, key=lambda s: -bspk[s])
        bnum = {s: i + 1 for i, s in enumerate(border_)}
        branch_of[ci][mem] = [bnum[s] for s in src[mem]]
        branches = []
        for s in border_:
            bm = mem & (src == s)
            if not bm.any():
                continue
            a_b = float(area[bm].sum())
            ks = int(np.clip(round(age / 3000 * (a_b / 1.5e5) ** 0.35), 1, 6)) if spk_f[f] >= 5e5 else 1
            subs = []
            if ks > 1:
                Gb = digraph(bm, np.ones(NR))
                fb = int(np.where(bm)[0][np.argmax(c["spk"][bm])])
                sc_ = farthest(bm, Gb, ks, fb)
                ss = voronoi(Gb, sc_)
                sspk = {q: float(c["spk"][bm & (ss == q)].sum()) for q in sc_}
                sord = sorted(sc_, key=lambda q: -sspk[q])
                snum = {q: i + 1 for i, q in enumerate(sord)}
                sub_of[ci][bm] = [snum[q] for q in ss[bm]]
                for q in sord:
                    sm = bm & (ss == q)
                    subs.append(dict(code=f"{num[f]}.{bnum[s]}.{snum[q]}", speakers=int(sspk[q]),
                                     lat=round(float(lat[q]), 2), lon=round(float(lon[q]), 2),
                                     regions=int(sm.sum())))
            else:
                sub_of[ci][bm] = 1
            branches.append(dict(code=f"{num[f]}.{bnum[s]}", speakers=int(bspk[s]),
                                 lat=round(float(lat[s]), 2), lon=round(float(lon[s]), 2),
                                 regions=int(bm.sum()), area_km2=int(a_b), subs=subs))
        # background: how many of its old languages survive
        n_old = len(np.unique(L["lang"][mem & (L["lang"] >= 0)])) if F["kind"] == "background" else None
        h = F["home"]
        # descriptive placeholder label
        bm_ = mem
        if F["kind"] == "farming":
            lv = np.bincount(live[bm_], weights=c["spk"][bm_], minlength=7)
            word = {0: "grain farmers", 1: "wet-rice farmers", 2: "river-valley farmers"}[int(np.argmax(lv[:3]))]
        elif F["kind"] == "herding":
            bb = b[bm_]
            sav = np.isin(bb, [SAVANNA]).mean(); stp = np.isin(bb, [STEPPE, FSTEPPE, COLDD]).mean()
            word = "savanna herders" if sav > stp else ("steppe herders" if stp > 0.2 else "desert herders")
        elif F["kind"] == "seafaring":
            word = "seafarers"
        elif F["kind"] == "foraging":
            word = "resettlers" if F["carrier"] == "humans" else "range"
        else:
            m_rug = float(np.average(rug[bm_], weights=c["spk"][bm_] + 1))
            m_ww = float(np.average(wet_warm[bm_], weights=c["spk"][bm_] + 1))
            isl = float(np.average(small_isl[bm_], weights=c["spk"][bm_] + 1))
            dry = float(np.average(np.isin(b[bm_], [HOTD, COLDD, XERIC, SALT, GYPSUM, FOGD, SINGING, BASALT]),
                                   weights=c["spk"][bm_] + 1))
            cold = float(np.average(np.isin(b[bm_], [TUNDRA, TAIGA, POLARD, ICE]), weights=c["spk"][bm_] + 1))
            word = ("island" if isl > 0.5 else "highland" if m_rug > 900 else "rainforest" if m_ww > 0.5 else
                    "desert" if dry > 0.4 else "northern" if cold > 0.4 else "lowland")
            word += " isolate" if (n_old == 1 and len(branches) == 1) else " relics"
        if c["key"] != "humans":
            word = f"{c['name']}, {'main' if F['kind'] != 'background' else word.split()[0]}"
        else:
            wh = where(F["home"])
            word = word if (wh.endswith("island") and word.startswith("island")) else f"{wh} {word}"
        sp = int(spk_f[f])
        size = "large" if sp >= 75e6 else ("medium" if sp >= 3e6 else "small")
        la, lo = float(lat[h]), float(lon[h])
        fid_ = f"langfam-{abs(la) * 10:03.0f}{'n' if la >= 0 else 's'}-{abs(lo) * 10:04.0f}{'e' if lo >= 0 else 'w'}"
        fam_out.append(dict(id=fid_, code=num[f], label=f"Family {num[f]} ({word})", carrier=c["key"],
                            carrier_name=c["name"], modality=c["modality"], kind=F["kind"], size=size,
                            speakers=sp, regions=int(mem.sum()), area_km2=int(a_f),
                            homeland={"lat": round(la, 2), "lon": round(lo, 2)},
                            start_years_ago=F["start"], age_years=age, event=F["event"],
                            old_languages=n_old, isolate=bool(F["kind"] == "background" and n_old == 1
                                                              and len(branches) == 1),
                            branches=branches, _f=int(f)))
    # the families of other peoples: "Hapkap", or "Hunkhē 1, 2, ..." by speakers
    for ck in {fo["carrier"] for fo in fam_out if fo["carrier"] != "humans"}:
        mine = [fo for fo in fam_out if fo["carrier"] == ck]
        for j, fo in enumerate(mine):
            nm = fo["carrier_name"]
            tag = nm if len(mine) == 1 else f"{nm} {j + 1}"
            fo["label"] = f"Family {fo['code']} ({tag}{', main' if fo['kind'] != 'background' and len(mine) > 1 else ''})"
    # unique ids (two families from one homeland region)
    seen = {}
    for fo in fam_out:
        if fo["id"] in seen:
            seen[fo["id"]] += 1
            fo["id"] += f"-{seen[fo['id']]}"
        else:
            seen[fo["id"]] = 1
    log(f"{len(fam_out)} living families")

    # ------------------------------------------------------------------ per region
    fidx = {fo["_f"]: i for i, fo in enumerate(fam_out)}
    reg_l = [[] for _ in range(NR)]
    for ci, (c, L) in enumerate(zip(carriers, langs)):
        idx = np.where((L["fam"] >= 0) & (c["spk"] > 0))[0]
        for r in idx:
            reg_l[r].append((fidx[int(L["fam"][r])], int(branch_of[ci][r]), int(sub_of[ci][r]), float(c["spk"][r])))
    dominant = np.full(NR, -1, np.int32)
    dom_branch = np.full(NR, -1, np.int32)
    out_r = []
    n_multi = 0
    for r in range(NR):
        ent = reg_l[r]
        if not ent:
            out_r.append([]); continue
        tot = sum(x[3] for x in ent)
        agg = {}
        for fi, bi, si, s in ent:
            key = (fi, bi, si)
            agg[key] = agg.get(key, 0) + s
        top = sorted(agg.items(), key=lambda kv: -kv[1])
        fam_tot = {}
        for (fi, bi, si), s in top:
            fam_tot[fi] = fam_tot.get(fi, 0) + s
        best = max(fam_tot, key=fam_tot.get)
        dominant[r] = best
        dom_branch[r] = next(bi for (fi, bi, si), s in top if fi == best)
        fs = sorted(fam_tot.values(), reverse=True)
        if len(fs) > 1 and fs[1] >= 0.15 * tot:
            n_multi += 1
        out_r.append([[fi, f"{fam_out[fi]['code']}.{bi}.{si}", round(s / tot * 100, 1)]
                      for (fi, bi, si), s in top[:4] if s / tot >= 0.01])

    # neighbours, by shared border between regions of different main family
    nb = {}
    m = (dominant[ea] >= 0) & (dominant[eb] >= 0) & (dominant[ea] != dominant[eb]) & ~is_sea
    for a_, b_, w_ in zip(dominant[ea][m], dominant[eb][m], border[m]):
        nb.setdefault(int(a_), {}); nb.setdefault(int(b_), {})
        nb[int(a_)][int(b_)] = nb[int(a_)].get(int(b_), 0) + w_
        nb[int(b_)][int(a_)] = nb[int(b_)].get(int(a_), 0) + w_
    for i, fo in enumerate(fam_out):
        tot_b = sum(nb.get(i, {}).values())
        ns = sorted(nb.get(i, {}).items(), key=lambda kv: -kv[1])
        fo["neighbours"] = [[fam_out[j]["id"], round(w / max(tot_b, 1), 3)] for j, w in ns[:6]]
        fo["enclave_in"] = fam_out[ns[0][0]]["id"] if ns and ns[0][1] >= 0.8 * tot_b and fo["size"] == "small" else None
        fo["main_in_regions"] = int((dominant == i).sum())
        # speakers by species (the human language counts everyone who speaks it)
        fo.pop("_f")
    by_sp = {}
    for ci, (c, L) in enumerate(zip(carriers, langs)):
        pass
    # speakers of the human families by people: share of each people in its regions
    hum_rows = {pp.get("key", "humans"): i for i, pp in enumerate(peo)}
    hL = langs[0]["fam"]
    for i, pp in enumerate(peo):
        key = pp.get("key", "humans")
        own = next((c for c in carriers[1:] if c["key"] == key), None)
        part = popk[i] - (own["spk"] if own is not None else 0)
        mm = (hL >= 0) & (part > 0)
        sums = np.bincount(hL[mm], weights=part[mm], minlength=NF)
        for f in np.where(sums > 1000)[0]:
            if int(f) in fidx:
                by_sp.setdefault(fidx[int(f)], {})[pp["name"]] = int(sums[f])
    for ci, c in enumerate(carriers[1:], start=1):
        L = langs[ci]["fam"]
        mm = L >= 0
        sums = np.bincount(L[mm], weights=c["spk"][mm], minlength=NF)
        for f in np.where(sums > 0)[0]:
            if int(f) in fidx:
                by_sp.setdefault(fidx[int(f)], {})[c["name"]] = int(sums[f])
    for i, fo in enumerate(fam_out):
        fo["speakers_by_people"] = dict(sorted(by_sp.get(i, {}).items(), key=lambda kv: -kv[1]))

    # events: what became of each
    ev_out = []
    for ev in events:
        f = ev.get("family")
        fo = fam_out[fidx[f]] if f is not None and f in fidx else None
        ev_out.append(dict(id=ev["id"], carrier=ev["carrier"], kind=ev["kind"], start_years_ago=ev["start"],
                           lat=round(float(lat[ev["home"]]), 2), lon=round(float(lon[ev["home"]]), 2),
                           budget_days=round(ev["budget"], 1), regions_reached=ev.get("regions_reached", 0),
                           family=fo["id"] if fo else None, label=fo["label"] if fo else None,
                           speakers_today=fo["speakers"] if fo else 0, pinned=ev.get("pinned")))

    # ------------------------------------------------------------------ save
    sizes = {s: sum(1 for fo in fam_out if fo["size"] == s) for s in ("large", "medium", "small")}
    stats = {"families": len(fam_out), **{f"{k}_families": v for k, v in sizes.items()},
             "isolates": sum(1 for fo in fam_out if fo["isolate"]),
             "non_vocal_families": sum(1 for fo in fam_out if fo["modality"] not in ("speech",)),
             "expansions": len(events), "expansions_surviving": sum(1 for x in ev_out if x["family"]),
             "multilingual_regions": n_multi,
             "speakers_in_largest_10": round(sum(fo["speakers"] for fo in fam_out[:10]) / max(sum(spk_f), 1), 3),
             "largest": [[fo["label"], fo["speakers"]] for fo in fam_out[:12]]}
    np.save(OUT / "dominant.npy", dominant)
    np.save(OUT / "dominant_branch.npy", dom_branch)
    (OUT / "families.json").write_text(json.dumps(fam_out, ensure_ascii=False, indent=1))
    (OUT / "events.json").write_text(json.dumps(ev_out, ensure_ascii=False, indent=1))
    (OUT / "region_langs.json").write_text(json.dumps(
        {"families": [fo["label"] for fo in fam_out], "ids": [fo["id"] for fo in fam_out], "regions": out_r},
        ensure_ascii=False, separators=(",", ":")))
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1))
    log(json.dumps({k: v for k, v in stats.items() if k != "largest"}))
    return stats
