"""Stage 5: final climate (PLAN.md section 4, P5).

Monthly climate on the eroded terrain (Stage 4) with today's ice (Stage 3):

1. Ocean currents: wind-driven gyres warm the western sides of ocean basins
   (east coasts of continents) in the subtropics, cold currents and upwelling
   chill the eastern sides (west coasts); subpolar gyres reverse that. Fed to
   the energy-balance model as a heat source, so mild west coasts and cold
   fog-desert coasts emerge in the temperature field.
2. Temperature: the seasonal energy-balance model (see worldgen.climate).
3. Thermal equator (ITCZ) per month and longitude, following land heating.
4. Pressure: zonal belts that migrate with the ITCZ, plus thermal lows over hot
   land in summer and cold highs in winter: the monsoon engine.
5. Winds from pressure (geostrophic with friction).
6. Precipitation from a moisture budget carried by those winds: evaporation from
   warm water, rain from convergence, orographic uplift and saturation, rain
   shadows in the lee.
7. Downscaling to the cube grid: temperature with the lapse rate; precipitation
   with fine-scale windward/leeward slopes.
8. Köppen-Geiger classes, seasonal sea ice, monsoon index.
"""
from __future__ import annotations

import json
import time

import numpy as np
import yaml
from scipy import ndimage as ndi

from .. import climate, climate2, noise, sphere
from ..planet import BUILD, WORLD, load_planet

S3 = BUILD / "stages" / "s03"
S4 = BUILD / "stages" / "s04"
OUT = BUILD / "stages" / "s05"


# effective land heat capacity for the final climate: soil + boundary layer +
# evapotranspiration damping (Stage 3's rough EBM uses the lower default)
C_LAND_S5 = 2.5e7

