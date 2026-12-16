/**
 * Rivers for the deep-zoom renderer (Stage 6 vectors).
 *
 * Lines come from rivers/{i}_{j}.bin chunks (see pipeline/worldgen/export/rivers.py).
 * At render time each line is smoothed (Chaikin), and in low, gentle reaches it
 * meanders: a sine-generated offset whose wavelength (~11 x channel width) and
 * amplitude (~2.5 x width) follow the channel's hydraulic geometry, phase-locked
 * to distance from the mouth so it is identical in every tile. Tributaries are
 * pinned to the meandering main channel they join.
 */

export type Line = {
  order: number; flags: number; rid: number; endRid: number;
  lon: Float64Array; lat: Float64Array; q: Float64Array; s: Float64Array; a: Float64Array;
  x0: number; x1: number; y0: number; y1: number;
};

export const F_EPHEMERAL = 1, F_SEASONAL = 2, F_DISTRIB = 4, F_KARST = 8, F_INLAND = 16;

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
      v.push([lon, dv.getFloat32(o + 4, true), dv.getFloat32(o + 8, true), dv.getFloat32(o + 12, true), dv.getFloat32(o + 16, true)]);
      o += 20;
    }
    // the last vertex is the junction: keep the line's own flow there
    v = chaikin(v, flags & F_DISTRIB ? 1 : 2);
    const m = v.length;
    const L: Line = {
      order, flags, rid, endRid,
      lon: new Float64Array(m), lat: new Float64Array(m), q: new Float64Array(m), s: new Float64Array(m), a: new Float64Array(m),
      x0: Infinity, x1: -Infinity, y0: Infinity, y1: -Infinity,
    };
    v.forEach((p, k) => {
      L.lon[k] = p[0]; L.lat[k] = p[1]; L.q[k] = p[2]; L.s[k] = p[3]; L.a[k] = p[4];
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
      if (have.has(k)) keys.push([k, i - ii]);   // chunk shift in whole turns (x d degrees)
    }
  const seen = new Set<Line>();
  const out: { L: Line; shift: number }[] = [];
  for (const [k, sh] of keys) {
    const ls = await chunk(k);
    for (const L of ls) {
      if (seen.has(L)) continue;
      // a line may be stored with longitudes in another turn; try the shifts that overlap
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

// ---------------------------------------------------------------- drawing
export const visibleQ = (level: number) => 3000 / Math.pow(3, level - 0);
export const importance = (q: number, a: number) => Math.max(q, a * 0.004);
const width_m = (q: number) => 4.5 * Math.sqrt(Math.max(q, 0));

function hash(n: number) {
  let x = (n | 0) ^ 0x9e3779b9;
  x = Math.imul(x ^ (x >>> 16), 0x85ebca6b);
  x = Math.imul(x ^ (x >>> 13), 0xc2b2ae35);
  return ((x ^ (x >>> 16)) >>> 0) / 4294967296;
}

/** smooth 1D value noise in [0, 1] */
function vnoise(t: number, seed: number) {
  const i = Math.floor(t), f = t - i;
  const u = f * f * (3 - 2 * f);
  return hash(i * 7919 + seed) * (1 - u) + hash((i + 1) * 7919 + seed) * u;
}

export type Raster = {
  cov: Float32Array;       // channel coverage 0..1
  eph: Uint8Array;         // 1 = ephemeral channel pixel
  damp: Float32Array;      // 0 on the channel / floodplain floor .. 1 away from rivers
};

/**
 * Rasterise rivers into an M x M lattice whose pixel (i, j) centre is at
 * lon0 + (i - 0.5) * dl, lat0 - (j - 0.5) * dl (the renderer's lattice).
 * slopeAt(lon, lat) gives the T1 terrain gradient (m/m) for meander suppression.
 */
export async function rasterRivers(level: number, lon0: number, lat0: number, span: number, M: number,
  pxM: number, slopeAt: (lon: number, lat: number) => number): Promise<Raster | null> {
  const qv = visibleQ(level);
  const dl = span / (M - 2);
  const marginDeg = Math.max(span * 0.06, 0.05);
  const lines = await linesIn(lon0 - marginDeg, lon0 + span + marginDeg, lat0 - span - marginDeg, lat0 + marginDeg);
  if (!lines.length) return null;
  const cov = new Float32Array(M * M), eph = new Uint8Array(M * M), damp = new Float32Array(M * M).fill(1);
  const latC = lat0 - span / 2;
  const cosC = Math.max(0.05, Math.cos(latC * Math.PI / 180));
  const mPerDeg = pxM / dl;                      // metres per degree of latitude
  const toX = (lon: number) => (lon - lon0) / dl + 0.5;
  const toY = (lat: number) => (lat0 - lat) / dl + 0.5;
  // main channels first, so tributaries can be pinned to their meandering course
  lines.sort((a, b) => b.L.q[b.L.q.length - 1] - a.L.q[a.L.q.length - 1]);
  const mainPts = new Map<number, { s: number; x: number; y: number }[]>();
  for (const { L, shift } of lines) {
    if (L.flags & F_KARST) continue;
    const n = L.lon.length;
    let impMax = 0;
    for (let k = 0; k < n; k++) impMax = Math.max(impMax, importance(L.q[k], L.a[k]));
    if (impMax < qv) continue;
    const isDist = (L.flags & F_DISTRIB) !== 0;
    const seed = (L.rid * 2654435761) >>> 0;
    // densify + meander, in a local metric frame (x east, y north, metres)
    const pts: { x: number; y: number; q: number; imp: number; s: number; g: number }[] = [];
    const ownPts = mainPts.get(L.rid) ?? [];
    for (let k = 0; k < n - 1; k++) {
      const la = L.lat[k], lb = L.lat[k + 1], oa = L.lon[k] + shift, ob = L.lon[k + 1] + shift;
      const segM = Math.hypot((ob - oa) * cosC, lb - la) * mPerDeg;
      const q = L.q[k], W = width_m(q);
      const lam = Math.max(11 * W, 80);
      // skip segments far from the tile
      const ext = (3 * W + 600) / mPerDeg + 2 * dl;
      if (Math.max(oa, ob) < lon0 - ext || Math.min(oa, ob) > lon0 + span + ext ||
        Math.max(la, lb) < lat0 - span - ext || Math.min(la, lb) > lat0 + ext) continue;
      const step = Math.max(Math.min(lam / 10, 3 * pxM), pxM * 0.6);
      const steps = Math.max(1, Math.min(4000, Math.ceil(segM / step)));
      // gentle reaches meander; steep ones run straight in their valley
      const g = slopeAt((oa + ob) / 2, (la + lb) / 2);
      const gentle = isDist ? 0.25 : Math.max(0, Math.min(1, 1 - g / 0.004));
      const dirx = (ob - oa) * cosC, diry = lb - la;
      const dn = Math.hypot(dirx, diry) || 1;
      const px_ = -diry / dn, py_ = dirx / dn;           // left normal (east/north units)
      for (let t = 0; t < steps; t++) {
        const u = t / steps;
        const s = (L.s[k] + (L.s[k + 1] - L.s[k]) * u) * 1000;
        let off = 0;
        if (gentle > 0.02 && W > 2 && lam / pxM > 3) {
          const amp = 2.4 * W * gentle * (0.35 + 0.9 * vnoise(s / (6 * lam), seed));
          const ph = 2 * Math.PI * s / lam + 6.283 * hash(seed);
          off = amp * (Math.sin(ph) + 0.28 * Math.sin(2 * ph + 1.3) + 0.12 * Math.sin(3 * ph + 0.4));
          // pin the ends of distributary/inland fans and the very first vertex
          if (k === 0 && u < 0.5 && L.order <= 1) off *= u * 2;
        }
        const x = (oa + (ob - oa) * u) * cosC * mPerDeg + px_ * off;
        const y = (la + (lb - la) * u) * mPerDeg + py_ * off;
        pts.push({ x, y, q, imp: importance(q, L.a[k]), s, g: gentle });
      }
    }
    // final vertex: on the meandering main river this line joins, if drawn
    const kE = n - 1;
    let ex = (L.lon[kE] + shift) * cosC * mPerDeg, ey = L.lat[kE] * mPerDeg;
    const main = L.endRid >= 0 && L.endRid !== L.rid ? mainPts.get(L.endRid) : undefined;
    if (main && main.length) {
      const sE = L.s[kE] * 1000;
      let best = main[0], bd = Infinity;
      for (const p of main) { const d = Math.abs(p.s - sE); if (d < bd) { bd = d; best = p; } }
      if (bd < 20 * width_m(L.q[kE]) + 4 * pxM) {
        // bend the last stretch smoothly onto the main channel
        const dx = best.x - ex, dy = best.y - ey;
        const tail = Math.min(pts.length, 24);
        for (let j = 0; j < tail; j++) {
          const w = (j + 1) / (tail + 1);
          const p = pts[pts.length - tail + j];
          p.x += dx * w * w; p.y += dy * w * w;
        }
        ex = best.x; ey = best.y;
      }
    }
    pts.push({ x: ex, y: ey, q: L.q[kE], imp: importance(L.q[kE], L.a[kE]), s: L.s[kE] * 1000, g: pts.length ? pts[pts.length - 1].g : 0.5 });
    if (!isDist) {
      for (const p of pts) ownPts.push({ s: p.s, x: p.x, y: p.y });
      mainPts.set(L.rid, ownPts);
    }
    // rasterise
    const eFlag = (L.flags & F_EPHEMERAL) !== 0;
    const dashLen = 9 * pxM;
    for (let k = 0; k < pts.length - 1; k++) {
      const A = pts[k], B = pts[k + 1];
      if (A.imp < qv) continue;
      if (eFlag && ((A.s / dashLen) % 1 + 1) % 1 > 0.62) continue;
      const W = width_m(A.q);
      const wpx = Math.max(W / pxM, Math.min(3.2, Math.max(0, 0.9 + 0.45 * Math.log2(A.imp / qv))));
      const hw = 0.5 * wpx;
      // valley floor kept smooth (the detail noise is damped): floodplain of
      // big lowland rivers, a narrow strip along small ones
      const fp = Math.max(1.5 * W, 30 * Math.sqrt(Math.max(A.q, 0)) * A.g) / pxM + 1.5;
      const ax = toX(A.x / (cosC * mPerDeg)), ay = toY(A.y / mPerDeg);
      const bx = toX(B.x / (cosC * mPerDeg)), by = toY(B.y / mPerDeg);
      const R = Math.max(hw, fp) + 1;
      const x0 = Math.max(0, Math.floor(Math.min(ax, bx) - R)), x1 = Math.min(M - 1, Math.ceil(Math.max(ax, bx) + R));
      const y0 = Math.max(0, Math.floor(Math.min(ay, by) - R)), y1 = Math.min(M - 1, Math.ceil(Math.max(ay, by) + R));
      if (x0 > x1 || y0 > y1) continue;
      const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy;
      for (let j = y0; j <= y1; j++)
        for (let i = x0; i <= x1; i++) {
          let t = L2 > 0 ? ((i - ax) * dx + (j - ay) * dy) / L2 : 0;
          t = t < 0 ? 0 : t > 1 ? 1 : t;
          const d = Math.hypot(ax + t * dx - i, ay + t * dy - j);
          const o = j * M + i;
          const c = Math.min(1, Math.max(0, hw + 0.5 - d));
          if (c > cov[o]) { cov[o] = c; eph[o] = eFlag ? 1 : 0; }
          const dm = Math.min(1, Math.max(0, (d - hw) / fp));
          const sm = dm * dm * (3 - 2 * dm);
          if (sm < damp[o]) damp[o] = sm;
        }
    }
  }
  return { cov, eph, damp };
}
