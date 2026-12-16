"""Deterministic 3D gradient noise (Perlin 'improved') evaluated on sphere points.

Noise is sampled in 3D at the unit-sphere position (times frequency), so it is
seamless everywhere on the globe — no projection seams or polar pinching.
"""
from __future__ import annotations

import numpy as np
from numba import njit, prange


def make_perm(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    p = rng.permutation(256).astype(np.int32)
    return np.concatenate([p, p])


@njit(cache=True, inline="always")
def _fade(t):
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


@njit(cache=True, inline="always")
def _grad(h, x, y, z):
    h &= 15
    u = x if h < 8 else y
    if h < 4:
        v = y
    elif h == 12 or h == 14:
        v = x
    else:
        v = z
    return (u if (h & 1) == 0 else -u) + (v if (h & 2) == 0 else -v)


@njit(cache=True)
def perlin3(x, y, z, perm):
    xi = int(np.floor(x)) & 255
    yi = int(np.floor(y)) & 255
    zi = int(np.floor(z)) & 255
    x -= np.floor(x)
    y -= np.floor(y)
    z -= np.floor(z)
    u, v, w = _fade(x), _fade(y), _fade(z)
    a = perm[xi] + yi
    aa = perm[a] + zi
    ab = perm[a + 1] + zi
    b = perm[xi + 1] + yi
    ba = perm[b] + zi
    bb = perm[b + 1] + zi
    x1 = _grad(perm[aa], x, y, z) * (1 - u) + _grad(perm[ba], x - 1, y, z) * u
    x2 = _grad(perm[ab], x, y - 1, z) * (1 - u) + _grad(perm[bb], x - 1, y - 1, z) * u
    y1 = x1 * (1 - v) + x2 * v
    x3 = _grad(perm[aa + 1], x, y, z - 1) * (1 - u) + _grad(perm[ba + 1], x - 1, y, z - 1) * u
    x4 = _grad(perm[ab + 1], x, y - 1, z - 1) * (1 - u) + _grad(perm[bb + 1], x - 1, y - 1, z - 1) * u
    y2 = x3 * (1 - v) + x4 * v
    return y1 * (1 - w) + y2 * w


@njit(parallel=True, cache=True)
def fbm(pts, freq, octaves, lacunarity, gain, offset, perm, ridged):
    """pts: (N,3) float32. Returns float32 (N,), roughly in [-1, 1] (ridged: [0, 1])."""
    n = pts.shape[0]
    out = np.empty(n, dtype=np.float32)
    norm = 0.0
    a = 1.0
    for _ in range(octaves):
        norm += a
        a *= gain
    for i in prange(n):
        x = pts[i, 0] * freq + offset
        y = pts[i, 1] * freq + offset * 1.7
        z = pts[i, 2] * freq + offset * 2.3
        s = 0.0
        amp = 1.0
        for o in range(octaves):
            v = perlin3(x, y, z, perm)
            if ridged:
                v = 1.0 - abs(v * 1.4)
                v = v * v
            s += v * amp
            amp *= gain
            x = x * lacunarity + 17.3
            y = y * lacunarity + 5.1
            z = z * lacunarity + 11.9
        out[i] = s / norm
    return out


def warp(pts, strength, freq, octaves, perm, seed_offset=0.0):
    """Domain-warp sphere points by a smooth vector noise; result re-normalised."""
    dx = fbm(pts, freq, octaves, 2.0, 0.5, 11.0 + seed_offset, perm, False)
    dy = fbm(pts, freq, octaves, 2.0, 0.5, 47.0 + seed_offset, perm, False)
    dz = fbm(pts, freq, octaves, 2.0, 0.5, 83.0 + seed_offset, perm, False)
    q = pts + strength * np.stack([dx, dy, dz], axis=1)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    return q.astype(np.float32)
