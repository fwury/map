"""Stage 3: rough climate and glacial history (PLAN.md section 4, P3).

Runs the coarse seasonal energy-balance climate (worldgen.climate) for two
states and derives the ice from surface mass balance:

* LGM: greenhouse forcing lowered (+3.6 W/m2 of outgoing radiation, CO2 ~190 ppm
  plus dust), sea level 120 m lower (shelves exposed). Ice sheets nucleate where
  the annual mass balance is positive and spread until each sheet's total budget
  (accumulation minus melt over its area) closes; their own height cools them
  (lapse rate), which lets them grow, and the albedo of the ice is fed back into
  the climate. Two climate <-> ice cycles.
* Today: same climate with today's forcing and coastline, starting from the LGM
  ice. Sheets shrink until their budgets close again; whatever survives is
  today's ice (a Greenland can outlive its climate because it is high).

Fine detail (cube grid): monthly temperature is downscaled with the lapse rate
and the real elevation; mountain glaciers come from the fine mass balance.
LGM valley glaciers extend downslope. Perennial sea ice where the warmest month
stays below freezing. Permafrost from the mean annual ground temperature.

Outputs (build/stages/s03): temperature (annual mean surface, today), precip,
t_jan, t_jul, ice (today), lgm_ice, lgm_ice_thick (m), permafrost (today/LGM),
lgm_land, glaciated (ever glaciated at the LGM), lake_district, climate.npz
(coarse fields), stats.json.
"""
from __future__ import annotations

import json
import time

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from .. import climate, noise, sphere
from ..planet import BUILD, load_planet

S2 = BUILD / "stages" / "s02"
OUT = BUILD / "stages" / "s03"
LGM_SEA_LEVEL = -120.0
LGM_DA = 8.5
# Land-surface feedbacks the energy-balance model lacks at the LGM (snow that
# persists into summer, tundra replacing forest, dust): extra cooling of land
# poleward of 35 degrees, up to this many K at 60 degrees and beyond.
LGM_LAND_FEEDBACK_K = 6.0
# Holocene thermal maximum (summer insolation peak) during deglaciation, K
DEGLACIAL_PULSE_K = 6.0


def _grid_xyz(g):
    return sphere.latlon_to_xyz(g.LAT.ravel(), g.LON.ravel())


def _dist_to_margin_km(sheet, g, xyz):
    """Distance (km) from each sheet cell to the nearest non-sheet cell."""
    d = np.zeros(sheet.shape, np.float32)
    if not sheet.any():
        return d
    out = ~sheet.ravel()
    tree = cKDTree(xyz[out])
    dd, _ = tree.query(xyz[sheet.ravel()], workers=-1)
    d.ravel()[np.flatnonzero(sheet.ravel())] = 2 * np.arcsin(np.clip(dd / 2, 0, 1)) * g.R
    return d


def _label(mask):
    """Connected components on the lat-lon grid, periodic in longitude."""
    lab, n = ndi.label(mask, structure=np.ones((3, 3)))
    # merge across the date line
    for i in np.flatnonzero(mask[:, 0] & mask[:, -1]):
        a, b = lab[i, 0], lab[i, -1]
        if a != b:
            lab[lab == b] = a
    return lab


