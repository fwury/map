/**
 * Stage 7 vegetation for the deep-zoom renderer ("satellite v1" look).
 *
 * compose() and coverColours() mirror pipeline/worldgen/export/veg.py line by line,
 * so the mean colour here equals the baked z0-4 imagery.  On top, vegPixel() turns
 * the cover fractions into patches (groves, clearings, scrub, bare ground) using
 * world-space noise whose finest octaves appear only as pixels shrink, and adds
 * texture: tree crowns, grass mottling, rock and soil streaks.  Without zooming in
 * the patches average out to the baked colour.
 */

export type Noise3 = (x: number, y: number, z: number) => number;
let pn: Noise3 = () => 0;
export function initVeg(perlin: Noise3) { pn = perlin; }

const sm = (x: number, a: number, b: number) => {
  let t = (x - a) / (b - a);
  t = t < 0 ? 0 : t > 1 ? 1 : t;
  return t * t * (3 - 2 * t);
};
const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);

export function needleShare(tw: number, tc: number) {
  const cool = sm(tw, 19.0, 12.5);
  const cont = sm(tc, -4.0, -16.0) * sm(tw, 25.0, 18.0);
  return Math.max(cool, cont) * sm(tc, 11.0, 3.0);
}

export type Cover = { tree: number; shrub: number; herb: number; bare: number; ft: number; fv: number };
export function compose(W: number, B: number, G: number, tw: number, tc: number, o: Cover) {
  const ft = sm(tw, 7.5, 11.5), fv = sm(tw, 0.5, 5.0);
  const veg = (1 - B) * fv;
  const tree = W * ft * veg;
  const krum = W * clamp01(sm(tw, 5.0, 8.5) - ft) * veg * 0.8;
  const open = Math.max(veg - tree, 0);
  const sd = 0.12 + 0.55 * (1 - G) * (1 - 0.6 * W);
  const shrub = Math.min(open, krum + Math.max(open - krum, 0) * sd);
  o.tree = tree; o.shrub = shrub; o.herb = open - shrub; o.bare = 1 - veg; o.ft = ft; o.fv = fv;
}

const C_DEC = [78, 112, 54], C_TROP = [44, 88, 42], C_DRYW = [104, 108, 62], C_NEEDLE = [46, 74, 54];
const C_DECK = [30, 86, 46];
const S_HUM = [92, 114, 66], S_DRY = [132, 126, 90];
const H_LUSH = [124, 154, 80], H_DRY = [204, 186, 132], H_TUN = [150, 150, 112], H_PAR = [182, 164, 104];
export const ROCK = [152, 148, 142];
export const SNOW = [246, 248, 250];

// plant lineages with other light-harvesting pigments (Stage 7 special 3..6):
// canopy, shrub, herb colours and how strongly the herb layer takes the pigment
const LINEAGE: Record<number, [number[], number[], number[], number]> = {
  3: [[74, 26, 34], [104, 44, 48], [128, 92, 80], 0.45],      // duskleaf: red-black
  4: [[72, 46, 104], [98, 74, 124], [128, 106, 148], 0.6],    // violetleaf
  5: [[166, 136, 46], [172, 148, 70], [196, 172, 92], 0.6],   // goldleaf
  6: [[128, 62, 34], [148, 88, 56], [160, 112, 82], 0.5],     // rustleaf
  // Stage 8 magical places (keep in sync with export/veg.py LINEAGE)
  20: [[22, 96, 52], [40, 110, 60], [70, 150, 70], 0.5],       // giant-growth basin
  21: [[52, 64, 40], [80, 70, 46], [110, 92, 60], 0.6],        // unrotting forest
  23: [[110, 130, 110], [150, 160, 140], [176, 190, 170], 0.8],  // witness meadow
  25: [[110, 160, 40], [140, 170, 50], [170, 196, 60], 0.7],   // hurried valley
  27: [[60, 104, 100], [120, 70, 112], [120, 130, 90], 0.6],   // mixing fen
  28: [[120, 124, 96], [150, 146, 120], [196, 190, 164], 0.6],  // fade country
  29: [[150, 156, 130], [170, 170, 150], [200, 200, 180], 0.7],  // mana sink
  30: [[92, 98, 74], [120, 116, 96], [160, 160, 120], 0.4],    // hollowed upland
  31: [[150, 96, 44], [150, 110, 60], [150, 150, 80], 0.3],    // battery wood
  33: [[70, 20, 30], [96, 52, 56], [176, 162, 158], 0.7],      // night-pool
  34: [[24, 22, 26], [38, 34, 38], [54, 48, 50], 0.85],        // blackleaf scorch
  35: [[60, 110, 70], [150, 70, 120], [196, 100, 150], 0.7],   // mana-tide flats
  36: [[30, 80, 56], [40, 90, 60], [90, 120, 80], 0.3],        // drowned tide-forest
  41: [[34, 70, 74], [50, 80, 80], [80, 110, 90], 0.3],        // turning wood
  42: [[110, 120, 50], [130, 140, 60], [150, 160, 70], 0.6],   // fever marsh
  44: [[196, 96, 34], [180, 110, 50], [190, 150, 70], 0.4],    // halted season (autumn)
  46: [[60, 110, 60], [90, 130, 70], [110, 170, 80], 0.7],     // sky-meadow isles
  48: [[90, 170, 70], [130, 190, 80], [170, 220, 90], 0.8],    // bright spring
};
const DUSK: Record<number, number> = { 33: 0.55 };
const ALWAYS_SNOW = 45;
export type Cols = { c: number[]; s: number[]; h: number[]; b: number[] };
export const newCols = (): Cols => ({ c: [0, 0, 0], s: [0, 0, 0], h: [0, 0, 0], b: [0, 0, 0] });

