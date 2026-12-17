"""Stage 7: soils and biomes (PLAN.md section 4, P7).

Vegetation is described by a few continuous fields rather than by biome polygons,
so neighbouring biomes blend and the renderer can draw mixtures (savanna = grass
with scattered trees, forest-steppe = groves in grassland ...):

* ``woody``  W: the tree cover the moisture regime allows (0..1), ignoring cold.
             Rises with the moisture index P/PET, falls with the length of the
             dry season (fire and drought keep savannas open).
* ``bare``   B: ground left bare by drought (deserts, semi-desert), dunes, badlands,
             salt pans.
* ``green``  G: vigour of the grass and herb layer through the year (straw .. lush).
* ``t_warm`` / ``t_cold``: warmest / coldest month mean (C) at the cell's mean
             elevation.  The renderer applies the lapse rate to the refined
             relief, so tree line, krummholz, alpine meadow, bare rock and snow
             follow the real contours (vertical zonation), and the conifer share
             and leaf habit come from these two temperatures.
* ``soil``   class (below), which colours bare ground.
* ``special`` natural fantasy biomes: 1 canopy-deck jungle, 2 coral-tower archipelago.

The same composition (``worldgen.export.veg.compose``) gives tree / shrub / herb /
bare fractions and their colours for the baked imagery; the deep-zoom renderer
(viewer/src/detail/veg.ts) uses identical rules and adds patches and texture.

A biome map (for the legend and inspect panel) is classified from the composed
fractions; greenness by month is saved for later stages (farming, seasons).
"""
from __future__ import annotations

import json
import time

import numpy as np
from scipy import ndimage as ndi

from .. import climate, noise, sphere
from ..planet import BUILD, load_planet

S2 = BUILD / "stages" / "s02"
S3 = BUILD / "stages" / "s03"
S4 = BUILD / "stages" / "s04"
S5 = BUILD / "stages" / "s05"
S6 = BUILD / "stages" / "s06"
OUT = BUILD / "stages" / "s07"

SOILS = ["none", "Lithosol (thin, rocky)", "Aridisol (desert soil)", "Arenosol (sand, dunes)",
         "Laterite / oxisol", "Andisol (volcanic ash)", "Loess", "Chernozem (black earth)",
         "Kastanozem (chestnut steppe soil)", "Podzol", "Luvisol / brown forest soil", "Alluvial (fluvisol)",
         "Gelisol (permafrost)", "Histosol (peat)", "Solonchak (saline)", "Red desert (ferruginous)"]
SOIL_COLORS = [(0, 0, 0), (150, 142, 132), (208, 186, 148), (226, 198, 146), (178, 104, 66), (88, 82, 80),
               (206, 182, 136), (70, 60, 50), (150, 124, 92), (186, 178, 160), (140, 112, 84), (140, 128, 106),
               (128, 120, 104), (84, 70, 56), (228, 224, 212), (192, 120, 78)]

BIOMES = ["none", "Ice sheet / glacier", "Polar desert / fellfield", "Tundra", "Alpine meadow / páramo",
          "Boreal forest (taiga)", "Temperate conifer forest", "Temperate broadleaf & mixed forest",
          "Temperate rainforest", "Mediterranean woodland & scrub", "Temperate grassland / steppe",
          "Cold desert", "Hot desert", "Xeric shrubland / thornscrub", "Tropical savanna",
          "Tropical dry forest", "Tropical rainforest", "Tropical montane / cloud forest", "Mangrove",
          "Flooded grassland / marsh", "Canopy-deck jungle", "Coral-tower archipelago", "Salt flat",
          "Riparian corridor (gallery forest)", "Forest-steppe / wooded grassland",
          "Duskleaf forest (red-black lineage)", "Violetleaf island forest", "Goldleaf woodland",
          "Rustleaf forest & heath", "Gypsum dune sea", "Ice-blade field", "Stone forest (karst pinnacles)",
          "Lily sea", "Basalt & lava-river country", "Coastal fog desert", "Singing stone country",
          "Subtropical humid forest", "Temperate woodland & heath", "Kelp coast"]
