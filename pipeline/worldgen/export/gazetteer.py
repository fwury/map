"""Gazetteer: the named geographic features of the world, for map labels and the
encyclopedia.

Pulls labelled features out of the stage grids:

* water bodies: oceans, seas, gulfs and bays (sea split at its straits),
  plus the large lakes and the major rivers;
* relief: mountain ranges (with their highest summits), high plateaus and
  closed (endorheic) basins;
* regions: large biome regions (deserts, rainforests, savannas, steppes,
  taiga, tundra, marshes, ice sheets);
* land: continents, large islands and island groups;
* points of interest: Stage 6/7 features (deltas, waterfalls, springs ...).

Every feature gets a stable id (kind + rounded position), a placeholder name
("Mountains", "Desert"...), a label anchor (pole of inaccessibility), and for
elongated features a label path along the long axis, so the viewer can bend
the label along a range, a lake or a river the way Apple Maps does.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from .. import sphere
from ..planet import BUILD, ROOT
import heapq
from numba import njit

ST = BUILD / "stages"

# kind -> (placeholder name, category, type shown in the encyclopedia)
KINDS = {
    "ocean": ("Ocean", "water", "Ocean"),
    "sea": ("Sea", "water", "Sea"),
    "gulf": ("Gulf", "water", "Gulf"),
    "bay": ("Bay", "water", "Bay"),
    "lake": ("Lake", "water", "Lake"),
    "salt-lake": ("Salt Lake", "water", "Salt lake"),
    "river": ("River", "water", "River"),
    "continent": ("Continent", "land", "Continent"),
    "island": ("Island", "land", "Island"),
    "islands": ("Islands", "land", "Island group"),
    "mountains": ("Mountains", "relief", "Mountain range"),
    "plateau": ("Plateau", "relief", "Plateau"),
    "basin": ("Basin", "relief", "Endorheic basin"),
    "peak": ("Peak", "poi", "Mountain summit"),
    "ice-sheet": ("Ice Sheet", "region", "Ice sheet"),
    "ice-cap": ("Ice Cap", "region", "Ice cap"),
    "desert": ("Desert", "region", "Desert"),
    "rainforest": ("Rainforest", "region", "Rainforest"),
    "savanna": ("Savanna", "region", "Savanna"),
    "steppe": ("Steppe", "region", "Steppe"),
    "taiga": ("Taiga", "region", "Boreal forest"),
    "tundra": ("Tundra", "region", "Tundra"),
    "scrubland": ("Scrubland", "region", "Scrubland"),
    "forest": ("Forest", "region", "Forest"),
    "marshes": ("Marshes", "region", "Wetland"),
    # points of interest from earlier stages
    "delta": ("Delta", "poi", "River delta"),
    "waterfall": ("Falls", "poi", "Waterfall"),
    "cataract": ("Cataract", "poi", "Cataract"),
    "hot springs": ("Hot Springs", "poi", "Hot springs"),
    "karst spring": ("Spring", "poi", "Karst spring"),
    "oasis": ("Oasis", "poi", "Oasis"),
    "sinking river": ("Sink", "poi", "Sinking river"),
    # Stage 8 volcano catalogue
    "volcano": ("Volcano", "poi", "Volcano"),
    "volcanic-field": ("Volcanic Field", "poi", "Volcanic field"),
    # Stage 8 one-of-a-kind places
    "wonder": ("Wonder", "region", "Landscape"),
    "magic": ("Magical Place", "poi", "Magical place"),
    # Stage 9 settlement sites (suggested; named and adopted in the encyclopedia)
    "city": ("City", "poi", "City"),
    "town": ("Town", "poi", "Town"),
}

PLACE_TYPE = {"landscape": "Natural wonder", "human": "Shaped landscape", "magic": "Magical place"}
# multi-code places: the codes that belong to the named one
PLACE_CODES = {46: (46, 50, 51), 56: (56, 57)}


def slug(name):
    return "".join(ch if ch.isalnum() else "-" for ch in name.lower()).strip("-").replace("--", "-")

ORIGIN = {"arc": "Subduction arc", "hotspot": "Hotspot", "seamount": "Oceanic island", "rift": "Continental rift"}

# biome region classes: kind -> (Stage 7 biome codes, minimum area km2)
BIOME_CLASSES = {
    "desert": ([11, 12, 22, 29, 35], 120_000),
    "rainforest": ([16, 20], 350_000),
    "savanna": ([14], 300_000),
    "steppe": ([10, 24], 250_000),
    "taiga": ([5], 350_000),
    "tundra": ([2, 3], 200_000),
    "scrubland": ([13], 450_000),
    "forest": ([6, 7, 8], 900_000),
    "marshes": ([19], 25_000),
}

N = 1024          # working resolution (~11 km cells)


def _down(a, how="mean"):
    """2x2 downsample of a (6, 2048, 2048) cube field."""
    a = np.asarray(a)
    if a.shape[1] == N:
        return a
    if how == "nearest":
        return a[:, ::2, ::2]
    r = a.reshape(6, N, 2, N, 2)
    return r.mean((2, 4)) if how == "mean" else r.max((2, 4))


def _fid(kind, lat, lon):
    la = f"{abs(lat):04.1f}{'n' if lat >= 0 else 's'}"
    lo = f"{abs(lon):05.1f}{'e' if lon >= 0 else 'w'}"
    return f"{kind.replace(' ', '-')}-{la}-{lo}".replace(".", "")


class Ctx:
    def __init__(self, R):
        self.R = R
        self.xyz = sphere.cube_xyz(N).reshape(-1, 3)
        la, lo = sphere.cube_latlon(N)
        self.lat, self.lon = la.ravel(), lo.ravel()
        self.area = np.tile(sphere.cube_cell_area(N, R), (6, 1, 1)).ravel()
        self.cell_km = 2 * math.pi * R / (4 * N)

    def latlon(self, p):
        p = np.asarray(p, np.float64)
        p = p / np.linalg.norm(p, axis=-1, keepdims=True)
        la, lo = sphere.xyz_to_latlon(p)
        return la, lo

    def shape(self, idx, inside=None, path=True, max_pts=24):
        """Geometry of a set of cells: area, centroid frame, long-axis length and
        width (km), label anchor (deepest interior cell), long-axis label path."""
        w = self.area[idx]
        p = self.xyz[idx]
        A = float(w.sum())
        c = (p * w[:, None]).sum(0)
        c /= np.linalg.norm(c)
        z = np.array([0.0, 0.0, 1.0]) if abs(c[2]) < 0.95 else np.array([1.0, 0.0, 0.0])
        e = np.cross(z, c); e /= np.linalg.norm(e)
        nn = np.cross(c, e)
        u = p @ e * self.R
        v = p @ nn * self.R
        mu, mv = np.average(u, weights=w), np.average(v, weights=w)
        cov = np.cov(np.stack([u - mu, v - mv]), aweights=w) if len(idx) > 2 else np.eye(2)
        ev, evec = np.linalg.eigh(cov)
        L = math.sqrt(12 * max(ev[1], 1e-6))
        W = math.sqrt(12 * max(ev[0], 1e-6))
        ax = evec[:, 1]
        if inside is not None:
            k = idx[np.argmax(inside[idx])]
        else:
            k = idx[np.argmin((u - mu) ** 2 + (v - mv) ** 2)]
        out = {"area_km2": A, "len_km": L, "width_km": W, "anchor_cell": int(k), "idx": idx}
        la, lo = self.lat[idx], self.lon[idx]
        out["bbox"] = _bbox(la, lo)
        if path and L > 1.6 * W and len(idx) > 20:
            s = (u - mu) * ax[0] + (v - mv) * ax[1]
            t = -(u - mu) * ax[1] + (v - mv) * ax[0]
            lo_, hi_ = np.percentile(s, [6, 94])
            nb = int(np.clip((hi_ - lo_) / max(W * 0.35, 1), 4, max_pts))
            edges = np.linspace(lo_, hi_, nb + 1)
            b = np.clip(np.digitize(s, edges) - 1, 0, nb - 1)
            ok = (s >= lo_) & (s <= hi_)
            cnt = np.bincount(b[ok], minlength=nb)
            tm = np.zeros(nb)
            for i in range(nb):
                m = ok & (b == i)
                if m.any():
                    tm[i] = np.median(t[m])
            sc = 0.5 * (edges[1:] + edges[:-1])
            good = cnt > 0
            sc, tm = sc[good], tm[good]
            if len(sc) >= 3:
                tm = ndi.gaussian_filter1d(tm, 1.2, mode="nearest")
                uu = mu + sc * ax[0] - tm * ax[1]
                vv = mv + sc * ax[1] + tm * ax[0]
                q = c[None, :] + (uu[:, None] * e[None, :] + vv[:, None] * nn[None, :]) / self.R
                pla, plo = self.latlon(q)
                out["path"] = np.stack([plo, pla], 1)
        return out


def _bbox(la, lo):
    lo = np.asarray(lo)
    # longitudes across the dateline: use the smaller span
    a = [float(lo.min()), float(lo.max())]
    lo2 = np.where(lo < 0, lo + 360, lo)
    b = [float(lo2.min()), float(lo2.max())]
    if b[1] - b[0] < a[1] - a[0]:
        a = [b[0] if b[0] <= 180 else b[0] - 360, b[1] if b[1] <= 180 else b[1] - 360]
    return [round(a[0], 2), round(float(la.min()), 2), round(a[1], 2), round(float(la.max()), 2)]


def _groups(lab, k):
    """Cell indices per label 1..k of a flattened label array."""
    flat = lab.ravel()
    order = np.argsort(flat, kind="stable")
    cnt = np.bincount(flat, minlength=k + 1)
    starts = np.concatenate([[0], np.cumsum(cnt)])
    return {i: order[starts[i]:starts[i + 1]] for i in range(1, k + 1) if cnt[i] > 0}


def _kmeans_split(ctx, idx, k, seed=0):
    """Split a cell set into k compact parts (k-means on unit vectors)."""
    p = ctx.xyz[idx]
    rng = np.random.default_rng(seed)
    cen = p[rng.choice(len(p), k, replace=False)]
    for _ in range(25):
        lab = np.argmax(p @ cen.T, 1)
        for j in range(k):
            m = lab == j
            if m.any():
                cc = p[m].mean(0)
                cen[j] = cc / np.linalg.norm(cc)
    lab = np.argmax(p @ cen.T, 1)
    return [idx[lab == j] for j in range(k) if (lab == j).sum() > 0]


def _smooth_mask(m, sigma, thr=0.5):
    return sphere.cube_blur(m.astype(np.float32), sigma) > thr


def _components(mask):
    lab, k = sphere.cube_label(mask)
    return lab, _groups(lab, k)


# ---------------------------------------------------------------- water bodies
def _sea_bodies(ctx, ocean, log):
    """Split the world ocean at its straits: watershed of distance-to-land from the
    deepest interior points, then merge basins joined by wide openings."""
    D = sphere.cube_edt(~ocean, pad=64).ravel()           # cells to nearest land
    D[~ocean.ravel()] = 0
    # cube neighbours (4-connected, across seams) from the padded index
    nb = _neighbours(N)

    Dc = D.reshape(6, N, N)
    mx = sphere.cube_filter(Dc, lambda m: ndi.maximum_filter(m, 21), 12).ravel()
    seeds = np.nonzero((D >= mx) & (D > 2.5) & ocean.ravel())[0]
    # one seed per plateau of equal maxima
    seeds = seeds[np.argsort(-D[seeds])]
    log(f"  sea seeds {len(seeds)}")
    lab = flood(D.astype(np.float64), ocean.ravel(), nb, seeds.astype(np.int64))
    k = len(seeds)
    peak = np.zeros(k + 1)
    np.maximum.at(peak, lab, D)
    # saddles between adjacent basins
    sad = {}
    for j in range(4):
        q = nb[:, j]
        a = lab
        b = np.where(q >= 0, lab[np.maximum(q, 0)], 0)
        m = (a > 0) & (b > 0) & (a < b)
        dv = np.minimum(D[m], D[np.maximum(q, 0)][m])
        pa, pb = a[m], b[m]
        key = pa.astype(np.int64) * (k + 1) + pb
        order = np.argsort(key)
        key, dv = key[order], dv[order]
        uk, st = np.unique(key, return_index=True)
        mxv = np.maximum.reduceat(dv, st)
        for kk, v in zip(uk, mxv):
            kk = int(kk)
            sad[kk] = max(sad.get(kk, 0.0), float(v))
    parent = list(range(k + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    gpeak = {i: peak[i] for i in range(1, k + 1)}
    pairs = {}
    for kk, v in sad.items():
        a, b = divmod(kk, k + 1)
        pairs[(a, b)] = v
    # agglomerate: merge while the strait is wide relative to the smaller basin
    import heapq
    hp = [(-v / min(gpeak[a], gpeak[b]), a, b) for (a, b), v in pairs.items()]
    heapq.heapify(hp)
    nbrs = {}
    for (a, b), v in pairs.items():
        nbrs.setdefault(a, {})[b] = v
        nbrs.setdefault(b, {})[a] = v
    THR = 0.62
    while hp:
        r, a, b = heapq.heappop(hp)
        if -r < THR:
            break
        ra, rb = find(a), find(b)
        if ra != rb and ra == a and rb == b:
            parent[rb] = ra
            gpeak[ra] = max(gpeak[ra], gpeak[rb])
            na = nbrs.setdefault(ra, {})
            for c, v in nbrs.pop(rb, {}).items():
                c = find(c)
                if c == ra:
                    continue
                na[c] = max(na.get(c, 0), v)
                nbrs[c].pop(rb, None)
                nbrs[c][ra] = na[c]
            na.pop(rb, None)
            for c, v in na.items():
                heapq.heappush(hp, (-v / min(gpeak[ra], gpeak[c]), ra, c))
        elif ra != rb:
            v = nbrs.get(ra, {}).get(rb)
            if v is not None:
                heapq.heappush(hp, (-v / min(gpeak[ra], gpeak[rb]), ra, rb))
    roots = np.array([find(i) for i in range(k + 1)])
    body = roots[lab]
    body[lab == 0] = 0
    # strait width to the neighbours (for gulf / sea / bay)
    out = {}
    for r in np.unique(body[body > 0]):
        nbv = nbrs.get(int(r), {})
        out[int(r)] = {"peak": gpeak[int(r)], "strait": max(nbv.values()) if nbv else 0.0}
    return body, out, D


@njit(cache=True)
def flood(D, ocean, nb, seeds):
    n = D.shape[0]
    lab = np.zeros(n, np.int32)
    h = [(0.0, 0, 0)]
    h.pop()
    for i in range(seeds.shape[0]):
        s = seeds[i]
        lab[s] = i + 1
        heapq.heappush(h, (-D[s], s, i + 1))
    while h:
        negd, c, l = heapq.heappop(h)
        for j in range(4):
            q = nb[c, j]
            if q >= 0 and ocean[q] and lab[q] == 0:
                lab[q] = l
                heapq.heappush(h, (-D[q], q, l))
    return lab



_NB = {}


def _neighbours(n):
    """(6n^2, 4) flat indices of the 4-neighbours of every cube cell (across seams)."""
    if n in _NB:
        return _NB[n]
    pad = 1
    idx = sphere._pad_index(n, pad)
    out = np.empty((6, n, n, 4), np.int64)
    for f, (ff, iy, ix) in enumerate(idx):
        flat = (ff.astype(np.int64) * n + iy) * n + ix
        out[f, :, :, 0] = flat[pad - 1:-pad - 1, pad:-pad]
        out[f, :, :, 1] = flat[pad + 1:, pad:-pad]
        out[f, :, :, 2] = flat[pad:-pad, pad - 1:-pad - 1]
        out[f, :, :, 3] = flat[pad:-pad, pad + 1:]
    _NB[n] = out.reshape(-1, 4)
    return _NB[n]


# ---------------------------------------------------------------- build
def build(R, log=print, unwarp=True):
    ctx = Ctx(R)
    feats = []

    def add(kind, shp, rank, facts=None, extra=None):
        k = shp["anchor_cell"]
        la, lo = float(ctx.lat[k]), float(ctx.lon[k])
        f = {"id": _fid(kind, la, lo), "kind": kind, "name": KINDS[kind][0], "type": KINDS[kind][2],
             "cat": KINDS[kind][1], "rank": round(float(rank), 3), "anchor": [lo, la],
             "area_km2": int(round(shp["area_km2"])), "len_km": int(round(shp["len_km"])),
             "width_km": int(round(shp["width_km"])), "bbox": shp["bbox"], "facts": facts or {}}
        if "path" in shp:
            f["path"] = shp["path"]
        idx = shp.get("idx")
        if idx is not None and KINDS[kind][1] in ("land", "relief", "region") and len(idx):
            lidx = idx[land.ravel()[idx]]
            if len(lidx):
                w = ctx.area[lidx]
                f["facts"]["Mean temperature"] = f"{np.average(TANN[lidx], weights=w):.0f} °C"
                f["facts"]["Annual precipitation"] = f"{np.average(PANN[lidx], weights=w):,.0f} mm"
                bc = np.bincount(BIO[lidx], weights=w, minlength=len(BIOMES))
                f["facts"]["Main vegetation"] = BIOMES[int(np.argmax(bc))]
                if kind != "continent" and CONT is not None:
                    c = np.bincount(CONT[lidx], minlength=1)
                    if c.argmax() in CONT_ID:
                        f["facts"]["Continent"] = CONT_ID[int(c.argmax())]
        if extra:
            f.update(extra)
        feats.append(f)
        return f

    elev = _down(np.load(ST / "s06" / "elevation.npy"))
    ocean = _down(np.load(ST / "s06" / "ocean.npy").astype(np.float32)) > 0.5
    ice = _down(np.load(ST / "s05" / "ice.npy"), "nearest")
    land = ~ocean
    E = elev.ravel()
    from ..stages.s07_biomes import BIOMES
    TANN = _down(np.load(ST / "s05" / "temperature.npy")).ravel()
    PANN = _down(np.load(ST / "s05" / "precip.npy")).ravel()
    BIO = _down(np.load(ST / "s07" / "biome.npy"), "nearest").ravel()
    CONT, CONT_ID = None, {}
    log("gazetteer: inputs")

    # ---- seas
    body, info, Dsea = _sea_bodies(ctx, ocean, log)
    groups = _groups(body, int(body.max()))
    inside = Dsea
    seas = []
    for r, idx in groups.items():
        A = ctx.area[idx].sum()
        if A < 12_000:
            continue
        seas.append((A, r, idx))
    seas.sort(key=lambda x: -x[0])
    for A, r, idx in seas:
        inf = info[r]
        enclosed = inf["strait"] / max(inf["peak"], 1e-6)       # 0 = closed, ~0.6 = open
        parts = [idx]
        if A > 110e6:
            parts = _kmeans_split(ctx, idx, int(round(A / 70e6)), seed=r)
        for part in parts:
            shp = ctx.shape(part, inside)
            A2 = shp["area_km2"]
            if A2 > 25e6:
                kind = "ocean"
            elif A2 > 400_000:
                kind = "sea"
            elif A2 > 60_000:
                kind = "gulf" if enclosed > 0.35 else "sea"
            else:
                kind = "bay" if enclosed > 0.3 else "sea"
            dep = -E[part]
            add(kind, shp, math.log10(A2) / 8.3,
                {"Area": f"{A2:,.0f} km²", "Mean depth": f"{dep.mean():,.0f} m", "Max depth": f"{dep.max():,.0f} m"})
    log(f"gazetteer: {sum(f['cat'] == 'water' for f in feats)} sea bodies")

    # ---- land masses
    lab, groups = _components(land)
    inside = sphere.cube_edt(~land, pad=32).ravel()
    small = np.zeros(land.size, bool)
    CONT = lab.ravel()
    order_ = sorted(groups.items(), key=lambda kv: -ctx.area[kv[1]].sum())
    for r, idx in order_:
        A = ctx.area[idx].sum()
        if A >= 4e6:
            shp = ctx.shape(idx, inside, path=False)
            k = idx[np.argmax(E[idx])]
            CONT_ID[int(r)] = _fid("continent", float(ctx.lat[shp["anchor_cell"]]), float(ctx.lon[shp["anchor_cell"]]))
            add("continent", shp, 0.95 + min(A / 1e9, 0.05), {
                "Area": f"{A:,.0f} km²", "Highest point": f"{E[k]:,.0f} m",
                "Mean elevation": f"{E[idx].mean():,.0f} m"})
        elif A >= 2_500:
            shp = ctx.shape(idx, inside)
            k = idx[np.argmax(E[idx])]
            add("island", shp, 0.35 + 0.5 * math.log10(A / 2500) / 3.2,
                {"Area": f"{A:,.0f} km²", "Highest point": f"{max(E[k], 0):,.0f} m"})
        if A < 30_000:
            small[idx] = True
    # island groups: small islands close together
    near = sphere.cube_edt(small.reshape(land.shape), pad=8) < 4.5
    glab, gg = _components(near)
    for r, idx in gg.items():
        isl = np.unique(lab.ravel()[idx][small[idx]])
        if len(isl) < 5:
            continue
        cells = idx[land.ravel()[idx]]
        shp = ctx.shape(idx, None)
        A = ctx.area[cells].sum()
        add("islands", shp, 0.45 + 0.1 * min(len(isl) / 40, 1),
            {"Islands": f"{len(isl)}", "Land area": f"{A:,.0f} km²"})
    log("gazetteer: land masses")

    # ---- lakes (from Stage 6, full resolution)
    lakes = json.loads((ST / "s06" / "lakes.json").read_text())
    lid = np.load(ST / "s06" / "lake_id.npy").ravel()
    big = [l for l in lakes if l["area_km2"] >= 1_500]
    want = np.zeros(int(lid.max()) + 2, bool)
    for l in big:
        want[l["id"]] = True
    sel = np.nonzero(want[np.maximum(lid, 0)] & (lid >= 0))[0]
    order = np.argsort(lid[sel], kind="stable")
    sel = sel[order]
    ids, st = np.unique(lid[sel], return_index=True)
    st = list(st) + [len(sel)]
    # map 2048 flat index -> 1024 flat index for the shape helper
    f_, rem = np.divmod(sel, 2048 * 2048)
    y_, x_ = np.divmod(rem, 2048)
    sel1 = (f_ * N + y_ // 2) * N + x_ // 2
    byid = {l["id"]: l for l in big}
    for i, li in enumerate(ids):
        l = byid[int(li)]
        cells = np.unique(sel1[st[i]:st[i + 1]])
        if len(cells) < 3:
            continue
        shp = ctx.shape(cells, None)
        salt = "salt" in l["type"].lower()
        shp["area_km2"] = l["area_km2"]
        f = add("salt-lake" if salt else "lake", shp, 0.3 + 0.5 * math.log10(l["area_km2"] / 1500) / 2.3, {
            "Type": l["type"], "Area": f"{l['area_km2']:,} km²", "Surface elevation": f"{l['level_m']:,} m",
            "Max depth": f"{l['max_depth_m']:,} m", "Inflow": f"{l['inflow_m3s']:,.0f} m³/s",
            "Outflow": f"{l['outflow_m3s']:,.0f} m³/s" if l["outflow_m3s"] else "none (terminal)"})
        if "path" not in f:      # roughly round lakes: label at the lake's own centre
            f["anchor"] = [l["lon"], l["lat"]]
    del lid, sel
    log(f"gazetteer: {len(ids)} lakes")

    # ---- rivers (main stems from Stage 6 vectors)
    z = np.load(ST / "s06" / "rivers.npz")
    v, offs, rid, q, s, a = z["verts"], z["offs"], z["rid"], z["q"], z["s"], z["a"]
    nl = len(rid)
    lq = np.array([q[offs[i + 1] - 1] for i in range(nl)])
    ls = np.array([s[offs[i]] for i in range(nl)])
    la_ = np.array([a[offs[i + 1] - 1] for i in range(nl)])
    stems = {}
    for i in range(nl):
        stems.setdefault(int(rid[i]), []).append(i)
    cands = []
    for r, li in stems.items():
        Lkm = float(max(ls[li]))
        Q = float(max(lq[li]))
        if Lkm < 500 or Q < 300:
            continue
        cands.append((Q * Lkm, r, li, Lkm, Q))
    cands.sort(key=lambda x: -x[0])
    for score, r, li, Lkm, Q in cands[:160]:
        li = sorted(li, key=lambda i: -ls[i])
        pts = np.concatenate([v[offs[i]:offs[i + 1]] for i in li])
        sv = np.concatenate([s[offs[i]:offs[i + 1]] for i in li])
        o = np.argsort(-sv, kind="stable")
        pts, sv = pts[o], sv[o]
        # resample every ~8 km
        keep = [0]
        for j in range(1, len(sv)):
            if sv[keep[-1]] - sv[j] >= 8 or j == len(sv) - 1:
                keep.append(j)
        pts = pts[keep]
        mid = pts[len(pts) // 2]
        f = {"id": _fid("river", float(mid[1]), float(mid[0])), "kind": "river", "name": "River", "type": "River",
             "cat": "water", "rid": int(r), "rank": round(0.25 + 0.55 * min(math.log10(score / 1.5e5) / 3.5, 1), 3),
             "anchor": [float(mid[0]), float(mid[1])], "len_km": int(Lkm), "area_km2": int(max(la_[li])),
             "bbox": _bbox(pts[:, 1], pts[:, 0]), "path": pts,
             "facts": {"Length": f"{Lkm:,.0f} km", "Discharge at mouth": f"{Q:,.0f} m³/s",
                       "Drainage basin": f"{max(la_[li]):,.0f} km²",
                       "Source": f"{_fmt_ll(pts[0][1], pts[0][0])}", "Mouth": f"{_fmt_ll(pts[-1][1], pts[-1][0])}"}}
        feats.append(f)
    log(f"gazetteer: {min(len(cands), 160)} rivers")

    # ---- mountains, plateaus
    e1 = np.maximum(elev, 0)
    rel = sphere.cube_filter(e1, lambda m: ndi.maximum_filter(m, 9) - ndi.minimum_filter(m, 9), 6)
    sheet = (ice == 1)
    mtn = ((rel > 750) & (e1 > 450)) | (e1 > 2300)
    mtn &= ~sheet & land
    mtn = _smooth_mask(mtn, 2.0, 0.42) & land
    lab, groups = _components(mtn)
    inside = sphere.cube_edt(~mtn, pad=16).ravel()
    for r, idx in groups.items():
        A = ctx.area[idx].sum()
        if A < 20_000:
            continue
        parts = [idx] if A < 700_000 else _kmeans_split(ctx, idx, int(math.ceil(A / 550_000)), seed=r)
        for part in parts:
            A2 = ctx.area[part].sum()
            if A2 < 15_000:
                continue
            shp = ctx.shape(part, inside)
            k = part[np.argmax(E[part])]
            f = add("mountains", shp, 0.3 + 0.55 * min(math.log10(A2 / 15_000) / 2.0, 1),
                    {"Length": f"{shp['len_km']:,.0f} km", "Area": f"{A2:,.0f} km²",
                     "Highest summit": f"{E[k]:,.0f} m"})
            # its highest summit as a point of interest
            pk = {"id": _fid("peak", float(ctx.lat[k]), float(ctx.lon[k])), "kind": "peak", "name": "Peak",
                  "type": "Mountain summit", "cat": "poi", "rank": round(0.2 + 0.6 * min(E[k] / 8000, 1), 3),
                  "anchor": [float(ctx.lon[k]), float(ctx.lat[k])], "elev_m": int(E[k]),
                  "facts": {"Elevation": f"{E[k]:,.0f} m", "Range": f["id"]}, "parent": f["id"]}
            feats.append(pk)
    # plateaus: high and comparatively smooth
    hi = cube_mean(e1, 4) > 1300
    plat = hi & (rel < 900) & land & ~sheet
    plat = _smooth_mask(plat, 3.0, 0.5) & land
    lab, groups = _components(plat)
    inside = sphere.cube_edt(~plat, pad=16).ravel()
    for r, idx in groups.items():
        A = ctx.area[idx].sum()
        if A < 120_000:
            continue
        shp = ctx.shape(idx, inside)
        add("plateau", shp, 0.35 + 0.4 * min(math.log10(A / 120_000) / 1.5, 1),
            {"Area": f"{A:,.0f} km²", "Mean elevation": f"{E[idx].mean():,.0f} m"})
    log("gazetteer: relief")

    # ---- endorheic basins
    endo = _down(np.load(ST / "s06" / "endorheic.npy").astype(np.float32)) > 0.5
    bas = _down(np.load(ST / "s06" / "basin.npy"), "nearest").ravel()
    em = endo.ravel() & land.ravel()
    ids, inv = np.unique(bas[em], return_inverse=True)
    cells_all = np.nonzero(em)[0]
    order = np.argsort(inv, kind="stable")
    cnt = np.bincount(inv)
    stt = np.concatenate([[0], np.cumsum(cnt)])
    for j in range(len(ids)):
        idx = cells_all[order[stt[j]:stt[j + 1]]]
        A = ctx.area[idx].sum()
        if A < 250_000:
            continue
        shp = ctx.shape(idx, None)
        k = idx[np.argmin(E[idx])]
        add("basin", shp, 0.35 + 0.35 * min(math.log10(A / 250_000), 1),
            {"Area": f"{A:,.0f} km²", "Lowest point": f"{E[k]:,.0f} m", "Drainage": "internal (no outlet to the sea)"})
    log("gazetteer: basins")

    # ---- ice
    icem = (ice == 1) | (ice == 2)
    icem = _smooth_mask(icem & land, 1.5, 0.5)
    lab, groups = _components(icem)
    inside = sphere.cube_edt(~icem, pad=16).ravel()
    for r, idx in groups.items():
        A = ctx.area[idx].sum()
        if A < 4_000:
            continue
        shp = ctx.shape(idx, inside)
        if A <= 200_000:          # small ice caps are not named
            continue
        kind = "ice-sheet"
        add(kind, shp, 0.4 + 0.5 * min(math.log10(A / 4000) / 3.5, 1),
            {"Area": f"{A:,.0f} km²", "Highest point": f"{E[idx].max():,.0f} m"})

    # ---- biome regions
    biome = _down(np.load(ST / "s07" / "biome.npy"), "nearest")
    for kind, (codes, amin) in BIOME_CLASSES.items():
        m = np.isin(biome, codes)
        m = _smooth_mask(m, 3.0, 0.5) & land
        lab, groups = _components(m)
        inside = sphere.cube_edt(~m, pad=24).ravel()
        n0 = len(feats)
        for r, idx in groups.items():
            A = ctx.area[idx].sum()
            if A < amin:
                continue
            # the whole region, and for very large ones its parts (the way a map names
            # both the Sahara and the Libyan Desert), shown when zoomed closer
            shp = ctx.shape(idx, inside)
            whole = add(kind, shp, 0.3 + 0.5 * min(math.log10(A / amin) / 1.5, 1),
                        {"Area": f"{A:,.0f} km²", "Mean elevation": f"{E[idx].mean():,.0f} m"})
            if A < 10 * amin:
                continue
            for part in _kmeans_split(ctx, idx, int(math.ceil(A / (4 * amin))), seed=r):
                A2 = ctx.area[part].sum()
                if A2 < 1.5 * amin:
                    continue
                shp = ctx.shape(part, inside)
                add(kind, shp, 0.2 + 0.3 * min(math.log10(A2 / amin) / 1.5, 1),
                    {"Area": f"{A2:,.0f} km²", "Mean elevation": f"{E[part].mean():,.0f} m",
                     "Part of": whole["id"]}, {"parent": whole["id"]})
        log(f"gazetteer: {len(feats) - n0} {kind}")

    # ---- points of interest from earlier stages
    pts = []
    for stg in ("s06", "s07"):
        p = ST / stg / "features.json"
        if p.exists():
            pts += json.loads(p.read_text())
    for p in pts:
        k = p["kind"]
        if k not in KINDS:
            continue
        facts, rank = {}, 0.2
        if p.get("drop_m"):
            facts["Drop"] = f"~{p['drop_m']} m"
        if p.get("Q") is not None:
            facts["Flow" if k != "delta" else "River discharge"] = f"{p['Q']:,.0f} m³/s"
            rank = 0.15 + 0.08 * math.log10(max(p["Q"], 1))
        if p.get("channels"):
            facts["Channels"] = str(p["channels"])
        if p.get("length_km"):
            facts["Length"] = f"{p['length_km']} km"
        if k == "delta":
            rank += 0.15
        feats.append({"id": _fid(k, p["lat"], p["lon"]), "kind": k, "name": KINDS[k][0], "type": KINDS[k][2],
                      "cat": "poi", "rank": round(min(rank, 0.9), 3), "anchor": [p["lon"], p["lat"]], "facts": facts})
    # ---- volcanoes (Stage 8 catalogue): the active ones and the big edifices
    vp = ST / "s08" / "volcanoes.json"
    if vp.exists():
        from .. import volcanoes as VC
        vj = json.loads(vp.read_text())
        nv = 0
        tall = sorted((v for v in vj["volcanoes"] if v["type"] != 4), key=lambda v: -v["summit_m"])
        top_ids = {id(v) for v in tall[:15]}
        for v in vj["volcanoes"]:
            if v["type"] == 4:
                continue
            rel = v["summit_m"] - max(v["ground_m"], 0)
            big_cal = v["type"] == 2 and v["crater_r_km"] >= 3
            if not (v["activity"] == 2 or v["summit_m"] >= 4000 or big_cal or rel >= 2500):
                continue
            facts = {"Type": VC.TYPES[v["type"]], "Activity": VC.ACTIVITY[v["activity"]],
                     "Summit elevation": f"{v['summit_m']:,} m",
                     "Base diameter": f"~{2 * v['r_km'] * (1.6 if v['type'] == 3 else 1.3):.0f} km",
                     "Origin": ORIGIN.get(v["src"], v["src"])}
            if v["type"] == 2:
                facts["Caldera diameter"] = f"~{2 * v['crater_r_km']:.1f} km"
                if v["lake"]:
                    facts["Crater lake"] = "yes"
            elif v["crater_r_km"] * 2 >= 0.3:
                facts["Summit crater"] = f"~{2 * v['crater_r_km'] * 1000:,.0f} m across"
            if v["island"]:
                facts["Setting"] = "island volcano"
            rank = 0.3 + 0.12 * v["activity"] + 0.3 * min(1.0, rel / 5000)
            feats.append({"id": _fid("volcano", v["lat"], v["lon"]), "kind": "volcano", "name": "Volcano",
                          "type": VC.TYPES[v["type"]], "cat": "poi", "rank": round(min(rank, 0.9), 3),
                          "anchor": [v["lon"], v["lat"]], "facts": facts,
                          "score": rel / 1000 + 1.6 * (v["activity"] == 2) + 1.2 * (id(v) in top_ids)
                          + (1.5 + v["crater_r_km"] / 4) * big_cal + 0.8 * v["lake"]})
            nv += 1
        # articles only for the ~36 most notable volcanoes; the rest stay map points
        vf = sorted((f for f in feats if f["kind"] == "volcano"), key=lambda f: -f.pop("score"))
        for i, f in enumerate(vf):
            f["notable"] = i < 36
        for fl in vj["fields"]:
            feats.append({"id": _fid("volcanic-field", fl["lat"], fl["lon"]), "kind": "volcanic-field",
                          "name": "Volcanic Field", "type": "Volcanic field", "cat": "poi", "rank": 0.35,
                          "anchor": [fl["lon"], fl["lat"]], "notable": True,
                          "facts": {"Cinder cones": str(fl["cones"]), "Extent": f"~{fl['spread_km']} km",
                                    "Activity": VC.ACTIVITY[fl["activity"]], "Origin": ORIGIN["rift"]}})
        log(f"gazetteer: {nv} volcanoes, {len(vj['fields'])} volcanic fields")
    # ---- Stage 9 settlement sites: cities (articles) and towns (map points)
    sp9 = ST / "s09" / "settlements.json"
    if sp9.exists():
        st9 = json.loads(sp9.read_text())
        rivs = [f for f in feats if f["kind"] == "river" and "path" in f]
        rp = np.concatenate([np.asarray(f["path"], np.float64) for f in rivs]) if rivs else np.zeros((0, 2))
        rid = np.concatenate([[i] * len(f["path"]) for i, f in enumerate(rivs)]) if rivs else np.zeros(0, int)
        rxyz = sphere.latlon_to_xyz(rp[:, 1], rp[:, 0]) if len(rp) else np.zeros((0, 3))
        nc = 0
        sp11 = ST / "s11" / "settlements.json"
        mix = {}
        if sp11.exists():
            for s in json.loads(sp11.read_text()):
                mix[(round(s["lat"], 4), round(s["lon"], 4))] = s["peoples"]
        ovf = ROOT / "planning" / "polities" / "settlement-overrides.json"      # the author's changes, by article id
        over = json.loads(ovf.read_text(encoding="utf-8")) if ovf.exists() else {}
        for s9 in st9:
            for kd in ("city", "town"):
                o = over.get(_fid(kd, s9["lat"], s9["lon"]))
                if o:
                    s9 = {**s9, "pop": o["pop"], "tier": o.get("tier", s9["tier"])}
                    break
            big = s9["pop"] >= 100_000
            kind = "city" if big else "town"
            p = sphere.latlon_to_xyz(np.array([s9["lat"]]), np.array([s9["lon"]]))
            fc, a_, b_ = sphere.xyz_to_face_ab(p)
            k = int(fc[0]) * N * N + int(np.clip((b_[0] + 1) / 2 * N, 0, N - 1)) * N + int(np.clip((a_[0] + 1) / 2 * N, 0, N - 1))
            facts = {"Population (suggested)": f"~{s9['pop']:,}", "Size": s9["tier"], "Setting": s9["setting"],
                     "Hinterland": s9["livelihood"], "Surroundings": BIOMES[s9["biome"]],
                     "Elevation": f"{s9['elev_m']:,} m"}
            pm = mix.get((round(s9["lat"], 4), round(s9["lon"], 4)))
            if pm:
                facts["Peoples"] = ", ".join(f"{n} {v * 100:.0f}%" if v >= 0.01 else f"{n} <1%" for n, v in pm)
            if CONT is not None and int(CONT[k]) in CONT_ID:
                facts["Continent"] = CONT_ID[int(CONT[k])]
            if len(rxyz) and s9["setting"] in ("River port", "Confluence", "River-mouth port"):
                d = np.linalg.norm(rxyz - p[0], axis=1)
                j = int(np.argmin(d))
                if d[j] * R < 40:
                    facts["River"] = rivs[rid[j]]["id"]
            rank = 0.58 + 0.14 * math.log10(max(s9["pop"], 1e4) / 1e5)     # cities from regional zoom, towns closer
            feats.append({"id": _fid(kind, s9["lat"], s9["lon"]), "kind": kind, "name": KINDS[kind][0],
                          "type": s9["tier"], "cat": "poi", "rank": round(min(rank, 0.95), 3),
                          "anchor": [s9["lon"], s9["lat"]], "facts": facts, "notable": big, "pop": s9["pop"]})
            nc += big
        log(f"gazetteer: {nc} cities, {len(st9) - nc} towns")
    # ---- Stage 8 one-of-a-kind places (wonders, magical places, shaped landscapes)
    fp = ST / "s08" / "features.json"
    if fp.exists():
        sp = _down(np.load(ST / "s08" / "special.npy"), "nearest").ravel() if (ST / "s08" / "special.npy").exists() else None
        nw = nm = 0
        for p in json.loads(fp.read_text()):
            grp = p.get("group", "magic")
            typ = PLACE_TYPE.get(grp, "Magical place")
            base = {"name": p["name"], "group": grp, "notable": True}
            if p.get("kind") == "waterfall":
                feats.append({"id": _fid("waterfall", p["lat"], p["lon"]), "kind": "waterfall", "name": p["name"],
                              "type": "Waterfall", "cat": "poi", "rank": 0.45, "anchor": [p["lon"], p["lat"]],
                              "facts": {k: v for k, v in {"Drop": p.get("drop_m") and f"~{p['drop_m']} m",
                                        "Part of": p.get("parent")}.items() if v}, "notable": False})
                continue
            if p.get("render") and sp is not None:
                codes = PLACE_CODES.get(p["code"], (p["code"],))
                idx = np.flatnonzero(np.isin(sp, codes))
                if len(idx) == 0:
                    continue
                shp = ctx.shape(idx)
                kind = "wonder"
                f = {"id": "", "kind": kind, "name": p["name"], "type": typ, "cat": "region",
                     "rank": round(0.45 + 0.35 * min(1.0, math.log10(max(p.get("km2", 1000), 1000) / 1000) / 3), 3),
                     "anchor": [p["lon"], p["lat"]], "area_km2": int(p.get("km2", shp["area_km2"])),
                     "len_km": int(round(shp["len_km"])), "width_km": int(round(shp["width_km"])),
                     "bbox": shp["bbox"], "facts": {"Area": f"{int(p.get('km2', shp['area_km2'])):,} km²"}, **base}
                if "path" in shp:
                    f["path"] = shp["path"]
                nw += 1
            else:
                f = {"id": "", "kind": "magic", "name": p["name"], "type": typ, "cat": "poi", "rank": 0.5,
                     "anchor": [p["lon"], p["lat"]], "facts": {}, **base}
                nm += 1
            f["id"] = slug(p["name"])
            feats.append(f)
        log(f"gazetteer: {nw} rendered places, {nm} point places")
    log(f"gazetteer: {len(feats)} features")

    # ---- follow the export warp, round, dedupe ids
    seen = {}
    for f in feats:
        if unwarp:
            la, lo = sphere.unwarp_latlon(np.array([f["anchor"][1]]), np.array([f["anchor"][0]]))
            f["anchor"] = [float(lo[0]), float(la[0])]
            if "path" in f:
                pa = np.asarray(f["path"], np.float64)
                la, lo = sphere.unwarp_latlon(pa[:, 1], pa[:, 0])
                f["path"] = np.stack([lo, la], 1)
        f["anchor"] = [round(f["anchor"][0], 3), round(f["anchor"][1], 3)]
        if "path" in f:
            f["path"] = [[round(float(x), 3), round(float(y), 3)] for x, y in np.asarray(f["path"])]
        i = f["id"]
        if i in seen:
            seen[i] += 1
            f["id"] = f"{i}-{seen[i]}"
        else:
            seen[i] = 1
    # location facts for everyone
    for f in feats:
        f["facts"] = {"Location": _fmt_ll(f["anchor"][1], f["anchor"][0]), **f["facts"]}
    return feats


def cube_mean(field, size):
    return sphere.cube_filter(field.astype(np.float32), lambda m: ndi.uniform_filter(m, 2 * size + 1), size + 1)


def _fmt_ll(lat, lon):
    return f"{abs(lat):.1f}°{'N' if lat >= 0 else 'S'} {abs(lon):.1f}°{'E' if lon >= 0 else 'W'}"


def thumbnails(feats, data_dir: Path, out_dir: Path, log=print):
    """Locator images for the encyclopedia, cropped from the baked relief tiles."""
    from PIL import Image
    tdir = data_dir / "tiles" / "relief" / "4"
    if not tdir.exists():
        log("gazetteer: no relief tiles, no thumbnails")
        return 0
    W, H = 8192, 4096
    out_dir.mkdir(parents=True, exist_ok=True)
    cache = {}

    def tile(x, y):
        if (x, y) not in cache:
            p = tdir / str(x) / f"{y}.jpg"
            cache[(x, y)] = Image.open(p).convert("RGB") if p.exists() else Image.new("RGB", (256, 256), (13, 34, 70))
        return cache[(x, y)]

    n = 0
    for f in feats:
        if f["cat"] == "poi" or "bbox" not in f:
            continue
        w, s, e, nn = f["bbox"]
        if e < w:
            e += 360
        span_lat = max(nn - s, 4.0)
        span_lon = max(e - w, 4.0 / max(math.cos(math.radians((s + nn) / 2)), 0.3))
        cx, cy = (w + e) / 2, (s + nn) / 2
        k = 1.35
        lon0, lon1 = cx - span_lon * k / 2, cx + span_lon * k / 2
        lat0, lat1 = max(cy - span_lat * k / 2, -89.9), min(cy + span_lat * k / 2, 89.9)
        x0, x1 = int((lon0 + 180) / 360 * W), int((lon1 + 180) / 360 * W)
        y0, y1 = int((90 - lat1) / 180 * H), int((90 - lat0) / 180 * H)
        if (x1 - x0) * (y1 - y0) > 3000 * 1600:
            continue
        img = Image.new("RGB", (x1 - x0, y1 - y0))
        for ty in range(y0 // 256, (y1 - 1) // 256 + 1):
            for tx in range(x0 // 256, (x1 - 1) // 256 + 1):
                img.paste(tile(tx % 32, ty), (tx * 256 - x0, ty * 256 - y0))
        # aspect corrected for latitude, ~640 px wide
        coslat = max(math.cos(math.radians(cy)), 0.25)
        tw = 640
        th = int(np.clip(tw * (y1 - y0) / ((x1 - x0) * coslat), 200, 520))
        img.resize((tw, th), Image.LANCZOS).save(out_dir / f"{f['id']}.jpg", quality=82)
        f["thumb"] = True
        n += 1
        if len(cache) > 400:
            cache.clear()
    log(f"gazetteer: {n} thumbnails")
    return n


def export(out: Path, R, log=print):
    feats = build(R, log=log)
    thumbnails(feats, out, out / "thumbs", log=log)
    (out / "gazetteer.json").write_text(json.dumps({"features": feats}, separators=(",", ":"), default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    return feats
