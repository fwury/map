// Map labels in the manner of Apple Maps: place names drawn on a canvas over the
// globe, bent along mountain ranges, rivers and long lakes, spread out with wide
// letter-spacing across big regions, shown only when they fit at the current
// zoom, and decluttered by importance. Points of interest get a round icon.
import { Cartesian2, Cartesian3, Cartographic, SceneTransforms, type Viewer } from "cesium";
import type { GFeature } from "./data";
import { TEMPLATES } from "./templates";

interface Style {
  color: string;
  italic?: boolean;
  weight: number;
  upper?: boolean;
  track: number;       // letter-spacing in em
  size: [number, number];   // px at rank 0 .. 1
  spread?: boolean;    // spread the letters along the feature
  halo?: string;
}

const BLUE = "#8fc3f2", BLUE2 = "#a6d2f7";
export const STYLES: Record<string, Style> = {
  ocean: { color: BLUE, italic: true, weight: 500, track: 0.32, size: [15, 19], spread: true },
  sea: { color: BLUE, italic: true, weight: 500, track: 0.18, size: [11, 15] },
  gulf: { color: BLUE, italic: true, weight: 500, track: 0.12, size: [11, 13] },
  bay: { color: BLUE, italic: true, weight: 500, track: 0.08, size: [10.5, 12] },
  lake: { color: BLUE2, italic: true, weight: 500, track: 0.1, size: [10.5, 13] },
  "salt-lake": { color: "#cfe3ee", italic: true, weight: 500, track: 0.1, size: [10.5, 13] },
  river: { color: BLUE2, italic: true, weight: 500, track: 0.04, size: [10, 12] },
  continent: { color: "#f4f0e8", weight: 650, upper: true, track: 0.45, size: [15, 18], spread: true },
  island: { color: "#efe9dd", weight: 550, track: 0.04, size: [10.5, 13] },
  islands: { color: "#efe9dd", weight: 550, track: 0.12, size: [10.5, 12.5], spread: true },
  mountains: { color: "#ead9bb", weight: 600, upper: true, track: 0.34, size: [10, 13], spread: true },
  plateau: { color: "#e6d3b0", weight: 600, upper: true, track: 0.3, size: [10, 12.5], spread: true },
  basin: { color: "#e6d3b0", weight: 600, upper: true, track: 0.3, size: [10, 12.5], spread: true },
  "ice-sheet": { color: "#eef6fc", weight: 600, upper: true, track: 0.32, size: [11, 14], spread: true },
  "ice-cap": { color: "#eef6fc", weight: 600, upper: true, track: 0.2, size: [9.5, 11.5] },
  desert: { color: "#f2dcab", weight: 600, upper: true, track: 0.42, size: [10.5, 14], spread: true },
  rainforest: { color: "#bfe0a2", weight: 600, upper: true, track: 0.34, size: [10, 13], spread: true },
  forest: { color: "#bfe0a2", weight: 600, upper: true, track: 0.3, size: [10, 12.5], spread: true },
  taiga: { color: "#bfe0a2", weight: 600, upper: true, track: 0.3, size: [10, 12.5], spread: true },
  savanna: { color: "#e6e2a6", weight: 600, upper: true, track: 0.32, size: [10, 12.5], spread: true },
  steppe: { color: "#e6e2a6", weight: 600, upper: true, track: 0.32, size: [10, 12.5], spread: true },
  scrubland: { color: "#e3d9ab", weight: 600, upper: true, track: 0.3, size: [10, 12], spread: true },
  tundra: { color: "#dbe5d6", weight: 600, upper: true, track: 0.3, size: [10, 12.5], spread: true },
  marshes: { color: "#b5e0d0", weight: 600, upper: true, track: 0.24, size: [9.5, 11.5], spread: true },
  wonder: { color: "#f6e7c4", weight: 600, italic: true, track: 0.14, size: [10.5, 13.5], spread: true },
};
const POI_TEXT: Style = { color: "#f2f2f2", weight: 550, track: 0.01, size: [11, 11.5] };

// point-of-interest icons: [circle colour, glyph]
export const POI: Record<string, [string, string]> = {
  peak: ["#9a7b55", "peak"],
  waterfall: ["#2f86e8", "falls"],
  cataract: ["#2f86e8", "rapids"],
  "hot springs": ["#f0883a", "steam"],
  "karst spring": ["#2fa8c8", "drop"],
  "sinking river": ["#6f7fc0", "drop"],
  oasis: ["#3aa55b", "palm"],
  delta: ["#2f86e8", "fork"],
  magic: ["#a061e8", "star"],
  volcano: ["#d9532b", "volcano"],
  "volcanic-field": ["#b5543a", "cones"],
};

// settlements are drawn as names with a dot (Apple Maps), not as round icons
const SETTLEMENT = new Set(["city", "town", "village", "port"]);

// symbols of entries made on the map
for (const t of TEMPLATES) if (t.where === "point" && !POI[t.key]) POI[t.key] = t.icon;
const ROUTE: Record<string, [string, number[]]> = {};
const DASH: Record<string, number[]> = { solid: [], dash: [10, 6], dot: [2, 5], dashdot: [10, 4, 2, 4] };
for (const t of TEMPLATES) if (t.where === "route") {
  ROUTE[t.key] = [t.icon[0], DASH[t.icon[1]] ?? []];
  STYLES[t.key] = { color: t.icon[0], italic: true, weight: 600, track: 0.08, size: [10, 11.5] };
}

const PRIORITY: Record<string, number> = {
  continent: 1.2, ocean: 1.1, sea: 0.45, "ice-sheet": 0.3, desert: 0.3, mountains: 0.28, river: 0.15, lake: 0.22,
  "salt-lake": 0.22, rainforest: 0.2, island: 0.2, islands: 0.15,
};

