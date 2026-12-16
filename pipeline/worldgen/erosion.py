"""Landscape evolution on the cube-sphere grid (Stage 4).

Fluvial erosion with the stream-power law, solved implicitly along the drainage
network (Braun & Willett 2013, "FastScape"):

    dh/dt = -K A^m S^n,   n = 1, m = 0.5

* Depressions are filled first with a priority flood (Barnes et al. 2014) and a
  small gradient, so every land cell drains to the sea (lakes are Stage 6).
* Receivers: steepest descent among the 8 neighbours (D8), including across
  cube-face seams through a padded neighbour index.
* Drainage area is weighted by runoff (from Stage 3 precipitation), so wet
  ranges are dissected faster than dry ones.
* Hillslope diffusion rounds ridges between the valleys.

All kernels are numba-compiled and work on flat arrays of 6*n*n cells.
"""
from __future__ import annotations

import heapq

import numpy as np
from numba import njit

from . import sphere

DI = np.array([-1, -1, -1, 0, 0, 1, 1, 1], np.int64)
DJ = np.array([-1, 0, 1, -1, 1, -1, 0, 1], np.int64)
DD = np.array([1.41421356, 1, 1.41421356, 1, 1, 1.41421356, 1, 1.41421356])


def padded_index(n):
    """(6, n+2, n+2) int64 array of global cell ids; the border ring holds the
    ids of the cells across the face seams."""
    pad = np.empty((6, n + 2, n + 2), np.int64)
    c = (np.arange(-1, n + 1) + 0.5) / n * 2 - 1
    a, b = np.meshgrid(c, c)
    for f in range(6):
        xyz = sphere.face_ab_to_xyz(f, a, b)
        ff, aa, bb = sphere.xyz_to_face_ab(xyz)
        ix = np.clip(np.floor((aa + 1) / 2 * n).astype(np.int64), 0, n - 1)
        iy = np.clip(np.floor((bb + 1) / 2 * n).astype(np.int64), 0, n - 1)
        pad[f] = ff * n * n + iy * n + ix
        ii, jj = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
        pad[f, 1:-1, 1:-1] = f * n * n + ii * n + jj
    return pad


@njit(cache=True)
def _nb(pad, c, k, n):
    f = c // (n * n)
    r = c - f * n * n
    i = r // n
    j = r - i * n
    return pad[f, i + 1 + DI[k], j + 1 + DJ[k]]


@njit(cache=True)
def priority_flood(h, sea, pad, n, eps):
    """Fill depressions so every land cell drains to the sea; flats get a tiny
    gradient (eps per step). Returns the filled surface."""
    N = h.shape[0]
    out = h.copy()
    done = np.zeros(N, np.bool_)
    heap = [(0.0, 0)]
    heap.pop()
    # seed: land cells touching the sea (sea cells are fixed)
    for c in range(N):
        if sea[c]:
            done[c] = True
    for c in range(N):
        if sea[c]:
            continue
        for k in range(8):
            q = _nb(pad, c, k, n)
            if sea[q]:
                heapq.heappush(heap, (out[c], c))
                done[c] = True
                break
    while len(heap) > 0:
        z, c = heapq.heappop(heap)
        for k in range(8):
            q = _nb(pad, c, k, n)
            if done[q]:
                continue
            done[q] = True
            if out[q] <= z + eps:
                out[q] = z + eps
            heapq.heappush(heap, (out[q], q))
    return out


@njit(cache=True)
def receivers(h, sea, pad, n):
    N = h.shape[0]
    rec = np.empty(N, np.int64)
    dist = np.ones(N)
    for c in range(N):
        rec[c] = c
        if sea[c]:
            continue
        best = 0.0
        for k in range(8):
            q = _nb(pad, c, k, n)
            s = (h[c] - h[q]) / DD[k]
            if s > best:
                best = s
                rec[c] = q
                dist[c] = DD[k]
    return rec, dist


@njit(cache=True)
def stack_order(rec):
    """Topological order from outlets upstream (Braun & Willett 2013)."""
    N = rec.shape[0]
    ndon = np.zeros(N + 1, np.int64)
    for c in range(N):
        if rec[c] != c:
            ndon[rec[c] + 1] += 1
    for c in range(N):
        ndon[c + 1] += ndon[c]
    don = np.empty(max(ndon[N], 1), np.int64)
    fill = ndon[:N].copy()
    for c in range(N):
        r = rec[c]
        if r != c:
            don[fill[r]] = c
            fill[r] += 1
    stack = np.empty(N, np.int64)
    k = 0
    todo = np.empty(N, np.int64)
    for c in range(N):
        if rec[c] == c:
            top = 0
            todo[0] = c
            top = 1
            while top > 0:
                top -= 1
                x = todo[top]
                stack[k] = x
                k += 1
                for d in range(ndon[x], ndon[x + 1]):
                    todo[top] = don[d]
                    top += 1
    return stack[:k]


