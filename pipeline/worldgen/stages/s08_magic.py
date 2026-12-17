"""Stage 8: substrate, mana and the magical places (PLAN.md P8; docs/lore/magical-biomes.md).

1. **Substrate density** S (0..1, fixed in time): dense under old, stable ground
   (shields, platforms, old orogens, old sea floor), thin under young broken ground
   (rifts, hotspots, arcs, young mountains, ridges), thinner still near active plate
   boundaries, with broad and fine variation; author edits from world/magic.yaml.
2. **Mana**: produced by living things (actual evapotranspiration x biomass), it
   moves over a potential surface -- smoothed height plus thinness of the substrate
   -- like a second hydrology.  Each cell keeps a share of what passes through it
   (more on dense ground, much more in enclosed hollows of the potential, the mana
   pools); the rest flows on and drains to the sea.  Mana density M is what is held;
   the flux F marks the mana flows.
3. **Tides** (two moons) on the coasts: range from shelf width, bay shape and
   resonance.  **Eclipses**: central paths of both moons simulated over 400 years
   (worldgen/eclipse.py); the most often repeated paths become Eclipse Tracks.
4. **Conditions** every place has: bloom-rich, fading, drained, torn, claimed.
5. **Magical places**, rare, placed by each catalogue entry's Cause / Where, plus
   the power-held places placed by design and the Part B tidal biomes.  Each is a
   code in the shared `special` field (veg colours in export/veg.py and
   viewer/src/detail/veg.ts) and a labelled feature.
6. **Feedbacks**: local overrides of Stage 7 vegetation (the Standing Storm's rain,
   bloom and drain) and an elevation delta for the Wandering Massif.

History-driven places (battlefields, godfalls, workings, industry) wait for the
geopolitics phase.
"""
from __future__ import annotations

import heapq
import json
import time

import numpy as np
from scipy import ndimage as ndi

from .. import climate, erosion, noise, sphere
from ..planet import BUILD, ROOT, load_planet

S2 = BUILD / "stages" / "s02"
S4 = BUILD / "stages" / "s04"
S5 = BUILD / "stages" / "s05"
S6 = BUILD / "stages" / "s06"
S7 = BUILD / "stages" / "s07"
OUT = BUILD / "stages" / "s08"

# special codes 20.. (continue Stage 7's SPECIALS)
MAGIC = {
    20: "Giant-Growth Basin", 21: "Unrotting Forest", 22: "Climbing Waters", 23: "Witness Meadow",
    24: "Stillwater Lake", 25: "Hurried Valley", 26: "Living Stone", 27: "Mixing Fen", 28: "Fade Country",
    29: "Mana Sink", 30: "Hollowed Upland", 31: "Battery Wood", 32: "Fish-Rain Coast", 33: "Night-Pool",
    34: "Blackleaf Scorch", 35: "Mana-Tide Flats", 36: "Drowned Tide-Forest", 37: "Mega-Tidal Flat",
    38: "Standing Storm", 39: "Heaped Sea", 40: "Wandering Massif", 41: "Turning Wood", 42: "Fever Marsh",
    43: "Lake of Wrong Tides", 44: "Halted Season (autumn)", 45: "Halted Season (late winter)",
    46: "Sky-Meadow Isles", 47: "Folded Pass", 48: "Bright Spring",
}
MAGIC_COLORS = {
    20: (20, 150, 80), 21: (90, 80, 40), 22: (60, 140, 230), 23: (190, 200, 190), 24: (170, 220, 250),
    25: (170, 210, 40), 26: (230, 210, 170), 27: (60, 160, 150), 28: (220, 200, 160), 29: (40, 40, 40),
    30: (140, 130, 110), 31: (210, 130, 40), 32: (90, 170, 200), 33: (110, 20, 50), 34: (20, 20, 24),
    35: (220, 90, 170), 36: (30, 110, 80), 37: (170, 150, 110), 38: (230, 230, 240), 39: (40, 90, 200),
    40: (120, 100, 90), 41: (30, 90, 100), 42: (160, 170, 40), 43: (90, 120, 160), 44: (220, 110, 30),
    45: (240, 250, 255), 46: (120, 220, 120), 47: (200, 120, 255), 48: (250, 240, 120),
}
CONDITIONS = ["ordinary", "Bloom-rich", "Fading", "Drained", "Torn", "Claimed"]
CONDITION_COLORS = [(0, 0, 0), (40, 200, 90), (220, 170, 60), (120, 120, 130), (220, 50, 60), (150, 60, 220)]

# substrate density by geologic province (s01 PROVINCES)
PROV_S = {0: None, 1: 0.08, 2: 0.15, 3: 0.50, 4: 0.20, 5: 0.30, 6: 0.55, 7: 0.10, 8: 0.90, 9: 0.68,
          10: 0.14, 11: 0.74}


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


@__import__("numba").njit(cache=True)
def _mana_route(stack, rec, prod, keep):
    """Upstream to downstream: each cell keeps `keep` of what reaches it (its own
    production plus inflow) and passes the rest to its receiver."""
    N = rec.shape[0]
    flux = prod.copy()
    held = np.zeros(N, np.float32)
    for t in range(N - 1, -1, -1):
        c = stack[t]
        h = flux[c] * keep[c]
        held[c] = h
        r = rec[c]
        if r != c:
            flux[r] += flux[c] - h
    return held, flux


@__import__("numba").njit(cache=True)
def _grow(seed, suit, allowed, area, target, pad, n):
    """Best-first region growing: from the seed, keep adding the most suitable
    neighbouring allowed cell until the region reaches `target` km2.  The outline
    follows the contours of `suit`, like a biome boundary."""
    N = suit.shape[0]
    inq = np.zeros(N, np.bool_)
    out = np.empty(1_000_000, np.int64)
    k = 0
    tot = 0.0
    heap = [(-suit[seed], seed)]
    inq[seed] = True
    while len(heap) > 0 and tot < target and k < out.shape[0]:
        s_, c = heapq.heappop(heap)
        out[k] = c; k += 1
        tot += area[c]
        for j in range(8):
            q = erosion._nb(pad, c, j, n)
            if not inq[q] and allowed[q]:
                inq[q] = True
                heapq.heappush(heap, (-suit[q], q))
    return out[:k]


