"""Stage 10: groundwork for the human geography (planning/next-steps.md, part 0).

Built once and used by every later phase (settlements, peoples, languages,
religions, polities, routes):

1. **Travel cost**: days per kilometre through every cell, for travel on foot,
   riding or with pack animals, by riverboat and by ship. Slope, ruggedness, height,
   cold, land cover, the magical places, and water: dry country is crossable only
   near water (rivers, lakes, oases, springs, wetlands).
2. **Travel time to a settlement** (days on foot): the gaps the settlement phase
   has to fill.
3. **Natural regions**: the land cut into ~40,000 regions of ~6,500 km². Seeds are
   spread evenly, then grown over the travel cost with extra cost for crossing big
   rivers, climbing over crests and leaving a biome group, so region edges fall on
   rivers, ridges and biome edges. Each region records its terrain, climate, people
   and goods; each pair of touching regions an edge (land: shared border, travel
   time, river and crest between; sea: crossing time between coastal regions).
4. **Resources**: notable deposits (metals, salt, obsidian, gems, coal, mana
   crystal) from the tectonic, volcanic, hydrological and magical layers; and the
   goods of each region's land.
"""
from __future__ import annotations

import heapq
import json
import math
import time

import numpy as np
from numba import njit
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from .. import noise, sphere
from ..erosion import DI, DJ, padded_index
from ..pins import load_pins
from ..planet import BUILD, load_planet
from .s09_settlements import _down, sm, N

ST = BUILD / "stages"
OUT = ST / "s10"

TARGET_REGIONS = 40_000
DAY_KM_FOOT = 30.0                  # a day's walk on flat open ground
# land-cover factor on foot (Stage 7 biome codes)
COVER = {1: 4.0, 2: 1.8, 3: 1.5, 4: 1.3, 5: 1.4, 6: 1.5, 7: 1.3, 8: 1.8, 9: 1.15, 10: 1.0, 11: 1.15,
         12: 1.5, 13: 1.3, 14: 1.05, 15: 1.4, 16: 2.2, 17: 2.0, 18: 3.0, 19: 2.5, 20: 2.6, 21: 2.0,
         22: 1.1, 23: 1.3, 24: 1.1, 25: 1.6, 26: 1.6, 27: 1.2, 28: 1.4, 29: 2.6, 30: 5.0, 31: 2.5,
         32: 3.0, 33: 2.2, 34: 1.4, 35: 1.4, 36: 1.6, 37: 1.2, 38: 1.5}
# riding or with pack animals: how much faster than on foot (open country is fast)
RIDE = {10: 2.6, 11: 2.2, 12: 1.8, 13: 1.8, 14: 2.3, 24: 2.2, 3: 1.6, 22: 2.2, 4: 1.5, 9: 1.6,
        2: 1.4, 27: 1.8, 35: 1.6, 34: 1.6, 29: 1.2}
# the magical places: extra cost on foot (Stage 8 special codes); hostile or strange ground
SPECIAL_COST = {8: 4.0, 28: 2.0, 30: 1.6, 40: 2.5, 53: 2.0, 54: 3.0, 55: 2.5, 7: 2.0, 11: 1.8,
                9: 2.0, 1: 1.3, 70: 1.6, 61: 1.6, 63: 1.8, 64: 2.0, 31: 2.0, 66: 1.6, 67: 1.6}
# biome groups for region borders (crossing between groups costs a little extra)
BGROUP = np.zeros(64, np.int8)
for g, codes in enumerate([[1, 2], [3, 4], [5, 6, 8], [7, 25, 27, 28, 37], [9, 36], [10, 24, 14],
                           [11, 12, 13, 22, 29, 34, 35], [15, 16, 17, 20, 26], [18, 19, 32], [23],
                           [21, 38], [30, 31, 33]]):
    BGROUP[codes] = g + 1

RESOURCES = ["Copper", "Gold", "Tin", "Iron", "Silver and lead", "Salt", "Obsidian", "Gems", "Coal",
             "Mana crystal"]
RES_COUNT = {"Copper": 70, "Gold": 55, "Tin": 22, "Iron": 80, "Silver and lead": 40, "Salt": 55,
             "Obsidian": 30, "Gems": 30, "Coal": 35, "Mana crystal": 40}
RES_COLORS = {"Copper": (214, 110, 50), "Gold": (240, 200, 40), "Tin": (170, 180, 190), "Iron": (140, 60, 50),
              "Silver and lead": (210, 214, 230), "Salt": (250, 250, 250), "Obsidian": (40, 30, 50),
              "Gems": (60, 200, 170), "Coal": (20, 20, 20), "Mana crystal": (190, 110, 250)}