export function coverColours(G: number, tw: number, tc: number, soil: number[], special: number, fr: Cover, o: Cols) {
  const trop = sm(tc, 10.0, 18.0), N = needleShare(tw, tc);
  const tun = sm(tw, 13.0, 6.0);
  const dw = (1 - G) * 0.65;
  const cb = clamp01(fr.bare > 1e-3 ? (1 - fr.fv) / fr.bare : 0);
  for (let k = 0; k < 3; k++) {
    let c = C_DEC[k] + (C_TROP[k] - C_DEC[k]) * trop;
    c += (C_DRYW[k] - c) * dw;
    c += (C_NEEDLE[k] - c) * N;
    o.c[k] = special === 1 ? C_DECK[k] : c;
    let s = S_HUM[k] + (S_DRY[k] - S_HUM[k]) * (1 - G);
    let h = H_DRY[k] + (H_LUSH[k] - H_DRY[k]) * G;
    const ht = H_TUN[k] + (H_PAR[k] - H_TUN[k]) * trop;
    h += (ht - h) * tun * 0.85;
    s += (H_TUN[k] * 0.85 - s) * tun * 0.5;
    o.s[k] = s; o.h[k] = h;
    const rk = special === 11 ? 52 : ROCK[k];                  // black basalt
    o.b[k] = soil[k] + (rk - soil[k]) * cb;
  }
  const L = LINEAGE[special];
  if (L) for (let k = 0; k < 3; k++) {
    o.c[k] = L[0][k] * (0.85 + 0.15 * G);
    o.s[k] = L[1][k];
    o.h[k] += (L[2][k] - o.h[k]) * L[3];
  }
  if (special === 13) for (let k = 0; k < 3; k++) o.b[k] += ([176, 176, 168][k] - o.b[k]) * 0.35;  // fog-desert lichen
}

/** smooth uniform-ish value 0..1 from a noise sum of standard deviation sd */
/** soft threshold mask whose mean over a uniform u is ~share (0 stays 0, 1 stays 1) */
const thr = (share: number, u: number, w: number) => clamp01((share * (1 + w) - w / 2 - u) / w + 0.5);
const unif = (v: number, sd: number) => {
  const x = v / sd;
  return 0.5 + 0.5 * Math.tanh(0.7978845608 * (x + 0.044715 * x * x * x));
};

/** fBm in world metres, octaves from wl0 down to ~minWl (last one faded in) */
function fbm(px: number, py: number, pz: number, wl0: number, minWl: number, seed: number, maxOct = 7) {
  let s = 0, a = 1, wl = wl0, var_ = 0;
  for (let o = 0; o < maxOct; o++) {
    if (wl < minWl * 0.5) break;
    const f = wl < minWl ? (wl - minWl * 0.5) / (minWl * 0.5) : 1;
    const v = pn(px / wl + seed + o * 13.7, py / wl - seed * 0.37 + o * 5.1, pz / wl + o * 7.3);
    s += v * a * f; var_ += a * a * f * f;
    a *= 0.55; wl *= 0.45;
  }
  return { v: s, sd: 0.27 * Math.sqrt(Math.max(var_, 1e-6)) };
}

