"""Pipeline entry point.

    python -m worldgen.run            # run all implemented stages + export
    python -m worldgen.run --out DIR  # where the viewer data goes
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import shutil
import subprocess
import time

import numpy as np

from . import sphere
from .export import tiles
from .planet import BUILD, ROOT, WORLD, load_planet
from PIL import Image

from .stages import s01_tectonics, s02_relief, s03_glacial, s04_erosion, s05_climate, s06_hydrology, s07_biomes, s08_magic, s09_settlements, s10_groundwork, s11_peoples, s12_languages, s13_religions, s14_polities, s15_migration

MAX_Z = 4  # baked tile levels 0..4 -> 8192 px equirect master (~5.9 km/px at equator)


def git_rev() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       text=True).strip()
    except Exception:
        return "dev"


PLATE_COLORS = None


def _palette(k, seed=5):
    rng = np.random.default_rng(seed)
    hues = (np.arange(k) * 0.61803398875 + rng.random()) % 1.0
    import colorsys
    return np.array([colorsys.hsv_to_rgb(h, 0.55, 0.95) for h in hues]) * 255


PROVINCE_COLORS = np.array([
    (24, 48, 96), (90, 170, 220), (10, 14, 40), (120, 190, 215), (230, 70, 60),
    (200, 90, 40), (180, 120, 200), (250, 200, 40), (150, 110, 70), (160, 200, 120),
    (255, 120, 170), (120, 150, 100),
], dtype=np.uint8)
BOUNDARY_COLORS = {1: (255, 60, 50), 2: (60, 200, 255), 3: (120, 255, 120)}


AGE_STOPS = [(0.0, (230, 40, 40)), (0.11, (240, 140, 40)), (0.22, (240, 220, 70)),
             (0.39, (120, 210, 90)), (0.56, (60, 180, 200)), (0.78, (60, 100, 210)), (1.0, (110, 60, 170))]
DEPTH_BANDS = [0, 200, 1000, 2000, 3000, 4000, 5000, 6000, 8000]
DEPTH_COLORS = np.array([(190, 232, 245), (150, 210, 238), (115, 185, 228), (85, 158, 215), (62, 132, 200),
                         (45, 105, 180), (32, 80, 155), (22, 56, 125), (14, 34, 90)], np.uint8)


def _ramp(t, stops):
    xs = np.array([s[0] for s in stops]); cs = np.array([s[1] for s in stops], np.float32)
    return np.stack([np.interp(t, xs, cs[:, k]) for k in range(3)], -1).astype(np.uint8)


STAGE = (15, "Migration")
TEMP_STOPS = [(-45, (60, 0, 110)), (-30, (90, 60, 190)), (-15, (120, 150, 235)), (0, (225, 240, 250)),
              (8, (190, 230, 150)), (16, (250, 230, 110)), (24, (245, 150, 60)), (32, (200, 40, 30)),
              (40, (120, 0, 20))]
PRECIP_STOPS = [(0, (170, 90, 40)), (150, (220, 170, 90)), (300, (245, 225, 150)), (600, (200, 230, 150)),
                (1000, (110, 200, 120)), (1600, (40, 160, 150)), (2500, (30, 100, 190)), (4000, (60, 30, 150))]


def _ramp_abs(v, stops):
    xs = np.array([s[0] for s in stops], np.float32); cs = np.array([s[1] for s in stops], np.float32)
    return np.stack([np.interp(v, xs, cs[:, k]) for k in range(3)], -1).astype(np.uint8)


def export_climate(out, width, elev, land, latest):
    """Climate and glacial-history overlays + inspect grids, if Stage 3+ ran."""
    layers, insp = [], {}
    try:
        latest("precip.npy"); latest("lgm_ice.npy")
    except FileNotFoundError:
        return layers, insp
    iw = 2048; f = width // iw
    grid = {"width": iw, "height": iw // 2}
    (out / "inspect").mkdir(exist_ok=True)
    T = sphere.cube_to_equirect(np.load(latest("temperature.npy")), width)
    rgba = np.zeros(T.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp_abs(T, TEMP_STOPS); rgba[..., 3] = 230
    tiles.write_pyramid(rgba, out / "tiles" / "temperature", MAX_Z, fmt="png")
    np.clip(np.round(T[::f, ::f]), -127, 127).astype(np.int8).tofile(out / "inspect" / "t_ann.i8")
    layers.append({"id": "temperature", "name": "Mean annual temperature (today)", "kind": "imagery",
                   "url": "tiles/temperature/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False, "alpha": 0.8,
                   "legend": [[f"{v} °C", "#%02x%02x%02x" % c] for v, c in TEMP_STOPS]})
    insp["t_ann"] = {"url": "inspect/t_ann.i8", "type": "int8", **grid, "unit": "°C", "label": "Mean annual temperature"}
    for nm, lab in (("t_jan", "January mean"), ("t_jul", "July mean")):
        v = sphere.cube_to_equirect(np.load(latest(nm + ".npy")).astype(np.float32), iw)
        np.clip(np.round(v), -127, 127).astype(np.int8).tofile(out / "inspect" / f"{nm}.i8")
        insp[nm] = {"url": f"inspect/{nm}.i8", "type": "int8", **grid, "unit": "°C", "label": lab}
    del T
    P = sphere.cube_to_equirect(np.load(latest("precip.npy")), width)
    rgba = np.zeros(P.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp_abs(P, PRECIP_STOPS); rgba[..., 3] = np.where(land, 235, 120)
    tiles.write_pyramid(rgba, out / "tiles" / "precip", MAX_Z, fmt="png")
    np.clip(np.round(P[::f, ::f]), 0, 32767).astype("<i2").tofile(out / "inspect" / "precip.i16")
    layers.append({"id": "precip", "name": "Annual precipitation", "kind": "imagery",
                   "url": "tiles/precip/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False, "alpha": 0.8,
                   "legend": [[f"{v} mm", "#%02x%02x%02x" % c] for v, c in PRECIP_STOPS]})
    insp["precip"] = {"url": "inspect/precip.i16", "type": "int16", **grid, "unit": "mm/yr", "label": "Annual precipitation"}
    del P
    # LGM: ice sheets shaded by thickness, valley glaciers, sea ice, exposed shelves
    L = sphere.cube_to_equirect_nearest(np.load(latest("lgm_ice.npy")), width)
    H = sphere.cube_to_equirect(np.load(latest("lgm_ice_thick.npy")).astype(np.float32), width)
    rgba = np.zeros(L.shape + (4,), np.uint8)
    shelf = (elev <= 0) & (elev > -120)
    rgba[shelf] = (214, 196, 150, 230)
    k = np.clip(H / 4000.0, 0, 1)[..., None]
    sheet = np.concatenate([(250 - 60 * k), (252 - 40 * k), np.full_like(k, 255), np.full_like(k, 240)], -1)
    rgba[L == 1] = sheet[L == 1].astype(np.uint8)
    rgba[L == 2] = (150, 205, 255, 240)
    rgba[L == 3] = (205, 225, 240, 170)
    # today's coastline as a thin dark line
    from scipy import ndimage as ndi
    coast = land & ~ndi.binary_erosion(land, iterations=1)
    rgba[coast] = (40, 40, 60, 255)
    tiles.write_pyramid(rgba, out / "tiles" / "lgm", MAX_Z, fmt="png")
    L[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "lgm_ice.u8")
    layers.append({"id": "lgm", "name": "Last Glacial Maximum: ice & coastline", "kind": "imagery",
                   "url": "tiles/lgm/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["Ice sheet (darker = thicker)", "#bccfff"], ["Valley glaciers / ice caps", "#96cdff"],
                              ["Perennial sea ice", "#cde1f0"], ["Exposed shelf (sea level −120 m)", "#d6c496"],
                              ["Today's coastline", "#28283c"]]})
    insp["lgm_ice"] = {"url": "inspect/lgm_ice.u8", "type": "uint8", **grid, "label": "LGM ice",
                       "labels": ["none", "Ice sheet", "Valley glacier / ice cap", "Sea ice (perennial)"]}
    del L, H
    PF = sphere.cube_to_equirect_nearest(np.load(latest("permafrost.npy")), width)
    rgba = np.zeros(PF.shape + (4,), np.uint8)
    rgba[PF == 1] = (200, 160, 230, 170); rgba[PF == 2] = (120, 60, 170, 210)
    tiles.write_pyramid(rgba, out / "tiles" / "permafrost", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "permafrost", "name": "Permafrost (today)", "kind": "imagery",
                   "url": "tiles/permafrost/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["Discontinuous", "#c8a0e6"], ["Continuous", "#783caa"]]})
    return layers, insp


def export_erosion(out, width, iw_, latest):
    """Coast types, landforms and the preliminary drainage network (Stage 4)."""
    layers, insp = [], {}
    try:
        latest("coast.npy")
    except FileNotFoundError:
        return layers, insp
    from .stages.s04_erosion import COAST_TYPES, COAST_COLORS, LANDFORMS
    from scipy import ndimage as ndi
    f = width // iw_
    grid = {"width": iw_, "height": iw_ // 2}
    C = sphere.cube_to_equirect_nearest(np.load(latest("coast.npy")), width)
    # widen the coastal band so it reads at all zooms
    Cw = ndi.maximum_filter(C, size=3)
    pal = np.array(COAST_COLORS, np.uint8)
    rgba = np.zeros(C.shape + (4,), np.uint8)
    rgba[..., :3] = pal[Cw]
    rgba[..., 3] = np.where(Cw > 0, 255, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "coast", MAX_Z, fmt="png", resample=Image.NEAREST)
    ndi.maximum_filter(C, size=2 * f + 1)[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "coast.u8")
    layers.append({"id": "coast", "name": "Coast types", "kind": "imagery",
                   "url": "tiles/coast/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[n, "#%02x%02x%02x" % COAST_COLORS[i]] for i, n in enumerate(COAST_TYPES) if i]})
    insp["coast"] = {"url": "inspect/coast.u8", "type": "uint8", **grid, "label": "Coast type (within ~10 km)",
                     "labels": COAST_TYPES}
    del C, Cw
    LF = sphere.cube_to_equirect_nearest(np.load(latest("landform.npy")), width)
    LFC = np.array([(0, 0, 0, 0), (240, 200, 90, 200), (90, 160, 220, 190), (200, 110, 80, 200),
                    (120, 120, 210, 120), (150, 90, 150, 220)], np.uint8)
    tiles.write_pyramid(LFC[LF], out / "tiles" / "landform", MAX_Z, fmt="png", resample=Image.NEAREST)
    LF[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "landform.u8")
    layers.append({"id": "landform", "name": "Special landforms", "kind": "imagery",
                   "url": "tiles/landform/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[n, "#%02x%02x%02x" % tuple(LFC[i][:3])] for i, n in enumerate(LANDFORMS) if i]})
    insp["landform"] = {"url": "inspect/landform.u8", "type": "uint8", **grid, "label": "Landform",
                        "labels": LANDFORMS}
    del LF
    Qd = sphere.cube_to_equirect(np.load(latest("discharge.npy")).astype(np.float32), width)
    a = np.clip((Qd - 9.6) / 1.8, 0, 1)
    rgba = np.zeros(Qd.shape + (4,), np.uint8)
    rgba[..., 0] = 30; rgba[..., 1] = 90; rgba[..., 2] = 200
    rgba[..., 3] = (a * 230).astype(np.uint8)
    tiles.write_pyramid(rgba, out / "tiles" / "drainage", MAX_Z, fmt="png")
    layers.append({"id": "drainage", "name": "Drainage network (preliminary, from erosion)", "kind": "imagery",
                   "url": "tiles/drainage/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False})
    return layers, insp


def _arrows(img_w, img_h, U, V, lat, lon, step_deg, color, scale_px, width=2):
    """Draw wind/current arrows (U east, V north, m/s) onto a transparent RGBA image."""
    from PIL import ImageDraw
    im = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    res = 180.0 / U.shape[0]
    k = max(1, int(round(step_deg / res)))
    for i in range(k // 2, U.shape[0], k):
        if abs(lat[i]) > 84:
            continue
        for j in range(k // 2, U.shape[1], k):
            u, v = float(U[i, j]), float(V[i, j])
            sp = np.hypot(u, v)
            if sp < 0.4:
                continue
            x = (lon[j] + 180) / 360 * img_w; y = (90 - lat[i]) / 180 * img_h
            L = scale_px * min(sp, 12) / 12 + 6
            ux, uy = u / sp, -v / sp
            x1, y1 = x + ux * L / 2, y + uy * L / 2
            x0, y0 = x - ux * L / 2, y - uy * L / 2
            d.line([(x0, y0), (x1, y1)], fill=color, width=width)
            hx, hy = -uy, ux
            hk = 2.5 * width
            d.polygon([(x1 + ux * hk, y1 + uy * hk), (x1 - ux * hk + hx * hk, y1 - uy * hk + hy * hk),
                       (x1 - ux * hk - hx * hk, y1 - uy * hk - hy * hk)], fill=color)
    return np.asarray(im)


def export_stage5(out, width, land, latest):
    layers, insp = [], {}
    try:
        kpath = latest("koppen.npy")
    except FileNotFoundError:
        return layers, insp
    from .climate2 import KOPPEN, KOPPEN_COLORS, KOPPEN_NAMES
    iw = 2048; f = width // iw
    grid = {"width": iw, "height": iw // 2}
    K = sphere.cube_to_equirect_nearest(np.load(kpath), width)
    pal = np.array([(0, 0, 0)] + [KOPPEN_COLORS[k] for k in KOPPEN[1:]], np.uint8)
    rgba = np.zeros(K.shape + (4,), np.uint8)
    rgba[..., :3] = pal[K]; rgba[..., 3] = np.where(K > 0, 235, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "koppen", MAX_Z, fmt="png", resample=Image.NEAREST)
    K[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "koppen.u8")
    present = sorted(set(np.unique(K[::8, ::8]).tolist()) - {0})
    layers.append({"id": "koppen", "name": "Climate classes (Köppen–Geiger)", "kind": "imagery",
                   "url": "tiles/koppen/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False, "alpha": 0.85,
                   "legend": [[f"{KOPPEN[i]} {KOPPEN_NAMES[KOPPEN[i]]}", "#%02x%02x%02x" % KOPPEN_COLORS[KOPPEN[i]]]
                              for i in present]})
    insp["koppen"] = {"url": "inspect/koppen.u8", "type": "uint8", **grid, "label": "Climate (Köppen)",
                      "labels": ["none"] + [f"{k}: {KOPPEN_NAMES[k]}" for k in KOPPEN[1:]]}
    del K, rgba
    for nm, lab in (("t_jan", "January temperature"), ("t_jul", "July temperature")):
        T = sphere.cube_to_equirect(np.load(latest(nm + ".npy")).astype(np.float32), width)
        rgba = np.zeros(T.shape + (4,), np.uint8)
        rgba[..., :3] = _ramp_abs(T, TEMP_STOPS); rgba[..., 3] = 230
        tiles.write_pyramid(rgba, out / "tiles" / nm.replace("_", "-"), MAX_Z, fmt="png")
        layers.append({"id": nm.replace("_", "-"), "name": lab, "kind": "imagery",
                       "url": f"tiles/{nm.replace('_', '-')}/{{z}}/{{x}}/{{y}}.png", "maxZoom": MAX_Z,
                       "show": False, "alpha": 0.8,
                       "legend": [[f"{v} °C", "#%02x%02x%02x" % c] for v, c in TEMP_STOPS]})
    MSTOPS = [(m / 12, c) for m, c in PRECIP_STOPS]
    for nm, lab in (("p_jan", "January precipitation"), ("p_jul", "July precipitation")):
        P = sphere.cube_to_equirect(np.load(latest(nm + ".npy")).astype(np.float32), width)
        rgba = np.zeros(P.shape + (4,), np.uint8)
        rgba[..., :3] = _ramp_abs(P, MSTOPS); rgba[..., 3] = np.where(land, 235, 120)
        tiles.write_pyramid(rgba, out / "tiles" / nm.replace("_", "-"), MAX_Z, fmt="png")
        np.clip(np.round(P[::f, ::f]), 0, 32767).astype("<i2").tofile(out / "inspect" / f"{nm}.i16")
        insp[nm] = {"url": f"inspect/{nm}.i16", "type": "int16", **grid, "unit": "mm", "label": lab}
        layers.append({"id": nm.replace("_", "-"), "name": lab, "kind": "imagery",
                       "url": f"tiles/{nm.replace('_', '-')}/{{z}}/{{x}}/{{y}}.png", "maxZoom": MAX_Z,
                       "show": False, "alpha": 0.8,
                       "legend": [[f"{v:.0f} mm", "#%02x%02x%02x" % c] for v, c in MSTOPS]})
    # winds + pressure (Jan / Jul), currents + SST anomaly
    cz = np.load(latest("climate.npz"))
    lat, lon = cz["lat"], cz["lon"]
    W, H = 8192, 4096
    for m, nm in ((0, "jan"), (6, "jul")):
        Pm = cz["Pm"][m]
        pres = np.asarray(Image.fromarray(Pm.astype(np.float32)).resize((W, H), Image.BILINEAR))
        rgba = np.zeros((H, W, 4), np.uint8)
        rgba[..., :3] = _ramp_abs(pres, [(995, (60, 60, 200)), (1007, (170, 190, 240)), (1013, (240, 240, 240)),
                                         (1019, (245, 190, 150)), (1030, (210, 60, 40))])
        rgba[..., 3] = 120
        # isobars every 4 hPa: pixels where the 4-hPa band index changes
        band = np.floor((pres - 1013) / 4)
        iso = np.zeros(band.shape, bool)
        iso[:, 1:] |= band[:, 1:] != band[:, :-1]
        iso[1:] |= band[1:] != band[:-1]
        iso = iso | np.roll(iso, 1, 1) | np.roll(iso, 1, 0)
        rgba[iso] = (70, 70, 90, 190)
        arr = _arrows(W, H, cz["U"][m], cz["V"][m], lat, lon, 5.0, (20, 30, 60, 230), 80, width=3)
        a = arr[..., 3:4] / 255.0
        rgba[..., :3] = (rgba[..., :3] * (1 - a) + arr[..., :3] * a).astype(np.uint8)
        rgba[..., 3] = np.maximum(rgba[..., 3], arr[..., 3])
        tiles.write_pyramid(rgba, out / "tiles" / f"winds-{nm}", MAX_Z, fmt="png")
        layers.append({"id": f"winds-{nm}", "name": f"Winds & pressure ({nm.capitalize()})", "kind": "imagery",
                       "url": f"tiles/winds-{nm}/{{z}}/{{x}}/{{y}}.png", "maxZoom": MAX_Z, "show": False,
                       "legend": [["Low pressure", "#3c3cc8"], ["High pressure", "#d23c28"],
                                  ["Isobars every 4 hPa", "#46465a"], ["Surface wind", "#141e3c"]]})
    sst = np.asarray(Image.fromarray(cz["sst_anom"].astype(np.float32)).resize((W, H), Image.BILINEAR))
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = _ramp_abs(sst, [(-2.5, (30, 80, 220)), (-0.7, (150, 190, 240)), (0, (240, 240, 240)),
                                    (0.7, (245, 180, 150)), (2.5, (220, 40, 30))])
    rgba[..., 3] = np.where(np.abs(sst) > 0.2, 170, 0)
    # current arrows: along-coast gyre flow, from the SST anomaly pattern's geometry
    lfm = cz["lf"]
    gy_, gx_ = np.gradient(cz["sst_anom"])
    cu = np.where(lfm < 0.5, -gy_ * np.sign(cz["lat"][:, None]) * 6, 0)
    cv = np.where(lfm < 0.5, gx_ * np.sign(cz["lat"][:, None]) * 6, 0)
    arr = _arrows(W, H, cu, cv, lat, lon, 5.0, (20, 20, 20, 210), 70, width=3)
    a = arr[..., 3:4] / 255.0
    rgba[..., :3] = (rgba[..., :3] * (1 - a) + arr[..., :3] * a).astype(np.uint8)
    rgba[..., 3] = np.maximum(rgba[..., 3], arr[..., 3])
    rgba[np.asarray(Image.fromarray((land).astype(np.uint8) * 255).resize((W, H))) > 127] = 0
    tiles.write_pyramid(rgba, out / "tiles" / "currents", MAX_Z, fmt="png")
    layers.append({"id": "currents", "name": "Ocean currents & sea-surface temperature anomaly", "kind": "imagery",
                   "url": "tiles/currents/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["Warm current (+2.5 K)", "#dc281e"], ["Cold current / upwelling (−2.5 K)", "#1e50dc"],
                              ["Current direction", "#141414"]]})
    SI = sphere.cube_to_equirect_nearest(np.load(latest("sea_ice.npy")), width)
    rgba = np.zeros(SI.shape + (4,), np.uint8)
    rgba[SI == 1] = (200, 225, 245, 200); rgba[SI == 2] = (250, 252, 255, 240)
    tiles.write_pyramid(rgba, out / "tiles" / "sea-ice", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "sea-ice", "name": "Sea ice (winter extent / perennial)", "kind": "imagery",
                   "url": "tiles/sea-ice/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["Winter only", "#c8e1f5"], ["Perennial", "#fafcff"]]})
    MO = sphere.cube_to_equirect_nearest(np.load(latest("monsoon.npy")), width)
    rgba = np.zeros(MO.shape + (4,), np.uint8)
    rgba[MO == 1] = (40, 150, 90, 150)
    tiles.write_pyramid(rgba, out / "tiles" / "monsoon", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "monsoon", "name": "Monsoon regions", "kind": "imagery",
                   "url": "tiles/monsoon/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["Summer-monsoon climate (wind reversal, >70 % summer rain)", "#28965a"]]})
    # monthly climograph data (1 degree): T x10 and P per month, for Inspect
    Tm = np.round(cz["Tm"] * 10).astype("<i2"); Pr = np.clip(np.round(cz["Pr"]), 0, 32767).astype("<i2")
    np.concatenate([Tm.ravel(), Pr.ravel()]).tofile(out / "inspect" / "monthly.i16")
    return layers, insp


REGIME_COLORS = {1: (25, 80, 200), 2: (20, 170, 170), 3: (230, 140, 40)}


EXPORT_WARP_KM = 16.0     # amplitude scale of the export warp (rms displacement ~4 km)


def smooth_t1(elev, ST):
    """Soften the T1 land surface (sigma ~0.9 cells) so the 8-direction drainage grid
    does not show as straight valley walls and beaded diagonals; the deep-zoom
    synthesis adds the fine relief back.  Sea floor, coasts and lake shores keep
    their exact heights."""
    from scipy import ndimage as ndi
    w = np.clip((elev - 20.0) / 200.0, 0, 1)
    lp = ST / "s06" / "lake_level.npy"
    if lp.exists():
        st = np.zeros((3, 3, 3), bool); st[1] = ndi.generate_binary_structure(2, 1)   # within each face
        near = ndi.binary_dilation(np.isfinite(np.load(lp)), structure=st, iterations=2)
        w[near] = 0
    out = elev.copy()
    for f in range(6):
        g = ndi.gaussian_filter(elev[f].astype(np.float32), 0.9, mode="nearest")
        out[f] = elev[f] + (g - elev[f]) * w[f]
    return out


def load_rivers(S6):
    """River vectors as exported: smoothed courses, extended under lake water."""
    from .export import rivers as rv_mod
    rv = dict(np.load(S6 / "rivers.npz"))
    # Stage 8 ground raised or ploughed across rivers (the Wandering Massif): drop the
    # small streams it buried, with everything upstream of them
    dp = S6.parent / "s08" / "elev_delta.npy"
    if dp.exists():
        de = np.load(dp)
        v = rv["verts"].astype(np.float64)
        dv = sphere.sample_cube(de, sphere.latlon_to_xyz(v[:, 1], v[:, 0]))
        rv, nd = rv_mod.drop_where(rv, np.abs(dv) > 60)
        if nd:
            print(f"  rivers: dropped {nd} lines under Stage 8 relief")
    rv = rv_mod.smooth_network(rv)
    # follow the export warp (see sphere.set_export_warp)
    v = rv["verts"].astype(np.float64)
    la, lo = sphere.unwarp_latlon(v[:, 1], v[:, 0])
    v[:, 0] = lo; v[:, 1] = la
    rv["verts"] = v.astype(rv["verts"].dtype)
    lt = sphere.cube_to_equirect_nearest(np.load(S6 / "lake_type.npy"), 8192)
    return rv_mod.extend_into_lakes(rv, (lt > 0) & (lt != 10))


def load_veg_equirect(ST, width):
    """Stage 7 vegetation fields resampled to the equirect master (None before Stage 7)."""
    S7 = ST / "s07"
    if not (S7 / "woody.npy").exists():
        return None
    S8 = ST / "s08"
    src = lambda nm: (S8 if (S8 / f"{nm}.npy").exists() else S7) / f"{nm}.npy"   # Stage 8 overrides
    eq = lambda nm: sphere.cube_to_equirect(np.load(src(nm)).astype(np.float32), width)
    veg = {"W": eq("woody"), "B": eq("bare"), "G": eq("green"), "tw": eq("t_warm"), "tc": eq("t_cold"),
           "rip": eq("riparian")}
    sr = np.load(src("soil_rgb"))
    veg["soil_rgb"] = np.stack([sphere.cube_to_equirect(sr[..., c].astype(np.float32), width) for c in range(3)], -1)
    del sr
    veg["special"] = sphere.cube_to_equirect_nearest(np.load(src("special")), width)
    return veg


def export_vegetation(out, width, veg, ST):
    """Stage 7: deep-zoom vegetation tiles (z = MAX_Z), biome / soil / tree-cover
    overlays and inspect grids."""
    from .stages.s07_biomes import BIOMES, BIOME_COLORS, SOILS, SOIL_COLORS
    from .export import veg as V
    S7 = ST / "s07"
    layers, insp = [], {}
    iw = 2048; f = width // iw
    grid = {"width": iw, "height": iw // 2}
    a, b, c = V.encode_tiles(veg["W"], veg["B"], veg["G"], veg["tw"], veg["tc"], veg["special"], veg["soil_rgb"])
    zx = 2 ** MAX_Z; T = tiles.TILE
    have = []
    for y in range(zx):
        for x in range(2 * zx):
            sl = (slice(y * T, (y + 1) * T), slice(x * T, (x + 1) * T))
            if not (a[sl].any() or b[sl][..., 2].any()):
                continue
            for nm, im in (("veg-a", a), ("veg-b", b), ("veg-c", c)):
                pth = out / "tiles" / nm / str(MAX_Z) / str(x) / f"{y}.png"
                pth.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(im[sl]).save(pth, optimize=True)
            have.append(y * 2 * zx + x)
    del a, b, c
    for nm, names, cols, lid, title in (("biome", BIOMES, BIOME_COLORS, "biomes", "Biomes"),
                                        ("soil", SOILS, SOIL_COLORS, "soils", "Soils")):
        K = sphere.cube_to_equirect_nearest(np.load(S7 / f"{nm}.npy"), width)
        rgba = np.zeros(K.shape + (4,), np.uint8)
        rgba[..., :3] = np.array(cols, np.uint8)[K]
        rgba[..., 3] = np.where(K > 0, 220, 0)
        tiles.write_pyramid(rgba, out / "tiles" / lid, MAX_Z, fmt="png", resample=Image.NEAREST)
        K[::f, ::f].astype(np.uint8).tofile(out / "inspect" / f"{nm}.u8")
        layers.append({"id": lid, "name": title, "kind": "imagery", "url": f"tiles/{lid}/{{z}}/{{x}}/{{y}}.png",
                       "maxZoom": MAX_Z, "show": False,
                       "legend": [[n, "#%02x%02x%02x" % tuple(cols[i])] for i, n in enumerate(names)
                                  if i and np.any(K[::4, ::4] == i)]})
        insp[nm] = {"url": f"inspect/{nm}.u8", "type": "uint8", **grid, "label": title[:-1], "labels": names}
        del K, rgba
    tc = sphere.cube_to_equirect(np.load(S7 / "tree_cover.npy").astype(np.float32), width)
    rgba = np.zeros(tc.shape + (4,), np.uint8)
    rgba[..., 0] = 20; rgba[..., 1] = 110; rgba[..., 2] = 40
    rgba[..., 3] = np.clip(tc * 0.9, 0, 255).astype(np.uint8)
    tiles.write_pyramid(rgba, out / "tiles" / "treecover", MAX_Z, fmt="png")
    np.clip(np.round(tc[::f, ::f] / 2.55), 0, 100).astype(np.uint8).tofile(out / "inspect" / "tree_cover.u8")
    insp["tree_cover"] = {"url": "inspect/tree_cover.u8", "type": "uint8", **grid, "unit": "%", "label": "Tree cover"}
    layers.append({"id": "treecover", "name": "Tree cover", "kind": "imagery", "url": "tiles/treecover/{z}/{x}/{y}.png",
                   "maxZoom": MAX_Z, "show": False, "legend": [["0 %", "#ffffff"], ["100 %", "#146e28"]]})
    del tc, rgba
    man = {"veg": {"url": "tiles/{name}/{z}/{x}/{y}.png", "z": MAX_Z, "tiles": have}}
    return layers, insp, man


def export_magic(out, width, ST, land):
    """Stage 8 overlays and inspect grids: substrate density, mana (with its flows),
    conditions, magical places, tidal range, eclipse frequency and tracks."""
    from .stages.s08_magic import MAGIC, CONDITIONS, CONDITION_COLORS
    from .places import GROUP
    import colorsys
    # one colour per place: gold landscapes, green shaped land, violet magic, each hue nudged per code
    base_h = {"landscape": 0.12, "human": 0.30, "magic": 0.78}
    MAGIC_COLORS = {k: tuple(int(255 * c) for c in colorsys.hsv_to_rgb(
        (base_h[GROUP.get(k, "magic")] + 0.06 * ((k * 37) % 7 - 3) / 3) % 1.0, 0.75, 0.95)) for k in MAGIC}
    S8 = ST / "s08"
    layers, insp = [], {}
    iw = 2048; f = width // iw
    grid = {"width": iw, "height": iw // 2}
    eq = lambda nm: sphere.cube_to_equirect(np.load(S8 / f"{nm}.npy").astype(np.float32), width)
    eqn = lambda nm: sphere.cube_to_equirect_nearest(np.load(S8 / f"{nm}.npy"), width)

    def ramp_layer(lid, title, v, stops, alpha, legend, unit=None, scale=1.0, land_only=True):
        rgba = np.zeros(v.shape + (4,), np.uint8)
        rgba[..., :3] = _ramp(np.clip(v, 0, 1), stops)
        rgba[..., 3] = np.where(land, alpha, 0 if land_only else alpha)
        tiles.write_pyramid(rgba, out / "tiles" / lid, MAX_Z, fmt="png")
        layers.append({"id": lid, "name": title, "kind": "imagery", "url": f"tiles/{lid}/{{z}}/{{x}}/{{y}}.png",
                       "maxZoom": MAX_Z, "show": False, "legend": legend})

    SUB_STOPS = [(0.0, (250, 236, 200)), (0.3, (230, 170, 120)), (0.6, (150, 90, 160)), (1.0, (50, 20, 100))]
    S = eq("substrate") / 255
    ramp_layer("substrate", "Substrate density", S, SUB_STOPS, 215,
               [["thin (young, broken)", "#faecc8"], ["", "#e6aa78"], ["", "#965aa0"], ["dense (old, stable)", "#321464"]],
               land_only=False)
    np.clip(np.round(S[::f, ::f] * 100), 0, 100).astype(np.uint8).tofile(out / "inspect" / "substrate.u8")
    insp["substrate"] = {"url": "inspect/substrate.u8", "type": "uint8", **grid, "unit": "%", "label": "Substrate density"}
    del S
    MANA_STOPS = [(0.0, (16, 14, 40)), (0.35, (40, 70, 130)), (0.65, (60, 170, 190)), (1.0, (200, 255, 230))]
    M = eq("mana") / 255
    rgba = np.zeros(M.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp(np.clip(M, 0, 1), MANA_STOPS)
    rgba[..., 3] = np.where(land, 225, 0)
    F = eq("mana_flux")
    thr = np.percentile(F[land], [96.5, 99.3])
    fl = np.clip((F - thr[0]) / (thr[1] - thr[0]), 0, 1) * land
    rgba[..., :3] = (rgba[..., :3] * (1 - fl[..., None] * 0.8) + np.array([255, 250, 220]) * fl[..., None] * 0.8).astype(np.uint8)
    tiles.write_pyramid(rgba, out / "tiles" / "mana", MAX_Z, fmt="png")
    layers.append({"id": "mana", "name": "Mana (density and flows)", "kind": "imagery", "url": "tiles/mana/{z}/{x}/{y}.png",
                   "maxZoom": MAX_Z, "show": False,
                   "legend": [["drained", "#100e28"], ["", "#284682"], ["", "#3caabe"], ["pooled", "#c8ffe6"],
                              ["mana flows", "#fffadc"]]})
    np.clip(np.round(M[::f, ::f] * 100), 0, 100).astype(np.uint8).tofile(out / "inspect" / "mana.u8")
    insp["mana"] = {"url": "inspect/mana.u8", "type": "uint8", **grid, "unit": "%", "label": "Mana (relative)"}
    del M, F, fl, rgba
    for nm, lid, title, names, cols, alpha in (
            ("conditions", "conditions", "Mana conditions", CONDITIONS, CONDITION_COLORS, 190),
            ("magic", "magic", "Magical places", None, None, 235)):
        K = eqn(nm)
        if names is None:
            names = ["none"] + [""] * 255
            cols = [(0, 0, 0)] * 256
            for k, v in MAGIC.items():
                names[k] = v; cols[k] = MAGIC_COLORS[k]
            # place outlines read better than flat fills at small sizes
            from scipy import ndimage as ndi
            edge = (K > 0) & (ndi.minimum_filter(K, 3) != ndi.maximum_filter(K, 3))
        else:
            edge = None
        rgba = np.zeros(K.shape + (4,), np.uint8)
        rgba[..., :3] = np.array(cols, np.uint8)[K]
        rgba[..., 3] = np.where(K > 0, alpha, 0)
        if edge is not None:
            rgba[edge, :3] = (rgba[edge, :3] * 0.4).astype(np.uint8); rgba[edge, 3] = 255
        tiles.write_pyramid(rgba, out / "tiles" / lid, MAX_Z, fmt="png", resample=Image.NEAREST)
        ndi_max = __import__("scipy.ndimage", fromlist=["x"]).maximum_filter
        ndi_max(K, size=f)[::f, ::f].astype(np.uint8).tofile(out / "inspect" / f"{nm}.u8")
        present = set(np.unique(K[::2, ::2]).tolist())
        layers.append({"id": lid, "name": title, "kind": "imagery", "url": f"tiles/{lid}/{{z}}/{{x}}/{{y}}.png",
                       "maxZoom": MAX_Z, "show": False,
                       "legend": [[names[i], "#%02x%02x%02x" % tuple(cols[i])] for i in range(1, len(names))
                                  if names[i] and i in present]})
        insp[nm] = {"url": f"inspect/{nm}.u8", "type": "uint8", **grid, "label": title, "labels": names}
        del K, rgba
    TIDE_STOPS = [(0.0, (230, 240, 250)), (0.25, (120, 190, 230)), (0.55, (60, 90, 200)), (1.0, (150, 20, 120))]
    tr = eq("tide_range")
    from scipy import ndimage as ndi
    trd = ndi.maximum_filter(tr, size=9)                 # a coastal band, visible at the overview
    rgba = np.zeros(tr.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp(np.clip(trd / 18.0, 0, 1), TIDE_STOPS)
    rgba[..., 3] = np.where((trd > 0) & ~land, 230, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "tides", MAX_Z, fmt="png")
    layers.append({"id": "tides", "name": "Spring tidal range (coasts)", "kind": "imagery",
                   "url": "tiles/tides/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[f"{v} m", "#%02x%02x%02x" % tuple(_ramp(np.array([v / 18.0]), TIDE_STOPS)[0])]
                              for v in (1, 4, 8, 12, 18)]})
    ndi.maximum_filter(np.clip(np.round(trd * 10), 0, 255), size=f)[::f, ::f].astype(np.uint8).tofile(
        out / "inspect" / "tide_range.u8")
    insp["tide_range"] = {"url": "inspect/tide_range.u8", "type": "uint8", **grid, "label": "Spring tidal range",
                          "unit": "dm"}
    del tr, trd, rgba
    ec = eq("eclipse")
    ECL_STOPS = [(0.0, (255, 255, 255)), (0.5, (250, 200, 90)), (1.0, (120, 30, 20))]
    rgba = np.zeros(ec.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp(np.clip(ec / 3.5, 0, 1), ECL_STOPS)
    rgba[..., 3] = 120
    tiles.write_pyramid(rgba, out / "tiles" / "eclipses", MAX_Z, fmt="png")
    layers.append({"id": "eclipses", "name": "Eclipse frequency", "kind": "imagery",
                   "url": "tiles/eclipses/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["0 / century", "#ffffff"], ["~2", "#fac85a"], ["3.5+", "#781e14"]]})
    np.clip(np.round(ec[::f, ::f] * 10), 0, 255).astype(np.uint8).tofile(out / "inspect" / "eclipse.u8")
    insp["eclipse"] = {"url": "inspect/eclipse.u8", "type": "uint8", **grid,
                       "label": "Central eclipses per 10 centuries"}
    del ec, rgba
    return layers, insp


def make_river_overlay(radius_m, ST):
    """Per-level river drawing for the baked relief (width grows with discharge;
    the smallest drawn river shrinks with zoom, like a printed atlas)."""
    from .export import rivers as rv_mod
    rv = load_rivers(ST / "s06")

    def draw(z, img):
        cov, dash = rv_mod.level_coverage(rv, z, img.shape[1], radius_m)
        a = cov[..., None] * np.where(dash, 0.55, 1.0)[..., None]
        col = np.where(dash[..., None], np.array(tiles.WATER_EPHEMERAL, np.float32), np.array(tiles.WATER, np.float32))
        return (img * (1 - a) + col * a).astype(np.uint8)
    return draw


def export_hydrology(out, width, elev, land, radius_m, ST):
    """Stage 6: hydrology overlay, wetlands, runoff, drainage basins, deep-zoom water
    tiles, river chunks, water features."""
    S6 = ST / "s06"
    if not (S6 / "rivers.npz").exists():
        return [], {}, {}
    from .export import rivers as rv_mod
    from .stages.s06_hydrology import LAKE_TYPES, LAKE_COLORS, WETLANDS, WETLAND_COLORS, REGIMES
    from scipy import ndimage as ndi
    layers, insp = [], {}
    iw = 2048; f = width // iw
    grid = {"width": iw, "height": iw // 2}
    rv = load_rivers(S6)
    LT = sphere.cube_to_equirect_nearest(np.load(S6 / "lake_type.npy"), width)
    WL = sphere.cube_to_equirect_nearest(np.load(S6 / "wetland.npy"), width)
    lv = sphere.cube_to_equirect_nearest(np.load(S6 / "lake_level.npy"), width)
    # ---- hydrology overlay: lakes by origin + rivers by regime
    rgba = np.zeros(LT.shape + (4,), np.uint8)
    lp = np.array(LAKE_COLORS, np.uint8)
    rgba[..., :3] = lp[LT]; rgba[..., 3] = np.where(LT > 0, 235, 0)

    def draw_reg(z, img):
        cov, dash = rv_mod.level_coverage(rv, z, img.shape[1], radius_m)
        a = cov[..., None]
        col = np.where(dash[..., None], np.array(REGIME_COLORS[3] + (255,), np.float32),
                       np.array(REGIME_COLORS[1] + (255,), np.float32))
        return (img * (1 - a) + col * a).astype(np.uint8)
    tiles.write_pyramid(rgba, out / "tiles" / "hydrology", MAX_Z, fmt="png", overlay=draw_reg)
    layers.append({"id": "hydrology", "name": "Rivers & lakes by origin", "kind": "imagery",
                   "url": "tiles/hydrology/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["River (perennial)", "#1950c8"], ["River (ephemeral / wadi)", "#e68c28"]]
                   + [[n, "#%02x%02x%02x" % LAKE_COLORS[i]] for i, n in enumerate(LAKE_TYPES) if i]})
    # ---- wetlands
    wp = np.array(WETLAND_COLORS, np.uint8)
    rgba = np.zeros(WL.shape + (4,), np.uint8)
    rgba[..., :3] = wp[WL]; rgba[..., 3] = np.where(WL > 0, 220, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "wetlands", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "wetlands", "name": "Wetlands & floodplains", "kind": "imagery",
                   "url": "tiles/wetlands/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[n, "#%02x%02x%02x" % WETLAND_COLORS[i]] for i, n in enumerate(WETLANDS) if i]})
    # ---- runoff
    RO = sphere.cube_to_equirect(np.load(S6 / "runoff.npy"), width)
    RSTOPS = [(0, (235, 220, 190)), (50, (225, 200, 140)), (150, (190, 215, 150)), (400, (110, 190, 170)),
              (800, (50, 140, 200)), (1500, (30, 70, 180)), (3000, (60, 20, 130))]
    rgba = np.zeros(RO.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp_abs(RO, RSTOPS); rgba[..., 3] = np.where(land, 225, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "runoff", MAX_Z, fmt="png")
    np.clip(np.round(RO[::f, ::f]), 0, 32767).astype("<i2").tofile(out / "inspect" / "runoff.i16")
    insp["runoff"] = {"url": "inspect/runoff.i16", "type": "int16", **grid, "unit": "mm/yr", "label": "Runoff"}
    layers.append({"id": "runoff", "name": "Runoff (precipitation minus evaporation)", "kind": "imagery",
                   "url": "tiles/runoff/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False, "alpha": 0.85,
                   "legend": [[f"{v} mm/yr", "#%02x%02x%02x" % c] for v, c in RSTOPS]})
    del RO
    # ---- drainage basins: big ocean basins in distinct colours, inland basins hatched
    BA = sphere.cube_to_equirect_nearest(np.load(S6 / "basin.npy"), width)
    EN = sphere.cube_to_equirect_nearest(np.load(S6 / "endorheic.npy"), width)
    ids, inv, cnt = np.unique(BA, return_inverse=True, return_counts=True)
    inv = inv.reshape(BA.shape)
    pal = _palette(len(ids), seed=11).astype(np.uint8)
    rgba = np.zeros(BA.shape + (4,), np.uint8)
    rgba[..., :3] = pal[inv]
    big = cnt[inv] > 400
    rgba[..., 3] = np.where(land & big, 150, np.where(land, 60, 0))
    yy, xx = np.indices(BA.shape)
    hatch = ((xx + yy) // 3) % 4 == 0
    rgba[EN & land] = (150, 120, 90, 150)
    rgba[EN & land & hatch] = (90, 60, 40, 220)
    edge = (BA != np.roll(BA, 1, 0)) | (BA != np.roll(BA, 1, 1))
    rgba[edge & land] = (40, 40, 40, 230)
    tiles.write_pyramid(rgba, out / "tiles" / "basins", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "basins", "name": "Drainage basins & divides", "kind": "imagery",
                   "url": "tiles/basins/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["Drainage divide", "#282828"], ["Inland (endorheic) basin", "#967855"]]})
    EN[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "endorheic.u8")
    insp["endorheic"] = {"url": "inspect/endorheic.u8", "type": "uint8", **grid, "label": "Drains to",
                         "labels": ["the sea", "an inland basin (endorheic)"]}
    del BA, EN, rgba, inv, big, yy, xx, hatch, edge
    # ---- inspect: lakes, wetlands, rivers (largest river within the ~20 km block)
    ndi.maximum_filter(LT, size=f)[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "lake_type.u8")
    insp["lake_type"] = {"url": "inspect/lake_type.u8", "type": "uint8", **grid, "label": "Lake",
                         "labels": LAKE_TYPES}
    WL[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "wetland.u8")
    insp["wetland"] = {"url": "inspect/wetland.u8", "type": "uint8", **grid, "label": "Wetland",
                       "labels": WETLANDS}
    Qc = np.load(S6 / "discharge_m3s.npy"); Rg = np.load(S6 / "regime.npy")
    Qe = sphere.cube_to_equirect_nearest(np.where(Rg > 0, Qc, 0).astype(np.float32), width)
    Qb = Qe.reshape(iw // 2, f, iw, f).max(axis=(1, 3))
    np.round(np.log10(Qb + 1) * 1000).astype("<i2").tofile(out / "inspect" / "river_q.i16")
    insp["river_q"] = {"url": "inspect/river_q.i16", "type": "int16", **grid, "label": "River discharge (largest nearby)",
                       "unit": "m³/s", "log": True}
    Re = sphere.cube_to_equirect_nearest(Rg, width)
    ndi.maximum_filter(Re, size=f)[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "regime.u8")
    insp["regime"] = {"url": "inspect/regime.u8", "type": "uint8", **grid, "label": "River regime",
                      "labels": REGIMES}
    del Qe, Qb, Re, Qc, Rg
    # ---- deep-zoom water tiles (z = MAX_Z only): lake level (RG) + class (B)
    #   B: 1..15 lake type, 32 + wetland class
    v = np.clip(np.round(np.nan_to_num(lv, nan=-32768.0)) + 32768, 0, 65535).astype(np.uint32)
    wt = np.zeros(lv.shape + (3,), np.uint8)
    wt[..., 0] = v >> 8; wt[..., 1] = v & 255
    wt[..., 2] = np.where(LT > 0, LT, np.where(WL > 0, 32 + WL, 0))
    zx = 2 ** MAX_Z
    nonempty = []
    for y in range(zx):
        for x in range(2 * zx):
            t = wt[y * tiles.TILE:(y + 1) * tiles.TILE, x * tiles.TILE:(x + 1) * tiles.TILE]
            if not t[..., 2].any():
                continue
            pth = out / "tiles" / "water" / str(MAX_Z) / str(x) / f"{y}.png"
            pth.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(t).save(pth, optimize=True)
            nonempty.append(y * 2 * zx + x)
    del wt, v, LT, WL, lv
    # ---- river chunks + water features
    names = rv_mod.write_chunks(rv, out / "rivers")
    for nm in ("features.json", "lakes.json"):           # point features follow the export warp
        pts = json.loads((S6 / nm).read_text())
        if nm == "features.json":
            for st in ("s07", "s08"):
                if (ST / st / "features.json").exists():
                    pts += json.loads((ST / st / "features.json").read_text())
        if pts:
            la, lo = sphere.unwarp_latlon(np.array([p["lat"] for p in pts]), np.array([p["lon"] for p in pts]))
            for p, a, b in zip(pts, la, lo):
                p["lat"] = round(float(a), 4); p["lon"] = round(float(b), 4)
        (out / nm).write_text(json.dumps(pts))
    man = {"rivers": {"url": "rivers/{c}.bin", "chunkDeg": rv_mod.CHUNK_DEG, "chunks": names},
           "water": {"url": "tiles/water/{z}/{x}/{y}.png", "z": MAX_Z, "tiles": nonempty},
           "features": "features.json"}
    return layers, insp, man


def export_settlements(out, width, ST, land):
    """Stage 9 overlays and inspect grids: population density and ways of life."""
    from .stages.s09_settlements import LIVELIHOOD
    S9 = ST / "s09"
    layers, insp = [], {}
    if not (S9 / "density.npy").exists():
        return layers, insp
    iw = 2048; f = width // iw
    grid = {"width": iw, "height": iw // 2}
    D = sphere.cube_to_equirect(np.load(S9 / "density.npy"), width)
    POP_STOPS = [(0.0, (250, 246, 228)), (0.3, (244, 206, 120)), (0.55, (222, 130, 60)), (0.8, (170, 40, 50)),
                 (1.0, (80, 10, 50))]
    t = np.clip((np.log10(np.maximum(D, 0.01)) + 1) / 3.3, 0, 1)        # 0.1 .. 200 people / km2
    rgba = np.zeros(D.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp(t, POP_STOPS)
    rgba[..., 3] = np.where(land, 225, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "population", MAX_Z, fmt="png")
    layers.append({"id": "population", "name": "Population density (suggested)", "kind": "imagery",
                   "url": "tiles/population/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[f"{v:g} / km²", "#%02x%02x%02x" % tuple(_ramp(np.array([(math.log10(v) + 1) / 3.3]), POP_STOPS)[0])]
                              for v in (0.1, 1, 10, 50, 200)]})
    np.clip(np.round(D[::f, ::f]), 0, 32767).astype("<i2").tofile(out / "inspect" / "population.i16")
    insp["population"] = {"url": "inspect/population.i16", "type": "int16", **grid, "unit": "/km²",
                          "label": "Population density"}
    del D, rgba, t
    LIVE_COLORS = [(214, 196, 90), (86, 176, 120), (90, 150, 220), (200, 140, 80), (150, 120, 100), (60, 110, 170),
                   (170, 90, 200)]
    K = sphere.cube_to_equirect_nearest(np.load(S9 / "livelihood.npy"), width)
    rgba = np.zeros(K.shape + (4,), np.uint8)
    ok = K < len(LIVELIHOOD)
    rgba[ok, :3] = np.array(LIVE_COLORS, np.uint8)[K[ok]]
    rgba[..., 3] = np.where(ok, 200, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "livelihood", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "livelihood", "name": "Ways of life (suggested)", "kind": "imagery",
                   "url": "tiles/livelihood/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[n, "#%02x%02x%02x" % c] for n, c in zip(LIVELIHOOD, LIVE_COLORS)]})
    K[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "livelihood.u8")
    insp["livelihood"] = {"url": "inspect/livelihood.u8", "type": "uint8", **grid, "label": "Way of life",
                          "labels": LIVELIHOOD, "nodata": 255}
    return layers, insp


def export_groundwork(out, width, ST, land):
    """Stage 10 overlays and inspect grids: natural regions, travel cost, travel time
    to the nearest settlement, and resource deposits."""
    from PIL import ImageDraw
    from .stages.s10_groundwork import RESOURCES, RES_COLORS
    S10 = ST / "s10"
    layers, insp = [], {}
    if not (S10 / "regions.npy").exists():
        return layers, insp
    iw = 2048; f = width // iw
    grid = {"width": iw, "height": iw // 2}
    reg = sphere.cube_to_equirect_nearest(np.load(S10 / "regions.npy"), width)
    rng = np.random.default_rng(10)
    col = rng.integers(70, 235, (int(reg.max()) + 2, 3)).astype(np.uint8)
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = col[reg + 1]
    rgba[..., 3] = np.where(reg >= 0, 95, 0)
    edge = np.zeros(reg.shape, bool)
    edge[:, 1:] |= reg[:, 1:] != reg[:, :-1]
    edge[1:] |= reg[1:] != reg[:-1]
    edge &= reg >= 0
    rgba[edge] = (30, 30, 30, 200)
    del edge
    tiles.write_pyramid(rgba, out / "tiles" / "regions", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "regions", "name": "Natural regions (groundwork)", "kind": "imagery",
                   "url": "tiles/regions/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False})
    del reg, rgba
    COST_STOPS = [(0.0, (236, 244, 226)), (0.3, (200, 214, 140)), (0.55, (226, 170, 80)), (0.8, (190, 80, 60)),
                  (1.0, (90, 30, 60))]
    C = sphere.cube_to_equirect(np.nan_to_num(np.load(S10 / "cost_foot.npy"), nan=0.0), width) * 100
    t = np.clip(np.log(np.maximum(C, 2.5) / 2.5) / np.log(10.0), 0, 1)      # 2.5 .. 25 days per 100 km
    rgba = np.zeros(C.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp(t, COST_STOPS)
    rgba[..., 3] = np.where(land, 215, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "travel-cost", MAX_Z, fmt="png")
    layers.append({"id": "travel-cost", "name": "Travel on foot (days per 100 km)", "kind": "imagery",
                   "url": "tiles/travel-cost/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[f"{v:g} days", "#%02x%02x%02x" % tuple(_ramp(np.array([math.log(v / 2.5) / math.log(10.0)]), COST_STOPS)[0])]
                              for v in (2.5, 4, 7, 12, 25)]})
    np.where(land[::f, ::f], np.clip(np.round(C[::f, ::f]), 0, 254), 255).astype(np.uint8).tofile(out / "inspect" / "travel_cost.u8")
    insp["travel_cost"] = {"url": "inspect/travel_cost.u8", "type": "uint8", **grid, "unit": "days per 100 km",
                           "label": "Travel on foot", "nodata": 255}
    del C, rgba, t
    GAP_STOPS = [(0.0, (240, 248, 236)), (0.15, (190, 226, 170)), (0.35, (240, 210, 110)), (0.6, (220, 120, 70)),
                 (1.0, (110, 40, 80))]
    G = sphere.cube_to_equirect(np.nan_to_num(np.load(S10 / "gap_days.npy"), nan=0.0), width)
    rgba = np.zeros(G.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp(np.clip(G / 30, 0, 1), GAP_STOPS)
    rgba[..., 3] = np.where(land, 215, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "settlement-gap", MAX_Z, fmt="png")
    layers.append({"id": "settlement-gap", "name": "Days on foot to a settlement", "kind": "imagery",
                   "url": "tiles/settlement-gap/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[f"{v:g} days", "#%02x%02x%02x" % tuple(_ramp(np.array([v / 30]), GAP_STOPS)[0])]
                              for v in (0, 4, 10, 18, 30)]})
    np.where(land[::f, ::f], np.clip(np.round(G[::f, ::f]), 0, 254), 255).astype(np.uint8).tofile(out / "inspect" / "settlement_gap.u8")
    insp["settlement_gap"] = {"url": "inspect/settlement_gap.u8", "type": "uint8", **grid,
                              "unit": "days on foot", "label": "To the nearest settlement", "nodata": 255}
    del G, rgba
    dep = json.loads((S10 / "resources.json").read_text())
    if dep:
        la, lo = sphere.unwarp_latlon(np.array([d["lat"] for d in dep]), np.array([d["lon"] for d in dep]))
        im = Image.new("RGBA", (width, width // 2), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        for d, a, b in zip(dep, la, lo):
            x = (b + 180) / 360 * width
            y = (90 - a) / 180 * (width // 2)
            r = 2 + 2 * d["size"]
            dr.ellipse([x - r, y - r, x + r, y + r], fill=RES_COLORS[d["kind"]] + (255,), outline=(0, 0, 0, 255))
        tiles.write_pyramid(np.asarray(im), out / "tiles" / "resources", MAX_Z, fmt="png")
        layers.append({"id": "resources", "name": "Resource deposits", "kind": "imagery",
                       "url": "tiles/resources/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                       "legend": [[k, "#%02x%02x%02x" % RES_COLORS[k]] for k in RESOURCES]})
    return layers, insp


PEOPLE_COLORS = {"Humans": (226, 222, 208), "Gulikhē": (70, 90, 220), "Berkapkhē": (232, 160, 40),
                 "Nukhkhē": (60, 110, 130), "Nahkhē": (200, 160, 100), "Hirkhē": (70, 190, 200),
                 "Alakapkhē": (40, 60, 140), "Talkhē": (120, 220, 130), "Hanëinkhē": (140, 120, 200),
                 "Lamhankhē": (180, 80, 200), "Alawankhē": (150, 30, 40), "Dalkhē": (100, 110, 220),
                 "Galkhē": (160, 200, 230), "Tsutkhē": (140, 140, 140), "Hanëkhē": (40, 240, 240),
                 "Gawikhē": (150, 70, 110), "Wimkhē": (250, 230, 90), "Hunkhē": (160, 80, 140),
                 "Mulpik": (60, 200, 140), "Yappakhkhē": (30, 90, 220), "Watsipik": (150, 110, 70),
                 "Hapkap": (40, 170, 190), "Berepkhē": (100, 100, 120), "Gordër": (40, 160, 170),
                 "Mukpik": (90, 60, 160), "Hanëgawi": (90, 140, 60), "Khemguli": (200, 60, 80),
                 "Gawipakh": (230, 220, 160), "Jerin": (240, 120, 40), "Dōhak": (180, 150, 60),
                 "Pumiin": (240, 200, 120), "Senahip": (240, 120, 60), "Talin": (130, 230, 200),
                 "Oruinkhē": (235, 215, 140), "Hartsapkhē": (170, 30, 90), "Hittup": (200, 110, 90),
                 "Hemgawi": (80, 120, 170), "Lomep": (120, 100, 140), "Aruseli": (210, 150, 120)}


def export_peoples(out, width, ST, land):
    """Stage 11 overlays: main people, mixing, frontiers, nomadic ranges, one ancestry map
    per people, and the region grid + table for the inspect tool."""
    S11 = ST / "s11"
    layers, insp, extra = [], {}, {}
    if not (S11 / "shares.npy").exists():
        return layers, insp, extra
    S15 = ST / "s15"                                        # Stage 15 adjusts the shares for migration
    SH = S15 if (S15 / "shares.npy").exists() else S11
    sh = np.load(SH / "shares.npy")                         # (1 + K, regions): humans first
    anc = np.load(S11 / "ancestry.npy")
    peo = json.loads((S11 / "peoples.json").read_text())
    names = [p["name"] for p in peo]
    regs = json.loads((ST / "s10" / "regions.json").read_text())
    live = np.array([r["livelihood"] for r in regs])
    pres = np.load(S11 / "presence.npy")
    inhabited = np.array([r["pop"] > 0 and r["ice"] < 0.8 for r in regs])
    reg = sphere.cube_to_equirect_nearest(np.load(ST / "s10" / "regions.npy"), width)
    reg = np.where((reg >= 0) & inhabited[np.maximum(reg, 0)], reg, -1)       # the empty ice shows nothing
    has = reg >= 0
    ri = np.where(has, reg, 0)
    NR = sh.shape[1]
    col = np.array([PEOPLE_COLORS.get(n, (128, 128, 128)) for n in names], np.uint8)
    main = np.argmax(sh, 0)
    top = sh.max(0)
    srt = np.sort(sh, 0)
    second = srt[-2]
    grp = "Peoples"

    def edges_of(lab):
        e = np.zeros(lab.shape, bool)
        e[:, 1:] |= lab[:, 1:] != lab[:, :-1]
        e[1:] |= lab[1:] != lab[:-1]
        return e

    # main people: colour of the largest group, paler where it is a thin majority
    a = np.clip(0.35 + 0.65 * (top - 0.3) / 0.7, 0.35, 1.0)
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = col[main[ri]]
    rgba[..., 3] = np.where(has, (np.where(main == 0, 120, 235 * a))[ri], 0).astype(np.uint8)
    tiles.write_pyramid(rgba, out / "tiles" / "peoples-main", MAX_Z, fmt="png", resample=Image.NEAREST)
    order = sorted(range(len(names)), key=lambda i: -peo[i]["pop"])
    layers.append({"id": "peoples-main", "group": grp, "name": "Main people", "kind": "imagery",
                   "url": "tiles/peoples-main/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[names[i], "#%02x%02x%02x" % tuple(col[i])] for i in order]})
    del rgba
    # mixing: how many peoples share a place (1 - sum of squared shares)
    MIX_STOPS = [(0.0, (246, 244, 236)), (0.2, (200, 220, 160)), (0.45, (240, 190, 80)), (0.7, (200, 70, 90)),
                 (1.0, (90, 30, 110))]
    div = 1 - (sh ** 2).sum(0)
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp(np.clip(div / 0.75, 0, 1), MIX_STOPS)[ri]
    rgba[..., 3] = np.where(has, 210, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "peoples-mixing", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "peoples-mixing", "group": grp, "name": "Mixing of peoples", "kind": "imagery",
                   "url": "tiles/peoples-mixing/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["one people", "#f6f4ec"], ["a minority present", "#c8dca0"],
                              ["mixed", "#f0be50"], ["no clear majority", "#c8465a"]]})
    # frontiers: where two peoples each hold a large share, and where the main people changes
    fr = np.clip((second - 0.12) / 0.3, 0, 1)
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = col[main[ri]]
    rgba[..., 3] = np.where(has, (fr * 200)[ri], 0).astype(np.uint8)
    e = edges_of(np.where(has, main[ri], -1)) & has
    rgba[e] = (20, 20, 20, 230)
    tiles.write_pyramid(rgba, out / "tiles" / "peoples-frontiers", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "peoples-frontiers", "group": grp, "name": "Frontiers and overlap", "kind": "imagery",
                   "url": "tiles/peoples-frontiers/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["edge of a people's majority", "#141414"],
                              ["two peoples share the land (colour: the larger)", "#c08850"]]})
    del rgba, e
    # nomadic ranges: herding and foraging land, coloured by its main people
    nomadic = {i for i, p in enumerate(peo) if p.get("nomad")}
    herd = np.isin(live, [3])
    forage = np.isin(live, [4])
    nm_main = main.copy()
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = col[nm_main[ri]]
    aa = np.where(herd, 220, np.where(forage, 110, 0))
    rgba[..., 3] = np.where(has, aa[ri], 0).astype(np.uint8)
    tiles.write_pyramid(rgba, out / "tiles" / "peoples-nomads", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "peoples-nomads", "group": grp, "name": "Herders and foragers", "kind": "imagery",
                   "url": "tiles/peoples-nomads/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["herding land (colour: main people)", "#a05090"],
                              ["foraging land (paler)", "#d8b0d0"]]})
    # one map per people: ancestry within Khēhol, share elsewhere; heartland edge outlined
    zs = 2
    ws = tiles.TILE * 2 * 2 ** zs
    rs = reg[:: width // ws, :: width // ws]
    hs = rs >= 0
    rsi = np.where(hs, rs, 0)
    kh = [0] + [i for i, p in enumerate(peo) if p["genus"] == "Khēhol" and i > 0]     # rows of ancestry.npy
    choices = []
    for i, p in enumerate(peo):
        if i in kh and p["name"] != "Tsutkhē":
            v = anc[kh.index(i)]
            what = "ancestry"
        else:
            v = sh[i]
            what = "share of the people"
        c = np.array(PEOPLE_COLORS.get(p["name"], (128, 128, 128)), np.float32)
        t = np.clip(v / max(float(np.percentile(v[v > 0], 99.5)) if (v > 0).any() else 1, 1e-6), 0, 1) ** 0.6
        rgba = np.zeros(rs.shape + (4,), np.uint8)
        rgba[..., :3] = c.astype(np.uint8)
        rgba[..., 3] = np.where(hs, (t * 230)[rsi], 0).astype(np.uint8)
        if i > 0:
            core = (pres[i - 1] > 0.5) & (sh[i] > 0.02)
            cm = np.where(hs, core[rsi], False)
            ce = edges_of(cm) & hs
            rgba[ce] = (10, 10, 10, 255)
        key = p.get("key", "humans")
        tiles.write_pyramid(rgba, out / "tiles" / f"people-{key}", zs, fmt="png", resample=Image.NEAREST)
        choices.append({"name": p["name"], "url": f"tiles/people-{key}/{{z}}/{{x}}/{{y}}.png", "what": what,
                        "pop": p["pop"]})
    layers.append({"id": "people-one", "group": grp, "name": "One people", "kind": "imagery",
                   "url": choices[1]["url"], "maxZoom": zs, "show": False, "choices": choices,
                   "legend": [["more", "#888888"], ["heartland edge", "#0a0a0a"]]})
    # inspect: region id grid + per-region top peoples
    iw = 2048; f = width // iw
    np.where(has[::f, ::f], reg[::f, ::f], 65535).astype("<u2").tofile(out / "inspect" / "region.u16")
    insp["region"] = {"url": "inspect/region.u16", "type": "uint16", "width": iw, "height": iw // 2,
                      "nodata": 65535}
    shutil.copy(SH / "regions_top.json", out / "peoples.json")
    extra["peoples"] = {"url": "peoples.json", "grid": "region"}
    return layers, insp, extra


def family_colors(fams):
    """A colour per language family, chosen so neighbouring families differ in hue (greedy,
    largest first); small families muted."""
    import colorsys
    ids = {f["id"]: i for i, f in enumerate(fams)}
    cand = np.arange(48) / 48.0
    hue = np.full(len(fams), -1.0)
    for i, f in enumerate(fams):
        nb = [hue[ids[j]] for j, _ in f.get("neighbours", []) if j in ids and hue[ids[j]] >= 0]
        used = [h for h in hue[:i] if h >= 0]
        def score(h):
            dn = min([min(abs(h - x), 1 - abs(h - x)) for x in nb] or [0.5])
            du = min([min(abs(h - x), 1 - abs(h - x)) for x in used[-6:]] or [0.5])
            return dn * 3 + du + 0.01 * ((h * 7.3 + i * 0.37) % 1)
        hue[i] = max(cand, key=score)
    out = np.zeros((len(fams), 3), np.float32)
    for i, f in enumerate(fams):
        s_, v = {"small": (0.3, 0.62), "medium": (0.62, 0.86)}.get(f["size"], (0.78, 0.95))
        out[i] = colorsys.hsv_to_rgb(hue[i], s_, v)
    return out


def export_languages(out, width, ST):
    """Stage 12 overlays: language families (shaded by branch) and their diversity, plus the
    per-region table for the inspect tool (it shares the Stage 11 region grid)."""
    S12 = ST / "s12"
    layers, extra = [], {}
    if not (S12 / "families.json").exists():
        return layers, extra
    from scipy.spatial import cKDTree
    S15 = ST / "s15"                                        # Stage 15 adjusts the tables for migration
    LG = S15 if (S15 / "families.json").exists() else S12
    fams = json.loads((LG / "families.json").read_text())
    dom = np.load(LG / "dominant.npy")
    brn = np.load(LG / "dominant_branch.npy")
    regs = json.loads((ST / "s10" / "regions.json").read_text())
    reg = sphere.cube_to_equirect_nearest(np.load(ST / "s10" / "regions.npy"), width)
    d = np.where(reg >= 0, dom[np.maximum(reg, 0)], -1)
    has = d >= 0
    di = np.maximum(d, 0)
    bb = np.where(has, brn[np.maximum(reg, 0)], 0)
    col = family_colors(fams)
    grp = "Languages"

    def edges_of(lab):
        e = np.zeros(lab.shape, bool)
        e[:, 1:] |= lab[:, 1:] != lab[:, :-1]
        e[1:] |= lab[1:] != lab[:-1]
        return e
    shade = 0.72 + 0.28 * ((bb * 7) % 5) / 4.0
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = np.clip(col[di] * shade[..., None] * 255, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.where(has, 225, 0)
    eb_ = edges_of(np.where(has, d * 64 + bb, -1)) & has
    rgba[eb_] = (rgba[eb_].astype(np.int16) * 0.75).astype(np.uint8)
    ef = edges_of(d) & has
    rgba[ef] = (18, 18, 18, 240)
    tiles.write_pyramid(rgba, out / "tiles" / "languages", MAX_Z, fmt="png", resample=Image.NEAREST)
    big = [i for i, f in enumerate(fams) if f["size"] != "small"]
    layers.append({"id": "languages", "group": grp, "name": "Language families", "kind": "imagery",
                   "url": "tiles/languages/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[fams[i]["label"], "#%02x%02x%02x" % tuple((col[i] * 255).astype(int))] for i in big]
                   + [["small families and isolates (muted)", "#9e9e9e"], ["branches: shades of one colour", "#cccccc"]]})
    del rgba
    # diversity: families per 100,000 km2 within 300 km
    lat = np.array([r["lat"] for r in regs]); lon = np.array([r["lon"] for r in regs])
    xyz = sphere.latlon_to_xyz(lat, lon).reshape(-1, 3)
    R = load_planet().radius_km
    rad = 300.0
    idx = cKDTree(xyz).query_ball_point(xyz, 2 * math.sin(rad / R / 2))
    nf = np.array([len(set(int(dom[j]) for j in ii if dom[j] >= 0)) for ii in idx], np.float64)
    dens = nf / (math.pi * rad ** 2) * 1e5
    DIV_STOPS = [(0.0, (240, 238, 226)), (0.25, (190, 215, 160)), (0.5, (240, 190, 80)), (0.75, (210, 80, 70)),
                 (1.0, (110, 30, 100))]
    t = np.clip(np.log2(np.maximum(dens, 0.35) / 0.35) / np.log2(8 / 0.35), 0, 1)
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp(t, DIV_STOPS)[np.maximum(reg, 0)]
    rgba[..., 3] = np.where(has, 210, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "languages-diversity", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "languages-diversity", "group": grp, "name": "Language diversity", "kind": "imagery",
                   "url": "tiles/languages-diversity/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["one family over a wide area (spread zone)", "#f0eee2"], ["a few", "#bed7a0"],
                              ["several", "#f0be50"], ["many families packed together", "#d25046"],
                              ["residual zone (8+ per 100,000 km²)", "#6e1e64"]]})
    shutil.copy(LG / "region_langs.json", out / "languages.json")
    extra["languages"] = {"url": "languages.json", "grid": "region"}
    return layers, extra


FOLK_COLORS = {   # local tradition types (Stage 13)
    "ancestors": (196, 160, 120), "hearth": (214, 196, 140), "place": (120, 160, 110), "shamanic": (150, 175, 200),
    "sky": (190, 205, 225), "rains": (215, 170, 95), "masks": (110, 140, 95), "sea": (110, 160, 185),
    "taboo": (120, 190, 180), "sacrifice": (170, 95, 90), "peaks": (165, 150, 175), "sites": (200, 140, 110),
    "gift": (130, 150, 150), "custom": (200, 200, 195), "waters": (125, 175, 150),
}


def export_religions(out, width, ST):
    """Stage 13 overlays: the main great tradition (strength by share, over the local
    tradition types), the local tradition types, and religious diversity; plus the
    per-region table for the inspect tool."""
    S13 = ST / "s13"
    layers, extra = [], {}
    if not (S13 / "traditions.json").exists():
        return layers, extra
    S15 = ST / "s15"                                        # Stage 15 adjusts the tables for migration
    RG = S15 if (S15 / "region_religions.json").exists() else S13
    trs = json.loads((RG / "traditions.json").read_text())
    share = np.load(RG / "great_share.npy").astype(np.float32)
    folk = np.load(S13 / "folk.npy").astype(np.int32)
    dom = np.load(S15 / "religion_dominant.npy" if RG == S15 else S13 / "dominant.npy")
    rr = json.loads((RG / "region_religions.json").read_text())["regions"]
    NG = share.shape[1]
    NR = len(folk)
    great = [t for t in trs if t["group"] == "great"]
    local = [t for t in trs if t["group"] == "local"]
    reg = sphere.cube_to_equirect_nearest(np.load(ST / "s10" / "regions.npy"), width)
    ri = np.maximum(reg, 0)
    lived = np.array([len(x) > 0 for x in rr] + [False])[np.where(reg >= 0, reg, NR)]
    grp = "Religions"
    people_main = (dom >= NG) & (dom < NG + sum(1 for t in trs if t["group"] == "people"))

    def edges_of(lab):
        e = np.zeros(lab.shape, bool)
        e[:, 1:] |= lab[:, 1:] != lab[:, :-1]
        e[1:] |= lab[1:] != lab[:-1]
        return e
    top = share.argmax(1)
    v = share.max(1)
    gl = np.where(v >= 0.2, top, -1)
    # neighbour-aware colours for the great traditions
    lab = np.where(lived, gl[ri], -1)
    nb = {}
    for a_, b_ in ((lab[:, 1:], lab[:, :-1]), (lab[1:], lab[:-1])):
        m = (a_ >= 0) & (b_ >= 0) & (a_ != b_)
        for x, y in set(zip(a_[m].tolist(), b_[m].tolist())):
            nb.setdefault(x, set()).add(y); nb.setdefault(y, set()).add(x)
    order = sorted(range(NG), key=lambda i: -great[i]["followers"])
    import colorsys
    PAL = np.array([colorsys.hsv_to_rgb(h / 27, sv[0], sv[1]) for sv in ((0.85, 0.95), (0.55, 0.85), (0.95, 0.65))
                    for h in range(27)], np.float32)
    gcol = np.zeros((NG, 3), np.float32)
    taken = {}
    free = set(range(len(PAL)))
    for i in order:
        nbc = [PAL[taken[j]] for j in nb.get(i, ()) if j in taken]
        pool = sorted(free) or list(range(len(PAL)))
        def sc(c):
            return min([float(((PAL[c] - x) ** 2).sum()) for x in nbc] or [1.0]) + 0.001 * ((c * 7) % 11)
        c = max(pool, key=sc)
        taken[i] = c
        free.discard(c)
        gcol[i] = PAL[c]
    fcol = np.array([FOLK_COLORS.get(t["key"], (180, 180, 180)) for t in local], np.float32) / 255
    base = np.where(folk[:, None] >= 0, fcol[np.maximum(folk, 0)] * 0.55 + 0.45 * 0.62, 0.62)
    base[people_main] = (0.42, 0.42, 0.44)
    a = np.clip((v - 0.1) / 0.5, 0, 1)[:, None] * (v >= 0.2)[:, None]
    rc = base * (1 - a) + gcol[top] * a
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = np.clip(rc[ri] * 255, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.where(lived, 225, 0)
    e = edges_of(lab) & lived
    rgba[e] = (18, 18, 18, 240)
    tiles.write_pyramid(rgba, out / "tiles" / "religions", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "religions", "group": grp, "name": "Spreading traditions", "kind": "imagery",
                   "url": "tiles/religions/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[great[i]["label"], "#%02x%02x%02x" % tuple((gcol[i] * 255).astype(int))] for i in order[:30]]
                   + [[f"{max(NG - 30, 0)} smaller traditions (inspect a point to see them)", "#dddddd"],
                      ["paler: a smaller share (20-60%)", "#cccccc"],
                      ["local traditions (muted; see Local traditions)", "#b4aa96"],
                      ["other peoples' own ways", "#6b6b70"]]})
    # local tradition types
    fl = np.where(lived, folk[ri], -1)
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = (fcol[np.maximum(fl, 0)] * 255).astype(np.uint8)
    rgba[..., 3] = np.where(fl >= 0, 220, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "religions-local", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "religions-local", "group": grp, "name": "Local traditions", "kind": "imagery",
                   "url": "tiles/religions-local/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[t["kind"], "#%02x%02x%02x" % FOLK_COLORS.get(t["key"], (180, 180, 180))]
                              for t in local if t["followers"] > 0]})
    # diversity: how mixed the region's allegiances are (1 - sum of squared shares)
    dv = np.array([1 - sum((e[1] / 100) ** 2 for e in x) if x else 0 for x in rr] + [0], np.float64)
    STOPS = [(0.0, (240, 238, 226)), (0.35, (190, 215, 160)), (0.55, (240, 190, 80)), (0.7, (210, 80, 70)),
             (1.0, (110, 30, 100))]
    t_ = np.clip(dv / 0.75, 0, 1)
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = _ramp(t_, STOPS)[np.where(reg >= 0, reg, NR)]
    rgba[..., 3] = np.where(lived, 210, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "religions-mix", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "religions-mix", "group": grp, "name": "Religious mix", "kind": "imagery",
                   "url": "tiles/religions-mix/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [["one tradition", "#f0eee2"], ["one main, a minority", "#bed7a0"],
                              ["two in balance", "#f0be50"], ["several", "#d25046"], ["many, none above a third", "#6e1e64"]]})
    shutil.copy(RG / "region_religions.json", out / "religions.json")
    extra["religions"] = {"url": "religions.json", "grid": "region"}
    return layers, extra


def _greedy_colors(n, nb, rng_seed=7):
    """Distinct colours for n items so that neighbours differ (greedy, by index)."""
    import colorsys
    rng = np.random.default_rng(rng_seed)
    cand = np.array([colorsys.hsv_to_rgb(h, s_, v) for h in np.arange(36) / 36 for s_, v in
                     ((0.75, 0.92), (0.5, 0.82), (0.85, 0.75), (0.35, 0.95))], np.float32)
    out = np.zeros((n, 3), np.float32)
    done = np.zeros(n, bool)
    for i in range(n):
        nc = [out[j] for j in nb.get(i, ()) if done[j]]
        if nc:
            dmin = np.min([((cand - c) ** 2).sum(1) for c in nc], 0)
        else:
            dmin = np.ones(len(cand))
        k = int(np.argmax(dmin + 0.05 * rng.random(len(cand))))
        out[i] = cand[k]; done[i] = True
    return out


def export_polities(out, width, ST):
    """Stage 14 overlays: polities (vassals tinted toward their overlord), fallen empires,
    and the vertical realms of the cave and canopy peoples; plus the per-region table."""
    S14 = ST / "s14"
    layers, extra = [], {}
    if not (S14 / "polities.json").exists():
        return layers, extra
    po = json.loads((S14 / "polities.json").read_text())
    emp = json.loads((S14 / "empires.json").read_text())
    rea = json.loads((S14 / "realms.json").read_text())
    pid = np.load(S14 / "polity.npy")
    realm = np.load(S14 / "realm.npy")
    ext = np.load(S14 / "empires.npy")
    NR = len(pid)
    reg = sphere.cube_to_equirect_nearest(np.load(ST / "s10" / "regions.npy"), width)
    ri = np.where(reg >= 0, reg, NR)
    grp = "Polities"

    def edges_of(lab):
        e = np.zeros(lab.shape, bool)
        e[:, 1:] |= lab[:, 1:] != lab[:, :-1]
        e[1:] |= lab[1:] != lab[:-1]
        return e
    edges = json.loads((ST / "s10" / "edges.json").read_text())
    ea = np.array([x["a"] for x in edges]); eb = np.array([x["b"] for x in edges])
    nb = {}
    m = (pid[ea] >= 0) & (pid[eb] >= 0) & (pid[ea] != pid[eb])
    for a_, b_ in set(zip(pid[ea][m].tolist(), pid[eb][m].tolist())):
        nb.setdefault(a_, set()).add(b_); nb.setdefault(b_, set()).add(a_)
    col = _greedy_colors(len(po), nb)
    code = {x["code"]: k for k, x in enumerate(po)}
    for k, x in enumerate(po):
        rel = x["relations"]
        o = rel.get("vassal_of") or rel.get("tributary_of") or rel.get("colony_of") or rel.get("protectorate_of")
        if o in code:
            col[k] = 0.45 * col[k] + 0.55 * col[code[o]] * 1.1
    col = np.clip(col, 0, 1)
    pc = np.r_[col, np.zeros((1, 3), np.float32)]
    lab = np.r_[pid, -1][ri]
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = (pc[np.where(lab >= 0, lab, len(po))] * 255).astype(np.uint8)
    rgba[..., 3] = np.where(lab >= 0, 215, 0)
    # patchwork zones: hatched in a muted colour, with a thin rim
    zcol = None
    if (S14 / "zone.npy").exists():
        zone = np.load(S14 / "zone.npy")
        nz = int(zone.max()) + 1
        zcol = 0.55 * _greedy_colors(max(nz, 1), {}, 7) + 0.45 * np.array([0.6, 0.6, 0.6], np.float32)
        zl = np.r_[zone, -1][ri]
        on = (zl >= 0) & (lab < 0)
        yy, xx = np.indices(reg.shape)
        hatch = ((xx + yy) // 3) % 3 == 0
        rgba[on, :3] = (zcol[zl[on]] * 255).astype(np.uint8)
        rgba[on, 3] = np.where(hatch[on], 210, 70)
        ez = edges_of(zl) & on
        rgba[ez] = (60, 60, 60, 200)
        del yy, xx, hatch
    e = edges_of(lab) & (reg >= 0) & ((lab >= 0) | np.roll(lab >= 0, 1, 0) | np.roll(lab >= 0, 1, 1))
    rgba[e] = (15, 15, 15, 235)
    tiles.write_pyramid(rgba, out / "tiles" / "polities", MAX_Z, fmt="png", resample=Image.NEAREST)
    big = po[:20]
    layers.append({"id": "polities", "group": grp, "name": "Polities", "kind": "imagery",
                   "url": "tiles/polities/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[x["label"], "#%02x%02x%02x" % tuple((col[code[x["code"]]] * 255).astype(int))] for x in big]
                   + [["vassals, tributaries, protectorates and colonies: tinted toward their overlord", "#cccccc"],
                      ["hatched: patchwork zones of many small polities", "#999999"],
                      ["no colour: stateless land (bands, villages, wilderness)", "#444444"]]})
    del rgba
    # fallen empires: newest on top, each with its colour and a dark rim
    ecol = _greedy_colors(len(emp), {}, 11)
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    for k in range(len(emp)):                      # emp is oldest first
        on = np.r_[ext[k], False][ri]
        rgba[on, :3] = (ecol[k] * 255).astype(np.uint8)
        rgba[on, 3] = 150
        rim = edges_of(on.astype(np.int8)) & on
        rgba[rim] = (25, 25, 25, 230)
    tiles.write_pyramid(rgba, out / "tiles" / "empires", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "empires", "group": grp, "name": "Fallen empires", "kind": "imagery",
                   "url": "tiles/empires/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[x["label"], "#%02x%02x%02x" % tuple((ecol[k] * 255).astype(int))] for k, x in enumerate(emp)]
                   + [["overlaps: the later empire is drawn on top", "#cccccc"]]})
    del rgba
    # vertical realms
    rcol = _greedy_colors(len(rea), {}, 5)
    rl = np.r_[realm, -1][ri]
    rgba = np.zeros(reg.shape + (4,), np.uint8)
    rgba[..., :3] = (np.r_[rcol, np.zeros((1, 3), np.float32)][np.where(rl >= 0, rl, len(rea))] * 255).astype(np.uint8)
    rgba[..., 3] = np.where(rl >= 0, 220, 0)
    e = edges_of(rl) & (rl >= 0)
    rgba[e] = (15, 15, 15, 235)
    tiles.write_pyramid(rgba, out / "tiles" / "realms", MAX_Z, fmt="png", resample=Image.NEAREST)
    layers.append({"id": "realms", "group": grp, "name": "Realms below and above", "kind": "imagery",
                   "url": "tiles/realms/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                   "legend": [[x["label"], "#%02x%02x%02x" % tuple((rcol[k] * 255).astype(int))] for k, x in enumerate(rea)]})
    # human culture types (the culture palette), which shape the politics
    if (S14 / "culture.npy").exists():
        import colorsys
        from . import cultures as CUL
        cu = np.load(S14 / "culture.npy").astype(np.int32)
        cj = json.loads((S14 / "cultures.json").read_text())
        nC = len(CUL.KEYS)
        ccol = np.array([colorsys.hsv_to_rgb((k * 0.381) % 1.0, 0.55 + 0.3 * (k % 2), 0.95 - 0.25 * (k % 3 == 2))
                         for k in range(nC)], np.float32)
        cl = np.where(reg >= 0, np.r_[cu, -1][ri], -1)
        rgba = np.zeros(reg.shape + (4,), np.uint8)
        rgba[..., :3] = (np.r_[ccol, np.zeros((1, 3), np.float32)][np.where(cl >= 0, cl, nC)] * 255).astype(np.uint8)
        rgba[..., 3] = np.where(cl >= 0, 215, 0)
        tiles.write_pyramid(rgba, out / "tiles" / "cultures", MAX_Z, fmt="png", resample=Image.NEAREST)
        FORM = {"state": "kingdoms", "patchwork": "rival small polities", "special": "a form of its own",
                "stateless": "mostly stateless"}
        layers.append({"id": "cultures", "group": grp, "name": "Human culture types", "kind": "imagery",
                       "url": "tiles/cultures/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
                       "legend": [[f"{x['name']} ({FORM[x['politics']]})", "#%02x%02x%02x" % tuple((ccol[k] * 255).astype(int))]
                                  for k, x in enumerate(cj) if x["population"] > 0]})
    shutil.copy(S14 / "region_polities.json", out / "polities.json")
    extra["polities"] = {"url": "polities.json", "grid": "region"}
    return layers, extra


def glacial_lake_weights(ST, latest):
    """Where the deep-zoom renderer may scatter small glacial lakes (weights 0..1).

    Kettles: hollows left by buried ice blocks in the outwash and moraine belt just inside
    the LGM ice-sheet limit, on soft-rock lowland (North German plain, Minnesota).
    Tarns: cirque lakes in mountains glaciated at the LGM and ice-free today, above the
    local valley floors (Pyrenees, Rockies)."""
    from scipy import ndimage as ndi
    S3 = ST / "s03"
    if not (S3 / "lgm_ice.npy").exists():
        z = np.zeros_like(np.load(latest("elevation.npy")), np.float32)
        return z, z
    lgm = np.load(S3 / "lgm_ice.npy"); ice = np.load(S3 / "ice.npy")
    elev = np.load(latest("elevation.npy")); prov = np.load(ST / "s02" / "province.npy")
    land = elev > 0
    free = land & (ice == 0)
    ket = np.zeros(elev.shape, np.float32); tarn = np.zeros(elev.shape, np.float32)
    for i in range(6):
        sheet = lgm[i] == 1
        # cells from the ice limit (~6 km each): the moraine belt is ~10-150 km wide
        d = ndi.distance_transform_edt(sheet)
        belt = np.clip(1 - (d - 3) / 22, 0, 1) * (d > 0)
        soft = (prov[i] == 9) | (prov[i] == 7) | (prov[i] == 3)
        relief = ndi.maximum_filter(elev[i], 5) - ndi.minimum_filter(elev[i], 5)
        k = belt * soft * free[i] * (elev[i] < 700) * np.clip(1 - relief / 400, 0, 1)
        ket[i] = ndi.gaussian_filter(k.astype(np.float32), 1.5)
        glac = (lgm[i] == 1) | (lgm[i] == 2)
        valley = ndi.minimum_filter(elev[i], 9)
        hi = np.clip((elev[i] - valley - 500) / 700, 0, 1) * np.clip((elev[i] - 900) / 600, 0, 1)
        t = glac * free[i] * hi
        tarn[i] = ndi.gaussian_filter(t.astype(np.float32), 1.0)
    return np.clip(ket * 1.4, 0, 1), np.clip(tarn * 1.6, 0, 1)


def export(out, planet):
    from .stages.s01_tectonics import BOUNDARY_TYPES, PROVINCES
    t0 = time.time()
    S1 = BUILD / "stages" / "s01"
    S = BUILD / "stages" / "s02"
    ST = BUILD / "stages"

    def latest(name):
        """The newest stage output of this name (later stages refine earlier ones)."""
        for st in ("s06", "s05", "s04", "s03", "s02", "s01"):
            if (ST / st / name).exists():
                return ST / st / name
        raise FileNotFoundError(name)
    elev_c = np.load(latest("elevation.npy"))
    if (ST / "s08" / "elev_delta.npy").exists():                   # Wandering Massif
        elev_c = elev_c + np.load(ST / "s08" / "elev_delta.npy")
    elev_c = smooth_t1(elev_c, ST)
    sphere.set_export_warp(EXPORT_WARP_KM, planet.radius_km, planet.seed + 91)
    width = tiles.TILE * 2 * 2**MAX_Z
    elev = sphere.cube_to_equirect(elev_c, width)
    land = elev > 0
    hyd = (ST / "s06" / "ocean.npy").exists()
    if hyd:
        ocean_e = sphere.cube_to_equirect_nearest(np.load(ST / "s06" / "ocean.npy"), width)
        land = ~ocean_e
        lake_lv = sphere.cube_to_equirect_nearest(np.load(ST / "s06" / "lake_level.npy"), width)
        lake_e = np.isfinite(lake_lv)
        elev_vis = np.where(lake_e, lake_lv, elev)
        del ocean_e
    else:
        lake_e = np.zeros(land.shape, bool); elev_vis = elev
    plate = sphere.cube_to_equirect_nearest(np.load(S1 / "plate.npy"), width)
    prov = sphere.cube_to_equirect_nearest(np.load(S / "province.npy"), width)
    bnd = sphere.cube_to_equirect_nearest(np.load(S / "boundary.npy"), width)
    ice = sphere.cube_to_equirect_nearest(np.load(latest("ice.npy")), width)
    temp = sphere.cube_to_equirect(np.load(latest("temperature.npy")), width)
    age = sphere.cube_to_equirect_nearest(np.load(S / "seafloor_age.npy"), width)
    print(f"  resampled to equirect {width}x{width//2} in {time.time()-t0:.1f}s")

    if out.exists():
        shutil.rmtree(out)
    (out / "tiles").mkdir(parents=True)
    veg = load_veg_equirect(ST, width)
    relief = tiles.render_relief(elev_vis, land & ~lake_e, planet.radius_km, ice, temp=temp, veg=veg)
    river_overlay = None
    if hyd:
        relief[lake_e & (ice == 0)] = tiles.WATER
        if veg is not None:      # the Brought Sea: saltier, greener water
            relief[lake_e & (veg["special"] == 56)] = (58, 132, 140)
    powers = json.loads((ST / "s08" / "powers.json").read_text()) if (ST / "s08" / "powers.json").exists() else {}
    # (the Standing Storm's clouds are no longer drawn: the place keeps its rain and label)
    if hyd:
        river_overlay = make_river_overlay(planet.radius_km * 1000, ST)
    tiles.write_pyramid(relief, out / "tiles" / "relief", MAX_Z, fmt="jpg", overlay=river_overlay)
    del relief, elev_vis
    tiles.write_float_pyramid(elev, out / "tiles" / "elevation", MAX_Z, tiles.encode_elevation_rg16,
                              aux=tiles.encode_ice_temp(ice, temp))

    # plates overlay (RGBA): tinted plates, boundaries coloured by type
    pal = _palette(int(plate.max()) + 1).astype(np.uint8)
    rgba = np.zeros(plate.shape + (4,), np.uint8)
    rgba[..., :3] = pal[plate]
    rgba[..., 3] = 90
    for k, c in BOUNDARY_COLORS.items():
        m = bnd == k
        rgba[m, :3] = c
        rgba[m, 3] = 255
    tiles.write_pyramid(rgba, out / "tiles" / "plates", MAX_Z, fmt="png", resample=Image.NEAREST)
    # provinces overlay
    rgba = np.zeros(prov.shape + (4,), np.uint8)
    rgba[..., :3] = PROVINCE_COLORS[prov]
    rgba[..., 3] = 200
    tiles.write_pyramid(rgba, out / "tiles" / "provinces", MAX_Z, fmt="png", resample=Image.NEAREST)
    # sea-floor age overlay (young red -> old blue, as on the classic age maps)
    rgba = np.zeros(age.shape + (4,), np.uint8)
    t = np.clip(age / 180.0, 0, 1)
    rgba[..., :3] = _ramp(t, AGE_STOPS)
    rgba[..., 3] = np.where((age >= 0) & ~land, 215, 0)
    tiles.write_pyramid(rgba, out / "tiles" / "seafloor-age", MAX_Z, fmt="png")
    # bathymetric tint: banded depth zones, land transparent
    rgba = np.zeros(elev.shape + (4,), np.uint8)
    d = np.clip(-elev, 0, 11000)
    band = np.searchsorted(np.array(DEPTH_BANDS), d, side="right") - 1
    rgba[..., :3] = DEPTH_COLORS[np.clip(band, 0, len(DEPTH_COLORS) - 1)]
    rgba[..., 3] = np.where(land, 0, 235)
    tiles.write_pyramid(rgba, out / "tiles" / "bathymetry", MAX_Z, fmt="png")
    del rgba, d, band, t
    climate_layers, climate_inspect = export_climate(out, width, elev, land, latest)
    erosion_layers, erosion_inspect = export_erosion(out, width, iw_=2048, latest=latest)
    climate_layers += erosion_layers
    climate_inspect.update(erosion_inspect)
    s5_layers, s5_inspect = export_stage5(out, width, land, latest)
    climate_layers = s5_layers + climate_layers
    hyd_layers, hyd_inspect, hyd_manifest = export_hydrology(out, width, elev, land, planet.radius_km * 1000, ST)
    if hyd_layers:
        climate_layers = hyd_layers + [l for l in climate_layers if l["id"] != "drainage"]
    climate_inspect.update(hyd_inspect)
    climate_inspect.update(s5_inspect)
    veg_manifest = {}
    if veg is not None:
        veg_layers, veg_inspect, veg_manifest = export_vegetation(out, width, veg, ST)
        climate_layers = veg_layers + climate_layers
        climate_inspect.update(veg_inspect)
        del veg
    if (ST / "s08" / "magic.npy").exists():
        mg_layers, mg_inspect = export_magic(out, width, ST, land)
        climate_layers = mg_layers + climate_layers
        climate_inspect.update(mg_inspect)
        if (ST / "s08" / "volcanoes.json").exists():
            from . import volcanoes as VC
            vj = json.loads((ST / "s08" / "volcanoes.json").read_text())
            powers["volcanoes"] = VC.render_list(vj["volcanoes"], sphere.unwarp_latlon)
        if "crown" in powers:                  # the tree follows the export warp like the terrain
            la, lo = sphere.unwarp_latlon(np.array([powers["crown"]["lat"]]), np.array([powers["crown"]["lon"]]))
            powers["crown"] = {**powers["crown"], "lat": round(float(la[0]), 4), "lon": round(float(lo[0]), 4)}
        veg_manifest.setdefault("veg", {})["powers"] = powers
    st_layers, st_inspect = export_settlements(out, width, ST, land)
    climate_layers = st_layers + climate_layers
    climate_inspect.update(st_inspect)
    gw_layers, gw_inspect = export_groundwork(out, width, ST, land)
    climate_layers = gw_layers + climate_layers
    climate_inspect.update(gw_inspect)
    pp_layers, pp_inspect, pp_extra = export_peoples(out, width, ST, land)
    climate_layers = pp_layers + climate_layers
    lg_layers, lg_extra = export_languages(out, width, ST)
    climate_layers = lg_layers + climate_layers
    pp_extra.update(lg_extra)
    rl_layers, rl_extra = export_religions(out, width, ST)
    climate_layers = rl_layers + climate_layers
    pp_extra.update(rl_extra)
    po_layers, po_extra = export_polities(out, width, ST)
    climate_layers = po_layers + climate_layers
    pp_extra.update(po_extra)
    climate_inspect.update(pp_inspect)
    print(f"  wrote tiles in {time.time()-t0:.1f}s")

    iw = 2048
    f = width // iw
    (out / "inspect").mkdir(exist_ok=True)
    small = elev.reshape(iw // 2, f, iw, f).mean(axis=(1, 3))
    np.clip(np.round(small), -32768, 32767).astype("<i2").tofile(out / "inspect" / "elevation.i16")
    plate[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "plate.u8")
    prov[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "province.u8")
    ice[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "ice.u8")
    np.clip(age[::f, ::f], -1, 254).astype(np.int16).astype(np.uint8).tofile(out / "inspect" / "seafloor_age.u8")
    # boundary type within ~50 km: dilate before decimating so thin lines survive
    from scipy import ndimage as ndi
    bd = ndi.maximum_filter(bnd, size=f * 2 + 1)
    bd[::f, ::f].astype(np.uint8).tofile(out / "inspect" / "boundary.u8")

    # glacial lake districts for the deep-zoom renderer (weight 0..255)
    #   R: ice-scoured lake country, G: kettle country, B: tarn (cirque) country
    lk = sphere.cube_to_equirect(np.load(latest("lake_district.npy")), iw)
    ket, tarn = glacial_lake_weights(ST, latest)
    rgb = np.stack([lk, sphere.cube_to_equirect(ket, iw), sphere.cube_to_equirect(tarn, iw)], -1)
    Image.fromarray(np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8)).save(out / "lakes.png")
    shutil.copy(ROOT / "reference" / "continent-sketch-v1.jpg", out / "sketch.jpg")
    shutil.copy(S / "plates.json", out / "plates.json")
    notes = WORLD / "notes.geojson"
    if notes.exists():
        shutil.copy(notes, out / "notes.geojson")

    stats = {st: json.loads((ST / st / "stats.json").read_text())
             for st in ("s02", "s03", "s04", "s05", "s06", "s07", "s08", "s09", "s10", "s11", "s12", "s13", "s14", "s15") if (ST / st / "stats.json").exists()}
    pdata = json.loads((S / "plates.json").read_text())
    grid = {"width": iw, "height": iw // 2}
    manifest = {
        "build": git_rev(),
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "stage": STAGE[0],
        "stageName": STAGE[1],
        "planet": planet.summary(),
        "stats": stats,
        "tiles": {"tileSize": tiles.TILE, "maxZoom": MAX_Z, "scheme": "geographic"},
        "layers": [
            {"id": "relief", "name": "Shaded relief", "kind": "imagery",
             "url": "tiles/relief/{z}/{x}/{y}.jpg", "maxZoom": MAX_Z, "show": True,
             "refine": "relief"},
            {"id": "plates", "name": "Tectonic plates & boundaries", "kind": "imagery",
             "url": "tiles/plates/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
             "legend": [["Convergent", "#ff3c32"], ["Divergent", "#3cc8ff"], ["Transform", "#78ff78"]]},
            {"id": "provinces", "name": "Geologic provinces", "kind": "imagery",
             "url": "tiles/provinces/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False, "alpha": 0.75,
             "legend": [[n, "#%02x%02x%02x" % tuple(PROVINCE_COLORS[i])] for i, n in enumerate(PROVINCES)]},
            {"id": "bathymetry", "name": "Ocean depth zones", "kind": "imagery",
             "url": "tiles/bathymetry/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
             "legend": [[f"{a:g}–{b:g} m", "#%02x%02x%02x" % tuple(c)]
                        for a, b, c in zip(DEPTH_BANDS, DEPTH_BANDS[1:] + [11000], DEPTH_COLORS)]},
            {"id": "seafloor-age", "name": "Sea-floor age", "kind": "imagery",
             "url": "tiles/seafloor-age/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "show": False,
             "legend": [[f"{a} Myr", "#%02x%02x%02x" % tuple(_ramp(np.array([a / 180.0]), AGE_STOPS)[0])]
                        for a in (0, 20, 40, 70, 100, 140, 180)]},
            *climate_layers,
            {"id": "sketch", "name": "Original sketch (v1)", "kind": "single",
             "url": "sketch.jpg", "show": False, "alpha": 0.6},
            {"id": "elevation", "name": "Elevation (terrain)", "kind": "terrain",
             "url": "tiles/elevation/{z}/{x}/{y}.png", "maxZoom": MAX_Z, "encoding": "rg16", "detailMaxZoom": 13,
             "lakes": "lakes.png"},
        ],
        "inspect": {
            "elevation": {"url": "inspect/elevation.i16", "type": "int16", **grid},
            "plate": {"url": "inspect/plate.u8", "type": "uint8", **grid},
            "province": {"url": "inspect/province.u8", "type": "uint8", **grid, "labels": PROVINCES},
            "ice": {"url": "inspect/ice.u8", "type": "uint8", **grid,
                    "labels": ["none", "Ice sheet", "Glacier / ice cap", "Sea ice (perennial)"]},
            "seafloor_age": {"url": "inspect/seafloor_age.u8", "type": "uint8", **grid,
                             "unit": "Myr", "nodata": 255},
            "boundary": {"url": "inspect/boundary.u8", "type": "uint8", **grid, "labels": BOUNDARY_TYPES},
            **climate_inspect,
        },
        **hyd_manifest,
        **veg_manifest,
        **pp_extra,
        "monthly": ({"url": "inspect/monthly.i16", "nlat": 180, "nlon": 360, "lapse_K_km": 7.5}
                    if (out / "inspect" / "monthly.i16").exists() else None),
        "plates": "plates.json",
        "plateCount": len(pdata["plates"]),
        "notes": "notes.geojson" if notes.exists() else None,
    }
    # named features for the map labels and the encyclopedia (needs the relief tiles
    # above for its locator pictures)
    from .export import gazetteer
    print("  gazetteer")
    gz = gazetteer.export(out, planet.radius_km, log=lambda m: print("   ", m))
    manifest["gazetteer"] = {"url": "gazetteer.json", "count": len(gz)}
    tiles.write_manifest(out / "manifest.json", manifest)
    return manifest


STAGE_MODULES = [
    ("continents & tectonics", s01_tectonics),
    ("elevation & bathymetry", s02_relief),
    ("rough climate & glacial history", s03_glacial),
    ("erosion & coasts", s04_erosion),
    ("final climate", s05_climate),
    ("hydrology", s06_hydrology),
    ("soils & biomes", s07_biomes),
    ("substrate, mana & magical places", s08_magic),
    ("people & settlements", s09_settlements),
    ("groundwork: regions, travel, resources", s10_groundwork),
    ("peoples", s11_peoples),
    ("language families", s12_languages),
    ("religions", s13_religions),
    ("polities", s14_polities),
    ("migration", s15_migration),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(BUILD / "site-data"))
    ap.add_argument("--cube-n", type=int, default=2048)
    ap.add_argument("--stages", default="1,2,3,4,5,6,7,8,9,10,11,12,13,14,15",
                    help="comma-separated stages to (re)compute before export; 'none' = export only")
    args = ap.parse_args()
    from pathlib import Path
    planet = load_planet()
    t0 = time.time()
    todo = set() if args.stages == "none" else {int(x) for x in args.stages.split(",")}
    for k, (label, mod) in enumerate(STAGE_MODULES, start=1):
        if k not in todo or mod is None:
            continue
        print(f"stage {k}: {label}")
        st = mod.run(args.cube_n)
        print(f"  done ({time.time()-t0:.1f}s)", {a: b for a, b in st.items() if not isinstance(b, (dict, list))})
    print("export")
    try:
        m = export(Path(args.out), planet)
    finally:
        sphere.set_export_warp(0, 1, 0)
    print(f"done: build {m['build']} in {time.time()-t0:.1f}s -> {args.out}")


if __name__ == "__main__":
    main()
