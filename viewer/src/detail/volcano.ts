/**
 * Volcanoes at deep zoom (Stage 8 catalogue, manifest veg.powers.volcanoes).
 *
 * The baked relief (~5.9 km pixels) only holds a smeared bump where a cone stands.
 * Each volcano is redrawn here as an analytic edifice: a steep concave cone with a
 * summit crater (stratovolcano, lava dome), a collapsed caldera with a flat floor
 * and sometimes a lake, a broad low shield with a summit pit, or a small cinder
 * cone.  The heights feed both the terrain mesh and the shaded imagery; the
 * imagery adds bare ash slopes, dark lava flows, glowing vents and the drifting
 * steam-and-ash plumes of the active ones.
 */

type Noise3 = (x: number, y: number, z: number) => number;
let pn: Noise3 = () => 0;

export type Volcano = {
  c: [number, number, number];      // unit vector of the summit
  e: [number, number, number];      // east
  n: [number, number, number];      // north
  lat: number; lon: number;
  ground: number; summit: number;
  r: number;                        // profile radius (m)
  k: number;                        // profile exponent
  ca: number; sa: number;           // azimuth of the long axis
  elong: number;
  type: number;                     // 1 strato, 2 caldera, 3 shield, 4 cinder cone, 5 dome
  act: number;                      // 0 extinct, 1 dormant, 2 active
  cr: number; cd: number;           // crater radius (m) and depth (m)
  lake: boolean;
  reach: number;                    // radius of influence (m)
  plume: number;                    // plume length (m), 0 = none
  wx: number; wy: number;           // downwind direction in the (east, north) frame
  seed: number;
};

let all: Volcano[] = [];
let R = 7_645_000;

export function initVolcanoes(rows: number[][] | undefined, radiusM: number, perlin: Noise3) {
  pn = perlin; R = radiusM;
  all = [];
  if (!rows) return;
  for (const [lat, lon, ground, summit, rKm, k, elong, az, type, act, crKm, cd, lake] of rows) {
    const la = lat * Math.PI / 180, lo = lon * Math.PI / 180;
    const a = az * Math.PI / 180;
    const H = summit - ground;
    // prevailing wind at the summit: trade winds blow west, westerlies east, polar
    // easterlies west again; plumes bend a little poleward
    const al = Math.abs(lat);
    const toEast = al > 30 && al < 62 ? 1 : -1;
    const pole = (lat >= 0 ? 1 : -1) * 0.25;
    const wl = Math.hypot(1, pole);
    all.push({
      c: [Math.cos(la) * Math.cos(lo), Math.cos(la) * Math.sin(lo), Math.sin(la)],
      e: [-Math.sin(lo), Math.cos(lo), 0],
      n: [-Math.sin(la) * Math.cos(lo), -Math.sin(la) * Math.sin(lo), Math.cos(la)],
      lat, lon, ground, summit,
      r: rKm * 1000, k, ca: Math.cos(a), sa: Math.sin(a), elong: Math.max(1, elong), type, act,
      cr: crKm * 1000, cd, lake: !!lake,
      reach: rKm * 1000 * Math.max(1, elong) * (type === 3 ? 2.6 : type === 4 ? 5 : 2.3),
      plume: act === 2 && type !== 4 ? Math.min(30000, 6000 + 4.5 * H) : act === 2 ? 2500 : 0,
      wx: toEast / wl, wy: pole / wl,
      seed: (lat * 13.7 + lon * 7.3) % 97,
    });
  }
}

/** Volcanoes whose edifice or plume may touch a lon/lat box (degrees). */
export function volcanoesIn(lon0: number, lon1: number, lat0: number, lat1: number): Volcano[] {
  if (!all.length) return [];
  const out: Volcano[] = [];
  const la0 = Math.min(lat0, lat1), la1 = Math.max(lat0, lat1);
  for (const v of all) {
    const m = Math.max(v.reach, v.plume) * 1.1;
    const dLat = m / R * 180 / Math.PI;
    if (v.lat + dLat < la0 || v.lat - dLat > la1) continue;
    const dLon = dLat / Math.max(0.05, Math.cos(v.lat * Math.PI / 180));
    let d = v.lon - 0.5 * (lon0 + lon1);
    d = ((d + 540) % 360) - 180;
    if (Math.abs(d) > 0.5 * Math.abs(lon1 - lon0) + dLon) continue;
    out.push(v);
  }
  return out;
}

/** Local frame offsets (m): east and north of the summit for a point (m). */
function local(v: Volcano, px: number, py: number, pz: number): [number, number] {
  const qx = px - v.c[0] * R, qy = py - v.c[1] * R, qz = pz - v.c[2] * R;
  return [qx * v.e[0] + qy * v.e[1] + qz * v.e[2], qx * v.n[0] + qy * v.n[1] + qz * v.n[2]];
}

