"""Stage 5 climate physics on the coarse lat-lon grid: ocean currents, pressure,
winds, moisture transport, Köppen-Geiger. See stages/s05_climate.py."""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

from .climate import Grid, MONTH_DAYS

OMEGA_DAY_H = 25.0


def _zonal_run(mask, reverse=False):
    """For each cell, distance in cells to the nearest True cell along the row,
    looking west (default) or east, periodic."""
    nlat, nlon = mask.shape
    d = np.full(mask.shape, 9999, np.int32)
    for i in range(nlat):
        row = mask[i]
        if not row.any():
            continue
        idx = np.flatnonzero(row)
        j = np.arange(nlon)
        if not reverse:   # nearest True to the west (smaller j, wrapping)
            dd = (j[:, None] - idx[None, :]) % nlon
        else:
            dd = (idx[None, :] - j[:, None]) % nlon
        d[i] = dd.min(1)
    return d


def ocean_currents(g: Grid, land_frac, sst_ann=None):
    """Heat-flux anomaly (W/m2) from wind-driven gyres and SST anomaly pattern (K).

    Subtropical gyres (10-45 deg) carry warm water poleward along the western side
    of each ocean (east coasts of continents) and return cold water along the
    eastern side (west coasts) with coastal upwelling. Subpolar gyres (45-65)
    do the opposite: the eastern side of the ocean (west coasts) is bathed by the
    warm drift, the western side by a cold current from the pole."""
    land = land_frac > 0.5
    ocean = ~land
    dx = g.dx_km[:, None]
    dw = _zonal_run(land) * dx          # km to land westward (coast to the west = western boundary)
    de = _zonal_run(land, reverse=True) * dx
    a = np.abs(g.LAT)
    sub = np.clip(np.sin(np.pi * (a - 8) / 40), 0, 1) * (a < 48) * (a > 8)
    pol = np.clip(np.sin(np.pi * (a - 42) / 26), 0, 1) * (a > 42) * (a < 68)
    upw = np.clip(np.sin(np.pi * (a - 10) / 28), 0, 1) * (a > 10) * (a < 38)
    west_side = np.exp(-dw / 900.0)     # near a coast to the west
    east_side = np.exp(-de / 700.0)     # near a coast to the east
    basin = np.clip((dw + de) / 3000.0, 0, 1)   # only real ocean basins have gyres
    sst = (4.5 * sub * west_side - 5.0 * upw * east_side - 3.5 * pol * west_side + 4.0 * pol * east_side) * basin
    sst = np.where(ocean, sst, 0)
    sst = ndi.gaussian_filter(sst, (1.5, 2.0), mode=["nearest", "wrap"])
    q = 9.0 * sst                      # W/m2 heat convergence that produces it
    return q.astype(np.float32), sst.astype(np.float32)


def itcz_position(g: Grid, Tm, land_frac=None):
    """Latitude of the thermal equator (deg) for each month and longitude:
    the T-weighted mean latitude of the warmest band within +-30 deg, smoothed."""
    sel = np.abs(g.lat) <= 32
    lat = g.lat[sel]
    out = np.zeros((12, g.nlon), np.float32)
    if land_frac is not None:
        lfs = ndi.gaussian_filter(land_frac, (2, 4), mode=["nearest", "wrap"])
    for m in range(12):
        T = Tm[m][sel]
        if land_frac is not None:
            # summer land heats the boundary layer more than the EBM's column
            # temperature shows: the ITCZ swings further over land (monsoons)
            T = T + 2.5 * lfs[sel]
        w = np.exp((T - T.max(0)) / 2.0)
        pos = (w * lat[:, None]).sum(0) / w.sum(0)
        if land_frac is not None:
            # land in the summer-hemisphere tropics drags the ITCZ poleward
            # (West African / South Asian / Australian monsoons)
            season = np.sin(2 * np.pi * (m + 0.5 - 3.2) / 12.0)        # +1 in NH summer
            hemi = (g.lat > 4) & (g.lat < 26) if season > 0 else (g.lat < -4) & (g.lat > -26)
            lsum = ndi.gaussian_filter1d(lfs[hemi].mean(0), 5, mode="wrap")
            pos = pos + 16.0 * season * np.clip(lsum * 1.4, 0, 1)
        out[m] = ndi.gaussian_filter1d(pos, 6, mode="wrap")
    return np.clip(out, -24, 24)