# goods of the land, by biome (a region's goods come from its main biomes and coast)
GOODS = {"Timber": [5, 6, 7, 8, 36], "Furs": [3, 5, 6], "Fine woods": [16, 17, 15, 20, 25, 26],
         "Spices": [16, 15, 36, 17], "Incense and resins": [13, 34, 9], "Dyes": [15, 14, 16, 36],
         "Ivory": [14, 15], "Horses": [10, 24, 11], "Wool": [10, 4, 11, 9, 37], "Silk": [36, 7],
         "Wine and oil": [9], "Grain": [7, 10, 24, 9, 36], "Rice": [18, 19, 36, 15], "Reindeer": [3, 2],
         "Feathers and hides": [14, 19, 32], "Pearls": [], "Fish": []}


@njit(cache=True)
def dijkstra(pad, n, xyz, R, cost, pen, grp, gpen, lab_fix, constrain, src, d0, l0, dist, lab):
    """Multi-source shortest paths over the cube (8 neighbours). Step c->q costs the
    great-circle step in km times the mean of the two cells' cost (days/km), plus
    pen[q] on entering q, plus gpen where the biome group changes. Cells with infinite
    cost are walls. constrain: only step between cells of the same lab_fix."""
    NN = cost.shape[0]
    for c in range(NN):
        dist[c] = np.inf
        lab[c] = -1
    heap = [(0.0, 0)]
    heap.pop()
    for s in range(src.shape[0]):
        c = src[s]
        if d0[s] < dist[c]:
            dist[c] = d0[s]
            lab[c] = l0[s]
            heapq.heappush(heap, (d0[s], c))
    while len(heap) > 0:
        d, c = heapq.heappop(heap)
        if d > dist[c]:
            continue
        f = c // (n * n)
        r = c - f * n * n
        i = r // n
        j = r - i * n
        for k in range(8):
            q = pad[f, i + 1 + DI[k], j + 1 + DJ[k]]
            if q == c or not np.isfinite(cost[q]):
                continue
            if constrain and lab_fix[q] != lab_fix[c]:
                continue
            dx = xyz[c, 0] - xyz[q, 0]
            dy = xyz[c, 1] - xyz[q, 1]
            dz = xyz[c, 2] - xyz[q, 2]
            km = math.sqrt(dx * dx + dy * dy + dz * dz) * R
            nd = d + km * 0.5 * (cost[c] + cost[q]) + pen[q]
            if grp[q] != grp[c]:
                nd += gpen
            if nd < dist[q]:
                dist[q] = nd
                lab[q] = lab[c]
                heapq.heappush(heap, (nd, q))


