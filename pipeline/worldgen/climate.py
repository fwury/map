"""Coarse climate model shared by Stage 3 (rough climate + glacial history) and
Stage 5 (final climate).

Everything here runs on a regular latitude-longitude grid (default 1 degree,
~133 km on this planet); results are downscaled to the cube grid with the
lapse rate and the fine elevation by the stage modules.

Temperature: a two-dimensional seasonal energy-balance model (Budyko-Sellers /
North type) solved implicitly:

    C dT/dt = Q(1 - albedo) - (A + B T) + div(K grad T) - C_a u . grad T

* Q: daily-mean top-of-atmosphere insolation for the 28 degree tilt.
* C: heat capacity, large over ocean (60 m mixed layer), small over land, so
  interiors get large seasonal swings and coasts are mild.
* K: meridional/zonal heat transport by the atmosphere everywhere plus the
  ocean between ocean cells.
* u: prevailing surface winds of the three-cell circulation (trades,
  westerlies, polar easterlies) carrying ocean air onto windward coasts.
* albedo: cloud-inclusive planetary albedo rising with latitude, raised by snow
  cover on land (monthly surface temperature, with the lapse rate) and by sea ice.

T is a sea-level-equivalent temperature; surface temperature is T minus the
lapse rate times the surface height.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi
from scipy import sparse
from scipy.sparse.linalg import splu

S0 = 1361.0            # W/m2, Earth-like (mean climate is Earth's, PLAN.md section 1)
A_OLR = 190.0          # W/m2 at 0 C
B_OLR = 2.05           # W/m2/K
C_OCEAN = 2.4e8        # J/m2/K  (~60 m mixed layer)
C_LAND = 9.0e6
SEC_YEAR = 365.25 * 86400
MONTH_DAYS = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class Grid:
    def __init__(self, res_deg=1.0, radius_km=7645.0):
        self.res = res_deg
        self.nlat = int(round(180 / res_deg))
        self.nlon = int(round(360 / res_deg))
        self.lat = 90 - (np.arange(self.nlat) + 0.5) * res_deg           # north -> south rows
        self.lon = -180 + (np.arange(self.nlon) + 0.5) * res_deg
        self.R = radius_km
        self.phi = np.radians(self.lat)
        self.LAT = np.repeat(self.lat[:, None], self.nlon, 1)
        self.LON = np.repeat(self.lon[None, :], self.nlat, 0)
        self.area = np.cos(self.phi)[:, None] * np.ones((1, self.nlon))
        self.dx_km = np.radians(res_deg) * radius_km * np.cos(self.phi)   # zonal spacing per row
        self.dy_km = np.radians(res_deg) * radius_km

    def zmean(self, f):
        return (f * self.area).sum() / self.area.sum()


def from_cube(field, grid: Grid, oversample=4, how="mean"):
    """Area-average a cube field onto the lat-lon grid."""
    from . import sphere
    W = grid.nlon * oversample
    eq = sphere.cube_to_equirect(field.astype(np.float32), W)
    return eq.reshape(grid.nlat, oversample, grid.nlon, oversample).mean(axis=(1, 3))


def to_cube(f, n, lat6=None, lon6=None):
    """Bilinear sample of a lat-lon grid field at cube cell centres (periodic in lon)."""
    from . import sphere
    if lat6 is None:
        lat6, lon6 = sphere.cube_latlon(n)
    nlat, nlon = f.shape
    res = 180.0 / nlat
    y = (90 - lat6) / res - 0.5
    x = (lon6 + 180) / res - 0.5
    fp = np.concatenate([f[:, -1:], f, f[:, :1]], 1)
    fp = np.concatenate([fp[:1], fp, fp[-1:]], 0)
    return ndi.map_coordinates(fp, [np.clip(y + 1, 0, nlat + 1), x + 1], order=1, mode="nearest").astype(np.float32)


# ----------------------------------------------------------------- insolation
def insolation(lat_deg, day_of_year, tilt_deg=28.0, s0=S0):
    """Daily-mean TOA insolation (W/m2); circular orbit, day 0 = March equinox - 79 d
    (northern winter solstice ~ day 355 as on Earth)."""
    lam = 2 * np.pi * (day_of_year - 80.0) / 365.25          # solar longitude
    dec = np.arcsin(np.sin(np.radians(tilt_deg)) * np.sin(lam))
    phi = np.radians(lat_deg)
    cos_h0 = np.clip(-np.tan(phi) * np.tan(dec), -1, 1)
    h0 = np.arccos(cos_h0)
    return s0 / np.pi * (h0 * np.sin(phi) * np.sin(dec) + np.cos(phi) * np.cos(dec) * np.sin(h0))


# ----------------------------------------------------------------- winds
def surface_winds(lat, itcz=0.0, hadley=27.0, ferrel=60.0):
    """Zonal (u, + = eastward) and meridional (v, + = northward) prevailing surface
    wind (m/s) for a three-cell circulation, as functions of latitude. `itcz` shifts
    the whole pattern (seasonal migration)."""
    la = lat - itcz
    a = np.abs(la)
    s = np.sign(la) + (la == 0)
    u = np.where(a < hadley, -6.5 * np.sin(np.pi * a / hadley) - 1.0 * (a < hadley),
                 np.where(a < ferrel, 7.5 * np.sin(np.pi * (a - hadley) / (ferrel - hadley)),
                          -3.5 * np.sin(np.pi * (a - ferrel) / (90 - ferrel))))
    v = np.where(a < hadley, -2.5 * s * np.sin(np.pi * a / hadley),
                 np.where(a < ferrel, 1.5 * s * np.sin(np.pi * (a - hadley) / (ferrel - hadley)),
                          -1.0 * s * np.sin(np.pi * (a - ferrel) / (90 - ferrel))))
    return u, v


# ----------------------------------------------------------------- EBM
def _operator(grid: Grid, ocean_frac, K_atm, K_ocn, u_eff, Ca):
    """Sparse matrix for -div(K grad T) + Ca u dT/dx (per unit area, W/m2/K)."""
    nlat, nlon = grid.nlat, grid.nlon
    N = nlat * nlon
    idx = np.arange(N).reshape(nlat, nlon)
    R = grid.R * 1e3
    dphi = np.radians(grid.res)
    cphi = np.cos(grid.phi)
    rows, cols, vals = [], [], []

    def add(r, c, v):
        rows.append(r.ravel()); cols.append(c.ravel()); vals.append(v.ravel())

    oc = ocean_frac
    # zonal faces (between j and j+1, periodic)
    ocf = np.sqrt(oc * np.roll(oc, -1, 1))
    kx = K_atm + K_ocn * ocf                                          # W/K (per unit length factor below)
    gx = kx / (R * cphi[:, None] * dphi) ** 2 * R * R                 # -> W/m2/K at cell (normalised)
    i0 = idx; i1 = np.roll(idx, -1, 1)
    add(i0, i0, gx); add(i0, i1, -gx); add(i1, i1, gx); add(i1, i0, -gx)
    # meridional faces (between row i and i+1)
    cf = np.cos(np.radians(grid.lat[:-1] - grid.res / 2))           # cos at face
    ocm = np.sqrt(oc[:-1] * oc[1:])
    ky = K_atm + K_ocn * ocm
    gy_up = ky * cf[:, None] / (cphi[:-1, None] * dphi ** 2)
    gy_dn = ky * cf[:, None] / (cphi[1:, None] * dphi ** 2)
    a0 = idx[:-1]; a1 = idx[1:]
    add(a0, a0, gy_up); add(a0, a1, -gy_up); add(a1, a1, gy_dn); add(a1, a0, -gy_dn)
    # zonal advection, upwind (u > 0 eastward: take from west neighbour)
    dx = (R * cphi[:, None] * dphi)
    cu = Ca * np.abs(u_eff) / dx
    west = np.roll(idx, 1, 1); east = np.roll(idx, -1, 1)
    up = np.where(u_eff > 0, west, east)
    add(idx, idx, cu); add(idx, up, -cu)
    M = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(N, N))
    return M


def run_ebm(grid: Grid, land_frac, land_elev, lapse_K_km=7.5, tilt=28.0, dA=0.0, ice_frac=None,
            years=12, steps_per_month=6, K_atm=0.05, K_ocn=0.06, D_zonal=0.56, band_deg=5.0,
            Ca=6.0e5, u_scale=1.0, q_extra=None, alb_extra=None, log=print, c_land=None):
    """Seasonal EBM. land_frac, land_elev (m, mean height of land part), ice_frac
    (permanent land ice fraction) on the grid. dA: extra OLR term (W/m2): negative
    -> more greenhouse, positive -> less (LGM ~ +3.5).
    Returns monthly sea-level-equivalent temperature (12, nlat, nlon) and monthly
    sea-ice fraction."""
    oc = np.clip(1 - land_frac, 0, 1)
    ice_frac = np.zeros_like(land_frac) if ice_frac is None else ice_frac
    C = land_frac * (C_LAND if c_land is None else c_land) + oc * C_OCEAN
    lat = grid.LAT
    u, _ = surface_winds(lat)
    u_eff = u * u_scale
    # K is in units such that the operator gives W/m2/K: K_atm ~ D of North's EBM
    M = _operator(grid, oc, K_atm, K_ocn, u_eff, Ca)
    N = grid.nlat * grid.nlon
    # planetary (cloud-inclusive) albedo of snow-free surfaces
    s2 = np.sin(np.radians(lat)) ** 2
    alb0 = 0.255 + 0.17 * s2 + 0.03 * land_frac
    T = 14.0 - 40.0 * s2                                              # first guess
    days_per_step = MONTH_DAYS / steps_per_month
    month_start = np.concatenate([[0], np.cumsum(MONTH_DAYS)])[:-1]
    # Northern winter solstice ~ day 355 -> month 0 starts on day 0 = Jan 1
    lus = {}
    # large-scale meridional transport acts on the zonal mean of coarse bands
    nb = int(round(180 / band_deg))
    rpb = grid.nlat // nb
    w_row = grid.area[:, 0]
    bw = w_row.reshape(nb, rpb).sum(1)
    blat = np.radians(90 - (np.arange(nb) + 0.5) * band_deg)
    bface = np.cos(np.radians(90 - (np.arange(1, nb)) * band_deg))
    db = np.radians(band_deg)

    Cb = ((C * grid.area).reshape(nb, rpb, -1).sum((1, 2))) / (grid.area.reshape(nb, rpb, -1).sum((1, 2)))
    gb = D_zonal * bface / db / db                                # W/m2/K couplings between bands
    lu_b = {}

    def zonal_step(T, dt):
        """Implicit diffusion of band means; the change is applied uniformly in each band."""
        key = round(dt)
        if key not in lu_b:
            Lb = np.zeros((nb, nb))
            for i in range(nb - 1):
                ci, cj = gb[i] / np.cos(blat[i]), gb[i] / np.cos(blat[i + 1])
                Lb[i, i] += ci; Lb[i, i + 1] -= ci
                Lb[i + 1, i + 1] += cj; Lb[i + 1, i] -= cj
            lu_b[key] = np.linalg.inv(np.diag(Cb / dt) + Lb)
        Tb = (T.mean(1) * w_row).reshape(nb, rpb).sum(1) / bw
        Tb_new = lu_b[key] @ (Cb / dt * Tb)
        return np.repeat(Cb * (Tb_new - Tb) / dt, rpb)[:, None]      # W/m2 flux convergence
    Tm = np.zeros((12,) + land_frac.shape)
    sim = np.zeros((12,) + land_frac.shape)
    elev_land = np.maximum(land_elev, 0)
    for yr in range(years):
        for m in range(12):
            dt = days_per_step[m] * 86400
            key = round(dt)
            if key not in lus:
                lus[key] = splu((sparse.diags((C / dt + B_OLR).ravel()) + M).tocsc())
            acc = np.zeros_like(T); acc_si = np.zeros_like(T)
            for k in range(steps_per_month):
                day = month_start[m] + (k + 0.5) * days_per_step[m]
                Q = insolation(lat, day, tilt)
                # snow on land (surface temperature with lapse rate), sea ice on ocean
                Ts = T - lapse_K_km * elev_land / 1000.0
                snow = np.clip((-Ts - 1.0) / 8.0, 0, 1)
                si = np.clip((-T - 1.0) / 6.0, 0, 1)
                a_land = alb0 + (0.66 - alb0) * np.maximum(snow * 0.75, ice_frac)
                a_oc = alb0 + (0.58 - alb0) * si
                alb = land_frac * a_land + oc * a_oc
                if alb_extra is not None:
                    alb = alb + alb_extra
                rhs = C / dt * T + Q * (1 - alb) - (A_OLR + dA) + zonal_step(T, dt)
                if q_extra is not None:
                    rhs = rhs + q_extra
                T = lus[key].solve(rhs.ravel()).reshape(T.shape)
                acc += T; acc_si += si
            Tm[m] = acc / steps_per_month
            sim[m] = acc_si / steps_per_month
        if yr in (0, years - 1):
            log(f"    ebm year {yr}: global mean {grid.zmean(Tm.mean(0)):.2f} C")
    return Tm.astype(np.float32), sim.astype(np.float32)


# ----------------------------------------------------------------- precipitation (rough)
def zonal_precip(lat, hadley=27.0):
    """Earth-like zonal-mean precipitation (mm/yr) remapped to this planet's cells."""
    a = np.abs(lat)
    x = a * 30.0 / hadley                    # map subtropical minimum to the Hadley edge
    tab_x = [0, 6, 12, 18, 25, 30, 36, 45, 55, 62, 72, 82, 90]
    tab_p = [2100, 1900, 1350, 950, 600, 520, 700, 1050, 1050, 850, 450, 220, 150]
    return np.interp(np.where(a < hadley, x, 30 + (a - hadley) * 60.0 / (90 - hadley)), tab_x, tab_p)