def run(n: int = 2048) -> dict:
    t0 = time.time()
    planet = load_planet()
    R = planet.radius_km
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    perm = noise.make_perm(planet.seed + 8)
    rng = np.random.default_rng(planet.seed + 808)

    elev = np.load(S6 / "elevation.npy").astype(np.float32)
    shape = elev.shape
    n = shape[1]
    km_cell = R * np.pi / 2 / n
    ocean = np.load(S6 / "ocean.npy")
    land = ~ocean
    lat6, lon6 = sphere.cube_latlon(n)
    pts = sphere.cube_xyz(n).astype(np.float32).reshape(-1, 3)
    xyz = pts.reshape(shape + (3,))
    A6 = np.broadcast_to(sphere.cube_cell_area(n, R)[None], shape)
    prov = np.load(S2 / "province.npy")
    bnd = np.load(S2 / "boundary.npy")
    age = np.load(S2 / "seafloor_age.npy")
    T = np.load(S5 / "temperature.npy")
    P = np.load(S5 / "precip.npy")
    ice = np.load(S5 / "ice.npy")
    iced = (ice == 1) | (ice == 2)
    pet = np.load(S6 / "pet.npy")
    aet = np.load(S6 / "aet.npy")
    MI = np.where(land, P / np.maximum(pet, 50.0), 3.0)
    wet = np.load(S6 / "wetland.npy")
    lid = np.load(S6 / "lake_id.npy")
    lake_level = np.load(S6 / "lake_level.npy")
    dis = np.load(S6 / "discharge_m3s.npy")
    landform = np.load(S4 / "landform.npy")
    W7 = np.load(S7 / "woody.npy").astype(np.float32)
    B7 = np.load(S7 / "bare.npy").astype(np.float32)
    G7 = np.load(S7 / "green.npy").astype(np.float32)
    tree = np.load(S7 / "tree_cover.npy").astype(np.float32) / 255
    special = np.load(S7 / "special.npy").copy()
    biome = np.load(S7 / "biome.npy")
    t_warm = np.load(S7 / "t_warm.npy").astype(np.float32)
    dry_m = np.load(S7 / "dry_months.npy")
    soil_rgb = np.load(S7 / "soil_rgb.npy").copy()
    log("loaded")

    # ------------------------------------------------------------ 1. substrate
    base = np.zeros(shape, np.float32)
    for k, v in PROV_S.items():
        if v is not None:
            base[prov == k] = v
    ab = prov == 0
    base[ab] = 0.22 + 0.4 * np.clip(age[ab] / 160.0, 0, 1)            # old sea floor is denser
    # warp the province map before blurring so the old crust blocks lose their
    # straight edges
    wx = noise.fbm(pts, 22.0, 4, 2.0, 0.55, 811.0, perm, False).reshape(shape)
    wy = noise.fbm(pts, 22.0, 4, 2.0, 0.55, 812.0, perm, False).reshape(shape)
    for f in range(6):
        ii, jj = np.mgrid[0:n, 0:n].astype(np.float32)
        base[f] = ndi.map_coordinates(base[f], [ii + 40 * wx[f], jj + 40 * wy[f]], order=1, mode="nearest")
    del wx, wy
    S = sphere.cube_blur(base, 10.0)                                    # ~60 km transitions
    active = (bnd == 1) | (bnd == 3)                                    # convergent, transform
    d_act = sphere.cube_edt(active, pad=64) * km_cell
    d_bnd = sphere.cube_edt(bnd > 0, pad=64) * km_cell
    S *= 1 - 0.45 * np.exp(-d_act / 180.0) - 0.25 * np.exp(-d_bnd / 90.0)
    broad = noise.fbm(pts, 5.0, 4, 2.0, 0.5, 801.0, perm, False).reshape(shape)
    fine = noise.fbm(pts, 40.0, 4, 2.1, 0.5, 803.0, perm, False).reshape(shape)
    S = S + 0.10 * broad + 0.07 * fine
    S = apply_edits(S, xyz, R, log)
    S = np.clip(S, 0.0, 1.0).astype(np.float32)
    del base, broad
    log(f"substrate: land mean {float((S * A6)[land].sum() / A6[land].sum()):.2f}")

    # ------------------------------------------------------------ 2. mana (half resolution)
    h = 2
    m_ = n // h
    down = lambda f: f.reshape(6, m_, h, m_, h).mean(axis=(2, 4))
    elev_s = sphere.cube_blur(np.maximum(elev, 0), 12.0)
    phi_c = down(elev_s / 1000.0 + 1.6 * (1 - S))                       # km-equivalent potential
    land_c = down(land.astype(np.float32)) > 0.5
    pad = erosion.padded_index(m_)
    phi = phi_c.reshape(-1).astype(np.float64)
    sea_c = ~land_c.reshape(-1)
    filled = erosion.priority_flood(phi, sea_c, pad, m_, 1e-6)
    pool_c = np.where(sea_c, 0, filled - phi).reshape(6, m_, m_).astype(np.float32)
    rec, _ = erosion.receivers(filled, sea_c, pad, m_)
    stack = erosion.stack_order(rec)
    prod_c = down(np.where(land, aet / 1000.0 * (0.35 + 0.65 * tree), 0)) * down(A6)   # per cell
    S_c = down(S)
    keep_c = 0.01 + 0.07 * S_c ** 2 + 0.6 * smooth(pool_c, 0.0, 0.12)
    held, flux = _mana_route(stack, rec, prod_c.reshape(-1).astype(np.float32),
                             np.clip(keep_c, 0, 0.95).reshape(-1).astype(np.float32))
    A_c = down(A6)
    dens_c = held.reshape(6, m_, m_) / A_c
    up = lambda f: np.repeat(np.repeat(f, h, 1), h, 2)
    dens = sphere.cube_blur(up(dens_c), 2.5)
    flux6 = up(flux.reshape(6, m_, m_))
    pool = sphere.cube_blur(up(pool_c), 1.5)
    del phi, filled, rec, stack, held, flux, pad
    # normalise: log, then 0..1 by land percentiles (density is relative)
    ld = sphere.cube_blur(np.log10(np.maximum(dens, 1e-9)), 6.0)
    p16, p50, p84 = np.percentile(ld[land & ~iced], [16, 50, 84])
    M = (1 / (1 + np.exp(-(ld - p50) / (0.45 * (p84 - p16))))).astype(np.float32)
    M[ocean] *= 0.5
    del ld, dens
    log(f"mana: pools {float(A6[land & (pool > 0.02)].sum()/1e6):.2f} M km2")

    # ------------------------------------------------------------ 3. tides
    tide = tide_range(elev, ocean, xyz, km_cell, perm, pts)
    log(f"tides: coastal range p50 {np.percentile(tide[tide > 0], 50):.1f} m, p99 "
        f"{np.percentile(tide[tide > 0], 99):.1f} m")
    from .. import eclipse as E
    cnt, tracks = E.simulate(R, planet.axial_tilt_deg, years=400)
    ecl = climate.to_cube(cnt / 4.0, n, lat6, lon6)                    # central eclipses per century
    belts = eclipse_belts(cnt, tracks, R)
    belt6 = climate.to_cube(ndi.gaussian_filter(belts.astype(np.float32), 1.0), n, lat6, lon6) > 0.35
    log(f"eclipses: {len(tracks)} central in 400 yr; belts {float(A6[belt6 & land].sum()/1e6):.2f} M km2 of land")

    # ------------------------------------------------------------ 4/5. places
    ctx = dict(n=n, R=R, km_cell=km_cell, xyz=xyz, pts=pts, A6=A6, lat6=lat6, lon6=lon6, perm=perm, rng=rng,
               land=land, ocean=ocean, elev=elev, S=S, M=M, pool=pool, flux=flux6, T=T, P=P, MI=MI,
               iced=iced, prov=prov, wet=wet, lid=lid, lake_level=lake_level, dis=dis, landform=landform,
               tree=tree, biome=biome, t_warm=t_warm, dry_m=dry_m, tide=tide, ecl=ecl, belt=belt6,
               d_act=d_act, special=special, log=log)
    P8 = Places(ctx)
    P8.place_all()
    mg = P8.code
    special = np.where(mg > 0, mg, special)
    log(f"placed {len(P8.feats)} magical places")

    # ------------------------------------------------------------ conditions
    cond = np.zeros(shape, np.uint8)
    li = land & ~iced
    lp = np.percentile(M[li], [7, 90])
    cond[li & (M >= lp[1]) & (S > 0.4)] = 1
    cond[li & (M <= lp[0])] = 3
    cond[(P8.fading > 0.5) & land] = 2
    cond[land & (S < 0.16) & (d_act < 160)] = 4
    cond[P8.claimed & ~ocean] = 5
    M = np.where(P8.drain < 1, M * P8.drain, M)
    cond[(P8.drain < 0.5) & land & (cond != 5)] = 3

    # ------------------------------------------------------------ feedbacks on vegetation
    W, B, G = W7.copy(), B7.copy(), G7.copy()
    bloom = cond == 1
    G = np.where(bloom, np.minimum(1, G + 0.08), G)
    W = np.where(bloom, np.minimum(1, W * 1.08), W)
    G = np.where(cond == 3, G * 0.85, G)
    rain = P8.rain                                                       # Standing Storm's bands
    W = np.maximum(W, smooth(rain, 0, 1) * 0.95); G = np.maximum(G, smooth(rain, 0, 1)); B = B * (1 - rain)
    for code, (w, b, g) in VEG_RULES.items():
        m = special == code
        if not m.any():
            continue
        if w is not None: W = np.where(m, w(W), W)
        if b is not None: B = np.where(m, b(B), B)
        if g is not None: G = np.where(m, g(G), G)
    for code, rgb in SOIL_OVERRIDES.items():
        m = special == code
        soil_rgb[m] = (soil_rgb[m] * 0.25 + np.array(rgb) * 0.75).astype(np.uint8)
    W = np.where(land, np.clip(W, 0, 1), 0); B = np.where(land, np.clip(B, 0, 1), 0)
    G = np.where(land, np.clip(G, 0, 1), 0)

    # ------------------------------------------------------------ save
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "substrate.npy", (S * 255).round().astype(np.uint8))
    np.save(OUT / "mana.npy", (M * 255).round().astype(np.uint8))
    fl = np.log10(np.maximum(flux6, 1e-6))
    np.save(OUT / "mana_flux.npy", fl.astype(np.float16))
    np.save(OUT / "conditions.npy", cond)
    np.save(OUT / "magic.npy", mg)
    np.save(OUT / "tide_range.npy", tide.astype(np.float16))
    np.save(OUT / "eclipse.npy", ecl.astype(np.float16))
    np.save(OUT / "eclipse_belt.npy", belt6)
    np.save(OUT / "woody.npy", W.astype(np.float16))
    np.save(OUT / "bare.npy", B.astype(np.float16))
    np.save(OUT / "green.npy", G.astype(np.float16))
    np.save(OUT / "special.npy", special)
    np.save(OUT / "soil_rgb.npy", soil_rgb)
    np.save(OUT / "elev_delta.npy", P8.delev.astype(np.float32))
    for f in P8.feats:
        f["color"] = "#%02x%02x%02x" % MAGIC_COLORS.get(f["code"], (255, 255, 255))
    (OUT / "features.json").write_text(json.dumps(P8.feats))
    (OUT / "powers.json").write_text(json.dumps(P8.powers))
    # volcano catalogue (cones, calderas, shields, rift fields)
    from .. import volcanoes as VC
    vols, vfields = VC.build(BUILD / "stages", R, np.random.default_rng(planet.seed + 818), log)
    (OUT / "volcanoes.json").write_text(json.dumps({"volcanoes": vols, "fields": vfields}))
    landA = float(A6[land].sum())
    st = {
        "stage": "s08_magic",
        "substrate_land_mean": round(float((S * A6)[land].sum() / landA), 3),
        "condition_land_fraction": {CONDITIONS[i]: round(float(A6[land & (cond == i)].sum() / landA), 4)
                                    for i in range(len(CONDITIONS))},
        "places": {MAGIC[k]: {"count": int(sum(1 for f in P8.feats if f.get("code") == k)),
                              "km2": round(float(A6[mg == k].sum()))} for k in MAGIC},
        "eclipse_central_per_century_p50_p99": [round(float(np.percentile(ecl, 50)), 2),
                                               round(float(np.percentile(ecl, 99)), 2)],
        "eclipse_belt_land_km2": round(float(A6[belt6 & land].sum())),
        "tide_range_m_p50_p99_max": [round(float(np.percentile(tide[tide > 0], q)), 1) for q in (50, 99)]
                                    + [round(float(tide.max()), 1)],
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "stats.json").write_text(json.dumps(st, indent=2))
    log("saved")
    return st


