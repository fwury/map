"""Intraplate volcanism: hotspot chains and scattered seamount populations.

Volcanoes are stamped directly into the cube grid in small windows, so tens
of thousands of edifices are cheap. Each edifice is an anisotropic shield
with a noisy outline, sits on the local sea floor, subsides with age, and
loses its emergent part to erosion; in the tropics old ones become atolls.
"""
from __future__ import annotations

import numpy as np
from numba import njit

from . import sphere


# Every edifice that reaches (or nearly reaches) the surface, recorded as it is
# stamped so later stages can name, type and draw the volcanoes. Stage 2 saves it.
RECORD = []


def _record(p, kind, base, rel, subs, erode, r_al, r_ac, d, R, age=0.0, atoll=0.0, flat=1e9):
    top = base + rel - subs
    if top > flat:
        top = flat
    if top > 0:
        top *= erode
    if top < -300 and kind != "arc":
        return
    east = np.array([-p[1], p[0], 0.0]); east /= max(np.linalg.norm(east), 1e-9)
    north = np.cross(p, east)
    RECORD.append({"lat": round(float(np.degrees(np.arcsin(p[2]))), 4),
                   "lon": round(float(np.degrees(np.arctan2(p[1], p[0]))), 4),
                   "src": kind, "base": round(float(base)), "top": round(float(top)),
                   "rel": round(float(rel)), "r_al_km": round(float(r_al * R), 1),
                   "r_ac_km": round(float(r_ac * R), 1),
                   "azimuth": round(float(np.degrees(np.arctan2(np.dot(d, east), np.dot(d, north)))) % 180, 1),
                   "age_myr": round(float(age), 2), "atoll": bool(atoll > 0)})


@njit(cache=True)
def _stamp(out, base, nz, pts, face, ci, cj, cx, cy, cz, dx, dy, dz,
           r_al, r_ac, rel, subs, erode, atoll, cell, flat=1e9, shape_k=1.7):
    """Stamp one edifice. out/base/nz: (6,n,n); pts: (6,n,n,3).
    r_al/r_ac: radii along/across dir (radians). rel: relief above base (m).
    flat: guyot top level (m) - the summit was planed off by waves and has since
    subsided; 1e9 = none. shape_k: profile exponent (higher = steeper cone)."""
    n = out.shape[1]
    rmax = max(r_al, r_ac) * 2.6
    w = int(rmax / cell) + 2
    # second tangent axis
    ex = cy * dz - cz * dy
    ey = cz * dx - cx * dz
    ez = cx * dy - cy * dx
    i0 = max(ci - w, 0); i1 = min(ci + w + 1, n)
    j0 = max(cj - w, 0); j1 = min(cj + w + 1, n)
    for i in range(i0, i1):
        for j in range(j0, j1):
            px = pts[face, i, j, 0]; py = pts[face, i, j, 1]; pz = pts[face, i, j, 2]
            a = px * dx + py * dy + pz * dz
            c = px * ex + py * ey + pz * ez
            dn = np.sqrt((a / r_al) ** 2 + (c / r_ac) ** 2)
            if dn > 2.6:
                continue
            dn = dn * (1.0 + 0.45 * nz[face, i, j])
            prof = np.exp(-dn ** shape_k)
            e = base[face, i, j] + (rel - subs) * prof
            if e > flat:
                e = flat + 25.0 * nz[face, i, j]
            if atoll > 0.0:
                if e > -20.0:
                    e = -20.0 - 10.0 * nz[face, i, j]
                # ring reef at the old shoreline, lagoon inside, steep outer slope
                rr = atoll
                if dn < rr + 0.18:
                    ring = np.exp(-((dn - rr) / 0.07) ** 2)
                    reef = -45.0 + 50.0 * ring + 40.0 * nz[face, i, j]
                    if reef > e:
                        e = reef
            elif e > 0.0:
                e = e * erode
            if e > out[face, i, j]:
                out[face, i, j] = e


def _locate(p, n):
    f, a, b = sphere.xyz_to_face_ab(p[None])
    j = int(np.clip((a[0] + 1) / 2 * n - 0.5, 0, n - 1))
    i = int(np.clip((b[0] + 1) / 2 * n - 0.5, 0, n - 1))
    return int(f[0]), i, j


def _tangent(p, rng):
    d = rng.normal(size=3)
    d -= np.dot(d, p) * p
    return d / np.linalg.norm(d)


def _rotate(p, axis, ang):
    c, s = np.cos(ang), np.sin(ang)
    return p * c + np.cross(axis, p) * s + axis * np.dot(axis, p) * (1 - c)


