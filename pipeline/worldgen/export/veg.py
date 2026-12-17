"""Vegetation composition and colours ("satellite v1" look).

Shared by the Stage 7 biome classification, the baked z0-4 imagery and (mirrored
line by line) the deep-zoom renderer viewer/src/detail/veg.ts: keep the two in sync.

Inputs per point: woody potential W, drought-bare B, herb greenness G, warmest and
coldest month temperatures (C, already lapse-corrected for the point's height),
soil class.  Outputs: tree / shrub / herb / bare fractions and a colour.  The look
is a stylised satellite image: real vegetation hues (all chlorophyll green, from
deep tropical evergreen to blue-black conifers, olive scrub and straw grass) but a
little lighter and cleaner than a photograph, so relief shading and rivers read.
"""
from __future__ import annotations

import numpy as np


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def needle_share(tw, tc):
    """Share of conifers in the tree layer: cool summers (boreal and subalpine
    belts, cold rainforest coasts) and hard continental winters; never in the
    frost-free tropics, where montane forests stay broadleaf."""
    cool = smooth(tw, 19.0, 12.5)
    cont = smooth(tc, -4.0, -16.0) * smooth(tw, 25.0, 18.0)
    return np.maximum(cool, cont) * smooth(tc, 11.0, 3.0)


def compose(W, B, G, tw, tc):
    """Ground-cover fractions (sum 1).  Cold limits from the warmest month:
    trees stop near tw 10 C (tree line), krummholz and dwarf shrubs straddle it,
    alpine meadow and tundra herbs thin out to bare fellfield near tw 1-4 C."""
    ft = smooth(tw, 7.5, 11.5)                        # trees possible
    fv = smooth(tw, 0.5, 5.0)                         # any vegetation
    veg = (1 - B) * fv
    tree = W * ft * veg
    krum = W * np.clip(smooth(tw, 5.0, 8.5) - ft, 0, 1) * veg * 0.8
    open_ = np.maximum(veg - tree, 0)
    sd = 0.12 + 0.55 * (1 - G) * (1 - 0.6 * W)       # dry country: scrub
    shrub = np.minimum(open_, krum + np.maximum(open_ - krum, 0) * sd)
    herb = open_ - shrub
    return {"tree": tree, "shrub": shrub, "herb": herb, "bare": 1 - veg, "ft": ft, "fv": fv}


# colours (sRGB)
C_DEC = np.array([78, 112, 54.0])        # temperate deciduous / mixed broadleaf
C_TROP = np.array([44, 88, 42.0])        # tropical evergreen broadleaf
C_DRYW = np.array([104, 108, 62.0])      # dry woodland (miombo, sclerophyll, thorn)
C_NEEDLE = np.array([46, 74, 54.0])      # conifers (blue-black green)
C_DECK = np.array([30, 86, 46.0])        # canopy-deck jungle: deep emerald, unbroken
S_HUM = np.array([92, 114, 66.0])        # humid scrub, heath, krummholz
S_DRY = np.array([132, 126, 90.0])       # dry scrub, maquis, thornbush
H_LUSH = np.array([124, 154, 80.0])      # green meadow and wet grassland
H_DRY = np.array([204, 186, 132.0])      # dry-season straw grass
H_TUN = np.array([150, 150, 112.0])      # tundra and alpine meadow (olive-brown)
H_PAR = np.array([182, 164, 104.0])      # páramo tussock (golden)
ROCK = np.array([152, 148, 142.0])       # fellfield, scree, bare mountain rock
SNOW = np.array([246, 248, 250.0])
SOIL_RGB = np.array([(140, 130, 118), (150, 142, 132), (208, 186, 148), (226, 198, 146), (178, 104, 66),
                     (88, 82, 80), (206, 182, 136), (70, 60, 50), (150, 124, 92), (186, 178, 160),
                     (140, 112, 84), (140, 128, 106), (128, 120, 104), (84, 70, 56), (228, 224, 212),
                     (178, 134, 100)], np.float64)


