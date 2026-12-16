/**
 * Rivers for the deep-zoom renderer (Stage 6 vectors).
 *
 * Lines come from rivers/{i}_{j}.bin chunks (see pipeline/worldgen/export/rivers.py).
 * Each vertex carries the river's discharge and its channel form, worked out by
 * the pipeline from slope, discharge, sediment supply and confinement:
 *
 *  - meandering: the channel follows a Kinoshita curve around the valley axis
 *    (the shape real meanders take: direction = theta sin(s) plus skew terms).
 *    The amplitude theta varies per bend and per river, so some reaches wander
 *    gently while others loop tightly (sinuosity ~1.1 to ~3); a few old loops
 *    survive as oxbow lakes on the floodplain;
 *  - braided (steep, gravel-laden, glacial or desert rivers): a wide pale bed
 *    of bars with several water threads crossing each other;
 *  - anabranching (big, low-gradient rivers): the channel splits around long
 *    vegetated islands and sand bars;
 *  - confined (gorges and canyons): narrow and nearly straight, white water on
 *    the steepest reaches.
 * Widths vary along the course (pools, narrows, lake-like broads), estuaries
 * funnel out to the sea, and a floodplain belt is drawn along lowland rivers.
 * Everything is a pure function of the line data and distance from the mouth,
 * so neighbouring tiles agree exactly.
 */

export type Line = {
  order: number; flags: number; rid: number; endRid: number;
  lon: Float64Array; lat: Float64Array; q: Float64Array; s: Float64Array; a: Float64Array;
  ph: Float64Array; th: Float64Array; br: Float64Array; an: Float64Array; fpw: Float64Array;
  sl: Float64Array; cf: Float64Array;
  x0: number; x1: number; y0: number; y1: number;
};

export const F_EPHEMERAL = 1, F_SEASONAL = 2, F_DISTRIB = 4, F_KARST = 8, F_INLAND = 16, F_ESTUARY = 64;

let spec: { url: string; chunkDeg: number; chunks: string[] } | null = null;
let base = "";
let have = new Set<string>();
const chunks = new Map<string, Promise<Line[]>>();

export function initRivers(baseUrl: string, s: any) {
  if (!s) return;
  spec = s; base = baseUrl; have = new Set(s.chunks);
}

function chaikin(v: number[][], it = 2): number[][] {
  for (let k = 0; k < it && v.length > 2; k++) {
    const o: number[][] = [v[0]];
    for (let i = 0; i < v.length - 1; i++) {
      const a = v[i], b = v[i + 1];
      o.push(a.map((x, j) => 0.75 * x + 0.25 * b[j]));
      o.push(a.map((x, j) => 0.25 * x + 0.75 * b[j]));
    }
    o.push(v[v.length - 1]);
    v = o;
  }
  return v;
}

const VB = 30; // bytes per vertex
function parse(buf: ArrayBuffer): Line[] {
  const dv = new DataView(buf);
  const n = dv.getUint32(0, true);
  let o = 4;
  const out: Line[] = [];
  for (let i = 0; i < n; i++) {
    const nv = dv.getUint16(o, true), order = dv.getUint8(o + 2), flags = dv.getUint8(o + 3);
    const rid = dv.getInt32(o + 4, true), endRid = dv.getInt32(o + 8, true);
    o += 12;
    let v: number[][] = [];
    let prevLon = 0;
    for (let k = 0; k < nv; k++) {
      let lon = dv.getFloat32(o, true);
      if (k > 0) { while (lon - prevLon > 180) lon -= 360; while (lon - prevLon < -180) lon += 360; }
      prevLon = lon;
      v.push([lon, dv.getFloat32(o + 4, true), dv.getFloat32(o + 8, true), dv.getFloat32(o + 12, true),
        dv.getFloat32(o + 16, true), dv.getFloat32(o + 20, true),
        dv.getUint8(o + 24), dv.getUint8(o + 25) / 255, dv.getUint8(o + 26) / 255, dv.getUint8(o + 27) / 4,
        Math.pow(10, dv.getUint8(o + 28) / 40 - 6), dv.getUint8(o + 29) / 255]);
      o += VB;
    }
    v = chaikin(v, flags & F_DISTRIB ? 1 : 2);
    const m = v.length;
    const f = () => new Float64Array(m);
    const L: Line = {
      order, flags, rid, endRid,
      lon: f(), lat: f(), q: f(), s: f(), a: f(), ph: f(), th: f(), br: f(), an: f(), fpw: f(), sl: f(), cf: f(),
      x0: Infinity, x1: -Infinity, y0: Infinity, y1: -Infinity,
    };
    v.forEach((p, k) => {
      L.lon[k] = p[0]; L.lat[k] = p[1]; L.q[k] = p[2]; L.s[k] = p[3]; L.a[k] = p[4]; L.ph[k] = p[5];
      L.th[k] = p[6]; L.br[k] = p[7]; L.an[k] = p[8]; L.fpw[k] = p[9]; L.sl[k] = p[10]; L.cf[k] = p[11];
      L.x0 = Math.min(L.x0, p[0]); L.x1 = Math.max(L.x1, p[0]); L.y0 = Math.min(L.y0, p[1]); L.y1 = Math.max(L.y1, p[1]);
    });
    out.push(L);
    if (flags & F_DISTRIB) { wiggleLine(L); deltaBranches(L, out, 0); L.x0 = Infinity; bbox(L); }
  }
  return out;
}

function bbox(L: Line) {
  L.x0 = Infinity; L.x1 = -Infinity; L.y0 = Infinity; L.y1 = -Infinity;
  for (let k = 0; k < L.lon.length; k++) {
    L.x0 = Math.min(L.x0, L.lon[k]); L.x1 = Math.max(L.x1, L.lon[k]); L.y0 = Math.min(L.y0, L.lat[k]); L.y1 = Math.max(L.y1, L.lat[k]);
  }
}

const KM_DEG = 111.32;
/** distributaries: bake an irregular course into the geometry (no draw-time wander), so
 *  branches can start exactly on their parent */