/** Normalised distance from the summit (1 = profile radius), elongated along the axis. */
function ndist(v: Volcano, x: number, y: number) {
  const al = (x * v.sa + y * v.ca) / v.elong, ac = x * v.ca - y * v.sa;
  return Math.hypot(al, ac);
}

/**
 * Height of the edifice at a point, or -Infinity outside it.
 */
export let lastExcess = 0;   // height of the winning edifice above its ground (m)
export let lastW = 0;        // 0..1 how much the edifice owns the point (fades out on the skirt)
export let lastGround = 0;   // base level of the winning edifice (m)
export let lastProf = 0;     // its profile 1 at the summit .. 0 far out
export function volcanoHeight(list: Volcano[], px: number, py: number, pz: number): number {
  let best = -Infinity;
  lastExcess = 0; lastW = 0; lastGround = 0; lastProf = 0;
  for (const v of list) {
    const [x, y] = local(v, px, py, pz);
    if (Math.abs(x) > v.reach || Math.abs(y) > v.reach) continue;
    const dm = ndist(v, x, y);
    const d = dm / v.r;
    if (d * v.r > v.reach) continue;
    const H = v.summit - v.ground;
    // irregular outline: the radius breathes with direction
    const th = Math.atan2(y, x);
    const wob = 1 + 0.08 * pn(Math.cos(th) * 1.7 + v.seed, Math.sin(th) * 1.7, v.seed * 0.3);
    const dd = d * wob;
    const prof = Math.exp(-Math.pow(dd, v.k));
    if (prof < 0.004) continue;
    let z = v.ground + H * prof;
    // radial gullies (barrancos), deeper on old cones
    if (dd > 0.08 && dd < 1.6 && v.type !== 4) {
      const f = 0.5 * v.r / 650;
      const g = 1 - Math.abs(pn(Math.cos(th) * f + v.seed, Math.sin(th) * f - v.seed, dd * 1.8));
      let env = Math.min(1, (dd - 0.08) / 0.2) * Math.max(0, 1 - dd / 1.6);
      // none at the crater or caldera rim: the cut-in floor has no gullies, so gullies
      // reaching the rim left a saw-tooth step all round it
      if (v.cr > 0) env *= Math.min(1, Math.max(0, (dm / v.cr - 1) / 0.25));
      z -= H * (v.act === 0 ? 0.05 : 0.022) * Math.pow(g, 4) * env;
    }
    // summit crater or caldera, cut into the cone (continuous at the rim)
    const rr = dm / Math.max(v.cr, 1);
    if (rr < 1 && v.cr > 0) {
      const rim = v.ground + H * Math.exp(-Math.pow(v.cr / v.r * wob, v.k));
      if (v.type === 2) {
        // caldera: steep inner wall, flat floor
        const t = Math.min(1, (1 - rr) / 0.22);
        z = rim - v.cd * t * t * (3 - 2 * t);
      } else {
        z = rim - v.cd * (1 - rr * rr);
      }
    }
    // the blend fades to nothing before the reach cut-off (a step there drew as a ring)
    if (z > best) { best = z; lastGround = v.ground; lastProf = prof; lastExcess = Math.max(0, z - v.ground); lastW = Math.max(0, Math.min(1, (prof - 0.004) / 0.03, (v.reach - dm) / (0.15 * v.reach))); }
  }
  return best;
}

export type VolcSurface = { ash: number; flow: number; cinder: number; glow: number; lake: boolean };

/**
 * Surface of the edifice at a point: bare ash/pumice on the upper slopes of
 * young cones, dark tongues of lava running down the flanks, red-black cinders on
 * scoria cones, a glowing vent in the active craters, crater lakes in calderas.
 */
