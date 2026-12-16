"""Stage 6: hydrology (PLAN.md section 4, P6).

1. Water balance per cell and month (worldgen.hydro.bucket): snow and melt,
   soil moisture, groundwater; potential evaporation by Thornthwaite, raised in
   dry air. Gives runoff, actual evaporation and the snow pack.
2. Basins: the Stage 4 surface had every depression filled. Arid tectonic
   basins and rift valleys keep part of their Stage 2 depth (in dry climates
   rivers cannot cut outlets or fill them with sediment), so closed basins come
   back where they belong; moraine-dammed and ice-scoured hollows from Stage 4
   stay as they are.
3. Lakes by fill-and-spill: every depression fills until it either overflows
   (an open lake; the river continues from its outlet) or evaporation from its
   surface balances the inflow (a terminal lake, saline, which shrinks to that
   size, leaving salt flats around it). Upstream lakes are settled first.
4. Discharge: runoff routed down the D8 network across face seams; channels in
   drylands lose water to their beds, so desert wadis die out while rivers fed
   by distant mountains cross the desert. Monthly routing gives each river its
   regime (perennial, seasonal, ephemeral) and its high- and low-water months.
5. River network: channels traced into links with Strahler order, main stems
   (Hack), distance from the mouth, width and depth from hydraulic geometry.
   Deltas get distributary fans; rivers ending in flat dry basins get inland
   deltas (Okavango type); karst rivers sink and rise again at springs.
6. Lakes classified by origin, wetlands by type (floodplain, swamp forest,
   marsh, bog, fen, permafrost mire, inland delta, salt marsh, salt pan,
   mangrove), waterfalls at knickpoints, springs and oases.
"""
from __future__ import annotations

import heapq
import json
import time

import numpy as np
from numba import njit
from scipy import ndimage as ndi
from scipy import special
from scipy.spatial import cKDTree

from .. import climate, erosion, hydro, noise, sphere
from ..erosion import _nb
from ..planet import BUILD, load_planet

S1 = BUILD / "stages" / "s01"
S2 = BUILD / "stages" / "s02"
S3 = BUILD / "stages" / "s03"
S4 = BUILD / "stages" / "s04"
S5 = BUILD / "stages" / "s05"
OUT = BUILD / "stages" / "s06"

LAKE_TYPES = ["none", "Glacial (moraine / ice-scoured)", "Rift", "Crater / caldera", "Tectonic basin",
              "Terminal salt lake", "Thermokarst / permafrost", "Floodplain / seasonal flood lake",
              "Coastal lagoon", "Volcanic dammed", "Playa / salt pan (dry)"]
LAKE_COLORS = [(0, 0, 0), (70, 140, 230), (20, 60, 170), (150, 60, 170), (60, 170, 200),
               (235, 220, 160), (130, 200, 220), (90, 180, 120), (60, 200, 190), (200, 80, 60), (245, 240, 225)]
WETLANDS = ["none", "Floodplain (seasonally flooded)", "Swamp forest", "Marsh / reed beds", "Bog (peat)",
            "Fen", "Permafrost mire", "Inland delta / seasonal swamp", "Salt marsh", "Salt pan / playa",
            "Mangrove", "Delta marsh"]
WETLAND_COLORS = [(0, 0, 0), (150, 200, 120), (40, 110, 70), (120, 170, 90), (150, 110, 80), (170, 150, 90),
                  (160, 140, 190), (60, 160, 150), (200, 180, 200), (240, 235, 215), (20, 100, 80), (100, 160, 130)]
REGIMES = ["none", "Perennial", "Seasonal (intermittent)", "Ephemeral (wadi)"]
# link flags
F_EPHEMERAL, F_SEASONAL, F_DISTRIB, F_KARST, F_INLAND, F_BRAIDED = 1, 2, 4, 8, 16, 32
FEATURE_KINDS = ["waterfall", "cataract", "karst spring", "sinking river", "oasis", "hot springs",
                 "delta", "inland delta", "river source"]


def hydraulic_width(Q):
    """Bankfull width (m) from mean discharge (m3/s): w = 4.5 Q^0.5 (Leopold & Maddock)."""
    return 4.5 * np.sqrt(np.maximum(Q, 0))


def hydraulic_depth(Q):
    return 0.33 * np.maximum(Q, 0) ** 0.36


@njit(cache=True)
def floodplain_spread(src_r, z, pad, n, cell_km, dz_lim):
    """Multi-source spread from channel cells over low, flat ground: a cell joins
    the floodplain if it is within the source's radius (km) and no more than
    dz_lim + 1 m/km above the source's channel. Returns distance (km, inf none)
    and the source cell."""
    N = z.shape[0]
    dist = np.full(N, np.inf)
    src = np.full(N, -1, np.int64)
    heap = [(0.0, 0)]
    heap.pop()
    for c in range(N):
        if src_r[c] > 0:
            dist[c] = 0.0
            src[c] = c
            heapq.heappush(heap, (0.0, c))
    DDk = np.array([1.41421356, 1, 1.41421356, 1, 1, 1.41421356, 1, 1.41421356])
    while len(heap) > 0:
        d, c = heapq.heappop(heap)
        if d > dist[c]:
            continue
        s = src[c]
        for k in range(8):
            q = _nb(pad, c, k, n)
            nd = d + DDk[k] * cell_km
            if nd > src_r[s] or nd >= dist[q]:
                continue
            if z[q] - z[s] > dz_lim + 1.0 * nd or z[q] <= -1e8:
                continue
            dist[q] = nd
            src[q] = s
            heapq.heappush(heap, (nd, q))
    return dist, src


@njit(cache=True)
def _flow_length(stack, rec, d):
    s = np.zeros(stack.shape[0])
    for t in range(stack.shape[0]):
        c = stack[t]
        r = rec[c]
        if r != c:
            s[c] = s[r] + d[c]
    return s


@njit(cache=True)
def _outlets(stack, rec):
    out = np.empty(stack.shape[0], np.int64)
    for t in range(stack.shape[0]):
        c = stack[t]
        r = rec[c]
        out[c] = c if r == c else out[r]
    return out


def _nms(score, xyz, radius_km, R, k_max):
    """Greedy non-maximum suppression of candidate points (indices into score)."""
    order = np.argsort(-score)
    tree = cKDTree(xyz)
    taken = np.zeros(len(score), bool)
    keep = []
    r = radius_km / R
    for i in order:
        if taken[i]:
            continue
        keep.append(i)
        taken[tree.query_ball_point(xyz[i], r)] = True
        if len(keep) >= k_max:
            break
    return np.array(keep, np.int64)


def _tangent_frame(p):
    p = p / np.linalg.norm(p)
    e = np.cross([0, 0, 1.0], p)
    if np.linalg.norm(e) < 1e-6:
        e = np.array([1.0, 0, 0])
    e /= np.linalg.norm(e)
    nn = np.cross(p, e)
    return p, e, nn