def pressure(g: Grid, Tm, land_frac, itcz, bias=None):
    """Sea-level pressure (hPa) by month: zonal belts that follow the ITCZ, plus
    thermal highs over cold land and lows over hot land (monsoons)."""
    P = np.zeros((12,) + land_frac.shape, np.float32)
    for m in range(12):
        la = g.LAT - itcz[m][None, :] * (0.4 + 0.6 * np.clip((55 - np.abs(g.LAT)) / 20.0, 0, 1))
        a = np.abs(la)
        belt = (-6 * np.exp(-(la / 8.0) ** 2)                  # equatorial trough
                + 10 * np.exp(-((a - 31) / 9.0) ** 2)           # subtropical highs
                - 14 * np.exp(-((a - 60) / 9.0) ** 2)          # subpolar lows
                + 5 * np.exp(-((a - 88) / 10.0) ** 2))         # polar highs
        T = Tm[m]
        Tz = (T * (1 - land_frac)).sum(1, keepdims=True) / np.maximum((1 - land_frac).sum(1, keepdims=True), 1)
        anom = ndi.gaussian_filter(T - Tz, (2.5, 3.5), mode=["nearest", "wrap"])
        thermal = -np.where(anom > 0, 1.0, 0.55) * anom * ndi.gaussian_filter(land_frac, (2, 3), mode=["nearest", "wrap"])
        P[m] = 1013 + belt + thermal + (0 if bias is None else bias)
    return P


WIND_EQ_K = 1.2e4


def winds(g: Grid, P):
    """Surface wind (m/s) from pressure: geostrophic balance turned ~30 deg toward
    low pressure by friction; near the equator, flow straight down the gradient."""
    U = np.zeros_like(P); V = np.zeros_like(P)
    R = g.R * 1e3
    omega = 2 * np.pi / (OMEGA_DAY_H * 3600)
    f = 2 * omega * np.sin(np.radians(g.LAT))
    rho = 1.2
    dy = np.radians(g.res) * R
    dx = np.maximum(g.dx_km[:, None] * 1e3, 5e3)
    for m in range(12):
        p = P[m] * 100.0
        dpdx = (np.roll(p, -1, 1) - np.roll(p, 1, 1)) / (2 * dx)
        dpdy = -(np.roll(p, -1, 0) - np.roll(p, 1, 0)) / (2 * dy)       # rows run north -> south
        dpdy[0] = dpdy[1]; dpdy[-1] = dpdy[-2]
        fe = np.where(np.abs(f) < 2.5e-5, np.sign(f + 1e-12) * 2.5e-5, f)
        ug = -dpdy / (rho * fe)
        vg = dpdx / (rho * fe)
        # friction: rotate towards low pressure by 30 deg and slow down
        # (stronger in the tropics, where surface friction balances the weak
        # Coriolis force and trade winds blow ~45-55 deg across the isobars)
        trop = np.exp(-(g.LAT / 16.0) ** 2)
        ang = np.radians(30 + 22 * trop) * np.sign(f + 1e-12)
        ca, sa = np.cos(ang), np.sin(ang)
        fr = 0.8 - 0.35 * trop
        u = fr * (ug * ca - vg * sa)
        v = fr * (ug * sa + vg * ca)
        # equatorial: direct down-gradient flow blended in
        eq = np.exp(-(g.LAT / 7.0) ** 2)
        k = WIND_EQ_K
        u = (1 - eq) * u + eq * (-dpdx * k)
        v = (1 - eq) * v + eq * (-dpdy * k)
        sp = np.hypot(u, v)
        s = np.where(sp > 12, 12 / np.maximum(sp, 1e-6), 1)
        U[m] = ndi.gaussian_filter(u * s, 1.0, mode=["nearest", "wrap"])
        V[m] = ndi.gaussian_filter(v * s, 1.0, mode=["nearest", "wrap"])
    return U, V