BIOME_COLORS = [(0, 0, 0), (245, 248, 252), (196, 196, 190), (166, 176, 140), (190, 196, 150),
                (52, 92, 76), (60, 110, 82), (86, 140, 70), (36, 112, 92), (160, 150, 80), (206, 196, 120),
                (200, 190, 170), (236, 214, 160), (190, 160, 110), (196, 190, 90),
                (140, 150, 60), (30, 110, 40), (70, 150, 110), (20, 100, 90),
                (110, 170, 150), (0, 140, 90), (250, 120, 160), (246, 244, 236), (70, 160, 60), (150, 176, 90),
                (120, 30, 40), (130, 80, 180), (220, 180, 40), (190, 90, 40), (250, 250, 240), (170, 220, 250),
                (150, 150, 160), (120, 200, 120), (40, 30, 30), (210, 200, 180), (220, 150, 110),
                (60, 150, 70), (170, 170, 110), (90, 100, 40)]
# special codes (Stage 7 'special' field; viewer/src/detail/veg.ts draws them)
SPECIALS = {1: "Canopy-deck jungle", 2: "Coral-tower archipelago", 3: "Duskleaf (red-black) lineage",
            4: "Violetleaf lineage", 5: "Goldleaf lineage", 6: "Rustleaf lineage", 7: "Gypsum dune sea",
            8: "Ice-blade field", 9: "Stone forest", 10: "Lily sea", 11: "Basalt & lava-river country",
            12: "Kelp coast", 13: "Coastal fog desert", 14: "Singing stone country"}


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def run(n: int = 2048) -> dict:
    from ..export import veg as V
    t0 = time.time()
    planet = load_planet()
    R = planet.radius_km
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    perm = noise.make_perm(planet.seed + 7)

    elev = np.load(S6 / "elevation.npy")
    shape = elev.shape
    n = shape[1]
    ocean = np.load(S6 / "ocean.npy")
    land = ~ocean
    lat6, lon6 = sphere.cube_latlon(n)
    pts = sphere.cube_xyz(n).astype(np.float32).reshape(-1, 3)
    area = sphere.cube_cell_area(n, R)                     # km2 per cell (n, n)
    A6 = np.broadcast_to(area[None], shape)
    T = np.load(S5 / "temperature.npy")
    P = np.load(S5 / "precip.npy")
    pet = np.load(S6 / "pet.npy")
    ice = np.load(S5 / "ice.npy")
    log("loaded")

    # ------------------------------------------------ monthly fields (downscaled)
    clim = np.load(S5 / "climate.npz")
    Tm, Pr = clim["Tm"], clim["Pr"]
    up = lambda f: climate.to_cube(f, n, lat6, lon6)
    Tmean_c = Tm.mean(0)
    P_ratio = P / np.maximum(up(np.maximum(Pr, 0).sum(0)), 1.0)
    t_warm = np.full(shape, -99, np.float32)
    t_cold = np.full(shape, 99, np.float32)
    dry_m = np.zeros(shape, np.float32)
    # monthly PET share ~ warmth (Thornthwaite-like), for monthly greenness
    Tms = []
    wsum = np.zeros(shape, np.float32)
    for m in range(12):
        Tmo = T + up(Tm[m] - Tmean_c)
        np.maximum(t_warm, Tmo, out=t_warm)
        np.minimum(t_cold, Tmo, out=t_cold)
        Tms.append(Tmo.astype(np.float16))
        wsum += np.maximum(Tmo, 0) ** 1.3
    green_m = np.zeros((12,) + shape, np.uint8)
    prev = None
    for it in range(2):                                      # second pass: soil memory wraps the year
        for m in range(12):
            Tmo = Tms[m].astype(np.float32)
            Pmo = np.maximum(up(Pr[m]), 0) * P_ratio
            if it == 1:
                dry_m += ((Pmo < 2 * Tmo) & (Tmo > 0)).astype(np.float32)        # Gaussen dry month
            petm = pet * np.maximum(Tmo, 0) ** 1.3 / np.maximum(wsum, 1e-3)
            mi_m = np.clip(Pmo / np.maximum(petm, 5.0), 0, 3)
            g = smooth(mi_m, 0.15, 1.0) * smooth(Tmo, 0.0, 8.0)
            prev = g if prev is None else 0.55 * g + 0.45 * prev                 # soil-moisture memory
            if it == 1:
                green_m[m] = np.where(land, np.round(prev * 255), 0).astype(np.uint8)
    del Tms, P_ratio, wsum, prev
    log(f"monthly: warm/cold month, dry season, greenness")

    # ------------------------------------------------ moisture regime -> W, B, G
    MI = np.where(land, P / np.maximum(pet, 50.0), 3.0)
    gw = np.load(S6 / "groundwater.npy")
    wet = np.load(S6 / "wetland.npy")
    fpl = np.load(S6 / "floodplain.npy")
    landform = np.load(S4 / "landform.npy")
    koppen = np.load(S5 / "koppen.npy")
    from ..climate2 import KOPPEN
    kname = np.array(KOPPEN)
    summer_dry = np.isin(koppen, [KOPPEN.index(k) for k in KOPPEN if len(k) == 3 and k[1] == "s"])

    jit = noise.fbm(pts, 24.0, 4, 2.0, 0.5, 71.0, perm, False).reshape(shape).astype(np.float32)
    mi = MI * np.exp(0.25 * jit)                        # break up iso-lines a little
    woody = smooth(mi, 0.22, 0.95) * (1 - 0.55 * smooth(dry_m, 3.0, 8.5))
    woody *= 1 - 0.35 * summer_dry * smooth(mi, 1.2, 0.5)        # Mediterranean: open woodland & maquis
    bare = 1 - smooth(mi, 0.02, 0.32) ** 0.8
    green = smooth(mi, 0.12, 0.95) * (1 - 0.45 * smooth(dry_m, 2.0, 9.0))
    # groundwater keeps dry-country hollows green (oases, springs)
    gwb = smooth(gw, 0.02, 0.2) * smooth(-mi, -0.6, -0.1)
    woody = np.maximum(woody, 0.5 * gwb); bare *= 1 - 0.8 * gwb; green = np.maximum(green, 0.7 * gwb)
    # dunes, badlands, salt pans
    erg = landform == 1
    bare = np.where(erg, np.maximum(bare, 0.97), bare)
    bare = np.where(landform == 3, np.maximum(bare, 0.75), bare)
    bare = np.where(wet == 9, 1.0, bare)
    # wetlands: swamp forest and mangrove are forest; marshes, bogs and fens open
    woody = np.where(np.isin(wet, [2, 10]), np.maximum(woody, 0.9), woody)
    woody = np.where(np.isin(wet, [3, 4, 5, 6, 8, 11]), woody * 0.25, woody)
    green = np.where(np.isin(wet, [3, 5, 7, 8, 10, 11]), np.maximum(green, 0.8), green)
    bare = np.where((wet > 0) & (wet != 9), bare * 0.2, bare)
    log("moisture fields")

    # riparian corridors: floodplains and big rivers carry trees and green through dry land
    dis = np.load(S6 / "discharge_m3s.npy")
    rip = (fpl | (dis > 20)) & land
    ripw = ndi.gaussian_filter(rip.astype(np.float32), [0, 0.8, 0.8]) * 2.5
    riparian = np.clip(ripw, 0, 1) * smooth(-mi, -1.0, -0.25)            # only where the land is dry
    del dis

    # ------------------------------------------------ soils
    prov = np.load(S2 / "province.npy")
    glac = np.load(S3 / "glaciated.npy")
    lgm = np.load(S3 / "lgm_ice.npy")
    pf = np.load(S3 / "permafrost.npy")
    relief = ndi.maximum_filter(elev, size=(1, 3, 3)) - ndi.minimum_filter(elev, size=(1, 3, 3))
    soil = np.full(shape, 10, np.uint8)                                   # luvisol / brown forest
    soil[(T > 20) & (MI > 0.9)] = 4                                       # laterite (humid tropics)
    soil[(T > 16) & (MI > 0.5) & (MI <= 0.9) & np.isin(prov, [8, 9, 11])] = 4
    cool_humid = (t_warm < 20) & (MI > 1.0) & (T < 8)
    soil[cool_humid & (glac | np.isin(prov, [8]))] = 9                    # podzol on till and shields
    soil[cool_humid & (t_cold < -8)] = 9
    steppe = (T > -2) & (T < 16) & (MI > 0.3) & (MI < 0.75)
    soil[steppe] = 7
    soil[steppe & (MI < 0.5)] = 8
    # loess: downwind of the old ice sheets and of the deserts, on low ground
    d_ice = sphere.cube_edt((lgm > 0), pad=64) * (R * np.pi / 2 / n)
    near_sheet = (d_ice > 0) & (d_ice < 700) & (lgm == 0)
    soil[near_sheet & (elev < 1500) & (MI > 0.25) & (MI < 1.0) & (relief < 500) & (jit > -0.2)] = 6
    soil[(MI < 0.32)] = 2                                                 # aridisol
    red = noise.fbm(pts, 9.0, 3, 2.0, 0.5, 333.0, perm, False).reshape(shape)
    soil[(MI < 0.2) & (T > 14) & np.isin(prov, [8, 9, 11]) & (red > -0.05)] = 15   # red ferruginous desert
    soil[erg] = 3
    soil[np.isin(prov, [4, 10]) & (relief > 150)] = 5                     # volcanic ash
    soil[(relief > 1400) | ((relief > 900) & (elev > 2500))] = 1          # thin rocky mountain soils
    soil[fpl] = 11
    soil[np.isin(wet, [4, 5, 6])] = 13
    soil[(pf == 2) & (wet != 4)] = 12
    soil[(wet == 9) | ((wet == 8))] = 14
    soil[ocean] = 0
    del relief, d_ice, near_sheet, red
    log("soils")

    # ------------------------------------------------ natural fantasy biomes
    special = np.zeros(shape, np.uint8)
    # canopy-deck jungle: the ever-wet, ever-warm uplands and hill country (not the
    # river basins, which flood): a canopy so dense and continuous it carries a world
    cand = (land & (t_cold > 19) & (MI > 1.5) & (dry_m < 1.5) & (elev > 120) & (elev < 1500)
            & ~fpl & (wet == 0)).astype(np.float32)
    cs = np.stack([ndi.gaussian_filter(cand[f], 4.0) for f in range(6)])
    edge = noise.fbm(pts, 14.0, 4, 2.1, 0.5, 501.0, perm, False).reshape(shape)
    deck = (cs + 0.35 * edge > 0.62) & land
    lab, k = sphere.cube_label(deck)
    if k:
        sizes = np.bincount(lab.ravel(), weights=A6.ravel(), minlength=k + 1); sizes[0] = 0
        keep = np.argsort(sizes)[::-1][:4]
        keep = keep[sizes[keep] > 6e4]
        special[np.isin(lab, keep) & deck] = 1
    deck_km2 = float(A6[special == 1].sum())
    del cand, cs, edge, deck, lab
    # coral-tower archipelagos: warm clear shallow seas strewn with small islands
    llab, nl = sphere.cube_label(land)
    lsz = np.bincount(llab.ravel(), weights=A6.ravel(), minlength=nl + 1); lsz[0] = 0
    small_isl = land & (lsz[llab] < 4e3)
    isl_d = ndi.gaussian_filter(small_isl.astype(np.float32), [0, 10, 10])
    big_land = land & (lsz[llab] >= 4e4)
    d_big = sphere.cube_edt(big_land, pad=32) * (R * np.pi / 2 / n)
    reef = (~land | small_isl) & (elev > -400) & (T > 23.5) & (isl_d > 0.012) & (d_big > 120)
    rs = np.stack([ndi.gaussian_filter(reef[f].astype(np.float32), 5.0) for f in range(6)])
    edge = noise.fbm(pts, 10.0, 4, 2.1, 0.5, 777.0, perm, False).reshape(shape)
    reefz = (rs + 0.3 * edge > 0.55)
    lab, k = sphere.cube_label(reefz)
    if k:
        isl_cnt = ndi.sum(small_isl, lab, index=np.arange(k + 1))
        sizes = np.bincount(lab.ravel(), weights=A6.ravel(), minlength=k + 1); sizes[0] = 0
        score = np.asarray(isl_cnt) * (sizes > 2e4)
        keep = np.argsort(score)[::-1][:3]
        keep = keep[score[keep] > 0]
        special[np.isin(lab, keep) & reefz & (elev > -400)] = 2
    coral_km2 = float(A6[special == 2].sum())
    del llab, isl_d, d_big, rs, edge, reefz, lab, small_isl, big_land
    log(f"fantasy biomes: canopy deck {deck_km2/1e6:.2f} M km2, coral towers {coral_km2/1e3:.0f} k km2")
    feats = place_part_b(special, land, elev, T, P, MI, A6, lat6, lon6, landform, wet, prov, t_warm, ice, pts, perm, R, n, log)
    woody = np.where(special == 1, 1.0, woody)
    bare = np.where(special == 7, np.maximum(bare, 0.97), bare)
    bare = np.where(special == 1, 0.0, bare)
    green = np.where(special == 1, 1.0, green)

    woody = np.where(land, np.clip(woody, 0, 1), 0).astype(np.float32)
    bare = np.where(land, np.clip(bare, 0, 1), 0).astype(np.float32)
    green = np.where(land, np.clip(green, 0, 1), 0).astype(np.float32)

    # ------------------------------------------------ biome classification
    fr = V.compose(woody, bare, green, t_warm, t_cold)
    tree, shrub, herb, bare_e = fr["tree"], fr["shrub"], fr["herb"], fr["bare"]
    trop = t_cold >= 15
    biome = np.zeros(shape, np.uint8)

    def setb(mask, k):
        biome[mask & (biome == 0) & land] = k

    setb((ice == 1) | (ice == 2), 1)
    setb(special == 1, 20)
    setb(special == 2, 21)
    for code, b in ((7, 29), (8, 30), (9, 31), (11, 33), (13, 34), (14, 35)):
        setb(special == code, b)
    for code, b in ((3, 25), (4, 26), (5, 27), (6, 28)):
        setb((special == code) & ~((ice == 1) | (ice == 2)), b)
    setb(wet == 9, 22)
    setb(wet == 10, 18)
    setb(np.isin(wet, [3, 7, 8, 11]), 19)
    setb(t_warm < 1.5, 2)
    setb((tree < 0.15) & (t_warm < 10) & ((elev > 1500) | (np.abs(lat6) < 45)), 4)
    setb((tree < 0.15) & (t_warm < 10), 3)
    setb((riparian > 0.4) & (bare > 0.3), 23)
    setb((bare_e > 0.55) & (T >= 18), 12)
    setb(bare_e > 0.55, 11)
    setb((tree < 0.25) & trop & (mi > 0.35), 14)
    setb((tree < 0.25) & trop, 13)
    setb((tree < 0.25) & summer_dry, 9)
    setb((tree < 0.25) & (bare_e > 0.3), 13)
    setb((tree < 0.12), 10)
    setb((tree < 0.4) & ~trop & ~summer_dry, 24)
    setb(trop & (dry_m >= 5) & (tree < 0.55), 14)
    setb(trop & (dry_m >= 3.5), 15)
    setb(trop & (t_warm < 21), 17)
    setb(trop | (t_cold > 12), 16)
    setb(summer_dry & (t_cold > -3), 9)
    setb(~trop & (t_cold > 4) & (T > 15) & (MI > 1.0), 36)            # subtropical humid forest
    setb((tree < 0.45) & (MI > 0.8) & (t_warm < 20) & np.isin(soil, [9, 13]), 37)   # woodland & heath
    needle = V.needle_share(t_warm, t_cold)
    setb((needle > 0.55) & (t_cold < -8), 5)
    setb((MI > 1.8) & (t_warm < 20) & (t_cold > -3), 8)
    setb(needle > 0.55, 6)
    setb(land, 7)
    biome[special == 8] = 30
    biome[special == 10] = 32
    biome[special == 12] = 38
    log("biomes classified")

    # bare-ground colour: soil colours blended across class borders, with some
    # light/dark and warm/cool variety (desert pavements, sand sheets, red beds)
    soil_rgb = V.SOIL_RGB[soil].astype(np.float32)
    soil_rgb[soil == 0] = (190, 176, 150)
    for c in range(3):
        soil_rgb[..., c] = np.stack([ndi.gaussian_filter(soil_rgb[f, :, :, c], 2.0) for f in range(6)])
    v1 = noise.fbm(pts, 30.0, 4, 2.0, 0.55, 911.0, perm, False).reshape(shape)
    v2 = noise.fbm(pts, 18.0, 3, 2.0, 0.5, 917.0, perm, False).reshape(shape)
    soil_rgb *= (1 + 0.16 * v1)[..., None]
    soil_rgb += (np.array([14, 4, -10.0]) * v2[..., None]).astype(np.float32)
    soil_rgb[special == 7] = (238, 234, 224)                      # gypsum: white sand
    soil_rgb[special == 11] = soil_rgb[special == 11] * 0.35 + np.array([40, 38, 40.0]) * 0.65   # black basalt
    soil_rgb = np.clip(soil_rgb, 0, 255).astype(np.uint8)
    del v1, v2
    # ------------------------------------------------ save
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "woody.npy", woody.astype(np.float16))
    np.save(OUT / "bare.npy", bare.astype(np.float16))
    np.save(OUT / "green.npy", green.astype(np.float16))
    np.save(OUT / "riparian.npy", riparian.astype(np.float16))
    np.save(OUT / "t_warm.npy", t_warm.astype(np.float16))
    np.save(OUT / "t_cold.npy", t_cold.astype(np.float16))
    np.save(OUT / "dry_months.npy", dry_m.astype(np.uint8))
    np.save(OUT / "soil.npy", soil)
    np.save(OUT / "soil_rgb.npy", soil_rgb)
    np.save(OUT / "special.npy", special)
    np.save(OUT / "biome.npy", biome)
    np.save(OUT / "tree_cover.npy", np.round(tree * 255).astype(np.uint8))
    np.savez_compressed(OUT / "green_month.npz", g=green_m)
    landA = float(A6[land].sum())
    bc = np.bincount(biome[land], weights=A6[land], minlength=len(BIOMES)) / landA
    sc = np.bincount(soil[land], weights=A6[land], minlength=len(SOILS)) / landA
    st = {
        "stage": "s07_biomes",
        "biome_land_fraction": {BIOMES[i]: round(float(bc[i]), 4) for i in range(1, len(BIOMES)) if bc[i] > 0},
        "soil_land_fraction": {SOILS[i]: round(float(sc[i]), 4) for i in range(1, len(SOILS)) if sc[i] > 0},
        "mean_tree_cover_land": round(float((tree * A6)[land].sum() / landA), 3),
        "special_km2": {SPECIALS[k]: round(float(A6[special == k].sum())) for k in SPECIALS},
        "canopy_deck_km2": round(deck_km2),
        "coral_tower_km2": round(coral_km2),
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "features.json").write_text(json.dumps(feats))
    (OUT / "stats.json").write_text(json.dumps(st, indent=2))
    log("saved")
    return st