function wiggleLine(L: Line) {
  const n = L.lon.length;
  if (n < 3) return;
  const cl = Math.cos(L.lat[0] * Math.PI / 180);
  const seed = (L.rid * 2654435761) >>> 0;
  let d = 0;
  const dx = new Float64Array(n), dy = new Float64Array(n);
  for (let k = 0; k < n; k++) {
    if (k) d += Math.hypot((L.lon[k] - L.lon[k - 1]) * cl, L.lat[k] - L.lat[k - 1]) * KM_DEG;
    const k0 = Math.max(0, k - 1), k1 = Math.min(n - 1, k + 1);
    const ex = (L.lon[k1] - L.lon[k0]) * cl, ey = L.lat[k1] - L.lat[k0], el = Math.hypot(ex, ey) || 1;
    const off = (0.5 * cnoise(d / 4, seed + 1) + 0.22 * cnoise(d / 1.3, seed + 2)) * Math.min(1, d / 2);   // km
    dx[k] = -ey / el * off / (KM_DEG * cl); dy[k] = ex / el * off / KM_DEG;
  }
  for (let k = 1; k < n; k++) { L.lon[k] += dx[k]; L.lat[k] += dy[k]; }
}

/** A delta's distributary network: every channel sheds side branches at irregular
 *  intervals; a branch diverges 25-50 degrees, wanders, and swings back toward the
 *  seaward direction; branches branch again (3 levels), and some end short of the
 *  sea like the backwater channels of real deltas.  Built once per chunk, so every
 *  tile sees the same network. */
function deltaBranches(P: Line, out: Line[], depth: number) {
  const n = P.lon.length;
  if (n < 3 || depth > 2) return;
  const cl = Math.cos(P.lat[0] * Math.PI / 180);
  const cum = new Float64Array(n);
  for (let k = 1; k < n; k++) cum[k] = cum[k - 1] + Math.hypot((P.lon[k] - P.lon[k - 1]) * cl, P.lat[k] - P.lat[k - 1]) * KM_DEG;
  const Lt = cum[n - 1];
  if (Lt < 3) return;
  const seed = (P.rid * 2654435761 + depth * 977) >>> 0;
  // seaward direction of the whole parent channel: branches swing back to it
  const phiT = Math.atan2(P.lat[n - 1] - P.lat[0], (P.lon[n - 1] - P.lon[0]) * cl);
  const sp = Math.min(9, Math.max(1.5, Lt / (7 - 2 * depth)));
  const prob = [0.7, 0.45, 0.3][depth];
  let k = 0;
  for (let m = 0; ; m++) {
    const dc = sp * (m + 0.5 + 0.7 * (hash2(m, seed + 1) - 0.5));
    if (dc > Lt - 1.5) break;
    if (hash2(m, seed + 2) > prob) continue;
    while (k < n - 2 && cum[k + 1] < dc) k++;
    const t = (dc - cum[k]) / Math.max(cum[k + 1] - cum[k], 1e-9);
    const lon0 = P.lon[k] + (P.lon[k + 1] - P.lon[k]) * t, lat0 = P.lat[k] + (P.lat[k + 1] - P.lat[k]) * t;
    const hx = (P.lon[k + 1] - P.lon[k]) * cl, hy = P.lat[k + 1] - P.lat[k];
    const phi = Math.atan2(hy, hx);
    const side = hash2(m, seed + 3) < 0.5 ? -1 : 1;
    const ang = side * (25 + 25 * hash2(m, seed + 4)) * Math.PI / 180;
    const rem = Lt - dc;
    const blen = rem * (0.45 + 0.65 * hash2(m, seed + 5));
    const step = Math.max(0.2, blen / 40);
    const nb = Math.max(3, Math.ceil(blen / step) + 1);
    const q0 = P.q[k] * (0.12 + 0.25 * hash2(m, seed + 6));
    const bs = (P.rid * 31 + m * 7919 + (depth + 1) * 1000003) | 0;
    const f = () => new Float64Array(nb);
    const B: Line = {
      order: P.order, flags: (P.flags & (F_INLAND | F_SEASONAL | F_EPHEMERAL)) | F_DISTRIB, rid: bs, endRid: -1,
      lon: f(), lat: f(), q: f(), s: f(), a: f(), ph: f(), th: f(), br: f(), an: f(), fpw: f(), sl: f(), cf: f(),
      x0: 0, x1: 0, y0: 0, y1: 0,
    };
    let x = lon0 * cl, y = lat0, dd = 0;
    const sb = (bs * 2654435761) >>> 0;
    for (let i = 0; i < nb; i++) {
      B.lon[i] = x / cl; B.lat[i] = y;
      B.q[i] = q0; B.s[i] = P.s[k] - dd * 1000 / 1000; B.a[i] = P.a[k]; B.fpw[i] = P.fpw[k] * 0.5;
      B.sl[i] = P.sl[k]; B.th[i] = 20;
      let rel0 = phi + ang - phiT; rel0 = Math.atan2(Math.sin(rel0), Math.cos(rel0));
      const psi = rel0 * Math.exp(-dd / (0.45 * blen)) + 0.45 * cnoise(dd / 2.2, sb + 1) + 0.2 * cnoise(dd / 0.7, sb + 2);
      x += Math.cos(phiT + psi) * step / KM_DEG; y += Math.sin(phiT + psi) * step / KM_DEG;
      dd += step;
    }
    bbox(B);
    out.push(B);
    deltaBranches(B, out, depth + 1);
  }
}


function chunk(key: string): Promise<Line[]> {
  let p = chunks.get(key);
  if (!p) {
    p = fetch(base + spec!.url.replace("{c}", key))
      .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(String(r.status)))))
      .then(parse)
      .catch(() => []);
    chunks.set(key, p);
  }
  return p;
}

