"""Turn the author's annotated screenshot into an author mask.

- A closed black outline marks an island to reshape. The outline is only a guide to
  size, shape and orientation: the island used is the best-matching real island shape
  from reference/island-shapes-v1.jpg (whole islands and pieces carved from the big
  ones), tried at every rotation and mirror, so the coast keeps natural detail.
- A black X removes the island under it.
- Everything else stays with the generator (magenta).

The mask is written at 24 px/degree so the borrowed coastlines keep their detail.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from worldgen import masks  # noqa: E402

SRC = ROOT / "reference/bridging-archipelago-edit-v1.png"
SHAPES = ROOT / "reference/island-shapes-v1.jpg"
OUT = ROOT / "reference/bridging-archipelago-edit-v1-mask.png"
# screenshot registration (graticule): lon = LON0 + x / PPD_S, lat = (Y_EQ - y) / PPD_S
LON0, Y_EQ, PPD_S = -74.726, 405.0, 5.957
PPD = 24                                   # output mask resolution
OUT_LON0, OUT_LAT1, OUT_W, OUT_H = -20.0, 15.0, 70 * PPD, 70 * PPD   # lon -20..50, lat 15..-55
NORM = 96                                  # matching raster size
rng = np.random.default_rng(11)

# ------------------------------------------------------------ annotations
a = np.asarray(Image.open(SRC).convert("RGB")).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
black = r + g + b < 200
land, known = masks.classify(a.astype(np.uint8))
ann = ((r > 190) & (b < 160) & (r - b > 70)) | ((r > 170) & (g < 130))   # equator/tropics/red line
ann = ndi.binary_dilation(ann, iterations=1)
_, (iy, ix) = ndi.distance_transform_edt(black | ann | ~known, return_indices=True)
land = land[iy, ix]
slab, ns = ndi.label(black)
objs = ndi.find_objects(slab)
xs = [i + 1 for i, o in enumerate(objs)
      if not (ndi.binary_fill_holes(slab[o] == i + 1) & ~(slab[o] == i + 1)).any()]
filled = ndi.binary_fill_holes(black & ~np.isin(slab, xs))
llab, nl = ndi.label(land)
H, W = land.shape
zone = np.zeros((H, W), bool)
edited = set()
olab, no = ndi.label(filled)
for i in range(1, no + 1):
    f = olab == i
    t = np.unique(llab[f & land]); t = t[t > 0]
    edited.update(t.tolist())
    zone |= ndi.binary_dilation(f | np.isin(llab, t), iterations=7)
for s in xs:
    m = np.zeros((H, W), bool); m[objs[s - 1]] = True      # land anywhere under the X's footprint
    t = np.unique(llab[m & land]); t = t[t > 0]
    edited.update(t.tolist())
    zone |= ndi.binary_dilation(np.isin(llab, t) | (slab == s), iterations=7)
untouched = land & ~np.isin(llab, list(edited)) & ~filled
zone &= ~ndi.binary_dilation(untouched, iterations=3)

# --------------------------------------------------------- shape library
def fbm(shape, scales=(96, 48, 24, 12), gain=0.55):
    out = np.zeros(shape, np.float32); amp = 1.0; tot = 0.0
    for s in scales:
        gg = rng.standard_normal((shape[0] // s + 3, shape[1] // s + 3)).astype(np.float32)
        out += amp * ndi.zoom(gg, s, order=3)[: shape[0], : shape[1]]; tot += amp; amp *= gain
    return out / tot

ref = np.asarray(Image.open(SHAPES).convert("RGB")).astype(int).sum(axis=2) > 660
rl, rn = ndi.label(ref)
rsz = ndi.sum(ref, rl, range(1, rn + 1))
robj = ndi.find_objects(rl)
lib = []
for i in range(rn):
    sl = robj[i]
    if rsz[i] < 300:
        continue
    touches = sl[0].start == 0 or sl[1].start == 0 or sl[0].stop == ref.shape[0] or sl[1].stop == ref.shape[1]
    m = rl[sl] == i + 1
    if not touches:
        lib.append(m)
    if rsz[i] > 20000:   # carve many candidate pieces out of the big islands
        h, w = m.shape
        frame = np.zeros_like(m)   # where the reference image's frame cuts this island
        if sl[0].start == 0: frame[0] = True
        if sl[1].start == 0: frame[:, 0] = True
        if sl[0].stop == ref.shape[0]: frame[-1] = True
        if sl[1].stop == ref.shape[1]: frame[:, -1] = True
        frame = ndi.binary_dilation(frame & m, iterations=3)
        yy, xx = np.mgrid[0:h, 0:w]
        ys, xs_ = np.nonzero(m)
        for _ in range(120):
            k = rng.integers(len(ys)); cy, cx = ys[k], xs_[k]
            r0 = math.exp(rng.uniform(math.log(0.06), math.log(0.45))) * min(h, w)
            ang = rng.uniform(0, math.pi); el = rng.uniform(1.0, 3.0)
            u = ((xx - cx) * math.cos(ang) + (yy - cy) * math.sin(ang)) / (r0 * el)
            v = (-(xx - cx) * math.sin(ang) + (yy - cy) * math.cos(ang)) / r0
            p = m & (np.hypot(u, v) + 0.9 * fbm((h, w)) < 1.0)
            pl, pn = ndi.label(p)
            if pn == 0:
                continue
            ps = ndi.sum(p, pl, range(1, pn + 1)); j = int(np.argmax(ps)) + 1
            q = ndi.binary_fill_holes(pl == j)
            if q.sum() < 800 or (q & frame).any():     # no straight frame-cut coasts
                continue
            o = ndi.find_objects(q.astype(int))[0]
            lib.append(q[o])
print(f"{len(lib)} candidate island shapes")

def normalise(mask, angle=0.0, flip=False):
    """Centre on the centroid, scale to unit area, rotate; raster NORM x NORM."""
    m = mask[:, ::-1] if flip else mask
    cy, cx = ndi.center_of_mass(m)
    s = math.sqrt(m.sum()) / (NORM * 0.42)          # source px per normalised px
    c, si = math.cos(angle), math.sin(angle)
    M = np.array([[c, -si], [si, c]]) * s           # out (row, col) -> in (row, col)
    off = np.array([cy, cx]) - M @ np.array([NORM / 2, NORM / 2])
    return ndi.affine_transform(m.astype(np.float32), M, offset=off, output_shape=(NORM, NORM), order=1) > 0.5

lib_n = [normalise(m) for m in lib]
angles = np.radians(np.arange(0, 360, 6))

def complexity(m):
    """Coast length relative to a circle of the same area (1 = disc; bays and
    peninsulas push it up). Measured on a smoothed copy so pixel noise does not count."""
    sm = ndi.gaussian_filter(m.astype(np.float32), 1.5) > 0.5
    per = (sm & ~ndi.binary_erosion(sm)).sum()
    return per / (2 * math.sqrt(math.pi * sm.sum()))

lib_cx = [complexity(m) for m in lib]

def best_match(target, used, min_px):
    """Among shapes that fit the outline reasonably (IoU near the best fit), take the
    most irregular one: the outline is a guide, the coast should be natural."""
    t = normalise(target)
    fits = []
    for li, m in enumerate(lib):
        if li in used or m.sum() < min_px:
            continue
        top = (-1.0, False, 0.0)
        for flip in (False, True):
            base = normalise(m, 0.0, flip).astype(np.float32)
            for ang in angles:
                rot = ndi.rotate(base, math.degrees(ang), reshape=False, order=0) > 0.5
                iou = (rot & t).sum() / max((rot | t).sum(), 1)
                if iou > top[0]:
                    top = (iou, flip, ang)
        fits.append((top[0], li, top[1], top[2]))
    best_iou = max(f[0] for f in fits)
    ok = [f for f in fits if f[0] >= max(0.6, best_iou - 0.07)]
    iou, li, flip, ang = max(ok, key=lambda f: lib_cx[f[1]] * (0.5 + f[0]))
    return iou, (li, flip, ang)

# ---------------------------------------------------------------- output
out = np.zeros((OUT_H, OUT_W, 3), np.uint8); out[:] = (255, 0, 255)
# screenshot zone -> output grid (nearest)
oy, ox = np.mgrid[0:OUT_H, 0:OUT_W]
lat = OUT_LAT1 - (oy + 0.5) / PPD; lon = OUT_LON0 + (ox + 0.5) / PPD
sy = np.clip(np.round(Y_EQ - lat * PPD_S - 0.5).astype(int), 0, H - 1)
sx = np.clip(np.round((lon - LON0) * PPD_S - 0.5).astype(int), 0, W - 1)
zone_o = zone[sy, sx]
newland = np.zeros((OUT_H, OUT_W), bool)
used = set()
k = PPD / PPD_S                                       # output px per screenshot px
for i in range(1, no + 1):
    f = olab == i
    iou, (li, flip, ang) = best_match(f, used, 0.4 * f.sum() * k * k)
    used.add(li)
    m = lib[li][:, ::-1] if flip else lib[li]
    target_area = f.sum() * k * k
    s = math.sqrt(m.sum() / target_area)              # source px per output px
    cy, cx = ndi.center_of_mass(f)
    tlat = (Y_EQ - cy - 0.5) / PPD_S; tlon = LON0 + (cx + 0.5) / PPD_S
    ty = (OUT_LAT1 - tlat) * PPD; tx = (tlon - OUT_LON0) * PPD
    mcy, mcx = ndi.center_of_mass(m)
    c, si = math.cos(ang), math.sin(ang)
    M = np.array([[c, -si], [si, c]]) * s
    off = np.array([mcy, mcx]) - M @ np.array([ty, tx])
    isl = ndi.affine_transform(m.astype(np.float32), M, offset=off, output_shape=(OUT_H, OUT_W), order=1) > 0.5
    newland |= isl
    zone_o |= ndi.binary_dilation(isl, iterations=12)
    print(f"outline {i}: {int(target_area * (7645 * math.pi / 180 / PPD) ** 2 / 1e3)}k km2, "
          f"shape #{li} mirrored={flip} rot={math.degrees(ang):.0f} IoU={iou:.2f} irregularity={lib_cx[li]:.2f}")
out[zone_o] = (40, 110, 220)
out[zone_o & newland] = (90, 200, 90)
Image.fromarray(out).save(OUT)
print(f"wrote {OUT.relative_to(ROOT)}: lon_left {OUT_LON0}, y_equator {OUT_LAT1 * PPD}, {PPD} px/deg")
