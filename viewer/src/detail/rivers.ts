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
  }
  return out;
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
  foam: Float32Array;      // white water 0..1
};

type CP = { x: number; y: number; s: number; w: number; br: number; an: number; cf: number; sl: number; imp: number };
type AxisPt = { x: number; y: number; nx: number; ny: number; k: number; t: number };

/**
 * Rasterise rivers into an M x M lattice whose pixel (i, j) centre is at
 * lon0 + (i - 0.5) * dl, lat0 - (j - 0.5) * dl (the renderer's lattice).
 */
export async function rasterRivers(level: number, lon0: number, lat0: number, span: number, M: number,
  pxM: number, _slopeAt: (lon: number, lat: number) => number): Promise<Raster | null> {
  const qv = visibleQ(level);
  const dl = span / (M - 2);
  const marginDeg = Math.max(span * 0.08, 0.16);
  const lines = await linesIn(lon0 - marginDeg, lon0 + span + marginDeg, lat0 - span - marginDeg, lat0 + marginDeg);
  if (!lines.length) return null;
  const MM = M * M;
  const R: Raster = {
    cov: new Float32Array(MM), eph: new Uint8Array(MM), damp: new Float32Array(MM).fill(1),
    bar: new Float32Array(MM), isl: new Float32Array(MM), fp: new Float32Array(MM), foam: new Float32Array(MM),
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
    const widthAt = (k: number, t: number, s: number) => {
      const q = lerp(L.q, k, t);
      let w = width_m(q);
      const an = lerp(L.an, k, t), cf = lerp(L.cf, k, t);
      // pools and narrows; lake-like broads on big gentle rivers; narrows in gorges
      w *= (0.72 + 0.56 * vnoise(s / (7 * w), seed + 3)) * (1 - 0.4 * cf) * (1 + 0.5 * an);
      const broad = Math.max(0, vnoise(s / (90 * w), seed + 7) - 0.82) / 0.18;
      w *= 1 + 3.5 * broad * broad * an;
      if (estu) { const Lc = 60 * w; w *= Math.exp(Math.max(0, Math.min(4, (4 * Lc - s) / Lc))); }
      return w;
    };
    const mkPoint = (o: AxisPt, oy: number): CP => {
      const k = o.k, t = o.t;
      const s = lerp(L.s, k, t) * 1000;
      return {
        x: o.x + o.nx * oy, y: o.y + o.ny * oy, s, w: widthAt(k, t, s),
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
      const lamR = 11 * width_m(L.q[n - 1]);
      const sEnd = L.s[n - 1] * 1000, sBeg = L.s[0] * 1000;
      const bends = !isDist && !eph;
      const step = Math.max(pxM * 0.7, Math.min(Wref * 0.5, 11 * Wref / 30), 1);
      const nSeg = Math.min(30000, Math.max(2, Math.ceil((av[kb] - av[ka]) / step)));
      const bstride = Math.max(1, Math.round(3 * pxM / step));
      const belt: ({ x: number; y: number; b: number; f: number; tint: boolean } | null)[] = [];
      for (let i = 0; i <= nSeg; i++) {
        axisAt(av[ka] + (av[kb] - av[ka]) * i / nSeg, a0);
        const k = a0.k, t = a0.t;
        const sM = lerp(L.s, k, t) * 1000;
        const taper = Math.min(1, Math.abs(sEnd - sM) / (3 * lamR), Math.abs(sM - sBeg) / (1.5 * lamR));
        const tp = taper * taper * (3 - 2 * taper);
        const th = lerp(L.th, k, t);
        const xr = th * Math.PI / 180, x2 = xr * xr;                 // phase wavelength 11 W max(J0(theta), 0.25)
        const j0 = 1 - x2 / 4 + x2 * x2 / 64 - x2 * x2 * x2 / 2304 + x2 * x2 * x2 * x2 / 147456;
        const lam = 11 * width_m(lerp(L.q, k, t)) * Math.max(j0, 0.25);
        let off = (1.1 * cnoise(sM / (14 * lamR), seed + 20) + 2.4 * cnoise(sM / (40 * lamR), seed + 21)) * lamR * Math.min(1, 0.3 + th / 80);
        // multi-scale wander at fixed scales, so creeks are as irregular as rivers; an
        // octave shows once it spans ~5 px and only where it is longer than ~8 widths
        const wq = width_m(lerp(L.q, k, t)), cf = lerp(L.cf, k, t);
        for (let o = 0; o < WANDER.length; o++) {
          const S = WANDER[o] * (0.85 + 0.3 * hash2(o, seed + 60));
          const f = Math.min(1, Math.max(0, (S / pxM - 5) / 10)) * Math.min(1, Math.max(0, S / (8 * wq) - 1));
          if (f > 0) off += 0.1 * S * (1 - 0.4 * cf) * f * cnoise(sM / S, seed + 61 + o);
        }
        // floodplain belt follows the meander-belt centre, width varying along the river
        if (i % bstride === 0 || i === nSeg) {
          const q = lerp(L.q, k, t);
          if (importance(q, lerp(L.a, k, t)) >= qv) {
            const fpw = lerp(L.fpw, k, t) * 1000, br = lerp(L.br, k, t);
            const lamv = 11 * wq * Math.max(0.3, 1 - Math.pow(th / 125, 2) * 0.7);
            const beltM = (eph || isDist ? 0 : 0.5 * lamv * Math.pow(th / 110, 1.2)) + wq * (1 + 3.2 * br) * 0.6;
            const fv = 0.35 + 1.3 * clamp01(0.5 + 0.5 * (0.6 * cnoise(sM / 9000, seed + 70) + 0.45 * cnoise(sM / 2600, seed + 71) + 0.3 * cnoise(sM / 900, seed + 73)));
            const fpH = Math.max(Math.min(0.5 * fpw * fv, 3000 + 12 * wq), beltM + wq, 0.75 * wq);
            const sh = 0.3 * (fpH - beltM) * cnoise(sM / 14000, seed + 72);
            const bo = off * tp + sh;
            belt.push({ x: a0.x + a0.nx * bo, y: a0.y + a0.ny * bo, b: beltM, f: fpH, tint: fpw > 3 * wq && !eph });
          } else belt.push(null);
        }
        // bends fade in once a wavelength spans more than ~6 px (else they read as jaggies)
        const vis = Math.min(1, Math.max(0, (lam / pxM - 6) / 14));
        if (bends && vis > 0) off += bendOffset(lerp(L.ph, k, t), th, seed) * lam * vis * vis * (3 - 2 * vis);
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
      if (tint) { const c = clamp01(fpPx - d + 0.5); if (c > R.fp[o]) R.fp[o] = c; }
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

function drawChannel(R: Raster, M: number, pts: CP[], pxM: number, qv: number,
  toPx: (x: number) => number, toPy: (y: number) => number, seed: number, eph: boolean) {
  const dashLen = 9 * pxM;
  for (let k = 0; k < pts.length - 1; k++) {
    const A = pts[k], B = pts[k + 1];
    if (A.imp < qv && B.imp < qv) continue;
    const resolved = A.w / pxM > 1.6;
    if (!resolved && eph && ((A.s / dashLen) % 1 + 1) % 1 > 0.62) continue;
    const ax = toPx(A.x), ay = toPy(A.y), bx = toPx(B.x), by = toPy(B.y);
    const belt = A.w * (1 + 3.2 * A.br);
    const wpxLine = Math.max(A.w / pxM, Math.min(3.2, Math.max(0, 0.9 + 0.45 * Math.log2(Math.max(A.imp, 1e-9) / qv))));
    const hwB = resolved ? 0.5 * Math.max(eph || A.br > 0.25 ? belt : A.w, A.w) / pxM : 0.5 * wpxLine;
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
        if (d < hwB + 1 && R.damp[o] > 0) R.damp[o] = Math.min(R.damp[o], clamp01(d - hwB));
        if (!resolved) {
          const c = clamp01(0.5 * wpxLine + 0.5 - d);
          if (c > R.cov[o]) { R.cov[o] = c; R.eph[o] = eph ? 1 : 0; }
          continue;
        }
        // channel-form coordinates: along (m from mouth) and across (m, signed)
        const s = A.s + (B.s - A.s) * t;
        const nn = (ex * nxv + ey * nyv) * pxM;
        const w = A.w + (B.w - A.w) * t;
        const hw = w / 2;
        let water = 0, bar = 0, isl = 0;
        const an = A.an, br = A.br;
        if (eph) {
          // dry sandy bed with a faint low-water thread
          const bed = 0.5 * belt;
          bar = clamp01((bed - Math.abs(nn)) / pxM + 0.5);
          const th = Math.sin(s / (5 * belt) + hash(seed) * 6) * 0.5 * bed;
          water = 0.35 * clamp01((0.12 * w - Math.abs(nn - th)) / pxM + 0.5);
        } else if (br > 0.25) {
          // braided: gravel bed, threads that split and rejoin
          const bed = 0.5 * belt;
          bar = clamp01((bed - Math.abs(nn)) / pxM + 0.5);
          const nt = 2 + Math.round(3 * br);
          const tw = Math.max(w * (0.55 / nt + 0.12), pxM * 0.7);
          for (let q = 0; q < nt; q++) {
            const lamb = belt * (3 + 4 * hash2(q, seed + 5));
            const c0 = bed * 0.85 * (Math.sin(2 * Math.PI * s / lamb + 6.28 * hash2(q, seed + 9)) * 0.7
              + 0.3 * Math.sin(2 * Math.PI * s / (lamb * 2.7) + q));
            const tq = tw * (0.6 + 0.8 * vnoise(s / (2 * lamb), seed + q));
            water = Math.max(water, clamp01((tq / 2 - Math.abs(nn - c0)) / pxM + 0.5));
          }
          // a few vegetated islands on the wider bars
          if (br > 0.5) {
            const Ls2 = belt * 2.5, ii = Math.floor(s / Ls2);
            if (hash2(ii, seed + 41) < 0.35) {
              const sc = (ii + 0.5) * Ls2, nc = (hash2(ii, seed + 43) - 0.5) * bed;
              const e = Math.pow(Math.abs((s - sc) / (0.4 * Ls2)), 1.6) + Math.pow(Math.abs((nn - nc) / (0.22 * bed)), 2);
              if (e < 1) isl = Math.min(1, (1 - e) * 4);
            }
          }
          water *= 1 - isl;
        } else {
          water = clamp01((hw - Math.abs(nn)) / pxM + 0.5);
          // islands and bars (anabranching rivers, and the odd bar elsewhere)
          const pIsl = 0.12 + 0.75 * an;
          const Ls2 = w * (3.5 + 5 * (1 - an)), ii = Math.floor(s / Ls2);
          if (water > 0 && hash2(ii, seed + 51) < pIsl) {
            const sc = (ii + 0.2 + 0.6 * hash2(ii, seed + 53)) * Ls2;
            const ln = Ls2 * (0.35 + 0.4 * hash2(ii, seed + 55));
            const bw = hw * (0.18 + 0.42 * an * hash2(ii, seed + 57) + 0.1);
            const nc = (hash2(ii, seed + 59) - 0.5) * hw * 0.9;
            const e = Math.pow(Math.abs((s - sc) / ln), 1.5) + Math.pow(Math.abs((nn - nc) / bw), 2);
            if (e < 1) {
              const v = Math.min(1, (1 - e) * (bw / pxM) * 1.5);
              if (hash2(ii, seed + 61) < 0.35 + 0.5 * an) isl = v; else bar = v;
              water *= 1 - v;
            }
          }
          // sand along the low-water margins of big rivers
          if (an > 0.3 || w / pxM > 6) {
            const m = (Math.abs(nn) - hw * 0.82) / (hw * 0.18);
            const sb = vnoise(s / (4 * w), seed + 71);
            if (m > 0 && m < 1 && sb > 0.62) { const v = Math.min(1, (sb - 0.62) / 0.38 * 2); bar = Math.max(bar, v); water *= 1 - v; }
          }
        }
        // white water in steep confined reaches
        if (water > 0 && A.sl > 0.004 && A.cf > 0.3) {
          const f = vnoise(s / (3 * w), seed + 81) * vnoise(nn / (0.3 * w) + s / (9 * w), seed + 83);
          const fo = clamp01(Math.log10(A.sl / 0.004) * 0.8 * (f - 0.25) * 3);
          if (fo > R.foam[o]) R.foam[o] = fo;
        }
        if (water > R.cov[o]) { R.cov[o] = water; R.eph[o] = 0; }
        if (bar > R.bar[o]) R.bar[o] = bar;
        if (isl > R.isl[o]) R.isl[o] = isl;
      }
  }
}