/** Lines whose bounding box meets [lonA, lonB] x [latA, latB] (deduplicated). */
export async function linesIn(lonA: number, lonB: number, latA: number, latB: number): Promise<{ L: Line; shift: number }[]> {
  if (!spec) return [];
  const d = spec.chunkDeg, nx = 360 / d, ny = 180 / d;
  const keys: [string, number][] = [];
  for (let i = Math.floor((lonA + 180) / d); i <= Math.floor((lonB + 180) / d); i++)
    for (let j = Math.max(0, Math.floor((90 - latB) / d)); j <= Math.min(ny - 1, Math.floor((90 - latA) / d)); j++) {
      const ii = ((i % nx) + nx) % nx;
      const k = `${ii}_${j}`;
      if (have.has(k)) keys.push([k, i - ii]);
    }
  const seen = new Set<Line>();
  const out: { L: Line; shift: number }[] = [];
  for (const [k, sh] of keys) {
    const ls = await chunk(k);
    for (const L of ls) {
      if (seen.has(L)) continue;
      for (const s of [sh * d, sh * d - 360, sh * d + 360]) {
        if (L.x1 + s < lonA || L.x0 + s > lonB || L.y1 < latA || L.y0 > latB) continue;
        seen.add(L);
        out.push({ L, shift: s });
        break;
      }
    }
  }
  return out;
}

// ---------------------------------------------------------------- helpers
export const visibleQ = (level: number) => 3000 / Math.pow(3, level - 0);
export const importance = (q: number, a: number) => Math.max(q, a * 0.004);
/** bankfull width (m): w ~ 4.5 Q^0.5 (Leopold & Maddock), at least a brook */
const width_m = (q: number) => Math.max(4.5 * Math.sqrt(Math.max(q, 0)), 1.5);

function hash(n: number) {
  let x = (n | 0) ^ 0x9e3779b9;
  x = Math.imul(x ^ (x >>> 16), 0x85ebca6b);
  x = Math.imul(x ^ (x >>> 13), 0xc2b2ae35);
  return ((x ^ (x >>> 16)) >>> 0) / 4294967296;
}
const hash2 = (a: number, b: number) => hash(Math.imul(a | 0, 73856093) ^ Math.imul(b | 0, 19349663));

/** smooth 1D value noise in [0, 1] */
function vnoise(t: number, seed: number) {
  const i = Math.floor(t), f = t - i;
  const u = f * f * (3 - 2 * f);
  return hash2(i, seed) * (1 - u) + hash2(i + 1, seed) * u;
}
/** smooth 2D value noise in [0, 1] */
function vnoise2(x: number, y: number, seed: number) {
  const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j;
  const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  const h = (a: number, b: number) => hash(Math.imul(a | 0, 73856093) ^ Math.imul(b | 0, 19349663) ^ Math.imul(seed, 83492791));
  const a = h(i, j), b = h(i + 1, j), c = h(i, j + 1), d = h(i + 1, j + 1);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
/** domain-warped fbm in about [0, 1]: irregular blobs with no preferred shape */
function fbm2(x: number, y: number, seed: number) {
  const wx = x + 0.9 * (vnoise2(x * 0.6, y * 0.6, seed + 101) - 0.5), wy = y + 0.9 * (vnoise2(x * 0.6 + 7, y * 0.6, seed + 103) - 0.5);
  return 0.55 * vnoise2(wx, wy, seed) + 0.3 * vnoise2(2.1 * wx + 3, 2.1 * wy, seed + 1) + 0.15 * vnoise2(4.3 * wx, 4.3 * wy + 5, seed + 2);
}
const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);

// ---------------------------------------------------------------- channel planform
/** smooth (C1) Catmull-Rom value noise in about [-1, 1] -- no plateaus at lattice points */
function cnoise(t: number, seed: number) {
  const i = Math.floor(t), f = t - i;
  const p0 = 2 * hash2(i - 1, seed) - 1, p1 = 2 * hash2(i, seed) - 1, p2 = 2 * hash2(i + 1, seed) - 1, p3 = 2 * hash2(i + 2, seed) - 1;
  return 0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f * f * f);
}
/** relative frequencies and weights of the bend spectrum: incommensurate partials beat
 *  against each other, so bend size and spacing vary irregularly with no repeat */
const WANDER = [12000, 5200, 2300, 1000, 450, 200, 90];
const BEND = [[0.5, 1.0], [0.74, 0.85], [1.05, 0.6], [1.47, 0.32], [2.2, 0.12]];
/** Meander loops.  The channel direction (relative to the valley) is integrated along
 *  its own length, so bends can double back into loops and near cut-offs.  To stay
 *  identical in every tile, each line is cut into stretches of ~5 wavelengths with ends
 *  on the axis (line ends + evenly spaced phases); a stretch is integrated, scaled to its
 *  chord and sheared back onto the axis with a smooth correction (angles at the ends are
 *  kept, so stretches join without kinks).  Output: (along, across) deviation in
 *  wavelengths at phase p. */
