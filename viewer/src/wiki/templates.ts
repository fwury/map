// Templates for new encyclopedia entries made from the map (editing mode).
// A template gives the entry's map symbol, the folder its file goes in, the
// fact fields in its front matter, and the headings of its starter article.
//
// Front matter of an entry made this way:
//   ---
//   id: amberhold
//   title: Amberhold
//   type: City
//   template: city
//   lat: 12.345            (point entries)
//   lon: -45.678
//   path: [[lon,lat],...]  (route entries)
//   stops: [id, id]        (route entries: places the route links)
//   population:            (template fields; blank ones are not shown)
//   ---

export type Where = "point" | "route" | "none";

export interface Template {
  key: string;
  label: string;          // shown as the article type
  group: string;
  where: Where;
  icon: [string, string]; // [circle colour, glyph] for points; [line colour, dash] for routes
  folder: string;         // under encyclopedia/
  section: string;        // encyclopedia sidebar section
  rank: number;           // map importance 0..1 (points show from further out when higher)
  fields: [string, string][];
  sections: string[];
  intro: string;
}

const LORE = "#c08a5a", SETTLE = "#56606e", SACRED = "#b0862e", PAST = "#7d6b5d", MAGIC = "#a061e8", NAT = "#3d9a6b", PEOPLE = "#5e7cf0";

const T = (key: string, label: string, group: string, where: Where, icon: [string, string], folder: string,
  section: string, rank: number, fields: [string, string][], sections: string[], intro: string): Template =>
  ({ key, label, group, where, icon, folder, section, rank, fields, sections, intro });

const SETTLEMENT_FIELDS: [string, string][] = [["population", "Population"], ["founded", "Founded"], ["realm", "Realm"], ["ruler", "Ruler"], ["peoples", "Peoples"]];
const SETTLEMENT_SECTIONS = ["Geography", "History", "Government", "Economy", "Culture and people", "Landmarks"];

