"""Stage 16: the written religions placed on the map.

Stage 13 spread eighty placeholder traditions.  Since then the religions themselves have
been written (planning/religions/world and planning/religions/families/trees).  This stage
places those religions on the regions graph, using the peoples (Stage 15), the language
families (Stage 15) and the states (Stage 14) as they now stand.

The placement is deliberately not one faith per people, language or state:

- a faith's home country is a field built from language branches and geography, with smooth
  noise, so that its edge is a wide blend zone and not a line;
- states only tilt the balance (a seeded factor per faith and state, larger for the few
  ties the religion files fix), so borders show without sealing anything;
- trading and missionary faiths (Rettsirarë, Wīslakhu, Holsël and others) sit in towns and
  ports across many countries, and exiles and missions seed colonies far away;
- peoples with a faith of their own keep it in stated proportion, and the rest follow
  their neighbours' faiths; neighbours join in small numbers too;
- remote and thinly peopled country keeps local traditions.

Shares are of main allegiance.  Many faiths are kept alongside others (see the religion
files); that stacking is not shown here.

Outputs (build/stages/s16):
  faiths.json          one entry per faith with followers and where they are
  share.npy            (regions, faiths) float16 share of each region's people
  dominant.npy         largest faith per region (-1 where nobody lives)
  region_faiths.json   per-region table for the viewer's inspect tool
  stats.json
"""
from __future__ import annotations

import hashlib
import json
import time

import numpy as np

from ..planet import BUILD

ST = BUILD / "stages"
OUT = ST / "s16"
SEED = 1613
EPS = 0.02            # weight of "none of these", so a faint field does not fill an empty land
LOCAL = "Local traditions"
# Where the stated number cannot fit the country as the map now has it, the placement is steered
# to what fits, so that a faith is not forced to crowd out every minority in its lands.
STEER = {"twoseasons": 162, "mothers": 125, "winter": 150, "ground": 26, "storm": 9}


def _hash01(*parts) -> float:
    h = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2 ** 64


def _hashn(*parts) -> float:
    """A seeded standard normal value."""
    u1 = max(_hash01(*parts, "a"), 1e-12)
    u2 = _hash01(*parts, "b")
    return float(np.sqrt(-2 * np.log(u1)) * np.cos(2 * np.pi * u2))


