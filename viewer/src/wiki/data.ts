// The world encyclopedia: Markdown articles from /encyclopedia (bundled at build
// time) joined to the map's gazetteer features (labels and points of interest).
import { marked } from "marked";

export interface GFeature {
  id: string;
  kind: string;
  name: string;
  type: string;
  cat: "water" | "land" | "relief" | "region" | "poi" | string;
  rank: number;
  anchor: [number, number];
  path?: [number, number][];
  len_km?: number;
  area_km2?: number;
  width_km?: number;
  bbox?: [number, number, number, number];
  facts: Record<string, string>;
  thumb?: boolean;
  parent?: string;
  elev_m?: number;
  group?: string;          // Stage 8 places: landscape | human | magic (already named)
}

export interface Article {
  id: string;
  title: string;
  type: string;
  body: string;            // markdown
  file?: string;           // repo path, e.g. encyclopedia/world/calendar.md
  feature?: GFeature;
  image?: string;          // resolved URL
  aliases: string[];
  section: string;         // grouping in the list
  auto?: boolean;          // no file yet: generated from the map data
  named: boolean;          // renamed from its placeholder (or not a map feature)
  search: string;          // lower-case haystack
}

const RAW = import.meta.glob("../../../encyclopedia/**/*.md", { query: "?raw", import: "default", eager: true }) as Record<string, string>;
const IMAGES = import.meta.glob("../../../encyclopedia/images/**/*.{png,jpg,jpeg,webp,gif,svg}", { query: "?url", import: "default", eager: true }) as Record<string, string>;

export const REPO = "fwury/map";
export const BRANCH: string = (import.meta.env.VITE_BRANCH as string) || "main";

export const SECTIONS: [string, string][] = [
  ["world", "The world"],
  ["continents", "Continents"],
  ["oceans", "Oceans & seas"],
  ["lakes", "Lakes"],
  ["rivers", "Rivers"],
  ["mountains", "Mountains"],
  ["volcanoes", "Volcanoes"],
  ["highlands", "Plateaus & basins"],
  ["regions", "Regions"],
  ["ice", "Ice"],
  ["islands", "Islands"],
  ["wonders", "Natural wonders"],
  ["magical", "Magical places"],
  ["shaped", "Shaped landscapes"],
  ["poi", "Points of interest"],
  ["other", "Other"],
];

const KIND_SECTION: Record<string, string> = {
  ocean: "oceans", sea: "oceans", gulf: "oceans", bay: "oceans",
  lake: "lakes", "salt-lake": "lakes", river: "rivers", delta: "rivers",
  continent: "continents", island: "islands", islands: "islands",
  mountains: "mountains", peak: "mountains", volcano: "volcanoes", "volcanic-field": "volcanoes", plateau: "highlands", basin: "highlands",
  "ice-sheet": "ice", "ice-cap": "ice",
  desert: "regions", rainforest: "regions", savanna: "regions", steppe: "regions", taiga: "regions",
  tundra: "regions", scrubland: "regions", forest: "regions", marshes: "regions",
};

const GROUP_SECTION: Record<string, string> = { landscape: "wonders", magic: "magical", human: "shaped" };
function sectionOf(f: GFeature): string {
  return (f.group && GROUP_SECTION[f.group]) ?? KIND_SECTION[f.kind] ?? (f.cat === "poi" ? "poi" : "other");
}

