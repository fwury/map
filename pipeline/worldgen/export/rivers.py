"""River vectors for the viewer: rasterised into the baked relief levels, and
written as lon/lat chunks for the deep-zoom renderer (viewer/src/detail/worker.ts).

Chunk file (little endian): u32 line count, then per line
  u16 vertex count, u8 Strahler order, u8 flags, i32 river id, i32 id of the river it joins (-1),
  then per vertex f32 lon, f32 lat, f32 discharge (m3/s), f32 km from mouth, f32 drainage area (km2),
  f32 meander phase (cycles from the mouth), and u8 channel form: meander amplitude theta (deg),
  braiding (0-255), anabranching / islands (0-255), floodplain width (km x 4),
  valley slope code ((log10 S + 6) x 40), confinement (0-255).
Line flags: 1 ephemeral, 2 seasonal, 4 distributary, 8 karst, 16 inland delta, 64 estuary.
"""
from __future__ import annotations

import struct
from pathlib import Path

import numpy as np
from numba import njit

CHUNK_DEG = 10
VERT_DT = np.dtype([("f", "<f4", 6), ("b", "u1", 6)])     # 30 bytes


def drop_where(rv, bad_vert):
    """Cut rivers where `bad_vert` (bool per vertex) is true: the line touching it and
    everything upstream of it (the river's own upper course and every tributary that
    joins there) are removed; the course downstream stays and now starts at the cut.
    Used where Stage 8 raised new ground across rivers (the Wandering Massif)."""
    offs, rid, end, s = rv["offs"], rv["rid"], rv["end_rid"], rv["s"]
    verts = rv["verts"]
    nL = len(offs) - 1
    line_of = np.repeat(np.arange(nL), np.diff(offs))
    drop = np.zeros(nL, bool)
    cut = {}                                       # rid -> km from mouth at the cut
    for L in np.unique(line_of[bad_vert]):
        r = int(rid[L])
        cut[r] = max(cut.get(r, -1.0), float(s[offs[L + 1] - 1]))
    key = lambda p: (round(float(p[0]), 4), round(float(p[1]), 4))
    while cut:
        gone_pts = set()
        for L in range(nL):
            r = int(rid[L])
            if drop[L] or r not in cut:
                continue
            if float(s[offs[L]]) >= cut[r] - 1e-3:  # starts at or above the cut: upstream
                drop[L] = True
                for k in range(offs[L], offs[L + 1]):
                    gone_pts.add(key(verts[k]))
        nxt = {}
        for L in range(nL):                       # tributaries joining a removed stretch
            if drop[L] or int(end[L]) < 0:
                continue
            last = offs[L + 1] - 1
            if key(verts[last]) in gone_pts:
                r = int(rid[L])
                nxt[r] = max(nxt.get(r, -1.0), float(s[last]))
        cut = nxt
    if not drop.any():
        return rv, 0
    keep = ~drop
    kv = keep[line_of]
    out = dict(rv)
    for k, v in rv.items():
        v = np.asarray(v)
        if k == "offs":
            continue
        if len(v) == len(line_of):
            out[k] = v[kv]
        elif len(v) == nL:
            out[k] = v[keep]
    out["offs"] = np.concatenate([[0], np.cumsum(np.diff(offs)[keep])]).astype(offs.dtype)
    return out, int(drop.sum())


def visible_q(z):
    """Smallest 'importance' drawn at zoom level z (z0 ~ 78 km/px, z4 ~ 5 km/px): at the
    widest view only the great rivers (basins of ~1.5 million km2 and up, like an atlas
    of Earth showing the Amazon, Nile, Mississippi, Volga ...), 1/2.6 of that size
    more at each level down."""
    return 6000.0 / 2.6 ** z


def importance(q, a_km2):
    # ranked by drainage basin (as atlases rank rivers), helped a little by discharge,
    # so a wet climate does not crowd the map and dry-country valleys still show
    return np.maximum(a_km2 * 0.004, 0.25 * q)