interface Prepared {
  f: GFeature;
  style?: Style;
  text: string;
  base: string;             // the name the text was made from
  dim: boolean;
  n: Cartesian3;            // anchor unit normal
  h: number;                // anchor elevation (m)
  pn?: Cartesian3[];        // path unit normals
  ph?: Float32Array;        // path elevations
  prio: number;
}

interface Placed {
  id: string;
  text?: string;
  cx?: number;
  cy?: number;
  boxes: number[][];        // [x0, y0, x1, y1]
}

export interface LabelOptions {
  radius: number;
  elevAt: (lat: number, lon: number) => number;
  /** the label text for a feature, or null to hide it */
  nameOf: (fid: string) => string | null;
  /** still under its placeholder name (drawn dimmer in editing mode) */
  unnamed: (fid: string) => boolean;
}

export class LabelLayer {
  canvas: HTMLCanvasElement;
  ctx: CanvasRenderingContext2D;
  showNames = true;
  showPoi = true;
  selected: string | null = null;
  hover: string | null = null;
  private items: Prepared[] = [];
  private placed: Placed[] = [];
  private widthCache = new Map<string, number>();
  private scratch = new Cartesian3();
  private routeHits: { id: string; pts: number[][] }[] = [];
  /** a route being drawn: clicked points (lon, lat) */
  sketch: [number, number][] | null = null;
  sketchColour = "#ffffff";
  /** river centrelines as drawn in detail tiles: rid -> tile -> points (lon, lat, km) and
   *  their terrain heights (NaN until the terrain there has loaded) */
  private traces = new Map<number, Map<string, { level: number; ll: Float32Array; h: Float32Array; t: number }>>();
  private traceCache = new Map<number, { key: string; runs: { pn: Cartesian3[]; ph: Float32Array }[] }>();

  constructor(private viewer: Viewer, feats: GFeature[], private opt: LabelOptions) {
    this.canvas = document.createElement("canvas");
    this.canvas.id = "labels";
    viewer.container.appendChild(this.canvas);
    this.ctx = this.canvas.getContext("2d")!;
    for (const f of feats) this.prepare(f);
    this.items.sort((a, b) => b.prio - a.prio);
    viewer.scene.postRender.addEventListener(() => this.draw());
    new ResizeObserver(() => viewer.scene.requestRender()).observe(viewer.container);
  }

  private prepare(f: GFeature) {
    const opt = this.opt;
    const toN = (lon: number, lat: number) => Cartesian3.normalize(Cartesian3.fromDegrees(lon, lat, 0), new Cartesian3());
    const style = f.cat === "poi" ? undefined : STYLES[f.kind];
    if (f.cat !== "poi" && !style) return;
    const it: Prepared = {
      f, style, text: style?.upper ? f.name.toUpperCase() : f.name, base: f.name, dim: false,
      n: toN(f.anchor[0], f.anchor[1]), h: Math.max(0, opt.elevAt(f.anchor[1], f.anchor[0])),
      prio: f.rank + (PRIORITY[f.kind] ?? 0) + (f.cat === "poi" ? 0.05 : 0),
    };
    if (f.path && f.path.length > 1) {
      it.pn = f.path.map(([lo, la]) => toN(lo, la));
      it.ph = Float32Array.from(f.path, ([lo, la]) => Math.max(0, opt.elevAt(la, lo)));
    }
    this.items.push(it);
  }

  /** River centrelines drawn in a detail tile (see detail/rivers.ts). */
  addTraces(level: number, x: number, y: number, tr: { rid: number; ll: Float32Array }[]) {
    for (const t of tr) {
      let m = this.traces.get(t.rid);
      if (!m) { m = new Map(); this.traces.set(t.rid, m); }
      m.delete(`${level}/${x}/${y}`);
      m.set(`${level}/${x}/${y}`, { level, ll: t.ll, h: new Float32Array(t.ll.length / 3).fill(NaN), t: 0 });
      if (m.size > 600) m.delete(m.keys().next().value!);      // oldest first
      this.traceCache.delete(t.rid);
    }
    this.viewer.scene.requestRender();
  }