export function volcanoSurface(list: Volcano[], px: number, py: number, pz: number, pxM: number, o: VolcSurface) {
  o.ash = 0; o.flow = 0; o.cinder = 0; o.glow = 0; o.lake = false;
  for (const v of list) {
    const [x, y] = local(v, px, py, pz);
    const rch = v.reach;
    if (Math.abs(x) > rch || Math.abs(y) > rch) continue;
    const dm = ndist(v, x, y);
    const d = dm / v.r;
    const young = v.act === 2 ? 1 : v.act === 1 ? 0.6 : 0.12;
    if (v.lake && dm < v.cr) {
      const th = Math.atan2(y, x);
      const w = 0.8 + 0.07 * pn(Math.cos(th) * 2.2 + v.seed, Math.sin(th) * 2.2, 1.3)
        + 0.04 * pn(x / 900 + v.seed, y / 900, 5.1) + 0.015 * pn(x / 220, y / 220 + v.seed, 2.2);
      if (dm < v.cr * w) { o.lake = true; continue; }
    }
    if (v.type === 4) {
      if (d < 1.15) o.cinder = Math.max(o.cinder, (v.act ? 0.95 : 0.6) * Math.min(1, (1.15 - d) / 0.25));
    } else if (v.type !== 3) {
      // upper cone above the vegetation: loose ash and pumice
      const a = young * Math.min(1, Math.max(0, (0.75 - d) / 0.35));
      if (a > o.ash) o.ash = a;
    }
    // lava flows: radial tongues of dark rock, longer on shields and active cones
    const th = Math.atan2(y, x);
    if (v.type === 4) {
      // a scoria cone breached on one side, its flow spreading out downhill
      const phi = v.seed * 2.3;
      const ux = Math.cos(phi), uy = Math.sin(phi);
      const sa = (x * ux + y * uy) / v.r, ta = (-x * uy + y * ux) / v.r;
      if (sa > 0.2 && sa < 4.5) {
        const w = 0.25 + 0.18 * sa + 0.15 * pn(sa * 1.5 + v.seed, ta, 0.7) + 0.12 * pn(x / 120, y / 120, v.seed + 0.5);
        const f = Math.min(1, Math.max(0, (w - Math.abs(ta + 0.25 * pn(sa * 0.8, v.seed, 2.1))) / 0.08))
          * Math.min(1, (4.5 - sa) / 0.6) * (v.act ? 1 : 0.75);
        if (f > o.flow) o.flow = f;
      }
    } else if (v.act > 0 || v.type === 3) {
      // a handful of tongues from the summit, wandering and widening to lobate toes
      const nf = 3 + Math.floor(((v.seed * 7.31) % 1 + 1) % 1 * 5);
      const age = v.act === 2 ? 1 : v.type === 3 ? 0.8 : 0.45;
      for (let q = 0; q < nf; q++) {
        const h1 = Math.sin(v.seed * 12.9898 + q * 78.233) * 43758.5453;
        const r1 = h1 - Math.floor(h1);
        const h2 = Math.sin(v.seed * 4.1414 + q * 19.19) * 24634.6345;
        const r2 = h2 - Math.floor(h2);
        const sp0 = ((v.seed * 3.917) % 1 + 1) % 1;
        const spread = 2.2 + 4.0 * sp0;                       // flows favour one side of the cone
        const phi = v.seed * 1.3 + ((q + 0.7 * r1) / nf - 0.5) * spread;
        const len = (v.type === 3 ? 1.1 : 0.7) + (v.type === 3 ? 0.9 : 0.75) * r2;
        if (d > len || d < Math.max(0.06, 1.05 * v.cr / v.r)) continue;
        const wig = 0.3 * pn(d * 1.8 + q * 3.1, v.seed, q) + 0.04 * pn(d * 7 + q, v.seed + 2.2, q * 1.7);
        let da = th - phi - wig;
        da = Math.atan2(Math.sin(da), Math.cos(da));
        const toe = Math.max(0, (d - 0.75 * len) / (0.25 * len));
        const half = (0.05 + 0.07 * d / len + 0.1 * toe * toe) * (0.6 + 0.4 * r1) / Math.max(d, 0.25);
        const edge = 1 - Math.abs(da) / (half * (1 + 0.35 * pn(x / 260 + q, y / 260, v.seed)));
        if (edge <= 0) continue;
        const f = Math.min(1, edge / 0.15) * Math.min(1, (len - d) / (0.04 * len)) * age;
        if (f > o.flow) o.flow = f;
      }
    }
    if (v.act === 2 && v.type !== 3 && dm < v.cr * 0.45 && v.cr > 2 * pxM) {
      const g = pn(x / 60 + v.seed, y / 60, v.seed);
      o.glow = Math.max(o.glow, Math.min(1, (1 - dm / (v.cr * 0.45)) * 1.6) * (0.55 + 0.45 * g));
    }
    if (v.act === 2 && v.type === 3 && dm < v.cr * 0.5) o.glow = Math.max(o.glow, 0.7 * (1 - dm / (v.cr * 0.5)));
  }
}

/** Opacity of drifting plumes over a point (0..1). */
export function volcanoPlume(list: Volcano[], px: number, py: number, pz: number, pxM: number): number {
  let a = 0;
  for (const v of list) {
    if (!v.plume) continue;
    const [x, y] = local(v, px, py, pz);
    const s = x * v.wx + y * v.wy, t = -x * v.wy + y * v.wx;
    if (s < -v.cr - 1500 || s > v.plume * 1.3) continue;
    const w = 500 + v.cr * 0.4 + 0.2 * Math.max(0, s);
    if (Math.abs(t) > 3 * w) continue;
    const along = s < 0 ? Math.exp(-(s * s) / (2 * Math.pow(v.cr * 0.5 + 500, 2))) : Math.exp(-s / v.plume);
    const nz = 0.55 + 0.45 * pn(x / 2600 + v.seed, y / 2600, s / 5000) + 0.25 * pn(x / 700, y / 700 + v.seed, 3.3);
    const k = 0.8 * along * Math.exp(-(t * t) / (w * w)) * Math.max(0, nz);
    if (k > a) a = k;
  }
  void pxM;
  return Math.min(0.85, a);
}