const LOOP_N = 48;                       // integration steps per wavelength
type Stretch = { key: string; p0: number; p1: number; X: Float64Array; Y: Float64Array };
let lastStretch: Stretch | null = null;
function loopDev(L: Line, p: number, seed: number, out: number[]) {
  const n = L.ph.length;
  const pA = L.ph[0], pB = L.ph[n - 1];                  // phase falls downstream
  const len = Math.abs(pA - pB);
  if (len < 0.3) { out[0] = 0; out[1] = 0; return; }
  const nA = Math.max(1, Math.round(len / 5)), seg = len / nA, dir = pB < pA ? -1 : 1;
  const m = Math.min(nA - 1, Math.max(0, Math.floor(Math.abs(p - pA) / seg)));
  const p0 = pA + dir * m * seg, p1 = pA + dir * (m + 1) * seg;
  const key = L.rid + ":" + pA + ":" + m;
  let S = lastStretch;
  if (!S || S.key !== key) {
    const N = Math.max(8, Math.ceil(seg * LOOP_N));
    const X = new Float64Array(N + 1), Y = new Float64Array(N + 1), TH = new Float64Array(N + 1);
    let kk = 0;
    for (let i = 0; i <= N; i++) {                        // direction angle along the stretch
      const pp = p0 + (p1 - p0) * i / N;
      while (kk < n - 2 && (pp - L.ph[kk + 1]) * dir > 0) kk++;
      const pa = L.ph[kk], pb = L.ph[kk + 1];
      const tt = pa === pb ? 0 : Math.min(1, Math.max(0, (pp - pa) / (pb - pa)));
      const th = (L.th[kk] + (L.th[kk + 1] - L.th[kk]) * tt) * Math.PI / 180;
      const pw = pp + 0.3 * cnoise(pp / 2.5, seed + 3);
      let y = 0;
      for (let j = 0; j < BEND.length; j++) {
        const fj = BEND[j][0] * (0.9 + 0.2 * hash2(j, seed + 50));
        y += BEND[j][1] * Math.sin(2 * Math.PI * fj * pw + 6.2832 * hash2(j, seed + 40));
      }
      const env = Math.min(1.35, Math.max(0.15, 0.6 + 0.6 * cnoise(pp / 6, seed + 9)));
      const raw = 1.05 * th * env * y / 1.6;
      TH[i] = 2.2 * Math.tanh(raw / 2.2);
    }
    const ds = seg / N;
    for (let i = 1; i <= N; i++) {
      const a = 0.5 * (TH[i - 1] + TH[i]);
      X[i] = X[i - 1] + Math.cos(a) * ds; Y[i] = Y[i - 1] + Math.sin(a) * ds;
    }
    const sc = seg / Math.max(X[N], 0.2 * seg), yE = Y[N] * sc;
    for (let i = 0; i <= N; i++) {
      const u = i / N, sm = u * u * u * (10 - 15 * u + 6 * u * u);   // C2 smoothstep: end angles kept
      X[i] = X[i] * sc - u * seg; Y[i] = Y[i] * sc - yE * sm;
    }
    S = lastStretch = { key, p0, p1, X, Y };
  }
  const N = S.X.length - 1;
  const f = Math.min(N, Math.max(0, (p - S.p0) / (S.p1 - S.p0) * N)), i0 = Math.min(N - 1, Math.floor(f)), w = f - i0;
  out[0] = S.X[i0] + (S.X[i0 + 1] - S.X[i0]) * w;
  out[1] = S.Y[i0] + (S.Y[i0 + 1] - S.Y[i0]) * w;
}

/** lateral offset of the channel from the smoothed valley axis, in wavelengths,
 *  at meander phase p (wavelengths, continuous along the river) */
function bendOffset(p: number, th: number, seed: number) {
  const pw = p + 0.35 * cnoise(p / 2.5, seed + 3);
  let y = 0;
  for (let j = 0; j < BEND.length; j++) {
    const fj = BEND[j][0] * (0.9 + 0.2 * hash2(j, seed + 50));
    y += BEND[j][1] * Math.sin(2 * Math.PI * fj * pw + 6.2832 * hash2(j, seed + 40)) / fj;
  }
  const env = Math.min(1.3, Math.max(0.1, 0.55 + 0.6 * cnoise(p / 6, seed + 9)));   // tight vs gentle reaches
  return 0.075 * Math.pow(Math.min(th, 100) / 60, 1.2) * env * y;
}

// ---------------------------------------------------------------- raster
export type Raster = {
  cov: Float32Array;       // open water 0..1
  eph: Uint8Array;         // 1 = ephemeral (dashed) channel pixel
  damp: Float32Array;      // 0 on the channel / floodplain floor .. 1 away from rivers
  bar: Float32Array;       // sand / gravel bars and dry beds 0..1
  isl: Float32Array;       // vegetated river islands 0..1
  fp: Float32Array;        // floodplain belt 0..1
  fpe: Float32Array;       // normalised distance to the floodplain edge (<1 inside)
  foam: Float32Array;      // white water 0..1
};

type CP = { x: number; y: number; s: number; u: number; w: number; br: number; an: number; cf: number; sl: number; imp: number };
type AxisPt = { x: number; y: number; nx: number; ny: number; k: number; t: number };

/**
 * Rasterise rivers into an M x M lattice whose pixel (i, j) centre is at
 * lon0 + (i - 0.5) * dl, lat0 - (j - 0.5) * dl (the renderer's lattice).
 */