def rough_precip(grid: Grid, land_frac, elev, T_ann, itcz=0.0, L_inland=2400.0, log=print):
    """Annual precipitation (mm/yr): zonal profile x moisture supply carried along
    the prevailing wind from the ocean, depleted inland and by mountain barriers,
    enhanced on windward slopes. Cold air holds less water (Clausius-Clapeyron)."""
    nlat, nlon = land_frac.shape
    u, v = surface_winds(grid.LAT, itcz)
    P0 = zonal_precip(grid.LAT - itcz)
    elev_l = np.maximum(elev, 0)
    moist = np.ones_like(land_frac)
    barrier = np.zeros_like(land_frac)
    # march along the zonal wind; two passes for wrap-around
    for i in range(nlat):
        east = u[i, 0] < 0           # easterlies blow from the east: march westward
        order = np.arange(nlon)[::-1] if east else np.arange(nlon)
        dx = grid.dx_km[i]
        m = 1.0; zmax = 0.0
        for rep in range(2):
            for j in order:
                lf = land_frac[i, j]
                # over water: moisture recovers; warm water evaporates more
                rec = np.exp(-dx / 500.0)
                evap = np.clip(np.exp(0.045 * (T_ann[i, j] - 15.0)), 0.25, 1.6)
                m_ocean = m * rec + (1 - rec) * evap
                m_land = m * np.exp(-dx / L_inland)
                # crossing high ground strips moisture (rain shadow)
                z = elev_l[i, j]
                rise = max(z - zmax, 0.0)
                m_land *= np.exp(-rise / 2600.0)
                zmax = max(zmax * np.exp(-dx / 700.0), z) if lf > 0.5 else zmax * np.exp(-dx / 250.0)
                m = lf * m_land + (1 - lf) * m_ocean
                if rep == 1:
                    moist[i, j] = m
                    barrier[i, j] = rise
    # windward uplift enhances precipitation
    orog = 1 + np.clip(barrier / 400.0, 0, 2.5)
    cc = np.clip(np.exp(0.045 * (T_ann - 12.0)), 0.3, 1.5)
    P = P0 * np.clip(moist, 0.12, 1.6) * orog * (0.45 + 0.55 * cc)
    # broaden (meridional mixing, fronts)
    P = ndi.gaussian_filter(P, (1.2, 1.2), mode=["nearest", "wrap"])
    return P.astype(np.float32)


