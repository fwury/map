"""Spherical geometry and the cube-sphere grid used for all T1 world data.

Conventions
-----------
* Unit-sphere Cartesian frame: +x -> (lat 0, lon 0), +y -> (lat 0, lon 90E), +z -> north pole.
* Cube faces (equi-angular gnomonic projection, so cells are close to equal-area):
    0:+x  1:+y  2:-x  3:-y  4:+z (north)  5:-z (south)
  Each face has local coords (a, b) in [-1, 1]; the cube point is
  centre + tan(a*pi/4) * U + tan(b*pi/4) * V.
* A CubeField is an array of shape (6, N, N[, ...]) indexed [face, row(b), col(a)];
  row 0 is b = -1.
"""
from __future__ import annotations

import numpy as np

# face -> (centre, U axis, V axis); chosen so that each face is right-handed
# (U x V = centre) and the four equatorial faces have V pointing north.
_FACES = np.array(
    [
        [[1, 0, 0], [0, 1, 0], [0, 0, 1]],     # 0 +x
        [[0, 1, 0], [-1, 0, 0], [0, 0, 1]],    # 1 +y
        [[-1, 0, 0], [0, -1, 0], [0, 0, 1]],   # 2 -x
        [[0, -1, 0], [1, 0, 0], [0, 0, 1]],    # 3 -y
        [[0, 0, 1], [0, 1, 0], [-1, 0, 0]],    # 4 +z
        [[0, 0, -1], [0, 1, 0], [1, 0, 0]],    # 5 -z
    ],
    dtype=np.float64,
)


def latlon_to_xyz(lat_deg, lon_deg):
    lat = np.radians(lat_deg)
    lon = np.radians(lon_deg)
    c = np.cos(lat)
    return np.stack([c * np.cos(lon), c * np.sin(lon), np.sin(lat)], axis=-1)


def xyz_to_latlon(xyz):
    x, y, z = xyz[..., 0], xyz[..., 1], xyz[..., 2]
    lat = np.degrees(np.arctan2(z, np.hypot(x, y)))
    lon = np.degrees(np.arctan2(y, x))
    return lat, lon


def face_ab_to_xyz(face, a, b):
    """face: int or int array; a, b in [-1, 1]. Returns unit vectors."""
    f = _FACES[face]
    ta = np.tan(np.asarray(a) * np.pi / 4)[..., None]
    tb = np.tan(np.asarray(b) * np.pi / 4)[..., None]
    p = f[..., 0, :] + ta * f[..., 1, :] + tb * f[..., 2, :]
    return p / np.linalg.norm(p, axis=-1, keepdims=True)


def xyz_to_face_ab(xyz):
    """Inverse of face_ab_to_xyz. Returns (face, a, b)."""
    xyz = np.asarray(xyz, dtype=np.float64)
    proj = np.einsum("...k,fk->...f", xyz, _FACES[:, 0, :])  # dot with each face centre
    face = np.argmax(proj, axis=-1)
    f = _FACES[face]
    d = np.take_along_axis(proj, face[..., None], axis=-1)[..., 0]
    u = np.einsum("...k,...k->...", xyz, f[..., 1, :]) / d
    v = np.einsum("...k,...k->...", xyz, f[..., 2, :]) / d
    a = np.arctan(u) * 4 / np.pi
    b = np.arctan(v) * 4 / np.pi
    return face, a, b


def cell_centres(n):
    """Face-local coordinate of cell centres for an N-cell face edge."""
    return (np.arange(n) + 0.5) / n * 2 - 1


def cube_xyz(n):
    """Unit vectors of every cell centre, shape (6, n, n, 3)."""
    c = cell_centres(n)
    a, b = np.meshgrid(c, c)  # rows = b, cols = a
    out = np.empty((6, n, n, 3))
    for f in range(6):
        out[f] = face_ab_to_xyz(f, a, b)
    return out


def cube_latlon(n):
    return xyz_to_latlon(cube_xyz(n))


