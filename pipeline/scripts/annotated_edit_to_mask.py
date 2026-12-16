"""Author's annotated screenshot -> author mask that removes the islands crossed out
with a thick blue X (reference/bridging-archipelago-edit-v2.png).

Only removal: every land body under an X's footprint becomes sea, together with its
shelf. The sea floor there is the open-ocean depth, fading smoothly into the
generated sea floor around it. Islands nobody crossed out, and their shelves, stay
with the generator (magenta). Black outlines and other notes in the image are ignored.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from worldgen import masks  # noqa: E402

SRC = ROOT / "reference/bridging-archipelago-edit-v2.png"
OUT = ROOT / "reference/bridging-archipelago-edit-v2-mask.png"
SHELF_PX = 14            # removed island's shelf reach (~310 km at 22 km/px)
KEEP_PX = 7              # clearance kept around islands that stay

a = np.asarray(Image.open(SRC).convert("RGB")).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
blue = (b > 180) & (r < 90) & (g < 110)
black = r + g + b < 200
ann = ((r > 190) & (b < 160) & (r - b > 70)) | ((r > 170) & (g < 130))   # equator/tropics/red
land, known = masks.classify(a.astype(np.uint8))
unknown = ndi.binary_dilation(blue | black | ann, iterations=1) | ~known
_, (iy, ix) = ndi.distance_transform_edt(unknown, return_indices=True)
land = land[iy, ix]

bl, bn = ndi.label(blue)
bsz = ndi.sum(blue, bl, range(1, bn + 1))
bob = ndi.find_objects(bl)
crosses = [i for i in range(bn) if bsz[i] > 1000]         # thick X strokes, not handwriting
print(f"{len(crosses)} crossed-out islands")

llab, nl = ndi.label(land)
H, W = land.shape
removed = np.zeros((H, W), bool)
for i in crosses:
    m = ndi.binary_dilation(bl == i + 1, iterations=2)     # land under the X's strokes
    t = np.unique(llab[m & land]); t = t[t > 0]
    removed |= np.isin(llab, t)
staying = land & ~removed
zone = ndi.binary_dilation(removed, iterations=SHELF_PX) & ~ndi.binary_dilation(staying, iterations=KEEP_PX)

out = np.zeros((H, W, 3), np.uint8); out[:] = (255, 0, 255)
out[zone] = (40, 110, 220)
Image.fromarray(out).save(OUT)
print(f"removed {int(removed.sum())} px of land; wrote {OUT.relative_to(ROOT)}")