class World:
    """The inputs, with helpers that return one value per region."""

    def __init__(self):
        R = json.loads((ST / "s10" / "regions.json").read_text())
        self.n = n = len(R)
        self.lat = np.array([r["lat"] for r in R], np.float32)
        self.lon = np.array([r["lon"] for r in R], np.float32)
        self.pop = np.array([r["pop"] for r in R], np.float64)
        self.area = np.array([r["area_km2"] for r in R], np.float64)
        self.live = np.array([r["livelihood"] for r in R])
        self.coast = np.array([r["coast"] for r in R], np.float32)
        self.landmass = np.array([r["landmass"] for r in R])
        self.precip = np.array([r["precip_mm"] for r in R], np.float32)
        self.elev = np.array([r["elev_m"] for r in R], np.float32)
        self.violet = np.array([r["special"] == 4 for r in R], np.float32)   # the Violetleaf Meadows
        E = json.loads((ST / "s10" / "edges.json").read_text())
        self.ea = np.array([e["a"] for e in E])
        self.eb = np.array([e["b"] for e in E])
        self.ew = 1.0 / (1.0 + np.array([e["days"] for e in E], np.float32) / 10.0)
        self.deg = (np.bincount(self.ea, self.ew, n) + np.bincount(self.eb, self.ew, n)).astype(np.float32)
        S15 = ST / "s15"
        self.pshare = np.load(S15 / "shares.npy").astype(np.float32)
        self.pnames = json.loads((S15 / "regions_top.json").read_text())["names"]
        self.pix = {nm: i for i, nm in enumerate(self.pnames)}
        self.langs = json.loads((S15 / "region_langs.json").read_text())["regions"]
        self._lg = {}
        self.polity = np.load(ST / "s14" / "polity.npy")
        # towns: the share of a region's people who live in its towns, and its ports
        town = np.zeros(n)
        port = np.zeros(n, np.float32)
        for s in json.loads((ST / "s11" / "settlements.json").read_text()):
            town[s["region"]] += s["pop"]
            if "port" in s["setting"].lower():
                port[s["region"]] = 1.0
        self.U = np.sqrt(np.clip(town / np.maximum(self.pop, 1), 0, 1)).astype(np.float32)
        self.PT = port
        self.CO = self.smooth(np.maximum(self.coast, port), 2)       # the coast and a little inland
        self.CO /= max(float(self.CO.max()), 1e-9)
        big = [k for k, _ in sorted(((k, self.pop[self.landmass == k].sum()) for k in np.unique(self.landmass)),
                                    key=lambda t: -t[1])[:4]]
        self.big = big                                               # the four continents, largest first
        self.ISL = (~np.isin(self.landmass, big)).astype(np.float32)
        pa, pb = self.polity[self.ea], self.polity[self.eb]
        fr = np.zeros(n, np.float32)
        d = pa != pb
        fr[self.ea[d]] = 1
        fr[self.eb[d]] = 1
        self.FR = fr                                                 # on a state's border
        dens = self.pop / np.maximum(self.area, 1)
        iso_d = np.clip((np.log10(40) - np.log10(np.maximum(dens, 0.05))) / (np.log10(40) - np.log10(0.5)), 0, 1)
        iso_l = np.select([self.live == 4, self.live == 6, self.live == 5, self.live == 3], [1.0, 0.9, 0.5, 0.35], 0.0)
        self.iso = np.clip(0.6 * iso_d + 0.4 * iso_l, 0, 1).astype(np.float32)

    # --- fields -----------------------------------------------------------------------
    def smooth(self, v, steps):
        v = np.asarray(v, np.float32).copy()
        for _ in range(steps):
            s = np.bincount(self.ea, self.ew * v[self.eb], self.n) + np.bincount(self.eb, self.ew * v[self.ea], self.n)
            v = (0.5 * v + 0.5 * s / np.maximum(self.deg, 1e-6)).astype(np.float32)
        return v

    def Lg(self, prefix):
        """Share of a region's people who speak a language under this branch code."""
        a = self._lg.get(prefix)
        if a is None:
            a = np.zeros(self.n, np.float32)
            pre = prefix + "."
            for r, row in enumerate(self.langs):
                for _, code, pc in row:
                    if code == prefix or code.startswith(pre):
                        a[r] += pc / 100
            self._lg[prefix] = a
        return a

    def P(self, name):
        return self.pshare[self.pix[name]]

    def B(self, la0, la1, lo0, lo1, soft=3.0):
        """A soft-edged box in degrees."""
        s = lambda x: 1 / (1 + np.exp(-np.clip(x / soft * 2.2, -30, 30)))
        return (s(self.lat - la0) * s(la1 - self.lat) * s(self.lon - lo0) * s(lo1 - self.lon)).astype(np.float32)

    def G(self, la, lo, rad_km):
        """A round patch: 1 at the centre, falling off with distance."""
        p1, p2 = np.radians(self.lat), np.radians(la)
        dl = np.radians(self.lon - lo)
        c = np.clip(np.sin(p1) * np.sin(p2) + np.cos(p1) * np.cos(p2) * np.cos(dl), -1, 1)
        d = np.arccos(c) * 7645.0
        return np.exp(-0.5 * (d / rad_km) ** 2).astype(np.float32)

    def POL(self, *codes):
        return np.isin(self.polity, [c - 1 for c in codes]).astype(np.float32)

    def colonies(self, key, box, n, rad_km=180):
        """A few seeded port towns inside a box, each a small patch: exiles and missions."""
        la0, la1, lo0, lo1 = box
        ok = np.flatnonzero((self.PT > 0) & (self.lat > la0) & (self.lat < la1) & (self.lon > lo0) & (self.lon < lo1))
        if not len(ok):
            return np.zeros(self.n, np.float32)
        order = sorted(ok.tolist(), key=lambda r: _hash01(SEED, key, "colony", r))[:n]
        out = np.zeros(self.n, np.float32)
        for r in order:
            out = np.maximum(out, self.G(float(self.lat[r]), float(self.lon[r]), rad_km))
        return out