def _fan(apex, targets, Q, rng, R_km, step_km=2.5):
    """Distributary fan from an apex to target points (unit vectors). Returns a
    list of (polyline xyz (k, 3), discharge) edges of a binary tree, the leaves
    sorted by bearing so channels do not cross."""
    p0, e, nn = _tangent_frame(apex)
    rel = targets - p0
    ang = np.arctan2(rel @ nn, rel @ e)
    order = np.argsort(ang)
    targets = targets[order]
    edges = []

    def wiggle(a, b, q, amp_frac):
        L = np.linalg.norm(b - a) * R_km
        k = max(2, int(L / step_km))
        t = np.linspace(0, 1, k + 1)[:, None]
        pts = a * (1 - t) + b * t
        d = (b - a); d /= max(np.linalg.norm(d), 1e-12)
        side = np.cross(pts.mean(0), d); side /= max(np.linalg.norm(side), 1e-12)
        off = np.zeros(len(t))
        for f in (1.0, 2.3, 4.1):
            off += np.sin(np.pi * f * t[:, 0] * rng.uniform(0.8, 1.6) + rng.uniform(0, 6.28)) / f
        off *= np.sin(np.pi * t[:, 0])                      # pinned ends
        pts = pts + side[None] * (off * amp_frac * L / R_km)[:, None]
        pts /= np.linalg.norm(pts, axis=1, keepdims=True)
        edges.append((pts, q))

    def build(node, leaves, q, depth):
        if len(leaves) == 1:
            wiggle(node, leaves[0], q, 0.06)
            return
        cen = leaves.mean(0)
        cen /= np.linalg.norm(cen)
        frac = rng.uniform(0.3, 0.5) if depth else rng.uniform(0.25, 0.4)
        split = node + (cen - node) * frac
        split /= np.linalg.norm(split)
        wiggle(node, split, q, 0.05)
        h = len(leaves) // 2 + (rng.random() < 0.5 and len(leaves) % 2)
        h = min(max(h, 1), len(leaves) - 1)
        qa = q * (0.45 + 0.3 * rng.random())
        build(split, leaves[:h], qa, depth + 1)
        build(split, leaves[h:], q - qa, depth + 1)

    build(p0, targets, Q, 0)
    return edges


@njit(cache=True)
def _phase(stack, rec, ch, rid, dist_m, lam):
    """Meander phase (cycles) counted upstream from each river's mouth; a
    tributary starts again from 0 at its junction."""
    N = stack.shape[0]
    ph = np.zeros(N)
    for t in range(N):
        c = stack[t]
        r = rec[c]
        if not ch[c] or r == c:
            continue
        if ch[r] and rid[r] == rid[c]:
            ph[c] = ph[r] + dist_m[c] / lam[c]
        else:
            ph[c] = dist_m[c] / lam[c]
    return ph