export const TEMPLATES: Template[] = [
  // settlements
  T("city", "City", "Settlements", "point", [SETTLE, "city"], "places/settlements", "settlements", 0.78, SETTLEMENT_FIELDS, SETTLEMENT_SECTIONS,
    "{name} is a city"),
  T("town", "Town", "Settlements", "point", [SETTLE, "town"], "places/settlements", "settlements", 0.6, SETTLEMENT_FIELDS, SETTLEMENT_SECTIONS,
    "{name} is a town"),
  T("village", "Village", "Settlements", "point", [SETTLE, "dot"], "places/settlements", "settlements", 0.42, SETTLEMENT_FIELDS,
    ["Geography", "History", "People and livelihood"], "{name} is a village"),
  T("port", "Port", "Settlements", "point", [SETTLE, "anchor"], "places/settlements", "settlements", 0.6, SETTLEMENT_FIELDS,
    [...SETTLEMENT_SECTIONS.slice(0, 3), "Harbour and trade", "Culture and people"], "{name} is a port"),
  T("fortress", "Fortress", "Settlements", "point", [SETTLE, "fort"], "places/settlements", "settlements", 0.55,
    [["built", "Built"], ["held-by", "Held by"], ["garrison", "Garrison"]], ["Site", "History", "Defences", "Garrison"], "{name} is a fortress"),
  T("outpost", "Outpost", "Settlements", "point", [SETTLE, "fort"], "places/settlements", "settlements", 0.4,
    [["held-by", "Held by"], ["purpose", "Purpose"]], ["Site", "History"], "{name} is an outpost"),
  // sacred places
  T("temple", "Temple", "Sacred places", "point", [SACRED, "temple"], "places/sacred", "sites", 0.5,
    [["dedicated-to", "Dedicated to"], ["built", "Built"], ["faith", "Faith"]], ["Site", "History", "Worship", "Architecture"], "{name} is a temple"),
  T("shrine", "Shrine", "Sacred places", "point", [SACRED, "temple"], "places/sacred", "sites", 0.4,
    [["dedicated-to", "Dedicated to"], ["faith", "Faith"]], ["Site", "Worship", "Legends"], "{name} is a shrine"),
  T("monastery", "Monastery", "Sacred places", "point", [SACRED, "temple"], "places/sacred", "sites", 0.45,
    [["order", "Order"], ["founded", "Founded"], ["faith", "Faith"]], ["Site", "History", "The order", "Daily life"], "{name} is a monastery"),
  T("holy-site", "Holy site", "Sacred places", "point", [SACRED, "star"], "places/sacred", "sites", 0.5,
    [["revered-by", "Revered by"]], ["Site", "Significance", "Pilgrimage", "Legends"], "{name} is a holy site"),
  // the past
  T("ruin", "Ruin", "History", "point", [PAST, "ruin"], "places/history", "sites", 0.45,
    [["built-by", "Built by"], ["abandoned", "Abandoned"]], ["Site", "History", "What remains", "Legends"], "{name} is a ruin"),
  T("battlefield", "Battlefield", "History", "point", [PAST, "swords"], "places/history", "sites", 0.45,
    [["battle", "Battle"], ["date", "Date"], ["sides", "Sides"]], ["Site", "The battle", "Aftermath", "Today"], "{name} is a battlefield"),
  T("tomb", "Tomb", "History", "point", [PAST, "tomb"], "places/history", "sites", 0.4,
    [["resting", "Resting place of"], ["built", "Built"]], ["Site", "History", "Interior", "Legends"], "{name} is a tomb"),
  T("monument", "Monument", "History", "point", [PAST, "obelisk"], "places/history", "sites", 0.4,
    [["commemorates", "Commemorates"], ["built", "Built"]], ["Site", "History", "Description"], "{name} is a monument"),
  // magical places
  T("godfall", "Godfall", "Magical places", "point", [MAGIC, "star"], "places/magical", "magical", 0.6,
    [["power", "Power"], ["fell", "Fell"]], ["Site", "The fall", "The released pattern", "Effects on the land", "Today"], "{name} is a godfall"),
  T("magical-place", "Magical place", "Magical places", "point", [MAGIC, "star"], "places/magical", "magical", 0.5,
    [["cause", "Cause"]], ["Description", "Cause", "Life and use", "Legends"], "{name} is a magical place"),
  T("bright-spring", "Bright spring", "Magical places", "point", [MAGIC, "drop"], "places/magical", "magical", 0.5,
    [], ["Description", "Effects", "Life and use"], "{name} is a bright spring"),
  // natural features
  T("peak", "Mountain", "Natural features", "point", [NAT, "peak"], "places/natural", "poi", 0.5,
    [["elevation", "Elevation"], ["range", "Range"]], ["Geography", "Ascent", "Legends"], "{name} is a mountain"),
  T("cave", "Cave", "Natural features", "point", [NAT, "cave"], "places/natural", "poi", 0.4,
    [["length", "Length"]], ["Description", "Exploration", "Legends"], "{name} is a cave"),
  T("spring", "Spring", "Natural features", "point", [NAT, "drop"], "places/natural", "poi", 0.35,
    [], ["Description", "Use"], "{name} is a spring"),
  T("waterfall", "Waterfall", "Natural features", "point", [NAT, "falls"], "places/natural", "poi", 0.4,
    [["drop", "Drop"]], ["Description", "Legends"], "{name} is a waterfall"),
  T("lake", "Lake", "Natural features", "point", [NAT, "drop"], "places/natural", "poi", 0.45,
    [["area", "Area"]], ["Geography", "Life", "Use"], "{name} is a lake"),
  T("forest", "Forest", "Natural features", "point", [NAT, "tree"], "places/natural", "poi", 0.45,
    [["area", "Area"]], ["Geography", "Life", "Use"], "{name} is a forest"),
  T("natural-feature", "Natural feature", "Natural features", "point", [NAT, "dot"], "places/natural", "poi", 0.4,
    [], ["Description", "Legends"], "{name} is a natural feature"),
  T("place", "Place", "Natural features", "point", ["#8e8e93", "dot"], "places/other", "poi", 0.4,
    [], ["Description"], "{name} is a place"),
  // routes
  T("road", "Road", "Routes", "route", ["#e2bf85", "solid"], "routes", "routes", 0.5,
    [["built", "Built"], ["length", "Length"]], ["Route", "History", "Travel"], "{name} is a road"),
  T("trade-route", "Trade route", "Routes", "route", ["#f4c34d", "dash"], "routes", "routes", 0.55,
    [["goods", "Goods"], ["length", "Length"]], ["Route", "Goods", "History", "Hazards"], "{name} is a trade route"),
  T("sea-route", "Sea route", "Routes", "route", ["#9ed3ff", "dot"], "routes", "routes", 0.5,
    [["goods", "Goods"], ["length", "Length"]], ["Route", "Ports", "Seasons and winds", "Hazards"], "{name} is a sea route"),
  T("trail", "Trail", "Routes", "route", ["#d6c9b4", "dot"], "routes", "routes", 0.35,
    [["length", "Length"]], ["Route", "Travel"], "{name} is a trail"),
  T("pilgrim-route", "Pilgrim route", "Routes", "route", ["#d9a8ff", "dash"], "routes", "routes", 0.45,
    [["destination", "Destination"]], ["Route", "Stations", "Customs"], "{name} is a pilgrim route"),
  T("border", "Border", "Routes", "route", ["#ff7a7a", "dashdot"], "routes", "routes", 0.45,
    [["between", "Between"]], ["Course", "History"], "{name} is a border"),
  // entries without a place on the map
  T("person", "Person", "Other entries", "none", [PEOPLE, "dot"], "people", "people", 0,
    [["born", "Born"], ["died", "Died"], ["known-for", "Known for"]], ["Early life", "Career", "Legacy"], "{name} was"),
  T("people", "People", "Other entries", "none", [PEOPLE, "dot"], "peoples", "people", 0,
    [["homeland", "Homeland"], ["language", "Language"]], ["Origins", "Society", "Beliefs", "Customs"], "The {name} are"),
  T("realm", "Realm", "Other entries", "none", [PEOPLE, "dot"], "realms", "people", 0,
    [["capital", "Capital"], ["ruler", "Ruler"], ["founded", "Founded"]], ["Geography", "History", "Government", "Economy"], "{name} is a realm"),
  T("faith", "Faith", "Other entries", "none", [SACRED, "star"], "faiths", "people", 0,
    [["founded", "Founded"]], ["Beliefs", "Practice", "History"], "{name} is a faith"),
  T("event", "Event", "Other entries", "none", [PAST, "dot"], "history", "people", 0,
    [["date", "Date"], ["place", "Place"]], ["Background", "Events", "Aftermath"], "{name} was"),
  T("species", "Species", "Other entries", "none", [PEOPLE, "dot"], "peoples/species", "people", 0,
    [["homelands", "Homelands"], ["lifespan", "Lifespan"], ["niche", "At home in"]], ["Description", "Origins", "Way of life", "Relations with others"], "The {name} are"),
  T("language", "Language", "Lore", "none", [LORE, "dot"], "lore/languages", "lore", 0,
    [["spoken-by", "Spoken by"], ["script", "Script"]], ["History", "Grammar and sound", "Writing", "Words"], "{name} is a language"),
  T("power", "Power", "Lore", "none", [MAGIC, "star"], "lore/powers", "lore", 0,
    [["domain", "Domain"], ["worshipped-by", "Worshipped by"]], ["Nature", "Worship", "Legends"], "{name} is a power"),
  T("creature", "Creature", "Lore", "none", [NAT, "dot"], "lore/creatures", "lore", 0,
    [["habitat", "Habitat"]], ["Description", "Habits", "In lore"], "The {name} is a creature"),
  T("artifact", "Artifact", "Lore", "none", [PAST, "star"], "lore/artifacts", "lore", 0,
    [["made-by", "Made by"], ["held-by", "Held by"]], ["Description", "History", "Powers"], "The {name} is"),
  T("organization", "Organization", "Lore", "none", [PEOPLE, "dot"], "lore/organizations", "lore", 0,
    [["founded", "Founded"], ["seat", "Seat"], ["leader", "Leader"]], ["History", "Structure", "Aims"], "The {name} is"),
  T("article", "Article", "Other entries", "none", ["#8e8e93", "dot"], "other", "other", 0,
    [], [], "{name}"),
];

