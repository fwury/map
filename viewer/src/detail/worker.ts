/// <reference lib="webworker" />
/**
 * T2 detail synthesis (PLAN.md §3.2), run in a worker.
 *
 * The baked T1 elevation (~5.9 km per pixel at z4) is upsampled smoothly with a
 * bicubic filter, then fractal detail is added in 3D on the sphere, so tiles
 * line up seamlessly and the result is the same at every zoom. The amplitude
 * follows the local terrain: plains stay calm, mountains get dissected into
 * ridges and valleys, and around coasts the noise moves the shoreline so new
 * headlands, coves and islets appear as you zoom in. Imagery is shaded from
 * these refined heights, and terrain meshes use the same heights.
 */

import { initRivers, rasterRivers } from "./rivers";
import { initVolcanoes, volcanoesIn, volcanoHeight, lastExcess, lastW, lastGround, lastProf, volcanoSurface, volcanoPlume, type VolcSurface } from "./volcano";
import { initVeg, vegPixel, seaColour, coralTower, lilies, iceBlades, tidalFlat, heapedSea, stormCloud, remnantReef, seaStacks, broughtSea, type VegIn, type Storm } from "./veg";
import { initCrown, crownIn, crownHeight, crownSurface } from "./crown";

const TILE = 256;
let baseUrl = "";
let template = "";
let maxZ = 4;
let radiusM = 7_645_000;
let storm: Storm | null = null;      // Stage 8 Standing Storm

// ----------------------------------------------------- glacial lake districts
type LakeMap = { w: number; h: number; d: Uint8Array; d2: Uint8Array; d3: Uint8Array };
let lakeMap: Promise<LakeMap | null> = Promise.resolve(null);
function loadLakes(url: string) {
  lakeMap = fetch(url)
    .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
    .then((b) => createImageBitmap(b))
    .then((bmp) => {
      const c = new OffscreenCanvas(bmp.width, bmp.height);
      const g = c.getContext("2d")!;
      g.drawImage(bmp, 0, 0);
      const px = g.getImageData(0, 0, bmp.width, bmp.height).data;
      const d = new Uint8Array(bmp.width * bmp.height), d2 = new Uint8Array(d.length), d3 = new Uint8Array(d.length);
      for (let i = 0; i < d.length; i++) { d[i] = px[i * 4]; d2[i] = px[i * 4 + 1]; d3[i] = px[i * 4 + 2]; }
      return { w: bmp.width, h: bmp.height, d, d2, d3 };
    })
    .catch(() => null);
}
function lakeWeight(m: { w: number; h: number; d: Uint8Array }, lon: number, lat: number) {
  const fx = (lon + 180) / 360 * m.w - 0.5, fy = (90 - lat) / 180 * m.h - 0.5;
  const ix = Math.floor(fx), iy = Math.floor(fy), tx = fx - ix, ty = fy - iy;
  const at = (x: number, y: number) => m.d[Math.min(m.h - 1, Math.max(0, y)) * m.w + ((x % m.w) + m.w) % m.w];
  return ((at(ix, iy) * (1 - tx) + at(ix + 1, iy) * tx) * (1 - ty) + (at(ix, iy + 1) * (1 - tx) + at(ix + 1, iy + 1) * tx) * ty) / 255;
}

/** Kettles (moraine and outwash belt inside the old ice limit) and tarns (cirques in
 *  formerly glaciated mountains): sparse small lakes, one chance per grid cell, each a
 *  slightly lumpy disc.  Sizes follow a steep power law: most are ponds, a few ~1-2 km. */
function hashC(a: number, b: number, s: number) {
  let h = (Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) + Math.imul(s, 1274126177)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1103515245); h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}
function glacialPond(m: LakeMap, lon: number, lat: number, pxM: number) {
  const fx = (lon + 180) / 360 * m.w - 0.5, fy = (90 - lat) / 180 * m.h - 0.5;
  const ix = Math.round(fx), iy = Math.min(m.h - 1, Math.max(0, Math.round(fy)));
  const o = iy * m.w + ((ix % m.w) + m.w) % m.w;
  if (m.d2[o] < 8 && m.d3[o] < 8) return false;
  const yk = lat * 110.57, xk = lon * 111.32 * Math.cos(lat * Math.PI / 180);
  for (let kind = 0; kind < 2; kind++) {
    const W = (kind === 0 ? lakeWeight({ w: m.w, h: m.h, d: m.d2 }, lon, lat) : lakeWeight({ w: m.w, h: m.h, d: m.d3 }, lon, lat));
    if (W < 0.03) continue;
    const G = kind === 0 ? 2.2 : 3.0;              // grid cell (km)
    const pr = (kind === 0 ? 0.42 : 0.3) * W;      // chance of a lake per cell
    const rMin = kind === 0 ? 0.08 : 0.06, rMax = kind === 0 ? 1.1 : 0.45;
    const cx = Math.floor(xk / G), cy = Math.floor(yk / G);
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
      const gx = cx + a, gy = cy + b, sd = 7001 + kind * 31;
      if (hashC(gx, gy, sd) > pr) continue;
      const u = hashC(gx, gy, sd + 1);
      const r = rMin * Math.pow(rMax / rMin, u * u * u);        // km, mostly small
      if (r * 2000 < 1.5 * pxM) continue;
      const ox = (gx + 0.15 + 0.7 * hashC(gx, gy, sd + 2)) * G, oy = (gy + 0.15 + 0.7 * hashC(gx, gy, sd + 3)) * G;
      const el = 1 + 0.8 * hashC(gx, gy, sd + 4), an = 6.2832 * hashC(gx, gy, sd + 5);
      const dx = xk - ox, dy = yk - oy;
      const ca = Math.cos(an), sa = Math.sin(an);
      const p = (dx * ca + dy * sa) / el, q = (-dx * sa + dy * ca) * el;
      const d = Math.hypot(p, q) / r;
      if (d > 1.6) continue;
      const nz = perlin(xk / (0.9 * r) + gx * 1.7, yk / (0.9 * r) + gy * 2.3, sd) * 0.55
        + perlin(xk / (0.35 * r) + 4.1, yk / (0.35 * r) - 2.2, sd + 9) * 0.25;
      if (d + nz < 1) return true;
    }
  }
  return false;
}