def faiths(w: World):
    """The religions and where each belongs.  `target` is the stated number of followers in
    millions (from the religion's own file); it steers the result and is not forced.
    `own` names peoples who keep the faith as their own; `people` gives how readily other
    peoples take it up where its field reaches (humans 1 unless given)."""
    Lg, B, G, P, POL, U, PT, CO, ISL, FR = w.Lg, w.B, w.G, w.P, w.POL, w.U, w.PT, w.CO, w.ISL, w.FR
    EK = (w.landmass == w.big[0]).astype(np.float32)
    BES = (w.landmass == w.big[1]).astype(np.float32)
    # the salt sea of the Away: the driest low basin of the southern interior of Ēkudō
    cand = np.flatnonzero((w.lat < -14) & (w.lat > -34) & (w.lon > 98) & (w.lon < 132) & (w.pop > 2e4) & (w.coast == 0))
    sea = cand[np.argmin(w.precip[cand] + w.elev[cand] * 0.3)] if len(cand) else 0
    COILK = B(-22, 14, 88, 134)
    SEAB = B(-24, 15, -10, 64)                                    # the central sea
    gul = np.clip(P("Gulikhē") * 2, 0, 0.65)
    F = []

    def add(key, name, gloss, target, src, field=None, own=None, own_field=None, people=None, others=0.10,
            state=None, cap=None, kind="human", sigma=0.45):
        F.append(dict(key=key, name=name, gloss=gloss, target=target, source=src, field=field, own=own or {},
                      own_field=own_field, people=people or {}, others=others, state=state or {}, cap=cap,
                      kind=kind, sigma=sigma))

    T = "planning/religions/families/trees/"
    Wd = "planning/religions/world/"
    # ---- north-east Ēkudō: the Grandmother's family -----------------------------------
    add("mothers", "Chenāri Lakhu", "the Mothers' Faith", 105, T + "mothers.md",
        (Lg("3") * (0.55 + 0.45 * B(25, 62, 125, 180)) + 0.3 * Lg("18") * B(18, 60, 108, 180)) * (1 - 0.45 * w.violet),
        people={"Nahkhē": 0.12, "Mulpik": 0.05, "Hartsapkhē": 0.15}, state={1: 1.5})
    add("tent", "Hurizëta", "the Tent", 25, T + "mothers.md",
        4.0 * w.violet * Lg("3")                                     # its country (mothers.md)
        + Lg("31") + Lg("3") * (0.6 * B(52, 80, 105, 180) + 0.6 * (w.live == 3)) + 0.07 * Lg("3") * POL(1, 18),
        state={1: 1.5, 18: 1.3})
    add("cold", "Yakortsi", "the Cold Current", 12, T + "mothers.md",
        CO * B(10, 40, 128, 180) * (Lg("3") + Lg("14") + 0.2), people={"Nahkhē": 0.6}, cap=0.6)
    add("exemplars", "Orufirari Milā", "the Exemplars", 15, T + "mothers.md",
        U * Lg("3") * (0.4 + POL(18) + 0.6 * POL(1)), kind="town", cap=0.35, sigma=0.8)
    add("voices", "Tsirkmēl", "the Voices in the Stone", 9, Wd + "voices-stone.md", own={"Mulpik": 1.0}, kind="people")
    # ---- north Ēkudō: the Confluence ------------------------------------------------------
    add("ornod", "Ornod", "the Confluence", 65, T + "confluence.md",
        Lg("10") + 0.25 * Lg("18") * B(18, 42, 84, 116), people={"Hapkap": 0.15, "Berepkhē": 0.15},
        state={3: 1.4, 152: 1.5, 160: 1.5, 164: 1.5, 168: 1.5})
    add("kankuna", "Kan Kuna", "the One Sea", 8, T + "confluence.md", U * Lg("10"), kind="town", cap=0.4)
    add("pashap", "Pas Hap", "the Plain Water", 4, T + "confluence.md",
        U * Lg("10") * (0.3 + POL(3, 152, 160, 164, 168)), kind="town", cap=0.25)
    # ---- north-west Ēkudō: the Answerer's family and the Unwritten ------------------------
    add("lakecourts", "Khemri Shimtërka", "the Lake Courts", 30, T + "answerer.md",
        np.clip(P("Lamhankhē") * 3, 0, 1) + 0.5 * G(52, 35, 700), own={"Lamhankhē": 1.0},
        people={"Humans": 0.55, "Berkapkhē": 0.12, "Alawankhē": 0.1})
    add("onejudge", "Kan Khomnu", "the One Judge", 70, T + "answerer.md",
        Lg("1") * (B(28, 62, -8, 50) + 0.9 * B(8, 30, 40, 84) + 0.9 * B(-36, -12, 52, 72))
        + 0.25 * Lg("7") * B(18, 36, 40, 86) + 0.2 * Lg("6") * B(-36, -12, 52, 76),
        people={"Berkapkhē": 0.15, "Lamhankhē": 0.06, "Alawankhē": 0.1}, state={7: 1.3, 39: 1.4})
    add("horn", "Dekri Lakhu", "the Horn Faith", 35, T + "answerer.md",
        np.clip(P("Berkapkhē") * 1.5, 0, 1), own={"Berkapkhē": 1.0},
        own_field=0.45 + 0.55 * np.maximum(POL(19, 21), B(36, 60, 10, 42)), people={"Humans": 0.03}, others=0.0)
    add("unwritten", "Tē Jetarka", "the Unwritten", 70, Wd + "unwritten.md",
        Lg("7"), people={"Lamhankhē": 0.1, "Hapkap": 0.1}, state={6: 1.3})
    # ---- the rice belt, the frontier and the central sea -----------------------------------
    add("twoseasons", "Rō Dēlka", "the Two Seasons", 230,  # steered to 180: see STEER
        T + "two-seasons.md",
        Lg("1.1") * B(-28, 31, 4, 120) * (1 - 0.55 * B(8, 30, 40, 84)) * (1 - 0.7 * B(-36, -12, 52, 72))
        * (1 - 0.6 * SEAB * np.maximum(ISL, 0.7 * CO)) + 0.3 * Lg("25") + 0.15 * Lg("10") * B(4, 22, 80, 112),
        people={"Alakapkhē": 0.08, "Pumiin": 0.2, "Khemguli": 0.2}, state={17: 1.3})
    add("well", "Kantsit", "the Common Well", 22, Wd + "well.md",
        G(13, 66, 800) * (Lg("1") + Lg("7") + 0.3) + 0.010 * U * EK + 0.004 * U, cap=0.7)
    add("ground", "Hildō", "the Ground", 45, Wd + "ground.md",
        SEAB * (1 - G(-6, 14, 420)) * (np.maximum(ISL, CO) + Lg("1.3") + Lg("34") + Lg("1.7") + 0.3 * Lg("56")),
        people={"Hanëkhē": 0.3}, state={12: 1.2})
    add("storm", "Sōkhwan", "the Storm's Own", 12, Wd + "storm.md",
        G(-6, 14, 420) + 0.14 * CO * B(-28, 22, -8, 66), cap=None)
    # ---- the trading and wandering faiths ----------------------------------------------------
    add("shown", "Rettsirarë", "the Shown", 110, Wd + "shown.md",
        B(-9, 17, -122, -52) * (0.30 + 0.70 * U)
        + 0.5 * B(-48, -9, -62, -40) * (0.2 + 0.8 * U) + 0.5 * PT * B(-46, 6, -40, -14)
        + 4.0 * B(-16, 36, -10, 56) * (0.25 + 0.75 * U)
        + U * EK * (0.40 + 0.5 * B(20, 60, -8, 95)) + 0.03 * EK + 0.15 * U * Lg("7") + 0.35 * Lg("24") * (0.4 + 0.6 * U)
        + 0.25 * Lg("8") * (0.3 + 0.7 * U),
        others=0.12, people={"Hirkhē": 0.35, "Hunkhē": 0.25}, state={27: 2.6, 15: 1.3, 57: 1.5}, kind="town", cap=0.8)
    add("holsel", "Holsël", "the Reunion", 60, Wd + "holsel.md",
        G(-4.7, -41.1, 450) + POL(77) + 0.22 * np.maximum(PT, 0.5 * U) * BES
        + POL(2) * (0.2 + 0.6 * np.maximum(PT, 0.6 * U)) + EK * (0.30 * PT + 0.16 * U)
        * (1 - 0.8 * POL(1) * (1 - w.coast)),                        # Nuhmise bans it inland (mothers.md)
        kind="town", cap=0.75)
    add("wislakhu", "Wīslakhu", "the Ending", 45, Wd + "wislakhu.md",
        (0.10 + 0.5 * U + 0.25 * FR) * B(-50, 26, 55, 165) + (0.05 + 0.3 * U + 0.1 * FR) * EK
        + (0.05 + 0.3 * U + 0.1 * FR) * BES + 0.2 * PT * (1 - EK) * (1 - BES),
        kind="town", cap=0.30, sigma=0.6)
    # ---- south-west Ēkudō: the Feud -----------------------------------------------------------
    add("sukdan", "Sukdan", "the Feud", 70, T + "feud.md",
        Lg("6") * (0.5 + 0.5 * CO) * (1 - 0.7 * POL(9)) + 0.3 * Lg("4") * B(-52, -24, 68, 96) * CO,
        state={26: 1.4, 34: 1.5, 28: 1.2, 32: 1.2})
    add("okhtsot", "Okhtsot", "the Knife", 35, T + "feud.md",
        1.5 * POL(9) + 0.5 * G(-13, 80, 650) * (Lg("6") + Lg("1.1") + 0.1), state={9: 2.0, 40: 1.3, 50: 1.3, 86: 1.5})
    add("moonlovers", "Daninri Nalnwë", "the Moon's Lovers", 8, T + "feud.md",
        Lg("6") * CO * (0.3 + 0.7 * PT), cap=0.25, sigma=0.7)
    add("crowns", "Lēn", "the Crowns and the Line", 30, Wd + "crowns-line.md", own={"Alakapkhē": 1.0}, kind="people")
    # ---- south and south-east Ēkudō ------------------------------------------------------------
    add("path", "Durulakhu", "the Path", 75, Wd + "path.md",
        Lg("4.1") + 0.5 * Lg("4.4") * (1 - COILK * 0.6) + 0.5 * Lg("4.6") + 0.6 * Lg("4.8") + 0.3 * Lg("6.4") + 0.3 * Lg("41"),
        state={2: 1.2})
    add("hands", "Pakhwan", "the Hands", 95, Wd + "hands.md",
        Lg("4.2") + Lg("4.5") + Lg("12.1") + Lg("12.4") + Lg("12.5") + 0.6 * Lg("4.7") + 0.5 * Lg("12.8")
        + 0.4 * Lg("12.3") + 0.4 * Lg("12.7") + 0.3 * Lg("4.3") * (1 - COILK * 0.7),
        people={"Hittup": 0.05, "Dalkhē": 0.15, "Oruinkhē": 0.1, "Watsipik": 0.1}, state={5: 1.7})
    add("longmessage", "Lam Khorar", "the Long Message", 20, Wd + "long-message.md", own={"Hittup": 1.0}, kind="people")
    add("coil", "Tsapnu Gulikol", "the Coil That Holds; the Gulikhē keep Soparhap with it", 145, Wd + "coil.md",
        COILK * (0.3 + gul) * (Lg("4.3") + Lg("12.2") + Lg("25") + Lg("18.2") + Lg("4.4") + Lg("12.6") + 0.5 * Lg("4.6")
                               + 0.3 * Lg("1.1") + 0.2 * Lg("14") + 0.15),
        own={"Gulikhē": 1.0}, own_field=0.03 + 0.97 * COILK,
        people={"Nahkhē": 0.15, "Hittup": 0.05, "Dōhak": 0.2, "Lomep": 0.2}, state={8: 1.5, 16: 1.6, 20: 1.3, 37: 1.3})
    add("stillwater", "Soparhap", "the Still Water, kept alone", 6, Wd + "still-water.md",
        own={"Gulikhē": 1.0}, own_field=1.0 - 0.97 * COILK, kind="people")
    add("twofaces", "Rō Rānka", "the Two Faces", 5, Wd + "two-faces.md", own={"Tsutkhē": 1.0},
        own_field=EK * (0.25 + 0.75 * (1 - w.iso)), kind="people")
    add("homesick", "Wōntsap", "the Homesick Sea", 1.6, Wd + "homesick-sea.md",
        G(float(w.lat[sea]), float(w.lon[sea]), 300), others=0.0, sigma=0.2)
    # ---- Bēsadō ------------------------------------------------------------------------------------
    add("riverroad", "Orduru", "the River Road", 90, Wd + "river-road.md",
        Lg("2.1") * B(-15, 21, -130, -84),
        people={"Nukhkhē": 0.08, "Hanëinkhē": 0.08, "Oruinkhē": 0.15}, state={10: 1.5, 25: 1.5, 15: 1.2, 24: 1.2, 11: 1.2})
    add("becoming", "Tsutlakhu", "the Becoming", 85, Wd + "becoming.md",
        B(-17, 10, -93, -37) * (Lg("8.1") + Lg("1.4") + 0.5 * Lg("1.2") + 0.15 * Lg("2.1.2") + 0.25),
        people={"Hunkhē": 0.18, "Hirkhē": 0.2, "Nukhkhē": 0.1}, state={27: 1.2})
    add("twogrounds", "Rō Dōka", "the Two Grounds", 45, Wd + "two-grounds.md",
        Lg("15") + 0.3 * Lg("89"), people={"Talkhē": 0.06, "Senahip": 0.2}, state={14: 1.2})
    add("warmhouse", "Hir Sota", "the Warm House", 100, Wd + "warm-house.md",
        Lg("13") + Lg("20") + 0.8 * Lg("1.2") * B(-52, -8, -62, -8) + Lg("37") + 0.5 * Lg("2.4") + 0.5 * Lg("2.3")
        + 0.22 * w.colonies("warmhouse", (-50, 60, -170, 175), 9),
        people={"Hirkhē": 0.1, "Yappakhkhē": 0.08})
    add("siege", "Koltsap", "the Siege", 35, Wd + "siege.md",
        CO * B(-50, -8, -36, -10) + ISL * B(-72, -28, -70, 70) + 0.015 * PT * B(-52, 66, -40, 178)
        + 0.12 * w.colonies("siege", (-50, 66, -30, 178), 8, 150) * (1 - 0.9 * w.violet), cap=0.85)
    add("rim", "Okhkol", "the Rim", 0.4, Wd + "wraths-rim.md", G(-21, -23, 110), others=0.0, sigma=0.2)
    add("briefgods", "Pātar Harë", "the Brief Gods", 56, Wd + "brief-gods.md", own={"Nukhkhē": 1.0}, kind="people")
    add("kin", "Hiroruhol", "the Mountains' Kin", 45, Wd + "mountains-kin.md",
        np.clip(P("Hirkhē") * 1.5, 0, 1), own={"Hirkhē": 1.0}, people={"Humans": 0.05}, others=0.0)
    add("winds", "Hūlëri Lakhu", "the Winds", 38, Wd + "winds.md",
        np.clip(P("Hunkhē") * 1.5, 0, 1), own={"Hunkhē": 1.0}, people={"Humans": 0.05}, others=0.0)
    add("shafts", "Darwimri Lakhu", "the Shafts", 15, Wd + "shafts.md", own={"Hanëinkhē": 1.0}, kind="people")
    add("growing", "Bils", "the Growing", 7.5, Wd + "growing.md", own={"Talkhē": 1.0}, kind="people")
    # ---- Selidō --------------------------------------------------------------------------------------
    add("winter", "Kumdirnu", "the One Who Comes in Winter", 120, Wd + "winter.md",
        B(-75, -17, -172, -100) * (Lg("5") + Lg("2.2") + Lg("27") + 0.6 * Lg("29") + 0.25),
        people={"Galkhē": 0.15, "Hartsapkhē": 0.1, "Gawikhē": 0.1})
    # ---- peoples whose religions are not written yet ---------------------------------------------------
    written = set()
    for f in F:
        written.update(f["own"])
    for nm in w.pnames:
        if nm == "Humans" or nm in written - {"Berkapkhē", "Tsutkhē"}:
            continue
        if nm == "Berkapkhē":
            add("ways-berkapkhe", "Other Berkapkhē ways", "not yet written", 30, None,
                own={nm: 1.0}, own_field=1.0 - 0.5 * np.maximum(POL(19, 21), B(36, 60, 10, 42)), kind="unwritten")
        elif nm == "Tsutkhē":
            add("ways-tsutkhe", "Folk ways of the other Tsutkhē kinds", "not yet written", None, None,
                own={nm: 1.0}, kind="unwritten")
        else:
            add("ways-" + nm.lower(), f"{nm} ways", "not yet written", None, None, own={nm: 1.0}, kind="unwritten")
    return F, dict(lat=float(w.lat[sea]), lon=float(w.lon[sea]))