def ice_sheets(g, Tm, P, bed, allow, start, lapse, gravity_g, bed_hi=None, iters=80, log=print):
    """Grow/shrink ice sheets until each closes its mass budget.

    Tm: monthly sea-level-equivalent temperature (12, nlat, nlon); P: annual
    precipitation (mm/yr); bed: mean bed elevation (m, relative to the sea level
    of this state); allow: cells ice may occupy; start: initial sheet."""
    xyz = _grid_xyz(g)
    area = g.area
    sheet = start & allow
    g_ms = 9.81 * gravity_g
    h = np.zeros(bed.shape, np.float32)
    bal = None
    for it in range(iters):
        if it % 4 == 0:
            d = _dist_to_margin_km(sheet, g, xyz)
            h = np.where(sheet, climate.plastic_profile_m(d + g.dy_km * 0.5, g=g_ms), 0).astype(np.float32)
            # isostatic depression: bed sinks ~ rho_i / rho_m of the load
            zs = np.maximum(bed, 0) + h * (1 - 917.0 / 3300.0)
            Ts = Tm - lapse * zs[None] / 1000.0
            # high cold ice domes starve of snow (elevation-desert effect)
            Pe = P * np.exp(-np.maximum(zs - 1200.0, 0) / 2800.0)
            bal, _, _ = climate.mass_balance(Ts, Pe)
            # strong sun at low latitudes melts ice even in sub-freezing air
            # (sublimation, radiation): no ice sheets on subtropical plateaus
            bal = bal - 2.0 * np.clip((42.0 - np.abs(g.LAT)) / 12.0, 0, 1)
            if bed_hi is not None:        # nucleation on the highlands of a cell
                zh = np.maximum(bed_hi, 0) + h * (1 - 917.0 / 3300.0)
                bal_hi, _, _ = climate.mass_balance(Tm - lapse * zh[None] / 1000.0, P)
                bal_hi = bal_hi - 2.0 * np.clip((42.0 - np.abs(g.LAT)) / 12.0, 0, 1)
            else:
                bal_hi = bal
        changed = 0
        if it == 0 and not sheet.any():
            sheet = (bal_hi > 0) & allow
        nuc = (bal_hi > 0.05) & allow & ~sheet      # new nucleation centres
        sheet = sheet | nuc
        lab = _label(sheet)
        nl = lab.max()
        if nl == 0:
            break
        budget = np.bincount(lab.ravel(), weights=(bal * area).ravel(), minlength=nl + 1)
        ring = ndi.binary_dilation(sheet, np.ones((3, 3)), iterations=1) & ~sheet & allow
        # which component a ring cell would join
        near = ndi.grey_dilation(lab, size=(3, 3))
        new_sheet = sheet.copy()
        for k in range(1, nl + 1):
            B = budget[k]
            if B > 0:
                cand = np.flatnonzero((ring & (near == k)).ravel())
                if len(cand) == 0:
                    continue
                bv = bal.ravel()[cand]
                o = np.argsort(-bv)
                cost = np.cumsum(np.minimum(bv[o], 0) * area.ravel()[cand[o]])
                take = cand[o][cost > -0.5 * B]
                new_sheet.ravel()[take] = True
                changed += len(take)
            else:
                comp = np.flatnonzero((lab == k).ravel())
                edge = comp[~ndi.binary_erosion(lab == k, np.ones((3, 3))).ravel()[comp]]
                bv = bal.ravel()[edge]
                o = np.argsort(bv)
                gain = np.cumsum(-bv[o] * area.ravel()[edge[o]])
                drop = edge[o][np.concatenate([[True], gain[:-1] < -B])]
                new_sheet.ravel()[drop] = False
                changed += len(drop)
        sheet = new_sheet
        if changed == 0 and it % 4 == 3:
            break
    d = _dist_to_margin_km(sheet, g, xyz)
    h = np.where(sheet, climate.plastic_profile_m(d + g.dy_km * 0.5, g=g_ms), 0).astype(np.float32)
    log(f"    ice sheets: {it + 1} iterations, {sheet.sum()} cells")
    return sheet, h, bal