// ------------------------------------------------------- water (Stage 6)
// z-max tiles: lake surface level (R*256+G-32768, m) and class (B): 1..15 lake
// type, 32 + wetland class.
let waterSpec: { url: string; z: number; tiles: number[] } | null = null;
let waterHave = new Set<number>();
type WSrc = { lv: Int16Array; cls: Uint8Array };
const wcache = new Map<string, Promise<WSrc | null>>();
function loadWater(x: number, y: number): Promise<WSrc | null> {
  if (!waterSpec || !waterHave.has(y * 2 * (1 << waterSpec.z) + x)) return Promise.resolve(null);
  const key = `${x}/${y}`;
  let p = wcache.get(key);
  if (!p) {
    const url = baseUrl + waterSpec.url.replace("{z}", String(waterSpec.z)).replace("{x}", String(x)).replace("{y}", String(y));
    p = fetch(url)
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
      .then((b) => createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" }))
      .then((bmp) => {
        const c = new OffscreenCanvas(TILE, TILE);
        const ctx = c.getContext("2d", { willReadFrequently: true })!;
        ctx.drawImage(bmp, 0, 0);
        const px = ctx.getImageData(0, 0, TILE, TILE).data;
        const lv = new Int16Array(TILE * TILE), cls = new Uint8Array(TILE * TILE);
        for (let i = 0; i < lv.length; i++) { lv[i] = px[i * 4] * 256 + px[i * 4 + 1] - 32768; cls[i] = px[i * 4 + 2]; }
        return { lv, cls };
      })
      .catch(() => null);
    wcache.set(key, p);
    if (wcache.size > 64) wcache.delete(wcache.keys().next().value!);
  }
  return p;
}

// Stage 7 vegetation tiles (z-max only): veg-a (woody, bare, green), veg-b (warmest
// and coldest month temperature (T + 60) * 2, special biome), veg-c (bare-ground colour)
let vegSpec: { url: string; z: number; tiles: number[] } | null = null;
let vegHave = new Set<number>();
type VSrc = { a: Uint8Array; b: Uint8Array; c: Uint8Array };
const vcache = new Map<string, Promise<VSrc | null>>();
function rgbOf(url: string): Promise<Uint8Array> {
  return fetch(url)
    .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
    .then((b) => createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" }))
    .then((bmp) => {
      const c = new OffscreenCanvas(TILE, TILE);
      const ctx = c.getContext("2d", { willReadFrequently: true })!;
      ctx.drawImage(bmp, 0, 0);
      const px = ctx.getImageData(0, 0, TILE, TILE).data;
      const o = new Uint8Array(TILE * TILE * 3);
      for (let i = 0; i < TILE * TILE; i++) { o[i * 3] = px[i * 4]; o[i * 3 + 1] = px[i * 4 + 1]; o[i * 3 + 2] = px[i * 4 + 2]; }
      return o;
    });
}
function loadVeg(x: number, y: number): Promise<VSrc | null> {
  if (!vegSpec || !vegHave.has(y * 2 * (1 << vegSpec.z) + x)) return Promise.resolve(null);
  const key = `${x}/${y}`;
  let p = vcache.get(key);
  if (!p) {
    const u = (nm: string) => baseUrl + vegSpec!.url.replace("{name}", nm).replace("{z}", String(vegSpec!.z)).replace("{x}", String(x)).replace("{y}", String(y));
    p = Promise.all([rgbOf(u("veg-a")), rgbOf(u("veg-b")), rgbOf(u("veg-c"))])
      .then(([a, b, c]) => ({ a, b, c }))
      .catch(() => null);
    vcache.set(key, p);
    if (vcache.size > 64) vcache.delete(vcache.keys().next().value!);
  }
  return p;
}

// ------------------------------------------------------------------ source
type Src = { h: Int16Array; ice: Uint8Array };
const cache = new Map<string, Promise<Src | null>>();

function loadTile(x: number, y: number): Promise<Src | null> {
  const key = `${x}/${y}`;
  let p = cache.get(key);
  if (!p) {
    const url = baseUrl + template.replace("{z}", String(maxZ)).replace("{x}", String(x)).replace("{y}", String(y));
    p = fetch(url)
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
      .then((b) => createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" }))
      .then((bmp) => {
        const c = new OffscreenCanvas(TILE, TILE);
        const ctx = c.getContext("2d", { willReadFrequently: true })!;
        ctx.drawImage(bmp, 0, 0);
        const px = ctx.getImageData(0, 0, TILE, TILE).data;
        const h = new Int16Array(TILE * TILE);
        const ice = new Uint8Array(TILE * TILE);
        for (let i = 0; i < h.length; i++) {
          h[i] = px[i * 4] * 256 + px[i * 4 + 1] - 32768;
          ice[i] = px[i * 4 + 2]; // ice class * 64 + (mean annual temp + 40)
        }
        return { h, ice };
      })
      .catch(() => null);
    cache.set(key, p);
    if (cache.size > 64) cache.delete(cache.keys().next().value!);
  }
  return p;
}

/** Global z-max raster made of the tiles covering a pixel window. */
class SrcWindow {
  W: number; H: number;
  tiles = new Map<number, Src | null>();
  water = new Map<number, WSrc | null>();
  vegt = new Map<number, VSrc | null>();
  constructor(public zx: number) { this.W = TILE * 2 * zx; this.H = TILE * zx; }
  async need(px0: number, px1: number, py0: number, py1: number) {
    const tx0 = Math.floor(px0 / TILE), tx1 = Math.floor(px1 / TILE);
    const ty0 = Math.max(0, Math.floor(py0 / TILE)), ty1 = Math.min(this.zx - 1, Math.floor(py1 / TILE));
    const nx = 2 * this.zx;
    const jobs: Promise<void>[] = [];
    for (let ty = ty0; ty <= ty1; ty++)
      for (let t = tx0; t <= tx1; t++) {
        const tx = ((t % nx) + nx) % nx;
        const k = ty * nx + tx;
        if (!this.tiles.has(k)) {
          this.tiles.set(k, null);
          jobs.push(loadTile(tx, ty).then((s) => { this.tiles.set(k, s); }));
          jobs.push(loadWater(tx, ty).then((s) => { this.water.set(k, s); }));
          jobs.push(loadVeg(tx, ty).then((s) => { this.vegt.set(k, s); }));
        }
      }
    await Promise.all(jobs);
  }
  h(ix: number, iy: number): number {
    iy = iy < 0 ? 0 : iy >= this.H ? this.H - 1 : iy;
    ix = ((ix % this.W) + this.W) % this.W;
    const s = this.tiles.get(((iy / TILE) | 0) * 2 * this.zx + ((ix / TILE) | 0));
    return s ? s.h[(iy % TILE) * TILE + (ix % TILE)] : -4000;
  }
  /** water class (0 none, 1..15 lake type, 32 + wetland) and lake level */
  wcls(ix: number, iy: number): number {
    iy = iy < 0 ? 0 : iy >= this.H ? this.H - 1 : iy;
    ix = ((ix % this.W) + this.W) % this.W;
    const s = this.water.get(((iy / TILE) | 0) * 2 * this.zx + ((ix / TILE) | 0));
    return s ? s.cls[(iy % TILE) * TILE + (ix % TILE)] : 0;
  }
  wlv(ix: number, iy: number): number {
    iy = iy < 0 ? 0 : iy >= this.H ? this.H - 1 : iy;
    ix = ((ix % this.W) + this.W) % this.W;
    const s = this.water.get(((iy / TILE) | 0) * 2 * this.zx + ((ix / TILE) | 0));
    return s ? s.lv[(iy % TILE) * TILE + (ix % TILE)] : -32768;
  }
  /** vegetation byte: plane 0 (a), 1 (b), 2 (c); channel 0..2 */
  veg(ix: number, iy: number, plane: number, ch: number): number {
    iy = iy < 0 ? 0 : iy >= this.H ? this.H - 1 : iy;
    ix = ((ix % this.W) + this.W) % this.W;
    const s = this.vegt.get(((iy / TILE) | 0) * 2 * this.zx + ((ix / TILE) | 0));
    if (!s) return plane === 1 && ch < 2 ? 140 : plane === 2 ? 170 : 0;
    const arr = plane === 0 ? s.a : plane === 1 ? s.b : s.c;
    return arr[((iy % TILE) * TILE + (ix % TILE)) * 3 + ch];
  }
  /** raw blue byte: ice class * 64 + (temp + 40) */
  ice(ix: number, iy: number): number {
    iy = iy < 0 ? 0 : iy >= this.H ? this.H - 1 : iy;
    ix = ((ix % this.W) + this.W) % this.W;
    const s = this.tiles.get(((iy / TILE) | 0) * 2 * this.zx + ((ix / TILE) | 0));
    return s ? s.ice[(iy % TILE) * TILE + (ix % TILE)] : 0;
  }
}

// ------------------------------------------------------------------- noise
const PERM = new Uint8Array(512);
{
  let s = 20261216 >>> 0;
  const p = Array.from({ length: 256 }, (_, i) => i);
  for (let i = 255; i > 0; i--) {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    const j = s % (i + 1);
    [p[i], p[j]] = [p[j], p[i]];
  }
  for (let i = 0; i < 512; i++) PERM[i] = p[i & 255];
}
const fade = (t: number) => t * t * t * (t * (t * 6 - 15) + 10);
function grad(h: number, x: number, y: number, z: number) {
  const hh = h & 15;
  const u = hh < 8 ? x : y;
  const v = hh < 4 ? y : hh === 12 || hh === 14 ? x : z;
  return ((hh & 1) ? -u : u) + ((hh & 2) ? -v : v);
}
function perlin(x: number, y: number, z: number) {
  const fx = Math.floor(x), fy = Math.floor(y), fz = Math.floor(z);
  const X = fx & 255, Y = fy & 255, Z = fz & 255;
  x -= fx; y -= fy; z -= fz;
  const u = fade(x), v = fade(y), w = fade(z);
  const A = PERM[X] + Y, AA = PERM[A] + Z, AB = PERM[A + 1] + Z;
  const B = PERM[X + 1] + Y, BA = PERM[B] + Z, BB = PERM[B + 1] + Z;
  const l = (a: number, b: number, t: number) => a + t * (b - a);
  return l(l(l(grad(PERM[AA], x, y, z), grad(PERM[BA], x - 1, y, z), u),
             l(grad(PERM[AB], x, y - 1, z), grad(PERM[BB], x - 1, y - 1, z), u), v),
           l(l(grad(PERM[AA + 1], x, y, z - 1), grad(PERM[BA + 1], x - 1, y, z - 1), u),
             l(grad(PERM[AB + 1], x, y - 1, z - 1), grad(PERM[BB + 1], x - 1, y - 1, z - 1), u), v), w);
}

// ----------------------------------------------------------- refinement
const LAPSE = 7.5; // K per km (world/planet.yaml)
const L0 = 16000; // longest added wavelength (m), ~3 source pixels

function cubic(p0: number, p1: number, p2: number, p3: number, t: number) {
  // Catmull-Rom
  return p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)));
}

