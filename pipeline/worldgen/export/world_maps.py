"""Four flat world maps for review: peoples, language families, religions and states.

    python -m worldgen.export.world_maps            # writes planning/maps/world-*.png

Each map colours every region by its largest group.  Diagonal stripes in a second colour
mark regions where a second group holds a quarter or more, so mixed country shows as mixed.
Names are placeholders (Family N, State N) until the states are worked through.
"""
from __future__ import annotations

import colorsys
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .. import sphere
from ..planet import BUILD, ROOT

ST = BUILD / "stages"
OUT = ROOT / "planning" / "maps"
W = 4800
LAT_TOP, LAT_BOT = 78.0, -70.0
SEA = (214, 228, 238)
EMPTY = (238, 236, 228)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _font(size, bold=False):
    try:
        return ImageFont.truetype(FONT_B if bold else FONT, size)
    except OSError:
        return ImageFont.load_default()


def _palette(n, nb, seed=3):
    """Distinct colours; neighbours are pushed apart."""
    cand = np.array([colorsys.hsv_to_rgb(h / 30, s_, v) for s_, v in ((0.60, 0.92), (0.36, 0.97), (0.80, 0.72), (0.50, 0.60))
                     for h in range(30)], np.float32)
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 3), np.float32)
    done = np.zeros(n, bool)
    used = np.zeros(len(cand), np.int32)
    for i in range(n):
        near = [out[j] for j in nb.get(i, ()) if done[j]]
        d = np.min([((cand - c) ** 2).sum(1) for c in near], 0) if near else np.ones(len(cand))
        k = int(np.argmax(d - 0.25 * used + 0.02 * rng.random(len(cand))))
        out[i] = cand[k]
        used[k] += 1
        done[i] = True
    return (out * 255).astype(np.uint8)


class Canvas:
    def __init__(self):
        self.reg = sphere.cube_to_equirect_nearest(np.load(ST / "s10" / "regions.npy"), W)
        h = self.reg.shape[0]
        self.y0 = int((90 - LAT_TOP) / 180 * h)
        self.y1 = int((90 - LAT_BOT) / 180 * h)
        self.reg = self.reg[self.y0:self.y1]
        R = json.loads((ST / "s10" / "regions.json").read_text())
        self.n = len(R)
        self.lat = np.array([r["lat"] for r in R])
        self.lon = np.array([r["lon"] for r in R])
        self.pop = np.array([r["pop"] for r in R], float)
        E = json.loads((ST / "s10" / "edges.json").read_text())
        self.ea = np.array([e["a"] for e in E])
        self.eb = np.array([e["b"] for e in E])
        self.ri = np.where(self.reg >= 0, self.reg, self.n)
        yy, xx = np.indices(self.reg.shape, dtype=np.int32)
        self.stripe = ((xx + yy) % 9) < 3
        self.hatch = ((xx - yy) % 8) < 2

    def xy(self, lat, lon):
        return (lon + 180) / 360 * W, (90 - lat) / 180 * (W / 2) - self.y0

    def neighbours(self, lab):
        a, b = lab[self.ea], lab[self.eb]
        ok = (a >= 0) & (b >= 0) & (a != b)
        nb = {}
        for x, y in set(zip(a[ok].tolist(), b[ok].tolist())):
            nb.setdefault(x, set()).add(y)
            nb.setdefault(y, set()).add(x)
        return nb

    def edges(self, lab):
        e = np.zeros(lab.shape, bool)
        e[:, 1:] |= lab[:, 1:] != lab[:, :-1]
        e[1:] |= lab[1:] != lab[:-1]
        return e

    def paint(self, first, col, second=None, s2=None, edge=(40, 40, 40), min2=0.25):
        """first/second: label per region (-1 none); col: (labels, 3)."""
        land = self.reg >= 0
        img = np.empty(self.reg.shape + (3,), np.uint8)
        img[:] = SEA
        img[land] = EMPTY
        f1 = np.r_[first, -1][self.ri]
        on = f1 >= 0
        img[on] = col[f1[on]]
        if second is not None:
            f2 = np.r_[second, -1][self.ri]
            v2 = np.r_[s2, 0][self.ri]
            m = on & (f2 >= 0) & (v2 >= min2) & self.stripe
            img[m] = col[f2[m]]
        coast = self.edges(land.astype(np.int8))
        e = self.edges(f1) & land
        img[e] = (np.array(edge) * 0.55 + img[e] * 0.45).astype(np.uint8)
        img[coast] = (70, 80, 95)
        return img

    def centres(self, lab, weight, min_pop):
        """A label point for each group: the population-weighted centre of its largest patch,
        taken roughly (the region nearest the weighted mean among its strongest regions)."""
        out = {}
        for k in np.unique(lab[lab >= 0]):
            m = np.flatnonzero(lab == k)
            wt = weight[m]
            if wt.sum() < min_pop:
                continue
            la = np.average(self.lat[m], weights=wt)
            x = np.average(np.cos(np.radians(self.lon[m])), weights=wt)
            y = np.average(np.sin(np.radians(self.lon[m])), weights=wt)
            lo = np.degrees(np.arctan2(y, x))
            d = (self.lat[m] - la) ** 2 + (((self.lon[m] - lo + 180) % 360 - 180) * np.cos(np.radians(la))) ** 2
            j = m[np.argmin(d)]
            out[int(k)] = (float(self.lat[j]), float(self.lon[j]), float(wt.sum()))
        return out


