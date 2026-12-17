"""Volcano catalogue (Stage 8).

Stage 2 records every edifice it stamps (worldgen/volcanic.py RECORD ->
s02/volcanoes.json): arc stratovolcanoes, hotspot shields and seamount islands.
Here they are measured against the finished relief, typed and given an activity
state, and a few rift volcanic fields (clusters of small cinder cones) are added.

The result drives three things:
  * s08/volcanoes.json, the full catalogue (stage data);
  * the deep-zoom renderer, which draws each edifice as an analytic cone with its
    crater, caldera, lava flows, ash and plume (export: manifest veg.powers.volcanoes);
  * gazetteer POIs and encyclopedia stubs for the notable ones.

Types: stratovolcano, caldera, shield volcano, lava dome, cinder cone (members of a
volcanic field).  Activity: active (erupted in living memory, steaming), dormant,
extinct.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import sphere

TYPES = {1: "Stratovolcano", 2: "Caldera", 3: "Shield volcano", 4: "Cinder cone", 5: "Lava dome"}
ACTIVITY = {0: "Extinct", 1: "Dormant", 2: "Active"}


def _locate(lat, lon, n):
    p = sphere.latlon_to_xyz(np.asarray(lat, np.float64), np.asarray(lon, np.float64))
    f, a, b = sphere.xyz_to_face_ab(p)
    i = np.clip(((b + 1) / 2 * n).astype(int), 0, n - 1)
    j = np.clip(((a + 1) / 2 * n).astype(int), 0, n - 1)
    return f, i, j


def build(st: Path, R: float, rng, log=print):
    rec_path = st / "s02" / "volcanoes.json"
    if not rec_path.exists():
        log("no s02/volcanoes.json: re-run Stage 2 to record the volcanoes")
        return [], []
    recs = json.loads(rec_path.read_text())
    elev = np.load(st / "s06" / "elevation.npy", mmap_mode="r")
    ocean = np.load(st / "s06" / "ocean.npy", mmap_mode="r")
    temp = np.load(st / "s05" / "temperature.npy", mmap_mode="r")
    prec = np.load(st / "s05" / "precip.npy", mmap_mode="r")
    prov = np.load(st / "s02" / "province.npy", mmap_mode="r")
    n = elev.shape[1]
    km_cell = R * np.pi / 2 / n
    lat6, lon6 = None, None

    # checking the cell layout of _locate against the grid once
    xyz = sphere.cube_xyz(n)
    f0, i0, j0 = 2, n // 3, n // 5
    la, lo = sphere.xyz_to_latlon(xyz[f0, i0, j0][None])
    ff, ii, jj = _locate(la, lo, n)
    if (int(ff[0]), int(ii[0]), int(jj[0])) != (f0, i0, j0):
        raise RuntimeError(f"cube indexing mismatch {(f0, i0, j0)} vs {(ff, ii, jj)}")
    del xyz

    def stats(lat, lon, r_km):
        """summit (max within r) and ground (ring at ~2.4 r) of the final relief"""
        p = sphere.latlon_to_xyz(np.float64(lat), np.float64(lon))
        e = np.array([-p[1], p[0], 0.0]); e /= max(np.linalg.norm(e), 1e-9)
        nn = np.cross(p, e)
        def samp(rad_km, k):
            ang = np.linspace(0, 2 * np.pi, k, endpoint=False)
            q = p[None] + (np.cos(ang)[:, None] * nn + np.sin(ang)[:, None] * e) * (rad_km / R)
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            f, a, b = sphere.xyz_to_face_ab(q)
            i = np.clip(((b + 1) / 2 * n).astype(int), 0, n - 1)
            j = np.clip(((a + 1) / 2 * n).astype(int), 0, n - 1)
            return f, i, j
        best = -1e9
        for rr in (0.0, 0.5 * r_km, r_km):
            f, i, j = samp(max(rr, 0.01), 8)
            best = max(best, float(np.max(elev[f, i, j])))
        f, i, j = samp(max(2.4 * r_km, 2.5 * km_cell), 24)
        ring = np.asarray(elev[f, i, j], np.float64)
        f, i, j = _locate(lat, lon, n)
        return best, float(np.median(ring)), float(np.mean(ocean[f, i, j] if np.ndim(f) == 0 else ocean[f, i, j])), \
            float(temp[f, i, j]), float(prec[f, i, j]), int(prov[f, i, j])

    out = []
    for v in recs:
        if v["top"] <= 0 or v.get("atoll"):
            continue
        r_km = 0.5 * (v["r_al_km"] + v["r_ac_km"])
        summit, ground, wet_c, t, p, pv = stats(v["lat"], v["lon"], r_km)
        if summit <= 30:
            continue                      # drowned since, or removed by the author's coastline
        src = v["src"]
        rel_rec = v["top"] - v["base"] if src == "arc" else v["top"] - max(v["base"], ground)
        if src == "arc" and summit - ground > 1.3 * rel_rec:
            # island arcs: the cone stands on a broad submarine ridge that the smooth
            # relief already carries; only the cone itself is redrawn
            ground = summit - 1.3 * rel_rec
        rel = max(summit - ground, 0.8 * rel_rec if src == "arc" else 0.0)
        if rel < 150:
            continue
        top = min(ground + rel, 7600.0)
        u = rng.random()
        if src == "arc":
            kind = 2 if (rel > 1500 and u < 0.12) else 5 if u > 0.95 else 1
            a = rng.random()
            act = 2 if a < 0.2 else 1 if a < 0.55 else 0
            k = 2.4
            r = max(v["r_ac_km"], 4.0) * (1.25 if kind == 2 else 0.55 if kind == 5 else 1.0)
            if kind == 5:
                top = ground + min(rel, 900.0)
        else:
            age = v["age_myr"]
            kind = 3
            act = 2 if age < 0.8 else 1 if age < 2.5 else 0
            if src == "seamount":
                act = 0 if age > 4 else 1
            k = 1.35
            r = max(v["r_ac_km"], 5.0)
            if age > 6 and rng.random() < 0.3:
                kind = 2
        # calderas: the summit collapsed into a wide pit
        crater_r = {1: 0.09, 2: 0.42, 3: 0.12, 5: 0.05}[kind] * r
        crater_d = {1: 0.07 * (top - ground), 2: 0.35 * (top - ground), 3: 120.0, 5: 30.0}[kind]
        lake = bool(kind == 2 and p > 600 and t > -3)
        out.append({
            "lat": v["lat"], "lon": v["lon"], "type": kind, "activity": act, "src": src,
            "summit_m": round(top), "ground_m": round(ground), "r_km": round(r, 2), "k": k,
            "elong": round(max(v["r_al_km"], v["r_ac_km"]) / max(min(v["r_al_km"], v["r_ac_km"]), 0.1), 2)
            if kind == 3 else round(min(v["r_al_km"] / max(v["r_ac_km"], 0.1), 1.4), 2),
            "azimuth": v["azimuth"], "crater_r_km": round(crater_r, 2), "crater_d_m": round(crater_d),
            "lake": lake, "island": bool(ground < 0), "t_mean": round(t, 1), "precip_mm": round(p),
            "province": pv, "age_myr": v["age_myr"],
        })
    log(f"volcanoes from Stage 2: {len(out)} above sea level")

    # rift volcanic fields: clusters of small cinder cones on continental rifts
    pr = np.asarray(prov)
    oc = np.asarray(ocean)
    cand = np.flatnonzero(((pr == 7) & ~oc).reshape(-1))
    fields = []
    if cand.size:
        xyz = sphere.cube_xyz(n).reshape(-1, 3)
        rng.shuffle(cand)
        centres = []
        for c in cand:
            p = xyz[c]
            if any(np.dot(p, q) > np.cos(600 / R) for q in centres):
                continue
            centres.append(p)
            if len(centres) >= 7:
                break
        for fi, c in enumerate(centres):
            la0, lo0 = sphere.xyz_to_latlon(c[None])
            la0, lo0 = float(la0[0]), float(lo0[0])
            spread = rng.uniform(18, 45)
            m = int(rng.integers(10, 28))
            e_ = np.array([-c[1], c[0], 0.0]); e_ /= max(np.linalg.norm(e_), 1e-9)
            n_ = np.cross(c, e_)
            ang = rng.uniform(0, np.pi)
            ax = np.cos(ang) * n_ + np.sin(ang) * e_             # fields line up along the rift
            bx = np.cross(c, ax)
            act = 2 if rng.random() < 0.3 else 1
            cones = []
            for _ in range(m):
                q = c + (ax * rng.normal(0, spread) + bx * rng.normal(0, spread * 0.35)) / R
                q /= np.linalg.norm(q)
                la, lo = sphere.xyz_to_latlon(q[None])
                la, lo = float(la[0]), float(lo[0])
                f, i, j = _locate(la, lo, n)
                if ocean[f, i, j]:
                    continue
                g = float(elev[f, i, j])
                h = float(rng.uniform(60, 260))
                r = h / 1000 * rng.uniform(3.2, 4.5)
                cones.append({
                    "lat": round(la, 4), "lon": round(lo, 4), "type": 4, "activity": act if rng.random() < 0.25 else 0,
                    "src": "rift", "summit_m": round(g + h), "ground_m": round(g), "r_km": round(r, 2), "k": 2.0,
                    "elong": 1.0, "azimuth": 0.0, "crater_r_km": round(r * 0.28, 2), "crater_d_m": round(h * 0.3),
                    "lake": False, "island": False, "t_mean": round(float(temp[f, i, j]), 1),
                    "precip_mm": round(float(prec[f, i, j])), "province": 7, "age_myr": 0.0, "field": fi,
                })
            if len(cones) >= 5:
                fields.append({"lat": round(la0, 4), "lon": round(lo0, 4), "cones": len(cones), "activity": act,
                               "spread_km": round(spread * 2), "index": fi})
                out.extend(cones)
    log(f"volcanic fields: {len(fields)} ({sum(f['cones'] for f in fields)} cones)")
    return out, fields


def render_list(vs, unwarp=None):
    """Compact per-volcano rows for the deep-zoom renderer:
    [lat, lon, ground, summit, r_km, k, elong, azimuth, type, activity, crater_r, crater_d, lake]"""
    rows = []
    for v in vs:
        la, lo = v["lat"], v["lon"]
        if unwarp is not None:
            a, b = unwarp(la, lo)
            la, lo = float(a), float(b)
        rows.append([round(la, 4), round(lo, 4), v["ground_m"], v["summit_m"], v["r_km"], v["k"], v["elong"],
                     v["azimuth"], v["type"], v["activity"], v["crater_r_km"], v["crater_d_m"], int(v["lake"])])
    return rows