def chaikin(x, y, it=2):
    for _ in range(it):
        if len(x) < 3:
            break
        qx = 0.75 * x[:-1] + 0.25 * x[1:]; qy = 0.75 * y[:-1] + 0.25 * y[1:]
        rx = 0.25 * x[:-1] + 0.75 * x[1:]; ry = 0.25 * y[:-1] + 0.75 * y[1:]
        nx = np.empty(2 * len(qx)); ny = np.empty(2 * len(qx))
        nx[0::2] = qx; nx[1::2] = rx; ny[0::2] = qy; ny[1::2] = ry
        x = np.concatenate([[x[0]], nx, [x[-1]]]); y = np.concatenate([[y[0]], ny, [y[-1]]])
    return x, y


def _interp_attr(v, n_out, it=2):
    """Attribute per vertex resampled to the Chaikin output length (nearest original)."""
    k = len(v)
    if k < 3:
        return v
    idx = np.clip(np.round(np.linspace(0, k - 1, n_out)).astype(np.int64), 0, k - 1)
    return v[idx]


@njit(cache=True)
def draw_segments(cov, dash, x0, y0, x1, y1, hw, dashed):
    """Anti-aliased thick segments, max-combined into cov (H, W). Pixel coords;
    hw = half width (px). dashed segments only mark 'dash' where on."""
    H, W = cov.shape
    for i in range(x0.shape[0]):
        ax, ay, bx, by, r = x0[i], y0[i], x1[i], y1[i], hw[i]
        if abs(bx - ax) > W / 2:
            continue                      # antimeridian wrap: skip this short piece
        lo_x = int(min(ax, bx) - r - 1); hi_x = int(max(ax, bx) + r + 2)
        lo_y = int(min(ay, by) - r - 1); hi_y = int(max(ay, by) + r + 2)
        dx = bx - ax; dy = by - ay
        L2 = dx * dx + dy * dy
        for py in range(max(lo_y, 0), min(hi_y, H)):
            for px_ in range(lo_x, hi_x):
                px = px_ % W
                cx = px_ + 0.5; cy = py + 0.5
                t = 0.0
                if L2 > 0:
                    t = ((cx - ax) * dx + (cy - ay) * dy) / L2
                    t = min(1.0, max(0.0, t))
                ex = ax + t * dx - cx; ey = ay + t * dy - cy
                d = np.sqrt(ex * ex + ey * ey)
                if r >= 0.5:
                    c = min(1.0, max(0.0, r + 0.5 - d))
                else:             # sub-pixel channel: faint, by the share of the pixel it covers
                    c = 2 * r * max(0.0, 1.0 - d)
                if c > cov[py, px]:
                    cov[py, px] = c
                    dash[py, px] = dashed[i]


def level_coverage(rv, z, width_px, radius_m):
    """Coverage (H, W) float32 and an 'ephemeral' mask for zoom level z."""
    W = width_px; H = W // 2
    pxm = 2 * np.pi * radius_m / W
    qv = visible_q(z)
    verts, q, a, offs, flags = rv["verts"], rv["q"], rv["a"], rv["offs"], rv["flags"]
    X0, Y0, X1, Y1, HW, DS = [], [], [], [], [], []
    imp_all = importance(q, a)
    for i in range(len(offs) - 1):
        s, e = offs[i], offs[i + 1]
        if flags[i] & 8:            # karst: underground
            continue
        imp = imp_all[s:e]
        lon = verts[s:e, 0].astype(np.float64); lat = verts[s:e, 1].astype(np.float64)
        lon = np.degrees(np.unwrap(np.radians(lon)))
        x, y = chaikin(lon, lat, 2)
        qq = _interp_attr(q[s:e], len(x)); ii = _interp_attr(imp, len(x))
        px = (x + 180) / 360 * W; py = (90 - y) / 180 * H
        wm = 4.5 * np.sqrt(np.maximum(qq, 0))                     # bankfull width (m)
        # true scale, as on a satellite map: most rivers vanish at the widest views
        wpx = wm / pxm
        on = wpx[:-1] >= 0.06
        if not on.any():
            continue
        X0.append(px[:-1][on]); Y0.append(py[:-1][on]); X1.append(px[1:][on]); Y1.append(py[1:][on])
        HW.append((0.5 * wpx[:-1])[on]); DS.append(np.full(on.sum(), bool(flags[i] & 1)))
    cov = np.zeros((H, W), np.float32)
    dash = np.zeros((H, W), np.bool_)
    if X0:
        draw_segments(cov, dash, np.concatenate(X0) % W, np.concatenate(Y0), np.concatenate(X1) % W,
                      np.concatenate(Y1), np.concatenate(HW), np.concatenate(DS))
    return cov, dash


