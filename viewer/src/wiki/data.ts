// The world encyclopedia: Markdown articles from /encyclopedia (bundled at build
// time) joined to the map's gazetteer features (labels and points of interest).
import { TEMPLATE, densify, entryFile, pathKm, type Draft } from "./templates";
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
  rid?: number;            // river: its id in the river vectors (labels follow the drawn channel)
  len_km?: number;
  area_km2?: number;
  width_km?: number;
  bbox?: [number, number, number, number];
  facts: Record<string, string>;
  thumb?: boolean;
  parent?: string;
  elev_m?: number;
  group?: string;          // Stage 8 places: landscape | human | magic | author (already named)
  section?: string;        // author entries: their encyclopedia section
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
  draft?: boolean;         // made on the map, kept in this browser until its file exists
  template?: string;
  raw?: string;            // the file as it is in the repository
  common?: boolean;        // a common noun ("scaled people"): lower case in running text
}

/** An article being edited in this browser: the whole file (front matter + body). */
export interface LocalEdit { text: string; saved: string; base: string }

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
  ["settlements", "Settlements"],
  ["sites", "Sacred & historic sites"],
  ["routes", "Routes & borders"],
  ["people", "Peoples, realms & history"],
  ["lore", "Lore & culture"],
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
  city: "settlements", town: "settlements",
};

const GROUP_SECTION: Record<string, string> = { landscape: "wonders", magic: "magical", human: "shaped" };
function sectionOf(f: GFeature): string {
  return f.section ?? (f.group && GROUP_SECTION[f.group]) ?? KIND_SECTION[f.kind] ?? (f.cat === "poi" ? "poi" : "other");
}

