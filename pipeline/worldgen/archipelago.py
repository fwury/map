"""Archipelago synthesis modelled on real island regions (e.g. the Malay archipelago).

An archipelago is not uniform noise. It is built from distinct parts:
  * shelf platforms: shallow (<100 m) continental shelf carrying a few very large,
    lobed islands (Borneo / Sumatra on the Sunda shelf)
  * contorted fragments: microcontinent slivers squeezed by colliding arcs, with
    long curving arms (Sulawesi, Halmahera)
  * volcanic arcs: curved chains of elongated islands along small circles, with gaps,
    and a deep trench on the convex side (Java -> Lesser Sunda, the Philippines)
  * deep basins between all of them (Banda, Celebes and Sulu seas)
Fringing islets are added globally elsewhere.
"""
from __future__ import annotations

import numpy as np

from . import noise


def _tangent_basis(c, m):
    e1 = m - np.dot(m, c) * c
    e1 /= np.linalg.norm(e1)
    return e1, np.cross(c, e1)


def make_arcs(pts, region, rng, n_arcs, min_sep_deg=7.0):
    """Pick non-overlapping arc geometry inside the region."""
    cand = np.flatnonzero(region > 0.7)
    arcs = []
    if len(cand) == 0:
        return arcs
    mids = []
    tries = 0
    while len(arcs) < n_arcs and tries < n_arcs * 40:
        tries += 1
        p = pts[rng.choice(cand)].astype(np.float64)
        if any(np.degrees(np.arccos(np.clip(np.dot(p, m), -1, 1))) < min_sep_deg for m in mids):
            continue
        mids.append(p)
        r = np.radians(rng.uniform(7.0, 20.0))           # gentle curvature, like the Sunda arc
        length = rng.uniform(700, 2800) / 7645.0          # arc length (rad on the sphere)
        t = rng.normal(size=3); t -= np.dot(t, p) * p; t /= np.linalg.norm(t)
        c = p * np.cos(r) + t * np.sin(r)
        e1, e2 = _tangent_basis(c, p)
        arcs.append({"c": c, "r": r, "e1": e1, "e2": e2,
                     "half": min(length / (2 * np.sin(r)), np.radians(80)),
                     "w": np.radians(rng.uniform(0.3, 0.6)),
                     "trench": rng.random() < 0.8})
    return arcs


def archipelago_value(pts, region, perm, rng, n_arcs=42):
    """Returns (v, trench_m): v is a land-field value in 'cont' units (0 = coastline),
    to be blended in with the region weight; trench_m is extra depth (negative)."""
    n = len(pts)
    # strongly warped coordinates -> curving, lobed shapes
    q = noise.warp(pts, 0.05, 7.0, 4, perm, 201.0)
    q = noise.warp(q, 0.02, 25.0, 3, perm, 211.0)

    # deep basin floor everywhere by default
    v = np.full(n, -0.75, np.float32)

    # shelf platforms (few, broad) carrying large lobed islands
    plat = noise.fbm(q, 9.0, 4, 2.0, 0.5, 221.0, perm, False)
    shelf = np.clip((plat - 0.04) / 0.08, 0, 1)
    big = noise.fbm(q, 22.0, 8, 2.1, 0.55, 223.0, perm, False)
    v = np.maximum(v, -0.75 + 0.62 * shelf)                       # -> shallow shelf (~-0.13)
    # contorted fragments: ridged noise on strongly warped space gives long arms
    frag = noise.fbm(q, 16.0, 7, 2.0, 0.55, 227.0, perm, True)
    # big shelf islands: lobed, but with ridged arms and embayments rather than blobs
    v = np.maximum(v, np.where(shelf > 0.5, (plat - 0.10) * 2.0 + 0.7 * big + 0.9 * (frag - 0.55) + 0.02, -1))
    v = np.maximum(v, (frag - 0.64) * 2.4 + 0.3 * big)
    # scattered small islands and islets everywhere in the region (power-law sizes)
    isl = noise.fbm(q, 48.0, 5, 2.1, 0.55, 229.0, perm, True)
    v = np.maximum(v, (isl - 0.78) * 3.0 + 0.4 * big)

    # volcanic arcs
    trench = np.zeros(n, np.float32)
    seg = noise.fbm(pts, 60.0, 4, 2.0, 0.5, 233.0, perm, False)
    bump = noise.fbm(pts, 140.0, 4, 2.0, 0.5, 239.0, perm, False)
    for a in make_arcs(pts, region, rng, n_arcs, min_sep_deg=5.0):
        d = np.arccos(np.clip(pts @ a["c"].astype(np.float32), -1, 1)) - a["r"]   # + = convex side
        near = np.abs(d) < 6 * a["w"]
        if not near.any():
            continue
        idx = np.flatnonzero(near)
        p = pts[idx]
        az = np.arctan2(p @ a["e2"].astype(np.float32), p @ a["e1"].astype(np.float32))
        along = np.clip(1 - (np.abs(az) / a["half"]) ** 4, 0, 1)
        dd = d[idx]
        ridge = np.exp(-(dd / a["w"]) ** 2) * along
        # chain of islands with gaps: segmentation + small bumps
        val = ridge * (0.85 + 1.3 * seg[idx] + 0.7 * bump[idx]) - 0.30
        v[idx] = np.maximum(v[idx], val)
        if a["trench"]:
            t = -np.exp(-((dd - 3.2 * a["w"]) / (1.2 * a["w"])) ** 2) * along * 5500
            trench[idx] = np.minimum(trench[idx], t)
    return v, trench
