"""Stage 9: people and settlements (docs/reports/stage-09.md).

The world holds ~2.5 billion people of several humanlike species, at technology
from foraging to early industry, with magic that lets cities grow larger than
their farming alone would allow.

1. **Carrying capacity** (people per km²) from the ways of life a place supports,
   the best of farming, herding and foraging, plus fishing:
   - rain-fed farming (warm season, moisture, soil, slope), wet rice on warm wet
     floodplains, irrigation along rivers in dry country;
   - herding on grass and shrub; foraging everywhere, rich on cold fish coasts;
   - **niche peoples**: species at home where humans struggle (high mountains,
     deep forest, desert, marsh, the cold, the magical biomes, reef and kelp
     coasts). Each niche is lived in over about half its extent, in patches.
   Mana raises everything (magic-tended fields, preserved food); drained and torn
   land lowers it. A broad regional factor makes some lands crowded cores and
   others thin frontiers.
2. **Population density**: capacity scaled so the world holds POP_TOTAL.
3. **Site score** for a town: the people within a day or two (40 km) and within a
   region (150 km), times the site: navigable rivers, confluences, river mouths,
   sheltered harbours, big lake shores, oases, mountain passes, mana wells and
   magical places; less on steep, frozen or very high ground.
4. **Placement**: local maxima of the score, best first, each keeping a distance
   that grows with its size; populations follow the score on a power law fitted so
   that ~CITY_TARGETS cities pass each threshold.  Each settlement records its
   setting, its hinterland's way of life and its biome.
"""
from __future__ import annotations

import heapq
import json
import math
import time

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from .. import noise, sphere
from ..planet import BUILD, load_planet

ST = BUILD / "stages"
OUT = ST / "s09"
N = 1024                              # working grid (~11.7 km cells)

POP_TOTAL = 2.5e9
# settlements at or above each size (people): the lore target from the planning talk
CITY_TARGETS = {1_000_000: 7, 100_000: 280}
MIN_POP = 20_000                      # smallest settlement kept (towns)
TOWN_TARGET = 1500                    # about this many at or above MIN_POP
TOP_POP = 5_000_000                   # the greatest city (rank 1)
SHADOW = 0.35                         # how much a big city lowers its neighbours' prospects

# soil fertility for farming (Stage 7 SOILS)
SOIL_FERT = np.array([0, .30, .40, .25, .45, 1.20, 1.00, 1.15, .80, .45, .85, 1.30, .05, .35, .20, .30], np.float32)
# biome groups (Stage 7 BIOMES)
GRASS = [4, 9, 10, 13, 14, 24, 27]
FOREST_DEEP = [5, 6, 8, 16, 17, 20, 25, 26, 28, 36]
DESERT = [11, 12, 13, 22, 29, 34, 35]
WETLAND = [18, 19, 32]
COLD = [2, 3, 5]
MAGICAL = [20, 21, 25, 26, 27, 28, 29, 30, 31, 32, 33, 35, 38]
REEF = [21, 38]
# harbour quality by coast type (Stage 4 COAST_TYPES)
HARBOUR = np.array([0, .9, .6, 1.0, .35, .8, 1.0, .75, .5, .5, .5, .55, .35, .1, .6], np.float32)

SETTING = ["Market town", "River port", "Confluence", "Seaport", "River-mouth port", "Lake port", "Oasis",
           "Pass town", "Mana well", "Highland town"]
LIVELIHOOD = ["Rain-fed farming", "Wet-rice farming", "Irrigated farming", "Herding", "Foraging", "Fishing",
              "Niche peoples"]


def _down(a, how="mean"):
    a = np.asarray(a)
    if a.shape[1] == N:
        return a
    k = a.shape[1] // N
    if how == "nearest":
        return a[:, ::k, ::k]
    r = a.reshape(6, N, k, N, k).astype(np.float32)
    return r.mean((2, 4)) if how == "mean" else r.max((2, 4))