def _colours(w, dom, followers, kinds):
    """One colour per faith, chosen so that faiths that border each other differ clearly."""
    import colorsys
    nf = len(followers)
    nb = {}
    a, b = dom[w.ea], dom[w.eb]
    ok = (a >= 0) & (b >= 0) & (a != b) & (a < nf) & (b < nf)
    for x, y in set(zip(a[ok].tolist(), b[ok].tolist())):
        nb.setdefault(x, set()).add(y)
        nb.setdefault(y, set()).add(x)
    cand = np.array([colorsys.hsv_to_rgb(h / 24, s_, v) for s_, v in ((0.62, 0.90), (0.38, 0.96), (0.80, 0.70), (0.50, 0.62))
                     for h in range(24)], np.float32)
    out = np.full((nf, 3), 0.55, np.float32)
    done = np.zeros(nf, bool)
    free = set(range(len(cand)))
    for k in np.argsort(-np.asarray(followers)):
        if kinds[k] == "unwritten":
            continue
        near = [out[j] for j in nb.get(int(k), ()) if done[j]]
        used = [out[j] for j in range(nf) if done[j]]
        pool = sorted(free)
        def score(ci):
            dn = min([float(((cand[ci] - x) ** 2).sum()) for x in near] or [3.0])
            du = min([float(((cand[ci] - x) ** 2).sum()) for x in used] or [3.0])
            return dn + 0.35 * du
        best = max(pool, key=score)
        free.discard(best)
        out[k] = cand[best]
        done[k] = True
    g = 0
    for k in range(nf):                     # unwritten ways: muted earth tones
        if kinds[k] == "unwritten":
            out[k] = (0.52 + 0.06 * (g % 3), 0.50 + 0.05 * (g % 4), 0.44 + 0.05 * (g % 2))
            g += 1
    return ["#%02x%02x%02x" % tuple(int(round(float(c) * 255)) for c in row) for row in out]