def run(n: int = 2048) -> dict:
    t0 = time.time()
    planet = load_planet()
    R = planet.radius_km
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    rng = np.random.default_rng(planet.seed + 6)
    perm = noise.make_perm(planet.seed + 6)

    h4 = np.load(S4 / "elevation.npy")
    shape = h4.shape
    n = shape[1]
    N = h4.size
    h4 = h4.reshape(-1).astype(np.float64)
    ocean = h4 <= 0
    land = ~ocean
    lat6, lon6 = sphere.cube_latlon(n)
    lat = lat6.reshape(-1).astype(np.float32)
    lon = lon6.reshape(-1).astype(np.float32)
    xyz = sphere.cube_xyz(n).reshape(-1, 3).astype(np.float32)
    pad = erosion.padded_index(n)
    cell_m2 = np.broadcast_to(sphere.cube_cell_area(n, R * 1000)[None], shape).reshape(-1).astype(np.float64)
    cell_km = R * np.pi / 2 / n
    prov = np.load(S2 / "province.npy").reshape(-1)
    bnd = np.load(S2 / "boundary.npy").reshape(-1)
    ice = np.load(S5 / "ice.npy").reshape(-1)
    lgm = np.load(S3 / "lgm_ice.npy").reshape(-1)
    perma = np.load(S3 / "permafrost.npy").reshape(-1)
    coast = np.load(S4 / "coast.npy").reshape(-1)
    landform = np.load(S4 / "landform.npy").reshape(-1)
    koppen = np.load(S5 / "koppen.npy").reshape(-1)
    monsoon = np.load(S5 / "monsoon.npy").reshape(-1)
    T_ann = np.load(S5 / "temperature.npy").reshape(-1)
    P_ann = np.load(S5 / "precip.npy").reshape(-1).astype(np.float64)
    cz = np.load(S5 / "climate.npz")
    from ..climate2 import KOPPEN
    kname = np.array(KOPPEN)[koppen]
    log("loaded")

    # ------------------------------------------------------------ 1. water balance
    idx = np.nonzero(land)[0]
    up = lambda f: climate.to_cube(f, n, lat6, lon6).reshape(-1)[idx]
    Tm, Pr = cz["Tm"], cz["Pr"]
    del cz
    dT = T_ann[idx] - up(Tm.mean(0))
    psum = np.maximum(up(np.maximum(Pr, 0).sum(0)), 1.0)
    Tf = np.stack([up(Tm[m]) + dT for m in range(12)]).astype(np.float32)
    Pf = np.stack([P_ann[idx] * np.maximum(up(Pr[m]), 0) / psum for m in range(12)]).astype(np.float32)
    PET = hydro.thornthwaite(Tf, lat[idx], planet.axial_tilt_deg).astype(np.float32)
    # Thornthwaite knows only temperature: dry air evaporates far more (deserts
    # 2-3 m/yr potential), so raise it where the year is dry
    boost = 1.0 + 0.9 * np.clip((900.0 - P_ann[idx]) / 800.0, 0, 1) * np.clip((T_ann[idx] - 0.0) / 15.0, 0, 1)
    PET *= boost[None].astype(np.float32)
    icls = np.where(ice[idx] == 1, 1, np.where(ice[idx] == 2, 2, 0)).astype(np.int8)
    smax = np.full(idx.size, 150.0, np.float32)
    Rm, aet, swe = hydro.bucket(Pf, Tf, PET, icls, smax, 3)
    log("water balance")
    del Tf
    runoff = np.zeros(N, np.float32); runoff[idx] = Rm.sum(0)
    PETa = np.zeros(N, np.float32); PETa[idx] = PET.sum(0)
    AETa = np.zeros(N, np.float32); AETa[idx] = aet
    SWE = np.zeros(N, np.float32); SWE[idx] = swe
    aridity = np.where(land, np.clip(1 - P_ann / np.maximum(PETa, 1), 0, 1), 0)   # 0 humid .. 1 hyperarid
    ai = np.where(land, P_ann / np.maximum(PETa, 1), 5).reshape(shape)
    ai_s = np.stack([ndi.gaussian_filter(np.minimum(ai[f], 3), 8) for f in range(6)]).reshape(-1)
    log(f"runoff: land mean {float((runoff * cell_m2)[land].sum() / cell_m2[land].sum()):.0f} mm/yr")

    # ------------------------------------------------------------ 2. basins
    # depressions of the pre-erosion relief (Stage 4 drainage architecture)
    pre = S4 / "elevation_pre.npy"
    h2 = np.load(pre if pre.exists() else S2 / "elevation.npy").reshape(-1).astype(np.float64)
    f2 = erosion.priority_flood(h2, h2 <= 0, pad, n, 0.0)
    d2 = np.where(land, f2 - h2, 0)
    del f2, h2
    rift = ndi.binary_dilation((prov == 7).reshape(shape), np.ones((1, 5, 5))).reshape(-1)
    w_arid = np.clip((0.55 - ai_s) / 0.35, 0, 1)
    keep = np.maximum(0.6 * w_arid, 0.85 * rift)
    B = np.minimum(d2 * keep, np.where(rift, 1500.0, 350.0))
    B = np.where(land & (ice == 0), B, 0)
    z = h4 - B
    log(f"restored basins: {float(cell_m2[B > 5].sum() / 1e12):.2f} Mkm2 deeper than 5 m")
    del d2, keep, w_arid

    # ------------------------------------------------------------ 3. lakes (fill & spill)
    SEC = climate.SEC_YEAR
    # open-water evaporation (mm/yr): Thornthwaite misses the wind and radiation a
    # lake surface gets, so keep a floor that rises with temperature
    # random flat-fill steps (lognormal, partly correlated) for routing on flats
    wn_ = np.stack([ndi.gaussian_filter(rng.standard_normal((n, n)), 3) for _ in range(6)]).reshape(-1)
    wflat = np.exp(1.0 * rng.standard_normal(N) + 2.5 * wn_ / wn_.std()).astype(np.float32)
    wflat /= np.float32(np.median(wflat))
    del wn_
    Ew = np.maximum(1.15 * PETa, 450.0 + 35.0 * np.maximum(T_ann, 0))
    fixed = None

    def settle(z):
        """Fill & spill on surface z: depressions, routing with each lake as one
        node, and which lakes overflow (settled upstream to downstream)."""
        zf = erosion.priority_flood(z, ocean, pad, n, 0.0)
        dep = land & (zf - z > 0.05)
        lab, nlake = sphere.cube_label(dep.reshape(shape))
        lab = lab.reshape(-1) - 1                                 # -1 = none
        zr = erosion.priority_flood_w(z, ocean, pad, n, np.float32(0.005) * wflat)
        rec, dist = erosion.receivers(zr, ocean, pad, n)
        lakecell = lab >= 0
        # outlet of each depression: of the cells draining out of it, the one whose
        # receiver is lowest; every other cell of the lake drains straight to it, so
        # a lake is a single node of the network with one outflow
        out_cell = np.full(nlake, -1, np.int64)
        cand = np.nonzero(lakecell & ((lab[rec] != lab) | (rec == np.arange(N))))[0]
        cand = cand[np.argsort(-zr[rec[cand]])]                 # lowest last -> wins
        out_cell[lab[cand]] = cand
        star = lakecell & (np.arange(N) != out_cell[np.maximum(lab, 0)])
        rec = np.where(star, out_cell[np.maximum(lab, 0)], rec)
        stack = erosion.stack_order(rec)
        net_e = np.where(lakecell, (Ew - P_ann) / 1000 * cell_m2 / SEC, 0)    # m3/s
        lake_evap = np.bincount(lab[lakecell], weights=net_e[lakecell], minlength=nlake)
        q_loc = np.where(land & ~lakecell, runoff / 1000 * cell_m2 / SEC, 0.0)
        loss = np.where(land & ~lakecell, 0.05 * aridity, 0.0) * (cell_km / 6.0)
        lake_out = np.full(N, -1, np.int64)
        ok = out_cell >= 0
        lake_out[out_cell[ok]] = np.nonzero(ok)[0]
        qin = np.zeros(nlake)
        z0 = np.zeros(nlake)
        hydro.route(stack, rec, q_loc, loss, lake_out, lake_evap, qin, np.full(nlake, -1.0), z0, z0)
        full = qin >= lake_evap
        return zf, lab, nlake, rec, dist, out_cell, lakecell, net_e, lake_evap, qin, full

    zf, lab, nlake, rec, dist, out_cell, lakecell, net_e, lake_evap, qin, full = settle(z)
    log(f"lakes (first pass): {nlake} depressions, {int(full.sum())} overflow, {int((~full).sum())} terminal")
    # Overflowing basins do not stay basins: the outflow cuts down its outlet and
    # the inflow fills them with sediment. Restored dry-country basins that turn
    # out to overflow go back to plains; very large open lakes keep only their deep
    # core, the shallow margins silted up into marsh plains.
    silt = np.zeros(N, bool)
    for _it in range(7):
        lk = lab >= 0
        restored = np.bincount(lab[lk], weights=(B[lk] > 5).astype(np.float64), minlength=nlake) / \
            np.maximum(np.bincount(lab[lk], minlength=nlake), 1)
        riftish = np.bincount(lab[lk], weights=rift[lk].astype(np.float64), minlength=nlake) / \
            np.maximum(np.bincount(lab[lk], minlength=nlake), 1)
        undo = full & (restored > 0.5) & (riftish < 0.4) & (_it < 3)     # later passes: silting only
        cells_u = lk & undo[np.maximum(lab, 0)]
        z = np.where(cells_u, h4, z)
        area = np.bincount(lab[lk], weights=cell_m2[lk], minlength=nlake) / 1e6
        # small lakes strung along big rivers fill with the river's sediment: a river of
        # Q m3/s keeps no through-flow lake smaller than ~0.03 Q km2 (a 25,000 m3/s
        # trunk only passes lakes of ~750 km2 and more)
        fill = full & ~undo & (area < 0.03 * qin)
        cells_f = lk & fill[np.maximum(lab, 0)]
        z = np.where(cells_f, zf + 0.1, z)
        big = np.nonzero(full & ~undo & ~fill & (area > 20000))[0]
        if _it > 0 and len(big) == 0 and not undo.any() and not fill.any():
            break
        li = np.nonzero(lk)[0]
        lcs = li[np.lexsort((z[li], lab[li]))]
        st_ = np.searchsorted(lab[lcs], np.arange(nlake)); en_ = np.searchsorted(lab[lcs], np.arange(nlake), side="right")
        for k in big:
            cells = lcs[st_[k]:en_[k]]
            cap = max(20000.0, 0.3 * area[k]) * (0.7 + 0.6 * rng.random())
            cum = np.cumsum(cell_m2[cells]) / 1e6
            m = int(np.searchsorted(cum, cap))
            if m < len(cells):
                silt[cells[m:]] = True
                z[cells[m:]] = zf[cells[0]] + 0.3
        del lk, li, lcs
        zf, lab, nlake, rec, dist, out_cell, lakecell, net_e, lake_evap, qin, full = settle(z)
        log(f"lakes: {int(undo.sum())} overflowing restored basins back to plains, {int(fill.sum())} river lakes "
            f"filled, {len(big)} big lakes silted; "
            f"{nlake} depressions, {int(full.sum())} overflow, {int((~full).sum())} terminal")
    del B
    rec1, dist1, out1 = rec, dist, out_cell
    del rec, dist
    fixed = np.full(nlake, -1.0)

    # terminal lakes shrink until evaporation balances inflow. Routing changes once
    # terminal lakes become sinks, so status and size are iterated to a fixed point.
    li = np.nonzero(lab >= 0)[0]
    lc = li[np.lexsort((z[li], lab[li]))]
    del li
    starts = np.searchsorted(lab[lc], np.arange(nlake))
    ends = np.searchsorted(lab[lc], np.arange(nlake), side="right")
    e_per_m2 = np.where(lakecell, np.maximum(Ew - P_ann, 1.0) / 1000 / SEC, 0)
    spill = np.full(nlake, np.nan)
    for k in range(nlake):
        if ends[k] > starts[k]:
            spill[k] = zf[lc[starts[k]]]
    del zf
    # pass 1 settled every depression in upstream-to-downstream order; now size
    # the terminal lakes and send the flow on their dry floors down to the water
    water = np.zeros(N, bool)
    level = np.full(N, np.nan, np.float32)
    term_water = np.zeros(N, bool)
    lake_info = []
    for k in range(nlake):
        cells = lc[starts[k]:ends[k]]
        if len(cells) == 0:
            continue
        if full[k]:
            water[cells] = True
            level[cells] = spill[k]
            lake_info.append((k, True, float(spill[k]), cells))
            continue
        cum_e = np.cumsum(e_per_m2[cells] * cell_m2[cells])
        m = int(np.searchsorted(cum_e, qin[k]))
        if m == 0:
            # smaller than a cell: a seasonal pool / salt pan at the lowest point
            term_water[cells[0]] = True
            lake_info.append((k, False, float(z[cells[0]]), cells[:0]))
            continue
        wc = cells[:m]
        lvl = float(z[cells[m]]) if m < len(cells) else float(spill[k])
        lvl = min(max(lvl, float(z[wc].max()) + 0.5), float(spill[k]))
        water[wc] = True
        term_water[wc] = True
        level[wc] = lvl
        lake_info.append((k, False, lvl, wc))
    sink = ocean | term_water
    zr2 = erosion.priority_flood_w(z, sink, pad, n, np.float32(1e-4) * wflat)
    del wflat
    rec2, dist2 = erosion.receivers(zr2, sink, pad, n)
    tdep = lakecell & ~full[np.maximum(lab, 0)]
    rec = np.where(tdep, rec2, rec1)
    dist = np.where(tdep, dist2, dist1)
    del rec2, dist2, rec1, dist1
    tdep_out = tdep & (lab[rec] != lab) & ~ocean[rec]
    rec = np.where(tdep_out, np.arange(N), rec)                  # basin-floor cells routed out: local sinks
    stack = erosion.stack_order(rec)
    if len(stack) != N:
        cyc = np.ones(N, bool); cyc[stack] = False
        log(f"warning: {int(cyc.sum())} cells in routing cycles, made sinks")
        rec = np.where(cyc, np.arange(N), rec)
        stack = erosion.stack_order(rec)
    openlake = water & ~term_water
    lake_out = np.full(N, -1, np.int64)
    ok = (out1 >= 0) & full
    lake_out[out1[ok]] = np.nonzero(ok)[0]
    net_open = np.where(openlake, net_e, 0)
    lake_evap_o = np.bincount(lab[openlake], weights=net_open[openlake], minlength=nlake)
    q_loc = np.where(land & ~water, runoff / 1000 * cell_m2 / SEC, 0.0)
    loss = np.where(land & ~water, 0.05 * aridity, 0.0) * (cell_km / 6.0)
    qin2 = np.zeros(nlake)
    Q = hydro.route(stack, rec, q_loc, loss, lake_out, lake_evap_o, qin2, fixed, np.zeros(nlake), np.zeros(nlake))
    lake_in = np.where(full, qin2, qin)
    lake_evap = lake_evap_o
    qin = qin2
    dist_m = dist * cell_km * 1000
    lake_outflow = np.maximum(qin - lake_evap, 0)
    A_geo = erosion.accumulate(stack, rec, np.where(ocean, 0, cell_m2))
    lost = hydro.lost_water(stack, rec, q_loc, loss)
    G = erosion.accumulate(stack, rec, lost)                   # groundwater following the land
    log(f"lake water: {float(cell_m2[water].sum() / 1e6):.0f} km2 "
        f"(terminal {float(cell_m2[term_water & water].sum() / 1e6):.0f} km2); discharge max {Q.max():.0f} m3/s")
    del q_loc, loss, lost, net_open
    # monthly regimes (lakes buffer: open-lake outflow held at its annual value)
    qmin = np.full(N, np.inf)
    qmax = np.zeros(N)
    dry_months = np.zeros(N, np.int8)
    peak_m = np.zeros(N, np.int8)
    # seasonal swing passed through a lake shrinks with its size (storage)
    lake_km2 = np.bincount(lab[water], weights=cell_m2[water], minlength=nlake) / 1e6
    lake_alpha = np.clip(1.0 / (1.0 + lake_km2 / 4000.0), 0.04, 1.0)
    for m in range(12):
        ql = np.zeros(N); ql[idx] = Rm[m] / 1000 * cell_m2[idx] / hydro.SEC_MONTH
        ql[water] = 0
        ar_m = np.zeros(N); ar_m[idx] = np.clip(1 - Pf[m] / np.maximum(PET[m], 1), 0, 1)
        lm = np.where(land & ~water, 0.05 * ar_m, 0.0) * (cell_km / 6.0)
        Qm = hydro.route(stack, rec, ql, lm, lake_out, lake_evap, np.zeros(nlake), lake_outflow,
                         lake_in, lake_alpha)
        np.minimum(qmin, Qm, out=qmin)
        better = Qm > qmax
        peak_m[better] = m
        np.maximum(qmax, Qm, out=qmax)
        dry_months += (Qm < np.maximum(0.05 * Q, 0.01)).astype(np.int8)
    del Rm, Pf, PET
    log("monthly regimes")

    # ------------------------------------------------------------ 5. river network
    A_cells = A_geo / np.median(cell_m2)
    icy = (ice == 1) | (ice == 2)
    ch = land & ~water & ~icy & (((A_cells >= 24) & (Q >= 0.4)) | (A_cells >= 160))
    regime = np.zeros(N, np.uint8)
    regime[ch] = 1
    regime[ch & (dry_months >= 2)] = 2
    # ephemeral (wadi / arroyo): dry most of the year, or a trickle in a dry climate; tiny
    # creeks in humid country are seasonal, not wadis
    regime[ch & ((dry_months >= 8) | ((Q < 0.4) & (aridity > 0.5)))] = 3
    order = hydro.strahler(stack, rec, ch, water)
    rid, s_mouth = hydro.mainstems(stack, rec, ch, Q, dist_m)
    log(f"channels: {int(ch.sum())} cells, max Strahler order {int(order.max())}")

    # deltas: big rivers on low coasts get distributary fans
    rec_ocean = ch & ocean[rec]
    mouths = np.nonzero(rec_ocean & (Q > 5000))[0]
    relief7 = ndi.maximum_filter(np.maximum(h4, 0).reshape(shape), size=(1, 7, 7)).reshape(-1)
    coastnear = ndi.maximum_filter((coast == 5).reshape(shape), size=(1, 5, 5)).reshape(-1)
    # main-stem upstream pointer: the donor with the largest discharge
    best = np.full(N, -1, np.int64)
    chi = np.nonzero(ch)[0]
    r_ = rec[chi]
    okr = ch[r_] & (r_ != chi)
    srt = np.lexsort((Q[chi[okr]], r_[okr]))
    best[r_[okr][srt]] = chi[okr][srt]                          # last (largest Q) wins
    land_xyz_coast = np.nonzero(land & ndi.binary_dilation(ocean.reshape(shape), np.ones((1, 3, 3))).reshape(-1))[0]
    ctree = cKDTree(xyz[land_xyz_coast])
    extra = []            # (xyz polyline, Q, flags, rid)
    features = []
    cut = np.zeros(N, bool)
    n_delta = 0
    for c in mouths[np.argsort(-Q[mouths])]:
        if n_delta >= 60:
            break
        if not (coastnear[c] or (relief7[c] < 120 and Q[c] > 8000)):
            continue
        L = 16.0 * (Q[c] / 1000.0) ** 0.45
        path = [c]
        x = c
        while best[x] >= 0 and len(path) * cell_km < L * 1.2:
            nx = best[x]
            if z[nx] > 25 + 0.15 * len(path) * cell_km:
                break
            path.append(nx)
            x = nx
        if len(path) < 3:
            continue
        apex = path[-1]
        Lk = len(path) * cell_km
        mdir = xyz[c] - xyz[apex]
        cand_i = ctree.query_ball_point(xyz[apex], 1.3 * Lk / R)
        if len(cand_i) < 3:
            continue
        cc = land_xyz_coast[cand_i]
        v = xyz[cc] - xyz[apex]
        cosang = (v @ mdir) / (np.linalg.norm(v, axis=1) * np.linalg.norm(mdir) + 1e-12)
        cc = cc[(cosang > 0.55) & (z[cc] < 30)]
        if len(cc) < 3:
            continue
        k = int(np.clip(round(2 + 1.5 * np.log2(Q[c] / 1000.0)), 3, 9))
        pick = [int(np.argmin(np.linalg.norm(xyz[cc] - xyz[c], axis=1)))]
        dmin = np.linalg.norm(xyz[cc] - xyz[cc[pick[0]]], axis=1)
        for _ in range(k - 1):
            j = int(np.argmax(dmin))
            if dmin[j] * R < 0.25 * Lk:
                break
            pick.append(j)
            dmin = np.minimum(dmin, np.linalg.norm(xyz[cc] - xyz[cc[j]], axis=1))
        tg = xyz[cc[pick]]
        # push each leaf half a cell out to sea
        tg = tg + (tg - xyz[apex]) / np.linalg.norm(tg - xyz[apex], axis=1, keepdims=True) * (0.5 * cell_km / R)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        for pts, q in _fan(xyz[apex], tg, Q[apex], rng, R):
            extra.append((pts, q, F_DISTRIB, int(rid[apex])))
        cut[path[:-1]] = True
        n_delta += 1
        features.append(("delta", int(apex), {"Q": round(float(Q[c])), "channels": len(pick),
                                              "length_km": round(Lk)}))
    ch_draw = ch & ~cut
    log(f"deltas: {n_delta}")

    # deltas into large endorheic seas (Volga into the Caspian): only where a big river
    # reaches a terminal lake of >= 5,000 km2; small closed lakes and dry pans get none
    n_inland = 0
    inland_w = np.zeros(N, bool)
    ends_term = np.nonzero(ch & term_water[rec] & (Q > 300))[0]
    used_basins = set()
    for c in ends_term[np.argsort(-Q[ends_term])]:
        if n_inland >= 16:
            break
        k0 = lab[rec[c]]
        if k0 < 0 or k0 in used_basins or lake_km2[k0] < 5000:
            continue
        L = 16.0 * (Q[c] / 1000.0) ** 0.45
        path = [c]
        x = c
        while best[x] >= 0 and len(path) * cell_km < L:
            nx = best[x]
            if zr2[nx] - zr2[c] > 8 + 0.4 * len(path) * cell_km:
                break
            path.append(nx)
            x = nx
        if len(path) < 3:
            continue
        apex = path[-1]
        Lk = len(path) * cell_km
        basin_cells = lc[starts[k0]:ends[k0]]
        wcells = basin_cells[water[basin_cells]]
        if len(wcells) < 4:
            continue
        mdir = xyz[c] - xyz[apex]
        v = xyz[wcells] - xyz[apex]
        dd = np.linalg.norm(v, axis=1)
        cosang = (v @ mdir) / (dd * np.linalg.norm(mdir) + 1e-12)
        dd = dd * R
        near = wcells[(cosang > 0.55) & (dd < dd.min() + 0.6 * Lk)]
        if len(near) < 3:
            continue
        k = int(np.clip(round(2 + 1.5 * np.log2(max(Q[c], 500) / 1000.0)), 2, 7))
        pick = [int(np.argmin(np.linalg.norm(xyz[near] - xyz[c], axis=1)))]
        dmin = np.linalg.norm(xyz[near] - xyz[near[pick[0]]], axis=1)
        for _ in range(k - 1):
            j = int(np.argmax(dmin))
            if dmin[j] * R < 0.25 * Lk:
                break
            pick.append(j)
            dmin = np.minimum(dmin, np.linalg.norm(xyz[near] - xyz[near[j]], axis=1))
        for pts, q in _fan(xyz[apex], xyz[near[pick]], Q[apex], rng, R):
            extra.append((pts, q, F_DISTRIB, int(rid[apex])))
        ch_draw[path[:-1]] = False
        used_basins.add(k0)
        n_inland += 1
        features.append(("delta", int(apex), {"Q": round(float(Q[c])), "channels": len(pick),
                                              "length_km": round(Lk), "into": "endorheic sea"}))
    log(f"endorheic-sea deltas: {n_inland}")

    # karst: small rivers sink into the limestone and rise again at springs
    karst = landform == 2
    kflag = ch_draw & karst & (order <= 2)
    sinks = np.nonzero(ch & ~karst & karst[rec] & (Q > 0.5))[0]
    springs = np.nonzero(ch & karst & ~karst[rec] & (Q > 1.0))[0]
    for c in springs[_nms(Q[springs], xyz[springs], 120, R, 120)] if len(springs) else []:
        features.append(("karst spring", int(c), {"Q": round(float(Q[c]), 1)}))
    for c in sinks[_nms(Q[sinks], xyz[sinks], 150, R, 60)] if len(sinks) else []:
        features.append(("sinking river", int(c), {"Q": round(float(Q[c]), 1)}))

    # links (cell paths) -> vertices
    ndon = hydro.count_channel_donors(rec, ch_draw)
    lcells, loffs = hydro.trace_links(stack, rec, ch_draw, ndon)
    log(f"links: {len(loffs) - 1}, vertices {len(lcells)}")

    # ------------------------------------------------------------ 6. waterfalls
    drop = np.where(ch, zr2 - zr2[rec], 0)
    dn = drop[rec]
    upd = np.where(best >= 0, drop[np.maximum(best, 0)], 0)
    knick = ch & (Q > 1.0) & (drop > 110) & (drop > 1.8 * 0.5 * (dn + upd)) & ~water[rec]
    shield = (prov == 8) | (prov == 11) | (prov == 6)
    catar = ch & (Q > 400) & (drop > 35) & (drop <= 110) & shield & (drop > 1.5 * 0.5 * (dn + upd))
    kc = np.nonzero(knick)[0]
    for c in kc[_nms(np.sqrt(Q[kc]) * drop[kc], xyz[kc], 60, R, 400)] if len(kc) else []:
        features.append(("waterfall", int(c), {"Q": round(float(Q[c]), 1), "drop_m": int(drop[c])}))
    cc_ = np.nonzero(catar)[0]
    for c in cc_[_nms(Q[cc_] * drop[cc_], xyz[cc_], 200, R, 80)] if len(cc_) else []:
        features.append(("cataract", int(c), {"Q": round(float(Q[c])), "drop_m": int(drop[c])}))

    # oases: desert ground where water lost by rivers upslope comes back up
    desert = land & (P_ann < 250) & (T_ann > 8) & ~water
    oc = np.nonzero(desert & (G > 0.4) & ((slope_flat := (zr2 - zr2[rec]) < 15) | term_water[rec]))[0]
    for c in oc[_nms(G[oc], xyz[oc], 90, R, 160)] if len(oc) else []:
        features.append(("oasis", int(c), {"groundwater_m3s": round(float(G[c]), 1)}))
    # hot springs and geyser fields: volcanic arcs and hotspots
    hot = np.nonzero(land & ((prov == 4) | (prov == 10)) & ~icy)[0]
    if len(hot):
        sc = rng.random(len(hot))
        for c in hot[_nms(sc, xyz[hot], 260, R, 120)]:
            features.append(("hot springs", int(c), {}))
    log("features")

    # ------------------------------------------------------------ 7. lakes by origin
    lake_type = np.zeros(N, np.uint8)
    glac_ = (lgm == 1) | (lgm == 2)
    volc = (prov == 4) | (prov == 10)
    lagoon_coast = (coast == 7)
    lagoon_near = ndi.maximum_filter(lagoon_coast.reshape(shape), size=(1, 5, 5)).reshape(-1)
    fp_lake_zone = None
    lakes_out = []
    for k, isfull, lvl, cells in lake_info:
        if len(cells) == 0:
            continue
        a = float(cell_m2[cells].sum() / 1e6)
        depth = float(lvl - z[cells].min())
        if not isfull:
            t = 5
        elif rift[cells].mean() > 0.4:
            t = 2
        elif glac_[cells].mean() > 0.5:
            t = 1
        elif volc[cells].mean() > 0.5 and a < 600:
            t = 3
        elif volc[cells].mean() > 0.3:
            t = 9
        elif lagoon_near[cells].mean() > 0.5 and depth < 30:
            t = 8
        elif perma[cells].mean() > 0.5 and depth < 25:
            t = 6
        elif depth < 15 and monsoon[cells].mean() > 0.5:
            t = 7
        else:
            t = 4
        lake_type[cells] = t
        c0 = cells[np.argmin(z[cells])]
        lakes_out.append({"id": int(k), "type": LAKE_TYPES[t], "area_km2": round(a), "level_m": round(lvl),
                          "max_depth_m": round(depth), "lat": round(float(lat[c0]), 2), "lon": round(float(lon[c0]), 2),
                          "inflow_m3s": round(float(lake_in[k]), 1),
                          "outflow_m3s": round(float(lake_outflow[k]), 1), "open": bool(isfull)})
    # dry floors of terminal basins: salt pans / playas
    playa = np.zeros(N, bool)
    for k, isfull, lvl, cells in lake_info:
        if isfull or len(cells):
            continue                   # a basin holding a lake keeps it: pans are dry beds
        allc = lc[starts[k]:ends[k]]
        if len(allc) == 0:
            continue
        # salt pans only on the lowest floor of truly arid closed basins (Uyuni ~10,000 km2,
        # Lake Eyre ~9,700 km2): the flat floor (within ~4 m of the bottom), at most 20,000 km2
        # (and warm enough to evaporate brine to a crust: cold deserts keep their lakes)
        if aridity[allc].mean() <= 0.7 or PETa[allc].mean() < 800:
            continue
        zmax = float(z[allc].min()) + 4.0
        dry = allc[(z[allc] <= zmax) & ~water[allc]]
        if len(dry) == 0:
            continue
        # a pan covers a few percent of its closed basin; small hollows get none
        basin_km2 = float(cell_m2[allc].sum()) / 1e6
        if basin_km2 < 1500:
            continue
        dry = dry[np.argsort(z[dry])]
        cap = np.searchsorted(np.cumsum(cell_m2[dry]) / 1e6, min(20000.0, 0.10 * basin_km2)) + 1
        playa[dry[:cap]] = True
    lake_type[playa & ~water] = 10
    log(f"lakes classified: {len(lakes_out)}")

    # ------------------------------------------------------------ 8. wetlands
    Wd = hydraulic_width(Q)
    fp_r = np.where(ch & (Q > 30), 0.12 * np.sqrt(Q) * (1 + 1.5 * np.clip(1 - aridity, 0, 1)), 0)   # km
    fp_r = np.where(fp_r > 0, np.maximum(fp_r, 0.6 * cell_km), 0)
    fd, fsrc = floodplain_spread(fp_r, np.where(ocean, -1e9, zr2), pad, n, cell_km, 12.0)
    floodplain = np.isfinite(fd) & land & ~water
    zr6 = zr2.reshape(shape)
    rel5 = (ndi.maximum_filter(zr6, size=(1, 5, 5)) - ndi.minimum_filter(zr6, size=(1, 5, 5))).reshape(-1)
    slope = np.where(land, np.maximum(zr2 - zr2[rec], 0) / dist_m, 0)
    flat = land & (rel5 < 45) & (slope < 4e-4)
    surplus = P_ann - PETa
    wet = np.zeros(N, np.uint8)
    T = T_ann
    tropical = np.isin(kname, ["Af", "Am"])
    seasonal = np.isin(kname, ["Aw", "BSh", "Cwa", "Cwb"]) | (monsoon == 1)
    wn = noise.fbm(xyz.astype(np.float32), 18.0, 3, 2.0, 0.5, 961.0, perm, False)
    lowland = land & (h4 < 350)
    # flats away from rivers
    wet[flat & lowland & tropical & (surplus > 300) & (wn > 0.0)] = 2
    wet[flat & lowland & (T > 8) & (T <= 20) & (surplus > 250) & (wn > 0.15)] = 3
    wet[flat & (T > -4) & (T <= 8) & (surplus > 150) & (wn > -0.1) & (glac_ | (prov == 8) | (prov == 9))] = 4
    wet[flat & (T > -4) & (T <= 8) & (surplus > 150) & (A_cells > 8) & (wet == 4) & (wn > 0.25)] = 5
    wet[flat & (perma > 0) & (h4 < 450) & ~icy & (wn > -0.25)] = 6
    # floodplains by climate
    wet[floodplain & (wet == 0)] = 1
    wet[floodplain & tropical] = 2
    wet[floodplain & ~tropical & (aridity > 0.5) & (rel5 < 25)] = 3          # reed beds along desert rivers
    # lake margins: reeds in the warm, bog in the cold
    shore = (ndi.binary_dilation(water.reshape(shape), np.ones((1, 3, 3))).reshape(-1)) & land & ~water & flat
    wet[shore & (T > 6) & (wet == 0)] = 3
    wet[shore & (T <= 6) & (T > -4) & (wet == 0)] = 4
    wet[inland_w & land & ~water] = 7
    wet[silt & ~water & (wet == 0)] = np.where(tropical, 2, 3)[silt & ~water & (wet == 0)]   # silted lake margins
    # delta plains
    if extra:
        dpts = np.concatenate([e[0] for e in extra if e[2] & F_DISTRIB and not e[2] & F_INLAND] or [np.zeros((0, 3))])
        if len(dpts):
            near = cKDTree(dpts).query(xyz, distance_upper_bound=3 * cell_km / R)[0]
            dz = land & np.isfinite(near) & (h4 < 30)
            wet[dz] = np.where(tropical[dz], 2, 11)
    sm_coast = land & np.isin(coast, [6, 7, 8]) & (T > -2) & (T < 20)
    wet[sm_coast] = 8
    wet[land & (coast == 9)] = 10
    wet[playa & ~water] = 9
    wet[water | icy] = 0
    log("wetlands")

    # ------------------------------------------------------------ 9. vectors
    # channel form along the network (drawn by the viewer at deep zoom), on
    # channel cells only (memory)
    del wn, shore, sm_coast, lowland, surplus, fd, fsrc, zr6, flat, slope, tropical
    ci = np.nonzero(ch)[0]
    pos = np.full(N, -1, np.int32); pos[ci] = np.arange(len(ci), dtype=np.int32)
    r1 = rec[ci]; r2 = rec[r1]; r3 = rec[r2]; r4 = rec[r3]
    d4 = dist_m[ci] + dist_m[r1] + dist_m[r2] + dist_m[r3]
    Sv = np.maximum(np.maximum(zr2[ci] - np.maximum(zr2[r4], 0), 0) / np.maximum(d4, 1), 2e-6)
    del r2, r3, r4, d4
    mtn = np.isin(prov, [4, 5, 6, 10, 11]) | glac_
    mt_up = (erosion.accumulate(stack, rec, np.where(mtn, cell_m2, 0.0))[ci] / np.maximum(A_geo[ci], 1))
    del mtn
    conf = np.clip((rel5[ci] - 120) / 480, 0, 1) * np.clip(np.log10(Sv / 2e-4) / 1.3, 0, 1)
    Qc = np.maximum(Q[ci], 0.05)
    BI = Sv / (0.013 * Qc ** -0.44) * (0.5 + 1.1 * mt_up)          # Leopold-Wolman braiding threshold
    braid = np.clip((BI - 1.0) / 1.5, 0, 1) * (1 - 0.8 * conf)
    braid = np.where((regime[ci] == 3) & (aridity[ci] > 0.6), np.maximum(braid, 0.55), braid)   # dry wadi beds
    anab = np.clip(np.log10(Qc / 800) / 1.3, 0, 1) * np.clip((2.5e-4 - Sv) / 1.5e-4, 0, 1) * (1 - braid) * (1 - conf)
    gentle = np.clip(1 - BI / 1.2, 0, 1)
    rh = ((rid[ci].astype(np.int64) * 2654435761) % 1000) / 1000.0
    theta = (10 + 78 * gentle * (1 - conf) * (1 - 0.85 * braid) * (1 - 0.45 * anab)) * (0.7 + 0.5 * rh)
    rp = pos[r1]
    ok_ = rp >= 0
    rpc = np.where(ok_, rp, 0)
    for _ in range(3):                                         # blend along the network
        theta = np.where(ok_, 0.5 * theta + 0.5 * theta[rpc], theta)
        braid = np.where(ok_, 0.5 * braid + 0.5 * braid[rpc], braid)
        anab = np.where(ok_, 0.5 * anab + 0.5 * anab[rpc], anab)
    theta = np.clip(theta, 5, 105)
    fpw = 2 * fp_r[ci] * (1 - 0.85 * conf)                     # floodplain width (km)
    # meander (chord) wavelength along the valley ~ 12 channel widths; sinuosity lengthens
    # the path, not the wavelength (Leopold & Wolman 1960; Williams 1986)
    lam_c = 12 * np.maximum(hydraulic_width(Qc), 1.0)
    lam_f = np.ones(N, np.float32); lam_f[ci] = lam_c
    phase = _phase(stack, rec, ch, rid, dist_m, lam_f)[ci].astype(np.float32)
    del lam_f, gentle, BI, Qc, rp, rpc, ok_, r1, mt_up
    coast_mouth = np.isin(coast, [3, 6])                       # ria / estuary coasts
    F_ESTUARY = 64

    def u8(v, scale):
        return np.clip(np.round(v * scale), 0, 255).astype(np.uint8)

    def vert_lonlat(cells):
        return np.stack([lon[cells], lat[cells]], 1).astype(np.float32)

    V, VQ, VS, VA, offs, L_order, L_flags, L_rid, L_end = [], [], [], [], [0], [], [], [], []
    VP, VF = [], []                                            # phase; form bytes
    nv = 0
    for i in range(len(loffs) - 1):
        cells = lcells[loffs[i]:loffs[i + 1]]
        if len(cells) < 2:
            continue
        head = cells[0]
        qv = Q[cells].astype(np.float32)
        # the end vertex (junction / mouth) keeps this link's own flow for width
        qv[-1] = qv[-2]
        fl = 0
        rg = regime[cells[:-1]].max() if len(cells) > 1 else regime[head]
        rg_min = regime[cells[:-1]].min()
        if rg_min == 3:
            fl |= F_EPHEMERAL
        elif rg_min == 2:
            fl |= F_SEASONAL
        if kflag[cells[:-1]].all():
            fl |= F_KARST
        if ocean[cells[-1]] and coast_mouth[cells[-2]] and Q[cells[-2]] > 200:
            fl |= F_ESTUARY
        V.append(vert_lonlat(cells))
        VQ.append(qv)
        cf = pos[cells]; cf[-1] = cf[-2]
        cf = np.maximum(cf, 0)
        ph = phase[cf].copy()
        ph[-1] = ph[-2] - dist_m[cells[-2]] / max(float(lam_c[cf[-2]]), 1.0)
        VP.append(ph)
        VF.append(np.stack([u8(theta[cf], 1), u8(braid[cf], 255), u8(anab[cf], 255), u8(fpw[cf], 4),
                            u8(np.log10(Sv[cf]) + 6, 40), u8(conf[cf], 255)], 1))
        VS.append((s_mouth[cells] / 1000).astype(np.float32))
        va = (A_geo[cells] / 1e6).astype(np.float32)
        va[-1] = va[-2]
        VA.append(va)
        nv += len(cells)
        offs.append(nv)
        L_order.append(int(order[cells[-2]]))
        L_flags.append(fl)
        L_rid.append(int(rid[head]))
        L_end.append(int(rid[cells[-1]]) if ch[cells[-1]] else -1)
    for pts, q, fl, r_ in extra:
        la_, lo_ = sphere.xyz_to_latlon(pts)
        V.append(np.stack([lo_, la_], 1).astype(np.float32))
        VQ.append(np.full(len(pts), q, np.float32))
        VS.append(np.linspace(0, np.linalg.norm(pts[-1] - pts[0]) * R, len(pts)).astype(np.float32))
        VA.append(np.full(len(pts), q / 0.01, np.float32))
        sv_ = VS[-1] * 1000
        VP.append((sv_ / (11 * max(float(hydraulic_width(q)), 1.0) * 0.8)).astype(np.float32))
        VF.append(np.tile(np.array([[35, 25, 40, 8, 80, 0]], np.uint8), (len(pts), 1)))
        nv += len(pts)
        offs.append(nv)
        L_order.append(0)
        L_flags.append(fl)
        L_rid.append(r_)
        L_end.append(-1)
    verts = np.concatenate(V)
    log(f"river vectors: {len(offs) - 1} lines, {nv} vertices")

    # ------------------------------------------------------------ 10. stats & save
    mouth_cells = np.nonzero(ch & (ocean[rec] | term_water[rec] | (rec == np.arange(N))))[0]
    rid_len = {}
    smax_ = ndi.maximum(s_mouth, rid, index=np.unique(rid[ch])) if ch.any() else []
    for r_, sm in zip(np.unique(rid[ch]), smax_):
        rid_len[int(r_)] = float(sm)
    s_all = _flow_length(stack, rec, dist_m)
    outlet_ = _outlets(stack, rec)
    longest = np.zeros(N)
    np.maximum.at(longest, outlet_, s_all)
    rivers = []
    seen_r = set()
    sys_mouths = np.nonzero(land & (ocean[rec] | term_water[rec]) & (Q > 50))[0]
    for c in sys_mouths[np.argsort(-Q[sys_mouths])][:400]:
        key = int(lab[rec[c]]) if term_water[rec[c]] else -2 - int(outlet_[c])
        if key in seen_r or len(rivers) >= 40:
            continue
        seen_r.add(key)
        rivers.append({"rid": int(rid[c]), "Q_m3s": round(float(Q[c])), "basin_Mkm2": round(float(A_geo[c] / 1e12), 3),
                       "length_km": round(float(longest[outlet_[c]]) / 1000),
                       "mouth_lat": round(float(lat[c]), 2), "mouth_lon": round(float(lon[c]), 2),
                       "ends_in": "sea" if ocean[rec[c]] else "terminal lake",
                       "Q_low": round(float(qmin[c])), "Q_high": round(float(qmax[c])),
                       "peak_month": int(peak_m[c]) + 1,
                       "max_order": int(order[c])})
    endo = np.zeros(N, bool)
    # endorheic area: cells whose flow ends in a terminal lake
    tcells = np.nonzero(term_water)[0]
    basin_id = np.full(N, -1, np.int64)
    landA = cell_m2[land].sum()
    # walk the stack downstream-first: each cell inherits its receiver's terminal flag
    endo_f = np.zeros(N, bool)
    endo_f[tcells] = True
    outlet = _outlets(stack, rec)
    endo_f |= term_water[outlet]
    runoff_tot = float((runoff * cell_m2)[land].sum() / 1e12)        # km3/yr
    wet_share = {WETLANDS[k]: round(float(cell_m2[wet == k].sum() / landA), 4) for k in range(1, len(WETLANDS))}
    lakes_out.sort(key=lambda d: -d["area_km2"])
    st = {
        "stage": "s06_hydrology",
        "runoff_km3_per_yr": round(runoff_tot),
        "land_runoff_mean_mm": round(float((runoff * cell_m2)[land].sum() / landA)),
        "land_aet_mean_mm": round(float((AETa * cell_m2)[land].sum() / landA)),
        "endorheic_land_fraction": round(float(cell_m2[endo_f & land].sum() / landA), 4),
        "lake_area_km2": round(float(cell_m2[water].sum() / 1e6)),
        "lake_count": len(lakes_out),
        "terminal_lake_area_km2": round(float(cell_m2[water & term_water].sum() / 1e6)),
        "playa_area_km2": round(float(cell_m2[playa & ~water].sum() / 1e6)),
        "channel_cells": int(ch.sum()), "max_strahler": int(order.max()),
        "regime_share_of_channels": {REGIMES[k]: round(float((regime[ch] == k).mean()), 3) for k in (1, 2, 3)},
        "wetland_land_fraction": wet_share,
        "wetland_total_fraction": round(float(cell_m2[(wet > 0)].sum() / landA), 4),
        "floodplain_fraction": round(float(cell_m2[floodplain].sum() / landA), 4),
        "deltas": n_delta, "inland_deltas": n_inland,
        "features": {k: sum(1 for f in features if f[0] == k) for k in FEATURE_KINDS},
        "largest_rivers": rivers[:25],
        "largest_lakes": lakes_out[:25],
        "seconds": round(time.time() - t0, 1),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    zsave = np.where(land & ~water, np.maximum(z, 1.0), z).astype(np.float32)
    np.save(OUT / "elevation.npy", zsave.reshape(shape))
    np.save(OUT / "ocean.npy", ocean.reshape(shape))
    lv = np.where(water, level, np.nan).astype(np.float32)
    np.save(OUT / "lake_level.npy", lv.reshape(shape))
    np.save(OUT / "lake_type.npy", lake_type.reshape(shape))
    np.save(OUT / "lake_id.npy", np.where(water, lab, -1).astype(np.int32).reshape(shape))
    np.save(OUT / "wetland.npy", wet.reshape(shape))
    np.save(OUT / "floodplain.npy", floodplain.reshape(shape))
    np.save(OUT / "discharge_m3s.npy", Q.astype(np.float32).reshape(shape))
    np.save(OUT / "regime.npy", regime.reshape(shape))
    np.save(OUT / "runoff.npy", runoff.astype(np.float32).reshape(shape))
    np.save(OUT / "pet.npy", PETa.reshape(shape))
    np.save(OUT / "aet.npy", AETa.reshape(shape))
    np.save(OUT / "snow_max.npy", SWE.astype(np.float16).reshape(shape))
    np.save(OUT / "groundwater.npy", G.astype(np.float32).reshape(shape))
    np.save(OUT / "endorheic.npy", (endo_f & land).reshape(shape))
    np.save(OUT / "basin.npy", np.where(land, outlet, -1).astype(np.int32).reshape(shape))
    np.save(OUT / "peak_month.npy", np.where(ch, peak_m, -1).astype(np.int8).reshape(shape))
    np.savez_compressed(OUT / "rivers.npz", verts=verts, q=np.concatenate(VQ), s=np.concatenate(VS), a=np.concatenate(VA),
                        phase=np.concatenate(VP), form=np.concatenate(VF),
                        offs=np.array(offs, np.int64), order=np.array(L_order, np.uint8),
                        flags=np.array(L_flags, np.uint8), rid=np.array(L_rid, np.int32), end_rid=np.array(L_end, np.int32))
    feats = [{"kind": k, "lat": round(float(lat[c]), 3), "lon": round(float(lon[c]), 3), **p} for k, c, p in features]
    (OUT / "features.json").write_text(json.dumps(feats))
    (OUT / "lakes.json").write_text(json.dumps(lakes_out))
    (OUT / "stats.json").write_text(json.dumps(st, indent=2))
    log("saved")
    return st