export async function rasterRivers(level: number, lon0: number, lat0: number, span: number, M: number,
  pxM: number, _slopeAt: (lon: number, lat: number) => number): Promise<Raster | null> {
  const qv = visibleQ(level);
  const dl = span / (M - 2);
  const marginDeg = Math.max(span * 0.08, 0.22);
  const lines = await linesIn(lon0 - marginDeg, lon0 + span + marginDeg, lat0 - span - marginDeg, lat0 + marginDeg);
  if (!lines.length) return null;
  const MM = M * M;
  const R: Raster = {
    cov: new Float32Array(MM), eph: new Uint8Array(MM), damp: new Float32Array(MM).fill(1),
    bar: new Float32Array(MM), isl: new Float32Array(MM), fp: new Float32Array(MM), fpe: new Float32Array(MM).fill(9), foam: new Float32Array(MM),
  };
  const latC = lat0 - span / 2;
  const cosC = Math.max(0.05, Math.cos(latC * Math.PI / 180));
  const mPerDeg = pxM / dl;
  // local metric frame (metres east / north of the tile's NW corner)
  const X = (lon: number) => (lon - lon0) * cosC * mPerDeg;
  const Y = (lat: number) => (lat - lat0) * mPerDeg;
  const tileW = span * cosC * mPerDeg, tileH = span * mPerDeg;
  const toPx = (x: number) => x / pxM + 0.5, toPy = (y: number) => -y / pxM + 0.5;
  lines.sort((a, b) => b.L.q[b.L.q.length - 1] - a.L.q[a.L.q.length - 1]);
  const mainPts = new Map<number, { s: number; x: number; y: number }[]>();

  for (const { L, shift } of lines) {
    if (L.flags & F_KARST) continue;
    const n = L.lon.length;
    let impMax = 0, wMax = 0, fpMax = 0;
    for (let k = 0; k < n; k++) {
      impMax = Math.max(impMax, importance(L.q[k], L.a[k]));
      wMax = Math.max(wMax, width_m(L.q[k])); fpMax = Math.max(fpMax, L.fpw[k]);
    }
    if (impMax < qv) continue;
    const isDist = (L.flags & F_DISTRIB) !== 0;
    const eph = (L.flags & F_EPHEMERAL) !== 0;
    const estu = (L.flags & F_ESTUARY) !== 0;
    const seed = (L.rid * 2654435761) >>> 0;
    // axis in metres, cumulative length
    const ax = new Float64Array(n), ay = new Float64Array(n), av = new Float64Array(n);
    for (let k = 0; k < n; k++) {
      ax[k] = X(L.lon[k] + shift); ay[k] = Y(L.lat[k]);
      if (k) av[k] = av[k - 1] + Math.hypot(ax[k] - ax[k - 1], ay[k] - ay[k - 1]);
    }
    // vertex normals (averaged over the two adjacent segments) so offsets bend smoothly
    const vnx = new Float64Array(n), vny = new Float64Array(n);
    for (let k = 0; k < n; k++) {
      const k0 = Math.max(0, k - 1), k1 = Math.min(n - 1, k + 1);
      const dx = ax[k1] - ax[k0], dy = ay[k1] - ay[k0], d = Math.hypot(dx, dy) || 1;
      vnx[k] = -dy / d; vny[k] = dx / d;
    }
    const reach = Math.max(14 * wMax, 1300 * fpMax, 3 * pxM) + 2500 + 40 * width_m(L.q[n - 1]) + (estu ? 60 * wMax : 0);
    let ka = n, kb = -1;
    for (let k = 0; k < n; k++) {
      if (ax[k] > -reach && ax[k] < tileW + reach && ay[k] < reach && ay[k] > -tileH - reach) { ka = Math.min(ka, k); kb = Math.max(kb, k); }
    }
    if (kb < 0) continue;
    ka = Math.max(0, ka - 1); kb = Math.min(n - 1, kb + 1);
    const lerp = (arr: Float64Array, k: number, t: number) => arr[k] + (arr[Math.min(k + 1, n - 1)] - arr[k]) * t;
    const axisAt = (v: number, o: AxisPt) => {
      let lo = 0, hi = n - 1;
      v = Math.min(av[n - 1], Math.max(0, v));
      while (hi - lo > 1) { const m = (lo + hi) >> 1; if (av[m] <= v) lo = m; else hi = m; }
      const sl = av[hi] - av[lo] || 1, t = (v - av[lo]) / sl;
      o.x = ax[lo] + (ax[hi] - ax[lo]) * t; o.y = ay[lo] + (ay[hi] - ay[lo]) * t;
      const nx = vnx[lo] + (vnx[hi] - vnx[lo]) * t, ny = vny[lo] + (vny[hi] - vny[lo]) * t, nl = Math.hypot(nx, ny) || 1;
      o.nx = nx / nl; o.ny = ny / nl; o.k = lo; o.t = t;
    };
    const widthAt = (k: number, t: number, u: number, s: number) => {
      const q = lerp(L.q, k, t);
      let w = width_m(q);
      const an = lerp(L.an, k, t), cf = lerp(L.cf, k, t);
      // pools and narrows; lake-like broads on big gentle rivers; narrows in gorges
      w *= (0.72 + 0.56 * vnoise(u / 7, seed + 3)) * (1 - 0.4 * cf) * (1 + 0.5 * an);
      const broad = Math.max(0, vnoise(u / 90, seed + 7) - 0.82) / 0.18;
      w *= 1 + 3.5 * broad * broad * an;
      // estuary funnel: widens 3-8x toward the mouth over a convergence length of ~20 W
      if (estu) {
        const w0 = width_m(L.q[n - 1]), Lb = Math.min(20 * w0, 30000);
        const F = Math.min(8, 3 + 1.2 * Math.log10(Math.max(L.q[n - 1], 100) / 100));
        w *= 1 + (F - 1) * Math.exp(-Math.max(0, s - L.s[n - 1] * 1000) / Lb);
      }
      return w;
    };
    const mkPoint = (o: AxisPt, oy: number): CP => {
      const k = o.k, t = o.t;
      const s = lerp(L.s, k, t) * 1000;
      return {
        x: o.x + o.nx * oy, y: o.y + o.ny * oy, s, u: 11 * lerp(L.ph, k, t), w: widthAt(k, t, 11 * lerp(L.ph, k, t), s),
        br: lerp(L.br, k, t), an: lerp(L.an, k, t), cf: lerp(L.cf, k, t), sl: lerp(L.sl, k, t),
        imp: importance(lerp(L.q, k, t), lerp(L.a, k, t)),
      };
    };
    const Wref = width_m(L.q[(ka + kb) >> 1]);

    const pts: CP[] = [];
    const a0: AxisPt = { x: 0, y: 0, nx: 0, ny: 0, k: 0, t: 0 }, a1: AxisPt = { x: 0, y: 0, nx: 0, ny: 0, k: 0, t: 0 };
    {
      // channel = smoothed valley axis + lateral offset.  Bends ride on the continuous
      // meander phase (so they do not jump at confluences); a broad, fixed-scale wander
      // in metres gives curvature at valley scale too.  The offset tapers to zero at
      // both ends so mouths and outlets stay put.
      const lamR = Math.min(11 * width_m(L.q[n - 1]), 6000);
      const sEnd = L.s[n - 1] * 1000, sBeg = L.s[0] * 1000;
      const bends = !isDist && !eph;
      const step = Math.max(pxM * 0.7, Math.min(Wref * 0.4, 11 * Wref / 60), 1);
      const nSeg = Math.min(30000, Math.max(2, Math.ceil((av[kb] - av[ka]) / step)));
      const bstride = Math.max(1, Math.round(3 * pxM / step));
      const dv = [0, 0];
      const belt: ({ x: number; y: number; b: number; f: number; tint: boolean } | null)[] = [];
      for (let i = 0; i <= nSeg; i++) {
        const a0v = av[ka] + (av[kb] - av[ka]) * i / nSeg;
        axisAt(a0v, a0);
        const k = a0.k, t = a0.t;
        const sM = lerp(L.s, k, t) * 1000;
        // taper the offset only at true ends: a mouth (into sea or lake) and a distributary's
        // apex.  Segments of one river meet at confluences and must not be pinched there.
        const taper = Math.min(1, L.endRid < 0 ? Math.abs(sEnd - sM) / (3 * lamR) : 1, isDist ? Math.abs(sM - sBeg) / (1.5 * lamR) : 1);
        const tp = taper * taper * (3 - 2 * taper);
        const th = lerp(L.th, k, t);
        const lam = 12 * width_m(lerp(L.q, k, t));                 // phase wavelength (chord) 12 W
        let off = (2400 * cnoise(sM / 30000, seed + 20) + 4200 * cnoise(sM / 70000, seed + 21)) * Math.min(1, 0.3 + th / 80);
        // multi-scale wander at fixed scales, so creeks are as irregular as rivers; an
        // octave shows once it spans ~5 px and only where it is longer than ~8 widths
        const wq = width_m(lerp(L.q, k, t)), cf = lerp(L.cf, k, t);
        for (let o = 0; o < WANDER.length; o++) {
          const S = WANDER[o] * (0.85 + 0.3 * hash2(o, seed + 60));
          const f = Math.min(1, Math.max(0, (S / pxM - 5) / 10)) * Math.min(1, Math.max(0, S / (8 * wq) - 1));
          if (f > 0) off += 0.1 * S * (1 - 0.4 * cf) * f * cnoise(sM / S, seed + 61 + o);
        }
        if (isDist) off = 0;
        // floodplain belt follows the meander-belt centre, width varying along the river
        if (i % bstride === 0 || i === nSeg) {
          const q = lerp(L.q, k, t);
          if (importance(q, lerp(L.a, k, t)) >= qv) {
            const fpw = lerp(L.fpw, k, t) * 1000, br = lerp(L.br, k, t);
            const lamv = 11 * wq * Math.max(0.3, 1 - Math.pow(th / 125, 2) * 0.7);
            const beltM = (eph || isDist ? 0 : 0.5 * lamv * Math.pow(th / 110, 1.2)) + wq * (1 + 3.2 * br) * 0.6;
            const fv = 0.35 + 1.3 * clamp01(0.5 + 0.5 * (0.6 * cnoise(sM / 9000, seed + 70) + 0.45 * cnoise(sM / 2600, seed + 71) + 0.3 * cnoise(sM / 900, seed + 73)));
            const fpH = Math.max(Math.min(0.5 * fpw * fv, 3000 + 4 * wq, 10000), beltM + wq, 0.75 * wq);
            const sh = 0.3 * (fpH - beltM) * cnoise(sM / 14000, seed + 72);
            const bo = off * tp + sh;
            belt.push({ x: a0.x + a0.nx * bo, y: a0.y + a0.ny * bo, b: beltM, f: fpH, tint: fpw > 3 * wq && !eph });
          } else belt.push(null);
        }
        // bends fade in once a wavelength spans more than ~6 px (else they read as jaggies)
        const vis = Math.min(1, Math.max(0, (lam / pxM - 6) / 14));
        let along = 0;
        if (bends && vis > 0) {
          loopDev(L, lerp(L.ph, k, t), seed, dv);
          const g = vis * vis * (3 - 2 * vis) * tp;
          along = dv[0] * lam * g; off += dv[1] * lam * g / Math.max(tp, 1e-6);
          axisAt(a0v + along, a0);
        }
        pts.push(mkPoint(a0, off * tp));
      }
      for (let i = 0; i + 1 < belt.length; i++) {
        const p = belt[i], q2 = belt[i + 1];
        if (!p || !q2) continue;
        drawBelt(R, M, toPx(p.x), toPy(p.y), toPx(q2.x), toPy(q2.y), p.b / pxM, p.f / pxM, p.tint);
      }
    }
    if (pts.length < 2) continue;
    // pin the downstream end onto the (meandering) river this one joins
    const main = L.endRid >= 0 && L.endRid !== L.rid ? mainPts.get(L.endRid) : undefined;
    if (main && main.length && kb === n - 1) {
      const sE = L.s[n - 1] * 1000;
      let best = main[0], bd = Infinity;
      for (const p of main) { const d = Math.abs(p.s - sE); if (d < bd) { bd = d; best = p; } }
      const last = pts[pts.length - 1];
      if (bd < 40 * Wref + 6 * pxM) {
        const dx = best.x - last.x, dy = best.y - last.y;
        const tail = Math.min(pts.length, 30);
        for (let j = 0; j < tail; j++) {
          const w = (j + 1) / tail, p = pts[pts.length - tail + j];
          p.x += dx * w * w; p.y += dy * w * w;
        }
      }
    }
    if (!isDist) {
      const own = mainPts.get(L.rid) ?? [];
      for (const p of pts) own.push({ s: p.s, x: p.x, y: p.y });
      mainPts.set(L.rid, own);
    }
    drawChannel(R, M, pts, pxM, qv, toPx, toPy, seed, eph);
  }
  // floodplain tint: an irregular, lobed edge and patchy interior from world-space
  // noise, so it reads as low ground following the river, not a drawn border
  for (let j = 0; j < M; j++) {
    const lat = lat0 - (j - 0.5) * dl, kx = 111.32 * Math.cos(lat * Math.PI / 180), yk = lat * 110.57;
    for (let i = 0; i < M; i++) {
      const o = j * M + i, e = R.fpe[o];
      if (e > 2.2) continue;
      const xk = (lon0 + (i - 0.5) * dl) * kx;
      const n = 0.5 * vnoise2(xk / 7, yk / 7, 901) + 0.3 * vnoise2(xk / 2.2, yk / 2.2, 902) + 0.2 * vnoise2(xk / 0.7, yk / 0.7, 903);
      const ee = e + 1.5 * (n - 0.5) * Math.min(1, Math.max(0, e + 0.6));
      const edge = clamp01((1 - ee) * 4);
      const patch = 0.75 + 0.25 * vnoise2(xk / 1.3, yk / 1.3, 904);
      R.fp[o] = edge * patch;
    }
  }
  return R;
}