// orthonormal frames (a, b, c) for the gully noise: 13 fixed directions
const GULLY_AXES: [number[], number[], number[]][] = (() => {
  const dirs = [[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, -1, 0], [1, 0, 1], [1, 0, -1], [0, 1, 1], [0, 1, -1],
    [1, 1, 1], [1, -1, 1], [1, 1, -1], [-1, 1, 1]];
  return dirs.map((d) => {
    const l = Math.hypot(d[0], d[1], d[2]); const a = d.map((v) => v / l);
    const r = Math.abs(a[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
    let b = [a[1] * r[2] - a[2] * r[1], a[2] * r[0] - a[0] * r[2], a[0] * r[1] - a[1] * r[0]];
    const lb = Math.hypot(b[0], b[1], b[2]); b = b.map((v) => v / lb);
    const c = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    return [a, b, c] as [number[], number[], number[]];
  });
})();

/**
 * Heights (m) for an (nx x ny) lattice of lon/lat points. Returns heights and ice class.
 * lon/lat in degrees; `minWave` is the shortest wavelength worth synthesising (m).
 */
function windowFor(lons: Float64Array, lats: Float64Array) {
  const zx = 1 << maxZ;
  const win = new SrcWindow(zx);
  const fxOf = (lon: number) => (lon + 180) / 360 * win.W - 0.5;
  const fyOf = (lat: number) => (90 - lat) / 180 * win.H - 0.5;
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const lon of lons) { const f = fxOf(lon); x0 = Math.min(x0, f); x1 = Math.max(x1, f); }
  for (const lat of lats) { const f = fyOf(lat); y0 = Math.min(y0, f); y1 = Math.max(y1, f); }
  return { win, ready: win.need(Math.floor(x0) - 3, Math.floor(x1) + 4, Math.floor(y0) - 3, Math.floor(y1) + 4) };
}

async function refine(lons: Float64Array, lats: Float64Array, nx: number, ny: number, minWave: number,
  damp: Float32Array | null = null, winIn: SrcWindow | null = null, wantVeg = false) {
  const zx = 1 << maxZ;
  const win = winIn ?? new SrcWindow(zx);
  const W = win.W, H = win.H;
  const fxOf = (lon: number) => (lon + 180) / 360 * W - 0.5;
  const fyOf = (lat: number) => (90 - lat) / 180 * H - 0.5;
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const lon of lons) { const f = fxOf(lon); x0 = Math.min(x0, f); x1 = Math.max(x1, f); }
  for (const lat of lats) { const f = fyOf(lat); y0 = Math.min(y0, f); y1 = Math.max(y1, f); }
  await win.need(Math.floor(x0) - 3, Math.floor(x1) + 4, Math.floor(y0) - 3, Math.floor(y1) + 4);

  const n = nx * ny;
  const out = new Float32Array(n);
  const vl = volcanoesIn(lons[0], lons[nx - 1], lats[0], lats[ny - 1]);
  const crownNear = crownIn(lons[0], lons[nx - 1], lats[0], lats[ny - 1]);
  const lake = new Float32Array(n).fill(-1e9);   // lake surface level, -1e9 = none
  const ljit = new Float32Array(n);               // shoreline displacement (m of elevation)
  const lfr = new Float32Array(n);                // smooth lake footprint 0..1
  const lnz = new Float32Array(n);                // footprint noise (large lakes)
  const pfr = new Float32Array(n);                // smooth salt-pan (playa) footprint
  const wcl = new Uint8Array(n);                  // water class (jittered nearest)
  const ice = new Uint8Array(n);
  const tmp = new Float32Array(n);
  // Stage 7 vegetation at each lattice point (only for imagery)
  const nv = wantVeg ? n : 0;
  const vW = new Float32Array(nv), vB = new Float32Array(nv), vG = new Float32Array(nv);
  const vTw = new Float32Array(nv), vTc = new Float32Array(nv), vVal = new Float32Array(nv);
  const vS = new Float32Array(nv * 3), vSp = new Uint8Array(nv);
  const octF = Math.max(0, Math.log2(L0 / minWave));
  const octaves = Math.ceil(octF);
  const lastW = octF - (octaves - 1);
  const Rm = radiusM;
  const row = new Float64Array(4);
  const gxs = (a: number, b: number) => 0.5 * (win.h(a + 1, b) - win.h(a - 1, b));
  const gys = (a: number, b: number) => 0.5 * (win.h(a, b + 1) - win.h(a, b - 1));
  const pxE = 2 * Math.PI * Rm / W;   // source pixel size east (m, at the equator)
  const pxN = Math.PI * Rm / H;       // source pixel size north (m)
  for (let j = 0; j < ny; j++) {
    const lat = lats[j];
    const fy = fyOf(lat);
    const iy = Math.floor(fy), ty = fy - iy;
    const cl = Math.cos(lat * Math.PI / 180), sl = Math.sin(lat * Math.PI / 180);
    for (let i = 0; i < nx; i++) {
      const lon = lons[i];
      const fx = fxOf(lon);
      const ix = Math.floor(fx), tx = fx - ix;
      for (let k = 0; k < 4; k++) {
        row[k] = cubic(win.h(ix - 1, iy - 1 + k), win.h(ix, iy - 1 + k), win.h(ix + 1, iy - 1 + k), win.h(ix + 2, iy - 1 + k), tx);
      }
      const base = cubic(row[0], row[1], row[2], row[3], ty);
      // local relief from the source neighbourhood (m between neighbouring pixels)
      // (interpolated, so the amplitude has no steps at source-pixel edges)
      const rel = (a: number, b: number) =>
        0.5 * Math.hypot(win.h(a + 1, b) - win.h(a - 1, b), win.h(a, b + 1) - win.h(a, b - 1));
      // T1 gradient (m per source pixel), central differences, for the slope direction
      const relief = Math.min(2500,
        (rel(ix, iy) * (1 - tx) + rel(ix + 1, iy) * tx) * (1 - ty) +
        (rel(ix, iy + 1) * (1 - tx) + rel(ix + 1, iy + 1) * tx) * ty);
      // point on the sphere in metres
      const lo = lon * Math.PI / 180;
      const px = Rm * cl * Math.cos(lo), py = Rm * cl * Math.sin(lo), pz = Rm * sl;
      // amplitude of the longest octave: calm plains, rugged mountains, lively coasts
      const ab = Math.abs(base);
      const coast = Math.exp(-ab / 60);
      let amp = 14 + 0.035 * Math.min(ab, 4000) + 0.55 * relief + 22 * coast;
      if (base < -200) amp *= 0.4; // deep sea floor: keep it smooth
      let s = 0, wl = L0, a = amp;
      // domain warp so ridges and coasts bend instead of looking like noise blobs
      const wq = 1 / 9000;
      const wx = perlin(px * wq + 3.1, py * wq, pz * wq) * 2500;
      const wy = perlin(px * wq, py * wq + 7.7, pz * wq) * 2500;
      const mount = Math.min(1, relief / 900);
      // local frame: east, north (unit vectors) and the T1 downslope direction
      const ex = -Math.sin(lo), ey = Math.cos(lo);
      const nxv = -sl * Math.cos(lo), nyv = -sl * Math.sin(lo), nzv = cl;
      const gsx = (gxs(ix, iy) * (1 - tx) + gxs(ix + 1, iy) * tx) * (1 - ty) + (gxs(ix, iy + 1) * (1 - tx) + gxs(ix + 1, iy + 1) * tx) * ty;
      const gsy = (gys(ix, iy) * (1 - tx) + gys(ix + 1, iy) * tx) * (1 - ty) + (gys(ix, iy + 1) * (1 - tx) + gys(ix + 1, iy + 1) * tx) * ty;
      const gE = gsx / Math.max(pxE * cl, 50), gN = -gsy / pxN;          // m per m, east / north
      const gmag = Math.hypot(gE, gN);
      const de = gmag > 1e-6 ? -gE / gmag : 1, dn = gmag > 1e-6 ? -gN / gmag : 0;   // downslope
      // Erosion-style fBm (derivative damping): where earlier octaves are steep,
      // later ones are suppressed, so valley floors and lower slopes stay smooth
      // while crests and spurs keep their detail.
      let dsx = 0, dsy = 0;
      const qx = px + wx, qy = py + wy;
      for (let o = 0; o < octaves; o++) {
        const f = 1 / wl;
        const ox = o * 17.1, oy = o * 5.3, oz = o * 11.9;
        const c0x = qx * f + ox, c0y = qy * f + oy, c0z = pz * f + oz;
        let v = perlin(c0x, c0y, c0z);
        let w = 1;
        if (mount > 0.05 || ab < 1500) {
          const e = 0.15;
          const vE = perlin(c0x + ex * e, c0y + ey * e, c0z);
          const vN = perlin(c0x + nxv * e, c0y + nyv * e, c0z + nzv * e);
          dsx += (vE - v) / e; dsy += (vN - v) / e;
          w = 1 / (1 + 0.2 * (dsx * dsx + dsy * dsy));
        }
        if (mount > 0) v = (1 - mount) * v + mount * (0.75 - 1.5 * Math.abs(v)); // ridged in mountains
        s += v * a * w * (o === octaves - 1 ? lastW : 1);
        wl *= 0.5;
        a *= 0.56; // ~H=0.84 roughness
      }
      // Gullies and spurs running downslope: noise stretched 4:1 along the slope,
      // folded into V-shaped incisions. Strength grows with slope and relief.
      const steep = Math.min(1, gmag / 0.06) * Math.min(1, (relief + 80) / 500);
      if (steep > 0.02 && base > 0) {
        // Noise stretched 4:1 along fixed global axes (so the pattern has no seams
        // or phase jumps); each axis is weighted by how well its local projection
        // lines up with the downslope direction, so gullies follow the terrain.
        let gs = 0, wsum = 0;
        for (const [ax, bx, cx] of GULLY_AXES) {
          const pe = ax[0] * ex + ax[1] * ey, pn = ax[0] * nxv + ax[1] * nyv + ax[2] * nzv;
          const plen2 = pe * pe + pn * pn;
          if (plen2 < 0.15) continue;
          const al = Math.abs(pe * de + pn * dn) / Math.sqrt(plen2);
          const wq = Math.pow(al, 8) * plen2;
          if (wq < 0.02) continue;
          const A = px * ax[0] + py * ax[1] + pz * ax[2];
          const B = px * bx[0] + py * bx[1] + pz * bx[2];
          const C = px * cx[0] + py * cx[1] + pz * cx[2];
          let g = 0, gw = 3200, ga = 1;
          for (let o = 0; o < 4 && gw > minWave; o++) {
            const n1 = perlin(A / (gw * 4) + 31.7 * o, B / gw + 7.1, C / gw + 3.3 * o);
            g += ga * (0.5 - Math.abs(n1)) * 2;            // ridged: sharp gully floors, rounded spurs
            gw *= 0.5; ga *= 0.55;
          }
          gs += wq * g; wsum += wq;
        }
        gs /= Math.max(wsum, 1e-6);
        s += gs * steep * (25 + 0.22 * relief + 0.015 * Math.min(ab, 4000));
      }
      if (damp) s *= damp[j * nx + i];
      let h = base + s;
      if (crownNear) h += crownHeight(px, py, pz);
      let volW = 0;
      if (vl.length) {
        // analytic volcano: the cone replaces the smeared bump, keeping some fine relief
        const hv = volcanoHeight(vl, px, py, pz);
        if (hv > -1e8) {
          // smooth maximum, so the cone's edge has no seam against the terrain
          // the lower skirt sits on the local terrain, not on the edifice's base level: a
          // base above the surrounding ground made a ring-shaped cliff where it faded out
          const u = Math.min(1, Math.max(0, (0.6 - lastProf) / 0.5)), us = u * u * (3 - 2 * u);
          const a = hv + (base - lastGround) * us + 0.35 * s, kk = Math.min(0.5 * lastExcess, Math.max(40, Math.min(250, 0.08 * Math.abs(a - base) + 40)));
          const t = kk > 1 ? Math.max(0, kk - Math.abs(a - h)) / kk : 0;
          const hm = Math.max(a, h) + 0.25 * kk * t * t;
          h += (hm - h) * lastW;
          volW = lastW;
        }
      }
      // inland (the whole source stencil is land): detail must not cut pits below sea
      // level, or every low plain turns into a field of puddles
      if (h < 3) {
        let mn = Infinity;
        for (let b = -1; b <= 2; b++) for (let a = -1; a <= 2; a++) mn = Math.min(mn, win.h(ix + a, iy + b));
        if (mn > 0) h = 3 + (3 - h) * 0.1;
      }
      out[j * nx + i] = h;
      // ice class: nearest source pixel, jittered so edges are ragged not square
      const jx = perlin(px / 7000 + 9.3, py / 7000, pz / 7000) * 1.3 + perlin(px / 1800 + 1.1, py / 1800, pz / 1800) * 0.45;
      const jy = perlin(px / 7000, py / 7000 + 2.2, pz / 7000) * 1.3 + perlin(px / 1800, py / 1800 + 4.4, pz / 1800) * 0.45;
      let cls = win.ice(Math.round(fx + jx), Math.round(fy + jy)) >> 6;
      const t = (b0: number, b1: number) => (win.ice(b0, b1) & 63) - 40;
      const temp = (t(ix, iy) * (1 - tx) + t(ix + 1, iy) * tx) * (1 - ty) + (t(ix, iy + 1) * (1 - tx) + t(ix + 1, iy + 1) * tx) * ty;
      // on a drawn volcano the source cells' glaciers belong to the smeared bump, not to
      // the cone: they would sit on its flanks as square white blocks.  The cone takes
      // its snow from the lapse-rate snow line instead (outside the polar ice).
      if (volW > 0.3 && (cls === 1 || cls === 2) && temp > -12) cls = 0;
      ice[j * nx + i] = cls;
      // lakes: level of the lake cells among the four surrounding source pixels;
      // the refined surface then draws the shore where it crosses that level
      // A smooth lake footprint (distance-weighted lake fraction over 4 x 4 source
      // pixels) lowers the effective level away from the mapped lake, so the refined
      // terrain shapes the shore but cannot spill into neighbouring low ground, and no
      // edge follows the source pixel grid.
      let lv = -1e9, fw = 0, fs = 0, lsum = 0, fp = 0;
      for (let b = -1; b <= 2; b++) for (let a = -1; a <= 2; a++) {
        const dd = (a - tx) * (a - tx) + (b - ty) * (b - ty);
        const wgt = Math.exp(-dd / 0.9);
        const c = win.wcls(ix + a, iy + b);
        fs += wgt;
        if (c === PLAYA) fp += wgt;
        else if (c > 0 && c < 32) { fw += wgt; lsum += wgt * win.wlv(ix + a, iy + b); }
      }
      pfr[j * nx + i] = fp / fs;
      if (fw > 0) {
        const fl = fw / fs; lfr[j * nx + i] = fl; if (fl >= 0.06) lv = lsum / fw;
        // inside a lake the added relief would poke through shallow floors as swarms of
        // islets: damp it away from the shore (big lakes get their own shoreline noise)
        if (fl > 0.3 && h > -1e8) {
          const dm = Math.min(1, (fl - 0.3) / 0.5);
          out[j * nx + i] = base + s * (1 - 0.9 * dm * dm * (3 - 2 * dm));
        }
      }
      lake[j * nx + i] = lv;
      // a river channel continuing under a lake flattens the relief along its path; that
      // must not lift the drowned floor into a string of islets
      if (lv > -1e8 && damp && damp[j * nx + i] < 0.99 && (lfr[j * nx + i] > 0.5)) out[j * nx + i] = Math.min(out[j * nx + i], lv - 1);
      if (lv > -1e8) {
        // shoreline displacement: large lakes get bays, peninsulas and islands in their
        // shallows (warped multi-scale noise); small lakes stay simple.  The offset is an
        // elevation = slope x horizontal shift, so the shore moves by ~D whatever the slope.
        let cnt = 0;
        for (let b = -3; b <= 3; b++) for (let a = -3; a <= 3; a++) { const c = win.wcls(ix + a, iy + b); if (c > 0 && c < 32 && c !== PLAYA) cnt++; }
        const sz = cnt / 49;
        if (sz > 0.08) {
          const D = (250 + 3200 * sz * sz);
          const q = 1 / 5200, ww = 0.6 * perlin(px * q * 0.5 + 41.3, py * q * 0.5, pz * q * 0.5);
          let nz = 0, f = q, am = 0.55;
          for (let o = 0; o < 4 && 1 / f > 2 * minWave; o++) {
            nz += am * perlin(px * f + ww + 13.1 * o, py * f - ww, pz * f + 5.7 * o);
            f *= 2.3; am *= 0.55;
          }
          // shoreline noise belongs to the shore zone: fade it out over the open lake
          const fi = Math.min(1, Math.max(0, (lfr[j * nx + i] - 0.7) / 0.3)), sh = 1 - fi * fi * (3 - 2 * fi);
          ljit[j * nx + i] = nz * 1.6 * D * Math.max(gmag, 0.0015) * sh;
          lnz[j * nx + i] = nz * (0.35 + 1.1 * sz) * sh;
        }
      }
      wcl[j * nx + i] = win.wcls(Math.round(fx + jx), Math.round(fy + jy));
      // the stored temperature belongs to the smooth surface: apply the lapse rate to the
      // added relief, plus a little jitter so snow and tree lines are ragged
      const tj = perlin(px / 2500 + 5.5, py / 2500, pz / 2500) * 1.2 + perlin(px / 600, py / 600 + 3.3, pz / 600) * 0.5;
      tmp[j * nx + i] = temp - LAPSE * (Math.max(h, 0) - Math.max(base, 0)) / 1000 + tj;
      if (wantVeg) {
        // bilinear, at a warped position so cover boundaries wander instead of
        // following the source grid
        const q = j * nx + i;
        const vx = fx + 0.8 * jx, vy = fy + 0.8 * jy;
        const ux = Math.floor(vx), uy = Math.floor(vy), sx = vx - ux, sy = vy - uy;
        const w00 = (1 - sx) * (1 - sy), w10 = sx * (1 - sy), w01 = (1 - sx) * sy, w11 = sx * sy;
        const bil = (pl: number, ch: number) => win.veg(ux, uy, pl, ch) * w00 + win.veg(ux + 1, uy, pl, ch) * w10 +
          win.veg(ux, uy + 1, pl, ch) * w01 + win.veg(ux + 1, uy + 1, pl, ch) * w11;
        const dT = tmp[q] - temp;
        vW[q] = bil(0, 0) / 255; vB[q] = bil(0, 1) / 255; vG[q] = bil(0, 2) / 255;
        vTw[q] = bil(1, 0) / 2 - 60 + dT; vTc[q] = bil(1, 1) / 2 - 60 + dT;
        vS[q * 3] = bil(2, 0); vS[q * 3 + 1] = bil(2, 1); vS[q * 3 + 2] = bil(2, 2);
        vSp[q] = win.veg(Math.round(fx + jx), Math.round(fy + jy), 1, 2);
        const vv = (base - h) / 60;
        vVal[q] = vv < -1 ? -1 : vv > 1 ? 1 : vv;
      }
    }
  }
  return { h: out, ice, tmp, lake, wcl, ljit, lfr, lnz, pfr, veg: { vW, vB, vG, vTw, vTc, vS, vSp, vVal } };
}