def cube_cell_area(n, radius=1.0):
    """Approximate area of each cell (same for every face), shape (n, n)."""
    edges = np.linspace(-1, 1, n + 1)
    a, b = np.meshgrid(edges, edges)
    p = face_ab_to_xyz(0, a, b)
    # split each quad into two spherical-ish triangles (planar approx is fine at our n)
    p00, p10, p01, p11 = p[:-1, :-1], p[:-1, 1:], p[1:, :-1], p[1:, 1:]
    t1 = np.linalg.norm(np.cross(p10 - p00, p01 - p00), axis=-1) / 2
    t2 = np.linalg.norm(np.cross(p10 - p11, p01 - p11), axis=-1) / 2
    return (t1 + t2) * radius**2


# ---------------------------------------------------------------- sampling ---

def sample_equirect(img, lat, lon):
    """Bilinear-sample an equirectangular raster (row 0 = +90, col 0 = -180)
    at arbitrary lat/lon arrays. Longitude wraps; latitude clamps."""
    h, w = img.shape[:2]
    x = (np.asarray(lon) + 180.0) / 360.0 * w - 0.5
    y = (90.0 - np.asarray(lat)) / 180.0 * h - 0.5
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx = x - x0
    fy = y - y0
    x1 = (x0 + 1) % w
    x0 = x0 % w
    y1 = np.clip(y0 + 1, 0, h - 1)
    y0 = np.clip(y0, 0, h - 1)
    if img.ndim == 3:
        fx = fx[..., None]
        fy = fy[..., None]
    top = img[y0, x0] * (1 - fx) + img[y0, x1] * fx
    bot = img[y1, x0] * (1 - fx) + img[y1, x1] * fx
    return top * (1 - fy) + bot * fy


def equirect_to_cube(img, n):
    lat, lon = cube_latlon(n)
    return sample_equirect(img.astype(np.float64), lat, lon)


def sample_cube(field, xyz):
    """Bilinear-sample a CubeField at unit vectors xyz (clamped at face edges;
    seams are sub-cell and invisible at export resolution)."""
    n = field.shape[1]
    face, a, b = xyz_to_face_ab(xyz)
    x = (a + 1) / 2 * n - 0.5
    y = (b + 1) / 2 * n - 0.5
    x = np.clip(x, 0, n - 1)
    y = np.clip(y, 0, n - 1)
    x0 = np.minimum(np.floor(x).astype(np.int64), n - 2)
    y0 = np.minimum(np.floor(y).astype(np.int64), n - 2)
    fx = x - x0
    fy = y - y0
    if field.ndim == 4:
        fx = fx[..., None]
        fy = fy[..., None]
    f = field
    top = f[face, y0, x0] * (1 - fx) + f[face, y0, x0 + 1] * fx
    bot = f[face, y0 + 1, x0] * (1 - fx) + f[face, y0 + 1, x0 + 1] * fx
    return top * (1 - fy) + bot * fy


# ------------------------------------------------------------ export warp ---
# The T1 drainage (Stage 4 erosion, Stage 6 routing) runs on the cube grid with
# eight flow directions, so valleys come out as straight N-S / E-W / diagonal legs
# meeting at 45 or 90 degrees.  At export every raster is sampled through one
# smooth displacement field (three octaves, 65 -> 16 km wavelength, a few km
# amplitude, strain kept well below folding), which bends those legs into
# wandering valleys; river vectors and point features get the inverse shift
# (worldgen.run), so everything stays registered.  Off by default: stages that
# resample internally (climate grids) must see the true grid.
_WARP = None


def set_export_warp(amp_km, radius_km, seed, freq=118.0, octaves=3):
    """Enable (amp_km > 0) or disable the export warp."""
    global _WARP
    _WCACHE.clear()
    if not amp_km:
        _WARP = None
        return
    from . import noise
    _WARP = {"amp": amp_km / radius_km, "freq": freq, "oct": octaves, "perm": noise.make_perm(seed)}