/** floodplain: smooth the relief across the meander belt and tint the plain */
function drawBelt(R: Raster, M: number, ax: number, ay: number, bx: number, by: number,
  beltPx: number, fpPx: number, tint: boolean) {
  const RR = fpPx + 1.5;
  const x0 = Math.max(0, Math.floor(Math.min(ax, bx) - RR)), x1 = Math.min(M - 1, Math.ceil(Math.max(ax, bx) + RR));
  const y0 = Math.max(0, Math.floor(Math.min(ay, by) - RR)), y1 = Math.min(M - 1, Math.ceil(Math.max(ay, by) + RR));
  if (x0 > x1 || y0 > y1) return;
  const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy;
  for (let j = y0; j <= y1; j++)
    for (let i = x0; i <= x1; i++) {
      let t = L2 > 0 ? ((i - ax) * dx + (j - ay) * dy) / L2 : 0;
      t = t < 0 ? 0 : t > 1 ? 1 : t;
      const d = Math.hypot(i - ax - t * dx, j - ay - t * dy);
      if (d > RR) continue;
      const o = j * M + i;
      const dm = clamp01((d - beltPx) / Math.max(fpPx - beltPx, 1));
      const sm = dm * dm * (3 - 2 * dm);
      if (sm < R.damp[o]) R.damp[o] = sm;
      if (tint) { const e = (d - beltPx) / Math.max(fpPx - beltPx, 1); if (e < R.fpe[o]) R.fpe[o] = e; }
    }
}