export function frontMatter(src: string): [Record<string, string>, string] {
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
const DRAFT_KEY = "worldmap.drafts";
const EDITS_KEY = "worldmap.edits";
const SECTION_KEYS = new Set(SECTIONS.map(([k]) => k));

const num = (v: string | undefined) => (v === undefined || v.trim() === "" || isNaN(+v) ? undefined : +v);
function parseList(v: string | undefined): string[] {
  return (v || "").replace(/^\[|\]$/g, "").split(",").map((x) => x.trim()).filter(Boolean);
}

/** Map features that are labelled on the map but get no article (ice sheets are named
 *  on the map; an article on each said nothing worth reading). */
const NO_ARTICLE = new Set(["ice-sheet", "ice-cap"]);

export class Wiki {
  articles = new Map<string, Article>();
  /** feature ids whose article is in encyclopedia/trash: hidden everywhere */
  trashed = new Set<string>();
  /** editing mode: also show the features still under their placeholder name */
  editing = localStorage.getItem(EDIT_KEY) === "1";
  onChange: () => void = () => {};
  features = new Map<string, GFeature>();
  children = new Map<string, GFeature[]>();

  /** author entries added or removed (labels re-read the feature list) */
  onFeatures: () => void = () => {};

  constructor(allFeats: GFeature[], private dataUrl: string, private radiusKm = 7645) {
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
      let feature = this.features.get(fm.feature || id);
      // an entry made on the map: its place comes from its own front matter
      if (!feature && fm.template && TEMPLATE.has(fm.template)) {
        const g = this.authorFeature({
          id, title: fm.title || id, template: fm.template, lat: num(fm.lat), lon: num(fm.lon),
          path: fm.path ? safeJSON(fm.path) : undefined, stops: parseList(fm.stops), created: "",
        }, fm);
        if (g) { feature = g; this.feats.push(g); this.features.set(g.id, g); }
      }
      let section = file.startsWith("encyclopedia/world/") ? "world"
        : feature ? sectionOf(feature) : "other";
      if (!feature && fm.template && TEMPLATE.has(fm.template)) section = TEMPLATE.get(fm.template)!.section;
      if (fm.section && SECTION_KEYS.has(fm.section)) section = fm.section;
      const aliases = (fm.aliases || "").replace(/^\[|\]$/g, "").split(",").map((s) => s.trim()).filter(Boolean);
      this.add({
        id, title: fm.title || feature?.name || id, type: fm.type || feature?.type || "", body, file, feature,
        image: imageUrl(fm.image) ?? (feature?.thumb ? `${dataUrl}thumbs/${feature.id}.jpg` : undefined),
        aliases, section, search: "", raw: src,
        named: !feature || !!feature.group || (fm.title ?? feature.name) !== feature.name, template: fm.template,
        common: fm.common ? /^(true|yes)$/i.test(fm.common) : fm.template === "species" || fm.template === "creature",
      });
    }
    const covered = new Set<string>();
    for (const a of this.articles.values()) if (a.feature) covered.add(a.feature.id);
    // every map feature without an article still opens one, written from the data
    for (const f of feats) {
      if (this.articles.has(f.id) || covered.has(f.id) || NO_ARTICLE.has(f.kind)) continue;
      this.add({
        id: f.id, title: f.name, type: f.type, body: autoBody(f), feature: f, auto: true, aliases: [],
        image: f.thumb ? `${dataUrl}thumbs/${f.id}.jpg` : undefined,
        section: sectionOf(f), search: "", named: !!f.group,
      });
    }
    // entries made on the map in this browser whose files don't exist yet
    const keep = this.loadDrafts().filter((d) => !this.articles.has(d.id));
    for (const d of keep) this.addDraftArticle(d);
    this.saveDrafts(keep);
    // edits made here that the repository has caught up with are done
    const ed = this.loadEdits();
    for (const [id, e] of Object.entries(ed)) {
      const a = this.articles.get(id);
      if (!a || (a.raw !== undefined && norm(a.raw) === norm(e.text))) delete ed[id];
    }
    localStorage.setItem(EDITS_KEY, JSON.stringify(ed));
  }

  // ---- editing in the browser ---------------------------------------------
  private loadEdits(): Record<string, LocalEdit> {
    try { return JSON.parse(localStorage.getItem(EDITS_KEY) || "{}"); } catch { return {}; }
  }
  /** This browser's unpublished version of an article, if any. */
  localEdit(id: string): LocalEdit | undefined { return this.loadEdits()[id]; }
  saveEdit(id: string, text: string) {
    const ed = this.loadEdits();
    const base = ed[id]?.base ?? this.sourceOf(this.articles.get(id)!);
    if (norm(text) === norm(base)) delete ed[id];
    else ed[id] = { text, saved: new Date().toISOString(), base };
    localStorage.setItem(EDITS_KEY, JSON.stringify(ed));
    this.names = undefined;
    this.onChange();
  }
  dropEdit(id: string) {
    const ed = this.loadEdits();
    delete ed[id];
    localStorage.setItem(EDITS_KEY, JSON.stringify(ed));
    this.names = undefined;
    this.onChange();
  }

  /** The article as this browser shows it: with its local edit applied. */
  view(a: Article): { title: string; type: string; body: string; image?: string; edited: boolean } {
    const e = this.localEdit(a.id);
    if (!e) return { title: a.title, type: a.type, body: a.body, image: a.image, edited: false };
    const [fm, body] = frontMatter(e.text);
    return { title: fm.title || a.title, type: fm.type || a.type, body, image: imageUrl(fm.image) ?? a.image, edited: true };
  }

  /** The whole file an article starts from in the editor. */
  sourceOf(a: Article): string {
    if (a.raw !== undefined) return a.raw;
    if (a.draft) {
      const d = this.draftOf(a.id);
      if (d) return entryFile(d);
    }
    const fid = a.feature?.id ?? a.id;
    return `---\nid: ${a.id}\ntitle: ${a.title}\ntype: ${a.type}\n${a.feature ? `feature: ${fid}\n` : ""}---\n${a.body}\n`;
  }

  /** Where the article's file is (or goes) in the repository. */
  target(a: Article): { path: string; isNew: boolean } {
    if (a.file) return { path: a.file, isNew: false };
    if (a.draft || a.template) {
      const t = TEMPLATE.get(a.template!)!;
      return { path: `encyclopedia/${t.folder}/${a.id}.md`, isNew: true };
    }
    const f = a.feature;
    const dir = !f ? "other" : f.kind === "city" || f.kind === "town" ? "places/settlements"
      : f.cat === "poi" ? "geography/points-of-interest" : "geography/other";
    return { path: `encyclopedia/${dir}/${a.id}.md`, isNew: true };
  }

  /** GitHub page to commit a file: the editor for an existing one, the new-file form
   *  (pre-filled when the text is short enough for a link) for a new one. */
  githubUrl(a: Article, text?: string): { url: string; prefilled: boolean } {
    const { path, isNew } = this.target(a);
    if (!isNew) return { url: `https://github.com/${REPO}/edit/${BRANCH}/${path}`, prefilled: false };
    const dir = path.slice(0, path.lastIndexOf("/")), name = path.slice(path.lastIndexOf("/") + 1);
    const base = `https://github.com/${REPO}/new/${BRANCH}/${dir}?filename=${encodeURIComponent(name)}`;
    const v = text !== undefined ? encodeURIComponent(text) : "";
    return v && v.length < 7000 ? { url: `${base}&value=${v}`, prefilled: true } : { url: base, prefilled: false };
  }

  /** Map feature for an entry made on the map (a point or a route). */
  private authorFeature(d: Draft, fm: Record<string, string> = {}): GFeature | undefined {
    const t = TEMPLATE.get(d.template);
    if (!t || t.where === "none") return undefined;
    const facts: Record<string, string> = {};
    for (const [k, label] of t.fields) if (fm[k]?.trim()) facts[label] = fm[k].trim();
    const base = { id: d.id, kind: t.key, name: d.title, type: fm.type || t.label, rank: t.rank, group: "author", section: t.section };
    if (t.where === "route") {
      const p = d.path?.filter((q) => Array.isArray(q) && q.length === 2) as [number, number][] | undefined;
      if (!p || p.length < 2) return undefined;
      const L = pathKm(p, this.radiusKm);
      if (!facts.Length) facts.Length = `~${Math.round(L).toLocaleString()} km`;
      d.stops?.forEach((s, i) => (facts[i === 0 ? "From" : i === d.stops!.length - 1 ? "To" : `Via ${i}`] = s));
      const dense = densify(p, this.radiusKm);
      const mid = dense[dense.length >> 1];
      let lo0 = 180, lo1 = -180, la0 = 90, la1 = -90;
      for (const [lo, la] of p) { lo0 = Math.min(lo0, lo); lo1 = Math.max(lo1, lo); la0 = Math.min(la0, la); la1 = Math.max(la1, la); }
      return { ...base, cat: "route", anchor: mid, path: dense, len_km: Math.round(L), width_km: 0, bbox: [lo0, la0, lo1, la1], facts };
    }
    if (d.lat === undefined || d.lon === undefined) return undefined;
    return { ...base, cat: "poi", anchor: [d.lon, d.lat], facts };
  }

  private loadDrafts(): Draft[] {
    try { return JSON.parse(localStorage.getItem(DRAFT_KEY) || "[]"); } catch { return []; }
  }
  private saveDrafts(ds: Draft[]) { localStorage.setItem(DRAFT_KEY, JSON.stringify(ds)); }

  private addDraftArticle(d: Draft): Article {
    const t = TEMPLATE.get(d.template)!;
    const f = this.authorFeature(d);
    if (f) { this.feats.push(f); this.features.set(f.id, f); }
    const file = entryFile(d);
    const a: Article = {
      id: d.id, title: d.title, type: t.label, body: file.replace(/^---[\s\S]*?---\n/, ""), feature: f, aliases: [],
      section: t.section, search: "", named: true, draft: true, template: t.key,
    };
    this.add(a);
    this.byFeature = undefined;
    return a;
  }

  /** A free id for a new entry. */
  freeId(title: string, slug: (s: string) => string): string {
    const b = slug(title);
    let id = b, i = 2;
    while (this.articles.has(id) || this.features.has(id)) id = `${b}-${i++}`;
    return id;
  }

  /** Start a new entry from the map; kept in this browser until its file is in the repository. */
  addDraft(d: Draft): Article {
    const a = this.addDraftArticle(d);
    this.saveDrafts([...this.loadDrafts().filter((x) => x.id !== d.id), d]);
    this.onFeatures();
    this.onChange();
    return a;
  }

  discardDraft(id: string) {
    this.saveDrafts(this.loadDrafts().filter((x) => x.id !== id));
    this.articles.delete(id);
    this.features.delete(id);
    this.feats = this.feats.filter((f) => f.id !== id);
    this.byFeature = undefined;
    this.onFeatures();
    this.onChange();
  }

  draftOf(id: string): Draft | undefined { return this.loadDrafts().find((d) => d.id === id); }

  private add(a: Article) {
    const loc = a.feature ? fmtLL(a.feature.anchor[1], a.feature.anchor[0]) : "";
    a.search = [a.title, a.type, a.aliases.join(" "), loc, a.body.slice(0, 600)].join(" ").toLowerCase();
    this.articles.set(a.id, a);
    this.names = undefined;
  }

  /** Lower-case titles and aliases to articles, for links written by name. */
  private names?: Map<string, Article>;
  /** The article a link points at: its id, or else (for [[Some Title]]) its title or an alias. */
  resolve(ref: string): Article | undefined {
    const k = ref.trim();
    const a = this.articles.get(k);
    if (a) return a;
    if (!this.names) {
      this.names = new Map();
      // real articles win over generated ones; titles over aliases
      const all = [...this.articles.values()].sort((x, y) => Number(!!x.auto) - Number(!!y.auto));
      for (const x of all) for (const n of x.aliases) if (!this.names.has(n.toLowerCase())) this.names.set(n.toLowerCase(), x);
      for (const x of all.reverse()) this.names.set(this.view(x).title.toLowerCase(), x);
    }
    return this.names.get(k.toLowerCase());
  }

  /** The text a bare [[id]] link shows: the article's current title, capitalised for its
   *  place in the sentence. Common nouns go lower case mid-sentence; names keep theirs. */
  linkText(a: Article, startsSentence: boolean): string {
    const t = this.view(a).title;
    if (startsSentence) return t.charAt(0).toUpperCase() + t.slice(1);
    if (a.common && !/^.[A-Z]/.test(t)) return t.charAt(0).toLowerCase() + t.slice(1);
    return t;
  }

  /** Rewrites links written by name ([[Scaled people]]) to ids ([[scaled-people]]), so that
   *  they keep working when the article is renamed. Link text that only repeats the title
   *  (in any capitalisation) is dropped too: the link then always shows the current title. */
  canonicalLinks(md: string): string {
    return md.replace(LINK, (m, ref: string, text: string | undefined, trail: string) => {
      const a = this.resolve(ref);
      if (!a) return m;
      const title = this.view(a).title.toLowerCase();
      const t = text?.trim().toLowerCase();
      if (t !== undefined && t !== title) return `[[${a.id}|${text}]]${trail}`;
      return `[[${a.id}]]${trail}`;
    });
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
    if (!a) {
      // map-only features (ice sheets): labelled, but with no article to open
      const f = this.features.get(fid);
      return f && NO_ARTICLE.has(f.kind) && this.editing ? f.name : null;
    }
    return this.visible(a) ? this.view(a).title : null;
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

  html(a: Article): string { return this.htmlOf(this.view(a).body); }

  /** Markdown (with [[id]] and [[id|text]] links between articles) to HTML. A bare [[id]]
   *  shows the article's current title, so renaming an article renames every link to it;
   *  letters straight after a link join it ([[id]]s for a plural). */
  htmlOf(src: string): string {
    const md = src.replace(LINK, (_m, ref: string, text: string | undefined, trail: string, off: number) => {
      const t = this.resolve(ref);
      const label = (text ?? (t ? this.linkText(t, sentenceStart(src, off)) : ref.trim())) + trail;
      return t ? `<a href="#/a/${encodeURIComponent(t.id)}" data-wiki="${t.id}">${label}</a>` : `<span class="missing">${label}</span>`;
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

const norm = (s: string) => s.replace(/\r\n/g, "\n").trim();

function safeJSON(s: string): any {
  try { return JSON.parse(s); } catch { return undefined; }
}

/** [[ref]] or [[ref|text]], and any lower-case letters right after it (a plural ending). */
const LINK = /\[\[([^\]|\n]+)(?:\|([^\]\n]*))?\]\]([a-z]*)/g;

/** Does a link at this offset of the Markdown begin a sentence (or a heading, list item,
 *  table cell or paragraph)? */
function sentenceStart(src: string, off: number): boolean {
  const lineStart = src.lastIndexOf("\n", off - 1) + 1;
  let before = src.slice(lineStart, off);
  const strip = (s: string) => s.replace(/[\s*_(\[\"'“‘>]+$/, "");
  before = strip(before);
  if (/^\s*(#+|[-+*]|\d+[.)]|>)?$/.test(before)) {
    // nothing before it on this line: a new block, or a wrapped line of a paragraph
    if (/^\s*(#+|[-+*]|\d+[.)]|>|\|)/.test(src.slice(lineStart, off))) return true;
    const prevEnd = lineStart - 1;
    const prev = src.slice(src.lastIndexOf("\n", prevEnd - 1) + 1, Math.max(prevEnd, 0));
    if (lineStart === 0 || !prev.trim()) return true;
    before = strip(prev);
  }
  return /[.!?|]$/.test(before) || /^\s*\|$/.test(before);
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