export type VegIn = {
  W: number; B: number; G: number; tw: number; tc: number; soil: number[]; special: number;
  px: number; py: number; pz: number; pxM: number;
  slope: number;      // true slope (m/m) of the refined surface
  shadeN: number;     // -1 sun-facing (equatorward) .. +1 shaded (poleward) slope, scaled by steepness
  valley: number;     // >0 in hollows / valley floors, <0 on crests (m below the smooth surface / 50, clipped)
};

const fr: Cover = { tree: 0, shrub: 0, herb: 0, bare: 0, ft: 0, fv: 0 };
const cols = newCols();

/** Ground colour of one pixel (before relief shading). */
export function vegPixel(v: VegIn, out: number[]) {
  const { px, py, pz, pxM } = v;
  compose(v.W, v.B, v.G, v.tw, v.tc, fr);
  coverColours(v.G, v.tw, v.tc, v.soil, v.special, fr, cols);
  // patches appear as the view zooms in (they average to the baked colour)
  const det = sm(pxM, 2400, 250);
  const fine = sm(pxM, 90, 12);           // crowns, tufts
  let tree = fr.tree, shrub = fr.shrub, bare = fr.bare;
  // cliffs and steep crags hold no trees and little soil
  const rock = sm(v.slope, 0.75, 1.35) * sm(v.tw, -4, 4);
  if (det > 0) {
    const minWl = Math.max(5 * pxM, 8);         // no patch smaller than ~5 px: texture, not dither
    // trees: groves, clearings, gallery strips; in dry and cold margins they keep to
    // shaded slopes and hollows
    const margin = 4 * tree * (1 - tree);
    const bias = margin * (0.35 * v.shadeN + 0.3 * v.valley) * (1 - 0.6 * v.W);
    const nt = fbm(px, py, pz, 5200, minWl, 11.3);
    const ut = unif(nt.v, nt.sd);
    // humid country: sharp forest edges and clearings; dry country: woodland density
    // fading in and out (savanna, forest-steppe), never camouflage blobs
    const coarse = 0.4 * sm(pxM, 40, 1500);
    const wsoftT = 0.07 + 0.55 * Math.pow(1 - v.W, 1.5) + coarse;
    const wsoft = 0.28 + coarse;
    const tb = clamp01(tree + bias);
    const mt = thr(tb, ut, wsoftT);
    // patchiness: forest mosaics in humid country, density gradients in dry
    const pT = 0.15 + 0.85 * v.W * v.W;
    tree += (tb + (mt - tb) * pT - tree) * det;
    // shrubs and bare ground among the open land
    const ns = fbm(px, py, pz, 2600, minWl, 57.9, 6);
    const us = unif(ns.v, ns.sd);
    const shareS = fr.shrub / Math.max(1 - fr.tree, 1e-3);
    const ms = shareS + (thr(shareS, us, wsoft) - shareS) * 0.3;
    const nb = fbm(px, py, pz, 1900, minWl, 91.1, 6);
    const ub = unif(nb.v, nb.sd);
    const shareB = fr.bare / Math.max(1 - fr.tree - fr.shrub, 1e-3);
    const sb = clamp01(shareB - 0.25 * v.valley * (1 - v.W) * Math.min(1, 4 * shareB));
    const mb = sb + (thr(sb, ub, wsoft) - sb) * 0.35;
    const rest = 1 - tree;
    const sh2 = rest * ms, br2 = (rest - sh2) * mb;
    shrub += (sh2 - shrub) * det;
    bare += (br2 - bare) * det;
  }
  // individual crowns in open woodland once they are a few pixels wide
  const crownV = sm(pxM, 20, 5) * (1 - sm(tree, 0.7, 0.95));
  if (crownV > 0 && tree > 0.01) {
    const cd = pn(px / 7 + 4.4, py / 7 - 1.1, pz / 7 + 2.9) * 0.75 + pn(px / 3 - 7.7, py / 3, pz / 3 + 1.3) * 0.25;
    const th0 = 0.42 - 0.84 * tree;
    const crown = sm(cd, th0, th0 + 0.1);
    tree += (crown - tree) * crownV;
  }
  tree *= 1 - rock; shrub *= 1 - 0.7 * rock;
  bare = Math.min(1, bare + (1 - bare) * rock * 0.85);
  const herb = Math.max(0, 1 - tree - shrub - bare);
  // texture
  let tT = 1, tS = 1, tH = 1, tB = 1;
  if (det > 0) {
    // broad tonal drift: soils, stand age, moisture
    const m1 = pn(px / 9000 + 3.3, py / 9000 - 1.7, pz / 9000 + 8.1) * 0.6 + pn(px / 2600 - 4.4, py / 2600, pz / 2600 + 2.2) * 0.4;
    const drift = 1 + 0.12 * m1 * det;
    tT = drift; tS = drift; tH = 1 + 0.16 * m1 * det; tB = 1 + 0.14 * m1 * det;
    if (fine > 0) {
      // crowns: bright tops, dark gaps; conifers spikier and darker
      const cw = 30 - 10 * needleShare(v.tw, v.tc);
      const c1 = pn(px / cw + 1.1, py / cw + 7.3, pz / cw - 2.2);
      const c2 = pn(px / (cw * 0.45) - 3.1, py / (cw * 0.45), pz / (cw * 0.45) + 5.5);
      const crown = c1 * 0.7 + c2 * 0.3;
      tT *= 1 + fine * 0.42 * crown;
      const g1 = pn(px / 45 + 9.9, py / 45, pz / 45 - 4.4) * 0.6 + pn(px / 14, py / 14 + 2.2, pz / 14) * 0.4;
      tH *= 1 + fine * 0.18 * g1;
      tS *= 1 + fine * 0.3 * c1;
      tB *= 1 + fine * 0.14 * g1;
    }
    // bare ground: mid-scale mottling, and darker varnished rock on slopes
    const b1 = pn(px / 650 + 1.7, py / 650 - 8.2, pz / 650) * 0.6 + pn(px / 240, py / 240 + 6.6, pz / 240 - 3.1) * 0.4;
    tB *= (1 + 0.1 * b1 * det) * (1 - 0.22 * sm(v.slope, 0.08, 0.45) * det);
  }
  if (v.special === 1 && det > 0) {
    // canopy deck: one continuous, unbroken layer with giant emergent crowns standing out of it
    const e1 = pn(px / 160 + 8.8, py / 160 - 6.6, pz / 160 + 3.3);
    const emer = sm(e1, 0.32, 0.5) * det;
    tT *= 1 + 0.22 * emer;
  }
  if (v.special === 9 && det > 0) {
    // stone forest: crowded grey limestone pinnacles, green in the gaps
    const pv = sm(pxM, 40, 6);                 // pinnacles resolve only up close
    const p1 = pn(px / 140 + 2.2, py / 140 - 4.1, pz / 140 + 7.7) * 0.7 + pn(px / 50, py / 50 + 3.3, pz / 50) * 0.3 * pv;
    const pin = 0.55 + (sm(p1, -0.05, 0.12) - 0.55) * pv;
    bare += (1 - bare) * pin * 0.85; tree *= 1 - pin * 0.85; shrub *= 1 - pin * 0.85;
    for (let k = 0; k < 3; k++) cols.b[k] = [176, 174, 170][k] * (1 + 0.25 * p1);
  }
  if (v.special === 14 && det > 0) {
    // singing stone: wind-carved fins and tubes, streaked along the wind
    const f1 = Math.abs(pn(px / 900 + 1.1, py / 90 - 2.3, pz / 400 + 5.5));
    tB *= 1 - 0.3 * sm(f1, 0.0, 0.12) * det + 0.15 * det;
  }
  if (v.special === 34 && det > 0) {
    // blackleaf scorch: a mosaic of burns of different ages: fresh ash, rust-brown
    // char, and black regrowth
    const q = pn(px / 2200 - 3.1, py / 2200 + 0.4, pz / 2200 + 6.6) * 0.65 + pn(px / 600 + 2.2, py / 600, pz / 600 - 1.4) * 0.35;
    const ash = sm(q, 0.18, 0.3) * det;
    const rust = sm(q, -0.35, -0.22) * det;
    bare += (1 - bare) * ash * 0.7; tree *= 1 - ash * 0.8; shrub *= 1 - ash * 0.6;
    for (let k = 0; k < 3; k++) {
      cols.b[k] += ([150, 146, 142][k] - cols.b[k]) * ash;
      cols.h[k] += ([96, 52, 36][k] - cols.h[k]) * rust * 0.8;
    }
  }
  if (v.special === 27 && det > 0) {
    // mixing fen: patches of teal, magenta and ochre growth side by side
    const q = pn(px / 1400 + 5.5, py / 1400 - 2.2, pz / 1400 + 0.7) * 0.7 + pn(px / 400, py / 400 + 1.9, pz / 400) * 0.3 * fine;
    const P3 = q < -0.08 ? [40, 120, 120] : q < 0.1 ? [150, 60, 120] : [170, 130, 50];
    for (let k = 0; k < 3; k++) { cols.c[k] += (P3[k] - cols.c[k]) * 0.6 * det; cols.h[k] += (P3[k] - cols.h[k]) * 0.55 * det; cols.s[k] += (P3[k] - cols.s[k]) * 0.5 * det; }
  }
  for (let k = 0; k < 3; k++)
    out[k] = tree * cols.c[k] * tT + shrub * cols.s[k] * tS + herb * cols.h[k] * tH + bare * cols.b[k] * tB;
  if (v.special === 48) for (let k = 0; k < 3; k++) out[k] += ([236, 250, 196][k] - out[k]) * 0.18;   // bright spring shimmer
  if (v.special === 46 && det > 0) skyIsles(px, py, pz, pxM, out);
  const dk = DUSK[v.special];
  if (dk) for (let k = 0; k < 3; k++) out[k] *= dk;
  // permanent snow above the (lapse-corrected) snow line; steep faces shed it
  const sj = det > 0 ? 1.6 * pn(px / 700 + 2.5, py / 700, pz / 700 - 9.1) * det : 0;
  let snow = sm(v.tw + sj, 2.0, -2.0) * (1 - 0.65 * sm(v.slope, 0.9, 1.6));
  if (v.special === ALWAYS_SNOW) snow = Math.max(snow, 0.85 + 0.1 * sm(sj, -0.5, 0.5));
  for (let k = 0; k < 3; k++) out[k] += (SNOW[k] - out[k]) * snow;
}