/** an abandoned meander loop: a crescent of still water */
function drawOxbow(R: Raster, M: number, cx: number, cy: number, r: number, w: number, facing: number, h: number) {
  if (r < 1.5 || w < 0.25) return;
  const ext = r + w + 2;
  const x0 = Math.max(0, Math.floor(cx - ext)), x1 = Math.min(M - 1, Math.ceil(cx + ext));
  const y0 = Math.max(0, Math.floor(cy - ext)), y1 = Math.min(M - 1, Math.ceil(cy + ext));
  const keep = Math.PI * (0.62 + 0.2 * h);      // half angle of the arc kept
  const hw = Math.max(0.5, w / 2);
  for (let j = y0; j <= y1; j++)
    for (let i = x0; i <= x1; i++) {
      const dx = i - cx, dy = j - cy;
      const d = Math.hypot(dx, dy);
      let a = Math.atan2(dy, dx) - facing;
      a = Math.atan2(Math.sin(a), Math.cos(a));
      const away = Math.abs(a);                   // 0 = side away from the channel
      if (away > keep) continue;
      const taper = clamp01((keep - away) / 0.7);
      const c = clamp01(hw * taper + 0.5 - Math.abs(d - r));
      const o = j * M + i;
      if (c > R.cov[o]) R.cov[o] = c;
    }
}

// per-line scratch: nearest-centreline frame for every pixel near a resolved channel
let FS = 0;
let fD = new Float32Array(0), fS = new Float64Array(0), fU = new Float64Array(0), fE = new Uint8Array(0), fN = new Float32Array(0), fK = new Int32Array(0), fT = new Float32Array(0);
let fStamp = new Int32Array(0);
let stampId = 0;