def place_part_b(special, land, elev, T, P, MI, A6, lat6, lon6, landform, wet, prov, t_warm, ice, pts, perm, R, n, log):
    """Natural biomes of biomes-and-geography.md Part B that are not ordinary Earth
    biomes, placed where their conditions occur.  Writes codes into `special`
    (where still 0) and returns point features for places too small to map.

    Plant lineages: where a lineage with another light-harvesting pigment won out,
    which needs isolation -- remote islands, each lineage on the most remote island
    of its climate.  Boundaries are the coasts, as sharp as the doc asks."""
    km_cell = R * np.pi / 2 / n
    feats = []
    lab, k = sphere.cube_label(land)
    sz = np.bincount(lab.ravel(), weights=A6.ravel(), minlength=k + 1); sz[0] = 0
    big = land & (sz[lab] >= 1e6)
    d_big = sphere.cube_edt(big, pad=64) * km_cell
    ids = np.flatnonzero((sz > 8e3) & (sz < 4e5))
    dmin = np.asarray(ndi.minimum(d_big, lab, ids)); Tm = np.asarray(ndi.mean(T, lab, ids))
    icef = np.asarray(ndi.mean(((ice == 1) | (ice == 2)).astype(np.float32), lab, ids))
    used = set()

    def pick(tlo, thi, amin, amax, code, name):
        ok = [(dm, i) for i, dm, tm, fi in zip(ids, dmin, Tm, icef)
              if tlo <= tm <= thi and amin <= sz[i] <= amax and fi < 0.2 and i not in used]
        if not ok:
            log(f"  no island for {name}"); return
        dm, i = max(ok)
        used.add(i)
        m = (lab == i) & (special == 0)
        special[m] = code
        j = np.flatnonzero(m.ravel())[len(np.flatnonzero(m.ravel())) // 2]
        log(f"  {name}: island {sz[i]/1e3:.0f}k km2, {dm:.0f} km from the continents, at "
            f"{lon6.ravel()[j]:.1f}, {lat6.ravel()[j]:.1f}")
    pick(20, 30, 3e4, 1.5e5, 4, "violetleaf")
    pick(9, 17, 3e4, 2.5e5, 3, "duskleaf")
    pick(17, 24, 2e4, 1.5e5, 5, "goldleaf")
    pick(2, 10, 1e4, 1.2e5, 6, "rustleaf")

    # gypsum dune seas: dune fields downwind (any side, ~250 km) of evaporite basins
    evap = (wet == 9)
    lt = np.load(S6 / "lake_type.npy"); evap |= (lt == 5) | (lt == 10)
    d_ev = sphere.cube_edt(evap, pad=48) * km_cell
    gyp = land & (landform == 1) & (d_ev < 80)
    glab, gk = sphere.cube_label(gyp)
    if gk:
        gs = np.bincount(glab.ravel(), weights=A6.ravel(), minlength=gk + 1); gs[0] = 0
        keep = np.argsort(gs)[::-1][:2]; keep = keep[gs[keep] > 2e3]
        special[np.isin(glab, keep) & (special == 0)] = 7
    # ice-blade fields (penitentes): high, dry, sunny snow and ice in low latitudes
    blade = land & (np.abs(lat6) < 38) & (elev > 4200) & (P < 700) & (((ice == 1) | (ice == 2)) | (t_warm < 1.0))
    special[blade & (special == 0)] = 8
    # stone forests: thick limestone (karst) under heavy, warm rain
    patch = noise.fbm(pts, 40.0, 3, 2.0, 0.5, 2468.0, perm, False).reshape(special.shape)
    sf = land & (landform == 2) & (P > 2000) & (T > 17) & (patch > 0.25)
    slab, sk = sphere.cube_label(sf)
    if sk:
        ss = np.bincount(slab.ravel(), weights=A6.ravel(), minlength=sk + 1); ss[0] = 0
        keep = np.argsort(ss)[::-1][:5]; keep = keep[ss[keep] > 300]
        special[np.isin(slab, keep) & (special == 0)] = 9
    # lily seas: warm, shallow, sheltered fresh lakes (floodplain lakes and lagoons-
    # turned-fresh are too salty; take floodplain / tectonic lakes of modest size)
    lid = np.load(S6 / "lake_id.npy")
    warm_fresh = (lid > 0) & np.isin(lt, [4, 7]) & (T > 22)
    if warm_fresh.any():
        ls = np.bincount(lid[warm_fresh].ravel(), weights=A6[warm_fresh].ravel())
        cand = np.flatnonzero((ls > 150) & (ls < 6000))
        if len(cand):
            rng = np.random.default_rng(77)
            pickl = rng.choice(cand, size=min(5, len(cand)), replace=False)
            special[np.isin(lid, pickl) & warm_fresh & (special == 0)] = 10
    # basalt cliff & lava-river country: young volcanic ground (hotspot volcanics and
    # rifts) with real relief
    rel = ndi.maximum_filter(elev, size=(1, 5, 5)) - ndi.minimum_filter(elev, size=(1, 5, 5))
    bas = land & np.isin(prov, [10]) & (rel > 400)
    special[bas & (special == 0)] = 11
    # cold-current coasts: kelp forests offshore, fog deserts where the shore is dry
    clim = np.load(S5 / "climate.npz")
    sst = climate.to_cube(clim["sst_anom"], n, lat6, lon6)
    d_coast_sea = sphere.cube_edt(~land, pad=16) * km_cell                 # land: distance to sea
    d_coast_land = sphere.cube_edt(land, pad=16) * km_cell                 # sea: distance to land
    kelp = ~land & (d_coast_land < 25) & (elev > -80) & (sst < -0.8) & (T > 3) & (T < 18)
    special[kelp & (special == 0)] = 12
    fog = land & (d_coast_sea < 120) & (MI < 0.15) & (sst < -0.8)
    special[fog & (special == 0)] = 13
    # singing stone country: soft-rock badlands and dune margins in windy deserts
    sing = land & (landform == 3) & (MI < 0.2)
    special[sing & (special == 0)] = 14
    del d_coast_sea, d_coast_land, rel, d_ev

    # point features
    xyz = pts.reshape(special.shape + (3,))
    def feat(kind, mask, top, score, label):
        idx = np.flatnonzero(mask.ravel())
        if not len(idx):
            return
        order = idx[np.argsort(score.ravel()[idx])[::-1]]
        chosen = []
        for i in order:
            p = xyz.reshape(-1, 3)[i]
            if all(np.dot(p, xyz.reshape(-1, 3)[c]) < np.cos(400 / R) for c in chosen):
                chosen.append(i)
            if len(chosen) >= top:
                break
        for i in chosen:
            feats.append({"kind": kind, "label": label, "lat": round(float(lat6.ravel()[i]), 3),
                          "lon": round(float(lon6.ravel()[i]), 3)})
    # mirrorflats: the largest salt pans
    pl = wet == 9
    plab, pk = sphere.cube_label(pl)
    if pk:
        ps = np.bincount(plab.ravel(), weights=A6.ravel(), minlength=pk + 1); ps[0] = 0
        feat("mirrorflat", pl, 2, ps[plab], "Mirrorflat")
    jitter = noise.fbm(pts, 50.0, 2, 2.0, 0.5, 4321.0, perm, False).reshape(special.shape)
    feat("terrace-pools", land & np.isin(prov, [4, 10]) & (elev > 300), 6, jitter, "Terrace-pool cascades")
    feat("skylight-cavern", land & (landform == 2) & (P > 900), 4, jitter, "Skylight cavern-land")
    feat("stone-forest", special == 9, 4, jitter, "Stone forest")
    feat("singing-stones", special == 14, 3, jitter, "Singing stone country")
    log(f"Part B biomes placed; {len(feats)} point features")
    return feats