def climate_intents(g: Grid, intents, seed=0):
    """Rasterise world/climate/intents.yaml onto the 1-degree grid: (wet, dry) in
    0..1. Shapes are discs (at, radius) or capsules (from, to, width) in degrees,
    with a smooth falloff and a noise-warped edge so they never read as circles."""
    from .sphere import latlon_to_xyz
    wet = np.zeros(g.LAT.shape, np.float32); dry = np.zeros(g.LAT.shape, np.float32)
    if not intents:
        return wet, dry
    la, lo = np.radians(g.LAT), np.radians(g.LON)
    pts = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)
    rng = np.random.default_rng(seed + 71)
    warp = ndi.gaussian_filter(rng.standard_normal(g.LAT.shape), (4, 5), mode=["nearest", "wrap"])
    warp = warp / (warp.std() + 1e-9)
    for it in intents:
        if "at" in it:
            d = np.degrees(np.arccos(np.clip(pts @ latlon_to_xyz(*it["at"]), -1, 1)))
            r = float(it["radius"])
        else:
            a_, b_ = latlon_to_xyz(*it["from"]), latlon_to_xyz(*it["to"])
            n = np.cross(a_, b_); n /= np.linalg.norm(n)
            # distance to the great-circle segment: to the arc if the foot lies between ends
            foot = pts - (pts @ n)[..., None] * n
            foot /= np.maximum(np.linalg.norm(foot, axis=-1, keepdims=True), 1e-9)
            on = (np.cross(a_, foot) @ n >= 0) & (np.cross(foot, b_) @ n >= 0)
            d_arc = np.degrees(np.arcsin(np.clip(np.abs(pts @ n), 0, 1)))
            d_end = np.degrees(np.minimum(np.arccos(np.clip(pts @ a_, -1, 1)), np.arccos(np.clip(pts @ b_, -1, 1))))
            d = np.where(on, d_arc, d_end)
            r = float(it["width"])
        d = d + 0.22 * r * warp
        w = np.clip(1 - d / r, 0, 1)
        w = np.clip((w * w * (3 - 2 * w)) * 1.6, 0, 1) * float(it.get("strength", 1.0))
        if it["kind"] == "wet":
            wet = np.maximum(wet, w)
        elif it["kind"] == "dry":
            dry = np.maximum(dry, w)
    return np.clip(wet, 0, 1), np.clip(dry, 0, 1)


MIX = {'recycle': 0.5, 'mix': 0.3, 'eddy': 2.0, 'lift': 150.0, 'trop_recycle': 0.3}
# ocean evaporation scale (sets how much moisture the atmosphere carries over land)
EVAP = 0.40