# vegetation overrides per magic code: (W, B, G) functions (None = unchanged)
mx = lambda v: (lambda x: np.maximum(x, v))
sc = lambda v: (lambda x: x * v)
VEG_RULES = {
    20: (mx(0.9), lambda x: x * 0, lambda x: x * 0 + 1),
    21: (mx(0.85), sc(0.3), None),
    22: (mx(0.7), sc(0.5), mx(0.9)),
    23: (sc(0.25), sc(0.5), mx(0.65)),
    25: (mx(0.6), sc(0.3), lambda x: x * 0 + 1),
    26: (sc(0.6), mx(0.45), None),
    27: (sc(0.6), sc(0.2), lambda x: x * 0 + 1),
    28: (sc(0.25), mx(0.55), sc(0.6)),
    29: (sc(0.4), mx(0.3), sc(0.5)),
    30: (sc(0.75), None, sc(0.85)),
    31: (mx(0.88), sc(0.3), None),
    33: (mx(0.5), sc(0.5), mx(0.6)),
    34: (mx(0.35), sc(0.4), mx(0.6)),
    35: (sc(0.3), sc(0.2), lambda x: x * 0 + 1),
    36: (mx(0.95), lambda x: x * 0, mx(0.9)),
    40: (sc(0.3), mx(0.6), None),
    41: (mx(0.97), sc(0.1), mx(0.9)),
    42: (sc(0.7), sc(0.2), lambda x: x * 0 + 1),
    43: (sc(0.1), mx(0.9), None),
    44: (mx(0.7), sc(0.5), None),
    46: (sc(0.3), sc(0.5), mx(0.85)),
    48: (mx(0.7), lambda x: x * 0, lambda x: x * 0 + 1),
}
SOIL_OVERRIDES = {26: (226, 214, 192), 28: (214, 206, 188), 29: (200, 198, 190), 34: (66, 62, 60),
                  40: (128, 124, 118), 43: (112, 106, 94)}