def build(elev, pts6, nz, plate6, omega, lat_deg6, R, rng, n_hot=18, n_seamounts=20000):
    """elev: (6,n,n) current elevation (sea floor where <0). Returns new elev,
    the broad hotspot swell field and a list of hotspot descriptors."""
    n = elev.shape[1]
    cell = np.pi / 2 / n
    out = elev.astype(np.float32).copy()
    base = elev.astype(np.float32)
    pts_flat = pts6.reshape(-1, 3)
    chains = []

    # ---- hotspot swells first (broad, ~1000 km, raise the sea floor)
    swell = np.zeros(pts_flat.shape[0], np.float32)
    hot = []
    while len(hot) < n_hot:
        p = rng.normal(size=3); p /= np.linalg.norm(p)
        if all(np.dot(p, h) < np.cos(np.radians(14)) for h in hot):
            hot.append(p)
    hot_info = []
    for h in hot:
        f, i, j = _locate(h, n)
        pl = int(plate6[f, i, j])
        w = omega[pl].copy()
        flux = np.exp(rng.normal(0, 0.45))          # strength of this plume
        # an older segment with a different plate motion -> bend in the chain
        bend_age = rng.uniform(18, 50)
        w_old = w.copy()
        ax2 = _tangent(w / np.linalg.norm(w), rng)
        w_old = _rotate(w_old, ax2, np.radians(rng.uniform(15, 45)))
        hot_info.append((h, pl, w, w_old, bend_age, flux))
        dd = 1 - pts_flat @ h.astype(np.float32)
        m = dd < (np.radians(14) ** 2) / 2
        a = np.sqrt(2 * dd[m]) * R
        swell[m] = np.maximum(swell[m], 1100 * min(flux, 1.6) * np.exp(-(a / 550.0) ** 2))
        chains.append({"lat": float(np.degrees(np.arcsin(h[2]))),
                       "lon": float(np.degrees(np.arctan2(h[1], h[0]))),
                       "plate": pl, "flux": round(float(flux), 2), "bend_age_myr": round(float(bend_age), 1)})
    swell6 = swell.reshape(elev.shape)
    ocean = base < 0
    base = np.where(ocean, base + swell6, base).astype(np.float32)
    out = np.where(ocean, out + swell6, out).astype(np.float32)

    n_edifices = 0
    n_guyots = 0
    # ---- hotspot chains: irregular eruptive pulses carried away by the plate
    for h, pl, w, w_old, bend_age, flux in hot_info:
        age = 0.0
        pos_bend = None
        lateral = 0.0
        pulse = 1.0
        while age < 80:
            age += rng.exponential(1.6)
            pulse = np.clip(pulse * np.exp(rng.normal(0, 0.35)), 0.25, 2.2)   # waxing/waning plume
            if age <= bend_age:
                wn = np.linalg.norm(w)
                pos = _rotate(h, w / wn, wn * age)
            else:
                if pos_bend is None:
                    wn = np.linalg.norm(w)
                    pos_bend = _rotate(h, w / wn, wn * bend_age)
                wn2 = np.linalg.norm(w_old)
                pos = _rotate(pos_bend, w_old / wn2, wn2 * (age - bend_age))
            # chain direction (for elongation) and lateral wander
            dirv = np.cross(w / np.linalg.norm(w) if age <= bend_age else w_old / np.linalg.norm(w_old), pos)
            dirv /= max(np.linalg.norm(dirv), 1e-9)
            side = np.cross(pos, dirv)
            lateral = 0.7 * lateral + rng.normal(0, 28.0)
            pos = pos + side * (lateral / R)
            pos /= np.linalg.norm(pos)
            # sometimes two or three edifices per pulse (Kea/Loa trends)
            for _ in range(1 + (rng.random() < 0.35) + (rng.random() < 0.12)):
                p2 = pos + _tangent(pos, rng) * (rng.uniform(0, 45) / R)
                p2 /= np.linalg.norm(p2)
                size = flux * pulse * rng.lognormal(0, 0.35)
                rel = np.clip(3800 + 3600 * size, 2000, 10500)
                r_ac = (28 + 26 * np.sqrt(size)) / R
                r_al = r_ac * rng.uniform(1.0, 2.4)
                d = dirv if rng.random() < 0.75 else _tangent(p2, rng)
                subs = 1300 * np.sqrt(age / 10.0) + 25 * age      # thermal subsidence + flexure
                erode = float(np.exp(-age / 7.0))
                f, i, j = _locate(p2, n)
                if base[f, i, j] > 0:
                    if rng.random() < 0.6:
                        continue
                    rel *= 0.3; r_ac *= 0.6; r_al = r_ac * rng.uniform(1.0, 1.6)
                lat = abs(lat_deg6[f, i, j])
                top = base[f, i, j] + rel - subs
                atoll = min(0.55, 16.0 / (r_al * R)) if (lat < 30 and age > 6 and -900 < top < 350 and base[f, i, j] < -500) else 0.0
                flat = 1e9
                if atoll == 0.0 and age > 12 and base[f, i, j] < -500 and base[f, i, j] + rel > 0:
                    flat = -subs + 60.0          # wave-cut platform at sea level, then subsided
                    if flat > -150:
                        flat = 1e9
                    else:
                        n_guyots += 1
                _record(p2, "hotspot", base[f, i, j], rel, subs, erode, r_al, r_ac, d, R, age, atoll, flat)
                _stamp(out, base, nz, pts6, f, i, j, p2[0], p2[1], p2[2], d[0], d[1], d[2],
                       r_al, r_ac, rel, subs, erode, atoll, cell, flat)
                n_edifices += 1

    # ---- scattered seamounts: power-law heights, clustered in loose provinces
    centres = []
    while len(centres) < 90:
        p = rng.normal(size=3); p /= np.linalg.norm(p)
        centres.append(p)
    n_islands = 0
    for k in range(n_seamounts):
        if rng.random() < 0.6:   # clustered
            c = centres[rng.integers(len(centres))]
            p = c + rng.normal(size=3) * np.radians(rng.uniform(1, 7))
        else:
            p = rng.normal(size=3)
        p /= np.linalg.norm(p)
        f, i, j = _locate(p, n)
        b = base[f, i, j]
        if b > -700:
            continue
        # Pareto heights: most are 1-2 km, a few reach the surface
        rel = 700 * (1 - rng.random()) ** (-1 / 2.7)
        rel = min(rel, -b + 1800)
        r_ac = (7 + 0.0042 * rel) / R
        r_al = r_ac * rng.uniform(1.0, 1.9)
        d = _tangent(p, rng)
        age = rng.uniform(0, 90)
        subs = 0.0
        lat = abs(lat_deg6[f, i, j])
        top = b + rel
        atoll = min(0.55, 12.0 / (r_al * R)) if (lat < 30 and -700 < top < 250 and rng.random() < 0.7) else 0.0
        erode = float(np.exp(-age / 10.0))
        flat = 1e9
        if atoll == 0.0 and top > 0 and age > 35:          # drowned ancient island -> guyot
            subs = 1500 * np.sqrt(age / 60.0)
            flat = -subs * rng.uniform(0.85, 1.1)
            n_guyots += 1
        elif top > 0:
            n_islands += 1
        _record(p, "seamount", b, rel, subs, erode, r_al, r_ac, d, R, age, atoll, flat)
        _stamp(out, base, nz, pts6, f, i, j, p[0], p[1], p[2], d[0], d[1], d[2],
               r_al, r_ac, rel, subs, erode, atoll, cell, flat)
    return out, swell6, chains, {"hotspot_edifices": n_edifices, "seamount_islands": n_islands,
                                 "guyots": n_guyots}