  /** A river's drawn centreline near the view, at the finest detail level whose tiles
   *  cover enough of it: runs of unit normals and terrain heights, or null. */
  private riverRuns(it: Prepared, cam: Cartesian3, W: number, H: number, need: number) {
    const m = it.f.rid !== undefined ? this.traces.get(it.f.rid) : undefined;
    if (!m) return null;
    const levels = [...new Set([...m.values()].map((e) => e.level))].sort((a, b) => b - a);
    const globe = this.viewer.scene.globe, tmp = new Cartesian2(), cg = new Cartographic();
    for (const lv of levels) {
      const ents = [...m.values()].filter((e) => e.level === lv);
      // terrain heights of the points (the river surface, as the globe draws it)
      // (re-sampled every few seconds: finer terrain tiles keep arriving as you zoom)
      const now = performance.now();
      let fresh = 0;
      for (const e of ents) {
        if (now - e.t < 3000) continue;
        e.t = now; fresh++;
        for (let i = 0; i < e.h.length; i++) {
          Cartographic.fromDegrees(e.ll[3 * i], e.ll[3 * i + 1], 0, cg);
          const h = globe.getHeight(cg);
          if (h !== undefined) e.h[i] = h;
        }
      }
      const key = `${lv}:${ents.length}`;
      if (fresh) this.traceCache.delete(it.f.rid!);
      let c = this.traceCache.get(it.f.rid!);
      if (!c || c.key !== key) {
        // merge the tiles' pieces along the river (upstream first, as the gazetteer path)
        const P: number[][] = [];
        for (const e of ents) for (let i = 0; i < e.h.length; i++)
          P.push([e.ll[3 * i], e.ll[3 * i + 1], e.ll[3 * i + 2], Number.isNaN(e.h[i]) ? this.opt.elevAt(e.ll[3 * i + 1], e.ll[3 * i]) : e.h[i]]);
        P.sort((a, b) => b[2] - a[2]);
        // a break in the trace (tiles not drawn yet) is a jump of several sample spacings
        const ds: number[] = [];
        for (let i = 1; i < P.length; i++) if (P[i - 1][2] - P[i][2] > 1e-3) ds.push(P[i - 1][2] - P[i][2]);
        ds.sort((a, b) => a - b);
        const gap = Math.max(4 * (ds[ds.length >> 1] ?? 0), 12 * 180 / (1 << lv) / 256 * Math.PI / 180 * this.opt.radius / 1000);
        const runs: { pn: Cartesian3[]; ph: Float32Array }[] = [];
        let cur: number[][] = [];
        const flush = () => {
          if (cur.length > 3) runs.push({
            pn: cur.map((p) => Cartesian3.normalize(Cartesian3.fromDegrees(p[0], p[1], 0), new Cartesian3())),
            ph: Float32Array.from(cur, (p) => Math.max(0, p[3])),
          });
          cur = [];
        };
        for (const p of P) {
          const q = cur[cur.length - 1];
          if (q && q[2] - p[2] < 1e-3) continue;          // duplicate from a neighbouring tile
          if (q && q[2] - p[2] > gap) flush();
          cur.push(p);
        }
        flush();
        c = { key, runs };
        this.traceCache.set(it.f.rid!, c);
      }
      // enough of it on screen at this level?
      let best = 0;
      for (const r of c.runs) {
        let L = 0, prev: Cartesian2 | null = null;
        for (let i = 0; i < r.pn.length; i++) {
          const s = this.project(r.pn[i], r.ph[i], cam, tmp, 0.3);
          if (!s || s.x < -40 || s.y < -40 || s.x > W + 40 || s.y > H + 40) { prev = null; continue; }
          if (prev) L += Math.hypot(s.x - prev.x, s.y - prev.y);
          prev = prev ?? new Cartesian2(); prev.x = s.x; prev.y = s.y;
        }
        best = Math.max(best, L);
      }
      if (best >= need) return c.runs;
    }
    return null;
  }

  /** Re-read the features (entries were added or removed on the map). */
  setFeatures(feats: GFeature[]) {
    const have = new Set(this.items.map((i) => i.f.id));
    const want = new Set(feats.map((f) => f.id));
    this.items = this.items.filter((i) => want.has(i.f.id));
    for (const f of feats) if (!have.has(f.id)) this.prepare(f);
    this.items.sort((a, b) => b.prio - a.prio);
    this.viewer.scene.requestRender();
  }

  private font(s: Style, size: number) {
    return `${s.italic ? "italic " : ""}${s.weight} ${size}px -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Inter, system-ui, sans-serif`;
  }

  private charWidth(ch: string, font: string) {
    const k = font + "|" + ch;
    let w = this.widthCache.get(k);
    if (w === undefined) {
      this.ctx.font = font;
      w = this.ctx.measureText(ch).width;
      this.widthCache.set(k, w);
    }
    return w;
  }

  /** Window position of a point at height h (m) on the exaggerated terrain, or null if hidden. */
  private project(n: Cartesian3, h: number, cam: Cartesian3, out: Cartesian2, minFacing = 0): Cartesian2 | null {
    const scene = this.viewer.scene;
    const r = this.opt.radius + h * (scene.verticalExaggeration ?? 1);
    const p = Cartesian3.multiplyByScalar(n, r, this.scratch);
    // horizon: the point faces the camera (labels fade out toward the limb)
    const dx = cam.x - p.x, dy = cam.y - p.y, dz = cam.z - p.z;
    const facing = (dx * n.x + dy * n.y + dz * n.z) / Math.sqrt(dx * dx + dy * dy + dz * dz);
    if (facing <= minFacing) return null;
    const w = SceneTransforms.worldToWindowCoordinates(scene, p, out);
    return w ?? null;
  }

  private kmPerPx(): number {
    const scene = this.viewer.scene, cam = this.viewer.camera;
    const cw = scene.canvas.clientWidth, ch = scene.canvas.clientHeight;
    const a = cam.pickEllipsoid(new Cartesian2(cw / 2, ch / 2));
    const b = cam.pickEllipsoid(new Cartesian2(cw / 2 + 20, ch / 2));
    if (a && b) return Cartesian3.distance(a, b) / 20 / 1000;
    // looking past the planet: estimate from the camera distance
    const d = Cartesian3.magnitude(cam.positionWC) - this.opt.radius;
    return (d / 1000) * 2 * Math.tan((cam.frustum as any).fov / 2 || 0.5) / ch;
  }

  /** Same name placed nearby already (two "Mountains" side by side read as one muddle). */
  private repeats(text: string, x: number, y: number, minD: number) {
    for (const p of this.placed)
      if (p.text === text && Math.hypot(p.cx! - x, p.cy! - y) < minD) return true;
    return false;
  }