/** Ocean colour: depth ramp, turquoise in warm clear shallows. */
const SEA: [number, number, number, number][] = [
  [-11000, 15, 40, 82], [-6000, 19, 50, 96], [-2500, 24, 62, 110], [-600, 28, 74, 122],
  [-120, 36, 90, 136], [-20, 46, 106, 146], [0, 50, 112, 150],
];
const TURQ = [64, 182, 196];
export function seaColour(e: number, temp: number, special: number, out: number[]) {
  const st = SEA;
  if (e <= st[0][0]) { out[0] = st[0][1]; out[1] = st[0][2]; out[2] = st[0][3]; }
  else {
    let k = 1;
    while (k < st.length - 1 && e > st[k][0]) k++;
    const t = clamp01((e - st[k - 1][0]) / (st[k][0] - st[k - 1][0]));
    for (let c = 0; c < 3; c++) out[c] = st[k - 1][c + 1] + t * (st[k][c + 1] - st[k - 1][c + 1]);
  }
  let kt = 0.85 * clamp01((temp - 20) / 7) * Math.exp(Math.min(e, 0) / 22);
  if (special === 2) kt = Math.max(kt, 0.75 * Math.exp(Math.min(e, 0) / 160));
  for (let c = 0; c < 3; c++) out[c] += (TURQ[c] - out[c]) * kt;
}