def arc_volcanoes(elev, pts6, nz, front, R, rng, spacing_km=(45.0, 90.0)):
    """Stratovolcanoes along a volcanic front (cordillera or island arc).

    Real arcs carry discrete cones 40-100 km apart (Cascades, Andes, Kurils),
    sitting on the range rather than forming it. Cones are steep (exponent 2.4),
    10-20 km across, rising 1-3 km above their base. Modifies elev in place."""
    n = elev.shape[1]
    cell = np.pi / 2 / n
    idx = np.flatnonzero(front.reshape(-1))
    if idx.size == 0:
        return 0
    rng.shuffle(idx)
    pts = pts6.reshape(-1, 3)
    from scipy.spatial import cKDTree
    placed = []
    tree = None
    base = elev.copy()
    count = 0
    for k in idx:
        p = pts[k].astype(np.float64)
        gap = rng.uniform(*spacing_km) / R
        if placed:
            if tree is None or len(placed) % 64 == 0:
                tree = cKDTree(np.array(placed))
            if tree.query_ball_point(p, gap, return_length=True) > 0:
                continue
            # also check points placed since the last tree rebuild
            recent = np.array(placed[-(len(placed) % 64 or 64):])
            if (np.linalg.norm(recent - p, axis=1) < gap).any():
                continue
        placed.append(p)
        f, i, j = _locate(p, n)
        b = base[f, i, j]
        rel = rng.uniform(1000, 2800) if b > 0 else rng.uniform(1500, 3200)
        rel = min(rel, 7400 - b)
        if rel < 300:
            continue
        r_ac = rng.uniform(5.5, 10.0) / R
        r_al = r_ac * rng.uniform(1.0, 1.4)
        d = _tangent(p, rng)
        _record(p, "arc", b, rel, 0.0, 1.0, r_al, r_ac, d, R)
        _stamp(elev, base, nz, pts6, f, i, j, p[0], p[1], p[2], d[0], d[1], d[2],
               r_al, r_ac, rel, 0.0, 1.0, 0.0, cell, 1e9, 2.4)
        count += 1
    return count