def run(n: int = 2048) -> dict:
    t0 = time.time()
    planet = load_planet()
    R = planet.radius_km
    lapse = planet.lapse_rate_K_per_km
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    perm = noise.make_perm(planet.seed + 5)

    elev = np.load(S4 / "elevation.npy")
    ice = np.load(S3 / "ice.npy")
    h_ice = np.load(S3 / "climate.npz")["h_now"]
    shape = elev.shape
    n = shape[1]
    lat6, lon6 = sphere.cube_latlon(n)
    pts = sphere.cube_xyz(n).astype(np.float32).reshape(-1, 3)
    area = np.broadcast_to(sphere.cube_cell_area(n)[None], shape).astype(np.float64)
    land = elev > 0
    log("loaded")

    g = climate.Grid(1.0, R)
    lf = climate.from_cube(land.astype(np.float32), g)
    el = np.where(lf > 0.01, climate.from_cube(np.maximum(elev, 0), g) / np.maximum(lf, 1e-3), 0)
    icef = climate.from_cube(((ice == 1) | (ice == 2)).astype(np.float32), g)
    q_oc, sst_anom = climate2.ocean_currents(g, lf)
    # author's climate intents: great rainforests and deserts (world/climate/intents.yaml)
    ipath = WORLD / "climate" / "intents.yaml"
    intents = (yaml.safe_load(ipath.read_text()) or []) if ipath.exists() else []
    wet, dry = climate2.climate_intents(g, intents, planet.seed)
    p_bias = (3.0 * dry - 1.5 * wet) * lf          # desert: local high; forest: convergent low
    log(f"climate intents: {len(intents)}")
    # dry land is brighter than forest
    Tm, si = climate.run_ebm(g, lf, el + 0.73 * h_ice, lapse, planet.axial_tilt_deg, ice_frac=icef,
                             q_extra=q_oc * (1 - lf), c_land=C_LAND_S5, log=log)
    log(f"temperature: global mean {g.zmean(Tm.mean(0)):.1f} C")
    itcz = climate2.itcz_position(g, Tm, lf)
    Pm = climate2.pressure(g, Tm, lf, itcz, bias=p_bias)
    U, V = climate2.winds(g, Pm)
    log(f"pressure & winds; ITCZ range {itcz.min():.1f}..{itcz.max():.1f}")
    elg = el * lf
    Pr = climate2.moisture(g, U, V, Tm, lf, elg, sst_anom, steps=300, wet=wet, dry=dry, log=log)
    # second temperature pass: the great deserts (climate intents) are cloud-free,
    # absorbing more sunlight than the cloudy planet average (outweighing their
    # bright ground), and their sinking air warms adiabatically
    Tm, si = climate.run_ebm(g, lf, el + 0.73 * h_ice, lapse, planet.axial_tilt_deg, ice_frac=icef,
                             q_extra=q_oc * (1 - lf) + 14.0 * dry * lf, years=8, c_land=C_LAND_S5, log=log)
    itcz = climate2.itcz_position(g, Tm, lf)
    Pm = climate2.pressure(g, Tm, lf, itcz, bias=p_bias)
    U, V = climate2.winds(g, Pm)
    Pr = climate2.moisture(g, U, V, Tm, lf, elg, sst_anom, steps=300, wet=wet, dry=dry, log=log)
    glob_P = float((Pr.sum(0) * g.area).sum() / g.area.sum())
    log(f"precipitation: global mean {glob_P:.0f} mm/yr")

    # ------------------------------------------------------------- downscale
    up = lambda f: climate.to_cube(f, n, lat6, lon6)
    surf = np.where((ice == 1), elev + 0.73 * up(h_ice), elev)
    surf = np.maximum(surf, 0)
    jit = 1.2 * noise.fbm(pts, 40.0, 4, 2.0, 0.5, 951.0, perm, False).reshape(shape)
    # fine orographic factor per month: windward slopes wetter, lee drier
    e6 = np.maximum(elev, 0).astype(np.float32)
    km_cell = R * np.pi / 2 / n
    sm = np.stack([ndi.gaussian_filter(e6[i], 6.0) for i in range(6)])
    gy = np.stack([np.gradient(sm[i], axis=0) for i in range(6)]) / (km_cell * 1000)
    gx = np.stack([np.gradient(sm[i], axis=1) for i in range(6)]) / (km_cell * 1000)
    # local east/north components of the face axes (a = cols, b = rows)
    xyz6 = pts.reshape(shape + (3,))
    east = np.stack([-np.sin(np.radians(lon6)), np.cos(np.radians(lon6)), np.zeros_like(lon6)], -1)
    north = np.stack([-np.sin(np.radians(lat6)) * np.cos(np.radians(lon6)),
                      -np.sin(np.radians(lat6)) * np.sin(np.radians(lon6)), np.cos(np.radians(lat6))], -1)
    da = np.zeros_like(xyz6); db = np.zeros_like(xyz6)
    da[:, :, 1:-1] = xyz6[:, :, 2:] - xyz6[:, :, :-2]; da[:, :, 0] = da[:, :, 1]; da[:, :, -1] = da[:, :, -2]
    db[:, 1:-1] = xyz6[:, 2:] - xyz6[:, :-2]; db[:, 0] = db[:, 1]; db[:, -1] = db[:, -2]
    da /= np.linalg.norm(da, axis=-1, keepdims=True); db /= np.linalg.norm(db, axis=-1, keepdims=True)
    # gradient (east, north) from face-axis gradient
    ge = gx * (da * east).sum(-1) + gy * (db * east).sum(-1)
    gn = gx * (da * north).sum(-1) + gy * (db * north).sum(-1)
    del xyz6, east, north, da, db, gx, gy, sm
    log("terrain gradients")

    T_sum = np.zeros(shape, np.float32)
    T_months = np.zeros((12,) + shape, np.float16)
    P_months = np.zeros((12,) + shape, np.float32)
    for m in range(12):
        T = up(Tm[m]) - lapse * surf / 1000.0 + jit
        T_months[m] = T
        T_sum += T
        u = up(U[m]); v = up(V[m])
        w = (u * ge + v * gn)                                  # m/s * m/m -> uplift proxy
        f = np.clip(1 + 30 * w, 0.45, 2.5)
        # redistribute, don't add: normalise to a mean of 1 over ~1 degree, so the
        # 1-degree moisture budget is kept (windward wetter, lee drier)
        f = f / np.stack([ndi.uniform_filter(f[i], 19, mode="nearest") for i in range(6)])
        P_months[m] = np.maximum(up(Pr[m]), 0) * np.where(land, f, 1)
    log("downscaled monthly fields")
    T_ann = T_sum / 12
    P_ann = P_months.sum(0)
    # compress the wet extremes: orographic hot spots of the coarse moisture model
    # reached 10-28 m/yr over whole ranges; Earth's wettest places get ~12 m/yr and
    # wet ranges typically 3-6 m/yr. Logarithmic above 2.5 m/yr (5 -> 4.2, 10 -> 6.1 m).
    PK = 1400.0
    P_new = np.where(P_ann > PK, PK + PK * np.log1p(np.maximum(P_ann - PK, 0) / PK), P_ann)
    P_months *= (P_new / np.maximum(P_ann, 1e-3))[None]
    P_ann = P_months.sum(0)
    del P_new
    kcls = climate2.koppen(T_months.astype(np.float32), P_months, lat6)
    kcls = np.where(land, kcls, 0).astype(np.uint8)
    kcls = np.where(land & ((ice == 1) | (ice == 2)), climate2.KOPPEN.index("EF"), kcls).astype(np.uint8)
    log("Köppen")
    # sea ice: winter maximum and summer minimum (monthly sea-level temperature)
    Tsea_min = up(Tm.min(0)); Tsea_max = up(Tm.max(0))
    seaice = np.zeros(shape, np.uint8)
    seaice[~land & (Tsea_min + 0.6 * jit < -6.0)] = 1                # seasonal (winter) sea ice: coldest-month air below ~ -6 C
    seaice[~land & (Tsea_max + 0.6 * jit < -3.5)] = 2                # perennial
    ice_out = ice.copy()
    ice_out[(ice == 3)] = 0
    ice_out[(seaice == 2)] = 3
    # monsoon index: share of the year's rain in the wettest six consecutive
    # months (hemisphere-independent), where the surface winds reverse
    cum = np.zeros(shape, np.float32)
    best = np.zeros(shape, np.float32)
    for m0 in range(12):
        cum[:] = 0
        for k in range(6):
            cum += P_months[(m0 + k) % 12]
        np.maximum(best, cum, out=best)
    mons_share = best / np.maximum(P_ann, 1)
    del cum, best
    jul, jan = 6, 0
    dot = U[jul] * U[jan] + V[jul] * V[jan]
    rev = (dot < 0).astype(np.float32) * (np.hypot(U[jul], V[jul]) > 2)
    rev = ndi.gaussian_filter(rev, 1.5, mode=["nearest", "wrap"])
    monsoon = (land & (mons_share > 0.72) & (up(rev) + 0.15 * jit > 0.45) & (P_ann > 600)
               & (np.abs(lat6) + 3 * jit < 38)).astype(np.uint8)

    # ------------------------------------------------------------- save
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "temperature.npy", T_ann.astype(np.float32))
    np.save(OUT / "t_jan.npy", T_months[0])
    np.save(OUT / "t_jul.npy", T_months[6])
    np.save(OUT / "precip.npy", P_ann.astype(np.float32))
    np.save(OUT / "p_jan.npy", P_months[0].astype(np.float16))
    np.save(OUT / "p_jul.npy", P_months[6].astype(np.float16))
    np.save(OUT / "koppen.npy", kcls)
    np.save(OUT / "sea_ice.npy", seaice)
    np.save(OUT / "ice.npy", ice_out)
    np.save(OUT / "monsoon.npy", monsoon)
    np.savez_compressed(OUT / "climate.npz", Tm=Tm, Pr=Pr, U=U, V=V, Pm=Pm, itcz=itcz, sst_anom=sst_anom,
                        lf=lf, lat=g.lat, lon=g.lon)
    A = area
    landA = A[land].sum()
    counts = np.bincount(kcls[land], weights=A[land], minlength=len(climate2.KOPPEN)) / landA
    st = {
        "stage": "s05_climate",
        "global_mean_T_C": round(float(g.zmean(Tm.mean(0))), 2),
        "global_mean_P_mm": round(glob_P),
        "land_mean_P_mm": round(float((P_ann * A)[land].sum() / landA)),
        "itcz_range_deg": [round(float(itcz.min()), 1), round(float(itcz.max()), 1)],
        "koppen_land_fraction": {k: round(float(counts[i]), 4) for i, k in enumerate(climate2.KOPPEN) if i and counts[i] > 0},
        "koppen_main_groups": {grp: round(float(sum(counts[i] for i, k in enumerate(climate2.KOPPEN) if k.startswith(grp))), 3)
                               for grp in "ABCDE"},
        "monsoon_land_fraction": round(float(A[monsoon == 1].sum() / landA), 4),
        "sea_ice_seasonal_ocean_fraction": round(float(A[seaice >= 1].sum() / A[~land].sum()), 4),
        "sea_ice_perennial_ocean_fraction": round(float(A[seaice == 2].sum() / A[~land].sum()), 4),
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "stats.json").write_text(json.dumps(st, indent=2))
    log("saved")
    return st