function drawChannel(R: Raster, M: number, pts: CP[], pxM: number, qv: number,
  toPx: (x: number) => number, toPy: (y: number) => number, seed: number, eph: boolean) {
  const MM = M * M;
  if (FS !== MM) {
    FS = MM; fD = new Float32Array(MM); fS = new Float64Array(MM); fU = new Float64Array(MM); fE = new Uint8Array(MM); fN = new Float32Array(MM);
    fK = new Int32Array(MM); fT = new Float32Array(MM); fStamp = new Int32Array(MM);
  }
  const stamp = ++stampId;
  const touched: number[] = [];
  const dashLen = 9 * pxM;
  // pass 1: thin lines for unresolved reaches; nearest-centreline frame for resolved ones
  for (let k = 0; k < pts.length - 1; k++) {
    const A = pts[k], B = pts[k + 1];
    if (A.imp < qv && B.imp < qv) continue;
    const resolved = A.w / pxM > 1.6;
    if (!resolved && eph && ((A.s / dashLen) % 1 + 1) % 1 > 0.62) continue;
    const ax = toPx(A.x), ay = toPy(A.y), bx = toPx(B.x), by = toPy(B.y);
    const belt = Math.max(A.w, B.w) * (1 + 3.2 * Math.max(A.br, B.br));
    const wpxLine = Math.max(A.w / pxM, Math.min(3.2, Math.max(0, 0.9 + 0.45 * Math.log2(Math.max(A.imp, 1e-9) / qv))));
    const hwB = resolved ? 0.5 * Math.max(eph || A.br > 0.25 ? belt : Math.max(A.w, B.w) * 1.05, A.w) / pxM : 0.5 * wpxLine;
    const RR = hwB + 1.5;
    const x0 = Math.max(0, Math.floor(Math.min(ax, bx) - RR)), x1 = Math.min(M - 1, Math.ceil(Math.max(ax, bx) + RR));
    const y0 = Math.max(0, Math.floor(Math.min(ay, by) - RR)), y1 = Math.min(M - 1, Math.ceil(Math.max(ay, by) + RR));
    if (x0 > x1 || y0 > y1) continue;
    const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy, Ls = Math.sqrt(L2) || 1;
    const nxv = -dy / Ls, nyv = dx / Ls;
    for (let j = y0; j <= y1; j++)
      for (let i = x0; i <= x1; i++) {
        let t = L2 > 0 ? ((i - ax) * dx + (j - ay) * dy) / L2 : 0;
        t = t < 0 ? 0 : t > 1 ? 1 : t;
        const ex = i - (ax + t * dx), ey = j - (ay + t * dy);
        const d = Math.hypot(ex, ey);
        if (d > RR) continue;
        const o = j * M + i;
        if (!resolved) {
          if (d < hwB + 1 && R.damp[o] > 0) R.damp[o] = Math.min(R.damp[o], clamp01(d - hwB));
          const c = clamp01(0.5 * wpxLine + 0.5 - d);
          if (c > R.cov[o]) { R.cov[o] = c; R.eph[o] = eph ? 1 : 0; }
          continue;
        }
        if (fStamp[o] !== stamp) { fStamp[o] = stamp; fD[o] = Infinity; touched.push(o); }
        if (d < fD[o]) {
          fD[o] = d; fK[o] = k; fT[o] = t;
          fS[o] = A.s + (B.s - A.s) * t; fU[o] = A.u + (B.u - A.u) * t;
          const endCap = (k === 0 && t <= 0) || (k === pts.length - 2 && t >= 1);
          const pr = ex * nxv + ey * nyv;
          fN[o] = (endCap ? (pr < 0 ? -d : d) : pr) * pxM; fE[o] = endCap ? 1 : 0;
        }
      }
  }
  // pass 2: channel form in one coherent (along, across) frame
  for (const o of touched) {
    const k = fK[o], t = fT[o], A = pts[k], B = pts[k + 1];
    const s = fS[o], U = fU[o], nn = fN[o];
    const w = A.w + (B.w - A.w) * t, hw = w / 2;
    const br = A.br + (B.br - A.br) * t, an = A.an + (B.an - A.an) * t;
    const belt = w * (1 + 3.2 * br), bed = 0.5 * belt;
    const an_ = Math.abs(nn);
    const reach = eph || br > 0.25 ? Math.max(bed, hw) : hw * 1.05;
    if (an_ < reach + pxM && R.damp[o] > 0) R.damp[o] = Math.min(R.damp[o], clamp01((an_ - reach) / pxM));
    let water = 0, bar = 0, isl = 0;
    if (fE[o]) {
      // round end cap (mouth / line end): plain water, no along-channel patterns
      water = clamp01(((eph || br > 0.25 ? Math.max(bed, hw) : hw) - an_) / pxM + 0.5) * (eph ? 0.35 : 1);
    } else if (eph) {
      // dry sandy bed with a faint, wandering low-water thread
      bar = clamp01((bed - an_) / pxM + 0.5);
      const th = (vnoise(U / 12, seed + 7) - 0.5) * bed;
      water = 0.35 * clamp01((0.12 * w - Math.abs(nn - th)) / pxM + 0.5);
    } else if (br > 0.25) {
      // braided belt: the bed is mostly water with many short, irregular bars that come and
      // go (thresholded noise, only mildly stretched along the flow); the largest, highest
      // bars carry vegetation (chars).  The bed edge itself is ragged.
      const inBed = clamp01((bed * (0.85 + 0.3 * vnoise(U / 8, seed + 3)) - an_) / pxM + 0.5);
      const X = U / (1.6 * (1 + 3.2 * br)), Y = nn / (0.5 * w);
      const fb = fbm2(X, Y, seed + 13);
      const thr = 0.62 - 0.1 * br + 0.08 * clamp01(1 - an_ / bed);   // fewer bars mid-bed
      const soft = Math.max(0.02, 0.6 * pxM / w);
      const b0 = clamp01((fb - thr) / soft + 0.5);
      isl = br > 0.35 ? clamp01((fb - thr - 0.09) / soft + 0.5) * clamp01((fbm2(X * 0.5 + 9, Y * 0.5, seed + 19) - 0.55) * 8) : 0;
      bar = inBed * b0 * (1 - isl);
      isl *= inBed;
      water = inBed * (1 - b0);
    } else {
      water = clamp01((hw - an_) / pxM + 0.5);
      if (water > 0) {
        // islands: irregular noise blobs (2-4x longer than wide) away from the banks; many
        // on anabranching reaches, rare elsewhere, none on narrow channels
        if (w / pxM >= 8) {
          const X = U / 2, Y = nn / (0.6 * w);
          const fb = fbm2(X, Y, seed + 33);
          const thr = 0.74 - 0.14 * an;
          const v = clamp01((fb - thr) / Math.max(0.02, 0.6 * pxM / w) + 0.5) * clamp01((hw * 0.85 - an_) / (0.15 * hw));
          if (v > 0) {
            if (fbm2(X * 0.4 + 5, Y * 0.4, seed + 37) < 0.42 + 0.3 * an) { isl = v * clamp01((fb - thr - 0.05) / Math.max(0.02, 0.6 * pxM / w) + 0.5); bar = Math.max(bar, v * (1 - isl)); }
            else bar = Math.max(bar, v);
          }
        }
        // point and side bars: smooth lenses along the margins
        if (an > 0.2 || w / pxM > 6) {
          const side = nn > 0 ? 1 : 0;
          const sb = 0.65 * vnoise(U / 3 + 31 * side, seed + 71) + 0.35 * vnoise(U / 0.9 + 13 * side, seed + 73);
          if (sb > 0.62) {
            const bwm = hw * 0.35 * (sb - 0.62) / 0.38;
            const v = clamp01((an_ - (hw - bwm)) / pxM + 0.5);
            bar = Math.max(bar, v);
          }
        }
        water *= 1 - Math.max(isl, bar);
      }
    }
    // white water in steep confined reaches
    if (water > 0 && A.sl > 0.004 && A.cf > 0.3) {
      const f = vnoise(U / 3, seed + 81) * vnoise(nn / (0.3 * w) + U / 9, seed + 83);
      const fo = clamp01(Math.log10(A.sl / 0.004) * 0.8 * (f - 0.25) * 3);
      if (fo > R.foam[o]) R.foam[o] = fo;
    }
    if (water > R.cov[o]) { R.cov[o] = water; R.eph[o] = 0; }
    if (bar > R.bar[o]) R.bar[o] = bar;
    if (isl > R.isl[o]) R.isl[o] = isl;
  }
}