  private collides(boxes: number[][]) {
    for (const p of this.placed)
      for (const a of p.boxes)
        for (const b of boxes)
          if (a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]) return true;
    return false;
  }

  draw() {
    const cv = this.canvas, ctx = this.ctx;
    const dpr = window.devicePixelRatio || 1;
    const W = this.viewer.scene.canvas.clientWidth, H = this.viewer.scene.canvas.clientHeight;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) {
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      cv.style.width = W + "px"; cv.style.height = H + "px";
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    this.placed = [];
    ctx.globalAlpha = 1;
    if (!this.showNames && !this.showPoi) return;
    // keep names out from under the floating panels
    const host = this.viewer.container.getBoundingClientRect();
    for (const el of document.querySelectorAll<HTMLElement>("#settings, #wiki:not(.collapsed), #scalebar, .cesium-viewer-toolbar")) {
      const r = el.getBoundingClientRect();
      if (r.width && r.height) this.placed.push({ id: "", boxes: [[r.left - host.left - 4, r.top - host.top - 4, r.right - host.left + 4, r.bottom - host.top + 4]] });
    }
    const cam = this.viewer.camera.positionWC;
    const kmPx = this.kmPerPx();
    const lk = Math.log10(Math.max(kmPx, 1e-3));
    const minPoiRank = Math.min(1, Math.max(0, 0.27 * lk + 0.47));
    const minRank = Math.min(0.75, Math.max(0, 0.24 * lk + 0.18));     // fewer, bigger names when far out
    const placedIds = new Set<string>();
    const maxDim = Math.max(W, H);
    const sel = this.selected ? this.items.find((i) => i.f.id === this.selected) : undefined;
    if (sel) this.drawSelection(sel, cam);
    this.drawRoutes(cam);
    if (this.sketch) this.drawSketch(cam);
    const tmp = new Cartesian2();
    for (const it of this.items) {
      const f = it.f;
      const forced = f.id === this.selected;
      const name = this.opt.nameOf(f.id);
      if (name === null && !forced) continue;
      if (name !== null && name !== it.base) {
        it.base = name;
        it.text = it.style?.upper ? name.toUpperCase() : name;
      }
      it.dim = this.opt.unnamed(f.id);
      ctx.globalAlpha = it.dim ? 0.72 : 1;
      if (SETTLEMENT.has(f.kind)) {
        // towns and cities are names, as on Apple Maps: a ringed dot and plain text
        if (!this.showNames || (!forced && f.rank < minPoiRank)) continue;
        const s = this.project(it.n, it.h, cam, tmp, 0.12);
        if (!s || s.x < -40 || s.y < -20 || s.x > W + 40 || s.y > H + 20) continue;
        this.drawSettlement(it, s.x, s.y, forced);
        continue;
      }
      if (f.cat === "poi") {
        if (!this.showPoi || (!forced && f.rank < minPoiRank)) continue;
        const s = this.project(it.n, it.h, cam, tmp, 0.12);
        if (!s || s.x < -20 || s.y < -20 || s.x > W + 20 || s.y > H + 20) continue;
        this.drawPoi(it, s.x, s.y, forced, kmPx);
        continue;
      }
      if (!this.showNames) continue;
      if (!forced && (f.rank + (PRIORITY[f.kind] ?? 0) * 0.5 < minRank || (f.parent && placedIds.has(f.parent)))) continue;
      const st = it.style!;
      const sizePx = (f.len_km ?? Math.sqrt(f.area_km2 ?? 0)) / kmPx;
      const fs = st.size[0] + (st.size[1] - st.size[0]) * Math.min(1, Math.max(0, f.rank));
      const font = this.font(st, fs);
      const chars = [...it.text];
      const track = st.track * fs;
      const tw = chars.reduce((a, c) => a + this.charWidth(c, font), 0) + track * (chars.length - 1);
      if (!forced) {
        const need = f.kind === "river" ? 1.4 : f.kind === "island" || f.kind === "lake" || f.kind === "salt-lake" ? 1.0 : st.spread ? 0.8 : 0.65;
        if (sizePx < tw * need) continue;
        if (f.kind !== "river" && sizePx > maxDim * (f.kind === "continent" ? 1.0 : f.kind === "ocean" ? 1.5 : 3.0)) continue;
      }
      if (it.pn && (f.kind === "river" || (f.len_km ?? 0) > 1.7 * (f.width_km ?? 0))) {
        // up close, a river is labelled along its channel as drawn, on the terrain
        const runs = f.kind === "river" ? this.riverRuns(it, cam, W, H, tw * 1.08) : null;
        if (runs && runs.some((r) => this.pathLabel(it, chars, font, fs, track, tw, cam, W, H, forced, r))) { placedIds.add(f.id); continue; }
        if (!runs && this.pathLabel(it, chars, font, fs, track, tw, cam, W, H, forced)) { placedIds.add(f.id); continue; }
        if (f.kind === "river") continue;
      }
      const s = this.project(it.n, it.h, cam, tmp, forced ? 0 : 0.3);
      if (!s || s.x < 0 || s.y < 0 || s.x > W || s.y > H) continue;
      // spread region names out a little when there is room
      let tr = track;
      if (st.spread && chars.length > 1) tr = Math.min(track + Math.max(0, (sizePx * 0.4 - tw) / (chars.length - 1)), fs * 0.75);
      const w = tw + (tr - track) * (chars.length - 1);
      const box = [s.x - w / 2 - 3, s.y - fs / 2 - 3, s.x + w / 2 + 3, s.y + fs / 2 + 3];
      if (!forced && (this.collides([box]) || this.repeats(it.text, s.x, s.y, Math.max(w * 1.6, 160)))) continue;
      this.placed.push({ id: f.id, boxes: [box], text: it.text, cx: s.x, cy: s.y });
      placedIds.add(f.id);
      this.text(chars, font, st, s.x - w / 2, s.y, tr, f.id);
    }
  }

  private colour(st: Style, id: string) {
    if (id === this.selected) return "#ffd75e";
    if (id === this.hover) return "#ffffff";
    return st.color;
  }

  private text(chars: string[], font: string, st: Style, x: number, y: number, track: number, id: string) {
    const ctx = this.ctx;
    ctx.font = font;
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    ctx.strokeStyle = st.halo ?? "rgba(8, 12, 18, 0.72)";
    ctx.lineWidth = 3;
    ctx.fillStyle = this.colour(st, id);
    let cx = x;
    for (const c of chars) {
      ctx.strokeText(c, cx, y);
      ctx.fillText(c, cx, y);
      cx += this.charWidth(c, font) + track;
    }
  }

  /** Bend the label along the feature's path; false if it does not fit. */
  private pathLabel(it: Prepared, chars: string[], font: string, fs: number, track: number, tw: number,
                    cam: Cartesian3, W: number, H: number, forced: boolean,
                    path?: { pn: Cartesian3[]; ph: ArrayLike<number> }): boolean {
    const pn = path ? path.pn : it.pn!, ph = path ? path.ph : it.ph!;
    // project the path, split into visible runs
    const runs: number[][][] = [];
    let cur: number[][] = [];
    const tmp = new Cartesian2();
    for (let i = 0; i < pn.length; i++) {
      const s = this.project(pn[i], ph[i], cam, tmp, forced ? 0 : 0.3);
      const ok = s && s.x > -40 && s.y > -40 && s.x < W + 40 && s.y < H + 40;
      if (ok) cur.push([s!.x, s!.y]);
      else if (cur.length) { runs.push(cur); cur = []; }
    }
    if (cur.length) runs.push(cur);
    let best: number[][] | null = null, bestLen = 0;
    for (const r of runs) {
      const sm = chaikin(chaikin(r));
      let L = 0;
      for (let i = 1; i < sm.length; i++) L += Math.hypot(sm[i][0] - sm[i - 1][0], sm[i][1] - sm[i - 1][1]);
      if (L > bestLen) { bestLen = L; best = sm; }
    }
    if (!best || bestLen < tw * 1.08) return false;
    let pts = best;
    if (pts[pts.length - 1][0] < pts[0][0]) pts = pts.slice().reverse();     // keep the text upright
    const cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const L = cum[cum.length - 1];
    const st = it.style!;
    let tr = track;
    if (st.spread && chars.length > 1) tr = Math.min(track + Math.max(0, (L * 0.55 - tw) / (chars.length - 1)), fs * 1.6);
    const total = tw + (tr - track) * (chars.length - 1);
    const at = (s: number): [number, number, number] => {
      s = Math.min(Math.max(s, 0), L);
      let i = 1;
      while (i < cum.length - 1 && cum[i] < s) i++;
      const t = (s - cum[i - 1]) / Math.max(cum[i] - cum[i - 1], 1e-6);
      const x = pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t;
      const y = pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t;
      return [x, y, 0];
    };
    // try the middle of the visible stretch first, then either side of it, for a place
    // where the line bends gently enough for text and nothing else is in the way
    const tryAt = (f: number) => {
      let s0 = (L - total) * f;
      const glyphs: [string, number, number, number, number][] = [];
      const boxes: number[][] = [];
      let prevA: number | null = null;
      for (const c of chars) {
        const w = this.charWidth(c, font);
        const [x0, y0] = at(s0);
        const [x1, y1] = at(s0 + w);
        const a = Math.atan2(y1 - y0, x1 - x0);
        if (prevA !== null) {
          let d = Math.abs(a - prevA);
          if (d > Math.PI) d = 2 * Math.PI - d;
          if (d > 0.6) return null;                      // too sharp a bend for text
        }
        prevA = a;
        const [cx, cy] = at(s0 + w / 2);
        glyphs.push([c, cx, cy, a, w]);
        const r = Math.max(w, fs) / 2 + 2;
        boxes.push([cx - r, cy - r, cx + r, cy + r]);
        s0 += w + tr;
      }
      const mid = glyphs[glyphs.length >> 1];
      if (!forced && (this.collides(boxes) || this.repeats(it.text, mid[1], mid[2], Math.max(total * 1.6, 160)))) return null;
      return { glyphs, boxes, mid };
    };
    let got: ReturnType<typeof tryAt> = null;
    for (const f of [0.5, 0.38, 0.62, 0.26, 0.74, 0.14, 0.86]) if ((got = tryAt(f))) break;
    if (!got) return false;
    const { glyphs, boxes, mid } = got;
    this.placed.push({ id: it.f.id, boxes, text: it.text, cx: mid[1], cy: mid[2] });
    const ctx = this.ctx;
    ctx.font = font;
    ctx.textBaseline = "middle";
    ctx.textAlign = "center";
    ctx.lineJoin = "round";
    ctx.strokeStyle = "rgba(8, 12, 18, 0.72)";
    ctx.lineWidth = 3;
    ctx.fillStyle = this.colour(st, it.f.id);
    for (const [c, x, y, a] of glyphs) {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(a);
      ctx.strokeText(c, 0, 0);
      ctx.fillText(c, 0, 0);
      ctx.restore();
    }
    ctx.textAlign = "start";
    return true;
  }

  /** A settlement: small ringed dot, name beside it in the first free spot
   *  (right, left, above, below); bigger, bolder text for bigger places. */
  private drawSettlement(it: Prepared, x: number, y: number, forced: boolean) {
    const f = it.f;
    const pop = (f as GFeature & { pop?: number }).pop;
    const t = pop ? Math.min(1, Math.max(0, (Math.log10(pop) - 4.3) / 2.2)) : Math.min(1, Math.max(0, (f.rank - 0.4) / 0.45));
    const fs = 11 + 6.5 * t;
    const st: Style = { color: "", weight: t > 0.55 ? 650 : t > 0.25 ? 600 : 550, track: 0.005, size: [fs, fs] };
    const font = this.font(st, fs);
    const label = it.base;
    const tw = [...label].reduce((a, c) => a + this.charWidth(c, font), 0);
    const r = 2.3 + 1.7 * t;
    const g = r + 3, hh = fs * 0.62;
    const dot = [x - r - 1.5, y - r - 1.5, x + r + 1.5, y + r + 1.5];
    const spots: [number, number, CanvasTextAlign, number[]][] = [
      [x + g, y, "left", [x + g - 1, y - hh, x + g + tw + 1, y + hh]],
      [x - g, y, "right", [x - g - tw - 1, y - hh, x - g + 1, y + hh]],
      [x, y - g - hh * 0.9, "center", [x - tw / 2 - 1, y - g - 2 * hh, x + tw / 2 + 1, y - g + 1]],
      [x, y + g + hh * 0.9, "center", [x - tw / 2 - 1, y + g - 1, x + tw / 2 + 1, y + g + 2 * hh]],
    ];
    const pick = spots.find(([, , , b]) => forced || !this.collides([dot, b]));
    if (!pick) return;
    this.placed.push({ id: f.id, boxes: [dot, pick[3]] });
    const ctx = this.ctx;
    const sel = f.id === this.selected, hov = f.id === this.hover;
    // the dot: dark rim, light ring, dark centre (a double ring for the great cities)
    ctx.beginPath(); ctx.arc(x, y, r + 1.4, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(20, 24, 30, 0.85)"; ctx.fill();
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = sel ? "#ffd75e" : "#f2f2f5"; ctx.fill();
    ctx.beginPath(); ctx.arc(x, y, r * (t > 0.7 ? 0.62 : 0.5), 0, Math.PI * 2);
    ctx.fillStyle = "#3a3d44"; ctx.fill();
    if (t > 0.7) {
      ctx.beginPath(); ctx.arc(x, y, r * 0.28, 0, Math.PI * 2);
      ctx.fillStyle = "#f2f2f5"; ctx.fill();
    }
    const [lx, ly, align] = pick;
    ctx.font = font;
    ctx.textAlign = align;
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    ctx.strokeStyle = "rgba(16, 20, 26, 0.72)";
    ctx.lineWidth = 3.2;
    ctx.strokeText(label, lx, ly);
    ctx.fillStyle = hov ? "#ffffff" : sel ? "#ffd75e" : t > 0.25 ? "#ececf0" : "#d9dae0";
    ctx.fillText(label, lx, ly);
    ctx.textAlign = "start";
  }

  private drawPoi(it: Prepared, x: number, y: number, forced: boolean, kmPx: number) {
    const f = it.f;
    const [col, glyph] = POI[f.kind] ?? ["#8e8e93", "dot"];
    const r = forced ? 11 : 9;
    const font = this.font(POI_TEXT, 11);
    let label = f.kind === "peak" && f.elev_m ? `${it.base} ${f.elev_m.toLocaleString()} m` : it.base;
    const showText = kmPx < 6 || forced || f.rank > 0.6;
    if (!showText) label = "";
    const tw = label ? [...label].reduce((a, c) => a + this.charWidth(c, font), 0) : 0;
    const boxes = [[x - r - 2, y - r - 2, x + r + 2, y + r + 2]];
    if (label) boxes.push([x + r + 2, y - 8, x + r + 6 + tw, y + 8]);
    if (!forced && this.collides(boxes)) return;
    this.placed.push({ id: f.id, boxes });
    const ctx = this.ctx;
    ctx.beginPath();
    ctx.arc(x, y, r + 1.5, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(255,255,255,0.92)";
    ctx.fill();
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = f.id === this.selected ? "#ffb020" : col;
    ctx.fill();
    drawGlyph(ctx, glyph, x, y, r * 0.62);
    if (label) {
      ctx.font = font;
      ctx.textBaseline = "middle";
      ctx.lineJoin = "round";
      ctx.strokeStyle = "rgba(8, 12, 18, 0.8)";
      ctx.lineWidth = 3;
      ctx.fillStyle = f.id === this.hover ? "#ffffff" : f.id === this.selected ? "#ffd75e" : POI_TEXT.color;
      ctx.strokeText(label, x + r + 4, y);
      ctx.fillText(label, x + r + 4, y);
    }
  }

  /** Screen polyline of a path of unit normals, split where it goes out of sight. */
  private screenRuns(pn: Cartesian3[], ph: ArrayLike<number> | null, cam: Cartesian3): number[][][] {
    const runs: number[][][] = [];
    let cur: number[][] = [];
    const tmp = new Cartesian2();
    for (let i = 0; i < pn.length; i++) {
      const s = this.project(pn[i], ph ? ph[i] : 0, cam, tmp);
      if (s) cur.push([s.x, s.y]);
      else if (cur.length) { runs.push(cur); cur = []; }
    }
    if (cur.length) runs.push(cur);
    return runs;
  }

  private strokeRuns(runs: number[][][], col: string, width: number, dash: number[]) {
    const ctx = this.ctx;
    ctx.save();
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    for (const [c, w, d] of [["rgba(8, 12, 18, 0.55)", width + 2.5, []], [col, width, dash]] as [string, number, number[]][]) {
      ctx.strokeStyle = c; ctx.lineWidth = w; ctx.setLineDash(d);
      ctx.beginPath();
      for (const r of runs) r.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      ctx.stroke();
    }
    ctx.restore();
  }

  /** Roads, trade routes, sea routes and borders made on the map. */
  private drawRoutes(cam: Cartesian3) {
    this.routeHits = [];
    if (!this.showNames && !this.showPoi) return;
    for (const it of this.items) {
      const f = it.f;
      if (f.cat !== "route" || !it.pn) continue;
      if (this.opt.nameOf(f.id) === null && f.id !== this.selected) continue;
      const [col, dash] = ROUTE[f.kind] ?? ["#ffffff", []];
      const runs = this.screenRuns(it.pn, it.ph!, cam);
      const hi = f.id === this.selected ? "#ffd75e" : f.id === this.hover ? "#ffffff" : col;
      this.strokeRuns(runs, hi, f.id === this.selected || f.id === this.hover ? 3.2 : 2.2, dash);
      for (const r of runs) this.routeHits.push({ id: f.id, pts: r });
    }
  }

  private drawSketch(cam: Cartesian3) {
    const sk = this.sketch!;
    const toN = (lon: number, lat: number) => Cartesian3.normalize(Cartesian3.fromDegrees(lon, lat, 0), new Cartesian3());
    const pn = sk.map(([lo, la]) => toN(lo, la));
    const ph = sk.map(([lo, la]) => Math.max(0, this.opt.elevAt(la, lo)));
    const runs = this.screenRuns(pn, ph, cam);
    this.strokeRuns(runs, this.sketchColour, 2.6, [8, 5]);
    const ctx = this.ctx;
    for (const r of runs) for (const [x, y] of r) {
      ctx.beginPath(); ctx.arc(x, y, 4.5, 0, Math.PI * 2);
      ctx.fillStyle = "#fff"; ctx.fill();
      ctx.lineWidth = 2; ctx.strokeStyle = this.sketchColour; ctx.stroke();
    }
  }

  private drawSelection(it: Prepared, cam: Cartesian3) {
    const ctx = this.ctx;
    if (it.pn && it.f.kind === "river") {
      ctx.beginPath();
      let pen = false;
      const tmp = new Cartesian2();
      for (let i = 0; i < it.pn.length; i++) {
        const s = this.project(it.pn[i], it.ph![i], cam, tmp);
        if (!s) { pen = false; continue; }
        if (pen) ctx.lineTo(s.x, s.y); else ctx.moveTo(s.x, s.y);
        pen = true;
      }
      ctx.strokeStyle = "rgba(255, 215, 94, 0.55)";
      ctx.lineWidth = 4;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.stroke();
    }
  }

  /** The feature id of the label or icon under a window position. */
  hit(x: number, y: number): string | null {
    for (let i = this.placed.length - 1; i >= 0; i--)
      for (const b of this.placed[i].boxes)
        if (x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3]) return this.placed[i].id || null;
    // near a route line
    for (const { id, pts } of this.routeHits)
      for (let i = 1; i < pts.length; i++) {
        const [ax, ay] = pts[i - 1], [bx, by] = pts[i];
        const dx = bx - ax, dy = by - ay;
        const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)));
        if (Math.hypot(ax + dx * t - x, ay + dy * t - y) < 6) return id;
      }
    return null;
  }
}