export const TEMPLATE = new Map(TEMPLATES.map((t) => [t.key, t]));

export const slugify = (s: string) =>
  s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "entry";

export interface Draft {
  id: string;
  title: string;
  template: string;
  lat?: number;
  lon?: number;
  path?: [number, number][];
  stops?: string[];
  created: string;
}

/** Markdown file (front matter + starter text) for a new entry. */
export function entryFile(d: Draft): string {
  const t = TEMPLATE.get(d.template)!;
  const fm = ["---", `id: ${d.id}`, `title: ${d.title}`, `type: ${t.label}`, `template: ${t.key}`];
  if (d.lat !== undefined && d.lon !== undefined) fm.push(`lat: ${d.lat.toFixed(4)}`, `lon: ${d.lon.toFixed(4)}`);
  if (d.path) fm.push(`path: ${JSON.stringify(d.path.map(([a, b]) => [+a.toFixed(4), +b.toFixed(4)]))}`);
  if (d.stops?.length) fm.push(`stops: [${d.stops.join(", ")}]`);
  for (const [k] of t.fields) fm.push(`${k}: `);
  fm.push("---", "");
  const intro = t.intro === "{name}" ? "" : `${t.intro.replace("{name}", d.title)} …`;
  const body = [intro, "", ...t.sections.flatMap((s) => [`## ${s}`, "", ""])];
  return fm.join("\n") + body.join("\n");
}