def apply_edits(S, xyz, R, log):
    """Author edits: world/magic.yaml `substrate:` list of {lat, lon, radius_km, delta}."""
    p = ROOT / "world" / "magic.yaml"
    if not p.exists():
        return S
    import yaml
    doc = yaml.safe_load(p.read_text()) or {}
    for e in doc.get("substrate", []) or []:
        c = sphere.latlon_to_xyz(np.array(e["lat"]), np.array(e["lon"])).reshape(3)
        d = np.arccos(np.clip(xyz @ c, -1, 1)) * R
        S = S + float(e["delta"]) * np.exp(-(d / float(e["radius_km"])) ** 2)
        log(f"  substrate edit at {e['lat']}, {e['lon']}: {e['delta']:+}")
    return S


def tide_range(elev, ocean, xyz, km_cell, perm, pts):
    """Spring tidal range (m) on sea cells within ~60 km of land, 0 elsewhere.
    Forcing (tide ~ mass / distance^3, x planet radius): Moon A (Luna's mass at
    527,600 km: 0.39 of Luna's pull on Earth) + Moon B (0.4 Luna at 268,300 km:
    1.17) + the star (0.46), on a planet 1.2x Earth's radius: spring forcing
    ~1.55x Earth's.  Open coasts get
    ~1-2 m; broad shelves and funnel-shaped bays amplify it (resonance varies
    along the coast)."""
    land = ~ocean
    d_land = sphere.cube_edt(land, pad=16) * km_cell                 # sea: distance to land
    deep = ocean & (elev < -200)
    d_deep = sphere.cube_edt(deep, pad=48) * km_cell                 # distance to the shelf edge
    bay = sphere.cube_blur(land.astype(np.float32), 18.0)           # land share within ~100 km
    res = noise.fbm(pts, 9.0, 3, 2.0, 0.5, 451.0, perm, False).reshape(elev.shape)
    F = 1.55
    rng_ = F * 0.6 * np.minimum(1 + d_deep / 220.0, 2.6) * (1 + 2.4 * smooth(bay, 0.4, 0.8) ** 1.5) * np.exp(0.4 * res)
    rng_ = np.clip(rng_, 0.3, 22.0)
    return np.where(ocean & (d_land < 60), rng_, 0).astype(np.float32)


def eclipse_belts(cnt, tracks, R, n_belts=7):
    """The central paths re-hit most often by later eclipses: mean count along
    each path, best few as belts (cells along them that are also hot)."""
    H, Wd = cnt.shape
    res = 180.0 / H
    hot = ndi.gaussian_filter(cnt, 1.0)
    thr = np.percentile(hot, 88)
    scores = []
    for i, (mi, tc, lat, lon) in enumerate(tracks):
        r = np.clip(((90 - lat) / res).astype(int), 0, H - 1); c = ((lon + 180) / res).astype(int) % Wd
        if len(r) < 20:
            continue
        scores.append((float(np.mean(hot[r, c] > thr)) * np.sqrt(len(r)), i))
    scores.sort(reverse=True)
    belts = np.zeros(cnt.shape, bool)
    used = []
    for s, i in scores:
        mi, tc, lat, lon = tracks[i]
        # avoid near-duplicates of the same series
        key = (round(float(np.median(lat)) / 6), round(float(np.median(lon)) / 12))
        if key in used:
            continue
        used.append(key)
        r = np.clip(((90 - lat) / res).astype(int), 0, H - 1); c = ((lon + 180) / res).astype(int) % Wd
        line = np.zeros(cnt.shape, bool)
        line[r, c] = True
        line = ndi.binary_dilation(line, iterations=3)
        belts |= line & (hot > np.percentile(hot, 45))
        if len(used) >= n_belts:
            break
    return belts