def run(n: int = 2048) -> dict:
    t0 = time.time()
    planet = load_planet()
    R = planet.radius_km
    lapse = planet.lapse_rate_K_per_km
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    seed = planet.seed
    perm = noise.make_perm(seed + 3)

    elev = np.load(S2 / "elevation.npy")                       # (6,n,n)
    prov = np.load(S2 / "province.npy")
    shape = elev.shape
    n = shape[1]
    xyz = sphere.cube_xyz(n).astype(np.float32)
    pts = xyz.reshape(-1, 3)
    lat6, lon6 = sphere.cube_latlon(n)
    area_c = np.broadcast_to(sphere.cube_cell_area(n)[None], shape).astype(np.float64)
    log("loaded stage 2")

    g = climate.Grid(1.0, R)
    lf_now = climate.from_cube((elev > 0).astype(np.float32), g)
    lf_lgm = climate.from_cube((elev > LGM_SEA_LEVEL).astype(np.float32), g)
    allow_lgm = climate.from_cube((elev > -450).astype(np.float32), g) > 0.45
    allow_now = lf_now > 0.45
    landmean = lambda lf, thr: np.where(lf > 0.01, climate.from_cube(np.maximum(elev - thr, 0), g) / np.maximum(lf, 1e-3), 0)
    el_now = landmean(lf_now, 0.0)
    el_lgm = landmean(lf_lgm, LGM_SEA_LEVEL)
    # ice nucleates on the highlands of a cell, not its mean: use mean + 0.6 sd
    sq = lambda lf, thr: np.where(lf > 0.01, climate.from_cube(np.maximum(elev - thr, 0) ** 2, g) / np.maximum(lf, 1e-3), 0)
    hi_now = el_now + 0.6 * np.sqrt(np.maximum(sq(lf_now, 0.0) - el_now ** 2, 0))
    hi_lgm = el_lgm + 0.6 * np.sqrt(np.maximum(sq(lf_lgm, LGM_SEA_LEVEL) - el_lgm ** 2, 0))
    log("coarse grid")

    # ------------------------------------------------------------- LGM
    ice_frac = np.zeros_like(lf_now)
    sheet_lgm = np.zeros(lf_now.shape, bool)
    h_lgm = np.zeros(lf_now.shape, np.float32)
    for cyc in range(2):
        Tm_lgm, si_lgm = climate.run_ebm(g, lf_lgm, el_lgm + 0.73 * h_lgm, lapse, planet.axial_tilt_deg,
                                         dA=LGM_DA, ice_frac=ice_frac, years=10 if cyc else 12, log=log)
        fb = -LGM_LAND_FEEDBACK_K * np.clip((np.abs(g.LAT) - 35.0) / 25.0, 0, 1) * np.clip(lf_lgm * 1.5, 0, 1)
        Tm_lgm = (Tm_lgm + fb[None]).astype(np.float32)
        P_lgm = climate.rough_precip(g, lf_lgm, el_lgm + 0.73 * h_lgm, Tm_lgm.mean(0))
        sheet_lgm, h_lgm, bal_lgm = ice_sheets(g, Tm_lgm, P_lgm, el_lgm, allow_lgm, sheet_lgm, lapse,
                                               planet.gravity_g, bed_hi=hi_lgm, log=log)
        ice_frac = sheet_lgm.astype(np.float32)
        log(f"LGM cycle {cyc}: global mean {g.zmean(Tm_lgm.mean(0)):.1f} C, ice cells {sheet_lgm.sum()}")

    # ------------------------------------------------------------- today
    Tm, si = climate.run_ebm(g, lf_now, el_now, lapse, planet.axial_tilt_deg, dA=0.0,
                             ice_frac=(sheet_lgm & allow_now).astype(np.float32), log=log)
    P = climate.rough_precip(g, lf_now, el_now, Tm.mean(0))
    # deglaciation: a warm pulse first, then today's climate
    sheet_dg, _, _ = ice_sheets(g, Tm + DEGLACIAL_PULSE_K * (lf_now > 0.3)[None], P, el_now, allow_now,
                                sheet_lgm & allow_now, lapse, planet.gravity_g, bed_hi=hi_now, log=log)
    sheet_now, h_now, bal_now = ice_sheets(g, Tm, P, el_now, allow_now, sheet_dg, lapse,
                                           planet.gravity_g, bed_hi=hi_now, log=log)
    Tm, si = climate.run_ebm(g, lf_now, el_now + 0.73 * h_now, lapse, planet.axial_tilt_deg, dA=0.0,
                             ice_frac=sheet_now.astype(np.float32), years=8, log=log)
    P = climate.rough_precip(g, lf_now, el_now + 0.73 * h_now, Tm.mean(0))
    log(f"today: global mean {g.zmean(Tm.mean(0)):.1f} C, ice cells {sheet_now.sum()}")

    # ------------------------------------------------------------- downscale
    up = lambda f: climate.to_cube(f, n, lat6, lon6)
    land = elev > 0
    land_lgm = elev > LGM_SEA_LEVEL
    nz1 = noise.fbm(pts, 9.0, 5, 2.0, 0.55, 801.0, perm, False).reshape(shape)
    nz2 = noise.fbm(pts, 40.0, 4, 2.0, 0.5, 805.0, perm, False).reshape(shape)

    # ice margins: sample the coarse thickness through a domain warp (~1 grid cell)
    # so margins come out lobate instead of following the 1-degree grid
    wa = noise.fbm(pts, 5.0, 4, 2.0, 0.5, 811.0, perm, False).reshape(shape)
    wb = noise.fbm(pts, 5.0, 4, 2.0, 0.5, 813.0, perm, False).reshape(shape)
    lat_w = np.clip(lat6 + 1.6 * wa, -89.9, 89.9)
    lon_w = lon6 + 1.6 * wb / np.maximum(np.cos(np.radians(lat6)), 0.2)
    del wa, wb

    def sheet_fine(h, landmask):
        hs = ndi.gaussian_filter(h, 0.8, mode=["nearest", "wrap"])
        hu = climate.to_cube(hs, n, lat_w, lon_w)
        return (hu + 500 * nz1 + 250 * nz2 > 350) & landmask, hu

    sh_now, hu_now = sheet_fine(h_now, land)
    sh_lgm, hu_lgm = sheet_fine(h_lgm, elev > -450)
    hu_lgm = np.where(sh_lgm, np.maximum(hu_lgm, 200), 0).astype(np.float32)

    def fine_fields(Tm_g, P_g, surf):
        """Annual mean surface T, Jan/Jul, mass balance on the cube (month by month)."""
        Pf = np.maximum(up(P_g), 0)
        acc = np.zeros(shape, np.float32); pdd = np.zeros(shape, np.float32)
        tsum = np.zeros(shape, np.float32); tmax = np.full(shape, -99, np.float32)
        tj = tl = None
        jit = 1.5 * nz2
        from scipy.special import erf
        sig = 4.5
        for m in range(12):
            T = up(Tm_g[m]) - lapse * np.maximum(surf, 0) / 1000.0 + jit
            tsum += T
            tmax = np.maximum(tmax, T)
            if m == 0: tj = T.copy()
            if m == 6: tl = T.copy()
            acc += Pf / 12000.0 * np.clip((1.5 - T) / 4.0, 0, 1)
            pdd += (sig / np.sqrt(2 * np.pi) * np.exp(-T * T / (2 * sig * sig))
                    + T / 2 * (1 + erf(T / (np.sqrt(2) * sig)))) * climate.MONTH_DAYS[m]
        ms = np.minimum(acc, pdd * 0.0035)
        bal = acc - ms - (pdd - ms / 0.0035) * 0.007
        return tsum / 12, tj, tl, tmax, bal, Pf

    surf_now = np.where(sh_now, elev + 0.73 * hu_now, elev)
    t_ann, t_jan, t_jul, t_max, bal_f, Pf = fine_fields(Tm, P, surf_now)
    log("downscaled today")
    surf_lgm = np.where(sh_lgm, np.maximum(elev - LGM_SEA_LEVEL, 0) + 0.73 * hu_lgm, elev - LGM_SEA_LEVEL)
    t_ann_l, _, _, t_max_l, bal_fl, _ = fine_fields(Tm_lgm, P_lgm, surf_lgm)
    log("downscaled LGM")

    # mountain glaciers: positive fine mass balance on land
    glac_now = land & ~sh_now & (bal_f > 0)
    glac_now = ndi.binary_opening(glac_now, np.ones((1, 2, 2)))
    glac_lgm = land_lgm & ~sh_lgm & (bal_fl > 0)
    # LGM valley glaciers flowed far below the snowline: extend downslope
    for _ in range(4):
        grow = ndi.binary_dilation(glac_lgm, np.ones((1, 3, 3))) & land_lgm & ~sh_lgm & (bal_fl > -2.0)
        glac_lgm = glac_lgm | grow
    sea_ice = ~land & (t_max < -3.5)
    sea_ice_l = ~land_lgm & (t_max_l < -3.5)

    ice = np.zeros(shape, np.uint8)
    ice[glac_now] = 2; ice[sh_now] = 1; ice[sea_ice] = 3
    lgm_ice = np.zeros(shape, np.uint8)
    lgm_ice[glac_lgm] = 2; lgm_ice[sh_lgm] = 1; lgm_ice[sea_ice_l & ~sh_lgm] = 3
    # permafrost: 1 sporadic/discontinuous, 2 continuous (mean ground temp, snow insulates ~+2 K)
    tg = t_ann + 2.0
    perm_now = np.where(land & (ice == 0), np.where(tg < -6, 2, np.where(tg < 0, 1, 0)), 0).astype(np.uint8)
    tgl = t_ann_l + 2.0
    perm_lgm = np.where(land_lgm & (lgm_ice == 0), np.where(tgl < -6, 2, np.where(tgl < 0, 1, 0)), 0).astype(np.uint8)
    glaciated = (lgm_ice == 1) | (lgm_ice == 2)

    # ------------------------------------------------ glacial lake districts
    # Ice-scoured lake country where LGM ice sheets have since melted: old hard
    # rock (shields, old orogens, platforms), lowish relief. One large district
    # and a few smaller ones, as on Earth (Canadian Shield, Fennoscandia, ...).
    deglac = sh_lgm & land & (ice == 0) & (elev < 1500)
    hard = (prov == 8) | (prov == 11) | ((prov == 9) & (nz1 > -0.05))
    cand = deglac & hard
    labd, nd = sphere.cube_label(cand)
    d_area = np.bincount(labd.ravel(), weights=area_c.ravel(), minlength=nd + 1) * R * R
    d_area[0] = 0
    order = [int(i) for i in np.argsort(-d_area) if d_area[i] > 2.0e4][:6]
    lake_w = np.zeros(shape, np.float32)
    if order:
        lake_w[np.isin(labd, order)] = 1.0
        lake_w = np.stack([ndi.gaussian_filter(lake_w[i], 4.0) for i in range(6)])
        lake_w = np.clip(lake_w * 1.6 - 0.3, 0, 1) * land
        lake_w *= np.clip(0.75 + 1.5 * nz1, 0.35, 1)
    log("lake districts: " + ", ".join(f"{d_area[i] / 1e3:.0f}k km2" for i in order))

    # ------------------------------------------------------------- save
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "temperature.npy", t_ann.astype(np.float32))
    np.save(OUT / "t_jan.npy", t_jan.astype(np.float16))
    np.save(OUT / "t_jul.npy", t_jul.astype(np.float16))
    np.save(OUT / "precip.npy", Pf.astype(np.float32))
    np.save(OUT / "ice.npy", ice)
    np.save(OUT / "lgm_ice.npy", lgm_ice)
    np.save(OUT / "lgm_ice_thick.npy", hu_lgm.astype(np.float16))
    np.save(OUT / "permafrost.npy", perm_now)
    np.save(OUT / "permafrost_lgm.npy", perm_lgm)
    np.save(OUT / "glaciated.npy", glaciated)
    np.save(OUT / "lake_district.npy", lake_w.astype(np.float32))
    np.savez_compressed(OUT / "climate.npz", Tm=Tm, Tm_lgm=Tm_lgm, P=P, P_lgm=P_lgm, si=si,
                        h_now=h_now, h_lgm=h_lgm, lf_now=lf_now, lf_lgm=lf_lgm, lat=g.lat, lon=g.lon)
    A = area_c
    tot = A.sum()
    landA = A[land].sum()
    st = {
        "stage": "s03_glacial", "grid_deg": g.res,
        "global_mean_T_today_C": round(float(g.zmean(Tm.mean(0))), 2),
        "global_mean_T_lgm_C": round(float(g.zmean(Tm_lgm.mean(0))), 2),
        "lgm_forcing_W_m2": LGM_DA, "lgm_sea_level_m": LGM_SEA_LEVEL,
        "ice_sheet_area_Mkm2_today": round(float(A[ice == 1].sum() / tot * 4 * np.pi * R * R / 1e6), 2),
        "ice_sheet_area_Mkm2_lgm": round(float(A[lgm_ice == 1].sum() / tot * 4 * np.pi * R * R / 1e6), 2),
        "glacier_area_Mkm2_today": round(float(A[ice == 2].sum() / tot * 4 * np.pi * R * R / 1e6), 3),
        "land_ice_fraction_today": round(float(A[land & ((ice == 1) | (ice == 2))].sum() / landA), 4),
        "land_ice_fraction_lgm": round(float(A[land_lgm & glaciated].sum() / A[land_lgm].sum()), 4),
        "max_ice_thickness_lgm_m": int(h_lgm.max()),
        "sea_ice_fraction_ocean_today": round(float(A[ice == 3].sum() / A[~land].sum()), 4),
        "permafrost_fraction_land_today": round(float(A[perm_now > 0].sum() / landA), 4),
        "lgm_extra_land_Mkm2": round(float(A[land_lgm & ~land].sum() / tot * 4 * np.pi * R * R / 1e6), 2),
        "precip_mean_mm": round(float((Pf * A).sum() / tot), 0),
        "precip_land_mean_mm": round(float((Pf * A)[land].sum() / landA), 0),
        "lake_districts_kkm2": [round(float(d_area[i] / 1e3)) for i in order],
        "zonal_T_today": {int(la): round(float(Tm.mean(0)[int(90 - la)].mean()), 1) for la in (80, 60, 40, 20, 0, -20, -40, -60, -80)},
        "zonal_T_lgm": {int(la): round(float(Tm_lgm.mean(0)[int(90 - la)].mean()), 1) for la in (80, 60, 40, 20, 0, -20, -40, -60, -80)},
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "stats.json").write_text(json.dumps(st, indent=2))
    log("saved")
    return st