def warp_disp(xyz):
    """Tangent displacement (unit-sphere units) of the export warp at unit vectors xyz (..., 3)."""
    from . import noise
    shp = xyz.shape
    p = np.ascontiguousarray(xyz.reshape(-1, 3), dtype=np.float32)
    w = _WARP
    d = np.stack([noise.fbm(p, w["freq"], w["oct"], 2.0, 0.5, off, w["perm"], False) for off in (31.7, 57.3, 83.9)], -1)
    d = d.astype(np.float64) * w["amp"]
    d -= (d * p).sum(-1, keepdims=True) * p                # tangent to the sphere
    return d.reshape(shp)


_WCACHE: dict = {}


def _warped(xyz, key=None):
    """Warped sample positions; cached per equirect row band (key) while the warp is on."""
    if _WARP is None:
        return xyz
    if key is not None and key in _WCACHE:
        return _WCACHE[key]
    q = xyz + warp_disp(xyz)
    q = (q / np.linalg.norm(q, axis=-1, keepdims=True)).astype(np.float32)
    if key is not None:
        _WCACHE[key] = q
    return q


def unwarp_latlon(lat_deg, lon_deg, iters=3):
    """Where a feature at (lat, lon) of the stage grids appears on the warped export."""
    p = latlon_to_xyz(np.asarray(lat_deg, np.float64), np.asarray(lon_deg, np.float64))
    if _WARP is None:
        return lat_deg, lon_deg
    q = p.copy()
    for _ in range(iters):                                  # solve q + d(q) = p
        q = p - warp_disp(q)
        q /= np.linalg.norm(q, axis=-1, keepdims=True)
    return xyz_to_latlon(q)


def cube_to_equirect(field, width, chunk_rows=256):
    """Resample a CubeField onto an equirectangular grid of size (width/2, width)."""
    h = width // 2
    lon = (np.arange(width) + 0.5) / width * 360.0 - 180.0
    extra = field.shape[3:] if field.ndim == 4 else ()
    out = np.empty((h, width) + extra, dtype=np.float32)
    for r0 in range(0, h, chunk_rows):
        r1 = min(h, r0 + chunk_rows)
        lat = 90.0 - (np.arange(r0, r1) + 0.5) / h * 180.0
        la, lo = np.meshgrid(lat, lon, indexing="ij")
        out[r0:r1] = sample_cube(field, _warped(latlon_to_xyz(la, lo), (width, r0, r1)).astype(np.float64))
    return out


def cube_to_equirect_nearest(field, width, chunk_rows=256):
    """Nearest-cell resampling for categorical CubeFields."""
    n = field.shape[1]
    h = width // 2
    lon = (np.arange(width) + 0.5) / width * 360.0 - 180.0
    out = np.empty((h, width), dtype=field.dtype)
    for r0 in range(0, h, chunk_rows):
        r1 = min(h, r0 + chunk_rows)
        lat = 90.0 - (np.arange(r0, r1) + 0.5) / h * 180.0
        la, lo = np.meshgrid(lat, lon, indexing="ij")
        face, a, b = xyz_to_face_ab(_warped(latlon_to_xyz(la, lo), (width, r0, r1)).astype(np.float64))
        x = np.clip(((a + 1) / 2 * n).astype(np.int64), 0, n - 1)
        y = np.clip(((b + 1) / 2 * n).astype(np.int64), 0, n - 1)
        out[r0:r1] = field[face, y, x]
    return out