# ----------------------------------------------------------------- ice sheets
RHO_I = 917.0


def plastic_profile_m(d_margin_km, g=11.77, tau=1.0e5):
    """Perfectly-plastic ice sheet surface height above bed (m) at distance d from
    the margin: h = sqrt(2 tau d / (rho g))."""
    return np.sqrt(2 * tau * np.maximum(d_margin_km, 0) * 1e3 / (RHO_I * g))


def mass_balance(Tm_surf, P_ann, ddf_ice=7.0, ddf_snow=3.5, sigma=4.5):
    """Annual surface mass balance (m ice eq./yr) from monthly surface temperature
    (C) and annual precipitation (mm/yr). Snowfall where the month is cold;
    melt from positive degree days (with day-to-day variability sigma)."""
    from scipy.special import erf
    Pm = P_ann[None] / 12.0 / 1000.0                    # m/month
    snow_frac = np.clip((1.5 - Tm_surf) / 4.0, 0, 1)
    acc = (Pm * snow_frac).sum(0)
    # expected positive degree days per month (Calov & Greve 2005)
    T = Tm_surf
    pdd_day = sigma / np.sqrt(2 * np.pi) * np.exp(-T * T / (2 * sigma * sigma)) + T / 2 * (1 + erf(T / (np.sqrt(2) * sigma)))
    pdd = (pdd_day * MONTH_DAYS[:, None, None]).sum(0)
    melt_snow = np.minimum(acc, pdd * ddf_snow / 1000.0)
    pdd_left = pdd - melt_snow / (ddf_snow / 1000.0)
    melt = melt_snow + pdd_left * ddf_ice / 1000.0
    return (acc - melt).astype(np.float32), acc.astype(np.float32), pdd.astype(np.float32)