class Places:
    """Rule-based placement of the magical places."""

    def __init__(self, c):
        self.c = c
        shape = c["elev"].shape
        self.code = np.zeros(shape, np.uint8)
        self.claimed = np.zeros(shape, bool)
        self.fading = np.zeros(shape, np.float32)
        self.drain = np.ones(shape, np.float32)
        self.rain = np.zeros(shape, np.float32)
        self.delev = np.zeros(shape, np.float32)
        self.feats = []
        self.powers = {}
        self.nz = noise.fbm(c["pts"], 60.0, 3, 2.0, 0.5, 8123.0, c["perm"], False).reshape(shape)
        # region outlines: lobes at a few hundred km, ragged edges at tens of km
        self.nzA = noise.fbm(c["pts"], 24.0, 2, 2.0, 0.5, 8141.0, c["perm"], False).reshape(shape)
        self.nzB = noise.fbm(c["pts"], 110.0, 3, 2.1, 0.55, 8147.0, c["perm"], False).reshape(shape)
        self.nzC = noise.fbm(c["pts"], 380.0, 3, 2.1, 0.55, 8153.0, c["perm"], False).reshape(shape)
        self.nzA /= self.nzA.std(); self.nzB /= self.nzB.std(); self.nzC /= self.nzC.std()
        self.pad = erosion.padded_index(c["n"])
        self.areaf = np.ascontiguousarray(c["A6"]).reshape(-1).astype(np.float64)
        self.jit = noise.fbm(c["pts"], 23.0, 2, 2.0, 0.5, 8321.0, c["perm"], False).reshape(shape)
        self.chosen = []                                    # (xyz, km) of all places so far
        e = c["elev"]
        self.relief = ndi.maximum_filter(e, size=(1, 5, 5)) - ndi.minimum_filter(e, size=(1, 5, 5))
        self.e_bg = sphere.cube_blur(e, 12.0)
        self.d_coast = sphere.cube_edt(c["ocean"], pad=64) * c["km_cell"]     # land: km to sea

    # -- helpers
    def dist(self, p):
        return np.arccos(np.clip(self.c["xyz"] @ p, -1, 1)) * self.c["R"]

    def sites(self, score, mask, k, sep_km, avoid_km=120.0):
        sc = np.where(mask, score + 0.25 * self.jit * np.nanstd(score[mask]) if mask.any() else score, -np.inf)
        idx = np.flatnonzero(mask.ravel())
        if not len(idx):
            return []
        top = idx[np.argsort(sc.ravel()[idx])[::-1][:40000]]
        P = self.c["pts"]
        out = []
        for i in top:
            p = P[i]
            if any(np.dot(p, q) > np.cos(sep_km / self.c["R"]) for q, _ in out):
                continue
            if any(np.dot(p, q) > np.cos((avoid_km + r) / self.c["R"]) for q, r in self.chosen):
                continue
            out.append((p, int(i)))
            if len(out) >= k:
                break
        return out

    def region(self, p, i, r_km, cand, code, name, claim=False, sea=False, label=None, extra=None, suit=None):
        """Grow the place from its seed over the ground that suits it (suit: the
        place's own rule as a field, higher = better) to ~pi r^2 (+-40 %)."""
        c = self.c
        d = self.dist(p)
        win = d < 4.0 * r_km
        allowed = win & cand & (self.code == 0)
        if not sea:
            allowed &= c["land"]
        if not allowed.reshape(-1)[i]:
            j = np.flatnonzero((allowed & (d < r_km)).reshape(-1))
            if not len(j):
                return None
            i = int(j[np.argmin(d.reshape(-1)[j])])
        # suitability: the rule field standardised in the window, plus noise at the
        # place's scale (lobes, embayments, ragged edges), a weak pull to the seed
        if suit is None:
            sz = np.zeros(d.shape, np.float32)
        else:
            sv = suit[win]
            sz = (suit - sv.mean()) / (sv.std() + 1e-6)
        big = np.clip((r_km - 15.0) / 60.0, 0, 1)
        f = (sz + (0.5 + 0.5 * big) * (big * self.nzA + (1 - big) * self.nzB) + 0.45 * self.nzC
             - 0.6 * d / r_km)
        f = np.where(allowed, f, -1e9).astype(np.float64).reshape(-1)
        target = np.pi * r_km ** 2 * float(c["rng"].uniform(0.6, 1.4))
        cells = _grow(i, f, allowed.reshape(-1), self.areaf, target, self.pad, c["n"])
        m = np.zeros(d.shape, bool)
        m.reshape(-1)[cells] = True
        # fill pinholes and shave single-cell spurs: a clean but irregular outline
        m = sphere.cube_filter(m, lambda x: ndi.binary_opening(ndi.binary_closing(x, iterations=2)), 4) & allowed
        m.reshape(-1)[i] = True
        if m.sum() == 0:
            return None
        self.code[m] = code
        if claim:
            self.claimed |= m
        self.chosen.append((p, r_km * 1.3))
        A = float(c["A6"][m].sum())
        ff = {"kind": "magic", "code": code, "label": label or name,
              "lat": round(float(c["lat6"].ravel()[i]), 3), "lon": round(float(c["lon6"].ravel()[i]), 3),
              "km2": round(A)}
        if extra:
            ff.update(extra)
        self.feats.append(ff)
        return m

    def point(self, p, i, code, name, r_km=0.0, extra=None):
        if r_km > 0:
            d = self.dist(p)
            m = (d < r_km) & self.c["land"] & (self.code == 0)
            self.code[m] = code
        self.chosen.append((p, max(r_km, 20)))
        f = {"kind": "magic", "code": code, "label": name, "lat": round(float(self.c["lat6"].ravel()[i]), 3),
             "lon": round(float(self.c["lon6"].ravel()[i]), 3)}
        if extra:
            f.update(extra)
        self.feats.append(f)

    def log(self, name, got):
        self.c["log"](f"  {name}: {got}")

    # -- the catalogue
    def place_all(self):
        c = self.c
        L, S, M, T, P, MI, e = c["land"], c["S"], c["M"], c["T"], c["P"], c["MI"], c["elev"]
        free = L & ~c["iced"] & np.isin(c["special"], [0, 1, 3, 4, 5, 6]) & (c["lid"] < 0)
        mp = lambda q: np.percentile(M[L], q)
        valley = e < self.e_bg - 50
        vdep = (self.e_bg - e).astype(np.float32)          # >0 valley floors, <0 ridges
        wetf = (c["wet"] > 0).astype(np.float32)
        rr = lambda a, b: float(c["rng"].uniform(a, b))

        # --- powers placed by design (first: they need room)
        self.standing_storm()
        self.heaped_sea()
        self.wandering_massif(free)

        # 1. Mana abundance and dense substrate
        gg = free & (c["pool"] > 0.03) & (T > 16) & (S > 0.5) & (M > mp(70))
        for p, i in self.sites(M + S, gg, 6, 1200):
            self.region(p, i, rr(90, 170), free & (T > 12), 20, "Giant-Growth Basin",
                        suit=30 * c["pool"] + 2 * M + 0.002 * vdep)
        self.log("giant-growth basins", sum(f["code"] == 20 for f in self.feats))
        hv = free & (self.relief > 250) & (M > mp(60)) & (c["flux"] > np.percentile(c["flux"][L], 90))
        near_gg = sphere.cube_edt(self.code == 20, pad=48) * c["km_cell"]
        for p, i in self.sites(-near_gg.astype(np.float32), hv & (near_gg < 200) & (near_gg > 10), 8, 200, 30):
            self.region(p, i, rr(18, 35), free, 25, "Hurried Valley", suit=vdep + 300 * M)
        unr = free & (c["tree"] > 0.55) & (T > -4) & (T < 12) & (S > 0.68) & (self.d_coast > 250)
        for p, i in self.sites(S + c["tree"], unr, 6, 1200):
            self.region(p, i, rr(60, 130), free & (c["tree"] > 0.3), 21, "Unrotting Forest", suit=2 * c["tree"] + S)
        mass = free & (e - self.e_bg > 800) & (S > 0.5) & (P > 800) & np.isin(c["prov"], [6, 8, 9, 11])
        for p, i in self.sites(e - self.e_bg, mass, 5, 1500):
            self.region(p, i, rr(20, 35), free, 22, "Climbing Waters", suit=-vdep,
                        extra={"note": "springs climb the massif to summit lakes"})
        wm = free & np.isin(c["biome"], [4, 10, 24]) & (S > 0.62)
        for p, i in self.sites(S, wm, 7, 1200):
            self.region(p, i, rr(40, 90), free, 23, "Witness Meadow",
                        suit=2.0 * np.isin(c["biome"], [4, 10, 24, 3]) + S - c["tree"])
        self.stillwater()
        ls = free & ((c["landform"] == 2) | ((c["prov"] == 9) & (self.relief > 200) & (MI < 0.7))) & (S > 0.62)
        for p, i in self.sites(S, ls, 5, 1200):
            self.region(p, i, rr(20, 45), free, 26, "Living Stone", suit=S + 1.5 * (c["landform"] == 2) + 0.001 * self.relief)
        mf = L & ~c["iced"] & (c["wet"] > 0) & (c["wet"] != 9) & (T > 16) & (S > 0.6)
        for p, i in self.sites(S + M, mf, 5, 1200):
            self.region(p, i, rr(25, 55), (c["wet"] > 0) | free, 27, "Mixing Fen", suit=3 * wetf + 0.003 * vdep)
        bs = free & (S > 0.68) & (M > mp(93)) & valley
        for p, i in self.sites(M, bs, 26, 400, 40):
            self.point(p, i, 48, "Bright Spring", r_km=6.0)
        self.log("bright springs", sum(f["code"] == 48 for f in self.feats))

        # 2. Thin and drained ground
        fd = free & (S < 0.17) & np.isin(c["prov"], [4, 5, 7, 10])
        for p, i in self.sites(-S, fd, 6, 1200):
            self.region(p, i, rr(80, 170), free, 28, "Fade Country", suit=-S)
        snk = free & (e < 600) & (e < self.e_bg)
        for p, i in self.sites(self.nz, snk, 6, 2000):
            r = rr(15, 30)
            m = self.region(p, i, r, free, 29, "Mana Sink", suit=vdep)
            if m is not None:
                d = self.dist(p)
                self.drain = np.minimum(self.drain, np.clip((d - r) / (3.5 * r), 0, 1))
        hu = free & (e > 800) & (c["d_act"] < 250) & (S > 0.4) & (M < mp(45))
        for p, i in self.sites(S - M, hu, 5, 1500):
            m = self.region(p, i, rr(50, 100), free, 30, "Hollowed Upland", suit=e / 500.0)
            if m is not None:
                self.fading[sphere.cube_blur(m.astype(np.float32), 6) > 0.05] = 1

        # 3. the rest of section 1/4/8 and the new scorched land
        bw = free & (c["tree"] > 0.5) & (c["dry_m"] >= 2) & (c["dry_m"] <= 6) & (M > mp(65))
        for p, i in self.sites(M + 0.15 * c["ecl"] + 0.02 * c["tide"].max(), bw, 6, 1200):
            self.region(p, i, rr(40, 80), free & (c["tree"] > 0.25), 31, "Battery Wood", suit=2 * c["tree"] + M)
        trench = sphere.cube_edt(c["prov"] == 2, pad=64) * c["km_cell"]
        fr = free & (MI < 0.35) & (e > 700) & (trench < 450)
        for p, i in self.sites(e / 1000 - trench / 300, fr, 3, 2000):
            self.region(p, i, rr(50, 100), free, 32, "Fish-Rain Coast", suit=e / 400.0 - MI,
                        extra={"note": "sea water and fish fall from a clear sky"})
        npm = free & (ndi.maximum_filter(e, size=(1, 9, 9)) - e > 1500)
        for p, i in self.sites(ndi.maximum_filter(e, size=(1, 9, 9)) - e, npm, 4, 2000):
            self.region(p, i, rr(12, 22), free, 33, "Night-Pool", suit=vdep)
        scor = free & (T > 15) & (c["dry_m"] >= 4) & (c["dry_m"] <= 7) & (S > 0.5) & (MI > 0.3) & (MI < 0.9)
        for p, i in self.sites(S + 0.1 * self.nz, scor, 2, 3000):
            self.region(p, i, rr(90, 150), free & (T > 10), 34, "Blackleaf Scorch",
                        suit=S - np.abs(MI - 0.6) + 0.15 * c["dry_m"],
                        extra={"note": "a standing fire-pattern; black, char-proof foliage"})
        sky = free & (e > 2200) & ((c["pool"] > 0.01) | (e < self.e_bg)) & (M > mp(55))
        for p, i in self.sites(M, sky, 3, 2000):
            self.region(p, i, rr(18, 30), free & (e > 1200), 46, "Sky-Meadow Isles", suit=vdep)
        # folded passes: saddles in remote high ranges (points)
        fp = free & (self.e_bg > 2300) & (e > 1800) & (e < ndi.maximum_filter(e, size=(1, 15, 15)) - 1200)
        for p, i in self.sites(self.e_bg - 0.3 * e, fp, 6, 1800, 60):
            self.point(p, i, 47, "Folded Pass")

        # 4. powers holding land
        tw = free & (c["tree"] > 0.75) & (S > 0.55) & (T > 2) & (T < 18)
        for p, i in self.sites(c["tree"] + S, tw, 3, 2000):
            self.region(p, i, rr(35, 60), free & (c["tree"] > 0.35), 41, "Turning Wood", claim=True, suit=3 * c["tree"])
        fm = L & ~c["iced"] & np.isin(c["wet"], [2, 3, 7, 11]) & (T > 22)
        for p, i in self.sites(T + self.nz, fm, 3, 2000):
            self.region(p, i, rr(35, 70), (c["wet"] > 0) | free, 42, "Fever Marsh", claim=True, suit=3 * wetf + 0.003 * vdep)
        self.wrong_tides()
        hs = free & (e > 800) & (e < 2400) & valley & (self.relief > 500) & (T > 3) & (T < 13) & (c["tree"] > 0.4)
        for k, (p, i) in enumerate(self.sites(self.relief.astype(np.float32), hs, 2, 2000)):
            code = 44 if k == 0 else 45
            self.region(p, i, rr(12, 22), free, code, MAGIC[code], claim=True, suit=vdep)

        # 5. tides
        self.tidal_places()
        self.c["log"]("  done; " + ", ".join(f"{MAGIC.get(k, k)} {v}" for k, v in sorted(
            {k: sum(f["code"] == k for f in self.feats) for k in set(f["code"] for f in self.feats)}.items())))

    # -- individual places
    def stillwater(self):
        c = self.c
        lid, lv = c["lid"], c["lake_level"]
        ok = (lid >= 0) & np.isfinite(lv) & (lv > 900) & (c["S"] > 0.5)
        if not ok.any():
            return
        A = np.bincount(lid[ok], weights=c["A6"][ok])
        Sm = np.bincount(lid[ok], weights=(c["S"] * c["A6"])[ok]) / np.maximum(A, 1)
        cand = np.flatnonzero((A > 10) & (A < 5000))
        cand = cand[np.argsort(Sm[cand])[::-1]][:8]
        for k in cand:
            m = (lid == k) & (self.code == 0)
            self.code[m] = 24
            i = int(np.flatnonzero(m.ravel())[m.sum() // 2])
            self.chosen.append((c["pts"][i], 20))
            self.feats.append({"kind": "magic", "code": 24, "label": "Stillwater Lake",
                               "lat": round(float(c["lat6"].ravel()[i]), 3),
                               "lon": round(float(c["lon6"].ravel()[i]), 3), "km2": round(float(A[k]))})

    def wrong_tides(self):
        c = self.c
        lid = c["lid"]
        L = lid >= 0
        A = np.bincount(lid[L], weights=c["A6"][L])
        d_sea = self.d_coast
        dm = np.asarray(ndi.minimum(d_sea, lid, np.arange(len(A))))
        cand = np.flatnonzero((A > 1500) & (dm < 250) & (dm > 5))
        if not len(cand):
            return
        k = cand[np.argmax(A[cand])]
        lake = lid == k
        ring = ndi.binary_dilation(lake, np.ones((1, 3, 3))) & ~lake & c["land"] & (self.code == 0)
        self.code[lake] = 43; self.code[ring] = 43
        self.claimed |= lake | ring
        i = int(np.flatnonzero(lake.ravel())[lake.sum() // 2])
        self.chosen.append((c["pts"][i], 60))
        self.feats.append({"kind": "magic", "code": 43, "label": "Lake of Wrong Tides",
                           "lat": round(float(c["lat6"].ravel()[i]), 3), "lon": round(float(c["lon6"].ravel()[i]), 3),
                           "km2": round(float(A[k]))})

    def standing_storm(self):
        """A permanent storm over a small island in warm ocean; its bands rain on the coasts."""
        c = self.c
        lab, k = sphere.cube_label(c["land"])
        sz = np.bincount(lab.ravel(), weights=c["A6"].ravel(), minlength=k + 1)
        d_big = sphere.cube_edt(c["land"] & (sz[lab] > 2e5), pad=64) * c["km_cell"]
        cand = c["land"] & (sz[lab] > 30) & (sz[lab] < 3000) & (np.abs(c["lat6"]) > 9) & (np.abs(c["lat6"]) < 22) \
            & (c["T"] > 24) & (d_big > 250) & (d_big < 700)
        s = self.sites(-np.abs(d_big - 450), cand, 1, 1)
        if not s:
            return
        p, i = s[0]
        d = self.dist(p)
        rad = 260.0
        sea = c["ocean"] & (d < rad) & (self.code == 0)
        self.code[sea] = 38
        isl = (lab == lab.ravel()[i])
        self.claimed |= isl | sea
        self.rain = np.maximum(self.rain, np.clip(1.6 - d / 300.0, 0, 1) * c["land"])
        la, lo = float(c["lat6"].ravel()[i]), float(c["lon6"].ravel()[i])
        self.powers["storm"] = {"lat": round(la, 3), "lon": round(lo, 3), "r_km": rad, "eye_km": 22,
                                "south": la < 0}
        self.chosen.append((p, rad))
        self.feats.append({"kind": "magic", "code": 38, "label": "Standing Storm", "lat": round(la, 3),
                           "lon": round(lo, 3), "km2": round(float(c["A6"][sea].sum()))})
        self.c["log"](f"  standing storm at {lo:.1f}, {la:.1f}")

    def heaped_sea(self):
        c = self.c
        d_land = sphere.cube_edt(c["land"], pad=64) * c["km_cell"]
        cand = c["ocean"] & (d_land > 900) & (np.abs(c["lat6"]) > 15) & (np.abs(c["lat6"]) < 50)
        for p, i in self.sites(self.nz, cand, 2, 5000):
            m = self.region(p, i, 160.0, c["ocean"], 39, "Heaped Sea", claim=True, sea=True)

    def wandering_massif(self, free):
        """A moving mountain on an open plain: the massif, a trench ploughed ahead of
        it and rubble ridges strewn along its track behind."""
        c = self.c
        e = c["elev"]
        quiet = free & (self.relief < 250) & (e > 150) & (e < 1200) & (c["dis"] < 30) & (self.d_coast > 300)
        q = sphere.cube_blur(quiet.astype(np.float32), 20) > 0.9
        s = self.sites(self.nz, q & quiet, 1, 1)
        if not s:
            return
        p, i = s[0]
        # local frame
        east = np.cross([0, 0, 1.0], p); east /= np.linalg.norm(east); north = np.cross(p, east)
        ang = float(c["rng"].uniform(0, 2 * np.pi))
        fwd = np.cos(ang) * east + np.sin(ang) * north
        side = np.cross(p, fwd)
        X = c["xyz"]
        near = (X @ p) > np.cos(500 / c["R"])
        u = (X @ fwd) * c["R"]; v = (X @ side) * c["R"]                     # km along / across track
        rr_ = np.sqrt(u ** 2 + v ** 2)
        ridged = noise.fbm(c["pts"], 900.0, 4, 2.1, 0.5, 977.0, c["perm"], True).reshape(e.shape)
        mtn = 3400 * np.exp(-(rr_ / 18.0) ** 2) * (0.75 + 0.5 * ridged)
        trench = -320 * np.exp(-(v / 5.0) ** 2) * smooth(u, 12, 20) * smooth(u, 70, 40)
        trail = (u < -15) & (u > -320)
        wav = np.abs(np.sin(u * 0.55 + 3 * self.nz))
        rubble = trail * np.exp(-(v / (14 + 0.04 * np.abs(u))) ** 2) * (60 + 160 * wav) * (0.6 + 0.4 * ridged) \
            * smooth(-u, 15, 30) * smooth(u, -320, -200)
        d = np.where(near, mtn + trench + rubble, 0).astype(np.float32)
        self.delev += d
        m = near & (d > 40) & c["land"]
        self.code[m & (self.code == 0)] = 40
        self.claimed |= m
        self.chosen.append((p, 300))
        la, lo = float(c["lat6"].ravel()[i]), float(c["lon6"].ravel()[i])
        self.powers["massif"] = {"lat": round(la, 3), "lon": round(lo, 3), "heading_deg": round(np.degrees(ang), 1)}
        self.feats.append({"kind": "magic", "code": 40, "label": "Wandering Massif", "lat": round(la, 3),
                           "lon": round(lo, 3), "km2": round(float(c["A6"][m].sum()))})
        self.c["log"](f"  wandering massif at {lo:.1f}, {la:.1f}")

    def tidal_places(self):
        c = self.c
        tide, L, e = c["tide"], c["land"], c["elev"]
        big = tide > 11.0
        # mega-tidal flats: shallow sea along the biggest-tide coasts (the largest few)
        flat = c["ocean"] & big & (e > -30) & (sphere.cube_edt(L, pad=8) * c["km_cell"] < 9)
        lab, k = sphere.cube_label(flat)
        if k:
            sz = np.bincount(lab.ravel(), weights=c["A6"].ravel(), minlength=k + 1); sz[0] = 0
            for j in np.argsort(sz)[::-1][:8]:
                if sz[j] < 300:
                    break
                self.code[(lab == j) & (self.code == 0)] = 37
                i = int(np.flatnonzero((lab == j).ravel())[0])
                self.feats.append({"kind": "magic", "code": 37, "label": "Mega-Tidal Flat",
                                   "lat": round(float(c["lat6"].ravel()[i]), 3),
                                   "lon": round(float(c["lon6"].ravel()[i]), 3), "km2": round(float(sz[j]))})
        # spread the coastal range onto the land behind it
        tl = sphere.cube_filter(tide, lambda m: ndi.maximum_filter(m, 5), 4)
        low = L & (e < 30) & (self.d_coast < 25) & ~c["iced"] & (c["lid"] < 0)
        mt = low & (tl > 6) & (c["M"] > np.percentile(c["M"][L], 45))
        for p, i in self.sites(tl + 5 * c["M"], mt, 4, 1500, 60):
            self.region(p, i, float(c["rng"].uniform(40, 80)), L & (e < 60) & (self.d_coast < 40), 35, "Mana-Tide Flats",
                        suit=tl - e / 10.0)
        dt = low & (tl > 7) & (c["T"] > 22) & (c["tree"] > 0.4)
        for p, i in self.sites(tl, dt, 4, 1200, 60):
            self.region(p, i, float(c["rng"].uniform(30, 55)), L & (e < 40) & (self.d_coast < 30), 36, "Drowned Tide-Forest",
                        suit=tl - e / 8.0 + 2 * c["tree"])