@njit(cache=True)
def accumulate(stack, rec, w):
    A = w.copy()
    for t in range(stack.shape[0] - 1, -1, -1):
        c = stack[t]
        r = rec[c]
        if r != c:
            A[r] += A[c]
    return A


@njit(cache=True)
def spl_implicit(h, stack, rec, dist, A, Kdt, m, floor, A_crit=0.0):
    """One implicit stream-power step (n = 1). Kdt is per cell (erodibility x dt);
    dist in metres. Cells never drop below their receiver nor below `floor`."""
    for t in range(stack.shape[0]):
        c = stack[t]
        r = rec[c]
        if r == c:
            continue
        if A[c] < A_crit:          # hillslope, not a channel: left to diffusion
            continue
        f = Kdt[c] * A[c] ** m / dist[c] * min(1.0, A[c] / A_crit - 1.0) if A_crit > 0 else Kdt[c] * A[c] ** m / dist[c]
        hn = (h[c] + f * h[r]) / (1.0 + f)
        if hn < h[r]:
            hn = h[r]
        if hn < floor[c]:
            hn = floor[c]
        if hn < h[c]:
            h[c] = hn
    return h


@njit(cache=True)
def diffuse(h, land, pad, n, kd):
    out = h.copy()
    for c in range(h.shape[0]):
        if not land[c]:
            continue
        s = 0.0
        for k in range(8):
            s += h[_nb(pad, c, k, n)] / DD[k]
        s /= 4.0 + 4.0 / 1.41421356
        out[c] = h[c] + kd[c] * (s - h[c])
    return out


@njit(cache=True)
def nb_min(h, pad, n):
    out = h.copy()
    for c in range(h.shape[0]):
        for k in range(8):
            v = h[_nb(pad, c, k, n)]
            if v < out[c]:
                out[c] = v
    return out


@njit(cache=True)
def nb_mean(h, pad, n):
    out = np.empty_like(h)
    for c in range(h.shape[0]):
        s = h[c]
        for k in range(8):
            s += h[_nb(pad, c, k, n)]
        out[c] = s / 9.0
    return out


@njit(cache=True)
def priority_flood_w(h, sea, pad, n, eps):
    """priority_flood with a per-cell step eps[c]. With random steps the flow
    paths across filled flats follow first-passage paths of a random medium:
    they wander, branch and merge instead of running ruler-straight to the
    outlet."""
    N = h.shape[0]
    out = h.copy()
    done = np.zeros(N, np.bool_)
    heap = [(0.0, 0)]
    heap.pop()
    for c in range(N):
        if sea[c]:
            done[c] = True
    for c in range(N):
        if sea[c]:
            continue
        for k in range(8):
            q = _nb(pad, c, k, n)
            if sea[q]:
                heapq.heappush(heap, (out[c], c))
                done[c] = True
                break
    while len(heap) > 0:
        z, c = heapq.heappop(heap)
        for k in range(8):
            q = _nb(pad, c, k, n)
            if done[q]:
                continue
            done[q] = True
            if out[q] <= z + eps[q]:
                out[q] = z + eps[q]
            heapq.heappush(heap, (out[q], q))
    return out


@njit(cache=True)
def receivers_rand(h, sea, pad, n, amp, seed):
    """Steepest descent with a fixed random preference per cell and direction
    (slope * exp(amp * u), u ~ uniform(-1, 1) hashed from cell, direction and
    seed). Among the downhill neighbours the flow picks a slightly random one,
    the same every call: on smooth slopes paths meet and merge into branching
    valleys (Scheidegger's model) instead of running in parallel rills."""
    N = h.shape[0]
    rec = np.empty(N, np.int64)
    dist = np.ones(N)
    for c in range(N):
        rec[c] = c
        if sea[c]:
            continue
        best = 0.0
        for k in range(8):
            q = _nb(pad, c, k, n)
            s = (h[c] - h[q]) / DD[k]
            if s <= 0:
                continue
            x = (np.uint64(c) * np.uint64(0x9E3779B97F4A7C15) + np.uint64(k * 0x85EBCA6B + seed)) & np.uint64(0xFFFFFFFFFFFF)
            x = (x ^ (x >> np.uint64(29))) * np.uint64(0xBF58476D1CE4E5B9) & np.uint64(0xFFFFFFFFFFFF)
            u = (np.float64(x & np.uint64(0xFFFF)) / 32767.5) - 1.0
            s = s * np.exp(amp * u)
            if s > best:
                best = s
                rec[c] = q
                dist[c] = DD[k]
    return rec, dist