/** Great-circle points every ~step km between the route's clicked points. */
export function densify(path: [number, number][], radiusKm: number, stepKm = 25): [number, number][] {
  const v = ([lo, la]: [number, number]) => {
    const p = la * Math.PI / 180, l = lo * Math.PI / 180;
    return [Math.cos(p) * Math.cos(l), Math.cos(p) * Math.sin(l), Math.sin(p)];
  };
  const out: [number, number][] = [];
  for (let i = 0; i < path.length - 1; i++) {
    const a = v(path[i]), b = v(path[i + 1]);
    const ang = Math.acos(Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]));
    const n = Math.max(1, Math.min(200, Math.ceil(ang * radiusKm / stepKm)));
    for (let k = 0; k < n; k++) {
      const t = k / n;
      const s = Math.sin(ang) || 1;
      const wa = ang ? Math.sin((1 - t) * ang) / s : 1 - t, wb = ang ? Math.sin(t * ang) / s : t;
      const x = wa * a[0] + wb * b[0], y = wa * a[1] + wb * b[1], z = wa * a[2] + wb * b[2];
      out.push([Math.atan2(y, x) * 180 / Math.PI, Math.atan2(z, Math.hypot(x, y)) * 180 / Math.PI]);
    }
  }
  out.push(path[path.length - 1]);
  return out;
}

export function pathKm(path: [number, number][], radiusKm: number): number {
  let L = 0;
  for (let i = 1; i < path.length; i++) {
    const [lo0, la0] = path[i - 1], [lo1, la1] = path[i];
    const p0 = la0 * Math.PI / 180, p1 = la1 * Math.PI / 180, dl = (lo1 - lo0) * Math.PI / 180;
    L += radiusKm * Math.acos(Math.min(1, Math.sin(p0) * Math.sin(p1) + Math.cos(p0) * Math.cos(p1) * Math.cos(dl)));
  }
  return L;
}