/** Sky-meadow isles: floating islands of rock and meadow over the basin, each
 *  casting a shadow to the south-east. */
function skyIsles(px: number, py: number, pz: number, pxM: number, out: number[]) {
  const det = sm(pxM, 900, 60);
  const isl = (x: number, y: number, z: number) => {
    const n = pn(x / 1300 + 2.7, y / 1300 - 8.1, z / 1300 + 4.4) * 0.75 + pn(x / 380 - 1.1, y / 380, z / 380 + 6.6) * 0.25;
    return sm(n, 0.3, 0.36);
  };
  const off = 700;    // shadow offset (m), sun from the NW
  const sh = isl(px - off * 0.7, py + off * 0.7, pz) * 0.55 * det;
  for (let k = 0; k < 3; k++) out[k] *= 1 - sh;
  const top = isl(px, py, pz) * det;
  const g = 1 + 0.2 * pn(px / 60, py / 60, pz / 60 + 3.3) * sm(pxM, 40, 8);
  for (let k = 0; k < 3; k++) out[k] += ([96 * g, 158 * g, 84 * g][k] - out[k]) * top;
}

/** Mega-tidal flats: wet sand and mud cut by branching channels. */
export function tidalFlat(px: number, py: number, pz: number, e: number, pxM: number, out: number[]) {
  const det = sm(pxM, 2500, 150);
  const ch = Math.abs(pn(px / 2200 + 1.7, py / 2200 - 4.1, pz / 2200)) + 0.5 * Math.abs(pn(px / 700, py / 700 + 2.2, pz / 700));
  const water = sm(ch, 0.12, 0.03) * det + sm(e, -15, -40);
  const mud = [150, 140, 118];
  const t = 1 + 0.08 * pn(px / 300, py / 300, pz / 300 + 5.5) * det;
  for (let k = 0; k < 3; k++) out[k] = mud[k] * t + (out[k] - mud[k] * t) * clamp01(water);
}

