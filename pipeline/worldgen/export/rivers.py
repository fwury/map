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


def visible_q(z):
    """Smallest 'importance' (m3/s) drawn at zoom level z (z4 ~ 5 km/px)."""
    return 3000.0 / 3.0 ** z


def importance(q, a_km2):
    # dry-country valleys are drawn by their size even when they carry little water
    return np.maximum(q, a_km2 * 0.004)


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
                c = min(1.0, max(0.0, r + 0.5 - d))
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
        if imp.max() < qv:
            continue
        lon = verts[s:e, 0].astype(np.float64); lat = verts[s:e, 1].astype(np.float64)
        lon = np.degrees(np.unwrap(np.radians(lon)))
        x, y = chaikin(lon, lat, 2)
        qq = _interp_attr(q[s:e], len(x)); ii = _interp_attr(imp, len(x))
        px = (x + 180) / 360 * W; py = (90 - y) / 180 * H
        wm = 4.5 * np.sqrt(np.maximum(qq, 0))                     # bankfull width (m)
        wpx = np.maximum(wm / pxm, np.clip(0.9 + 0.45 * np.log2(np.maximum(ii, 1e-6) / qv), 0.0, 3.2))
        on = ii[:-1] >= qv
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
