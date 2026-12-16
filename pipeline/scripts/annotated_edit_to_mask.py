"""Turn the author's annotated screenshot into an author mask: black closed outlines
are the new coasts of the islands they surround, a black X removes the island under
it; everything else stays with the generator (magenta)."""
from PIL import Image; import numpy as np
from scipy import ndimage as ndi
import sys; from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'pipeline'))
from worldgen import masks
src = str(ROOT / 'reference/bridging-archipelago-edit-v1.png')
a = np.asarray(Image.open(src).convert('RGB')).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
black = (r + g + b < 200)
land, known = masks.classify(a.astype(np.uint8))
# annotation lines (yellow equator, orange tropics, red line) are not land
ann = ((r > 190) & (b < 160) & (r - b > 70)) | ((r > 170) & (g < 130))
ann = ndi.binary_dilation(ann, iterations=1)
# strokes sit on the coast: take the class of the nearest plain pixel
_, (iy, ix) = ndi.distance_transform_edt(black | ann | ~known, return_indices=True)
land = land[iy, ix]
slab, ns = ndi.label(black)
objs = ndi.find_objects(slab)
xs = [i + 1 for i, o in enumerate(objs) if not (ndi.binary_fill_holes(slab[o] == i + 1) & ~(slab[o] == i + 1)).any()]
print('X strokes', xs)
filled = ndi.binary_fill_holes(black & ~np.isin(slab, xs))
llab, nl = ndi.label(land)
H, W = land.shape
zone = np.zeros((H, W), bool); newland = np.zeros((H, W), bool); edited = set()
olab, no = ndi.label(filled)
for i in range(1, no + 1):
    f = olab == i
    t = np.unique(llab[f & land]); t = t[t > 0]
    edited.update(t.tolist())
    zone |= ndi.binary_dilation(f | np.isin(llab, t), iterations=7)
    newland |= f
for s in xs:
    m = np.zeros((H, W), bool); m[objs[s - 1]] = True      # everything under the X's footprint
    t = np.unique(llab[m & land]); t = t[t > 0]
    edited.update(t.tolist())
    zone |= ndi.binary_dilation(np.isin(llab, t) | m, iterations=7)
# islands nobody marked stay with the generator, even inside a zone
untouched = land & ~np.isin(llab, list(edited)) & ~newland
zone &= ~ndi.binary_dilation(untouched, iterations=3)
out = np.zeros((H, W, 3), np.uint8); out[:] = (255, 0, 255)
out[zone] = (40, 110, 220); out[zone & newland] = (90, 200, 90)
Image.fromarray(out).save(str(ROOT / 'reference/bridging-archipelago-edit-v1-mask.png'))
print('edited components', sorted(edited), 'zone px', int(zone.sum()), 'new land px', int((zone & newland).sum()))