def moisture(g: Grid, U, V, Tm, land_frac, elev, sst_anom, steps=240, k_rain=0.035, wet=None, dry=None,
             log=print):
    """Monthly precipitation (mm/month) from a 2D moisture budget:

        dq/dt + V . grad q = E - P

    q: precipitable water (mm). E: evaporation over water (warmer water and
    stronger wind evaporate more) and recycling over land. P: q / tau, faster where
    air converges (fronts, ITCZ), rises over terrain (orographic), or is near
    saturation; slower in subsiding dry air. Upwind advection, iterated to a
    steady state for each month."""
    R = g.R * 1e3
    dy = np.radians(g.res) * R
    dx = np.maximum(g.dx_km[:, None] * 1e3, 5e3)
    dt = 1.5 * 3600.0
    oc = 1 - land_frac
    out = np.zeros_like(Tm)
    el = np.maximum(elev, 0)
    hx = (np.roll(el, -1, 1) - np.roll(el, 1, 1)) / (2 * dx)
    hy = -(np.roll(el, -1, 0) - np.roll(el, 1, 0)) / (2 * dy)
    hy[0] = 0; hy[-1] = 0
    q = np.full(land_frac.shape, 20.0)
    for m in range(12):
        # keep the explicit upwind scheme stable (Courant <= 0.9), which slows
        # the zonal flow only very close to the poles
        u = np.clip(U[m], -0.45 * dx / dt, 0.45 * dx / dt)
        v = np.clip(V[m], -0.45 * dy / dt, 0.45 * dy / dt)
        T = Tm[m]
        Ts = T - 7.5 * el / 1000.0
        qsat = 6.0 * np.exp(0.058 * np.clip(Ts, -45, 40)) + 1.0        # mm column capacity (~Clausius-Clapeyron)
        sst = T + sst_anom
        wind = np.hypot(u, v)
        evap_o = EVAP * oc * np.clip(0.11 * np.exp(0.055 * np.clip(sst, -2, 32)) * (0.5 + 0.12 * wind), 0, 2.2)  # mm/3h
        evap_o = np.where(sst < -1.5, evap_o * 0.1, evap_o)              # sea ice
        div = ((np.roll(u, -1, 1) - np.roll(u, 1, 1)) / (2 * dx)
               - (np.roll(v, -1, 0) - np.roll(v, 1, 0)) / (2 * dy))
        conv = np.clip(-div * 1.2e5, 0, 3)
        subs = np.clip(div * 1.2e5, 0, 2)
        lift = np.clip((u * hx + v * hy) * MIX['lift'], 0, 6)                 # orographic uplift
        lee = np.clip(-(u * hx + v * hy) * MIX['lift'] * 0.5, 0, 2)
        # mid-latitude storm tracks: frontal lifting along the polar front
        front = 1 + 3.5 * np.exp(-((np.abs(g.LAT) - 52) / 14.0) ** 2)
        eddy = 0.08 + 0.22 * np.exp(-((np.abs(g.LAT) - 45) / 18.0) ** 2)
        # evapotranspiration recycles rain; warm, vegetated land recycles more
        # (rainforest interiors get ~half their rain from their own forest)
        rec = MIX['recycle'] + MIX['trop_recycle'] * np.clip((T - 16) / 8.0, 0, 1)
        # climate intents (biome feedbacks the 1-degree model can't grow by itself):
        # wet = deep-rooted forest keeps transpiring through the dry season;
        # dry = bright, dusty desert surface feeds subsidence and recycles little
        forest_et = 0.0
        if wet is not None:
            rec = np.minimum(rec + 0.25 * wet, 0.92)
            forest_et = 0.25 * wet * land_frac * np.clip((T - 16) / 8.0, 0, 1)   # mm per step (~3 mm/day)
        dryf = 0.0
        wetf = 1.0 if wet is None else 1 + 0.8 * wet * land_frac     # daily convection over the forest
        if dry is not None:
            rec = rec * (1 - 0.8 * dry)
            dryf = 2.5 * dry
        acc = np.zeros_like(T)
        for it in range(steps):
            # upwind advection
            qw = np.roll(q, 1, 1); qe = np.roll(q, -1, 1)
            qn = np.roll(q, 1, 0); qs = np.roll(q, -1, 0)
            qn[0] = q[0]; qs[-1] = q[-1]
            dqdx = np.where(u > 0, (q - qw), (qe - q)) / dx
            dqdy = np.where(v > 0, (q - qs), (qn - q)) / dy   # v>0 northward: upstream is the southern row
            adv = -(u * dqdx + v * dqdy) * dt
            rh = q / qsat
            rate = 0.5 * (k_rain * wetf * (front + 1.5 * conv + 1.6 * lift) * np.clip(rh - 0.25, 0, None) ** 1.4
                    / (1 + 1.2 * subs + lee + dryf) + 0.6 * np.clip(rh - 1, 0, None))
            P = q * np.clip(rate, 0, 0.95)
            Pl = P * land_frac
            E = evap_o + land_frac * rec * P + forest_et            # land recycling (evapotranspiration)
            q = np.clip(q + adv + E - P + 0.0 * Pl, 0, None)
            q = ndi.uniform_filter(q, 3, mode=["nearest", "wrap"]) * MIX['mix'] + q * (1 - MIX['mix'])
            # transient eddies (storms) carry moisture poleward: meridional mixing,
            # strongest in the mid-latitudes
            qn2 = np.roll(q, 1, 0); qs2 = np.roll(q, -1, 0)
            qn2[0] = q[0]; qs2[-1] = q[-1]
            q = q + MIX['eddy'] * eddy * (qn2 + qs2 - 2 * q)
            if it >= steps // 2:
                acc += P
        out[m] = acc / (steps - steps // 2) * (24 / 1.5) * MONTH_DAYS[m]
    return out


# ------------------------------------------------------------- Köppen-Geiger
KOPPEN = ["none", "Af", "Am", "Aw", "BWh", "BWk", "BSh", "BSk", "Csa", "Csb", "Csc", "Cwa", "Cwb", "Cwc",
          "Cfa", "Cfb", "Cfc", "Dsa", "Dsb", "Dsc", "Dsd", "Dwa", "Dwb", "Dwc", "Dwd", "Dfa", "Dfb", "Dfc", "Dfd",
          "ET", "EF"]
KOPPEN_NAMES = {
    "Af": "Tropical rainforest", "Am": "Tropical monsoon", "Aw": "Tropical savanna",
    "BWh": "Hot desert", "BWk": "Cold desert", "BSh": "Hot steppe", "BSk": "Cold steppe",
    "Csa": "Mediterranean, hot summer", "Csb": "Mediterranean, warm summer", "Csc": "Mediterranean, cool summer",
    "Cwa": "Monsoon subtropical", "Cwb": "Subtropical highland", "Cwc": "Cold subtropical highland",
    "Cfa": "Humid subtropical", "Cfb": "Oceanic", "Cfc": "Subpolar oceanic",
    "Dsa": "Continental dry-summer, hot", "Dsb": "Continental dry-summer, warm", "Dsc": "Subarctic dry-summer",
    "Dsd": "Subarctic dry-summer, extreme", "Dwa": "Monsoon continental, hot", "Dwb": "Monsoon continental, warm",
    "Dwc": "Monsoon subarctic", "Dwd": "Monsoon subarctic, extreme", "Dfa": "Humid continental, hot summer",
    "Dfb": "Humid continental, warm summer", "Dfc": "Subarctic", "Dfd": "Subarctic, extreme winter",
    "ET": "Tundra", "EF": "Ice cap",
}
KOPPEN_COLORS = {
    "Af": (0, 0, 254), "Am": (0, 119, 255), "Aw": (70, 169, 250), "BWh": (254, 0, 0), "BWk": (254, 150, 149),
    "BSh": (245, 165, 0), "BSk": (255, 219, 99), "Csa": (255, 255, 0), "Csb": (198, 199, 0), "Csc": (150, 150, 0),
    "Cwa": (150, 255, 150), "Cwb": (99, 199, 100), "Cwc": (50, 150, 51), "Cfa": (198, 255, 78), "Cfb": (102, 255, 51),
    "Cfc": (51, 199, 1), "Dsa": (255, 0, 254), "Dsb": (198, 0, 199), "Dsc": (150, 50, 149), "Dsd": (150, 100, 149),
    "Dwa": (171, 177, 255), "Dwb": (90, 119, 219), "Dwc": (76, 81, 181), "Dwd": (50, 0, 135), "Dfa": (0, 255, 255),
    "Dfb": (56, 199, 255), "Dfc": (0, 126, 125), "Dfd": (0, 69, 94), "ET": (178, 178, 178), "EF": (104, 104, 104),
}


def koppen(T, P, lat):
    """Köppen-Geiger (Peel et al. 2007 / Beck et al. 2018 thresholds). T: monthly
    mean temperature (12, ...) C, P: monthly precipitation (12, ...) mm, lat for
    the summer half-year. Returns class index into KOPPEN."""
    Tann = T.mean(0); Pann = P.sum(0)
    Tmax = T.max(0); Tmin = T.min(0)
    north = lat >= 0
    summer = np.zeros(T.shape, bool)
    summer[3:9] = True                      # Apr-Sep
    summer = np.where(north[None], summer, ~summer)
    Ps = np.where(summer, P, 0).sum(0); Pw = Pann - Ps
    Psdry = np.where(summer, P, 1e9).min(0); Pwdry = np.where(~summer, P, 1e9).min(0)
    Pswet = np.where(summer, P, -1).max(0); Pwwet = np.where(~summer, P, -1).max(0)
    Pdry = P.min(0)
    pth = np.where(Pw >= 0.7 * Pann, 2 * Tann, np.where(Ps >= 0.7 * Pann, 2 * Tann + 28, 2 * Tann + 14))
    n10 = (T > 10).sum(0)
    cls = np.zeros(Tann.shape, np.uint8)
    idx = {k: i for i, k in enumerate(KOPPEN)}

    def setc(mask, name):
        cls[mask & (cls == 0)] = idx[name]

    # E
    setc(Tmax < 0, "EF"); setc(Tmax < 10, "ET")
    # B
    arid = Pann < 10 * pth
    hot = Tann >= 18
    setc(arid & (Pann < 5 * pth) & hot, "BWh"); setc(arid & (Pann < 5 * pth), "BWk")
    setc(arid & hot, "BSh"); setc(arid, "BSk")
    # A
    trop = Tmin >= 18
    setc(trop & (Pdry >= 60), "Af")
    setc(trop & (Pdry >= 100 - Pann / 25), "Am")
    setc(trop, "Aw")
    # C and D
    s_dry = (Psdry < 40) & (Psdry < Pwwet / 3)
    w_dry = Pwdry < Pswet / 10
    third = np.where(Tmax >= 22, "a", np.where(n10 >= 4, "b", "c"))
    for grp, gm in (("C", (Tmin > 0) & (Tmin < 18)), ("D", Tmin <= 0)):
        for prec, pm in (("s", s_dry & ~(w_dry & (Pwwet > 0))), ("w", w_dry), ("f", np.ones_like(gm))):
            for t3 in ("a", "b", "c"):
                m = gm & pm & (third == t3)
                if grp == "D" and t3 == "c":
                    setc(m & (Tmin < -38), f"D{prec}d")
                setc(m, f"{grp}{prec}{t3}")
    return cls