def _finish(cv, img, title, sub, labels, legend, path, cols=4, label_size=20):
    """Add number labels on the map, a title and a legend panel underneath."""
    h, w = img.shape[:2]
    rows = (len(legend) + cols - 1) // cols
    lh = 34
    panel = 150 + rows * lh + 30
    im = Image.new("RGB", (w, h + panel), (250, 249, 245))
    im.paste(Image.fromarray(img), (0, 0))
    d = ImageDraw.Draw(im)
    f = _font(label_size, True)
    for txt, lat, lon in labels:
        x, y = cv.xy(lat, lon)
        tw = d.textlength(txt, font=f)
        d.text((x - tw / 2, y - label_size / 2), txt, font=f, fill=(15, 15, 15), stroke_width=3, stroke_fill=(255, 255, 255))
    d.text((40, h + 22), title, font=_font(46, True), fill=(20, 20, 20))
    d.text((40, h + 84), sub, font=_font(24), fill=(70, 70, 70))
    f2 = _font(22)
    cw = (w - 80) // cols
    for i, (txt, c) in enumerate(legend):
        cx = 40 + (i // rows) * cw
        cy = h + 140 + (i % rows) * lh
        if c is not None:
            d.rectangle([cx, cy + 3, cx + 34, cy + 25], fill=tuple(int(v) for v in c), outline=(60, 60, 60))
        d.text((cx + 46, cy), txt, font=f2, fill=(25, 25, 25))
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)
    return path


def _top2(M):
    """M: (groups, regions) shares -> first, second labels and their shares."""
    o = np.argsort(-M, 0)
    f, s = o[0], o[1]
    v1 = np.take_along_axis(M, f[None], 0)[0]
    v2 = np.take_along_axis(M, s[None], 0)[0]
    return f, s, v1, v2


def mil(x):
    return f"{x / 1e6:.0f}M" if x >= 1.5e6 else f"{x / 1e6:.1f}M"


def peoples(cv):
    S = np.load(ST / "s15" / "shares.npy").astype(np.float32)
    names = json.loads((ST / "s15" / "regions_top.json").read_text())["names"]
    f, s, v1, v2 = _top2(S)
    lived = cv.pop > 0
    f = np.where(lived, f, -1)
    tot = (S * cv.pop[None]).sum(1)
    col = _palette(len(names), cv.neighbours(f), 4)
    col[0] = (226, 214, 186)                                    # humans: a quiet ground colour
    img = cv.paint(f, col, s, v2)
    order = np.argsort(-tot)
    num = {int(k): i + 1 for i, k in enumerate(order)}
    cen = cv.centres(f, cv.pop, 2.5e5)
    labels = [(str(num[k]), la, lo) for k, (la, lo, _) in cen.items() if k != 0]
    legend = [(f"{num[int(k)]}  {names[k]}: {mil(tot[k])}", col[k]) for k in order]
    legend.append(("striped: a second people is a quarter or more of the region", None))
    return _finish(cv, img, "Peoples", "Largest people in each region, after the migrations (Stage 15). "
                   "Numbers mark the lands where a people other than humans is the largest.",
                   labels, legend, OUT / "world-peoples.png", cols=5)