def sm(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def run(n: int = 2048) -> dict:
    t0 = time.time()
    planet = load_planet()
    R = planet.radius_km
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    perm = noise.make_perm(planet.seed + 9)
    OUT.mkdir(parents=True, exist_ok=True)
    L = lambda st, nm: np.load(ST / st / f"{nm}.npy")

    cell_km = 2 * math.pi * R / (4 * N)
    area = np.broadcast_to(sphere.cube_cell_area(N, R)[None], (6, N, N)).astype(np.float32)
    xyz = sphere.cube_xyz(N).astype(np.float32)
    lat, lon = sphere.cube_latlon(N)
    pts = xyz.reshape(-1, 3)
    fb = lambda f, o, off: noise.fbm(pts, f, o, 2.0, 0.5, off, perm, False).reshape(6, N, N)

    ocean = _down(L("s06", "ocean"), "nearest").astype(bool)
    land = ~ocean
    elev = _down(L("s06", "elevation"))
    ice = _down(L("s05", "ice"), "nearest")
    T = _down(L("s05", "temperature"))
    P = _down(L("s05", "precip"))
    pet = _down(L("s06", "pet"))
    aet = _down(L("s06", "aet"))
    MI = np.where(land, P / np.maximum(pet, 50.0), 3.0)
    tw = _down(L("s07", "t_warm").astype(np.float32))
    dry = _down(L("s07", "dry_months").astype(np.float32))
    biome = _down(L("s07", "biome"), "nearest")
    soil = _down(L("s07", "soil"), "nearest")
    tree = _down(L("s07", "tree_cover").astype(np.float32))
    Q = _down(L("s06", "discharge_m3s"), "max")
    flood = _down(L("s06", "floodplain").astype(np.float32))
    wet = _down(L("s06", "wetland").astype(np.float32))
    lake_id = _down(L("s06", "lake_id"), "nearest")
    coast = _down(L("s04", "coast"), "nearest")
    mana = _down(L("s08", "mana").astype(np.float32)) / 255.0
    cond = _down(L("s08", "conditions"), "nearest")
    special = _down(L("s08", "special"), "nearest")
    frozen = (ice == 1) | (ice == 2)
    log("inputs")

    # ---- terrain: slope and relief from the 1024 grid
    def face_grad(e):
        gy, gx = np.gradient(e, cell_km * 1000)
        return np.hypot(gx, gy)
    slope = sphere.cube_filter(elev, face_grad, 2)
    relief = sphere.cube_filter(elev, lambda m: ndi.maximum_filter(m, 5) - ndi.minimum_filter(m, 5), 3)
    hi = np.maximum(elev, 0)

    # ---- 1. carrying capacity, people / km²
    biome_in = lambda codes: np.isin(biome, codes)
    fert = SOIL_FERT[np.clip(soil, 0, 15)]
    warm = sm(tw, 9, 17) * (1 - 0.6 * sm(-T, 0, 10))               # a growing season
    warm *= 1 - 0.3 * sm(T, 21, 27)                                 # heat, pests and fevers
    moist = sm(MI, 0.3, 0.85) * (1 - 0.35 * sm(MI, 2.2, 4.0)) * (1 - 0.25 * sm(dry, 7, 10))
    river = (Q > 150) & land
    near_river = sphere.cube_blur(river.astype(np.float32), 1.2) * 2.5
    irr = np.clip(np.maximum(flood * 1.0, np.minimum(near_river, 1)) * (1 - moist), 0, 1) * 0.95
    water = np.maximum(moist, irr)
    terr = np.exp(-slope / 0.12) * (1 - sm(hi, 2800, 4200))
    rice = 1 + 0.5 * sm(T, 17, 22) * sm(MI, 0.9, 1.4) * np.maximum(flood, sm(fert, 1.1, 1.3))
    # leached soils, pests and fevers: rainforest farming stays shifting and thin
    jungle = np.where(biome_in([16, 17, 20]), 0.4, 1.0)
    farm = 65 * warm * water * fert * terr * rice * jungle
    farm_irr = 65 * warm * irr * fert * terr * jungle                         # how much of it is irrigation
    herd = 5.0 * biome_in(GRASS + [3, 4, 11]) * (0.3 + 0.7 * sm(MI, 0.15, 0.5)) * (1 - frozen)
    forage = 0.25 * np.clip(aet / 800, 0, 1.5) + 0.05
    sea = ocean
    near_sea = sphere.cube_blur(sea.astype(np.float32), 1.5) > 0.08
    lake_big = (lake_id > 0)
    near_lake = sphere.cube_blur(lake_big.astype(np.float32), 1.0) > 0.1
    cold_coast = sm(-T, -12, -2) * sm(P, 900, 1600)                 # salmon coasts
    fish = land * (near_sea * (2.5 + 9 * cold_coast * biome_in([6, 8, 5])) + near_lake * 2.0 + river * 1.5)
    base = np.maximum.reduce([farm, herd, forage])
    # niche peoples: each niche lived in over about half its extent, in patches of ~500-1500 km
    niche = np.zeros_like(base)
    for j, (mask, dens) in enumerate([
            ((hi > 1400) & (relief > 600), 30.0),                    # mountain folk
            (biome_in(FOREST_DEEP) & (tree > 140), 22.0),            # deep-forest folk
            (biome_in(DESERT), 7.0),                                 # desert folk
            (biome_in(WETLAND) | (wet > 0.3), 30.0),                 # marsh folk
            (biome_in(COLD), 5.0),                                   # cold folk
            (biome_in(MAGICAL) | (special > 0), 20.0),                # folk of the strange lands
            (biome_in(REEF) | (near_sea & (coast == 10)), 30.0)]):   # reef and kelp folk
        patch = sm(fb(6.0, 4, 900.0 + 13 * j), -0.08, 0.12)
        niche = np.maximum(niche, mask * patch * dens)
    cap = (base + fish + niche) * land * ~frozen
    cap *= 1 + 0.35 * sm(mana, 0.3, 0.9)                             # magic tends fields and stores food
    cap *= np.select([cond == 1, cond == 2, cond == 3, cond == 4], [1.3, 0.8, 0.5, 0.35], 1.0)
    # regional fortunes: crowded old cores and thin frontiers (lognormal, ~1500 km)
    region = np.exp(0.45 * fb(4.0, 3, 950.0) / 0.35)
    cap *= region
    log(f"capacity: farming {float((farm * area * land).sum() / 1e9):.2f}, niche {float((niche * area * land).sum() / 1e9):.2f} (raw bn)")

    # ---- 2. density, normalised to the world total
    D = cap * POP_TOTAL / float((cap * area).sum())
    D = D.astype(np.float32)
    lw = np.argmax(np.stack([farm - farm_irr, farm_irr, herd, forage, fish, niche]) * land, 0)
    rice_m = (rice > 1.35) & (lw == 0)
    live = np.where(rice_m, 1, np.where(lw == 0, 0, lw + 1))       # -> LIVELIHOOD
    live[(lw == 1)] = 2

    # ---- 3. site score
    people = D * area
    H1 = sphere.cube_blur(people, 40 / cell_km) * (2 * math.pi * (40 / cell_km) ** 2)
    H2 = sphere.cube_blur(people, 150 / cell_km) * (2 * math.pi * (150 / cell_km) ** 2)
    # a port reaches inland and along the coast by sea: count its catchment as if it were all land
    lf = land.astype(np.float32)
    H1 /= np.maximum(sphere.cube_blur(lf, 40 / cell_km), 0.5)
    H2 /= np.maximum(sphere.cube_blur(lf, 150 / cell_km), 0.5)
    site = np.ones_like(D)
    setting = np.zeros(D.shape, np.uint8)

    def bonus(mask, val, code):
        nonlocal site
        better = mask & (val > site)
        setting[better] = code
        site = np.where(better, val, site)
    shore = land & (sphere.cube_blur(ocean.astype(np.float32), 0.8) > 0.05)
    open_frac = sphere.cube_blur(ocean.astype(np.float32), 50 / cell_km)
    shelter = 1 - sm(open_frac, 0.35, 0.65)                          # bays and sounds over open capes
    coast_t = ndi.maximum_filter(coast, size=(1, 3, 3))
    harb = HARBOUR[np.clip(coast_t, 0, 14)]
    nav = sm(np.log10(np.maximum(Q, 1)), 2.3, 4.3)                    # 200 .. 20,000 m³/s
    bonus(land & (Q > 200), 1.25 + 0.9 * nav, 1)
    bonus(shore, 1.55 + 0.75 * harb + 0.45 * shelter, 3)
    mouth = shore & (ndi.maximum_filter(Q, size=(1, 5, 5)) > 400)
    bonus(mouth, 1.7 + 1.0 * sm(np.log10(np.maximum(ndi.maximum_filter(Q, size=(1, 5, 5)), 1)), 2.6, 4.8), 4)
    lake_sz = np.zeros(int(lake_id.max()) + 1, np.float64)
    np.add.at(lake_sz, lake_id.ravel(), area.ravel())
    lake_sz[0] = 0
    big_lake_near = ndi.maximum_filter(np.where(lake_sz[lake_id] > 800, lake_id, 0), size=(1, 5, 5)) > 0
    bonus(land & big_lake_near, 1.45, 5)
    # confluences of the Stage 6 river lines
    rv = np.load(ST / "s06" / "rivers.npz")
    offs, er, qv, vv = rv["offs"], rv["end_rid"], rv["q"], rv["verts"]
    conf = np.zeros(D.shape, np.float32)
    ends = np.flatnonzero(er >= 0)
    e_idx = offs[ends + 1] - 1
    qt = qv[e_idx]
    ok = qt > 120
    if ok.any():
        exyz = sphere.latlon_to_xyz(vv[e_idx[ok], 1].astype(np.float64), vv[e_idx[ok], 0].astype(np.float64))
        f_, a_, b_ = sphere.xyz_to_face_ab(exyz)
        i_ = np.clip(((b_ + 1) / 2 * N).astype(int), 0, N - 1)
        j_ = np.clip(((a_ + 1) / 2 * N).astype(int), 0, N - 1)
        qm = ndi.maximum_filter(Q, size=(1, 3, 3))[f_, i_, j_]
        strength = np.minimum(qt[ok], np.maximum(qm - qt[ok], 0))
        np.maximum.at(conf, (f_, i_, j_), strength)
    conf = ndi.maximum_filter(conf, size=(1, 3, 3))
    bonus(land & (conf > 300), 1.35 + 0.8 * sm(np.log10(np.maximum(conf, 1)), 2.5, 4.0) + 0.35 * nav, 2)
    # oases (Stage 6 springs in the desert)
    oas = np.zeros(D.shape, np.float32)
    feats = json.loads((ST / "s06" / "features.json").read_text())
    oo = [f for f in feats if f["kind"] == "oasis"]
    if oo:
        oxyz = sphere.latlon_to_xyz(np.array([f["lat"] for f in oo]), np.array([f["lon"] for f in oo]))
        f_, a_, b_ = sphere.xyz_to_face_ab(oxyz)
        oas[f_, np.clip(((b_ + 1) / 2 * N).astype(int), 0, N - 1), np.clip(((a_ + 1) / 2 * N).astype(int), 0, N - 1)] = 1
        oas = ndi.maximum_filter(oas, size=(1, 3, 3))
    bonus(land & (oas > 0), 2.6, 6)
    # passes: saddles of the smoothed relief between high ground
    es = sphere.cube_blur(hi, 2.0)

    def saddle(m):
        gyy, gyx = np.gradient(np.gradient(m, axis=0))
        _, gxx = np.gradient(np.gradient(m, axis=1))
        return -(gyy * gxx - gyx * gyx)
    sad = sphere.cube_filter(es, saddle, 4)
    ring_hi = ndi.maximum_filter(es, size=(1, 9, 9)) - es
    passm = land & (sad > 0) & (es > 700) & (ring_hi > 500)
    bonus(passm, 1.35 + 0.5 * sm(ring_hi, 500, 2000), 7)
    # mana wells and magical places
    # mana wells: where mana gathers well above its surroundings (the pools and flows)
    well = mana - sphere.cube_blur(mana, 300 / cell_km)
    w0 = float(np.quantile(well[land], 0.985))
    bonus(land & (well > w0) & (mana > 0.55), 1.3 + 1.4 * sm(well, w0, w0 + 0.15), 8)
    bonus(land & (ndi.maximum_filter(special, size=(1, 5, 5)) > 0) & (mana > 0.35), 1.4, 8)
    setting[(setting == 0) & (hi > 1800)] = 9
    hazard = np.exp(-slope / 0.25) * (1 - 0.8 * sm(hi, 3500, 5000)) * (1 - frozen) * land
    # towns grow where trade and rule concentrate: dense lands urbanise more
    urban = 0.75 + 0.5 * sm(np.log10(np.maximum(H2 / (math.pi * 150 ** 2), 1e-3)), 0.3, 1.8)
    S = np.maximum(H1, 0) ** 0.28 * np.maximum(H2, 0) ** 0.2 * site * hazard * urban
    S *= np.exp(0.12 * fb(30.0, 2, 990.0))                          # local fortune
    S[~land | frozen] = 0
    log("site score")

    # ---- 4. placement
    lm = (S == ndi.maximum_filter(S, size=(1, 3, 3))) & (S > 0)
    cand = np.flatnonzero(lm.ravel())
    cs = S.ravel()[cand]
    order = np.argsort(-cs)
    cand, cs = cand[order], cs[order]
    cxyz = xyz.reshape(-1, 3)[cand]
    tree_c = cKDTree(cxyz)
    alive = np.ones(len(cand), bool)
    keep = []
    smax = cs[0]
    for k in range(len(cand)):
        if not alive[k]:
            continue
        keep.append(k)
        r_km = 30 + 260 * (cs[k] / smax) ** 1.1
        for j in tree_c.query_ball_point(cxyz[k], r_km / R):
            alive[j] = False
    keep = np.array(keep)
    ks = cs[keep]
    # populations: a rank-size curve through the targets (log-log between anchors), handed
    # out best site first.  A city's shadow: each one, as it is sized, lowers the score of
    # the sites around it that are still waiting (by up to ~35% next to it, fading out over
    # 220-1100 km with its size), so great cities don't come in clusters and their
    # neighbours stay market towns.  Then noise, so sizes vary from place to place.
    anchors = sorted(CITY_TARGETS.items(), key=lambda kv: kv[1])
    (p1, r1), (p2, r2) = anchors[0], anchors[1]
    q = math.log(p1 / p2) / math.log(r2 / r1)
    ar = np.array([1.0, 3.0, r1, r2, TOWN_TARGET], np.float64)
    ap = np.array([TOP_POP, p1 * (r1 / 3.0) ** q, p1, p2, MIN_POP], np.float64)
    curve = lambda r: float(np.exp(np.interp(math.log(r), np.log(ar), np.log(ap), right=math.log(MIN_POP) - 1)))
    kxyz = cxyz[keep]
    ktree = cKDTree(kxyz)
    adj = ks.astype(np.float64).copy()
    heap = [(-adj[i], i) for i in range(len(keep))]
    heapq.heapify(heap)
    pop = np.zeros(len(keep))
    done = np.zeros(len(keep), bool)
    rank = 0
    while heap:
        sc, i = heapq.heappop(heap)
        if done[i]:
            continue
        if -sc > adj[i] + 1e-9:                     # shadowed since it was queued
            heapq.heappush(heap, (-adj[i], i))
            continue
        rank += 1
        done[i] = True
        pop[i] = curve(rank)
        if pop[i] < 200_000:
            continue
        rad = 220 * (pop[i] / 2e5) ** 0.5            # km: 200k -> 220, 1M -> 490, 5M -> 1100
        js = np.array(ktree.query_ball_point(kxyz[i], rad / R), int)
        js = js[~done[js]]
        if len(js):
            d = np.linalg.norm(kxyz[js] - kxyz[i], axis=1) * R / rad
            adj[js] *= 1 - SHADOW * (1 - d)
    rngp = np.random.default_rng(planet.seed + 909)
    pop *= np.exp(rngp.normal(0, 0.2, len(pop)))
    b = q
    o = np.argsort(-pop)
    keep, pop = keep[o], pop[o]
    # every sizeable biome gets a share of the cities: the best site in a short biome trades
    # its population with the smallest city of a well-served one
    kb = biome.ravel()[cand[keep]]
    barea = np.bincount(biome[land].ravel(), minlength=64).astype(np.float64)
    share = barea / barea[2:].sum()
    share[:2] = 0                                                    # not on the ice
    for th, scale in ((1e5, 40), (MIN_POP, 120)):
        quota = np.where(share > 0.004, np.round(1 + scale * share ** 1.2 * 3), 0).astype(int)
        quota[2] = min(quota[2], 1)
        for code in np.argsort(-share):
            if quota[code] == 0:
                continue
            have = np.flatnonzero((kb == code) & (pop >= th))
            need = quota[code] - len(have)
            if need <= 0:
                continue
            pool = np.flatnonzero((kb == code) & (pop < th))[:need]   # already best-first
            for i in pool:
                cnt = np.bincount(kb[pop >= th], minlength=64)
                rich = np.flatnonzero((pop >= th) & (cnt[kb] > quota[kb] + 1))
                if not len(rich):
                    break
                j = rich[np.argmin(pop[rich])]
                pop[i], pop[j] = pop[j], pop[i]
    o = np.argsort(-pop)
    keep, pop = keep[o], pop[o]
    sel = pop >= MIN_POP
    keep, pop = keep[sel], pop[sel]
    log(f"{len(keep)} settlements (rank-size slope {b:.2f}); largest {pop[0]:,.0f}")

    flat = lambda x: x.ravel()[cand[keep]]
    la, lo = flat(lat), flat(lon)
    out = []
    for i in range(len(keep)):
        p = float(pop[i])
        tier = "Metropolis" if p >= 1e6 else "Great city" if p >= 5e5 else "City" if p >= 1e5 else "Town"
        out.append({"lat": round(float(la[i]), 4), "lon": round(float(lo[i]), 4), "pop": int(round(p, -3)),
                    "tier": tier, "setting": SETTING[int(flat(setting)[i])],
                    "livelihood": LIVELIHOOD[int(flat(live)[i])], "biome": int(flat(biome)[i]),
                    "elev_m": int(flat(hi)[i]), "density": round(float(flat(D)[i]), 1),
                    "hinterland": int(flat(H2)[i]), "mana": round(float(flat(mana)[i]), 2)})
    (OUT / "settlements.json").write_text(json.dumps(out))
    np.save(OUT / "density.npy", D.astype(np.float32))
    np.save(OUT / "livelihood.npy", np.where(land, live, 255).astype(np.uint8))

    # ---- stats
    tiers = {t: sum(1 for s in out if s["tier"] == t) for t in ("Metropolis", "Great city", "City", "Town")}
    urban_pop = sum(s["pop"] for s in out)
    by_live = {LIVELIHOOD[i]: round(float((people * (live == i)).sum() / POP_TOTAL), 3) for i in range(len(LIVELIHOOD))}
    stats = {"population": POP_TOTAL, "settlements": len(out), "tiers": tiers,
             "over_100k": sum(1 for s in out if s["pop"] >= 1e5),
             "largest": [s["pop"] for s in out[:10]], "in_settlements": round(urban_pop / POP_TOTAL, 3),
             "livelihood_share": by_live, "power_exponent": round(b, 3),
             "mean_density_land": round(POP_TOTAL / float((area * land).sum()), 1),
             "settings_100k": {k: sum(1 for s in out if s["pop"] >= 1e5 and s["setting"] == k) for k in SETTING}}
    (OUT / "stats.json").write_text(json.dumps(stats, indent=1))
    log(json.dumps({k: v for k, v in stats.items() if k != "settings_100k"}))
    return stats


if __name__ == "__main__":
    run()