def cube_label(mask):
    """Connected components of a boolean (6, n, n) cube field, joined across face
    edges (4-connectivity). Returns (labels (6,n,n) int32 with 0 = background,
    count)."""
    from scipy import ndimage as ndi
    six, n, _ = mask.shape
    labels = np.zeros(mask.shape, np.int64)
    off = 0
    for f in range(6):
        lab, k = ndi.label(mask[f])
        labels[f] = np.where(lab > 0, lab + off, 0)
        off += k
    parent = np.arange(off + 1)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    c = cell_centres(n)
    step = 2.0 / n
    edges = []
    for f in range(6):
        # outward neighbours of the four borders: (rows i, cols j, a, b just outside)
        edges.append((f, np.full(n, n - 1), np.arange(n), c, np.full(n, 1 + step / 2)))   # b > 1
        edges.append((f, np.zeros(n, int), np.arange(n), c, np.full(n, -1 - step / 2)))
        edges.append((f, np.arange(n), np.full(n, n - 1), np.full(n, 1 + step / 2), c))   # a > 1
        edges.append((f, np.arange(n), np.zeros(n, int), np.full(n, -1 - step / 2), c))
    for f, ii, jj, a, b in edges:
        p = face_ab_to_xyz(f, a, b)
        g, a2, b2 = xyz_to_face_ab(p)
        j2 = np.clip(np.floor((a2 + 1) / 2 * n), 0, n - 1).astype(int)
        i2 = np.clip(np.floor((b2 + 1) / 2 * n), 0, n - 1).astype(int)
        la = labels[f, ii, jj]
        lb = labels[g, i2, j2]
        for x, y in zip(la[(la > 0) & (lb > 0)], lb[(la > 0) & (lb > 0)]):
            rx, ry = find(x), find(y)
            if rx != ry:
                parent[rx] = ry
    roots = np.array([find(x) for x in range(off + 1)])
    uniq, compact = np.unique(roots, return_inverse=True)
    out = compact[labels].astype(np.int32)   # root of 0 is 0 -> stays 0 (0 is smallest)
    return out, len(uniq) - 1


def cube_edt(mask, pad=16):
    """Distance in cells from every cell to the nearest True cell of a CubeField mask,
    exact up to `pad` cells across face edges (each face is padded with its
    neighbours' cells before the Euclidean distance transform)."""
    from scipy import ndimage as ndi
    mask = np.asarray(mask, bool)
    n = mask.shape[1]
    c = (np.arange(-pad, n + pad) + 0.5) / n * 2 - 1
    a, b = np.meshgrid(c, c)
    out = np.empty(mask.shape, np.float32)
    for f in range(6):
        xyz = face_ab_to_xyz(f, a, b)
        ff, aa, bb = xyz_to_face_ab(xyz)
        ix = np.clip(np.floor((aa + 1) / 2 * n).astype(np.int64), 0, n - 1)
        iy = np.clip(np.floor((bb + 1) / 2 * n).astype(np.int64), 0, n - 1)
        m = mask[ff, iy, ix]
        m[pad:-pad, pad:-pad] = mask[f]
        out[f] = ndi.distance_transform_edt(~m)[pad:-pad, pad:-pad]
    return out


_PADCACHE = {}


def _pad_index(n, pad):
    """Per face (ff, iy, ix) of a face padded by `pad` cells with its neighbours."""
    key = (n, pad)
    if key not in _PADCACHE:
        c = (np.arange(-pad, n + pad) + 0.5) / n * 2 - 1
        a, b = np.meshgrid(c, c)
        idx = []
        for f in range(6):
            ff, aa, bb = xyz_to_face_ab(face_ab_to_xyz(f, a, b))
            ix = np.clip(np.floor((aa + 1) / 2 * n), 0, n - 1).astype(np.int16)
            iy = np.clip(np.floor((bb + 1) / 2 * n), 0, n - 1).astype(np.int16)
            idx.append((ff.astype(np.int8), iy, ix))
        _PADCACHE.clear()
        _PADCACHE[key] = idx
    return _PADCACHE[key]


def cube_filter(field, fn, pad):
    """Apply a 2-D image filter `fn` to each face padded across the seams (no seam
    artefacts for filters reaching up to `pad` cells)."""
    field = np.asarray(field)
    n = field.shape[1]
    out = np.empty(field.shape, np.result_type(field.dtype, np.float32) if field.dtype.kind == "f" else field.dtype)
    for f, (ff, iy, ix) in enumerate(_pad_index(n, pad)):
        m = field[ff, iy, ix]
        out[f] = fn(m)[pad:-pad, pad:-pad]
    return out


def cube_blur(field, sigma):
    """Gaussian blur (sigma in cells) across face seams."""
    from scipy import ndimage as ndi
    pad = int(np.ceil(3 * sigma)) + 1
    return cube_filter(np.asarray(field, np.float32), lambda m: ndi.gaussian_filter(m, sigma), pad)