// ---------------------------------------------------------------- palette
// keep in sync with pipeline/worldgen/export/tiles.py
const LAND: [number, number, number, number][] = [
  [0, 192, 235, 209], [600, 196, 234, 208], [1500, 203, 231, 206],
  [2500, 208, 226, 204], [4000, 212, 221, 206], [9000, 214, 216, 210],
];
const SEA: [number, number, number, number][] = [
  [-11000, 82, 186, 220], [-6000, 90, 194, 224], [-2000, 100, 202, 229], [-200, 112, 210, 233], [0, 128, 216, 236],
];
function ramp(v: number, st: [number, number, number, number][], o: number[]) {
  if (v <= st[0][0]) { o[0] = st[0][1]; o[1] = st[0][2]; o[2] = st[0][3]; return; }
  for (let k = 1; k < st.length; k++) {
    if (v <= st[k][0]) {
      const t = (v - st[k - 1][0]) / (st[k][0] - st[k - 1][0]);
      for (let c = 0; c < 3; c++) o[c] = st[k - 1][c + 1] + t * (st[k][c + 1] - st[k - 1][c + 1]);
      return;
    }
  }
  const l = st[st.length - 1];
  o[0] = l[1]; o[1] = l[2]; o[2] = l[3];
}

/**
 * Ice-scoured lake country: many small irregular lakes, elongated along the old ice
 * flow (taken as north-south), denser where the district weight is high.
 */