def smooth_network(rv, passes=5, blend=4):
    """The traced courses step from cell to cell (~6 km), which reads as straight legs
    with corners.  Join each river's segments (same rid, chained end to start) and
    binomial-smooth the chain on the unit sphere with its source and mouth fixed; then
    move every segment end that sits on another river's vertex (confluences, delta
    apexes) to that vertex's smoothed position, blending the shift over a few vertices.
    Returns a copy of rv with new verts."""
    verts = rv["verts"].astype(np.float64)
    offs, rid, s = rv["offs"], rv["rid"], rv["s"]
    flags = rv["flags"]
    lo, la = np.radians(verts[:, 0]), np.radians(verts[:, 1])
    P = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
    Pn = P.copy()
    nL = len(offs) - 1
    by_rid: dict[int, list[int]] = {}
    for i in range(nL):
        if not (flags[i] & 4):                       # distributaries keep their own course
            by_rid.setdefault(int(rid[i]), []).append(i)
    key = lambda p: (round(float(p[0]), 4), round(float(p[1]), 4))
    moved: dict[tuple, np.ndarray] = {}
    for r, ls in by_rid.items():
        ls.sort(key=lambda i: -float(s[offs[i]]))    # upstream first (s = distance to mouth)
        idx = [offs[ls[0]]]
        for i in ls:
            idx.extend(range(offs[i] + 1, offs[i + 1]))
        idx = np.array(idx)
        Q = P[idx].copy()
        for _ in range(passes):
            Q[1:-1] = 0.25 * Q[:-2] + 0.5 * Q[1:-1] + 0.25 * Q[2:]
        Q /= np.linalg.norm(Q, axis=1, keepdims=True)
        # write back, including the shared junction vertices of consecutive segments
        pos = 0
        for j, i in enumerate(ls):
            m = offs[i + 1] - offs[i]
            Pn[offs[i]:offs[i + 1]] = Q[pos:pos + m]
            pos += m - 1
        for k in range(1, len(idx) - 1):
            moved[key(verts[idx[k]])] = Q[k]
    # pin segment ends that lie on another river's (interior) vertex
    for i in range(nL):
        a, b = offs[i], offs[i + 1]
        for end, rng in ((b - 1, range(b - 1, max(a, b - 1 - blend) - 1, -1)), (a, range(a, min(b, a + 1 + blend)))):
            tgt = moved.get(key(verts[end]))
            if tgt is None:
                continue
            d = tgt - Pn[end]
            if not d.any():
                continue
            for t, k in enumerate(rng):
                w = 1 - t / (blend + 1)
                Pn[k] = Pn[k] + d * w * w
    Pn /= np.linalg.norm(Pn, axis=1, keepdims=True)
    out = dict(rv)
    v2 = rv["verts"].copy()
    v2[:, 0] = np.degrees(np.arctan2(Pn[:, 1], Pn[:, 0]))
    v2[:, 1] = np.degrees(np.arcsin(np.clip(Pn[:, 2], -1, 1)))
    out["verts"] = v2.astype(rv["verts"].dtype)
    return out