function chaikin(p: number[][]): number[][] {
  if (p.length < 3) return p;
  const out = [p[0]];
  for (let i = 0; i < p.length - 1; i++) {
    const [ax, ay] = p[i], [bx, by] = p[i + 1];
    out.push([0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by], [0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by]);
  }
  out.push(p[p.length - 1]);
  return out;
}

export function drawGlyph(ctx: CanvasRenderingContext2D, g: string, x: number, y: number, s: number) {
  ctx.save();
  ctx.translate(x, y);
  ctx.fillStyle = "#fff";
  ctx.strokeStyle = "#fff";
  ctx.lineWidth = Math.max(1.2, s * 0.22);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.beginPath();
  switch (g) {
    case "peak":
      ctx.moveTo(-s, s * 0.7); ctx.lineTo(-s * 0.2, -s * 0.75); ctx.lineTo(s * 0.15, -s * 0.1);
      ctx.lineTo(s * 0.4, -s * 0.45); ctx.lineTo(s, s * 0.7); ctx.closePath(); ctx.fill();
      break;
    case "volcano":
      // truncated cone with a puff from the vent
      ctx.moveTo(-s, s * 0.8); ctx.lineTo(-s * 0.28, -s * 0.2); ctx.lineTo(s * 0.28, -s * 0.2); ctx.lineTo(s, s * 0.8);
      ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.arc(0, -s * 0.62, s * 0.26, 0, Math.PI * 2); ctx.fill();
      break;
    case "cones":
      for (const [dx, w] of [[-0.45, 0.55], [0.45, 0.45]]) {
        ctx.moveTo((dx - w) * s, s * 0.7); ctx.lineTo((dx - 0.15) * s, -s * 0.35 * (w / 0.5));
        ctx.lineTo((dx + 0.15) * s, -s * 0.35 * (w / 0.5)); ctx.lineTo((dx + w) * s, s * 0.7); ctx.closePath();
      }
      ctx.fill();
      break;
    case "falls":
      for (const dx of [-0.5, 0, 0.5]) { ctx.moveTo(dx * s, -s * 0.8); ctx.lineTo(dx * s, s * 0.8); }
      ctx.stroke();
      break;
    case "rapids":
      for (const dy of [-0.4, 0.35]) {
        ctx.moveTo(-s, dy * s);
        ctx.quadraticCurveTo(-s * 0.5, (dy - 0.35) * s, 0, dy * s);
        ctx.quadraticCurveTo(s * 0.5, (dy + 0.35) * s, s, dy * s);
      }
      ctx.stroke();
      break;
    case "steam":
      for (const dx of [-0.45, 0.1]) {
        ctx.moveTo(dx * s, s * 0.8);
        ctx.bezierCurveTo((dx - 0.35) * s, s * 0.3, (dx + 0.35) * s, -s * 0.2, dx * s, -s * 0.8);
      }
      ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-s, s * 0.85); ctx.lineTo(s, s * 0.85); ctx.stroke();
      break;
    case "drop":
      ctx.moveTo(0, -s);
      ctx.bezierCurveTo(s * 0.9, 0, s * 0.75, s * 0.9, 0, s * 0.9);
      ctx.bezierCurveTo(-s * 0.75, s * 0.9, -s * 0.9, 0, 0, -s);
      ctx.fill();
      break;
    case "palm":
      ctx.moveTo(0, s); ctx.quadraticCurveTo(s * 0.15, 0, 0, -s * 0.35); ctx.stroke();
      ctx.beginPath();
      for (const a of [-2.6, -1.9, -1.2, -0.5]) {
        ctx.moveTo(0, -s * 0.35);
        ctx.quadraticCurveTo(Math.cos(a) * s * 0.6, -s * 0.35 + Math.sin(a) * s * 0.9, Math.cos(a) * s, -s * 0.2 + Math.sin(a) * s * 0.3);
      }
      ctx.stroke();
      break;
    case "fork":
      ctx.moveTo(0, -s); ctx.lineTo(0, 0); ctx.lineTo(-s * 0.75, s * 0.8);
      ctx.moveTo(0, 0); ctx.lineTo(0, s * 0.85); ctx.moveTo(0, 0); ctx.lineTo(s * 0.75, s * 0.8);
      ctx.stroke();
      break;
    case "star":
      for (let i = 0; i < 10; i++) {
        const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? s * 0.45 : s;
        if (i) ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); else ctx.moveTo(Math.cos(a) * r, Math.sin(a) * r);
      }
      ctx.closePath(); ctx.fill();
      break;
    case "city":
      // three towers
      ctx.fillRect(-s * 0.85, -s * 0.1, s * 0.5, s * 0.9);
      ctx.fillRect(-s * 0.25, -s * 0.8, s * 0.5, s * 1.6);
      ctx.fillRect(s * 0.35, -s * 0.4, s * 0.5, s * 1.2);
      break;
    case "town":
      // a house
      ctx.moveTo(-s * 0.8, 0); ctx.lineTo(0, -s * 0.8); ctx.lineTo(s * 0.8, 0); ctx.lineTo(s * 0.6, 0);
      ctx.lineTo(s * 0.6, s * 0.8); ctx.lineTo(-s * 0.6, s * 0.8); ctx.lineTo(-s * 0.6, 0); ctx.closePath(); ctx.fill();
      break;
    case "anchor":
      ctx.moveTo(0, -s * 0.55); ctx.lineTo(0, s * 0.85);
      ctx.moveTo(-s * 0.45, -s * 0.25); ctx.lineTo(s * 0.45, -s * 0.25);
      ctx.moveTo(-s * 0.8, s * 0.2); ctx.quadraticCurveTo(-s * 0.6, s * 0.85, 0, s * 0.85); ctx.quadraticCurveTo(s * 0.6, s * 0.85, s * 0.8, s * 0.2);
      ctx.stroke();
      ctx.beginPath(); ctx.arc(0, -s * 0.72, s * 0.2, 0, Math.PI * 2); ctx.stroke();
      break;
    case "fort":
      ctx.moveTo(-s * 0.85, s * 0.8); ctx.lineTo(-s * 0.85, -s * 0.7); ctx.lineTo(-s * 0.5, -s * 0.7); ctx.lineTo(-s * 0.5, -s * 0.35);
      ctx.lineTo(-s * 0.17, -s * 0.35); ctx.lineTo(-s * 0.17, -s * 0.7); ctx.lineTo(s * 0.17, -s * 0.7); ctx.lineTo(s * 0.17, -s * 0.35);
      ctx.lineTo(s * 0.5, -s * 0.35); ctx.lineTo(s * 0.5, -s * 0.7); ctx.lineTo(s * 0.85, -s * 0.7); ctx.lineTo(s * 0.85, s * 0.8);
      ctx.closePath(); ctx.fill();
      break;
    case "temple":
      ctx.moveTo(-s, -s * 0.35); ctx.lineTo(0, -s * 0.95); ctx.lineTo(s, -s * 0.35); ctx.closePath(); ctx.fill();
      ctx.fillRect(-s, s * 0.62, s * 2, s * 0.28);
      for (const dx of [-0.7, -0.23, 0.23, 0.7]) ctx.fillRect((dx - 0.1) * s, -s * 0.3, s * 0.2, s * 0.92);
      break;
    case "ruin":
      ctx.fillRect(-s * 0.85, -s * 0.5, s * 0.32, s * 1.35);
      ctx.fillRect(-s * 0.16, -s * 0.05, s * 0.32, s * 0.9);
      ctx.fillRect(s * 0.53, -s * 0.8, s * 0.32, s * 1.65);
      ctx.fillRect(-s, s * 0.7, s * 2, s * 0.2);
      break;
    case "swords":
      ctx.moveTo(-s * 0.8, -s * 0.8); ctx.lineTo(s * 0.8, s * 0.8); ctx.moveTo(s * 0.8, -s * 0.8); ctx.lineTo(-s * 0.8, s * 0.8);
      ctx.moveTo(-s * 0.75, s * 0.3); ctx.lineTo(-s * 0.3, s * 0.75); ctx.moveTo(s * 0.75, s * 0.3); ctx.lineTo(s * 0.3, s * 0.75);
      ctx.stroke();
      break;
    case "tomb":
      ctx.moveTo(-s * 0.65, s * 0.85); ctx.lineTo(-s * 0.65, -s * 0.2); ctx.arc(0, -s * 0.2, s * 0.65, Math.PI, 0);
      ctx.lineTo(s * 0.65, s * 0.85); ctx.closePath(); ctx.fill();
      break;
    case "obelisk":
      ctx.moveTo(-s * 0.3, s * 0.85); ctx.lineTo(-s * 0.2, -s * 0.6); ctx.lineTo(0, -s); ctx.lineTo(s * 0.2, -s * 0.6); ctx.lineTo(s * 0.3, s * 0.85);
      ctx.closePath(); ctx.fill();
      break;
    case "cave":
      ctx.moveTo(-s * 0.7, s * 0.75); ctx.lineTo(-s * 0.7, s * 0.05); ctx.arc(0, s * 0.05, s * 0.7, Math.PI, 0); ctx.lineTo(s * 0.7, s * 0.75);
      ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-s, s * 0.8); ctx.lineTo(s, s * 0.8); ctx.stroke();
      break;
    case "tree":
      ctx.moveTo(0, -s); ctx.lineTo(s * 0.75, s * 0.35); ctx.lineTo(-s * 0.75, s * 0.35); ctx.closePath(); ctx.fill();
      ctx.fillRect(-s * 0.12, s * 0.3, s * 0.24, s * 0.6);
      break;
    default:
      ctx.arc(0, 0, s * 0.45, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}