function isLake(lm: { w: number; h: number; d: Uint8Array }, lon: number, lat: number, pxM: number) {
  const w = lakeWeight(lm, lon, lat);
  if (w < 0.04) return false;
  const lo = lon * Math.PI / 180, la = lat * Math.PI / 180;
  const cl = Math.cos(la), sl = Math.sin(la);
  let px = radiusM * cl * Math.cos(lo), py = radiusM * cl * Math.sin(lo), pz = radiusM * sl;
  // squash along local north so lakes stretch north-south (3:1)
  const nx = -sl * Math.cos(lo), ny = -sl * Math.sin(lo), nz = cl;
  const dn = (px * nx + py * ny + pz * nz) * (1 / 3 - 1);
  px += dn * nx; py += dn * ny; pz += dn * nz;
  let v = 0, a = 0.55, wl = 9000;
  for (let o = 0; o < 5 && wl > pxM; o++) {
    v += a * perlin(px / wl + 41.7 + o * 3.1, py / wl + 13.3, pz / wl + 7.9 + o);
    a *= 0.55; wl *= 0.4;
  }
  return v > 0.47 - 0.22 * w;
}

// wetland textures: share of open water and a tint, by Stage 6 wetland class
// (1 floodplain, 2 swamp forest, 3 marsh, 4 bog, 5 fen, 6 permafrost mire,
//  7 inland delta, 8 salt marsh, 9 salt pan, 10 mangrove, 11 delta marsh)
const PLAYA = 10;                                  // dry salt pan class: no water level
const WET_POND = [0, 0.0, 0.03, 0.12, 0.12, 0.08, 0.22, 0.12, 0.1, 0, 0.02, 0.03];
const WET_TINT: [number, number, number, number][] = [
  [0, 0, 0, 0], [0, 0, 0, 0], [40, 74, 44, 0.5], [108, 140, 78, 0.5], [128, 118, 84, 0.45],
  [118, 136, 86, 0.4], [126, 124, 96, 0.4], [90, 130, 80, 0.45], [120, 134, 100, 0.45], [0, 0, 0, 0],
  [34, 72, 46, 0.6], [100, 138, 84, 0.45],
];
// keep in sync with tiles.py WATER / WATER_EPHEMERAL
const WATER = [52, 104, 146];
const WATER_EPH = [186, 172, 140];
const BAR = [204, 194, 168];          // sand and gravel bars, dry beds
const RIVER_SILT = [132, 122, 84];   // silt-laden river water