# keep in sync with viewer/src/detail/veg.ts LINEAGE
LINEAGE = {
    3: ((74, 26, 34), (104, 44, 48), (128, 92, 80), 0.45),      # duskleaf: red-black
    4: ((72, 46, 104), (98, 74, 124), (128, 106, 148), 0.6),    # violetleaf
    5: ((166, 136, 46), (172, 148, 70), (196, 172, 92), 0.6),   # goldleaf
    6: ((128, 62, 34), (148, 88, 56), (160, 112, 82), 0.5),     # rustleaf
    # Stage 8 magical places (s08_magic.MAGIC): canopy, shrub, herb colour, herb share
    20: ((22, 96, 52), (40, 110, 60), (70, 150, 70), 0.5),       # giant-growth basin: saturated emerald
    21: ((52, 64, 40), (80, 70, 46), (110, 92, 60), 0.6),        # unrotting forest: dark, litter-brown
    23: ((110, 130, 110), (150, 160, 140), (176, 190, 170), 0.8),  # witness meadow: silvery
    25: ((110, 160, 40), (140, 170, 50), (170, 196, 60), 0.7),   # hurried valley: vivid yellow-green
    27: ((60, 104, 100), (120, 70, 112), (120, 130, 90), 0.6),   # mixing fen (mosaic in the deep zoom)
    28: ((120, 124, 96), (150, 146, 120), (196, 190, 164), 0.6),  # fade country: pale, dusty
    29: ((150, 156, 130), (170, 170, 150), (200, 200, 180), 0.7),  # mana sink: bleached
    30: ((92, 98, 74), (120, 116, 96), (160, 160, 120), 0.4),    # hollowed upland: dead giants
    31: ((150, 96, 44), (150, 110, 60), (150, 150, 80), 0.3),    # battery wood: amber-copper crowns
    33: ((70, 20, 30), (96, 52, 56), (176, 162, 158), 0.7),      # night-pool: dark red and pale
    34: ((24, 22, 26), (38, 34, 38), (54, 48, 50), 0.85),        # blackleaf scorch: black foliage
    35: ((60, 110, 70), (150, 70, 120), (196, 100, 150), 0.7),   # mana-tide flats: magenta blooms
    36: ((30, 80, 56), (40, 90, 60), (90, 120, 80), 0.3),        # drowned tide-forest
    41: ((34, 70, 74), (50, 80, 80), (80, 110, 90), 0.3),        # turning wood: blue-green
    42: ((110, 120, 50), (130, 140, 60), (150, 160, 70), 0.6),   # fever marsh: sickly yellow-green
    44: ((196, 96, 34), (180, 110, 50), (190, 150, 70), 0.4),    # halted season (autumn)
    46: ((60, 110, 60), (90, 130, 70), (110, 170, 80), 0.7),     # sky-meadow isles
    48: ((90, 170, 70), (130, 190, 80), (170, 220, 90), 0.8),    # bright spring: luminous green
}
DUSK = {33: 0.55}                                                # permanent dusk: darken
ALWAYS_SNOW = 45                                                 # halted season (late winter)


def lerp(a, b, t):
    t = np.asarray(t)[..., None]
    return a * (1 - t) + b * t


def colours(G, tw, tc, soil_c, special, fr):
    """soil_c: bare-ground colour (..., 3), the smoothed Stage 7 field."""
    trop = smooth(tc, 10.0, 18.0)
    N = needle_share(tw, tc)
    cc = lerp(C_DEC, C_TROP, trop)
    cc = lerp(cc, C_DRYW, (1 - G) * 0.65)
    cc = lerp(cc, C_NEEDLE, N)
    cc = np.where((special == 1)[..., None], C_DECK, cc)
    sc = lerp(S_HUM, S_DRY, 1 - G)
    hc = lerp(H_DRY, H_LUSH, G)
    tun = smooth(tw, 13.0, 6.0)
    hc = lerp(hc, lerp(H_TUN, H_PAR, trop), tun * 0.85)
    sc = lerp(sc, H_TUN * 0.85, tun * 0.5)
    cold_bare = 1 - fr["fv"]
    rock = np.where((np.asarray(special) == 11)[..., None], np.array([52, 52, 52.0]), ROCK)
    bc = lerp(soil_c, rock, np.clip(cold_bare / np.maximum(fr["bare"], 1e-3), 0, 1))
    special = np.asarray(special)
    for code, (c0, s0, h0, hk) in LINEAGE.items():           # plant lineages with other pigments
        m = (special == code)[..., None]
        if m.any():
            cc = np.where(m, np.array(c0, float) * (0.85 + 0.15 * G)[..., None], cc)
            sc = np.where(m, np.array(s0, float), sc)
            hc = np.where(m, hc + (np.array(h0, float) - hc) * hk, hc)
    bc = np.where((special == 13)[..., None], bc + (np.array([176, 176, 168.0]) - bc) * 0.35, bc)
    return cc, sc, hc, bc


def land_colour(W, B, G, tw, tc, soil_c, special, riparian=None):
    """Mean colour of a ground area (the baked overview)."""
    if riparian is not None:
        W = np.maximum(W, 0.8 * riparian); G = np.maximum(G, riparian); B = B * (1 - riparian)
    fr = compose(W, B, G, tw, tc)
    cc, sc, hc, bc = colours(G, tw, tc, soil_c, special, fr)
    col = (cc * fr["tree"][..., None] + sc * fr["shrub"][..., None] + hc * fr["herb"][..., None]
           + bc * fr["bare"][..., None])
    special = np.asarray(special)
    for code, k in DUSK.items():
        col = np.where((special == code)[..., None], col * k, col)
    snow = np.maximum(smooth(tw, 2.0, -2.0), 0.85 * (special == ALWAYS_SNOW))
    return lerp(col, SNOW, snow)


def encode_tiles(W, B, G, tw, tc, special, soil_c):
    """Three RGB uint8 images for the deep-zoom renderer: (W, B, G),
    (tw code, tc code, special) with temperatures as (T + 60) * 2, and the
    bare-ground colour."""
    a = np.stack([np.round(np.clip(W, 0, 1) * 255), np.round(np.clip(B, 0, 1) * 255),
                  np.round(np.clip(G, 0, 1) * 255)], -1).astype(np.uint8)
    b = np.stack([np.clip(np.round((tw + 60) * 2), 0, 255), np.clip(np.round((tc + 60) * 2), 0, 255),
                  np.clip(special, 0, 255)], -1).astype(np.uint8)
    return a, b, np.clip(np.round(soil_c), 0, 255).astype(np.uint8)