def languages(cv):
    L = json.loads((ST / "s15" / "region_langs.json").read_text().replace("Vēsadō", "Bēsadō"))
    nf = len(L["families"])
    first = np.full(cv.n, -1)
    second = np.full(cv.n, -1)
    v2 = np.zeros(cv.n)
    tot = np.zeros(nf)
    for r, row in enumerate(L["regions"]):
        acc = {}
        for fam, _, pc in row:
            acc[fam] = acc.get(fam, 0) + pc
            tot[fam] += pc / 100 * cv.pop[r]
        if acc:
            o = sorted(acc.items(), key=lambda t: -t[1])
            first[r] = o[0][0]
            if len(o) > 1:
                second[r] = o[1][0]
                v2[r] = o[1][1] / 100
    col = _palette(nf, cv.neighbours(first), 9)
    img = cv.paint(first, col, second, v2)
    cen = cv.centres(first, cv.pop, 6e5)
    labels = [(str(k + 1), la, lo) for k, (la, lo, _) in cen.items()]
    order = np.argsort(-tot)[:60]
    legend = [(f"{k + 1}  {L['families'][k].split('(', 1)[1].rstrip(')')}: {mil(tot[k])}", col[k]) for k in order]
    legend.append((f"and {nf - 60} smaller families and isolates (numbered on the map where they are the largest)", None))
    legend.append(("striped: a second family is spoken by a quarter or more", None))
    return _finish(cv, img, "Language families", "Largest language family in each region (Stage 15). "
                   "Numbers are the placeholder family numbers; the words describe who carried the family and where it began.",
                   labels, legend, OUT / "world-languages.png", cols=4, label_size=18)


def religions(cv):
    fa = json.loads((ST / "s16" / "faiths.json").read_text())
    share = np.load(ST / "s16" / "share.npy").astype(np.float32)
    local = np.load(ST / "s16" / "local.npy").astype(np.float32)
    M = np.c_[share, local].T
    nf = len(fa)
    f, s, v1, v2 = _top2(M)
    lived = cv.pop > 0
    f = np.where(lived, f, -1)
    col = np.array([[int(x["color"][k:k + 2], 16) for k in (1, 3, 5)] for x in fa] + [[205, 200, 184]], np.uint8)
    img = cv.paint(f, col, s, v2)
    written = sorted((k for k in range(nf) if fa[k]["kind"] != "unwritten"), key=lambda k: -fa[k]["followers"])
    num = {k: i + 1 for i, k in enumerate(written)}
    cen = cv.centres(f, cv.pop, 3e5)
    labels = [(str(num[k]), la, lo) for k, (la, lo, _) in cen.items() if k in num]
    legend = [(f"{num[k]}  {fa[k]['name']} ({fa[k]['gloss'].split(';')[0]}): {mil(fa[k]['followers'])}", col[k]) for k in written]
    unw = sum(x["followers"] for x in fa if x["kind"] == "unwritten")
    legend.append((f"Ways of peoples whose religions are not written yet: {mil(unw)}", (140, 134, 116)))
    legend.append((f"Local traditions: {mil(float((local * cv.pop).sum()))}", col[nf]))
    legend.append(("striped: a second religion holds a quarter or more", None))
    return _finish(cv, img, "Religions", "Largest religion in each region (Stage 16), by main allegiance. "
                   "Town and trade faiths are rarely the largest anywhere, so their numbers are larger than their colour on the map.",
                   labels, legend, OUT / "world-religions.png", cols=4)


def states(cv):
    pid = np.load(ST / "s14" / "polity.npy")
    zone = np.load(ST / "s14" / "zone.npy")
    po = json.loads((ST / "s14" / "polities.json").read_text())
    col = _palette(len(po), cv.neighbours(pid), 12)
    img = cv.paint(pid, col, edge=(10, 10, 10))
    zl = np.r_[zone, -1][cv.ri]
    pl = np.r_[pid, -1][cv.ri]
    m = (zl >= 0) & (pl < 0) & cv.hatch
    img[m] = (150, 150, 150)
    cen = cv.centres(pid, cv.pop, 0)
    labels = [(str(po[k]["code"]), la, lo) for k, (la, lo, _) in cen.items()]
    held = float(cv.pop[pid >= 0].sum())
    legend = [(f"{len(po)} states, numbered from the most populous (State 1) down; boundaries only, no details yet", None),
              (f"States hold {mil(held)} of {mil(float(cv.pop.sum()))} people", None),
              ("hatched: patchwork zones of many small states", (150, 150, 150)),
              ("plain land: stateless (bands, villages, wilderness)", EMPTY)]
    return _finish(cv, img, "States", "Boundaries of the states (Stage 14), with placeholder numbers.",
                   labels, legend, OUT / "world-states.png", cols=2, label_size=17)


def main():
    cv = Canvas()
    for fn in (peoples, languages, religions, states):
        print(fn(cv))


if __name__ == "__main__":
    main()
