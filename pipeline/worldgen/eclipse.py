"""Central solar eclipse paths of the two moons (Stage 8, Eclipse Tracks).

A small geometric model: the planet circles its star on a circular orbit, spins
about an axis tilted by the axial tilt, and each moon moves on a circular orbit
inclined to the ecliptic whose nodes regress.  At every conjunction where a moon
lies close enough to the ecliptic, the shadow axis is followed across the
day side in short time steps, and every 0.25-degree grid cell it passes within
the half-width of the central path is counted once for that eclipse.

The orbits follow world/planet.yaml: a year of 385.08 local days, Moon A with
a 35-day month of phases (the academy calendar's month), Moon B with a 12-day
month.  Distances come from Kepler's third law with the planet's mass (1.2 g at
1.2 Earth radii = 1.728 Earth masses).  Eclipses here are only a natural
by-product of the orbits: the map shows how often a central path crosses each
place.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HOUR = 1.0 / 25.0                # in local days (25 h)

MOONS = [
    # name, distance km, radius km, period (local days, sidereal), inclination deg,
    # node regression period (years), central-path half width km
    dict(name="Moon A", dist=527_600, radius=1737, period=32.09, incl=5.1, node_yr=15.7, half=60.0),
    dict(name="Moon B", dist=268_300, radius=1280, period=11.64, incl=3.4, node_yr=8.9, half=55.0),
]
YEAR_DAYS = 385.08               # local days per year (world/planet.yaml)


def _rot_axis(tilt_deg):
    e = np.radians(tilt_deg)
    z = np.array([0.0, np.sin(e), np.cos(e)])
    x = np.array([1.0, 0.0, 0.0])
    y = np.cross(z, x)
    return x, y, z


def simulate(R_km, tilt_deg=28.0, years=400, res=0.25, seed=5):
    """Count of central eclipses per grid cell (lat rows from +90, lon cols from -180)
    over `years`, for both moons.  Returns (count (H, W) float32, list of tracks)."""
    rng = np.random.default_rng(seed)
    H, W = int(180 / res), int(360 / res)
    count = np.zeros((H, W), np.float32)
    xb, yb, zb = _rot_axis(tilt_deg)
    sid = 1.0 / (1.0 + 1.0 / YEAR_DAYS)          # sidereal day in local (solar) days
    T = years * YEAR_DAYS
    tracks = []
    for mi, m in enumerate(MOONS):
        P = m["period"]; inc = np.radians(m["incl"]); d = m["dist"]
        syn = 1.0 / (1.0 / P - 1.0 / YEAR_DAYS)
        node_rate = -2 * np.pi / (m["node_yr"] * YEAR_DAYS)
        u0, O0 = rng.uniform(0, 2 * np.pi, 2)
        lim = np.arcsin(min(1.0, (R_km + m["half"]) / d)) * 1.15

        def moon_pos(t):
            u = u0 + 2 * np.pi * t / P
            O = O0 + node_rate * t
            cu, su, cO, sO = np.cos(u), np.sin(u), np.cos(O), np.sin(O)
            return d * np.stack([cO * cu - sO * su * np.cos(inc), sO * cu + cO * su * np.cos(inc), su * np.sin(inc)], -1)

        def sun_dir(t):
            lam = 2 * np.pi * t / YEAR_DAYS
            return np.stack([np.cos(lam), np.sin(lam), np.zeros_like(lam)], -1)

        # conjunctions: moon ecliptic longitude == sun longitude (approximate the
        # moon's longitude by its argument + node, good to a fraction of a degree)
        ts = np.arange(0, T, 0.02)
        mp = moon_pos(ts); sd = sun_dir(ts)
        cross = sd[:, 0] * mp[:, 1] / d - sd[:, 1] * mp[:, 0] / d   # sign change: passes the sun
        dot = (sd[:, :2] * mp[:, :2]).sum(1)
        idx = np.flatnonzero((np.sign(cross[:-1]) < 0) & (np.sign(cross[1:]) >= 0) & (dot[:-1] > 0))
        for i in idx:
            # refine linearly
            a, b = cross[i], cross[i + 1]
            tc = ts[i] + 0.02 * (-a) / (b - a)
            m3 = moon_pos(np.array([tc]))[0]
            beta = np.arcsin(m3[2] / np.linalg.norm(m3))
            if abs(beta) > lim:
                continue
            # follow the shadow axis
            tt = tc + np.arange(-0.35, 0.35, 1.0 / 25 / 60 * 1.5)       # 1.5-minute steps
            mpp = moon_pos(tt); s = sun_dir(tt)
            proj = (mpp * s).sum(1)
            perp = mpp - proj[:, None] * s
            r = np.linalg.norm(perp, axis=1)
            ok = (proj > 0) & (r < R_km)
            if not ok.any():
                continue
            pt = perp[ok] + np.sqrt(R_km ** 2 - r[ok] ** 2)[:, None] * s[ok]
            th = 2 * np.pi * tt[ok] / sid
            lat = np.degrees(np.arcsin(np.clip(pt @ zb / R_km, -1, 1)))
            lon = np.degrees(np.arctan2(pt @ yb, pt @ xb) - th)
            lon = (lon + 180) % 360 - 180
            tracks.append((mi, float(tc), lat, lon))
            # cells within the half width (approximate disc in degrees)
            hw = m["half"] / (R_km * np.pi / 180)
            hit = set()
            for la, lo in zip(lat, lon):
                cl = max(np.cos(np.radians(la)), 0.05)
                nr = int(np.ceil(hw / res)); nc = int(np.ceil(hw / cl / res))
                r0 = int((90 - la) / res); c0 = int((lo + 180) / res)
                for dr in range(-nr, nr + 1):
                    rr = r0 + dr
                    if rr < 0 or rr >= H:
                        continue
                    for dc in range(-nc, nc + 1):
                        if (dr * res) ** 2 + (dc * res * cl) ** 2 <= hw * hw:
                            hit.add((rr, (c0 + dc) % W))
            if hit:
                rr, cc = np.array(list(hit)).T
                count[rr, cc] += 1
    return count, tracks


def belt_shares(n_regions):
    """Share of each region under the seven most-hit tracks of the first moon model.

    The eclipse belts are gone from the map and the moons' orbits have changed since, so these
    tracks cannot be simulated again; Stages 13 and 14 keep the values they were built on, so
    that the traditions and the states' borders stay as they are."""
    d = json.loads((Path(__file__).parent / "data" / "eclipse_belt_regions.json").read_text())
    if d["regions"] != n_regions:
        raise ValueError(f"eclipse belt table is for {d['regions']} regions, not {n_regions}")
    v = np.zeros(n_regions)
    v[d["ids"]] = d["share"]
    return v