async function renderImage(level: number, x: number, y: number): Promise<{ img: Uint8ClampedArray; tr: { rid: number; ll: Float32Array }[] }> {
  const n = 1 << level;
  const span = 180 / n;
  const lon0 = -180 + x * span, lat0 = 90 - y * span;
  const M = TILE + 2;
  const lons = new Float64Array(M), lats = new Float64Array(M);
  for (let i = 0; i < M; i++) lons[i] = lon0 + (i - 0.5) / TILE * span;
  for (let j = 0; j < M; j++) lats[j] = lat0 - (j - 0.5) / TILE * span;
  const pxM = span / TILE * Math.PI / 180 * radiusM; // pixel size (m) north-south
  const { win, ready } = windowFor(lons, lats);
  await ready;
  // T1 slope (m/m) for meander suppression in steep reaches
  const slopeAt = (lon: number, lat: number) => {
    const fx = (lon + 180) / 360 * win.W - 0.5, fy = (90 - lat) / 180 * win.H - 0.5;
    const ix = Math.round(fx), iy = Math.round(fy);
    const pxE = 2 * Math.PI * radiusM / win.W * Math.max(0.05, Math.cos(lat * Math.PI / 180));
    const pxN = Math.PI * radiusM / win.H;
    return Math.hypot((win.h(ix + 1, iy) - win.h(ix - 1, iy)) / (2 * pxE), (win.h(ix, iy + 1) - win.h(ix, iy - 1)) / (2 * pxN));
  };
  let riv = null;
  try { riv = await rasterRivers(level, lon0, lat0, span, M, pxM, slopeAt); } catch (e) { riv = null; }
  const { h, ice, tmp, lake, wcl, ljit, lfr, lnz, pfr, veg } = await refine(lons, lats, M, M, Math.max(2 * pxM, 25), riv ? riv.damp : null, win, true);
  const lm = await lakeMap;
  const img = new Uint8ClampedArray(TILE * TILE * 4);
  // hillshade: sun from the NW at 45°, vertical exaggeration easing off as pixels shrink
  const zf = Math.min(7, Math.max(1.6, 7 * Math.sqrt(pxM / 5900)));
  const az = 315 * Math.PI / 180, alt = 45 * Math.PI / 180;
  const sAlt = Math.sin(alt), cAlt = Math.cos(alt);
  const col = [0, 0, 0], rc = [0, 0, 0];
  const soil = [0, 0, 0];
  const vl = volcanoesIn(lons[0], lons[M - 1], lats[0], lats[M - 1]);
  const crownImg = crownIn(lons[0], lons[M - 1], lats[0], lats[M - 1]);
  const vs: VolcSurface = { ash: 0, flow: 0, cinder: 0, glow: 0, lake: false };
  const VASH = [128, 122, 114], VFLOW = [44, 41, 41], VCIN = [98, 58, 46];
  const vin: VegIn = { W: 0, B: 0, G: 0, tw: 0, tc: 0, soil, special: 0, px: 0, py: 0, pz: 0, pxM, slope: 0, shadeN: 0, valley: 0, elev: 0 };
  for (let j = 0; j < TILE; j++) {
    const lat = lats[j + 1];
    const dx = pxM * Math.max(0.05, Math.cos(lat * Math.PI / 180));
    const la = lat * Math.PI / 180, cl = Math.cos(la), hemi = lat >= 0 ? 1 : -1;
    for (let i = 0; i < TILE; i++) {
      const k = (j + 1) * M + (i + 1);
      const k0 = k;
      let e = h[k];
      const lk = lake[k];
      const inLake = lk > -1e8 && e + ljit[k] < lk + Math.min(0, (lfr[k] + lnz[k] - 0.55) * 60);
      let land = e > 0 && !inLake;
      if (lk > -1e8 && e > 0 && !inLake && e < lk + 0.5) land = true;
      const ic = ice[k];
      const wc = wcl[k];
      const wet = wc >= 32 ? wc - 32 : 0;
      const lo = lons[i + 1] * Math.PI / 180;
      const wx = radiusM * cl * Math.cos(lo), wy = radiusM * cl * Math.sin(lo), wz = radiusM * Math.sin(la);
      // surface gradient (lake shores against the flat lake surface, not the drowned floor)
      const g = (v: number, kk: number) => Math.max(lake[kk] > -1e8 && v < lake[kk] ? lake[kk] : v, 0);
      const gx = (g(h[k + 1], k + 1) - g(h[k - 1], k - 1)) / (2 * dx);
      const gy = -(g(h[k + M], k + M) - g(h[k - M], k - M)) / (2 * pxM);
      const slopeT = Math.hypot(gx, gy);
      let pond = false;
      if (land && wet > 0 && WET_POND[wet] > 0 && ic === 0) {
        // small ponds / oxbows / thermokarst pools: ridged noise thresholded
        const wl = wet === 1 ? 2600 : wet === 6 ? 900 : 1500;
        if (wl > 5 * pxM) {
          let v = perlin(wx / wl + 11.3, wy / wl + 5.1, wz / wl + 2.7) * 0.7 + perlin(wx / (wl * 0.37) + 3.3, wy / (wl * 0.37), wz / (wl * 0.37) + 9.1) * 0.3;
          // ponds cluster (old channel belts, low patches) rather than sprinkle evenly
          const W5 = wl * 6;
          const clu = perlin(wx / W5 - 7.7, wy / W5 + 3.1, wz / W5 + 1.9);
          pond = v > 0.55 - WET_POND[wet] * 1.4 * Math.max(0, 1.9 * clu);
        }
      }
      const sp = veg.vSp[k];
      if (vl.length) {
        volcanoSurface(vl, wx, wy, wz, pxM, vs);
        if (vs.lake && land) { pond = true; }
      } else vs.ash = vs.flow = vs.cinder = vs.glow = 0;
      if (inLake || pond) {
        land = false; col[0] = WATER[0]; col[1] = WATER[1]; col[2] = WATER[2];
        if (inLake && sp === 10) lilies(wx, wy, wz, pxM, col);
        else if (inLake && sp === 56) broughtSea(wx, wy, wz, pxM, col);
        else if (inLake && sp === 24) {          // stillwater lake: a perfect mirror of the sky
          col[0] = 150; col[1] = 182; col[2] = 206;
        }
      } else if (land && lm && ic === 0 && e < 900 && isLake(lm, lons[i + 1], lat, Math.max(pxM, 60))) {
        land = false; col[0] = WATER[0]; col[1] = WATER[1]; col[2] = WATER[2];      // ice-scoured lake
      } else if (land && lm && ic === 0 && wet === 0 && pfr[k0] < 0.02 && e > 2 && glacialPond(lm, lons[i + 1], lat, pxM)) {
        land = false; col[0] = WATER[0]; col[1] = WATER[1]; col[2] = WATER[2];  // kettle / tarn
      } else if (ic === 1 || ic === 2) {
        const t = 1 + 0.03 * perlin(wx / 3000, wy / 3000, wz / 3000);
        col[0] = 240 * t; col[1] = 245 * t; col[2] = 250 * t;
        if (sp === 8) iceBlades(wx, wy, wz, pxM, col);
      }
      else if (ic === 3 && !land) { col[0] = 226; col[1] = 236; col[2] = 242; }
      else if (!land) {
        seaColour(e, tmp[k0], sp, col);
        if (sp === 2) coralTower(wx, wy, wz, pxM, col);
        else if (sp === 10) lilies(wx, wy, wz, pxM, col);
        else if (sp === 52) remnantReef(wx, wy, wz, pxM, col);
        else if (sp === 71) seaStacks(wx, wy, wz, pxM, col);
        else if (sp === 37) tidalFlat(wx, wy, wz, e, pxM, col);
        else if (sp === 39) heapedSea(wx, wy, wz, pxM, col);
      } else {
        vin.W = veg.vW[k]; vin.B = veg.vB[k]; vin.G = veg.vG[k]; vin.tw = veg.vTw[k]; vin.tc = veg.vTc[k];
        soil[0] = veg.vS[k * 3]; soil[1] = veg.vS[k * 3 + 1]; soil[2] = veg.vS[k * 3 + 2];
        vin.special = sp; vin.px = wx; vin.py = wy; vin.pz = wz;
        vin.slope = slopeT; vin.valley = veg.vVal[k]; vin.elev = e;
        vin.shadeN = Math.max(-1, Math.min(1, -gy * hemi / 0.35));
        const vf = Math.max(vs.ash, vs.flow, vs.cinder);
        if (vf > 0) {
          // bare volcanic ground: ash and pumice, fresh lava, red-black scoria
          vin.W *= 1 - vf; vin.G *= 1 - vf;
          for (let c = 0; c < 3; c++) {
            soil[c] += (VASH[c] - soil[c]) * vs.ash;
          }
        }
        vegPixel(vin, col);
        if (crownImg) crownSurface(wx, wy, wz, pxM, col);
        if (vs.cinder > 0) for (let c = 0; c < 3; c++) col[c] += (VCIN[c] - col[c]) * vs.cinder;
        if (vs.flow > 0) for (let c = 0; c < 3; c++) col[c] += (VFLOW[c] - col[c]) * vs.flow * 0.92;
        if (wet > 0) {
          const t = WET_TINT[wet];
          col[0] += (t[0] - col[0]) * t[3]; col[1] += (t[1] - col[1]) * t[3]; col[2] += (t[2] - col[2]) * t[3];
        }
        // beaches: the lowest gentle shore strip is sand (gravel in cold country)
        if (e < 3 && wet === 0 && slopeT < 0.12 && lk < -1e8) {
          const bt = Math.min(1, Math.max(0, (3 - e) / 2.5)) * 0.8 * Math.min(1, Math.max(0, (60 - pxM) / 40));
          if (bt > 0) {
            const cold = Math.min(1, Math.max(0, (10 - vin.tw) / 8));
            const S = [224 - 60 * cold, 212 - 50 * cold, 182 - 30 * cold];
            for (let c = 0; c < 3; c++) col[c] += (S[c] - col[c]) * bt;
          }
        }
        if (pfr[k0] > 0.02) {
          // salt pan: the lowest floor of an arid closed basin.  Lobed edge from warped
          // noise; brilliant white crust inside, buff mud rim
          const px = wx / 1000, py = wy / 1000, pz = wz / 1000;
          let nz = 0, f = 1 / 9, am = 0.6;
          for (let o = 0; o < 4 && 1 / f > 2 * pxM / 1000; o++) { nz += am * perlin(px * f + 7.7 * o, py * f + 3.1, pz * f - 2.9 * o); f *= 2.4; am *= 0.5; }
          const v = pfr[k0] + 0.45 * nz - 0.45;
          if (v > 0) {
            const core = Math.min(1, v / 0.25);
            const S = [212 + 34 * core, 204 + 40 * core, 182 + 56 * core];
            const a = Math.min(1, v / 0.06);
            for (let c = 0; c < 3; c++) col[c] += (S[c] - col[c]) * a;
          }
        }
      }
      if (land) {
        const gxz = gx * zf, gyz = gy * zf;
        const slope = Math.atan(Math.hypot(gxz, gyz));
        const aspect = Math.atan2(-gxz, gyz);
        const hs = Math.max(0, sAlt * Math.cos(slope) + cAlt * Math.sin(slope) * Math.cos(az - aspect));
        const dark = Math.max(0, sAlt - hs) / sAlt;
        const lite = Math.max(0, hs - sAlt) / (1 - sAlt);
        // keep in sync with tiles.py shade()
        for (let c = 0; c < 3; c++) { col[c] *= 1 - 0.72 * dark; col[c] += (255 - col[c]) * 0.28 * lite; }
        // rivers on top (flat water, no shading): floodplain, islands, bars, water, white water
        if (riv) {
          const fpv = riv.fp[k], isl = riv.isl[k];
          if (fpv > 0 || isl > 0) {
            // riparian corridor: floodplain forest and meadow, greenest in dry country
            vin.W = Math.max(veg.vW[k], 0.85); vin.B = 0; vin.G = 1; vin.valley = 1; vin.slope = 0;
            vegPixel(vin, rc);
            const dry = Math.min(1, Math.max(0, (0.75 - veg.vW[k]) / 0.5));
            const a = Math.max(fpv * (0.25 + 0.6 * dry), isl * 0.85);
            for (let c = 0; c < 3; c++) col[c] += (rc[c] - col[c]) * a;
          }
          if (riv.bar[k] > 0) for (let c = 0; c < 3; c++) col[c] += (0.5 * (BAR[c] + soil[c]) - col[c]) * riv.bar[k];
          if (riv.cov[k] > 0) {
            const a = riv.cov[k] * (riv.eph[k] ? 0.6 : 1);
            const tu = riv.tur[k] * 0.5, dp = 1 - 0.16 * riv.deep[k];
            for (let c = 0; c < 3; c++) {
              const wc2 = riv.eph[k] ? WATER_EPH[c] : (WATER[c] + (RIVER_SILT[c] - WATER[c]) * tu) * dp;
              col[c] += (wc2 - col[c]) * a;
            }
            if (riv.foam[k] > 0) for (let c = 0; c < 3; c++) col[c] += (238 - col[c]) * riv.foam[k] * a * 0.8;
          }
        }
      }
      if (vs.glow > 0) for (let c = 0; c < 3; c++) col[c] += ([255, 118, 36][c] - col[c]) * vs.glow;
      if (vl.length) {
        const a = volcanoPlume(vl, wx, wy, wz, pxM);
        if (a > 0) for (let c = 0; c < 3; c++) col[c] += ([206, 204, 200][c] - col[c]) * a;
      }
      if (storm) {
        const a = stormCloud(storm, wx, wy, wz, radiusM, pxM);
        if (a > 0) for (let c = 0; c < 3; c++) col[c] += ([244, 245, 247][c] - col[c]) * a;
      }
      void e;
      const o = (j * TILE + i) * 4;
      img[o] = col[0]; img[o + 1] = col[1]; img[o + 2] = col[2]; img[o + 3] = 255;
    }
  }
  return { img, tr: riv ? riv.traces : [] };
}