def run(n: int = 2048) -> dict:
    t0 = time.time()
    planet = load_planet()
    R = planet.radius_km
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    perm = noise.make_perm(planet.seed + 10)
    OUT.mkdir(parents=True, exist_ok=True)
    L = lambda st, nm: np.load(ST / st / f"{nm}.npy")
    NN = 6 * N * N

    cell_km = 2 * math.pi * R / (4 * N)
    area = np.broadcast_to(sphere.cube_cell_area(N, R)[None], (6, N, N)).astype(np.float32)
    xyz = sphere.cube_xyz(N).astype(np.float64)
    lat, lon = sphere.cube_latlon(N)
    pts = xyz.reshape(-1, 3)

    ocean = _down(L("s06", "ocean"), "nearest").astype(bool)
    land = ~ocean
    elev = _down(L("s06", "elevation"))
    # Stage 4 leaves needle spikes where depression filling stacked its random steps
    # (up to hundreds of km at one cube corner): cap at the surrounding pre-erosion rim
    rim = sphere.cube_filter(_down(L("s04", "elevation_pre"), "max"), lambda m: ndi.maximum_filter(m, 5), 3)
    n_spike = int((elev > rim + 300).sum())
    elev = np.minimum(elev, rim + 300)
    if (ST / "s08" / "elev_delta.npy").exists():
        elev = elev + _down(L("s08", "elev_delta"))
    hi = np.maximum(elev, 0)
    ice = _down(L("s05", "ice"), "nearest")
    T = _down(L("s05", "temperature"))
    P = _down(L("s05", "precip"))
    pet = _down(L("s06", "pet"))
    MI = np.where(land, P / np.maximum(pet, 50.0), 3.0)
    biome = _down(L("s07", "biome"), "nearest")
    special = _down(L("s08", "special"), "nearest")
    cond = _down(L("s08", "conditions"), "nearest")
    mana = _down(L("s08", "mana").astype(np.float32)) / 255.0
    Q = _down(L("s06", "discharge_m3s"), "max")
    wet = _down(L("s06", "wetland").astype(np.float32))
    lake_id = _down(L("s06", "lake_id"), "nearest")
    coast = _down(L("s04", "coast"), "nearest")
    sea_ice = _down(L("s05", "sea_ice"), "nearest") if (ST / "s05" / "sea_ice.npy").exists() else np.zeros_like(ice)
    prov = _down(L("s02", "province"), "nearest")
    bnd = _down(L("s02", "boundary"), "nearest")
    endo = _down(L("s06", "endorheic").astype(np.float32)) > 0.5
    D = L("s09", "density")
    live = L("s09", "livelihood")
    settle = json.loads((ST / "s09" / "settlements.json").read_text())
    frozen = (ice == 1) | (ice == 2)
    log("inputs")

    def to_cells(la_, lo_):
        f_, a_, b_ = sphere.xyz_to_face_ab(sphere.latlon_to_xyz(np.asarray(la_, float), np.asarray(lo_, float)))
        i_ = np.clip(((b_ + 1) / 2 * N).astype(int), 0, N - 1)
        j_ = np.clip(((a_ + 1) / 2 * N).astype(int), 0, N - 1)
        return f_ * N * N + i_ * N + j_

    # ------------------------------------------------------------------ 1. travel cost
    def face_grad(e):
        gy, gx = np.gradient(e, cell_km * 1000)
        return np.hypot(gx, gy)
    slope = sphere.cube_filter(elev, face_grad, 2)
    relief = sphere.cube_filter(hi, lambda m: ndi.maximum_filter(m, 3) - ndi.minimum_filter(m, 3), 2)
    cover = np.ones(land.shape, np.float32)
    for code, v in COVER.items():
        cover[biome == code] = 1 + 0.6 * (v - 1)                   # on tracks, not pathless
    # ruggedness: an 11.7 km cell hides most of its slopes, so relief counts as much as slope
    rugged = (1 + 12 * slope) * (1 + relief / 900.0)
    height = 1 + 0.6 * sm(hi, 2500, 5000)                              # thin air
    cold = 1 + 0.5 * sm(-T, 8, 20)
    # water: in dry country only the strip near water is passable at a sensible cost
    water_src = (Q > 3) | (lake_id > 0) | (wet > 0.2)
    feats = json.loads((ST / "s06" / "features.json").read_text())
    springs = [f for f in feats if f["kind"] in ("oasis", "karst spring", "hot springs")]
    if springs:
        ws = np.zeros(NN, bool)
        ws[to_cells([f["lat"] for f in springs], [f["lon"] for f in springs])] = True
        water_src |= ws.reshape(land.shape)
    wd_km = sphere.cube_edt(water_src, pad=24) * cell_km
    dryness = 1 - sm(MI, 0.12, 0.45)                                   # 1 in deserts, 0 where water is everywhere
    thirst = 1 + dryness * 1.6 * sm(wd_km, 40, 160)                     # 2 days' carried water, then hard going
    magic = np.ones(land.shape, np.float32)
    for code, v in SPECIAL_COST.items():
        magic[special == code] = v
    magic *= np.select([cond == 4, cond == 3], [1.3, 1.1], 1.0)          # torn, drained
    foot = (cover * rugged * height * cold * thirst * magic / DAY_KM_FOOT).astype(np.float32)
    lm0 = land & ~frozen
    factors = {k: [round(float(x), 2) for x in np.quantile(np.broadcast_to(v, land.shape)[lm0], [0.5, 0.9])]
               for k, v in (("cover", cover), ("rugged", rugged), ("height", height), ("cold", cold),
                            ("thirst", thirst), ("magic", magic))}
    log(f"cost factors (median, p90): {factors}")
    foot[frozen] = np.maximum(foot[frozen], 5.0 / DAY_KM_FOOT)
    foot[ocean] = np.inf
    ride_f = np.ones(land.shape, np.float32)
    for code, v in RIDE.items():
        ride_f[biome == code] = v
    ride_f = np.where(slope > 0.08, 1 + (ride_f - 1) * 0.4, ride_f)     # mountains: little gain
    ride = foot / ride_f
    # rivers: navigable by boat (both ways; Phase 6 makes it directional)
    nav = (sm(np.log10(np.maximum(Q, 1)), 2.0, 3.3) * (1 - sm(slope, 0.004, 0.02)) * (1 - frozen)).astype(np.float32)
    nav[ocean] = 0
    boat = np.where(nav > 0.3, 1 / 70.0 + (1 - nav) / 60.0, np.inf).astype(np.float32)
    # ships: coastal sailing is cheap, open sea a little dearer, sea ice nearly closed
    land_d = sphere.cube_edt(land, pad=24) * cell_km
    ship = (1 / 90.0) * (1 + 0.5 * sm(land_d, 60, 400)) * np.select([sea_ice == 2, sea_ice == 1], [12.0, 2.0], 1.0)
    ship = np.where(ocean, ship, np.inf).astype(np.float32)
    log(f"travel cost: median {float(np.median(foot[land & ~frozen]) * 100):.2f} days/100 km on foot")

    # ------------------------------------------------------------------ 2. travel time to a settlement
    pad = padded_index(N)
    xyz_f = pts.astype(np.float64)
    zero = np.zeros(NN, np.float32)
    grp0 = np.zeros(NN, np.int8)
    labfix = np.zeros(NN, np.int32)
    dist = np.empty(NN, np.float64)
    lab = np.empty(NN, np.int32)
    sc = to_cells([s["lat"] for s in settle], [s["lon"] for s in settle])
    sc = sc[land.ravel()[sc]]
    footf = foot.ravel().copy()
    dijkstra(pad, N, xyz_f, R, footf, zero, grp0, 0.0, labfix, False,
             sc.astype(np.int64), np.zeros(len(sc)), np.arange(len(sc), dtype=np.int32), dist, lab)
    gap = dist.reshape(land.shape).astype(np.float32)
    gap[~land] = np.nan
    log("travel time to settlements")

    # ------------------------------------------------------------------ 3. natural regions
    land_f = land.ravel()
    land_area = float(area[land].sum())
    target_a = land_area / TARGET_REGIONS
    r_km = math.sqrt(target_a) * 0.84
    rng = np.random.default_rng(planet.seed + 1010)
    cand = np.flatnonzero(land_f)
    cand = cand[rng.permutation(len(cand))]
    cx = pts[cand]
    # greedy Poisson-disc: blocks of candidates against the accepted set
    acc = np.zeros(len(cand), bool)
    taken = np.zeros(len(cand), bool)
    ktree = cKDTree(cx)
    for k in range(len(cand)):
        if taken[k]:
            continue
        acc[k] = True
        for j in ktree.query_ball_point(cx[k], r_km / R):
            taken[j] = True
    seeds = cand[acc]
    extra = load_pins()["regions"]["extra_seeds"]
    if extra:
        ec = to_cells([e["lat"] for e in extra], [e["lon"] for e in extra])
        ec = ec[land_f[ec]]
        if len(ec):                                  # replace the seeds too close to a pinned one
            near_e = cKDTree(pts[ec]).query(pts[seeds])[0] * R < 0.6 * r_km
            seeds = np.concatenate([seeds[~near_e], ec])
    # every landmass gets at least one seed (islands too small for the disc)
    comp, ncomp = sphere.cube_label(land)
    compf = comp.ravel()
    has = np.zeros(ncomp + 1, bool)
    has[compf[seeds]] = True
    missing = np.flatnonzero(~has[1:]) + 1
    if len(missing):
        inner = sphere.cube_edt(~land, pad=8).ravel()
        order = np.lexsort((-inner[land_f], compf[land_f]))
        lc = np.flatnonzero(land_f)[order]
        first = np.unique(compf[lc], return_index=True)
        best = {int(cc): int(lc[ix]) for cc, ix in zip(*first)}
        seeds = np.concatenate([seeds, np.array([best[int(m)] for m in missing], np.int64)])
    log(f"{len(seeds)} region seeds ({len(missing)} for small islands), spacing {r_km:.0f} km")
    # growth metric: travel on foot, plus the cost of crossing big rivers, climbing over
    # crests and leaving a biome group, so borders settle on those lines
    crest = np.maximum(hi - sphere.cube_blur(hi, 2.5), 0)
    pen = (2.6 * sm(np.log10(np.maximum(Q, 1)), 2.2, 3.6) + 2.2 * sm(crest, 120, 800)).astype(np.float32)
    grp = BGROUP[np.clip(biome, 0, 63)].ravel()
    growth = np.where(land, np.minimum(foot, 6 / DAY_KM_FOOT), np.inf).astype(np.float32).ravel()
    dijkstra(pad, N, xyz_f, R, growth, pen.ravel(), grp, 0.8, labfix, False,
             seeds.astype(np.int64), np.zeros(len(seeds)), np.arange(len(seeds), dtype=np.int32), dist, lab)
    reg = lab.copy()
    reg[~land_f] = -1
    # small regions join the neighbour they share most border with (islands stay)
    ra = np.bincount(reg[land_f], weights=area.ravel()[land_f], minlength=len(seeds))

    def pairs(lbl):
        """(a, b) label pairs of 4-neighbour cells with different labels (both >= 0)."""
        out = []
        for k in (1, 3, 4, 6):
            q = pad[:, 1 + DI[k]:N + 1 + DI[k], 1 + DJ[k]:N + 1 + DJ[k]].ravel()
            a = lbl
            b = lbl[q]
            m = (a >= 0) & (b >= 0) & (a != b)
            out.append((np.flatnonzero(m), q[m]))
        c = np.concatenate([o[0] for o in out])
        q = np.concatenate([o[1] for o in out])
        return c, q
    for _ in range(3):
        c, q = pairs(reg)
        a, b = reg[c], reg[q]
        small = ra[a] < 0.3 * target_a
        if not small.any():
            break
        key = a[small].astype(np.int64) * len(seeds) + b[small]
        uk, cnt = np.unique(key, return_counts=True)
        sa = uk // len(seeds)
        o = np.lexsort((-cnt, sa))
        sa_o, sb_o = sa[o], (uk % len(seeds))[o]
        first = np.unique(sa_o, return_index=True)[1]
        remap = np.arange(len(seeds))
        for s_, t_ in zip(sa_o[first], sb_o[first]):
            if ra[t_] >= 0.3 * target_a or ra[t_] > ra[s_]:
                remap[s_] = t_
        reg = np.where(reg >= 0, remap[np.maximum(reg, 0)], -1)
        ra = np.bincount(reg[land_f], weights=area.ravel()[land_f], minlength=len(seeds))
    used = np.unique(reg[land_f])
    newid = -np.ones(len(seeds), np.int64)
    newid[used] = np.arange(len(used))
    reg = np.where(reg >= 0, newid[np.maximum(reg, 0)], -1).astype(np.int32)
    K = len(used)
    log(f"{K} regions after merging small ones")

    # per-region centre: the cell nearest its area-weighted centroid
    w = area.ravel()[land_f]
    rl = reg[land_f]
    cen = np.zeros((K, 3))
    for d_ in range(3):
        cen[:, d_] = np.bincount(rl, weights=w * pts[land_f, d_], minlength=K)
    cen /= np.linalg.norm(cen, axis=1, keepdims=True)
    lc = np.flatnonzero(land_f)
    # nearest own cell to the centroid
    dd = np.einsum("ij,ij->i", pts[lc], cen[rl])
    o = np.lexsort((-dd, rl))
    first = np.unique(rl[o], return_index=True)[1]
    centre = lc[o][first]
    # travel time inside each region from its centre (on foot)
    dijkstra(pad, N, xyz_f, R, footf, zero, grp0, 0.0, reg, True,
             centre.astype(np.int64), np.zeros(K), np.arange(K, dtype=np.int32), dist, lab)
    tin = dist.copy()
    tin[~land_f] = np.inf
    log("travel within regions")

    # land edges
    c, q = pairs(reg)
    a, b = reg[c], reg[q]
    m = a < b
    c, q, a, b = c[m], q[m], a[m], b[m]
    step = np.linalg.norm(pts[c] - pts[q], axis=1) * R * 0.5 * (footf[c] + footf[q])
    tt = tin[c] + tin[q] + step
    key = a.astype(np.int64) * K + b
    uk, inv = np.unique(key, return_inverse=True)
    e_time = np.full(len(uk), np.inf)
    np.minimum.at(e_time, inv, tt)
    e_len = np.bincount(inv, minlength=len(uk)) * cell_km
    qf = Q.ravel()
    e_riv = np.zeros(len(uk))
    np.maximum.at(e_riv, inv, np.maximum(qf[c], qf[q]))
    crf = crest.ravel()
    e_crest = np.zeros(len(uk))
    np.maximum.at(e_crest, inv, np.maximum(crf[c], crf[q]))
    hf = hi.ravel()
    e_high = np.full(len(uk), np.inf)                    # the pass: the lowest crossing of the border
    np.minimum.at(e_high, inv, np.maximum(hf[c], hf[q]))
    land_edges = [{"a": int(k // K), "b": int(k % K), "kind": "land", "border_km": round(float(L_), 1),
                   "days": round(float(t_), 2), "river_m3s": int(r_), "crest_m": int(cr_), "pass_m": int(ph_)}
                  for k, L_, t_, r_, cr_, ph_ in zip(uk, e_len, e_time, e_riv, e_crest, e_high)]
    log(f"{len(land_edges)} land edges")

    # sea edges: ships from every coastal region over the sea
    of = ocean.ravel()
    coastal_sea = []
    coastal_lab = []
    coastal_d = []
    for k in (1, 3, 4, 6):
        qq = pad[:, 1 + DI[k]:N + 1 + DI[k], 1 + DJ[k]:N + 1 + DJ[k]].ravel()
        mm = of & land_f[qq] & ~frozen.ravel()[qq]
        cs = np.flatnonzero(mm)
        coastal_sea.append(cs)
        coastal_lab.append(reg[qq[mm]])
        coastal_d.append(tin[qq[mm]] + 0.25)                 # embarking
    cs = np.concatenate(coastal_sea)
    cl = np.concatenate(coastal_lab)
    cd = np.concatenate(coastal_d)
    shipf = ship.ravel().copy()
    dijkstra(pad, N, xyz_f, R, shipf, zero, grp0, 0.0, labfix, False,
             cs.astype(np.int64), cd, cl.astype(np.int32), dist, lab)
    sdist, slab = dist.copy(), lab.copy()
    sl_ = np.where(of, slab, -1)
    c, q = pairs(sl_)
    a, b = sl_[c], sl_[q]
    m = a < b
    c, q, a, b = c[m], q[m], a[m], b[m]
    tt = sdist[c] + sdist[q] + np.linalg.norm(pts[c] - pts[q], axis=1) * R * 0.5 * (shipf[c] + shipf[q]) + 0.25
    key = a.astype(np.int64) * K + b
    uk, inv = np.unique(key, return_inverse=True)
    s_time = np.full(len(uk), np.inf)
    np.minimum.at(s_time, inv, tt)
    land_keys = set(int(e["a"]) * K + int(e["b"]) for e in land_edges)
    sea_edges = [{"a": int(k // K), "b": int(k % K), "kind": "sea", "days": round(float(t_), 2)}
                 for k, t_ in zip(uk, s_time) if np.isfinite(t_) and int(k) not in land_keys]
    log(f"{len(sea_edges)} sea edges")

    # ------------------------------------------------------------------ 4. resources
    xyz32 = pts.astype(np.float32)
    fb = lambda f, o, off: noise.fbm(xyz32, f, o, 2.0, 0.5, off, perm, False).reshape(6, N, N)
    near = lambda mask, km: sphere.cube_blur(mask.astype(np.float32), km / cell_km) > 0.02
    arc = (prov == 4) | ((bnd == 1) & land)
    young = prov == 5
    old = prov == 11
    shield = prov == 8
    vol = json.loads((ST / "s08" / "volcanoes.json").read_text())["volcanoes"]
    vc = to_cells([v["lat"] for v in vol], [v["lon"] for v in vol])
    vmask = np.zeros(NN, bool)
    vmask[vc] = True
    vmask = vmask.reshape(land.shape)
    felsic = np.zeros(NN, bool)
    felsic[vc[[v["type"] in (2, 5) for v in vol]]] = True
    felsic = felsic.reshape(land.shape)
    salt_flat = (biome == 22) | (endo & (MI < 0.3))
    dry_coast = (coast > 0) & (MI < 0.35) & land
    well = mana - sphere.cube_blur(mana, 300 / cell_km)
    fields = {
        "Copper": (arc | young) * (0.6 + 0.4 * near(vmask, 250)) * (1 + sm(relief, 300, 1500)),
        "Gold": (young * 0.8 + old * 0.7 + shield * 0.6) * (1 + 0.5 * sm(relief, 200, 1200)),
        "Tin": (old * 1.0 + young * 0.35 * (1 - near(vmask, 300))) * (1 - near(ocean, 150) * 0.4),
        "Iron": shield * 1.0 + old * 0.5 + np.isin(biome, [5, 19]) * 0.6 * (wet > 0.1) + 0.15,
        "Silver and lead": (young * 0.9 + old * 0.8) * (1 + sm(relief, 300, 1500)),
        "Salt": salt_flat * 1.0 + dry_coast * 0.8,
        "Obsidian": near(felsic, 40) * 1.0 + near(vmask, 30) * 0.4,
        "Gems": (old * 0.9 + shield * 0.5 + young * 0.3) * (1 + sm(relief, 600, 2000)),
        "Coal": (prov == 9) * near(old | young, 500) * sm(MI, 0.4, 1.0) * 1.0,
        "Mana crystal": sm(well, 0.05, 0.25) * 0.7 + (special > 0) * 0.5 + (cond == 1) * 0.4,
    }
    deposits = []
    for kname, fld in fields.items():
        s = np.asarray(fld, np.float32) * land * ~frozen
        s = s * np.exp(0.6 * fb(9.0, 3, 1100.0 + 7 * len(deposits) % 97))
        if s.max() <= 0:
            continue
        mx = (s == ndi.maximum_filter(s, size=(1, 5, 5))) & (s > 0.15 * s.max())
        idx = np.flatnonzero(mx.ravel())
        idx = idx[np.argsort(-s.ravel()[idx])]
        want = RES_COUNT[kname]
        sp = 500 if want < 40 else 330
        chosen = []
        tr = None
        for ci in idx:
            p = pts[ci]
            if chosen and min(np.linalg.norm(pts[chosen] - p, axis=1)) * R < sp:
                continue
            chosen.append(ci)
            if len(chosen) >= want:
                break
        if not chosen:
            continue
        sv = s.ravel()[chosen]
        for rank, ci in enumerate(chosen):
            size = 3 if rank < max(1, want // 10) else 2 if rank < want // 3 else 1
            deposits.append({"kind": kname, "lat": round(float(lat.ravel()[ci]), 4),
                             "lon": round(float(lon.ravel()[ci]), 4), "size": size,
                             "region": int(reg[ci]) if reg[ci] >= 0 else None})
    log(f"{len(deposits)} deposits")

    # ------------------------------------------------------------------ region records
    def agg(v, how="mean"):
        v = np.asarray(v, np.float64).ravel()[land_f]
        if how == "max":
            out = np.full(K, -np.inf)
            np.maximum.at(out, rl, v)
            return out
        return np.bincount(rl, weights=v * w, minlength=K) / np.maximum(np.bincount(rl, weights=w, minlength=K), 1e-9)
    r_area = np.bincount(rl, weights=w, minlength=K)
    r_pop = np.bincount(rl, weights=(D.ravel() * area.ravel())[land_f], minlength=K)
    r_elev, r_elmax = agg(hi), agg(hi, "max")
    r_T, r_P, r_mana = agg(T), agg(P), agg(mana)
    r_ice = agg(frozen.astype(np.float32))
    r_Q = agg(Q, "max")
    r_coast = np.zeros(K, bool)
    r_coast[np.unique(cl)] = True
    bf = biome.ravel()[land_f].astype(np.int64)
    bc = np.zeros((K, 64))
    np.add.at(bc, (rl, bf), w)
    r_biome = bc.argmax(1)
    lf_ = live.ravel()[land_f].astype(np.int64)
    lc_ = np.zeros((K, 8))
    ok = lf_ < 8
    np.add.at(lc_, (rl[ok], lf_[ok]), w[ok])
    r_live = lc_.argmax(1)
    spf = special.ravel()[land_f].astype(np.int64)
    spc = np.zeros((K, 80))
    np.add.at(spc, (rl, np.minimum(spf, 79)), w)
    spc[:, 0] = 0
    r_special = np.where(spc.max(1) > 0.25 * r_area, spc.argmax(1), 0)
    r_mass = np.zeros(K, np.int64)
    r_mass[rl] = compf[land_f]
    r_settle = np.bincount(reg[sc][reg[sc] >= 0], minlength=K)
    clat, clon = lat.ravel()[centre], lon.ravel()[centre]
    # goods: from the biomes making up at least a quarter of the region, and its coast
    reef = np.isin(biome, [21, 38]) | (coast == 10)
    warm_coast = agg(near(reef, 60).astype(np.float32)) > 0.05
    # luxuries come from particular districts, not every region of their biome: a patchy
    # field per good (~1,000 km patches) keeps about a fifth of the eligible regions
    STAPLE = {"Grain", "Rice", "Fish", "Timber", "Wool", "Horses", "Reindeer"}
    patch = {}
    for gi, g in enumerate(GOODS):
        if g not in STAPLE:
            v = fb(7.0, 3, 1300.0 + 11 * gi).ravel()[centre]
            patch[g] = v > np.quantile(v, 0.8)
    regions = []
    for i in range(K):
        share = bc[i] / max(r_area[i], 1e-9)
        main_b = set(np.flatnonzero(share > 0.25).tolist())
        goods = [g for g, codes in GOODS.items() if main_b & set(codes) and (g in STAPLE or patch[g][i])]
        if r_coast[i]:
            goods.append("Fish")
            if warm_coast[i] and patch["Pearls"][i]:
                goods.append("Pearls")
        regions.append({
            "id": i, "lat": round(float(clat[i]), 3), "lon": round(float(clon[i]), 3),
            "area_km2": int(r_area[i]), "landmass": int(r_mass[i]), "pop": int(r_pop[i]),
            "elev_m": int(r_elev[i]), "elev_max_m": int(r_elmax[i]), "t_c": round(float(r_T[i]), 1),
            "precip_mm": int(r_P[i]), "mana": round(float(r_mana[i]), 2), "ice": round(float(r_ice[i]), 2),
            "biome": int(r_biome[i]), "livelihood": int(r_live[i]), "special": int(r_special[i]),
            "coast": bool(r_coast[i]), "river_m3s": int(max(r_Q[i], 0)), "settlements": int(r_settle[i]),
            "goods": goods})
    for d_ in deposits:
        if d_["region"] is not None:
            regions[d_["region"]].setdefault("deposits", []).append(d_["kind"])

    # ------------------------------------------------------------------ save
    np.save(OUT / "regions.npy", reg.reshape(land.shape))
    np.save(OUT / "cost_foot.npy", np.where(land, foot, np.nan).astype(np.float32))
    np.save(OUT / "cost_ride.npy", np.where(land, ride, np.nan).astype(np.float32))
    np.save(OUT / "river_nav.npy", nav.astype(np.float32))
    np.save(OUT / "cost_ship.npy", np.where(ocean, ship, np.nan).astype(np.float32))
    np.save(OUT / "gap_days.npy", gap)
    (OUT / "regions.json").write_text(json.dumps(regions))
    (OUT / "edges.json").write_text(json.dumps(land_edges + sea_edges))
    (OUT / "resources.json").write_text(json.dumps(deposits))

    # ------------------------------------------------------------------ stats
    lm = land & ~frozen & (biome > 0)
    from .s07_biomes import BIOMES
    by_biome = {}
    gl = gap[lm]
    bl = biome[lm]
    al = area[lm]
    for code in np.unique(bl):
        sel = bl == code
        a_ = float(al[sel].sum())
        if a_ < 0.002 * land_area:
            continue
        g_ = gl[sel]
        by_biome[BIOMES[int(code)]] = {"over_4_days": round(float(al[sel][g_ > 4].sum() / a_), 3),
                                       "over_10_days": round(float(al[sel][g_ > 10].sum() / a_), 3),
                                       "median_days": round(float(np.median(g_)), 1)}
    stats = {"regions": K, "elevation_spikes_capped": n_spike, "region_area_km2_median": int(np.median(r_area)),
             "region_area_km2_p10_p90": [int(np.quantile(r_area, 0.1)), int(np.quantile(r_area, 0.9))],
             "landmasses": int(ncomp), "land_edges": len(land_edges), "sea_edges": len(sea_edges),
             "median_days_per_100km_foot": round(float(np.median(foot[lm]) * 100), 2),
             "cost_factors_median_p90": factors,
             "gap_days_median": round(float(np.median(gl)), 1),
             "land_over_4_days": round(float(al[gl > 4].sum() / al.sum()), 3),
             "land_over_10_days": round(float(al[gl > 10].sum() / al.sum()), 3),
             "gap_by_biome": by_biome,
             "deposits": {k: sum(1 for d_ in deposits if d_["kind"] == k) for k in RESOURCES},
             "goods_regions": {g: sum(1 for r_ in regions if g in r_["goods"]) for g in GOODS},
             "edges_with_river_over_1000": sum(1 for e in land_edges if e["river_m3s"] > 1000)}
    (OUT / "stats.json").write_text(json.dumps(stats, indent=1))
    log(json.dumps({k: v for k, v in stats.items() if k != "gap_by_biome"}))
    return stats


if __name__ == "__main__":
    run()
