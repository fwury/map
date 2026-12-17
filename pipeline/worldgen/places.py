"""Stage 8 catalogue: the magical places and the unusual landscapes, one of each.

Every place is placed by its own Cause / Where rule (docs/lore/magical-biomes.md,
docs/lore/landscapes.md) and grows outward over ground that suits it, so its edges
follow natural boundaries: coasts, biome edges, contours, rivers or ridges.

Two kinds of entries:

* **rendered** places get a code in the shared `special` field; the overview
  tiles (export/veg.py) and the deep-zoom renderer (viewer/src/detail/veg.ts) draw
  them;
* **point** places are map POIs and encyclopedia entries only: the land itself
  looks ordinary.

Each entry is also a feature in s08/features.json (name, group, anchor, area).
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

from . import erosion, noise, sphere

# rendered codes (Stage 7 codes 1..14 stay: 1 canopy deck, 2 coral towers, 4
# violetleaf, 7 gypsum dunes, 8 ice blades, 9 stone forest, 10 lily sea, 11 basalt,
# 14 singing stones)
CODES = {
    1: "Canopy-Deck Jungle", 2: "Coral-Tower Archipelago", 4: "Violetleaf Meadows", 7: "Gypsum Dune Sea",
    8: "Ice-Blade Field", 9: "Stone Forest", 10: "Lily Sea", 11: "Basalt Cliff Country", 14: "Singing Stone Country",
    22: "Climbing Waters", 28: "Fade Country", 30: "Hollowed Upland", 34: "Duskleaf Forest",
    36: "Drowned Tide-Forest", 37: "Mega-Tidal Flat", 38: "Standing Storm", 39: "Heaped Sea", 40: "Wandering Massif",
    46: "Sky-Meadow Isles", 50: "Sky-Meadow Isles", 51: "Sky-Meadow Isles",
    52: "Remnant Reef", 53: "Misplaced Land", 54: "Loosened Ground", 55: "Weather-Scar",
    56: "Brought Sea", 57: "Brought Sea",
    60: "Cloud-Pillar Country", 61: "Arch Country", 62: "Striped Hills", 63: "Thousand Falls Escarpment",
    64: "Lantern Fen", 65: "Crowned Plain", 66: "Rime Forest", 67: "Steam Forest", 68: "Banded Grassland",
    69: "Crystal Steppe", 70: "Hoodoo Valley", 71: "Hundred Stacks Coast", 72: "Cenote Plain",
    73: "Mirror Terraces", 74: "Polder Country", 75: "Grown Orchard Range",
}
GROUP = {**{k: "landscape" for k in (1, 2, 4, 34, 7, 8, 9, 10, 11, 14, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72)},
         **{k: "human" for k in (73, 74, 75)}}
# everything else is "magic"

SEA_CODES = (2, 10, 37, 38, 39, 52, 71)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Places:
    def __init__(self, c):
        from .stages.s08_magic import _grow
        self._grow = _grow
        self.c = c
        shape = c["elev"].shape
        self.shape = shape
        self.code = np.zeros(shape, np.uint8)
        self.claimed = np.zeros(shape, bool)
        self.fading = np.zeros(shape, np.float32)
        self.drain = np.ones(shape, np.float32)
        self.rain = np.zeros(shape, np.float32)
        self.delev = np.zeros(shape, np.float32)
        self.feats = []
        self.powers = {}
        P = c["pts"]
        self.nz = noise.fbm(P, 60.0, 3, 2.0, 0.5, 8123.0, c["perm"], False).reshape(shape)
        self.nzA = noise.fbm(P, 24.0, 2, 2.0, 0.5, 8141.0, c["perm"], False).reshape(shape)
        self.nzB = noise.fbm(P, 110.0, 3, 2.1, 0.55, 8147.0, c["perm"], False).reshape(shape)
        self.nzC = noise.fbm(P, 380.0, 3, 2.1, 0.55, 8153.0, c["perm"], False).reshape(shape)
        self.nzA /= self.nzA.std(); self.nzB /= self.nzB.std(); self.nzC /= self.nzC.std()
        self.pad = erosion.padded_index(c["n"])
        self.areaf = np.ascontiguousarray(c["A6"]).reshape(-1).astype(np.float64)
        self.jit = noise.fbm(P, 23.0, 2, 2.0, 0.5, 8321.0, c["perm"], False).reshape(shape)
        self.chosen = []                                    # (xyz, km) of all places so far
        e = c["elev"]
        self.relief = ndi.maximum_filter(e, size=(1, 5, 5)) - ndi.minimum_filter(e, size=(1, 5, 5))
        self.e_bg = sphere.cube_blur(e, 12.0)
        self.d_coast = sphere.cube_edt(c["ocean"], pad=64) * c["km_cell"]     # land: km to sea
        self.d_land = sphere.cube_edt(c["land"], pad=64) * c["km_cell"]       # sea: km to land
        lab, k = sphere.cube_label(c["land"])
        self.isl_lab = lab
        self.isl_sz = np.bincount(lab.ravel(), weights=c["A6"].ravel(), minlength=k + 1)
        self.isl_sz[0] = 0
        self.special7 = c["special"]

    # ------------------------------------------------------------ helpers
    def dist(self, p):
        return np.arccos(np.clip(self.c["xyz"] @ p, -1, 1)) * self.c["R"]

    def free(self):
        c = self.c
        return c["land"] & ~c["iced"] & (self.code == 0) & (self.special7 == 0) & (c["lid"] < 0)

    def sites(self, score, mask, k, sep_km, avoid_km=150.0):
        if not mask.any():
            return []
        sd = float(np.nanstd(score[mask])) or 1.0
        sc = np.where(mask, score + 0.25 * self.jit * sd, -np.inf)
        idx = np.flatnonzero(mask.ravel())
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

    def _feature(self, name, code, i, m=None, extra=None, group=None):
        c = self.c
        f = {"name": name, "code": int(code), "group": group or GROUP.get(code, "magic"), "render": m is not None,
             "lat": round(float(c["lat6"].ravel()[i]), 3), "lon": round(float(c["lon6"].ravel()[i]), 3)}
        if m is not None:
            f["km2"] = round(float(c["A6"][m].sum()))
            # label anchor: the deepest interior point
            box = np.argwhere(m)
            fa = np.bincount(box[:, 0]).argmax()
            sub = m[fa]
            d = ndi.distance_transform_edt(np.pad(sub, 1))[1:-1, 1:-1]
            a, b = np.unravel_index(np.argmax(d), d.shape)
            f["lat"] = round(float(c["lat6"][fa, a, b]), 3)
            f["lon"] = round(float(c["lon6"][fa, a, b]), 3)
            la, lo = c["lat6"][m], c["lon6"][m]
            if lo.max() - lo.min() > 180:
                lo = np.where(lo < 0, lo + 360, lo)
            f["bbox"] = [round(float(lo.min()), 3), round(float(la.min()), 3),
                         round(float(lo.max()), 3), round(float(la.max()), 3)]
        if extra:
            f.update(extra)
        self.feats.append(f)
        return f

    def region(self, p, i, r_km, allowed, code, name, suit=None, sea=False, claim=False, extra=None,
               target=None, write=True, dry=False):
        """Grow from the seed over `allowed` ground, best-suited first, to ~pi r^2."""
        c = self.c
        d = self.dist(p)
        win = d < 4.0 * r_km
        allowed = win & allowed & (self.code == 0)
        if not sea:
            allowed &= c["land"]
        if not allowed.reshape(-1)[i]:
            j = np.flatnonzero((allowed & (d < r_km)).reshape(-1))
            if not len(j):
                return None
            i = int(j[np.argmin(d.reshape(-1)[j])])
        if suit is None:
            sz = np.zeros(d.shape, np.float32)
        else:
            sv = suit[win]
            sz = (suit - sv.mean()) / (sv.std() + 1e-6)
        big = np.clip((r_km - 15.0) / 60.0, 0, 1)
        f = (sz + (0.5 + 0.5 * big) * (big * self.nzA + (1 - big) * self.nzB) + 0.45 * self.nzC
             - 0.6 * d / r_km)
        f = np.where(allowed, f, -1e9).astype(np.float64).reshape(-1)
        tgt = target if target is not None else np.pi * r_km ** 2 * float(c["rng"].uniform(0.75, 1.25))
        cells = self._grow(i, f, allowed.reshape(-1), self.areaf, tgt, self.pad, c["n"])
        m = np.zeros(d.shape, bool)
        m.reshape(-1)[cells] = True
        m = sphere.cube_filter(m, lambda x: ndi.binary_opening(ndi.binary_closing(x, iterations=2)), 4) & allowed
        m.reshape(-1)[i] = True
        if dry:
            return m
        if write:
            self.code[m] = code
        if claim:
            self.claimed |= m
        self.chosen.append((p, r_km * 1.3))
        self._feature(name, code, i, m, extra)
        return m

    def one(self, name, code, score, mask, r_km, allowed, suit=None, sep=2000, **kw):
        s = self.sites(score, mask, 6, sep)
        if not s:
            self.c["log"](f"  {name}: no site")
            return None
        # the best-scoring site whose ground has room for the place
        want = 0.4 * (kw.get("target") or np.pi * r_km ** 2)
        best, ba = s[0], -1.0
        for p, i in s:
            st = self.c["rng"].bit_generator.state
            md = self.region(p, i, r_km, allowed, code, name, suit=suit, dry=True, **kw)
            self.c["rng"].bit_generator.state = st
            a = 0.0 if md is None else float(self.c["A6"][md].sum())
            if a > ba:
                best, ba = (p, i), a
            if a >= want:
                break
        m = self.region(best[0], best[1], r_km, allowed, code, name, suit=suit, **kw)
        if m is not None:
            self.c["log"](f"  {name}: {float(self.c['A6'][m].sum()) / 1e3:.0f}k km2 at "
                          f"{self.feats[-1]['lon']:.1f}, {self.feats[-1]['lat']:.1f}")
        return m

    def point(self, name, score, mask, k=1, sep=2500, avoid=150.0, extra=None):
        out = []
        for p, i in self.sites(score, mask, k, sep, avoid):
            self.chosen.append((p, 40.0))
            out.append(self._feature(name, 0, i, None, extra))
        self.c["log"](f"  {name}: {len(out)} point(s)" + ("" if out else " -- NO SITE"))
        return out

    def island(self, name, code, amin, amax, ok, score_fn):
        """Take a whole island: its coast is the boundary."""
        c = self.c
        lab, sz = self.isl_lab, self.isl_sz
        ids = np.flatnonzero((sz >= amin) & (sz <= amax))
        best, bi = -np.inf, -1
        for j in ids:
            m = lab == j
            if not ok(m):
                continue
            if self.code[m].any() or (self.special7[m] > 0).mean() > 0.2:
                continue
            i = int(np.flatnonzero(m.ravel())[m.sum() // 2])
            p = c["pts"][i]
            if any(np.dot(p, q) > np.cos((150 + r) / c["R"]) for q, r in self.chosen):
                continue
            s = score_fn(m)
            if s > best:
                best, bi = s, j
        if bi < 0:
            c["log"](f"  {name}: no island")
            return None
        m = (lab == bi) & ~c["iced"]
        self.code[m] = code
        i = int(np.flatnonzero(m.ravel())[m.sum() // 2])
        self.chosen.append((c["pts"][i], np.sqrt(sz[bi] / np.pi) * 1.3))
        self._feature(name, code, i, m)
        c["log"](f"  {name}: island {sz[bi] / 1e3:.0f}k km2 at {self.feats[-1]['lon']:.1f}, {self.feats[-1]['lat']:.1f}")
        return m

    # ------------------------------------------------------------ the catalogue
    def place_all(self, volcano_xyz=None):
        c = self.c
        L, S, M, T, P, MI, e = c["land"], c["S"], c["M"], c["T"], c["P"], c["MI"], c["elev"]
        biome, tree, prov, wet, lf = c["biome"], c["tree"], c["prov"], c["wet"], c["landform"]
        mp = lambda q: np.percentile(M[L], q)
        vdep = (self.e_bg - e).astype(np.float32)          # >0 valley floors, <0 ridges
        valley = vdep > 50
        rel = self.relief
        grass = np.isin(biome, [10, 24])
        desert = np.isin(biome, [11, 12, 22, 29, 35])
        rain_f = np.isin(biome, [16, 20])
        log = c["log"]

        # --- placed by design first: they need room
        self.standing_storm()
        self.heaped_sea()
        self.wandering_massif()

        # --- islands: coasts are the boundary
        # a temperate island where the red-black lineage won: the coast keeps the green forests out
        temp_wood = lambda m: 6 < float(T[m].mean()) < 16 and float(tree[m].mean()) > 0.35
        self.island("Duskleaf Forest", 34, 4e4, 3e5, temp_wood,
                    lambda m: float(self.d_coast[m].max()) + 0.0)
        self.island("Loosened Ground", 54, 8e3, 4e4, lambda m: 4 < float(T[m].mean()) < 26,
                    lambda m: float(self.d_coast[m].max()))

        # --- big landscapes
        self.violetleaf()
        self.lily_sea()
        F = self.free
        self.one("Banded Grassland", 68, -rel.astype(np.float32) + 200 * smooth(np.asarray(self.d_coast), 200, 600),
                 F() & grass & (rel < 250) & (self.d_coast > 300), 230.0, F() & (grass | np.isin(biome, [9, 14])),
                 suit=-rel.astype(np.float32))
        sky = F() & (e > 2000) & (vdep > -50) & (rel < 900)
        self.sky_meadow(sky)
        self.one("Fade Country", 28, -S, F() & (S < 0.17) & np.isin(prov, [4, 5, 7, 10]), 95.0, F(), suit=-S)
        m = self.one("Hollowed Upland", 30, S - M, F() & (e > 800) & (c["d_act"] < 250) & (S > 0.4) & (M < mp(45)),
                     65.0, F() & (e > 400), suit=e / 500.0)
        if m is not None:
            self.fading[sphere.cube_blur(m.astype(np.float32), 6) > 0.05] = 1
        self.one("Climbing Waters", 22, e - self.e_bg,
                 F() & (e - self.e_bg > 800) & (S > 0.5) & (P > 800) & np.isin(prov, [6, 8, 9, 11]), 30.0, F(),
                 suit=-vdep, extra={"note": "springs climb the massif to summit lakes"})
        self.one("Misplaced Land", 53, self.d_coast.astype(np.float32),
                 F() & rain_f & (self.d_coast > 300) & (rel < 300), 38.0, F() & rain_f, suit=-rel.astype(np.float32))
        self.weather_scar(desert)
        self.brought_sea()
        self.remnant_reef()

        # --- natural landscapes
        self.one("Cloud-Pillar Country", 60, P / 1000 + rel / 1000,
                 F() & (T > 14) & (T < 22) & (P > 1500) & (e > 400) & (e < 2000) & (rel > 350), 70.0,
                 F() & (e > 250) & (P > 1100), suit=rel / 300.0)
        self.one("Arch Country", 61, -MI + e / 3000,
                 F() & (MI < 0.25) & (e > 900) & (e < 2400) & (rel > 150) & (rel < 800) & np.isin(prov, [6, 8, 9, 11]),
                 60.0, F() & (MI < 0.4) & (e > 600), suit=e / 600.0)
        self.one("Striped Hills", 62, rel / 500 - MI,
                 F() & (MI < 0.35) & (e > 300) & (e < 1600) & (rel > 150) & (rel < 600), 40.0,
                 F() & (MI < 0.5), suit=rel / 200.0)
        self.thousand_falls()
        self.one("Lantern Fen", 64, S + 20 * c["pool"],
                 F() & (wet > 0) & (T > 18) & (S > 0.5) & (e < 400), 45.0, (F() | ((wet > 0) & (self.code == 0))) & (e < 500),
                 suit=3 * (wet > 0) + 0.003 * vdep)
        self.crowned_plain()
        self.one("Rime Forest", 66, P / 1000 + e / 3000,
                 F() & (T > -3) & (T < 5) & (P > 900) & (e > 1000) & (rel > 500) & (tree > 0.3), 30.0,
                 F() & (e > 800) & (tree > 0.15), suit=e / 400.0)
        self.steam_forest(volcano_xyz)
        self.one("Crystal Steppe", 69, S,
                 F() & np.isin(biome, [10, 24, 9]) & (MI > 0.12) & (MI < 0.45) & (S > 0.65) & np.isin(prov, [8, 11, 9]),
                 60.0, F() & (MI < 0.6), suit=S)
        self.one("Hoodoo Valley", 70, vdep / 100 - MI,
                 F() & desert & (rel > 200) & (rel < 700) & valley, 28.0, F() & (MI < 0.3), suit=vdep / 80.0)
        self.hundred_stacks()
        self.one("Cenote Plain", 72, -rel.astype(np.float32),
                 F() & (lf == 2) & (rel < 150) & (e < 400) & (T > 20) & (P > 1100), 60.0, F() & (e < 500) & (rel < 300),
                 suit=-rel.astype(np.float32))
        # landscapes shaped by people
        self.one("Mirror Terraces", 73, P / 1000 + rel / 1000,
                 F() & (T > 14) & (T < 24) & (P > 1500) & (rel > 500) & (e > 300) & (e < 2000), 30.0,
                 F() & (rel > 250), suit=rel / 300.0)
        self.one("Polder Country", 74, c["dis"].astype(np.float32) / 1000,
                 F() & (e < 12) & (self.d_coast < 40) & (T > 6) & (T < 16), 28.0, F() & (e < 25),
                 suit=-e.astype(np.float32))
        self.one("Grown Orchard Range", 75, -np.abs(MI - 1.0),
                 F() & (T > 13) & (T < 20) & (MI > 0.7) & (MI < 1.4) & (rel > 150) & (rel < 500), 30.0,
                 F() & (rel > 80), suit=rel / 200.0)

        # --- tides
        self.tidal_places()

        # --- places that are only points on the map (the land looks ordinary)
        self.points(grass, desert, valley, vdep, rel, mp)
        log("  done: " + ", ".join(sorted({f["name"] for f in self.feats})))

    def stage7_features(self, special):
        """Features for the Stage 7 landscapes (one region each)."""
        for code in (1, 2, 7, 8, 9, 11, 14):
            m = special == code
            if m.any():
                i = int(np.flatnonzero(m.ravel())[m.sum() // 2])
                self._feature(CODES[code], code, i, m)

    # ------------------------------------------------------------ individual rules
    def violetleaf(self):
        """A large grassland split by a great river or a ridge: the far side is the
        violet lineage's, the near side ordinary green."""
        c = self.c
        g = np.isin(c["biome"], [10, 24, 9, 14]) & c["land"] & ~c["iced"] & (self.special7 == 0)
        river = c["dis"] > 700
        ridge = (self.relief > 900) | (c["elev"] - self.e_bg > 600)
        barrier = sphere.cube_filter(river, lambda x: ndi.binary_dilation(x, iterations=1), 2) | ridge
        pieces = g & ~barrier
        lab, k = sphere.cube_label(pieces)
        if not k:
            return
        sz = np.bincount(lab.ravel(), weights=c["A6"].ravel(), minlength=k + 1); sz[0] = 0
        bar_d = sphere.cube_filter(barrier, lambda x: ndi.binary_dilation(x, iterations=2), 3)
        best, bj = -1, -1
        for j in np.flatnonzero((sz > 1.2e5) & (sz < 7e5)):
            m = lab == j
            edge = (m & bar_d).sum()
            if edge < 40:
                continue
            # grass across the barrier too, so the contrast shows
            ring = sphere.cube_filter(m, lambda x: ndi.binary_dilation(x, iterations=5), 6) & ~m & pieces
            if ring.sum() < 60:
                continue
            s = float(sz[j]) * min(edge, 400)
            if s > best:
                best, bj = s, j
        if bj < 0:
            c["log"]("  Violetleaf Meadows: no grassland split by a barrier")
            return
        m = lab == bj
        self.code[m] = 4
        i = int(np.flatnonzero(m.ravel())[m.sum() // 2])
        self.chosen.append((c["pts"][i], np.sqrt(sz[bj] / np.pi)))
        self._feature("Violetleaf Meadows", 4, i, m)
        c["log"](f"  Violetleaf Meadows: {sz[bj] / 1e3:.0f}k km2")

    def lily_sea(self):
        """A small warm sea joined to the ocean only by a narrow strait."""
        c = self.c
        oc = c["ocean"]
        core = oc & (self.d_land > 22)                       # straits narrower than ~45 km close
        lab, k = sphere.cube_label(core)
        sz = np.bincount(lab.ravel(), weights=c["A6"].ravel(), minlength=k + 1); sz[0] = 0
        best, bj = -1, -1
        for j in np.flatnonzero((sz > 1.5e4) & (sz < 3e5)):
            m = lab == j
            t = float(c["T"][m].mean())
            if t < 21:
                continue
            s = t - 1e-6 * sz[j]
            if s > best:
                best, bj = s, j
        if bj < 0:
            c["log"]("  Lily Sea: none")
            return
        m = lab == bj
        # grow back to the shore (but not out through the strait)
        grown = sphere.cube_filter(m, lambda x: ndi.binary_dilation(x, iterations=5), 6) & oc & (self.d_land <= 30)
        m = (m | grown) & (self.code == 0)
        self.code[m] = 10
        i = int(np.flatnonzero(m.ravel())[m.sum() // 2])
        self.chosen.append((c["pts"][i], np.sqrt(m.sum() * 35 / np.pi)))
        self._feature("Lily Sea", 10, i, m)
        c["log"](f"  Lily Sea: {float(c['A6'][m].sum()) / 1e3:.0f}k km2")

    def sky_meadow(self, cand):
        """A high basin that breaks up into floating islands: rim, middle, core."""
        c = self.c
        m = self.one("Sky-Meadow Isles", 46, c["M"] + 0.0005 * c["elev"], cand, 115.0,
                     self.free() & (c["elev"] > 1500), suit=-np.abs(self.e_bg - c["elev"]).astype(np.float32))
        if m is None:
            return
        d = sphere.cube_edt(~m, pad=32) * c["km_cell"]            # depth inside the region
        dm = float(d[m].max())
        t = d / max(dm, 1) + 0.12 * self.nzA
        self.code[m & (t > 0.33)] = 50
        self.code[m & (t > 0.62)] = 51

    def weather_scar(self, desert):
        """A bending band of rain-fed marsh and forest across a desert."""
        c = self.c
        dd = sphere.cube_edt(~desert, pad=64) * c["km_cell"]     # km into the desert
        s = self.sites(dd.astype(np.float32), self.free() & desert & (dd > 250), 1, 1)
        if not s:
            c["log"]("  Weather-Scar: no desert")
            return
        p0, i0 = s[0]
        R = c["R"]
        rng = c["rng"]
        east = np.cross([0, 0, 1.0], p0); east /= np.linalg.norm(east); north = np.cross(p0, east)
        ang = rng.uniform(0, np.pi)
        pts = [p0.astype(np.float64)]
        for sgn in (1, -1):
            p = p0.astype(np.float64); a = ang + (0 if sgn > 0 else np.pi); turn = 0.0
            for _ in range(70):                                  # ~10 km steps, ~700 km each way
                e_ = np.cross([0, 0, 1.0], p); e_ /= np.linalg.norm(e_); n_ = np.cross(p, e_)
                turn = 0.85 * turn + rng.normal(0, 0.05)
                a += turn
                q = p + (np.cos(a) * n_ + np.sin(a) * e_) * (10.0 / R)
                q /= np.linalg.norm(q)
                f, ii, jj = _locate(q, c["n"])
                if not desert[f, ii, jj] and dd[f, ii, jj] < 1:
                    break
                p = q
                pts.append(p) if sgn > 0 else pts.insert(0, p)
        line = np.array(pts)
        X = c["xyz"].reshape(-1, 3)
        near = np.flatnonzero((X @ p0) > np.cos(900 / R))
        dmin = np.full(near.size, 1e9)
        for k in range(0, len(line), 2):
            dmin = np.minimum(dmin, np.arccos(np.clip(X[near] @ line[k], -1, 1)) * R)
        dkm = np.full(X.shape[0], 1e9); dkm[near] = dmin
        dkm = dkm.reshape(self.shape)
        w = 16 + 7 * self.nzA
        m = (dkm < w) & c["land"] & (self.code == 0) & (self.special7 == 0)
        self.code[m] = 55
        self.rain = np.maximum(self.rain, np.clip(1 - dkm / (w + 10), 0, 1) * c["land"])
        self.chosen.append((p0, 750))
        self._feature("Weather-Scar", 55, i0, m, {"length_km": int(10 * len(line))})
        c["log"](f"  Weather-Scar: {10 * len(line)} km, {float(c['A6'][m].sum()) / 1e3:.0f}k km2")

    def brought_sea(self):
        """The ocean conveyed onto a desert capital: a salt lake far inland."""
        c = self.c
        lid, lt = c["lid"], c["lake_type"]
        ok = (lid >= 0) & np.isin(lt, [5, 10]) & (self.d_coast > 500)
        if not ok.any():
            ok = (lid >= 0) & (c["MI"] < 0.3) & (self.d_coast > 400)
        if not ok.any():
            c["log"]("  Brought Sea: no lake")
            return
        A = np.bincount(lid[ok], weights=c["A6"][ok])
        cand = np.flatnonzero((A > 1500) & (A < 6e4))
        if not len(cand):
            cand = np.array([int(np.argmax(A))])
        k = int(cand[np.argmax(A[cand])])
        lake = lid == k
        shore = sphere.cube_filter(lake, lambda x: ndi.binary_dilation(x, iterations=3), 4) & ~lake & c["land"] \
            & (self.code == 0)
        self.code[lake] = 56
        self.code[shore] = 57
        i = int(np.flatnonzero(lake.ravel())[lake.sum() // 2])
        self.chosen.append((c["pts"][i], np.sqrt(A[k] / np.pi) + 60))
        self._feature("Brought Sea", 56, i, lake | shore)
        c["log"](f"  Brought Sea: lake {A[k] / 1e3:.1f}k km2")

    def remnant_reef(self):
        c = self.c
        sh = c["ocean"] & (c["elev"] > -60) & (c["elev"] < -3) & (c["T"] > 22) & (self.d_land < 40) & (self.code == 0)
        self.one("Remnant Reef", 52, self.nz, sh, 32.0, c["ocean"] & (c["elev"] > -80) & (c["elev"] < -2),
                 sea=True, suit=-np.abs(c["elev"] + 20).astype(np.float32))

    def thousand_falls(self):
        """The foot of a wet plateau edge: a mist-forest belt and its waterfalls."""
        c = self.c
        e = c["elev"]
        hi = ndi.maximum_filter(self.e_bg, size=(1, 9, 9)); lo = ndi.minimum_filter(self.e_bg, size=(1, 9, 9))
        drop = (hi - lo).astype(np.float32)
        foot = self.free() & (drop > 900) & (c["P"] > 1200) & (c["T"] > 12) & (e < hi - 500) & (hi > 1300)
        m = self.one("Thousand Falls Escarpment", 63, drop, foot, 60.0, self.free() & (drop > 500) & (e < hi - 300),
                     suit=drop / 300.0)
        if m is None:
            return
        f0 = self.feats[-1]
        # waterfalls where rivers leave the plateau through the belt
        riv = sphere.cube_filter(m, lambda x: ndi.binary_dilation(x, iterations=3), 4) & (c["dis"] > 20)
        idx = np.flatnonzero(riv.ravel())
        if len(idx):
            idx = idx[np.argsort(-c["dis"].ravel()[idx])]
            got = []
            for i in idx:
                p = c["pts"][i]
                if any(np.dot(p, q) > np.cos(25 / c["R"]) for q in got):
                    continue
                got.append(p)
                self.feats.append({"name": "Falls", "code": 0, "group": "landscape", "render": False, "kind": "waterfall",
                                   "lat": round(float(c["lat6"].ravel()[i]), 3), "lon": round(float(c["lon6"].ravel()[i]), 3),
                                   "Q": round(float(c["dis"].ravel()[i])), "parent": f0["name"]})
                if len(got) >= 12:
                    break
            c["log"](f"  Thousand Falls: {len(got)} waterfalls")

    def crowned_plain(self):
        c = self.c
        S, M, T, MI = c["S"], c["M"], c["T"], c["MI"]
        cand = self.free() & (self.relief < 150) & (S > 0.6) & (T > 10) & (T < 24) & (MI > 0.6) & (MI < 1.6)
        m = self.one("Crowned Plain", 65, M + S, cand, 30.0, self.free() & (self.relief < 300),
                     suit=-self.relief.astype(np.float32))
        if m is None:
            return
        f = self.feats[-1]
        self.powers["crown"] = {"lat": f["lat"], "lon": f["lon"], "crown_km": 7.5, "height_m": 3200}
        i = int(np.argmin(np.abs(c["lat6"] - f["lat"]) + np.abs(c["lon6"] - f["lon"])))
        self._feature("Bright Spring", 0, i, None, {"note": "beneath the Crowned Plain's tree"})

    def steam_forest(self, vxyz):
        c = self.c
        e, T = c["elev"], c["T"]
        near = np.zeros(self.shape, bool)
        if vxyz is not None and len(vxyz):
            X = c["xyz"].reshape(-1, 3)
            cold = np.flatnonzero(((T < 4) & (e > 600) & c["land"]).ravel())
            if len(cold):
                from scipy.spatial import cKDTree
                d, _ = cKDTree(vxyz).query(X[cold])
                near.reshape(-1)[cold[d * c["R"] < 60]] = True
        near |= np.isin(c["prov"], [7, 10]) & (T < 4)
        vdep = (self.e_bg - e).astype(np.float32)
        cand = self.free() & near & (vdep > 80) & (self.relief > 400) & (T > -10)
        self.one("Steam Forest", 67, vdep, cand, 22.0, self.free() & (vdep > -50), suit=vdep / 100.0)

    def hundred_stacks(self):
        c = self.c
        exposed = sphere.cube_blur(c["land"].astype(np.float32), 18.0) < 0.35
        sed = sphere.cube_filter(np.isin(c["prov"], [8, 9, 11]) & c["land"],
                                 lambda x: ndi.binary_dilation(x, iterations=3), 4)
        band = c["ocean"] & (self.d_land < 16) & (self.code == 0)
        cand = band & exposed & sed & (np.abs(c["lat6"]) > 25) & (np.abs(c["lat6"]) < 60)
        self.one("Hundred Stacks Coast", 71, self.nz, cand, 35.0, band, sea=True, suit=-self.d_land.astype(np.float32))

    def points(self, grass, desert, valley, vdep, rel, mp):
        c = self.c
        L, S, M, T, P, MI, e = c["land"], c["S"], c["M"], c["T"], c["P"], c["MI"], c["elev"]
        tree, wet, lf, prov = c["tree"], c["wet"], c["landform"], c["prov"]
        open_ = L & ~c["iced"] & (c["lid"] < 0)
        pt = self.point
        pt("Giant-Growth Basin", M + S, open_ & (c["pool"] > 0.03) & (T > 16) & (S > 0.5) & (M > mp(70)))
        pt("Unrotting Forest", S + tree, open_ & (tree > 0.55) & (T > -4) & (T < 12) & (S > 0.68) & (self.d_coast > 250))
        pt("Witness Meadow", S, open_ & grass & (S > 0.62))
        self.stillwater()
        pt("Hurried Valley", M, open_ & (rel > 250) & (M > mp(60)) & valley)
        pt("Living Stone", S, open_ & ((lf == 2) | ((prov == 9) & (rel > 200) & (MI < 0.7))) & (S > 0.62))
        pt("Mixing Fen", S + M, open_ & (wet > 0) & (wet != 9) & (T > 16) & (S > 0.6))
        pt("Bright Spring", M, open_ & (S > 0.68) & (M > mp(93)) & valley, k=2, sep=3000)
        pt("Mana Sink", self.nz, open_ & (e < 600) & (e < self.e_bg))
        trench = sphere.cube_edt(prov == 2, pad=64) * c["km_cell"]
        pt("Fish-Rain Coast", e / 1000 - trench / 300, open_ & (MI < 0.35) & (e > 300) & (trench < 450) & (self.d_coast < 80))
        pit = ndi.maximum_filter(e, size=(1, 9, 9)) - e
        pt("Night-Pool", pit, open_ & (pit > 1500))
        pt("Folded Pass", self.e_bg - 0.3 * e,
           open_ & (self.e_bg > 2300) & (e > 1800) & (e < ndi.maximum_filter(e, size=(1, 15, 15)) - 1200), k=3, sep=1800)
        self.mana_tide_flats()
        self.fever_marsh()
        self.wrong_tides()
        pt("Halted Season", rel.astype(np.float32),
           open_ & (e > 800) & (e < 2400) & valley & (rel > 500) & (T > 3) & (T < 13) & (tree > 0.4))
        # cataclysm sites: five godfalls, far apart, in different country
        pt("Godfall", self.nz + 0.3 * M, open_ & (e > 0) & (e < 2500), k=5, sep=3500)
        pt("Drifter Skies", -rel.astype(np.float32), open_ & grass & (rel < 120) & (self.d_coast > 400) & (self.code == 0))
        pt("Flowing-Sand Desert", -S, open_ & desert & (lf == 1) & (S < 0.4))
        river_near = sphere.cube_filter(c["dis"] > 150, lambda x: ndi.binary_dilation(x, iterations=2), 3)
        pt("Marked Field", -rel.astype(np.float32), open_ & (rel < 100) & river_near & (MI > 0.4) & (MI < 1.2))
        pt("Grave-Fog Valley", vdep, open_ & valley & (MI > 0.9) & (T > 4) & (T < 16))
        pt("Charnel Terraces", rel.astype(np.float32), open_ & (rel > 200) & (rel < 700) & (T > 14) & (MI > 0.6))
        pt("Emptied Land", -M, open_ & (M < mp(25)) & (T > 0))
        pt("Ember Steppe", -T, open_ & (np.isin(c["biome"], [10, 24, 3, 2])) & (T < 2) & (T > -10))
        pt("Crawling Stones", -rel.astype(np.float32), open_ & (rel < 80) & (MI < 0.5) & (MI > 0.15))
        pt("Mirage Country", self.nz, open_ & desert & (self.d_coast > 500))
        pt("Ward-Line Country", self.nz, open_ & (T > 6) & (T < 20) & (MI > 0.5) & (MI < 1.5))
        pt("Leaning Country", rel.astype(np.float32), open_ & (e > 1500) & (rel > 800))
        pt("Held Valley", vdep, open_ & valley & (e > 1200) & (rel > 600))
        pt("Ageless Grove", S, open_ & (tree > 0.5) & (S > 0.75) & (T > 5))
        pt("Blurred Coast", -e.astype(np.float32), open_ & (e < 15) & (self.d_coast < 8) & (T > 10))
        pt("Unlinked Ground", -S, open_ & (S < 0.25) & (T > 0))
        pt("Sympathetic Forest", tree, open_ & (tree > 0.7) & (T > 2))

    def stillwater(self):
        c = self.c
        lid, lv = c["lid"], c["lake_level"]
        ok = (lid >= 0) & np.isfinite(lv) & (lv > 900) & (c["S"] > 0.5)
        if not ok.any():
            c["log"]("  Stillwater Lakes: none")
            return
        A = np.bincount(lid[ok], weights=c["A6"][ok])
        Sm = np.bincount(lid[ok], weights=(c["S"] * c["A6"])[ok]) / np.maximum(A, 1)
        cand = np.flatnonzero((A > 10) & (A < 5000))
        if not len(cand):
            return
        k = int(cand[np.argmax(Sm[cand])])
        m = lid == k
        i = int(np.flatnonzero(m.ravel())[m.sum() // 2])
        self.chosen.append((c["pts"][i], 60))
        self._feature("Stillwater Lakes", 0, i, None, {"note": "a cluster of small high lakes"})
        c["log"]("  Stillwater Lakes: 1 cluster")

    def fever_marsh(self):
        c = self.c
        fm = c["land"] & np.isin(c["wet"], [2, 3, 7, 11]) & (c["T"] > 22)
        lab, k = sphere.cube_label(fm)
        if not k:
            c["log"]("  Fever Marsh: none")
            return
        sz = np.bincount(lab.ravel(), weights=c["A6"].ravel(), minlength=k + 1); sz[0] = 0
        for j in np.argsort(sz)[::-1][:10]:
            m = lab == j
            i = int(np.flatnonzero(m.ravel())[m.sum() // 2])
            p = c["pts"][i]
            if any(np.dot(p, q) > np.cos((150 + r) / c["R"]) for q, r in self.chosen):
                continue
            self.chosen.append((p, 80))
            self._feature("Fever Marsh", 0, i, None, {"km2": round(float(sz[j]))})
            c["log"](f"  Fever Marsh: in a marsh of {sz[j] / 1e3:.0f}k km2")
            return

    def wrong_tides(self):
        c = self.c
        lid = c["lid"]
        Lk = lid >= 0
        A = np.bincount(lid[Lk], weights=c["A6"][Lk])
        dm = np.asarray(ndi.minimum(self.d_coast, lid, np.arange(len(A))))
        cand = np.flatnonzero((A > 1500) & (dm < 250) & (dm > 5))
        if not len(cand):
            return
        k = cand[np.argmax(A[cand])]
        lake = lid == k
        i = int(np.flatnonzero(lake.ravel())[lake.sum() // 2])
        self.chosen.append((c["pts"][i], 60))
        self._feature("Lake of Wrong Tides", 0, i, None, {"km2": round(float(A[k]))})
        c["log"]("  Lake of Wrong Tides: 1")

    def mana_tide_flats(self):
        c = self.c
        tide, L, e = c["tide"], c["land"], c["elev"]
        tl = sphere.cube_filter(tide, lambda m: ndi.maximum_filter(m, 5), 4)
        low = L & (e < 30) & (self.d_coast < 25) & ~c["iced"] & (c["lid"] < 0)
        mt = low & (tl > 6) & (c["M"] > np.percentile(c["M"][L], 45))
        self.point("Mana-Tide Flats", tl + 5 * c["M"], mt, k=4, sep=1500, avoid=60)
        self._tl = tl

    def standing_storm(self):
        """A permanent storm over a small island in warm ocean; its bands rain on the coasts."""
        c = self.c
        lab, sz = self.isl_lab, self.isl_sz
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
        self._feature("Standing Storm", 38, i, None, {"km2": round(float(c["A6"][sea].sum()))})
        c["log"](f"  Standing Storm at {lo:.1f}, {la:.1f}")

    def heaped_sea(self):
        c = self.c
        cand = c["ocean"] & (self.d_land > 900) & (np.abs(c["lat6"]) > 15) & (np.abs(c["lat6"]) < 50)
        s = self.sites(self.nz, cand, 1, 5000)
        if s:
            self.region(s[0][0], s[0][1], 160.0, c["ocean"], 39, "Heaped Sea", claim=True, sea=True)

    def wandering_massif(self):
        """A moving mountain on an open plain: the massif, a trench ploughed ahead of
        it and rubble ridges strewn along its track behind."""
        c = self.c
        e = c["elev"]
        free = self.free()
        quiet = free & (self.relief < 250) & (e > 150) & (e < 1200) & (c["dis"] < 30) & (self.d_coast > 300)
        q = sphere.cube_blur(quiet.astype(np.float32), 20) > 0.9
        s = self.sites(self.nz, q & quiet, 1, 1)
        if not s:
            return
        p, i = s[0]
        east = np.cross([0, 0, 1.0], p); east /= np.linalg.norm(east); north = np.cross(p, east)
        ang = float(c["rng"].uniform(0, 2 * np.pi))
        fwd = np.cos(ang) * east + np.sin(ang) * north
        side = np.cross(p, fwd)
        X = c["xyz"]
        near = (X @ p) > np.cos(500 / c["R"])
        u = (X @ fwd) * c["R"]; v = (X @ side) * c["R"]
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
        self._feature("Wandering Massif", 40, i, None, {"km2": round(float(c["A6"][m].sum()))})
        c["log"](f"  Wandering Massif at {lo:.1f}, {la:.1f}")

    def tidal_places(self):
        c = self.c
        tide, L, e = c["tide"], c["land"], c["elev"]
        coast = c["ocean"] & (self.d_land < 9)
        thr = max(6.0, float(np.percentile(tide[coast], 99.5))) if coast.any() else 11.0
        big = tide > thr
        flat = c["ocean"] & big & (e > -30) & (self.d_land < 9) & (self.code == 0)
        lab, k = sphere.cube_label(flat)
        if k:
            sz = np.bincount(lab.ravel(), weights=c["A6"].ravel(), minlength=k + 1); sz[0] = 0
            n = 0
            for j in np.argsort(sz)[::-1][:3]:
                if sz[j] < 300:
                    break
                m = (lab == j) & (self.code == 0)
                self.code[m] = 37
                i = int(np.flatnonzero(m.ravel())[0])
                self._feature("Mega-Tidal Flat", 37, i, m)
                n += 1
            c["log"](f"  Mega-Tidal Flats: {n}")
        tl = sphere.cube_filter(tide, lambda m: ndi.maximum_filter(m, 5), 4)
        low = L & (e < 30) & (self.d_coast < 25) & ~c["iced"] & (c["lid"] < 0)
        dt = low & (tl > 7) & (c["T"] > 22) & (c["tree"] > 0.4)
        self.one("Drowned Tide-Forest", 36, tl, dt & self.free(), 40.0, L & (e < 40) & (self.d_coast < 30),
                 suit=tl - e / 8.0 + 2 * c["tree"])


def _locate(p, n):
    f, a, b = sphere.xyz_to_face_ab(np.asarray(p, np.float64)[None])
    i = int(np.clip((b[0] + 1) / 2 * n, 0, n - 1)); j = int(np.clip((a[0] + 1) / 2 * n, 0, n - 1))
    return int(f[0]), i, j