/** Heaped Sea: standing hills of water, shaded like terrain. */
export function heapedSea(px: number, py: number, pz: number, pxM: number, out: number[]) {
  const det = sm(pxM, 3000, 200);
  const h = pn(px / 4000 + 9.1, py / 4000, pz / 4000 - 3.3);
  const hx = pn((px + 400) / 4000 + 9.1, py / 4000, pz / 4000 - 3.3) - h;
  const s = (0.18 * h - 1.2 * hx) * det;
  for (let k = 0; k < 3; k++) out[k] *= 1 + s;
}

/** The Standing Storm's clouds (keep in sync with export/tiles.py storm_cloud). */
export type Storm = { cx: number[]; e: number[]; n: number[]; r: number; eye: number; sgn: number };
export function stormCloud(st: Storm, px: number, py: number, pz: number, R: number, pxM: number): number {
  const dx = px / R - st.cx[0], dy = py / R - st.cx[1], dz = pz / R - st.cx[2];
  const x = (dx * st.e[0] + dy * st.e[1] + dz * st.e[2]) * R / 1000;
  const y = (dx * st.n[0] + dy * st.n[1] + dz * st.n[2]) * R / 1000;
  const r = Math.hypot(x, y);
  if (r > st.r * 1.02) return 0;
  const nv = 1.5 * (pn(px / 30000 + 1.3, py / 30000, pz / 30000 - 2.1) * 0.7 + pn(px / 9000, py / 9000 + 4.4, pz / 9000) * 0.3);
  const th = Math.atan2(y, x), eye = st.eye, Rs = st.r;
  const arm = 0.5 + 0.5 * Math.cos(2 * (st.sgn * th + 2.4 * Math.log(Math.max(r, 1) / eye)) + 1.5 * nv);
  const bands = Math.pow(arm, 1.6) * (1 - clamp01((r - 0.55 * Rs) / (0.45 * Rs)));
  const wall = Math.exp(-(((r - 1.6 * eye) / (1.4 * eye)) ** 2));
  const core = clamp01((3.5 * eye - r) / (2 * eye));
  const c = Math.max(bands, wall, 0.9 * core) * clamp01((r - 0.8 * eye) / (0.5 * eye));
  // from close in, the cloud deck is above the viewer: thin it out
  return Math.min(0.95, Math.max(0, c * (0.85 + 0.25 * nv))) * sm(pxM, 15, 150);
}

/** Kelp forests: dark olive-brown canopies floating in cold, clear inshore water. */
export function kelp(px: number, py: number, pz: number, e: number, pxM: number, out: number[]) {
  const det = sm(pxM, 1500, 120);
  const n = pn(px / 700 + 3.1, py / 700, pz / 700 - 1.7) * 0.6 + pn(px / 160, py / 160 + 8.8, pz / 160) * 0.4;
  const a = (0.25 + 0.55 * sm(n, -0.05, 0.2) * det) * sm(e, -80, -8);
  for (let k = 0; k < 3; k++) out[k] += ([48, 58, 34][k] - out[k]) * a;
}

