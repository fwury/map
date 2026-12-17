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
   (worldgen/eclipse.py), as a frequency map.
4. **Conditions** every place has: bloom-rich, fading, drained, torn, claimed.
5. **The catalogue** (worldgen/places.py): one of each magical place and unusual
   landscape, placed by its Cause / Where and grown over ground that suits it.
   Rendered ones are a code in the shared `special` field (veg colours in
   export/veg.py and viewer/src/detail/veg.ts); the rest are map points only.
   Every one is a feature in features.json.
6b. **Volcanoes** (worldgen/volcanoes.py): the Stage 2 edifices, typed.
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

from ..places import CODES as MAGIC, Places          # noqa: E402  (catalogue)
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
    lake_type = np.load(S6 / "lake_type.npy")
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
    log(f"eclipses: {len(tracks)} central in 400 yr")

    # volcanoes first: the Steam Forest looks for them
    from .. import volcanoes as VC
    vols, vfields = VC.build(BUILD / "stages", R, np.random.default_rng(planet.seed + 818), log)
    vxyz = sphere.latlon_to_xyz(np.array([v["lat"] for v in vols]), np.array([v["lon"] for v in vols])) \
        if vols else None

    # ------------------------------------------------------------ 4/5. places
    ctx = dict(n=n, R=R, km_cell=km_cell, xyz=xyz, pts=pts, A6=A6, lat6=lat6, lon6=lon6, perm=perm, rng=rng,
               land=land, ocean=ocean, elev=elev, S=S, M=M, pool=pool, flux=flux6, T=T, P=P, MI=MI,
               iced=iced, prov=prov, wet=wet, lid=lid, lake_level=lake_level, dis=dis, landform=landform,
               tree=tree, biome=biome, t_warm=t_warm, dry_m=dry_m, tide=tide, ecl=ecl, lake_type=lake_type,
               d_act=d_act, special=special, log=log)
    P8 = Places(ctx)
    P8.place_all(vxyz)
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
    rain = P8.rain                                   # the Standing Storm's bands and the Weather-Scar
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
    np.save(OUT / "woody.npy", W.astype(np.float16))
    np.save(OUT / "bare.npy", B.astype(np.float16))
    np.save(OUT / "green.npy", G.astype(np.float16))
    np.save(OUT / "special.npy", special)
    np.save(OUT / "soil_rgb.npy", soil_rgb)
    np.save(OUT / "elev_delta.npy", P8.delev.astype(np.float32))
    # Stage 7 landscapes that stay (one region each) join the catalogue's features
    P8.stage7_features(special)
    (OUT / "features.json").write_text(json.dumps(P8.feats))
    (OUT / "powers.json").write_text(json.dumps(P8.powers))
    (OUT / "volcanoes.json").write_text(json.dumps({"volcanoes": vols, "fields": vfields}))
    landA = float(A6[land].sum())
    st = {
        "stage": "s08_magic",
        "substrate_land_mean": round(float((S * A6)[land].sum() / landA), 3),
        "condition_land_fraction": {CONDITIONS[i]: round(float(A6[land & (cond == i)].sum() / landA), 4)
                                    for i in range(len(CONDITIONS))},
        "places": {f["name"]: f.get("km2", 0) for f in P8.feats},
        "points": sorted({f["name"] for f in P8.feats if not f["render"]}),
        "eclipse_central_per_century_p50_p99": [round(float(np.percentile(ecl, 50)), 2),
                                               round(float(np.percentile(ecl, 99)), 2)],
        "tide_range_m_p50_p99_max": [round(float(np.percentile(tide[tide > 0], q)), 1) for q in (50, 99)]
                                    + [round(float(tide.max()), 1)],
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "stats.json").write_text(json.dumps(st, indent=2))
    log("saved")
    return st


# vegetation overrides per code: (W, B, G) functions (None = unchanged)
mx = lambda v: (lambda x: np.maximum(x, v))
sc = lambda v: (lambda x: x * v)
to = lambda v: (lambda x: x * 0 + v)
VEG_RULES = {
    22: (mx(0.7), sc(0.5), mx(0.9)),            # Climbing Waters: lush massif
    28: (sc(0.25), mx(0.55), sc(0.6)),          # Fade Country
    30: (sc(0.4), mx(0.4), sc(0.4)),            # Hollowed Upland: grey, lifeless
    34: (mx(0.85), sc(0.3), mx(0.7)),           # Blackleaf Forest
    36: (mx(0.95), to(0), mx(0.9)),
    40: (sc(0.3), mx(0.6), None),
    46: (sc(0.3), sc(0.5), mx(0.85)), 50: (sc(0.3), sc(0.5), mx(0.85)), 51: (sc(0.3), sc(0.5), mx(0.85)),
    53: (to(0.06), mx(0.2), to(0.55)),          # Misplaced Land: tundra and bog
    54: (mx(0.85), to(0), to(1)),               # Loosened Ground: explosive growth
    55: (mx(0.75), to(0), to(1)),               # Weather-Scar: marsh and forest
    57: (to(0), to(1), to(0)),                  # Brought Sea: salt shore
    60: (mx(0.85), sc(0.4), mx(0.9)),
    61: (sc(0.25), mx(0.88), sc(0.5)),
    62: (sc(0.2), mx(0.9), sc(0.5)),
    63: (mx(0.97), to(0), to(1)),               # Thousand Falls: mist forest
    64: (mx(0.85), to(0), to(1)),
    65: (mx(0.55), sc(0.3), mx(0.9)),
    66: (mx(0.75), sc(0.5), None),
    67: (mx(0.88), to(0), to(1)),
    68: (sc(0.12), sc(0.4), None),
    69: (sc(0.3), mx(0.45), None),
    70: (sc(0.1), mx(0.92), sc(0.3)),
    72: (mx(0.88), sc(0.2), mx(0.9)),
    73: (sc(0.15), to(0), to(1)),
    74: (sc(0.12), to(0), to(1)),
    75: (to(0.62), sc(0.3), mx(0.9)),
}
SOIL_OVERRIDES = {28: (214, 206, 188), 30: (150, 146, 138), 40: (128, 124, 118), 53: (74, 66, 56),
                  54: (176, 120, 86), 57: (242, 240, 232), 61: (180, 92, 56), 62: (196, 140, 96),
                  69: (214, 210, 200), 70: (218, 172, 128)}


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