async function renderHeights(level: number, x: number, y: number, size: number): Promise<Float32Array> {
  const n = 1 << level;
  const span = 180 / n;
  const lon0 = -180 + x * span, lat0 = 90 - y * span;
  const lons = new Float64Array(size), lats = new Float64Array(size);
  for (let i = 0; i < size; i++) lons[i] = lon0 + i / (size - 1) * span;
  for (let j = 0; j < size; j++) lats[j] = lat0 - j / (size - 1) * span;
  const cellM = span / (size - 1) * Math.PI / 180 * radiusM;
  // Mesh uses the smooth bicubic surface only: adding octaves here makes
  // neighbouring tiles at different LODs disagree at their edges (visible cracks).
  // The fine relief lives in the shaded imagery.
  void cellM;
  const { h, lake } = await refine(lons, lats, size, size, L0 * 2);
  for (let i = 0; i < h.length; i++) h[i] = Math.max(h[i], 0, lake[i]); // sea and lake surfaces flat
  return h;
}

self.onmessage = async (ev: MessageEvent) => {
  const m = ev.data;
  if (m.op === "init") {
    baseUrl = m.baseUrl; template = m.template; maxZ = m.maxZ; radiusM = m.radiusM;
    if (m.lakes) loadLakes(m.baseUrl + m.lakes);
    if (m.water) { waterSpec = m.water; waterHave = new Set(m.water.tiles); }
    if (m.veg) { vegSpec = m.veg; vegHave = new Set(m.veg.tiles); }
    const ps = m.veg?.powers?.storm;
    if (ps) {
      const la = ps.lat * Math.PI / 180, lo = ps.lon * Math.PI / 180;
      storm = {
        cx: [Math.cos(la) * Math.cos(lo), Math.cos(la) * Math.sin(lo), Math.sin(la)],
        e: [-Math.sin(lo), Math.cos(lo), 0],
        n: [-Math.sin(la) * Math.cos(lo), -Math.sin(la) * Math.sin(lo), Math.cos(la)],
        r: ps.r_km, eye: ps.eye_km, sgn: ps.south ? -1 : 1,
      };
    }
    initVeg(perlin);
    initVolcanoes(m.veg?.powers?.volcanoes, radiusM, perlin);
    initCrown(m.veg?.powers?.crown, radiusM, perlin);
    initRivers(m.baseUrl, m.rivers);
    return;
  }
  try {
    if (m.op === "image") {
      const { img, tr } = await renderImage(m.level, m.x, m.y);
      (self as any).postMessage({ id: m.id, img, tr }, [img.buffer]);
    } else if (m.op === "heights") {
      const h = await renderHeights(m.level, m.x, m.y, m.size);
      (self as any).postMessage({ id: m.id, h }, [h.buffer]);
    }
  } catch (e) {
    (self as any).postMessage({ id: m.id, error: String(e) });
  }
};
