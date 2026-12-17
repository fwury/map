/**
 * The Crowned Plain's tree (Stage 8, manifest veg.powers.crown): a single tree
 * several kilometres tall over a bright spring.  Its crown is drawn as a vast
 * domed canopy (heights and imagery); its roots break the plain around it into
 * radial ridges, pools and streams.
 */
type Noise3 = (x: number, y: number, z: number) => number;
let pn: Noise3 = () => 0;
let R = 7_645_000;
let T: { c: number[]; e: number[]; n: number[]; lat: number; lon: number; r: number; h: number } | null = null;

export function initCrown(p: { lat: number; lon: number; crown_km: number; height_m: number } | undefined, radiusM: number, perlin: Noise3) {
  pn = perlin; R = radiusM; T = null;
  if (!p) return;
  const la = p.lat * Math.PI / 180, lo = p.lon * Math.PI / 180;
  T = {
    c: [Math.cos(la) * Math.cos(lo), Math.cos(la) * Math.sin(lo), Math.sin(la)],
    e: [-Math.sin(lo), Math.cos(lo), 0],
    n: [-Math.sin(la) * Math.cos(lo), -Math.sin(la) * Math.sin(lo), Math.cos(la)],
    lat: p.lat, lon: p.lon, r: p.crown_km * 1000, h: p.height_m,
  };
}

export function crownIn(lon0: number, lon1: number, lat0: number, lat1: number): boolean {
  if (!T) return false;
  const m = T.r * 2.4 / R * 180 / Math.PI;
  const la0 = Math.min(lat0, lat1), la1 = Math.max(lat0, lat1);
  if (T.lat + m < la0 || T.lat - m > la1) return false;
  const dl = m / Math.max(0.05, Math.cos(T.lat * Math.PI / 180));
  let d = T.lon - 0.5 * (lon0 + lon1);
  d = ((d + 540) % 360) - 180;
  return Math.abs(d) <= 0.5 * Math.abs(lon1 - lon0) + dl;
}

function local(px: number, py: number, pz: number): [number, number] {
  const t = T!;
  const qx = px - t.c[0] * R, qy = py - t.c[1] * R, qz = pz - t.c[2] * R;
  return [qx * t.e[0] + qy * t.e[1] + qz * t.e[2], qx * t.n[0] + qy * t.n[1] + qz * t.n[2]];
}

/** Lumpy outline: billowing clumps of foliage. */
function edge(x: number, y: number) {
  const th = Math.atan2(y, x);
  return T!.r * (1 + 0.07 * pn(Math.cos(th) * 3, Math.sin(th) * 3, 1.7) + 0.03 * pn(Math.cos(th) * 11, Math.sin(th) * 11, 4.1));
}

/** Height added by the canopy (m). */
export function crownHeight(px: number, py: number, pz: number): number {
  if (!T) return 0;
  const [x, y] = local(px, py, pz);
  const d = Math.hypot(x, y), r = edge(x, y);
  if (d >= r) return 0;
  const t = 1 - (d / r) ** 2;
  const clump = 1 + 0.05 * pn(x / 900, y / 900, 2.2) + 0.02 * pn(x / 250, y / 250, 5.5);
  return T.h * Math.pow(t, 0.45) * clump;
}

/** Canopy foliage, and the root-broken ground around it. */
export function crownSurface(px: number, py: number, pz: number, pxM: number, out: number[]) {
  if (!T) return;
  const [x, y] = local(px, py, pz);
  const d = Math.hypot(x, y), r = edge(x, y);
  const fine = Math.min(1, Math.max(0, (400 - pxM) / 350));
  if (d < r) {
    const q = pn(x / 700 + 1.1, y / 700, 3.3) * 0.6 + pn(x / 180, y / 180 + 2.2, 7.7) * 0.4 * fine;
    const g = 0.85 + 0.35 * q;
    out[0] = 34 * g; out[1] = 86 * g; out[2] = 44 * g;
  } else if (d < r * 2.3) {
    // radial root ridges with pools and streams between them
    const th = Math.atan2(y, x);
    const k = 26;
    const rr = Math.abs(pn(Math.cos(th) * k * 0.25 + 3.1, Math.sin(th) * k * 0.25, d / 3000));
    const fade = 1 - (d - r) / (1.3 * r);
    const ridge = Math.max(0, 1 - rr / 0.06) * fade;
    for (let c = 0; c < 3; c++) out[c] += ([92, 74, 56][c] - out[c]) * 0.55 * ridge;
    const pool = pn(x / 600 + 9.9, y / 600, 1.1);
    if (pool > 0.42) for (let c = 0; c < 3; c++) out[c] += ([52, 104, 146][c] - out[c]) * Math.min(1, (pool - 0.42) / 0.04) * fade;
  }
}