/** Lily sea: pads from shore to shore, with flowering drifts. */
export function lilies(px: number, py: number, pz: number, pxM: number, out: number[]) {
  const det = sm(pxM, 1500, 60);
  const n = pn(px / 30 + 4.4, py / 30, pz / 30 + 1.1);
  const pad = 0.7 + 0.25 * sm(n, -0.2, 0.25) * sm(pxM, 40, 8);
  const bloom = sm(pn(px / 400 - 2.2, py / 400 + 6.1, pz / 400), 0.25, 0.45) * det;
  const c = [74 + 160 * bloom * 0.6, 120 + 40 * bloom * 0.2, 62 + 150 * bloom * 0.6];
  for (let k = 0; k < 3; k++) out[k] += (c[k] - out[k]) * pad;
}

/** Ice-blade fields: ranks of leaning sun-cut blades, blue in their shadows. */
export function iceBlades(px: number, py: number, pz: number, pxM: number, out: number[]) {
  const det = sm(pxM, 600, 30);
  const s = Math.abs(pn(px / 25 + 1.3, py / 260, pz / 25 - 0.7));
  const sh = sm(s, 0.0, 0.15);
  for (let k = 0; k < 3; k++) out[k] += ([168, 198, 226][k] - out[k]) * (1 - sh) * 0.6 * det;
}

/**
 * Coral towers: in the coral-tower archipelagos, pillar islets of living reef rock
 * rise from the lagoon, each ringed by a pale reef flat; their tops are green.
 * Returns 0 (open lagoon) or writes a colour and returns 1.
 */
function hashC(a: number, b: number, s: number) {
  let h = (Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) + Math.imul(s | 0, 2147483647)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
export function coralTower(px: number, py: number, pz: number, pxM: number, out: number[]): number {
  if (pxM > 140) return 0;
  // a plane grid on the sphere: use two of the 3D coordinates, picked by the dominant axis
  const ax = Math.abs(px), ay = Math.abs(py), az = Math.abs(pz);
  const [u, v] = az >= ax && az >= ay ? [px, py] : ax >= ay ? [py, pz] : [px, pz];
  const G = 1400;
  const gi = Math.floor(u / G), gj = Math.floor(v / G);
  let best = 0;
  for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
    const ci = gi + a, cj = gj + b;
    if (hashC(ci, cj, 7) > 0.45) continue;
    const cx = (ci + 0.2 + 0.6 * hashC(ci, cj, 8)) * G, cy = (cj + 0.2 + 0.6 * hashC(ci, cj, 9)) * G;
    const r = 70 + 330 * Math.pow(hashC(ci, cj, 10), 2.2);
    const dx = u - cx, dy = v - cy;
    const ang = Math.atan2(dy, dx);
    const rr = r * (1 + 0.18 * Math.sin(3 * ang + 6.28 * hashC(ci, cj, 11)) + 0.1 * Math.sin(5 * ang + 6.28 * hashC(ci, cj, 12)));
    const d = Math.hypot(dx, dy) / rr;
    const aa = pxM / rr;
    if (d > 1.9 + aa) continue;
    // 0: lagoon, reef flat ring, pale cliff rim lit from the NW, green crown
    const reefA = clamp01((1.9 - d) / Math.max(aa, 0.05)) * 0.55;
    const rim = clamp01((1.0 - d) / Math.max(aa, 0.02));
    const top = clamp01((0.8 - d) / Math.max(aa, 0.02));
    const lit = 0.75 + 0.35 * (-(dx - dy) / (Math.hypot(dx, dy) + 1e-6)) * 0.7;
    const c = [out[0], out[1], out[2]];
    for (let k = 0; k < 3; k++) c[k] += ([150, 220, 214][k] - c[k]) * reefA;
    for (let k = 0; k < 3; k++) c[k] += ([226 * lit, 212 * lit, 194 * lit][k] - c[k]) * rim;
    const g = 1 + 0.25 * pn(u / 30, v / 30, 3.3);
    for (let k = 0; k < 3; k++) c[k] += ([62 * g, 112 * g, 56 * g][k] - c[k]) * top;
    if (rim + reefA > best) { best = rim + reefA; out[0] = c[0]; out[1] = c[1]; out[2] = c[2]; }
  }
  return best > 0 ? 1 : 0;
}
