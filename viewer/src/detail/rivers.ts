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
  const dist: Line[] = [];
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
    if (flags & F_DISTRIB) dist.push(L);
    else out.push(L);
  }
  // side branches only on distributaries that reach the shore: an inner stretch ends at
  // a fork on land, and branches aimed at its end would stop there as dead ends
  const key = (lon: number, lat: number) => `${Math.round(lon * 2000)},${Math.round(lat * 2000)}`;
  const starts = new Set<string>();
  for (const L of dist) starts.add(key(L.lon[0], L.lat[0]));
  for (const L of dist) {
    const m = L.lon.length - 1;
    const D = resampleLine(L, 0.3);
    wiggleLine(D); D.x0 = Infinity; bbox(D); out.push(D);
    if (!starts.has(key(L.lon[m], L.lat[m]))) deltaBranches(D, out, 0);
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
/** a copy of a line with vertices every ~step km (fields interpolated linearly) */
function resampleLine(L: Line, step: number): Line {
  const n = L.lon.length;
  const cl = Math.cos(L.lat[0] * Math.PI / 180);
  const cum = new Float64Array(n);
  for (let k = 1; k < n; k++) cum[k] = cum[k - 1] + Math.hypot((L.lon[k] - L.lon[k - 1]) * cl, L.lat[k] - L.lat[k - 1]) * KM_DEG;
  const nb = Math.max(2, Math.ceil(cum[n - 1] / step) + 1);
  const keys = ["lon", "lat", "q", "s", "a", "ph", "th", "br", "an", "fpw", "sl", "cf"] as const;
  const D = { ...L } as Line;
  for (const key of keys) (D as any)[key] = new Float64Array(nb);
  let k = 0;
  for (let i = 0; i < nb; i++) {
    const d = cum[n - 1] * i / (nb - 1);
    while (k < n - 2 && cum[k + 1] < d) k++;
    const t = Math.min(1, Math.max(0, (d - cum[k]) / Math.max(cum[k + 1] - cum[k], 1e-9)));
    for (const key of keys) { const a = L[key], b = (D as any)[key]; b[i] = a[k] + (a[k + 1] - a[k]) * t; }
  }
  return D;
}

function wiggleLine(L: Line) {
  const n = L.lon.length;
  if (n < 3) return;
  const cl = Math.cos(L.lat[0] * Math.PI / 180);
  const seed = (L.rid * 2654435761) >>> 0;
  // both ends stay put: a stretch starts at a fork and ends at the next fork or the mouth
  let Lt = 0;
  for (let k = 1; k < n; k++) Lt += Math.hypot((L.lon[k] - L.lon[k - 1]) * cl, L.lat[k] - L.lat[k - 1]) * KM_DEG;
  let d = 0;
  const dx = new Float64Array(n), dy = new Float64Array(n);
  for (let k = 0; k < n; k++) {
    if (k) d += Math.hypot((L.lon[k] - L.lon[k - 1]) * cl, L.lat[k] - L.lat[k - 1]) * KM_DEG;
    const k0 = Math.max(0, k - 1), k1 = Math.min(n - 1, k + 1);
    const ex = (L.lon[k1] - L.lon[k0]) * cl, ey = L.lat[k1] - L.lat[k0], el = Math.hypot(ex, ey) || 1;
    // distributaries wander like any lowland channel: bends of ~1-15 km
    const off = (2.2 * cnoise(d / 14, seed + 3) + 0.9 * cnoise(d / 4.5, seed + 1) + 0.3 * cnoise(d / 1.4, seed + 2)) * Math.min(1, d / 3, (Lt - d) / 3);   // km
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
  // Each split leaves its parent at a modest angle, then runs subparallel to it and
  // reaches the shore a little way along the coast (Volga, Lena): every channel ends in
  // open water, none stops short on land.
  const n = P.lon.length;
  if (n < 3 || depth > 1) return;
  const cl = Math.cos(P.lat[0] * Math.PI / 180);
  const cum = new Float64Array(n);
  for (let k = 1; k < n; k++) cum[k] = cum[k - 1] + Math.hypot((P.lon[k] - P.lon[k - 1]) * cl, P.lat[k] - P.lat[k - 1]) * KM_DEG;
  const Lt = cum[n - 1];
  if (Lt < 4) return;
  const seed = (P.rid * 2654435761 + depth * 977) >>> 0;
  // end point pushed ~0.6 km on into the water along the last heading
  const ex = (P.lon[n - 1] - P.lon[n - 2]) * cl, ey = P.lat[n - 1] - P.lat[n - 2], el = Math.hypot(ex, ey) || 1;
  const Ex = P.lon[n - 1] * cl + ex / el * 0.6 / KM_DEG, Ey = P.lat[n - 1] + ey / el * 0.6 / KM_DEG;
  const sp = Math.max(2.5, Lt / (depth === 0 ? 4 : 2.5));
  const prob = [0.65, 0.35][depth];
  let k = 0;
  for (let m = 0; ; m++) {
    const dc = sp * (m + 0.4 + 0.6 * hash2(m, seed + 1));
    if (dc > Lt - 3) break;
    if (hash2(m, seed + 2) > prob) continue;
    while (k < n - 2 && cum[k + 1] < dc) k++;
    const t = (dc - cum[k]) / Math.max(cum[k + 1] - cum[k], 1e-9);
    const Sx = (P.lon[k] + (P.lon[k + 1] - P.lon[k]) * t) * cl, Sy = P.lat[k] + (P.lat[k + 1] - P.lat[k]) * t;
    const cx = Ex - Sx, cy = Ey - Sy, cL = Math.hypot(cx, cy) || 1e-9;
    const px = -cy / cL, py = cx / cL;                         // left of the chord
    const rem = cL * KM_DEG;
    const side = hash2(m, seed + 3) < 0.5 ? -1 : 1;
    const spread = side * rem * (0.16 + 0.22 * hash2(m, seed + 4));   // km along the coast
    const step = Math.max(0.2, rem / 50);
    const nb = Math.max(4, Math.ceil(rem / step) + 1);
    const q0 = P.q[k] * (0.15 + 0.3 * hash2(m, seed + 6));
    const bs = (P.rid * 31 + m * 7919 + (depth + 1) * 1000003) | 0;
    const f = () => new Float64Array(nb);
    const B: Line = {
      order: P.order, flags: (P.flags & (F_INLAND | F_SEASONAL | F_EPHEMERAL)) | F_DISTRIB, rid: bs, endRid: -1,
      lon: f(), lat: f(), q: f(), s: f(), a: f(), ph: f(), th: f(), br: f(), an: f(), fpw: f(), sl: f(), cf: f(),
      x0: 0, x1: 0, y0: 0, y1: 0,
    };
    const sb = (bs * 2654435761) >>> 0;
    for (let i = 0; i < nb; i++) {
      const u = i / (nb - 1), d = u * rem;
      const fo = 1 - (1 - u) * (1 - u);                        // diverge early, then run alongside
      const wig = (Math.min(2.5, 0.05 * rem) * cnoise(d / Math.max(3, rem / 5), sb + 3) + 0.8 * cnoise(d / 4, sb + 1)
        + 0.25 * cnoise(d / 1.2, sb + 2)) * Math.min(1, u * 5);
      const o = (spread * fo + wig) / KM_DEG;
      const x = Sx + cx * u + px * o, y = Sy + cy * u + py * o;
      B.lon[i] = x / cl; B.lat[i] = y;
      B.q[i] = q0; B.s[i] = P.s[k] - d; B.a[i] = P.a[k]; B.fpw[i] = P.fpw[k] * 0.5;
      B.sl[i] = P.sl[k]; B.th[i] = 20;
      B.ph[i] = (hash2(m, seed + 7) * 40 + d * 1000 / (11 * width_m(q0)));   // width varies along it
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
/** Join consecutive segments of one river (same id, same regime flags, end meeting
 *  start) into one line, so bends and along-river shifts run through segment
 *  boundaries instead of meeting an end. */
function mergeSegments(lines: { L: Line; shift: number }[]): { L: Line; shift: number }[] {
  const groups = new Map<string, { L: Line; shift: number }[]>();
  const out: { L: Line; shift: number }[] = [];
  for (const e of lines) {
    if (e.L.flags & F_DISTRIB) { out.push(e); continue; }
    const key = e.L.rid + ":" + e.shift + ":" + e.L.flags;
    const g = groups.get(key);
    if (g) g.push(e); else groups.set(key, [e]);
  }
  const keys = ["lon", "lat", "q", "s", "a", "ph", "th", "br", "an", "fpw", "sl", "cf"] as const;
  for (const g of groups.values()) {
    if (g.length === 1) { out.push(g[0]); continue; }
    g.sort((A, B) => B.L.s[0] - A.L.s[0]);                 // upstream first
    let run: Line[] = [g[0].L];
    const flush = () => {
      if (run.length === 1) { out.push({ L: run[0], shift: g[0].shift }); return; }
      let tot = 0;
      for (let r = 0; r < run.length; r++) tot += run[r].lon.length - (r ? 1 : 0);
      const M: Line = { ...run[0], endRid: run[run.length - 1].endRid } as Line;
      for (const k of keys) (M as any)[k] = new Float64Array(tot);
      let o = 0;
      for (let r = 0; r < run.length; r++) {
        const S = run[r], st = r ? 1 : 0;
        for (const k of keys) (M as any)[k].set((S as any)[k].subarray(st), o);
        o += S.lon.length - st;
        M.order = Math.max(M.order, S.order);
      }
      M.x0 = Infinity; M.x1 = -Infinity; M.y0 = Infinity; M.y1 = -Infinity;
      bbox(M);
      out.push({ L: M, shift: g[0].shift });
    };
    for (let i = 1; i < g.length; i++) {
      const A = run[run.length - 1], B = g[i].L, na = A.lon.length;
      const close = Math.abs(A.lon[na - 1] - B.lon[0]) < 0.02 && Math.abs(A.lat[na - 1] - B.lat[0]) < 0.02;
      if (close) run.push(B); else { flush(); run = [B]; }
    }
    flush();
  }
  return out;
}

export async function linesIn(lonA: number, lonB: number, latA: number, latB: number): Promise<{ L: Line; shift: number }[]> {
  if (!spec) return [];
  // every tile must see a river as the same merged line, so segments of a river that
  // reaches the area are included out to a wider margin (else the line's ends, and so
  // its smoothed frame and bends, differ from tile to tile and the channel jumps at
  // tile edges)
  const X = 0.8;
  const d = spec.chunkDeg, nx = 360 / d, ny = 180 / d;
  const keys: [string, number][] = [];
  for (let i = Math.floor((lonA - X + 180) / d); i <= Math.floor((lonB + X + 180) / d); i++)
    for (let j = Math.max(0, Math.floor((90 - latB - X) / d)); j <= Math.min(ny - 1, Math.floor((90 - latA + X) / d)); j++) {
      const ii = ((i % nx) + nx) % nx;
      const k = `${ii}_${j}`;
      if (have.has(k)) keys.push([k, i - ii]);
    }
  const seen = new Set<Line>();
  const near: { L: Line; shift: number }[] = [];
  const out: { L: Line; shift: number }[] = [];
  const rids = new Set<number>();
  for (const [k, sh] of keys) {
    const ls = await chunk(k);
    for (const L of ls) {
      if (seen.has(L)) continue;
      for (const s of [sh * d, sh * d - 360, sh * d + 360]) {
        if (L.x1 + s < lonA - X || L.x0 + s > lonB + X || L.y1 < latA - X || L.y0 > latB + X) continue;
        seen.add(L);
        if (L.x1 + s < lonA || L.x0 + s > lonB || L.y1 < latA || L.y0 > latB) near.push({ L, shift: s });
        else { out.push({ L, shift: s }); rids.add(L.rid); }
        break;
      }
    }
  }
  for (const e of near) if (!(e.L.flags & F_DISTRIB) && rids.has(e.L.rid)) out.push(e);
  return out;
}

// ---------------------------------------------------------------- helpers
export const visibleQ = (level: number) => 6000 / Math.pow(2.6, level);   // keep in sync with export/rivers.py
export const importance = (q: number, a: number) => Math.max(a * 0.004, 0.25 * q);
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
/** Multi-thread strength from the braiding and anabranching indices: 0 = one channel,
 *  1 = fully split.  Rises smoothly, so a river never jumps from one form to the other. */
const smooth01 = (v: number) => { const t = clamp01(v); return t * t * (3 - 2 * t); };
const multiM = (br: number, an: number) => Math.max(smooth01((br - 0.2) / 0.25), smooth01((an - 0.3) / 0.4));
/** strength of the second, finer level of splitting (bars and small islands inside each thread) */
const multiM2 = (br: number, an: number) => Math.max(0.85 * smooth01((br - 0.2) / 0.25), 0.2 * smooth01((an - 0.3) / 0.4));
/** half-width of everything a split river can occupy (threads plus islands), metres */
const multiHalf = (w: number, br: number, an: number) => w * (0.6 + 1.45 * multiM(br, an) + 0.8 * multiM2(br, an));
/** dry wadi bed half-width */
const ephBed = (w: number, br: number) => 0.5 * w * (1 + 3.2 * br);

/** A river split around islands, the way big rivers look from the air (Amazon at
 *  Manaus, Yangtze at Nanjing, Ganges at Patna).  Islands are placed one by one, not
 *  chained: each has its own place along the river, length (a few to ~25 channel widths;
 *  long ones are wider), blunt head upstream and tapering tail, and a lateral slot that
 *  says how the water divides around it.  Between them run single-channel stretches of
 *  any length; where islands overlap along the flow they lie side by side.  The water a
 *  reach carries does not change: at any section the threads together are the single
 *  channel's width (plus a little), and the islands push the banks apart.  Braided reaches
 *  have more, shorter, mostly bare islands (bars); anabranching ones fewer, larger,
 *  wooded ones.  y: lateral offset (m) from the axis, W: water width (m).  Writes
 *  MT[0..2] = water, vegetated island, bare bar coverage. */
const MT = [0, 0, 0];
const IR: number[] = [], IH: number[] = [], IP: number[] = [], IV: number[] = [], IA: number[] = [], IT: number[] = [], IS: number[] = [], IQ: number[] = [];
function threads(U: number, y: number, W: number, m: number, m2: number, br: number, seed: number, pxM: number, rc: number) {
  const mb = smooth01((br - 0.2) / 0.25);
  // fixed cell length along the flow (~widths): U counts widths from the mouth, in the
  // thousands, so a cell length that varied along the river would reshuffle every island
  const C = 8, per = 2;
  // islands come in clusters with long single-channel stretches between
  // (each island is decided where it stands, by its midpoint, and fades in or out over a
  // margin: a probability that crossed an island's number partway along would cut it square)
  const cluAt = (u: number) => clamp01(0.2 + 1.5 * (vnoise(u / 45, seed + 9) - 0.5) + 0.5 * m);
  const c0 = Math.floor(U / C);
  let n = 0, sumH = 0;
  for (let c = c0 - 4; c <= c0 + 3; c++) for (let k = 0; k < per; k++) {
    const id = c * 4 + k;
    const hl = hash2(id, seed + 2);
    const len = C * (0.45 + 4 * hl * hl * hl) * (k ? 0.45 : 1 - 0.35 * mb);   // mostly small, a few very long
    const mid = (c + hash2(id, seed + 3)) * C;
    const t = (U - (mid - 0.5 * len)) / len;          // 0 at the downstream tail .. 1 at the head
    if (t <= 0 || t >= 1) continue;
    const clu = cluAt(mid);
    const pk = k ? Math.min(0.8, 0.9 * mb * m * (0.4 + 1.2 * clu)) : Math.min(0.9, m * (0.4 + 0.35 * mb + 0.15 * m2) * (0.3 + 1.4 * clu));
    const ex = clamp01((pk - hash2(id, seed + 1)) / 0.15);
    if (ex <= 0) continue;
    // rounded head upstream (a half-disc of the island's own half-width), long taper
    // downstream; the outline wanders (no two islands the same shape)
    const h0 = Math.min(len * (0.025 + 0.05 * hash2(id, seed + 4)), 1.3);          // half-width, in widths
    const dh = (1 - t) * len / Math.max((1.3 + 0.6 * hash2(id, seed + 23)) * h0, 0.1);   // head: a blunt half-ellipse
    const head = dh >= 1 ? 1 : Math.sqrt(Math.max(0, 1 - (1 - dh) * (1 - dh)));
    const tl = Math.min(1, t / (0.45 + 0.3 * hash2(id, seed + 7)));
    const prof = head * Math.pow(Math.sin(0.5 * Math.PI * tl), 0.7 + 0.6 * hash2(id, seed + 8));
    const hi = ex * W * h0 * prof * Math.min(1, 1.5 * m)
      * (0.75 + 0.5 * vnoise(U / 2.5 + 17 * hl, seed + 10));
    // lateral slot (fixed: slots that drifted could cross, swapping the order of two islands)
    const r = 0.1 + 0.8 * hash2(id, seed + 5);
    // asymmetry: share of the island's width on its left
    const a = 0.5 + 0.3 * (vnoise(U / 3 + 9 * hl, seed + 12) - 0.5);
    let j = n++;
    while (j > 0 && IR[j - 1] > r) { IR[j] = IR[j - 1]; IH[j] = IH[j - 1]; IP[j] = IP[j - 1]; IV[j] = IV[j - 1]; IA[j] = IA[j - 1]; IT[j] = IT[j - 1]; j--; }
    IR[j] = r; IH[j] = hi; IP[j] = prof; IV[j] = id; IA[j] = a; IT[j] = t;
    sumH += hi;
  }
  MT[1] = 0; MT[2] = 0;
  const wob = W * 0.06 * (vnoise(U / 1.7, seed + 13) - 0.5), wob2 = W * 0.06 * (vnoise(U / 1.7, seed + 14) - 0.5);
  if (!n) {
    MT[0] = clamp01((0.5 * W + (y < 0 ? wob : wob2) - Math.abs(y)) / pxM + 0.5);
    return;
  }
  // keep within the belt the bounds allow, and inside the bend: a belt wider than the
  // bend's radius would fold over itself on the inside of the curve
  const allow = Math.max(0, Math.min(W * (1.3 * m + 0.7 * m2), 0.55 * rc - 0.6 * W));
  // where the room runs short, islands give way one at a time (each fading out at its own
  // place), not all narrowing together to one point where the threads would fan out
  let used = 0;
  if (sumH > allow) {
    let rem = allow;
    for (let q = 0; q < n; q++) IS[q] = hash2(IV[q], seed + 22);
    for (let q = 0; q < n; q++) {
      let b = -1;
      for (let i = 0; i < n; i++) if (IS[i] >= 0 && (b < 0 || IS[i] > IS[b])) b = i;
      const take = Math.min(IH[b], rem);
      rem -= take; used += take;
      IS[b] = -1; IQ[b] = take;
    }
    for (let i = 0; i < n; i++) IH[i] = IQ[i];
  } else used = sumH;
  const Wg = W * (1 + 0.15 * Math.min(1, used / W));    // split threads widen a little
  // water shares between the islands, unequal and varying along the river
  let wsum = 0;
  const G = MTG;
  for (let i = 0; i <= n; i++) {
    const d = (i < n ? IR[i] : 1) - (i ? IR[i - 1] : 0);
    G[i] = d * (i < n ? 0.4 + 1.2 * vnoise(U / 4 + 3.7 * IV[i], seed + 15) : 1);
    wsum += G[i];
  }
  const T = Wg + 2 * used;
  const off = 0.35 * used * (2 * vnoise(U / 25, seed + 21) - 1);
  y -= off;
  let x = -0.5 * T, isl = 0, bar = 0;
  for (let i = 0; i < n; i++) {
    x += Wg * G[i] / wsum;
    const hw2 = 2 * IH[i], hl = hw2 * IA[i], hr = hw2 - hl;
    const ci = x + hl;
    x += hw2;
    // each side's outline wanders on its own (scalloped, never two islands alike)
    const id0 = IV[i];
    const wl = hl * (0.7 + 0.6 * vnoise(U / 1.6 + 7.3 * id0, seed + 17)) * (0.9 + 0.2 * vnoise(U / 0.5 + 2.1 * id0, seed + 19));
    const wr = hr * (0.7 + 0.6 * vnoise(U / 1.6 + 4.9 * id0, seed + 18)) * (0.9 + 0.2 * vnoise(U / 0.5 + 3.3 * id0, seed + 20));
    const e = Math.min(y - (ci - wl), ci + wr - y), half = 0.5 * (wl + wr);
    const cov = clamp01(e / pxM + 0.5);
    if (cov <= 0) continue;
    const id = IV[i];
    const lh = hash2(id, seed + 2);           // long islands are old and stable: wooded
    const veg = clamp01((1 - 0.95 * Math.pow(br, 1.2) + 0.9 * lh * lh * lh - hash2(id, seed + 6)) / 0.15);
    // sandy rim of uneven width, bare tail; braided bars stay bare
    const band = (W * (0.03 + 0.2 * br) + 0.25 * (1 - IP[i]) * half) * (0.5 + vnoise(U / 1.3 + 5.1 * id, seed + 16));
    // a partly vegetated island is green from its head and bare towards its downstream
    // tail, the green tapering to a point (never a translucent blend)
    const bare = 1.1 * half * smooth01(((1 - veg) * 1.3 - IT[i]) / 0.3);
    const core = clamp01((e - band - bare) / pxM + 0.5);
    isl = Math.max(isl, cov * core); bar = Math.max(bar, cov * (1 - core));
  }
  const edge = y < 0 ? 0.5 * T + wob : 0.5 * T + wob2;
  MT[0] = clamp01(1 - Math.max(isl, bar)) * clamp01((edge - Math.abs(y)) / pxM + 0.5);
  MT[1] = isl; MT[2] = bar;
}
const MTG: number[] = [];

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
const stretchCache: Stretch[] = [];
function loopDev(L: Line, p: number, seed: number, out: number[]) {
  const n = L.ph.length;
  if (Math.abs(L.ph[0] - L.ph[n - 1]) < 0.3) { out[0] = 0; out[1] = 0; return; }
  // stretches on a global phase grid (independent of where a line or segment ends)
  const seg = 5, m = Math.floor(p / seg);
  const p0 = m * seg, p1 = p0 + seg;
  const key = L.rid + ":" + seed + ":" + m;
  let S: Stretch | undefined = stretchCache[0]?.key === key ? stretchCache[0] : stretchCache[1]?.key === key ? stretchCache[1] : undefined;
  if (!S) {
    const N = Math.max(8, Math.ceil(seg * LOOP_N));
    const X = new Float64Array(N + 1), Y = new Float64Array(N + 1), TH = new Float64Array(N + 1), RAW = new Float64Array(N + 1);
    // theta at phase pp: phase falls along the vertices (downstream)
    const thAt = (pp: number) => {
      if (pp >= L.ph[0]) return L.th[0];
      if (pp <= L.ph[n - 1]) return L.th[n - 1];
      let lo = 0, hi = n - 1;
      while (hi - lo > 1) { const mm = (lo + hi) >> 1; if (L.ph[mm] >= pp) lo = mm; else hi = mm; }
      const pa = L.ph[lo], pb = L.ph[hi], tt = pa === pb ? 0 : (pp - pa) / (pb - pa);
      return L.th[lo] + (L.th[hi] - L.th[lo]) * tt;
    };
    for (let i = 0; i <= N; i++) {                        // direction angle along the stretch
      const pp = p0 + (p1 - p0) * i / N;
      const th = thAt(pp) * Math.PI / 180;
      const pw = pp + 0.3 * cnoise(pp / 2.5, seed + 3);
      let y = 0;
      for (let j = 0; j < BEND.length; j++) {
        const fj = BEND[j][0] * (0.9 + 0.2 * hash2(j, seed + 50));
        y += BEND[j][1] * Math.sin(2 * Math.PI * fj * pw + 6.2832 * hash2(j, seed + 40));
      }
      const env = Math.min(1.35, Math.max(0.15, 0.6 + 0.6 * cnoise(pp / 6, seed + 9)));
      RAW[i] = 1.05 * th * env * y / 1.6;
    }
    integrateTamed(RAW, TH, X, Y, seg, 2.2);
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
    S = { key, p0, p1, X, Y };
    stretchCache.unshift(S); if (stretchCache.length > 4) stretchCache.length = 4;
  }
  const N = S.X.length - 1;
  const f = Math.min(N, Math.max(0, (p - S.p0) / (S.p1 - S.p0) * N)), i0 = Math.min(N - 1, Math.floor(f)), w = f - i0;
  out[0] = S.X[i0] + (S.X[i0 + 1] - S.X[i0]) * w;
  out[1] = S.Y[i0] + (S.Y[i0 + 1] - S.Y[i0]) * w;
}

/** Direction angles from raw bend strength (soft-limited to +-lim rad).  Where a
 *  stretch would loop back on itself so much that it barely advances (chord < 60% of
 *  its length; scaling it to fit would blow the loops up), its middle is damped step by
 *  step; the ends keep their angles so neighbouring stretches still join smoothly.
 *  Fills TH; X and Y are scratch here (integrated again by the caller). */
function integrateTamed(RAW: Float64Array, TH: Float64Array, X: Float64Array, Y: Float64Array, seg: number, lim: number) {
  const N = RAW.length - 1, ds = seg / N;
  let kf = 1;
  for (let it = 0; it < 8; it++) {
    for (let i = 0; i <= N; i++) {
      const k = 1 - (1 - kf) * Math.sin(Math.PI * i / N);
      TH[i] = lim * Math.tanh(RAW[i] * k / lim);
    }
    let x = 0;
    for (let i = 1; i <= N; i++) x += Math.cos(0.5 * (TH[i - 1] + TH[i])) * ds;
    if (x >= 0.6 * seg) break;
    kf *= 0.78;
  }
  X.fill(0); Y.fill(0);
}

/** Valley-scale meanders (incised or inherited loops of lowland rivers such as the
 *  Marne, Seine, Moselle: ~45 channel widths long, often nearly doubling back).  The
 *  direction angle is integrated along fixed stretches of 4 wavelengths of the global
 *  phase pv (so every tile agrees), each scaled to its chord and sheared back onto the
 *  axis.  amp (degrees) sets the loop strength.  Output: (along, across) in wavelengths. */
const vCache: { key: string; X: Float64Array; Y: Float64Array }[] = [];
function valleyLoop(pv: number, amp: number, seed: number, out: number[]) {
  const SEG = 4, N = SEG * 40;
  // integrated at one fixed strength; the caller scales the result (so a strength that
  // varies along the river never mixes differently shaped curves)
  const m = Math.floor(pv / SEG), a = 130;
  const key = seed + ":" + m;
  let S = vCache.find((c) => c.key === key);
  if (!S) {
    const X = new Float64Array(N + 1), Y = new Float64Array(N + 1), TH = new Float64Array(N + 1), RAW = new Float64Array(N + 1);
    for (let i = 0; i <= N; i++) {
      const pp = m * SEG + SEG * i / N;
      const pw = pp + 0.35 * cnoise(pp / 2.2, seed + 3);
      let y = 0;
      for (let j = 0; j < BEND.length; j++) {
        const fj = BEND[j][0] * (0.9 + 0.2 * hash2(j, seed + 50));
        y += BEND[j][1] * Math.sin(2 * Math.PI * fj * pw + 6.2832 * hash2(j, seed + 40));
      }
      const env = Math.min(1.3, Math.max(0.2, 0.7 + 0.6 * cnoise(pp / 5, seed + 9)));
      RAW[i] = a * Math.PI / 180 * env * y / 1.6;
    }
    integrateTamed(RAW, TH, X, Y, SEG, 2.2);
    const ds = SEG / N;
    for (let i = 1; i <= N; i++) {
      const th = 0.5 * (TH[i - 1] + TH[i]);
      X[i] = X[i - 1] + Math.cos(th) * ds; Y[i] = Y[i - 1] + Math.sin(th) * ds;
    }
    const sc = SEG / Math.max(X[N], 0.2 * SEG), yE = Y[N] * sc;
    for (let i = 0; i <= N; i++) {
      const u = i / N, sm = u * u * u * (10 - 15 * u + 6 * u * u);
      X[i] = X[i] * sc - u * SEG; Y[i] = Y[i] * sc - yE * sm;
    }
    S = { key, X, Y };
    vCache.unshift(S); if (vCache.length > 12) vCache.length = 12;
  }
  const f = (pv - m * SEG) / SEG * N, i0 = Math.min(N - 1, Math.max(0, Math.floor(f))), w = f - i0;
  const sc = Math.min(1.2, amp / 130);
  out[0] = (S.X[i0] + (S.X[i0 + 1] - S.X[i0]) * w) * sc;
  out[1] = (S.Y[i0] + (S.Y[i0 + 1] - S.Y[i0]) * w) * sc;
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
// lattice columns are KX metric pixels apart (KX = cos(latitude) of the tile centre)
let KX = 1;
const colX = (i: number) => (i - 0.5) * KX + 0.5;               // column -> metric x
const col0 = (m: number, M: number) => Math.max(0, Math.floor((m - 0.5) / KX + 0.5));
const col1 = (m: number, M: number) => Math.min(M - 1, Math.ceil((m - 0.5) / KX + 0.5));
export type Raster = {
  cov: Float32Array;       // open water 0..1
  eph: Uint8Array;         // 1 = ephemeral (dashed) channel pixel
  damp: Float32Array;      // 0 on the channel / floodplain floor .. 1 away from rivers
  bar: Float32Array;       // sand / gravel bars and dry beds 0..1
  isl: Float32Array;       // vegetated river islands 0..1
  fp: Float32Array;        // floodplain belt 0..1
  fpe: Float32Array;       // normalised distance to the floodplain edge (<1 inside)
  foam: Float32Array;      // white water 0..1
  tur: Float32Array;       // water colour: 0 clear .. 1 silt-laden
  deep: Float32Array;      // 0 shallows .. 1 deep thalweg
  /** drawn centrelines of the larger rivers in this tile (lon, lat, km from the mouth), so labels
   *  can follow the river as drawn rather than its coarse course */
  traces: { rid: number; ll: Float32Array }[];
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
  const lines0 = await linesIn(lon0 - marginDeg, lon0 + span + marginDeg, lat0 - span - marginDeg, lat0 + marginDeg);
  if (!lines0.length) return null;
  const MM = M * M;
  const R: Raster = {
    cov: new Float32Array(MM), eph: new Uint8Array(MM), damp: new Float32Array(MM).fill(1),
    bar: new Float32Array(MM), isl: new Float32Array(MM), fp: new Float32Array(MM), fpe: new Float32Array(MM).fill(9), foam: new Float32Array(MM),
    tur: new Float32Array(MM), deep: new Float32Array(MM), traces: [],
  };
  const latC = lat0 - span / 2;
  const cosC = Math.max(0.05, Math.cos(latC * Math.PI / 180));
  const mPerDeg = pxM / dl;
  // local metric frame (metres east / north of the tile's NW corner)
  const X = (lon: number) => (lon - lon0) * cosC * mPerDeg;
  const Y = (lat: number) => (lat - lat0) * mPerDeg;
  const tileW = span * cosC * mPerDeg, tileH = span * mPerDeg;
  // positions in metric pixels (pxM metres both ways); the lattice's columns are pxM*cosC
  // apart, so the rasterisers convert columns with colX / colOf
  const toPx = (x: number) => x / pxM + 0.5, toPy = (y: number) => -y / pxM + 0.5;
  KX = cosC;
  const lines = mergeSegments(lines0);
  lines.sort((a, b) => b.L.q[b.L.q.length - 1] - a.L.q[a.L.q.length - 1]);
  const mainPts = new Map<number, { s: number; x: number; y: number; dx: number; dy: number; hb: number }[]>();
  // confluences (metres along the main river) of the tributaries in view: the main river
  // is also placed around each, even off the tile, so every tile joins a tributary to
  // the same bent course
  const confl = new Map<number, number[]>();
  for (const { L } of lines) {
    if (L.flags & F_DISTRIB || L.endRid < 0 || L.endRid === L.rid) continue;
    const c = confl.get(L.endRid) ?? [];
    c.push(L.s[L.s.length - 1] * 1000); confl.set(L.endRid, c);
  }

  for (const { L, shift } of lines) {
    if (L.flags & F_KARST) continue;
    const n = L.lon.length;
    let impMax = 0, wMax = 0, fpMax = 0;
    for (let k = 0; k < n; k++) {
      impMax = Math.max(impMax, importance(L.q[k], L.a[k]));
      wMax = Math.max(wMax, width_m(L.q[k])); fpMax = Math.max(fpMax, L.fpw[k]);
    }
    // drawn at true scale (as on a satellite map): skip only lines whose channel and
    // floodplain are both far below a pixel
    if (wMax / pxM < 0.06 && fpMax * 1000 / pxM < 1) continue;
    const isDist = (L.flags & F_DISTRIB) !== 0, isDistL = isDist;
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
    // the offset frame turns with the axis averaged over +-4 km, so large lateral
    // offsets on a bending axis do not fold into cusps
    const vnx = new Float64Array(n), vny = new Float64Array(n);
    for (let k = 0, k0 = 0, k1 = 0; k < n; k++) {
      while (k0 < k && av[k] - av[k0] > 4000) k0++;
      while (k1 < n - 1 && av[k1] - av[k] < 4000) k1++;
      const a0 = Math.min(k0, Math.max(0, k - 1)), a1 = Math.max(k1, Math.min(n - 1, k + 1));
      const dx = ax[a1] - ax[a0], dy = ay[a1] - ay[a0], d = Math.hypot(dx, dy) || 1;
      vnx[k] = -dy / d; vny[k] = dx / d;
    }
    // (+ the largest lateral swing: broad lowland wander and valley loops reach ~12 km)
    const reach = Math.max(14 * wMax, 1300 * fpMax, 3 * pxM) + 2500 + 40 * width_m(L.q[n - 1]) + (estu ? 60 * wMax : 0)
      + (wMax < 900 && !isDistL ? 13000 : 0);
    let ka = n, kb = -1;
    for (let k = 0; k < n; k++) {
      if (ax[k] > -reach && ax[k] < tileW + reach && ay[k] < reach && ay[k] > -tileH - reach) { ka = Math.min(ka, k); kb = Math.max(kb, k); }
    }
    if (kb < 0) continue;
    ka = Math.max(0, ka - 1); kb = Math.min(n - 1, kb + 1);
    const lerp = (arr: Float64Array, k: number, t: number) => arr[k] + (arr[Math.min(k + 1, n - 1)] - arr[k]) * t;
    const axisAt = (v0: number, o: AxisPt) => {
      // beyond either end: extrapolate along the end tangent (a shifted point near a
      // segment boundary must land where the neighbouring segment puts it)
      let lo = 0, hi = n - 1;
      const v = Math.min(av[n - 1], Math.max(0, v0));
      while (hi - lo > 1) { const m = (lo + hi) >> 1; if (av[m] <= v) lo = m; else hi = m; }
      const sl = av[hi] - av[lo] || 1, t = (v - av[lo]) / sl;
      o.x = ax[lo] + (ax[hi] - ax[lo]) * t; o.y = ay[lo] + (ay[hi] - ay[lo]) * t;
      if (v0 !== v) {
        const ex = v0 < v ? 0 : n - 1, e2 = v0 < v ? 1 : n - 2;
        const tx = ax[ex] - ax[e2], ty = ay[ex] - ay[e2], tl = Math.hypot(tx, ty) || 1, dd = Math.abs(v0 - v);
        o.x += tx / tl * dd; o.y += ty / tl * dd;
      }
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

    const pts: CP[] = [], ptsBase: number[] = [];
    const auxPts: CP[] = [], auxBase: number[] = [];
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
      const dv = [0, 0], dvV = [0, 0];
      const belt: ({ x: number; y: number; b: number; f: number; tint: boolean } | null)[] = [];
      // oxbows: channel points on lowland meandering reaches (index -> room in the plain)
      const oxOk = new Map<number, number>();
      // a tributary's last stretch takes on the main river's own displacement at the
      // confluence, so it arrives where the (bent) main river actually runs
      let jD: { dx: number; dy: number } | null = null;
      const sEnd0 = L.s[n - 1] * 1000;
      const mainL = L.endRid >= 0 && L.endRid !== L.rid ? mainPts.get(L.endRid) : undefined;
      if (mainL && mainL.length) {
        let bd = Infinity;
        for (const p of mainL) { const d = Math.abs(p.s - sEnd0); if (d < bd) { bd = d; jD = p; } }
        if (bd > 3000 + 20 * Wref) jD = null;
      }
      const Lb = Math.max(300, Math.min(Math.max(8000, 40 * Wref), 0.9 * (L.s[0] - L.s[n - 1]) * 1000));
      const placeAt = (a0v: number, i: number, aux: boolean) => {
        axisAt(a0v, a0);
        const bx0 = a0.x, by0 = a0.y;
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
        // small and mid-sized lowland rivers wind through their plains far more than
        // their own bends suggest (Marne, Ouse, Thames): valley-scale meanders of a few
        // km, strongest on gentle unconfined reaches, varying in intensity along the river
        const small = clamp01((900 - wq) / 600);
        const mz = clamp01((th - 5) / 30) * (1 - 0.8 * cf) * small;
        const env = 0.5 + 0.5 * clamp01(0.6 + 0.8 * cnoise(sM / 45000, seed + 66));   // never slack
        const amp = 0.1 + 0.42 * mz * env;
        // and the broad course swings more on lowland plains (tens of km)
        off += mz * (5000 * cnoise(sM / 24000, seed + 22) + 3000 * cnoise(sM / 11000, seed + 23));
        // valley-scale loops (Marne-like) on lowland small and mid-sized rivers
        let vAlong = 0, fine = 0;
        if (bends && mz > 0.05) {
          // ~45 widths; creeks loop at no less than ~1.5 km (their valley scale)
          const small2 = 45 * wq < 1500;
          const lamV = small2 ? 1500 : 45 * wq;
          const pv = small2 ? sM / 1500 : lerp(L.ph, k, t) / 3.75;
          const vv = lamV / pxM >= 4 ? 1 : 0;
          if (vv > 0) {
            valleyLoop(pv, 150 * mz * clamp01(0.35 + 0.8 * env), seed + 333, dvV);
            const g = vv * vv * (3 - 2 * vv);
            vAlong = -dvV[0] * lamV * g * tp; fine += dvV[1] * lamV * g;   // phase runs upstream
            if (vAlong !== 0) axisAt(a0v + vAlong, a0);
          }
        }
        for (let o = 0; o < WANDER.length; o++) {
          const S = WANDER[o] * (0.85 + 0.3 * hash2(o, seed + 60));
          const f = (S / pxM >= 3 ? 1 : 0) * Math.min(1, Math.max(0, S / (8 * wq) - 1));
          if (f > 0) {
            const v = amp * S * (1 - 0.4 * cf) * f * cnoise(sM / S, seed + 61 + o) * (S < 4000 ? 1 - 0.6 * multiM(lerp(L.br, k, t), lerp(L.an, k, t)) : 1);
            if (S > 4000) off += v; else fine += v;
          }
        }
        // stay within the valley the relief carved along the traced course.  Only the
        // broad swing is held in (clamping the sum pinned long stretches against the
        // limit, where every bend flattened into a straight run)
        const Lc = Math.max(2500, 0.6 * lerp(L.fpw, k, t) * 1000, 3 * wq);
        off = 0.6 * Lc * Math.tanh(off / (0.6 * Lc)) + fine;
        if (isDist) off = 0;
        // floodplain belt follows the meander-belt centre, width varying along the river
        if (!aux && (i % bstride === 0 || i === nSeg)) {
          const q = lerp(L.q, k, t);
          if (width_m(q) / pxM >= 0.06 || lerp(L.fpw, k, t) * 1000 >= pxM) {
            const fpw = lerp(L.fpw, k, t) * 1000, br = lerp(L.br, k, t);
            const lamv = 11 * wq * Math.max(0.3, 1 - Math.pow(th / 125, 2) * 0.7);
            const beltM = (eph || isDist ? 0 : 0.5 * lamv * Math.pow(th / 110, 1.2)) + 2 * multiHalf(wq, br, lerp(L.an, k, t)) * 0.6;
            // width wanders a lot along the river: pinched where the valley closes, broad
            // where it opens, at several scales (not a band of even width)
            const fv = 0.15 + 1.9 * clamp01(0.5 + 0.5 * (0.55 * cnoise(sM / 26000, seed + 74) + 0.5 * cnoise(sM / 9000, seed + 70) + 0.4 * cnoise(sM / 2600, seed + 71) + 0.25 * cnoise(sM / 900, seed + 73)));
            const fpH = Math.max(Math.min(0.5 * fpw, 3000 + 4 * wq, 10000) * fv, beltM + wq, 0.75 * wq);   // variation after the cap, so wide plains vary too
            const sh = 0.55 * (fpH - beltM) * cnoise(sM / 14000, seed + 72);   // and leans to one side or the other
            const bo = off * tp + sh;
            belt.push({ x: a0.x + a0.nx * bo, y: a0.y + a0.ny * bo, b: beltM, f: fpH, tint: fpw > 3 * wq && !eph });
          } else belt.push(null);
        }
        // bends switch on once a wavelength spans ~4 px: all levels that show them agree
        const vis = lam / pxM >= 4 ? 1 : 0;
        let along = vAlong;
        if (!aux && bends && vis > 0.5 && th >= 45 && lerp(L.br, k, t) < 0.3 && cf < 0.3 && tp > 0.99 && !eph)
          oxOk.set(pts.length, lerp(L.fpw, k, t) * 1000);
        if (bends && vis > 0) {
          loopDev(L, lerp(L.ph, k, t), seed, dv);
          // split (island-rich) reaches run fairly straight: their belt is wider than a tight bend
          const g = vis * vis * (3 - 2 * vis) * tp * (1 - 0.8 * multiM(lerp(L.br, k, t), lerp(L.an, k, t)));
          along -= dv[0] * lam * g; off += dv[1] * lam * g / Math.max(tp, 1e-6);   // phase runs upstream
        }
        if (along !== 0) axisAt(a0v + along, a0);
        off = 1.6 * Lc * Math.tanh(off / (1.6 * Lc));
        if (aux) { auxPts.push(mkPoint(a0, off * tp)); auxBase.push(bx0, by0); }
        else { pts.push(mkPoint(a0, off * tp)); ptsBase.push(bx0, by0); }
      };
      for (let i = 0; i <= nSeg; i++) placeAt(av[ka] + (av[kb] - av[ka]) * i / nSeg, i, false);
      if (!isDist) for (const sc of confl.get(L.rid) ?? []) {
        // vertex distance of the confluence
        let kc = -1;
        for (let k = 0; k + 1 < n; k++) if ((L.s[k] * 1000 - sc) * (L.s[k + 1] * 1000 - sc) <= 0) { kc = k; break; }
        if (kc < 0) continue;
        const ds = L.s[kc] * 1000 - L.s[kc + 1] * 1000;
        const vc = av[kc] + (av[kc + 1] - av[kc]) * (ds ? (L.s[kc] * 1000 - sc) / ds : 0);
        const Rc = 6000 + 20 * Wref, st = Math.max(step, 40);
        for (let v = Math.max(0, vc - Rc); v <= Math.min(av[n - 1], vc + Rc); v += st)
          if (v < av[ka] || v > av[kb]) placeAt(v, 0, true);
      }
      if (oxOk.size > 8) drawOxbows(R, M, oxOk, pts, seed, pxM, toPx, toPy);
      if (jD && pts.length > 1) {
        // smooth correction that carries the tributary's end onto the main river's
        // bent course, keeping the tributary's own bends (the end is placed even when
        // off the tile, so every tile applies the same correction)
        let E: CP, ex: number, ey: number;
        if (kb === n - 1) { const e = pts.length - 1; E = pts[e]; ex = ptsBase[2 * e]; ey = ptsBase[2 * e + 1]; }
        else { placeAt(av[n - 1], 0, true); const e = auxPts.length - 1; E = auxPts[e]; ex = auxBase[2 * e]; ey = auxBase[2 * e + 1]; }
        const cx = ex + jD.dx - E.x, cy = ey + jD.dy - E.y;
        for (const p of pts) {
          const u = clamp01(1 - (p.s - sEnd0) / Lb), b = u * u * (3 - 2 * u);
          p.x += cx * b; p.y += cy * b;
        }
        for (const p of auxPts) {
          const u = clamp01(1 - (p.s - sEnd0) / Lb), b = u * u * (3 - 2 * u);
          p.x += cx * b; p.y += cy * b;
        }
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
    if (main && main.length && kb === n - 1 && pts.length > 4) joinTangent(pts, main, L.s[n - 1] * 1000, Wref, pxM);
    if (!isDist) {
      const own = mainPts.get(L.rid) ?? [];
      for (let j = 0; j < pts.length; j++) {
        const p = pts[j];
        own.push({ s: p.s, x: p.x, y: p.y, dx: p.x - ptsBase[2 * j], dy: p.y - ptsBase[2 * j + 1], hb: splitHalf(p) });
      }
      for (let j = 0; j < auxPts.length; j++) {
        const p = auxPts[j];
        own.push({ s: p.s, x: p.x, y: p.y, dx: p.x - auxBase[2 * j], dy: p.y - auxBase[2 * j + 1], hb: splitHalf(p) });
      }
      mainPts.set(L.rid, own);
    }
    drawChannel(R, M, pts, pxM, qv, toPx, toPy, seed, eph);
    if (!isDist && !eph && wMax > 25) {
      // centreline for labels: points inside the tile (plus a small margin), ~4 px apart
      const mg = 0.08 * tileW, ll: number[] = [];
      let lx = Infinity, ly = Infinity;
      for (const p of pts) {
        if (p.x < -mg || p.x > tileW + mg || p.y > mg || p.y < -tileH - mg) { lx = Infinity; continue; }
        if (Math.hypot(p.x - lx, p.y - ly) < 4 * pxM) continue;
        lx = p.x; ly = p.y;
        ll.push(lon0 + p.x / (cosC * mPerDeg) - shift, lat0 + p.y / mPerDeg, p.s / 1000);
      }
      if (ll.length >= 6) R.traces.push({ rid: L.rid, ll: Float32Array.from(ll) });
    }
  }
  // floodplain tint: an irregular, lobed edge and patchy interior from world-space
  // noise, so it reads as low ground following the river, not a drawn border
  for (let j = 0; j < M; j++) {
    const lat = lat0 - (j - 0.5) * dl, kx = 111.32 * Math.cos(lat * Math.PI / 180), yk = lat * 110.57;
    for (let i = 0; i < M; i++) {
      const o = j * M + i, e = R.fpe[o];
      if (e > 2.6) continue;
      const xk = (lon0 + (i - 0.5) * dl) * kx;
      const n = 0.4 * vnoise2(xk / 16, yk / 16, 905) + 0.3 * vnoise2(xk / 7, yk / 7, 901) + 0.18 * vnoise2(xk / 2.2, yk / 2.2, 902) + 0.12 * vnoise2(xk / 0.7, yk / 0.7, 903);
      const ee = e + 2.2 * (n - 0.5) * Math.min(1, Math.max(0, e + 0.6));
      // a ragged edge that thins out over a wide margin (woods giving way to the
      // surrounding country in patches), not a line where one green meets another
      const f = clamp01((1.25 - ee) / 0.9), edge = f * f * (3 - 2 * f);
      const patch = clamp01(0.45 + 0.75 * vnoise2(xk / 1.6, yk / 1.6, 904) + 0.3 * (vnoise2(xk / 5, yk / 5, 906) - 0.5));
      const thin = 1 - (1 - patch) * (1 - edge);          // gaps open mostly toward the edge
      R.fp[o] = edge * thin;
    }
  }
  return R;
}

/** Bring a tributary into its main river the way real confluences look: the last
 *  stretch is rebuilt as a smooth curve that arrives at ~20-35 degrees to the main
 *  river's downstream direction (flows merge; they do not meet head-on), ending on the
 *  main channel a little downstream of where the tributary starts to turn. */
/** how far out from the centreline a tributary should arrive: on a river split by
 *  islands, in the outer channel on its own side (not across the islands) */
function splitHalf(p: CP) {
  if (multiM(p.br, p.an) <= 0.02) return 0;
  return Math.max(0, 0.8 * multiHalf(p.w, p.br, p.an) - 0.45 * p.w);
}
function joinTangent(pts: CP[], main: { s: number; x: number; y: number; hb: number }[], sE: number, W: number, pxM: number) {
  const last = pts[pts.length - 1];
  // where the main river is near the mapped confluence
  let bi = -1, bd = Infinity;
  for (let j = 0; j < main.length; j++) {
    const p = main[j];
    if (Math.abs(p.s - sE) > 40 * W + 12000) continue;
    const d = Math.hypot(p.x - last.x, p.y - last.y);
    if (d < bd) { bd = d; bi = j; }
  }
  if (bi < 0 || bd > 1500 + 6 * W + 3 * pxM) return;      // only a final adjustment
  // main river's downstream direction there (points ordered along each of its segments)
  const tang = (j: number) => {
    const ds = Math.max(4 * W, 3 * pxM, 300);
    let up = j, dn = j;
    for (let m = j; m >= 0 && j - m < 2000; m--) { if (Math.abs(main[m].s - main[j].s) > 3 * ds) break; up = m; if (Math.abs(main[m].s - main[j].s) >= ds) break; }
    for (let m = j; m < main.length && m - j < 2000; m++) { if (Math.abs(main[m].s - main[j].s) > 3 * ds) break; dn = m; if (Math.abs(main[m].s - main[j].s) >= ds) break; }
    let tx = main[dn].x - main[up].x, ty = main[dn].y - main[up].y;
    if (main[dn].s > main[up].s) { tx = -tx; ty = -ty; }
    const l = Math.hypot(tx, ty);
    return l > 0 ? [tx / l, ty / l] : null;
  };
  // length of the rebuilt stretch
  const Lj = Math.max(2.5 * bd, 10 * W, 5 * pxM, 500);
  let ia = pts.length - 1, run = 0;
  while (ia > 1 && run < Lj) { run += Math.hypot(pts[ia].x - pts[ia - 1].x, pts[ia].y - pts[ia - 1].y); ia--; }
  if (pts.length - ia < 4) return;
  const P0 = pts[ia];
  // arrival point: the main river point closest to P0 that lies downstream of it
  let T = tang(bi);
  if (!T) return;
  let jb = -1, jd = Infinity;
  for (let j = 0; j < main.length; j++) {
    const p = main[j];
    if (Math.abs(p.s - main[bi].s) > Lj * 2 + 2000) continue;
    const dx = p.x - P0.x, dy = p.y - P0.y, d = Math.hypot(dx, dy);
    if (d < 0.5 * Lj || d > 2 * Lj || (dx * T[0] + dy * T[1]) < 0.35 * d) continue;
    if (d < jd) { jd = d; jb = j; }
  }
  if (jb < 0) return;
  const J0 = main[jb];
  T = tang(jb) ?? T;
  // approach from the tributary's side, angled into the main channel
  const side = Math.sign(T[0] * (P0.y - J0.y) - T[1] * (P0.x - J0.x)) || 1;
  // arrive in the outer channel on that side (normal to the left of T is (-T1, T0))
  const J = { x: J0.x - side * T[1] * J0.hb, y: J0.y + side * T[0] * J0.hb };
  const phi = -side * (20 + 15 * hash2(jb, 77)) * Math.PI / 180;
  const T1x = Math.cos(phi) * T[0] - Math.sin(phi) * T[1], T1y = Math.sin(phi) * T[0] + Math.cos(phi) * T[1];
  const k0 = Math.max(0, ia - 2);
  let T0x = P0.x - pts[k0].x, T0y = P0.y - pts[k0].y;
  const l0 = Math.hypot(T0x, T0y) || 1; T0x /= l0; T0y /= l0;
  const D = Math.hypot(J.x - P0.x, J.y - P0.y);
  const nOut = pts.length - ia;
  for (let i = 1; i < nOut; i++) {
    const u = i / (nOut - 1), u2 = u * u, u3 = u2 * u;
    const h00 = 2 * u3 - 3 * u2 + 1, h10 = u3 - 2 * u2 + u, h01 = -2 * u3 + 3 * u2, h11 = u3 - u2;
    const p = pts[ia + i];
    p.x = h00 * P0.x + h10 * T0x * D + h01 * J.x + h11 * T1x * D;
    p.y = h00 * P0.y + h10 * T0y * D + h01 * J.y + h11 * T1y * D;
  }
}

/** floodplain: smooth the relief across the meander belt and tint the plain */
function drawBelt(R: Raster, M: number, ax: number, ay: number, bx: number, by: number,
  beltPx: number, fpPx: number, tint: boolean) {
  const RR = (tint ? beltPx + 2.2 * (fpPx - beltPx) : fpPx) + 1.5;   // the tint's ragged fade reaches past the plain
  const x0 = col0(Math.min(ax, bx) - RR, M), x1 = col1(Math.max(ax, bx) + RR, M);
  const y0 = Math.max(0, Math.floor(Math.min(ay, by) - RR)), y1 = Math.min(M - 1, Math.ceil(Math.max(ay, by) + RR));
  if (x0 > x1 || y0 > y1) return;
  const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy;
  for (let j = y0; j <= y1; j++)
    for (let i = x0; i <= x1; i++) {
      const mi = colX(i);
      let t = L2 > 0 ? ((mi - ax) * dx + (j - ay) * dy) / L2 : 0;
      t = t < 0 ? 0 : t > 1 ? 1 : t;
      const d = Math.hypot(mi - ax - t * dx, j - ay - t * dy);
      if (d > RR) continue;
      const o = j * M + i;
      const dm = clamp01((d - beltPx) / Math.max(fpPx - beltPx, 1));
      const sm = dm * dm * (3 - 2 * dm);
      if (sm < R.damp[o]) R.damp[o] = sm;
      if (tint) { const e = (d - beltPx) / Math.max(fpPx - beltPx, 1); if (e < R.fpe[o]) R.fpe[o] = e; }
    }
}

/** Oxbow lakes: abandoned meander loops left in the floodplain.  Each meander wavelength
 *  of a lowland meandering reach has a small chance of one; it is a lumpy horseshoe a
 *  few channel widths across, its open side (the old cut-off neck) facing the river,
 *  set a little way off the bank, narrower than the river and pinching out at both
 *  horns where they have silted up.  Placed only where it fits in the plain clear of
 *  the live channel. */
function drawOxbows(R: Raster, M: number, ok: Map<number, number>, pts: CP[], seed: number,
  pxM: number, toPx: (x: number) => number, toPy: (y: number) => number) {
  const done = new Set<number>();
  for (const [i, fpw] of ok) {
    const m = Math.floor(pts[i].u / 11);
    if (done.has(m)) continue;
    done.add(m);
    if (hash2(m, seed + 900) > 0.13) continue;
    // the channel point nearest the chosen phase within this wavelength
    const c = 11 * (m + hash2(m, seed + 901));
    let bi = -1, bd = Infinity;
    for (let j = Math.max(1, i - 400); j < Math.min(pts.length - 1, i + 400); j++) {
      if (!ok.has(j)) continue;
      const d = Math.abs(pts[j].u - c);
      if (d < bd) { bd = d; bi = j; }
    }
    if (bi < 0 || bd > 1) continue;
    const P = pts[bi], W = P.w;
    const h = hash2(m, seed + 902), h2 = hash2(m, seed + 903);
    const Rr = Math.min((1.1 + 0.9 * h) * W, 3500);       // loop radius (cut-off bends are ~1-2 W)
    const wo = (0.45 + 0.3 * h2) * Math.min(W, 1500);    // lake width (silting narrows it)
    if (wo < 0.7 * pxM || Rr < 3 * pxM) continue;
    const gap = (0.5 + 1.6 * hash2(m, seed + 904)) * W;
    if (2 * Rr + gap + W > 0.5 * fpw) continue;           // must fit in the plain
    let tx = pts[bi + 1].x - pts[bi - 1].x, ty = pts[bi + 1].y - pts[bi - 1].y;
    const tl = Math.hypot(tx, ty) || 1; tx /= tl; ty /= tl;
    const side = hash2(m, seed + 905) < 0.5 ? -1 : 1;
    const nx = -ty * side, ny = tx * side;
    const cx = P.x + nx * (0.5 * W + gap + Rr), cy = P.y + ny * (0.5 * W + gap + Rr);
    const face = Math.atan2(ny, nx);                     // centre -> away from the river
    const keep = Math.PI * (0.38 + 0.24 * hash2(m, seed + 906));   // a crescent, not a ring
    const ph1 = 6.2832 * hash2(m, seed + 907), ph2 = 6.2832 * hash2(m, seed + 908), el = 1 + 0.35 * hash2(m, seed + 909);
    // sample the loop; reject if any of it comes near the live channel
    const NS = 64, lx: number[] = [], ly: number[] = [], lw: number[] = [];
    for (let k = 0; k <= NS; k++) {
      const a = -keep + 2 * keep * k / NS, th = face + a;
      const rr = Rr * (1 + 0.13 * Math.sin(2 * a + ph1) + 0.07 * Math.sin(3 * a + ph2));
      // ellipse stretched along the river
      const ex = Math.cos(th) * rr, ey = Math.sin(th) * rr;
      const al = ex * tx + ey * ty, ac = ex * nx + ey * ny;
      lx.push(cx + tx * al * el + nx * ac); ly.push(cy + ty * al * el + ny * ac);
      const t = k / NS;
      lw.push(0.5 * wo * Math.pow(Math.sin(Math.PI * t), 0.7) * (0.8 + 0.4 * Math.sin(5 * a + ph2)));
    }
    let clear = true;
    for (let k = 0; k <= NS && clear; k += 4)
      for (let j = Math.max(0, bi - 600); j < Math.min(pts.length, bi + 600); j += 2) {
        const dx = pts[j].x - lx[k], dy = pts[j].y - ly[k];
        if (dx * dx + dy * dy < Math.pow(0.5 * pts[j].w + 0.6 * W + 0.5 * wo, 2)) { clear = false; break; }
      }
    if (!clear) continue;
    for (let k = 0; k < NS; k++) {
      const hwp = 0.5 * (lw[k] + lw[k + 1]) / pxM;
      if (hwp <= 0.05) continue;
      const ax = toPx(lx[k]), ay = toPy(ly[k]), bx = toPx(lx[k + 1]), by = toPy(ly[k + 1]);
      const RR = hwp + 1;
      const x0 = col0(Math.min(ax, bx) - RR, M), x1 = col1(Math.max(ax, bx) + RR, M);
      const y0 = Math.max(0, Math.floor(Math.min(ay, by) - RR)), y1 = Math.min(M - 1, Math.ceil(Math.max(ay, by) + RR));
      const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy;
      for (let yy = y0; yy <= y1; yy++) for (let xx = x0; xx <= x1; xx++) {
        const mx = colX(xx);
        let u = L2 > 0 ? ((mx - ax) * dx + (yy - ay) * dy) / L2 : 0;
        u = u < 0 ? 0 : u > 1 ? 1 : u;
        const d = Math.hypot(mx - ax - u * dx, yy - ay - u * dy);
        const cv = clamp01(hwp + 0.5 - d);
        const o = yy * M + xx;
        if (cv > R.cov[o]) R.cov[o] = cv;
      }
    }
  }
}

// per-line scratch: nearest-centreline frame for every pixel near a resolved channel
let FS = 0;
let fD = new Float32Array(0), fS = new Float64Array(0), fU = new Float64Array(0), fE = new Uint8Array(0), fN = new Float32Array(0), fK = new Int32Array(0), fT = new Float32Array(0);
let fStamp = new Int32Array(0);
let fRC = new Float64Array(0), fBR = new Float64Array(0), fAN = new Float64Array(0);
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
  // silt load: braided and big lowland rivers run brown-green, upland streams clear
  let brM = 0, wM = 0;
  for (const p of pts) { brM = Math.max(brM, p.br); wM = Math.max(wM, p.w); }
  const tur = clamp01(0.08 + 0.4 * hash2(seed, 5) + 0.7 * brM) * clamp01(Math.log10(Math.max(wM, 1)) / 2.6);
  const dashLen = 9 * pxM;
  // pass 1: thin lines for unresolved reaches; nearest-centreline frame for resolved ones
  for (let k = 0; k < pts.length - 1; k++) {
    const A = pts[k], B = pts[k + 1];
    if (Math.max(A.w, B.w) / pxM < 0.06) continue;
    const wAB = Math.max(A.w, B.w);
    const mlt = !eph && Math.max(multiM(A.br, A.an), multiM(B.br, B.an)) > 0.02;
    const belt = eph ? 2 * ephBed(wAB, Math.max(A.br, B.br)) : 2 * Math.max(multiHalf(wAB, A.br, A.an), multiHalf(wAB, B.br, B.an));
    // unresolved, a split river is drawn as the water it carries (one line of its width)
    const resolved = A.w / pxM > 1.6 || (mlt && belt / pxM > 4);
    if (!resolved && eph && ((A.s / dashLen) % 1 + 1) % 1 > 0.62) continue;
    const ax = toPx(A.x), ay = toPy(A.y), bx = toPx(B.x), by = toPy(B.y);
    const wpxLine = A.w / pxM;   // true width: sub-pixel channels fade instead of being widened
    const hwB = resolved ? 0.5 * Math.max(eph || mlt ? belt : wAB * 1.05, A.w) / pxM : 0.5 * wpxLine;
    const RR = hwB + 1.5;
    const x0 = col0(Math.min(ax, bx) - RR, M), x1 = col1(Math.max(ax, bx) + RR, M);
    const y0 = Math.max(0, Math.floor(Math.min(ay, by) - RR)), y1 = Math.min(M - 1, Math.ceil(Math.max(ay, by) + RR));
    if (x0 > x1 || y0 > y1) continue;
    const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy, Ls = Math.sqrt(L2) || 1;
    const nxv = -dy / Ls, nyv = dx / Ls;
    for (let j = y0; j <= y1; j++)
      for (let i = x0; i <= x1; i++) {
        const mi = colX(i);
        let t = L2 > 0 ? ((mi - ax) * dx + (j - ay) * dy) / L2 : 0;
        t = t < 0 ? 0 : t > 1 ? 1 : t;
        const ex = mi - (ax + t * dx), ey = j - (ay + t * dy);
        const d = Math.hypot(ex, ey);
        if (d > RR) continue;
        const o = j * M + i;
        if (!resolved) {
          if (wpxLine > 0.5 && d < hwB + 1 && R.damp[o] > 0) R.damp[o] = Math.min(R.damp[o], clamp01(d - hwB));
          const c = wpxLine >= 1 ? clamp01(0.5 * wpxLine + 0.5 - d) : wpxLine * clamp01(1 - d);
          // (bigger rivers are drawn first: their islands stay dry land)
          if (c > R.cov[o] && R.isl[o] + R.bar[o] < 0.5) { R.cov[o] = c; R.eph[o] = eph ? 1 : 0; }
          continue;
        }
        if (fStamp[o] !== stamp) { fStamp[o] = stamp; fD[o] = Infinity; touched.push(o); }
        if (d < fD[o]) {
          fD[o] = d; fK[o] = k; fT[o] = t;
          fS[o] = A.s + (B.s - A.s) * t; fU[o] = A.u + (B.u - A.u) * t;
          const endCap = (k === 0 && t <= 0) || (k === pts.length - 2 && t >= 1);
          const pr = ex * nxv + ey * nyv;
          fN[o] = (endCap || t <= 0 || t >= 1 ? (pr < 0 ? -d : d) : pr) * pxM; fE[o] = endCap ? 1 : 0;
        }
      }
  }
  // bend radius along the channel, over a baseline of a few widths (not the small
  // wiggles), held to the tightest value nearby
  if (fRC.length < pts.length) { fRC = new Float64Array(pts.length * 2); fBR = new Float64Array(pts.length * 2); fAN = new Float64Array(pts.length * 2); }
  {
    const np = pts.length, cum = new Float64Array(np);
    for (let i = 1; i < np; i++) cum[i] = cum[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
    let a = 0, b = 0;
    for (let i = 0; i < np; i++) {
      const Lb = 1.5 * pts[i].w + 2 * pxM;
      while (a < i && cum[i] - cum[a + 1] >= Lb) a++;
      while (b < np - 1 && cum[b] - cum[i] < Lb) b++;
      const P = pts[i], A = pts[a], B = pts[b];
      const a1 = Math.atan2(P.y - A.y, P.x - A.x), a2 = Math.atan2(B.y - P.y, B.x - P.x);
      let d = Math.abs(a2 - a1); if (d > Math.PI) d = 2 * Math.PI - d;
      const L = 0.5 * (cum[b] - cum[a]);
      fRC[i] = a === i || b === i ? Infinity : L / Math.max(d, 1e-6);
    }
    const tmp = Float64Array.from(fRC.subarray(0, np));
    for (let i = 0, lo = 0, hi = 0; i < np; i++) {
      const R = 2 * pts[i].w;
      while (cum[i] - cum[lo] > R) lo++;
      while (hi < np - 1 && cum[hi + 1] - cum[i] <= R) hi++;
      let mn = Infinity;
      for (let j = lo; j <= hi; j++) mn = Math.min(mn, tmp[j]);
      fRC[i] = Math.min(mn, 1e7);
    }
    // braiding and anabranching indices averaged over ~10 widths: the vertex values can
    // jump between neighbours, and islands would switch on and off as abruptly
    for (let i = 0, lo = 0, hi = 0; i < np; i++) {
      const R = 10 * pts[i].w;
      while (cum[i] - cum[lo] > R) lo++;
      while (hi < np - 1 && cum[hi + 1] - cum[i] <= R) hi++;
      let sb = 0, sa = 0, sw = 0;
      for (let j = lo; j <= hi; j++) { const wt = 1 - Math.abs(cum[j] - cum[i]) / (R + 1); sb += pts[j].br * wt; sa += pts[j].an * wt; sw += wt; }
      fBR[i] = sb / sw; fAN[i] = sa / sw;
    }
    // then smoothed, so islands narrow gradually into a bend instead of being cut off
    for (let pass = 0; pass < 2; pass++) {
      tmp.set(fRC.subarray(0, np));
      for (let i = 0, lo = 0, hi = 0; i < np; i++) {
        const R = 3 * pts[i].w;
        while (cum[i] - cum[lo] > R) lo++;
        while (hi < np - 1 && cum[hi + 1] - cum[i] <= R) hi++;
        let sm = 0;
        for (let j = lo; j <= hi; j++) sm += Math.min(tmp[j], 60 * pts[j].w);
        fRC[i] = sm / (hi - lo + 1);
      }
    }
  }
  // pass 2: channel form in one coherent (along, across) frame
  for (const o of touched) {
    const k = fK[o], t = fT[o], A = pts[k], B = pts[k + 1];
    const s = fS[o], U = fU[o], nn = fN[o];
    const w = A.w + (B.w - A.w) * t, hw = w / 2;
    const br = fBR[k] + (fBR[k + 1] - fBR[k]) * t, an = fAN[k] + (fAN[k + 1] - fAN[k]) * t;
    const m = eph ? 0 : multiM(br, an);
    const bed = eph ? ephBed(w, br) : multiHalf(w, br, an);
    const an_ = Math.abs(nn);
    // an island or bar of a bigger river (drawn earlier) is not flooded by this one
    const dry0 = R.isl[o] + R.bar[o] >= 0.5;
    const reach = eph || m > 0.02 ? Math.max(bed, hw) : hw * 1.05;
    if (an_ < reach + pxM && R.damp[o] > 0) R.damp[o] = Math.min(R.damp[o], clamp01((an_ - reach) / pxM));
    let water = 0, bar = 0, isl = 0;
    if (fE[o]) {
      // round end cap (mouth / line end): plain water, no along-channel patterns
      water = clamp01(((eph ? Math.max(bed, hw) : hw) - an_) / pxM + 0.5) * (eph ? 0.35 : 1);
    } else if (eph) {
      // dry sandy bed with a faint, wandering low-water thread
      bar = clamp01((bed - an_) / pxM + 0.5);
      const th = (vnoise(U / 12, seed + 7) - 0.5) * bed;
      water = 0.35 * clamp01((0.12 * w - Math.abs(nn - th)) / pxM + 0.5);
    } else if (m > 0.02) {
      // split river: threads around lens islands (see threads()); fixed along-flow scale,
      // since U counts widths from the mouth and a varying divisor would smear the pattern
      threads(U, nn, w, m, multiM2(br, an), br, seed + 13, pxM, fRC[k] + (fRC[k + 1] - fRC[k]) * t);
      water = MT[0]; isl = MT[1]; bar = MT[2];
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
    if (dry0) { water = 0; bar = 0; isl = 0; }
    if (water > R.cov[o]) {
      R.cov[o] = water; R.eph[o] = 0; R.tur[o] = tur;
      // deeper (darker) water along the thalweg of wide channels
      R.deep[o] = w / pxM > 6 && m <= 0.02 ? clamp01(1 - Math.pow(an_ / hw, 2)) * clamp01((w / pxM - 6) / 10) : 0;
    }
    if (bar > R.bar[o]) R.bar[o] = bar;
    if (isl > R.isl[o]) R.isl[o] = isl;
  }
}