function frontMatter(src: string): [Record<string, string>, string] {
  const m = /^---\s*\n([\s\S]*?)\n---\s*\n?/.exec(src);
  if (!m) return [{}, src];
  const fm: Record<string, string> = {};
  for (const line of m[1].split("\n")) {
    const i = line.indexOf(":");
    if (i < 0 || line.trimStart().startsWith("#")) continue;
    let v = line.slice(i + 1).replace(/\s+#.*$/, "").trim();
    v = v.replace(/^["']|["']$/g, "");
    fm[line.slice(0, i).trim()] = v;
  }
  return [fm, src.slice(m[0].length)];
}

function imageUrl(ref: string | undefined): string | undefined {
  if (!ref) return undefined;
  if (/^(https?:)?\/\//.test(ref) || ref.startsWith("data:")) return ref;
  const clean = ref.replace(/^\.?\/?/, "").replace(/^encyclopedia\//, "");
  for (const [k, url] of Object.entries(IMAGES)) if (k.endsWith("/encyclopedia/" + clean)) return url;
  return undefined;
}

export const fmtLL = (lat: number, lon: number) =>
  `${Math.abs(lat).toFixed(1)}°${lat >= 0 ? "N" : "S"} ${Math.abs(lon).toFixed(1)}°${lon >= 0 ? "E" : "W"}`;

const EDIT_KEY = "worldmap.editing";

export class Wiki {
  articles = new Map<string, Article>();
  /** feature ids whose article is in encyclopedia/trash: hidden everywhere */
  trashed = new Set<string>();
  /** editing mode: also show the features still under their placeholder name */
  editing = localStorage.getItem(EDIT_KEY) === "1";
  onChange: () => void = () => {};
  features = new Map<string, GFeature>();
  children = new Map<string, GFeature[]>();

  constructor(allFeats: GFeature[], private dataUrl: string) {
    for (const [path, src] of Object.entries(RAW)) {
      if (!path.includes("/encyclopedia/trash/")) continue;
      const [fm] = frontMatter(src);
      const id = fm.feature || fm.id || path.split("/").pop()!.replace(/\.md$/, "");
      this.trashed.add(id);
    }
    const feats = allFeats.filter((f) => !this.trashed.has(f.id));
    this.feats = feats;
    for (const f of feats) {
      this.features.set(f.id, f);
      const p = f.parent ?? (f.kind === "peak" ? f.facts?.Range : undefined);
      if (p) {
        if (!this.children.has(p)) this.children.set(p, []);
        this.children.get(p)!.push(f);
      }
    }
    for (const [path, src] of Object.entries(RAW)) {
      const [fm, body] = frontMatter(src);
      const file = "encyclopedia/" + path.split("/encyclopedia/")[1];
      if (file.endsWith("README.md") || file.startsWith("encyclopedia/trash/")) continue;
      const id = fm.id || file.split("/").pop()!.replace(/\.md$/, "");
      const feature = this.features.get(fm.feature || id);
      const section = file.startsWith("encyclopedia/world/") ? "world"
        : feature ? sectionOf(feature) : "other";
      const aliases = (fm.aliases || "").replace(/^\[|\]$/g, "").split(",").map((s) => s.trim()).filter(Boolean);
      this.add({
        id, title: fm.title || feature?.name || id, type: fm.type || feature?.type || "", body, file, feature,
        image: imageUrl(fm.image) ?? (feature?.thumb ? `${dataUrl}thumbs/${feature.id}.jpg` : undefined),
        aliases, section, search: "", named: !feature || !!feature.group || (fm.title ?? feature.name) !== feature.name,
      });
    }
    const covered = new Set<string>();
    for (const a of this.articles.values()) if (a.feature) covered.add(a.feature.id);
    // every map feature without an article still opens one, written from the data
    for (const f of feats) {
      if (this.articles.has(f.id) || covered.has(f.id)) continue;
      this.add({
        id: f.id, title: f.name, type: f.type, body: autoBody(f), feature: f, auto: true, aliases: [],
        image: f.thumb ? `${dataUrl}thumbs/${f.id}.jpg` : undefined,
        section: sectionOf(f), search: "", named: !!f.group,
      });
    }
  }

  private add(a: Article) {
    const loc = a.feature ? fmtLL(a.feature.anchor[1], a.feature.anchor[0]) : "";
    a.search = [a.title, a.type, a.aliases.join(" "), loc, a.body.slice(0, 600)].join(" ").toLowerCase();
    this.articles.set(a.id, a);
  }

  feats: GFeature[] = [];

  get(id: string) { return this.articles.get(id); }

  setEditing(on: boolean) {
    this.editing = on;
    localStorage.setItem(EDIT_KEY, on ? "1" : "0");
    this.onChange();
  }

  /** Shown on the map and in the lists: named, or everything in editing mode. */
  visible(a: Article | undefined): boolean {
    return !!a && (this.editing || a.named);
  }

  /** Map label text for a feature: its article's title. */
  nameOf(fid: string): string | null {
    const a = this.forFeature(fid);
    return a && this.visible(a) ? a.title : null;
  }

  counts() {
    let named = 0, unnamed = 0;
    for (const a of this.articles.values()) if (a.feature && a.file) a.named ? named++ : unnamed++;
    return { named, unnamed };
  }

  private byFeature?: Map<string, Article>;

  /** The article about a map feature. */
  forFeature(fid: string): Article | undefined {
    if (!this.byFeature) {
      this.byFeature = new Map();
      for (const b of this.articles.values()) if (b.feature) this.byFeature.set(b.feature.id, b);
    }
    return this.byFeature.get(fid) ?? this.articles.get(fid);
  }

  /** Where an article's feature lies, for the subtitle and list rows. */
  where(a: Article): string {
    const f = a.feature;
    if (!f) return a.type;
    const loc = fmtLL(f.anchor[1], f.anchor[0]);
    return a.type && a.type !== a.title ? `${a.type} · ${loc}` : loc;
  }

  editUrl(a: Article): string {
    if (a.file) return `https://github.com/${REPO}/edit/${BRANCH}/${a.file}`;
    const f = a.feature!;
    const dir = f.cat === "poi" ? "geography/points-of-interest" : "geography/other";
    const content = `---\nid: ${a.id}\ntitle: ${a.title}\ntype: ${a.type}\nfeature: ${a.id}\n---\n${a.body}\n`;
    return `https://github.com/${REPO}/new/${BRANCH}/encyclopedia/${dir}?filename=${encodeURIComponent(a.id + ".md")}&value=${encodeURIComponent(content)}`;
  }

  html(a: Article): string {
    const md = a.body.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (_, id: string, text?: string) => {
      const t = this.get(id.trim());
      const label = text ?? t?.title ?? id;
      return t ? `<a href="#/a/${encodeURIComponent(id.trim())}" data-wiki="${id.trim()}">${label}</a>` : `<span class="missing">${label}</span>`;
    });
    let out = marked.parse(md, { async: false }) as string;
    out = out.replace(/<img([^>]*?)src="([^"]+)"/g, (m, pre, src) => {
      const u = imageUrl(src);
      return u ? `<img${pre}src="${u}"` : m;
    });
    return out;
  }

  search(q: string, limit = 80): Article[] {
    const terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) return [];
    const res: [number, Article][] = [];
    for (const a of this.articles.values()) {
      if (!this.visible(a)) continue;
      let s = 0;
      let ok = true;
      for (const t of terms) {
        const i = a.search.indexOf(t);
        if (i < 0) { ok = false; break; }
        const tl = a.title.toLowerCase();
        s += tl === t ? 6 : tl.startsWith(t) ? 4 : tl.includes(t) ? 3 : a.type.toLowerCase().includes(t) ? 2 : 1;
      }
      if (!ok) continue;
      s += (a.feature?.rank ?? 0.9) + (a.auto ? 0 : 0.5);
      res.push([s, a]);
    }
    res.sort((x, y) => y[0] - x[0]);
    return res.slice(0, limit).map((r) => r[1]);
  }

  bySection(): Map<string, Article[]> {
    const m = new Map<string, Article[]>();
    for (const a of this.articles.values()) {
      if (!this.visible(a)) continue;
      if (!m.has(a.section)) m.set(a.section, []);
      m.get(a.section)!.push(a);
    }
    for (const list of m.values())
      list.sort((x, y) => (x.section === "world" ? x.title.localeCompare(y.title) : (y.feature?.rank ?? 0) - (x.feature?.rank ?? 0)));
    return m;
  }

  /** Nearest named (non-POI) features to an article's feature. */
  nearby(a: Article, n = 6): Article[] {
    const f = a.feature;
    if (!f) return [];
    const toV = (lon: number, lat: number) => {
      const p = lat * Math.PI / 180, l = lon * Math.PI / 180;
      return [Math.cos(p) * Math.cos(l), Math.cos(p) * Math.sin(l), Math.sin(p)];
    };
    const v = toV(f.anchor[0], f.anchor[1]);
    const out: [number, Article][] = [];
    for (const b of this.articles.values()) {
      const g = b.feature;
      if (!g || !this.visible(b) || g.id === f.id || g.cat === "poi" || g.kind === "continent" || g.kind === "ocean") continue;
      const w = toV(g.anchor[0], g.anchor[1]);
      const d = Math.acos(Math.min(1, v[0] * w[0] + v[1] * w[1] + v[2] * w[2]));
      if (d < 0.25) out.push([d - 0.05 * g.rank, b]);
    }
    out.sort((x, y) => x[0] - y[0]);
    return out.slice(0, n).map((x) => x[1]);
  }
}

function autoBody(f: GFeature): string {
  const at = fmtLL(f.anchor[1], f.anchor[0]);
  const F = f.facts || {};
  switch (f.kind) {
    case "waterfall": return `A waterfall at ${at}${F.Drop ? ` with a drop of ${F.Drop}` : ""}${F.Flow ? `, carrying about ${F.Flow}` : ""}.`;
    case "cataract": return `A stretch of rapids and cataracts at ${at}${F.Flow ? `, where about ${F.Flow} pours over a rocky bed` : ""}.`;
    case "hot springs": return `A field of hot springs and geysers at ${at}.`;
    case "karst spring": return `A large karst spring at ${at}, where water from the limestone country returns to the surface${F.Flow ? ` (about ${F.Flow})` : ""}.`;
    case "sinking river": return `A river that sinks into the limestone at ${at} and flows on underground.`;
    case "oasis": return `An oasis at ${at}: groundwater reaches the surface here in otherwise dry country.`;
    default: return `${f.type} at ${at}.`;
  }
}