def run(n: int = 2048) -> dict:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    w = World()
    F, sea = faiths(w)
    NF, NR = len(F), w.n
    rng = np.random.default_rng(SEED)
    npol = int(w.polity.max()) + 1
    # ---- each faith's field over the regions, for people who are not its own ----------------
    field = np.zeros((NF, NR), np.float32)
    for k, f in enumerate(F):
        if f["field"] is None:
            continue
        v = np.clip(np.asarray(f["field"], np.float32), 0, None)
        v /= max(float(v.max()), 1e-9)
        z = w.smooth(rng.standard_normal(NR).astype(np.float32), 5)        # patchy strength
        z = (z - z.mean()) / max(float(z.std()), 1e-9)
        v = v * np.exp(f["sigma"] * z)
        pm = np.ones(npol + 1, np.float32)                                  # states tilt the balance
        for p in range(npol):
            pm[p] = np.exp(0.40 * _hashn(SEED, f["key"], "state", p))
        for code, mult in f["state"].items():
            if code - 1 < npol:
                pm[code - 1] = mult
        v = v * pm[np.where(w.polity >= 0, w.polity, npol)]
        v = w.smooth(v, 2) if f["kind"] != "town" else 0.7 * v + 0.3 * w.smooth(v, 1)
        field[k] = np.clip(v, 0, None)
    # ---- people by region; the weight of local tradition ------------------------------------
    N = w.pshare.astype(np.float64) * w.pop[None, :]                        # (peoples, regions)
    folk_h = 0.02 + 0.60 * w.iso ** 1.6
    A = []                                                                   # per people: regions, affinity (faiths x regions)
    for p, nm in enumerate(w.pnames):
        idx = np.flatnonzero(N[p] > 0.5)
        a = np.zeros((NF, len(idx)), np.float32)
        for k, f in enumerate(F):
            if nm in f["own"]:
                of = f["own_field"]
                a[k] = f["own"][nm] * (1.0 if of is None else np.asarray(of, np.float32)[idx])
            elif f["field"] is not None:
                aff = f["people"].get(nm, 1.0 if nm == "Humans" else f["others"])
                if nm == "Humans" and f["own"] and "Humans" not in f["people"]:
                    aff = 1.0 if f["key"] == "coil" else 0.0
                if aff:
                    a[k] = aff * field[k, idx]
        fs = folk_h[idx] if nm == "Humans" else 0.5 * folk_h[idx]
        if nm == "Tsutkhē":
            fs = np.full(len(idx), 0.05, np.float32)
        A.append((idx, a, fs.astype(np.float32)))
    caps = np.array([f["cap"] if f["cap"] else 1.0 for f in F], np.float32)

    def shares_of(c):
        out = []
        for idx, a, fs in A:
            wgt = a * c[:, None]
            tot = wgt.sum(0) + EPS
            capped = caps[:, None] < 1.0
            lim = caps[:, None] / np.maximum(1 - caps[:, None], 1e-6) * (tot[None, :] - wgt)
            wgt = np.where(capped & (wgt > lim), lim, wgt)
            tot = wgt.sum(0) + EPS
            out.append(wgt / tot[None, :] * (1 - fs)[None, :])
        return out

    def totals(sh):
        t = np.zeros(NF)
        for p, ((idx, _, _), s) in enumerate(zip(A, sh)):
            t += (s * N[p, idx][None, :]).sum(1)
        return t

    target = np.array([STEER.get(f["key"], f["target"] or 0.0) * 1e6 for f in F])
    c = np.ones(NF, np.float32)
    for it in range(45):
        tt = totals(shares_of(c))
        adj = np.where(target > 0, np.clip((target / np.maximum(tt, 1.0)) ** 0.6, 0.6, 1.7), 1.0)
        c = np.clip(c * adj, 0.12, 14.0).astype(np.float32)
    sh = shares_of(c)
    # ---- back to shares of each region's people ----------------------------------------------
    share = np.zeros((NR, NF), np.float64)
    for p, ((idx, _, _), s) in enumerate(zip(A, sh)):
        share[idx] += (s * N[p, idx][None, :]).T
    lived = w.pop > 0
    share[lived] /= w.pop[lived, None]
    share = np.clip(share, 0, 1)
    local = np.clip(1 - share.sum(1), 0, 1)
    followers = (share * w.pop[:, None]).sum(0)
    dom = np.where(lived, np.where(share.max(1) >= local, share.argmax(1), NF), -1).astype(np.int16)
    np.save(OUT / "share.npy", share.astype(np.float16))
    np.save(OUT / "dominant.npy", dom)
    np.save(OUT / "local.npy", local.astype(np.float16))
    # ---- tables ----------------------------------------------------------------------------------
    labels = [f"{f['name']} ({f['gloss']})" for f in F] + [LOCAL]
    rows = []
    full = np.c_[share, local]
    for r in range(NR):
        if not lived[r]:
            rows.append([])
            continue
        v = full[r]
        top = np.argsort(-v)[:6]
        rows.append([[int(i), round(float(v[i]) * 100, 1)] for i in top if v[i] >= 0.005])
    (OUT / "region_faiths.json").write_text(json.dumps({"traditions": labels, "regions": rows}, ensure_ascii=False,
                                                       separators=(",", ":")))
    cont = {int(w.big[0]): "Ēkudō", int(w.big[1]): "Bēsadō", int(w.big[2]): "Selidō", int(w.big[3]): "Nuzudō"}
    cname = np.array([cont.get(int(k), "islands") for k in w.landmass])
    meta = []
    for k, f in enumerate(F):
        m = share[:, k] * w.pop
        byp = {}
        for p, ((idx, _, _), s) in enumerate(zip(A, sh)):
            v = float((s[k] * N[p, idx]).sum())
            if v >= 0.005 * max(followers[k], 1):
                byp[w.pnames[p]] = round(v / max(followers[k], 1), 3)
        pol_tot = np.bincount(np.where(w.polity >= 0, w.polity, npol), m, npol + 1)
        ptop = [int(i) + 1 for i in np.argsort(-pol_tot[:npol])[:6] if pol_tot[i] >= 0.02 * max(followers[k], 1)]
        meta.append({
            "key": f["key"], "name": f["name"], "gloss": f["gloss"], "label": labels[k], "kind": f["kind"],
            "source": f["source"], "stated_followers": int(f["target"] * 1e6) if f["target"] else None,
            "followers": int(followers[k]), "strength": round(float(c[k]), 3),
            "regions_largest": int((dom == k).sum()),
            "regions_present": int((share[:, k] >= 0.02).sum()),
            "followers_where_largest": int(m[dom == k].sum()),
            "by_people": dict(sorted(byp.items(), key=lambda t: -t[1])),
            "by_continent": {cn: round(float(m[cname == cn].sum() / max(followers[k], 1)), 3)
                             for cn in ("Ēkudō", "Bēsadō", "Selidō", "Nuzudō", "islands")},
            "states_most_followers": ptop,
            "in_stateless_land": round(float(pol_tot[npol] / max(followers[k], 1)), 3),
        })
    for m_, col in zip(meta, _colours(w, dom, followers, [f["kind"] for f in F])):
        m_["color"] = col
    (OUT / "faiths.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    stats = {"faiths": NF, "written": sum(1 for f in F if f["kind"] != "unwritten"),
             "population": int(w.pop.sum()), "local_traditions": int((local * w.pop).sum()),
             "local_share": round(float((local * w.pop).sum() / w.pop.sum()), 3),
             "salt_sea_of_the_away": sea, "seconds": round(time.time() - t0, 1)}
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1))
    return stats