def write_chunks(rv, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    verts, q, s, a, offs = rv["verts"], rv["q"], rv["s"], rv["a"], rv["offs"]
    order, flags, rid = rv["order"], rv["flags"], rv["rid"]
    end_rid = rv.get("end_rid", np.full(len(rid), -1, np.int32))
    ph = rv["phase"]; form = rv["form"]
    nx, ny = 360 // CHUNK_DEG, 180 // CHUNK_DEG
    buckets: dict[tuple[int, int], list[int]] = {}
    for i in range(len(offs) - 1):
        v = verts[offs[i]:offs[i + 1]]
        lo = np.degrees(np.unwrap(np.radians(v[:, 0].astype(np.float64))))
        i0 = int(np.floor((lo.min() + 180) / CHUNK_DEG)); i1 = int(np.floor((lo.max() + 180) / CHUNK_DEG))
        j0 = int(np.floor((90 - v[:, 1].max()) / CHUNK_DEG)); j1 = int(np.floor((90 - v[:, 1].min()) / CHUNK_DEG))
        for ci in range(i0, i1 + 1):
            for cj in range(max(j0, 0), min(j1, ny - 1) + 1):
                buckets.setdefault((ci % nx, cj), []).append(i)
    names = []
    for (ci, cj), lines in buckets.items():
        parts = [struct.pack("<I", len(lines))]
        for i in lines:
            s0, s1 = offs[i], offs[i + 1]
            parts.append(struct.pack("<HBBii", s1 - s0, int(order[i]), int(flags[i]), int(rid[i]), int(end_rid[i])))
            blk = np.zeros(s1 - s0, VERT_DT)
            blk["f"] = np.stack([verts[s0:s1, 0], verts[s0:s1, 1], q[s0:s1], s[s0:s1], a[s0:s1], ph[s0:s1]], 1)
            blk["b"] = form[s0:s1]
            parts.append(blk.tobytes())
        (out_dir / f"{ci}_{cj}.bin").write_bytes(b"".join(parts))
        names.append(f"{ci}_{cj}")
    return sorted(names)


def extend_into_lakes(rv, lake_eq, ext_km=8.0):
    """Rivers leave a lake at its outlet cell and enter it at a shore cell; the
    deep-zoom shoreline is drawn from finer relief and can sit a little inside the
    traced lake, which would leave a dry gap between river and lake.  Lines that
    start (or end) beside a lake get one extra vertex ~ext_km back (or on) along their
    own direction, under the water, so river and lake always meet.
    lake_eq: bool equirect lake mask (H, 2H)."""
    H, W = lake_eq.shape
    verts, offs = rv["verts"], rv["offs"]
    per_v = [k for k in ("q", "s", "a", "phase", "form") if k in rv]

    def near_lake(lon, lat):
        y = int((90 - lat) / 180 * H); x = int((lon + 180) / 360 * W) % W
        return bool(lake_eq[max(0, y - 2):min(H, y + 3), max(0, x - 2):x + 3].any())

    def ahead(p, d):           # point ext_km from p along unit direction d (lon/lat deg)
        cl = max(np.cos(np.radians(p[1])), 0.05)
        return np.array([p[0] + d[0] * ext_km / (111.32 * cl), p[1] + d[1] * ext_km / 111.32], verts.dtype)

    def unit(a, b):            # direction a -> b in local km
        cl = max(np.cos(np.radians(a[1])), 0.05)
        dx, dy = (b[0] - a[0]) * cl, b[1] - a[1]
        l = np.hypot(dx, dy)
        return None if l == 0 else (dx / l, dy / l)

    nv, idx, new_offs = [], [], [0]
    n_add = 0
    for i in range(len(offs) - 1):
        s0, s1 = offs[i], offs[i + 1]
        v = verts[s0:s1]
        rows = list(range(s0, s1)); pts = [v[k] for k in range(len(v))]
        if len(v) >= 2 and not (rv["flags"][i] & 4):
            if near_lake(v[0, 0], v[0, 1]):
                d = unit(v[1], v[0])
                if d:
                    pts.insert(0, np.concatenate([ahead(v[0], d), v[0, 2:]])); rows.insert(0, s0); n_add += 1
            if rv["end_rid"][i] < 0 and near_lake(v[-1, 0], v[-1, 1]):
                d = unit(v[-2], v[-1])
                if d:
                    pts.append(np.concatenate([ahead(v[-1], d), v[-1, 2:]])); rows.append(s1 - 1); n_add += 1
        nv.extend(pts); idx.extend(rows); new_offs.append(new_offs[-1] + len(pts))
    out = dict(rv)
    out["verts"] = np.array(nv, verts.dtype)
    idx = np.array(idx)
    for k in per_v:
        out[k] = rv[k][idx]
    out["offs"] = np.array(new_offs, offs.dtype)
    return out
