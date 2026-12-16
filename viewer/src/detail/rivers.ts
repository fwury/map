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

// ---------------------------------------------------------------- irregular meander lobes
// A meander train is built from half-bends ("lobes") between successive crossings of the
// valley axis.  Each lobe gets its own length, crossing angles, skew and an occasional
// compound (double-headed) apex, so bends are not a periodic coil (cf. Ferguson's
// disturbed periodic model).  Direction along the lobe arc t in [0, 1]:
//   theta(t) = c0 (1 + cos pi t)/2 - c1 (1 - cos pi t)/2 + sk sin 2pi t + cp sin 3pi t
// so the angle is continuous across crossings (lobe j ends at -c1, lobe j+1 starts there).
const LN = 48;
const LX = new Float32Array(LN + 1), LY = new Float32Array(LN + 1);
let lobeKey = NaN;
function buildLobe(c0: number, c1: number, sk: number, cp: number) {
  for (let guard = 0; guard < 12; guard++) {
    if (lobeOnce(c0, c1, sk, cp) >= 0.15) return;
    c0 *= 0.9; c1 *= 0.9; sk *= 0.9; cp *= 0.9;
  }
}
function lobeOnce(c0: number, c1: number, sk: number, cp: number) {
  let x = 0, y = 0;
  LX[0] = 0; LY[0] = 0;
  const sub = 4, dt = 1 / (LN * sub);
  for (let k = 0; k < LN; k++) {
    for (let j = 0; j < sub; j++) {
      const t = (k * sub + j + 0.5) * dt;
      const c = Math.cos(Math.PI * t);
      const th = c0 * (1 + c) / 2 - c1 * (1 - c) / 2 + sk * Math.sin(2 * Math.PI * t) + cp * Math.sin(3 * Math.PI * t);
      x += Math.cos(th) * dt; y += Math.sin(th) * dt;
    }
    LX[k + 1] = x; LY[k + 1] = y;
  }
  const X1 = Math.max(LX[LN], 0.05), Y1 = LY[LN];
  for (let k = 0; k <= LN; k++) { LX[k] = LX[k] / X1; LY[k] = (LY[k] - Y1 * k / LN) / X1; }
  return X1;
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
  const marginDeg = Math.max(span * 0.08, 0.06);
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
  const kv = [0, 0];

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
    const reach = Math.max(14 * wMax, 600 * fpMax, 3 * pxM) + (estu ? 60 * wMax : 0);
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
      const dx = (ax[hi] - ax[lo]) / sl, dy = (ay[hi] - ay[lo]) / sl;
      o.nx = -dy; o.ny = dx; o.k = lo; o.t = t;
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

    // 1. floodplain belt and smoothing, from the valley axis (a few long segments)
    for (let k = ka; k < kb; k++) {
      const q = L.q[k], w = width_m(q);
      if (importance(q, L.a[k]) < qv) continue;
      const lamv = 11 * w * Math.max(0.3, 1 - Math.pow(L.th[k] / 125, 2) * 0.7);
      const beltM = (eph || isDist ? 0 : 0.5 * lamv * Math.pow(L.th[k] / 110, 1.2)) + w * (1 + 3.2 * L.br[k]) * 0.6;
      const fpH = Math.max(0.5 * L.fpw[k] * 1000, beltM + w, 0.75 * w);
      drawBelt(R, M, toPx(ax[k]), toPy(ay[k]), toPx(ax[k + 1]), toPy(ay[k + 1]), beltM / pxM, fpH / pxM,
        L.fpw[k] * 1000 > 3 * w && !eph);
    }

    // 2. the channel itself
    const pts: CP[] = [];
    const a0: AxisPt = { x: 0, y: 0, nx: 0, ny: 0, k: 0, t: 0 }, a1: AxisPt = { x: 0, y: 0, nx: 0, ny: 0, k: 0, t: 0 };
    const meander = !isDist && !eph && 11 * Wref / pxM > 4 && Wref / pxM > 0.12;
    if (meander) {
      // walk the meander phase over the visible stretch (phase falls downstream)
      const pLo = Math.min(L.ph[ka], L.ph[kb]), pHi = Math.max(L.ph[ka], L.ph[kb]);
      const per = Math.max(24, Math.min(96, Math.floor(40000 / Math.max(pHi - pLo, 1))));
      let k = kb - 1, lastOx = NaN;
      for (let i = Math.ceil(pLo * per); i <= Math.floor(pHi * per); i++) {
        const p = i / per;
        while (k > ka && p > Math.max(L.ph[k], L.ph[k + 1])) k--;
        const pa = L.ph[k], pb = L.ph[k + 1];
        if ((p - pa) * (p - pb) > 0 || pa === pb) continue;
        const t = (p - pa) / (pb - pa);
        const v = av[k] + (av[k + 1] - av[k]) * t;
        const lam = Math.min(Math.abs((av[k + 1] - av[k]) / (pb - pa)), 40 * Wref);
        // real meander trains are irregular: bend lengths stretch and shrink (phase
        // warp), groups of tight loops alternate with gentler, straighter reaches,
        // and the whole belt swings in broad valley-scale bends
        const th0 = lerp(L.th, k, t);
        // lobe j spans half-wavelength units [bj, bj1); boundaries are jittered
        const q = 2 * p;
        const bnd = (j: number) => j + 0.8 * (hash2(j, seed + 3) - 0.5) + 0.6 * (vnoise(j / 7, seed + 5) - 0.5);
        let j = Math.floor(q);
        if (q < bnd(j)) j--; else if (q >= bnd(j + 1)) j++;
        const bj = bnd(j), bj1 = bnd(j + 1), Lb = Math.max(bj1 - bj, 0.05);
        const cAt = (jj: number) => {
          const g = 0.25 + 0.95 * vnoise(jj / 5.5, seed + 13);     // groups of tight vs gentle bends
          return Math.min(118, th0 * g * (0.85 + 0.3 * hash2(jj, seed + 7))) * Math.PI / 180;
        };
        const c0 = cAt(j), c1 = cAt(j + 1);
        if (lobeKey !== j * 7919 + seed) {
          const cm = 0.5 * (c0 + c1);
          const sk = cm * 0.12 * (hash2(j, seed + 11) - 0.5) * 2;
          const cp = hash2(j, seed + 19) < 0.12 && cm > 1.2 ? -0.25 * cm : 0;
          buildLobe(c0, c1, sk, cp);
          lobeKey = j * 7919 + seed;
        }
        const tt = Math.min(1, Math.max(0, (q - bj) / Lb)) * LN, k0 = Math.min(LN - 1, Math.floor(tt)), wt = tt - k0;
        const xn = LX[k0] + (LX[k0 + 1] - LX[k0]) * wt, yn = LY[k0] + (LY[k0 + 1] - LY[k0]) * wt;
        const sgn = (j & 1) ? -1 : 1;
        kv[0] = (bj + xn * Lb - q) / 2; kv[1] = sgn * yn * Lb / 2;
        const thc = Math.max(c0, c1) * 180 / Math.PI, kc = j;
        const swing = lam * 1.6 * (vnoise(p / 13, seed + 17) - 0.5) * Math.min(1, th0 / 90);
        axisAt(v - kv[0] * lam, a0);           // phase grows upstream, against the vertex order
        const P = mkPoint(a0, kv[1] * lam + swing);
        pts.push(P);
        // oxbow lakes: a few cut-off loops beside tight bends
        if (j !== lastOx && tt >= LN / 2 && thc > 88 && lerp(L.fpw, k, t) * 1000 > 6 * P.w && hash2(kc, seed + 23) < 0.07) {
          lastOx = j;
          axisAt(v, a1);
          const side = Math.sign(kv[1]) || 1;
          const r0 = 0.2 * lam, off = Math.abs(kv[1]) * lam + 1.2 * P.w + 1.1 * r0;
          drawOxbow(R, M, toPx(a1.x + a1.nx * side * off), toPy(a1.y + a1.ny * side * off), r0 / pxM, 0.7 * P.w / pxM,
            Math.atan2(-a1.ny * side, a1.nx * side), hash2(kc, seed + 29));
        }
      }
      pts.reverse();                           // vertex order: upstream -> downstream
    } else {
      for (let k = ka; k <= kb; k++) {
        const segs = k < kb ? Math.max(1, Math.min(200, Math.ceil((av[k + 1] - av[k]) / Math.max(pxM * 2, 4 * Wref)))) : 1;
        for (let j = 0; j < segs; j++) {
          axisAt(av[k] + (k < kb ? (av[k + 1] - av[k]) * j / segs : 0), a0);
          pts.push(mkPoint(a0, 0));
        }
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
