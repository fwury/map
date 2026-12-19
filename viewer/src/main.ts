import {
  Cartesian2, Color, Ellipsoid, EllipsoidTerrainProvider, GeographicProjection, GeographicTilingScheme,
  ImageryLayer, Math as CMath, Rectangle, ScreenSpaceEventHandler, ScreenSpaceEventType,
  SingleTileImageryProvider, UrlTemplateImageryProvider, Viewer, Cartographic, Cartesian3,
  CustomDataSource, LabelStyle, PolylineArrowMaterialProperty, DistanceDisplayCondition,
} from "cesium";
import { makeGraticule } from "./graticule";
import { Notes } from "./notes";
import { makeTerrain } from "./terrain";
import { DetailPool } from "./detail/pool";
import { RefinedReliefProvider } from "./detail/provider";
import type { Manifest } from "./types";
import { Wiki, type GFeature, type Article } from "./wiki/data";
import { LabelLayer } from "./wiki/labels";
import { Sidebar, iconCanvas } from "./wiki/sidebar";
import { Editor } from "./wiki/editor";
import { TEMPLATES, slugify, type Template, type Where } from "./wiki/templates";
import "./style.css";

(window as any).CESIUM_BASE_URL = "./cesium/";
const DATA = "./data/";
const $ = <T extends HTMLElement = HTMLElement>(sel: string) => document.querySelector(sel) as T;

async function main() {
  const manifest: Manifest = await (await fetch(DATA + "manifest.json")).json();
  const R = manifest.planet.radius_km * 1000;

  // The planet is a sphere 1.2x Earth's radius: replace Cesium's WGS84 default everywhere.
  const ellipsoid = new Ellipsoid(R, R, R);
  Ellipsoid.default = ellipsoid;
  const tilingScheme = new GeographicTilingScheme({ ellipsoid });

  const terrainSpec = manifest.layers.find((l) => l.kind === "terrain");
  const pool = terrainSpec ? new DetailPool(DATA, terrainSpec.url, terrainSpec.maxZoom ?? 0, R, terrainSpec.lakes, manifest.water, manifest.rivers, manifest.veg) : undefined;
  const traceQueue: [number, number, number, { rid: number; ll: Float32Array }[]][] = [];
  if (pool) pool.onTraces = (l, x, y, tr) => { traceQueue.push([l, x, y, tr]); };
  const terrain = terrainSpec ? makeTerrain(DATA, terrainSpec.url, terrainSpec.maxZoom ?? 0, tilingScheme, pool) : undefined;
  const detailMax = terrainSpec?.detailMaxZoom ?? 13;
  const flat = new EllipsoidTerrainProvider({ ellipsoid });

  const viewer = new Viewer("globe", {
    ellipsoid,
    mapProjection: new GeographicProjection(ellipsoid),
    baseLayer: false,
    terrainProvider: terrain ?? flat,
    animation: false, timeline: false, geocoder: false, baseLayerPicker: false,
    navigationHelpButton: false, fullscreenButton: false, infoBox: false, selectionIndicator: false,
    homeButton: true, sceneModePicker: true, requestRenderMode: true,
  });
  const scene = viewer.scene;
  scene.globe.baseColor = Color.fromCssColorString("#0d2246");
  scene.globe.enableLighting = false;
  scene.globe.maximumScreenSpaceError = 1.5;
  scene.verticalExaggeration = 2;
  (viewer.cesiumWidget.creditContainer as HTMLElement).style.display = "none";

  // ---- plate motions & hotspots (shown with the plates layer) ---------------
  const motion = new CustomDataSource("motion");
  motion.show = false;
  viewer.dataSources.add(motion);
  if (manifest.plates) {
    const pd = await (await fetch(DATA + manifest.plates)).json();
    const K = 22; // km of arrow per mm/yr
    for (const p of pd.plates) {
      const speed = Math.hypot(p.vEast, p.vNorth);
      const Rk = manifest.planet.radius_km;
      const lat2 = p.lat + (p.vNorth * K / Rk) * 180 / Math.PI;
      const lon2 = p.lon + (p.vEast * K / (Rk * Math.max(0.2, Math.cos(p.lat * Math.PI / 180)))) * 180 / Math.PI;
      motion.entities.add({
        polyline: { positions: Cartesian3.fromDegreesArray([p.lon, p.lat, lon2, lat2]), width: p.major ? 14 : 9,
                    material: new PolylineArrowMaterialProperty(Color.WHITE.withAlpha(0.85)) },
      });
      motion.entities.add({
        position: Cartesian3.fromDegrees(p.lon, p.lat),
        label: { text: `Plate ${p.id} · ${speed.toFixed(0)} mm/yr`, font: "12px system-ui, sans-serif",
                 fillColor: Color.WHITE, outlineColor: Color.BLACK, outlineWidth: 3, style: LabelStyle.FILL_AND_OUTLINE,
                 pixelOffset: new Cartesian2(0, 14), disableDepthTestDistance: Number.POSITIVE_INFINITY },
      });
    }
    for (const h of pd.hotspots) {
      motion.entities.add({
        position: Cartesian3.fromDegrees(h.lon, h.lat),
        point: { pixelSize: 9, color: Color.fromCssColorString("#ff4fa0"), outlineColor: Color.BLACK, outlineWidth: 2,
                 disableDepthTestDistance: Number.POSITIVE_INFINITY },
      });
    }
  }

  // ---- imagery layers ------------------------------------------------------
  const layerBox = $("#layers");
  let lastGroup: string | undefined;
  for (const spec of manifest.layers) {
    if (spec.kind === "terrain") continue;
    if (spec.group && spec.group !== lastGroup) {
      const h = document.createElement("div");
      h.className = "layer-group";
      h.textContent = spec.group;
      layerBox.appendChild(h);
    }
    lastGroup = spec.group;
    let layer: ImageryLayer;
    if (spec.kind === "single") {
      const p = await SingleTileImageryProvider.fromUrl(DATA + spec.url, { rectangle: Rectangle.MAX_VALUE, tilingScheme } as any);
      layer = new ImageryLayer(p);
    } else if (spec.refine === "relief" && pool) {
      layer = new ImageryLayer(new RefinedReliefProvider({
        url: DATA + spec.url, tilingScheme, maximumLevel: detailMax, tileWidth: 256, tileHeight: 256,
      }, spec.maxZoom ?? 4, pool));
    } else {
      layer = new ImageryLayer(new UrlTemplateImageryProvider({
        url: DATA + spec.url, tilingScheme, maximumLevel: spec.maxZoom, tileWidth: 256, tileHeight: 256,
      }));
    }
    layer.show = spec.show ?? true;
    layer.alpha = spec.alpha ?? 1;
    viewer.imageryLayers.add(layer);
    const row = document.createElement("div");
    row.className = "layer";
    row.innerHTML = `<label><input type="checkbox" ${layer.show ? "checked" : ""}/> ${spec.name}</label>
      <input type="range" min="0" max="1" step="0.05" value="${layer.alpha}" title="Opacity"/>`;
    if (spec.legend) {
      const lg = document.createElement("div");
      lg.className = "legend";
      lg.hidden = !layer.show;
      lg.innerHTML = spec.legend.map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join("");
      row.appendChild(lg);
    }
    if (spec.choices) {
      // swap the imagery of this one layer when another map is picked
      const sel = document.createElement("select");
      sel.className = "layer-choice";
      sel.innerHTML = spec.choices.map((c, i) =>
        `<option value="${i}" ${c.url === spec.url ? "selected" : ""}>${c.name}${c.pop ? ` (${c.pop >= 1e6 ? (c.pop / 1e6).toFixed(c.pop < 1e7 ? 1 : 0) + " million" : Math.round(c.pop / 1e3) + " thousand"})` : ""}</option>`).join("");
      sel.hidden = !layer.show;
      row.insertBefore(sel, row.children[1]);
      sel.addEventListener("change", () => {
        const c = spec.choices![+sel.value];
        const idx = viewer.imageryLayers.indexOf(layer);
        const nl = new ImageryLayer(new UrlTemplateImageryProvider({
          url: DATA + c.url, tilingScheme, maximumLevel: spec.maxZoom, tileWidth: 256, tileHeight: 256,
        }));
        nl.show = layer.show; nl.alpha = layer.alpha;
        viewer.imageryLayers.remove(layer, true);
        viewer.imageryLayers.add(nl, idx);
        layer = nl;
        scene.requestRender();
      });
    }
    const [cb, op] = row.querySelectorAll("input");
    cb.addEventListener("change", () => {
      layer.show = cb.checked;
      const lg = row.querySelector<HTMLElement>(".legend");
      if (lg) lg.hidden = !cb.checked;
      const sl = row.querySelector<HTMLElement>(".layer-choice");
      if (sl) sl.hidden = !cb.checked;
      if (spec.id === "plates") motion.show = cb.checked;
      scene.requestRender();
    });
    op.addEventListener("input", () => { layer.alpha = +op.value; scene.requestRender(); });
    layerBox.appendChild(row);
  }

  // ---- terrain controls ------------------------------------------------------
  const exag = $<HTMLInputElement>("#exag");
  exag.addEventListener("input", () => {
    scene.verticalExaggeration = +exag.value;
    $("#exag-v").textContent = `${exag.value}×`;
    scene.requestRender();
  });
  $<HTMLInputElement>("#terrain-on").addEventListener("change", (e) => {
    viewer.terrainProvider = (e.target as HTMLInputElement).checked && terrain ? terrain : flat;
  });

  // ---- graticule -----------------------------------------------------------
  const grat = makeGraticule(manifest);
  grat.show = $<HTMLInputElement>("#grat-on").checked;
  viewer.dataSources.add(grat);
  $<HTMLInputElement>("#grat-on").addEventListener("change", (e) => {
    grat.show = (e.target as HTMLInputElement).checked;
    scene.requestRender();
  });

  // ---- inspect grids ---------------------------------------------------------
  const grids: Record<string, { spec: any; data: Int16Array | Uint16Array | Uint8Array | Int8Array }> = {};
  await Promise.all(Object.entries(manifest.inspect).map(async ([k, g]) => {
    const buf = await (await fetch(DATA + g.url)).arrayBuffer();
    grids[k] = { spec: g, data: g.type === "int16" ? new Int16Array(buf) : g.type === "uint16" ? new Uint16Array(buf) : g.type === "int8" ? new Int8Array(buf) : new Uint8Array(buf) };
  }));
  const nearest = (k: string, lat: number, lon: number) => {
    const g = grids[k]; if (!g) return undefined;
    const { width: w, height: h } = g.spec;
    const x = Math.min(w - 1, Math.floor(((lon + 180) / 360) * w));
    const y = Math.min(h - 1, Math.max(0, Math.floor(((90 - lat) / 180) * h)));
    return g.data[y * w + x];
  };
  const ig = manifest.inspect.elevation;
  const elevGrid = grids.elevation.data;
  const elevAt = (lat: number, lon: number) => {
    const x = ((lon + 180) / 360) * ig.width - 0.5;
    const y = ((90 - lat) / 180) * ig.height - 0.5;
    const x0 = Math.floor(x), y0 = Math.max(0, Math.min(ig.height - 2, Math.floor(y)));
    const fx = x - x0, fy = Math.max(0, Math.min(1, y - y0));
    const xa = ((x0 % ig.width) + ig.width) % ig.width, xb = (xa + 1) % ig.width;
    const g = (yy: number, xx: number) => elevGrid[yy * ig.width + xx];
    return (g(y0, xa) * (1 - fx) + g(y0, xb) * fx) * (1 - fy) + (g(y0 + 1, xa) * (1 - fx) + g(y0 + 1, xb) * fx) * fy;
  };

  // ---- peoples at a point (Stage 11: the region's largest groups) ------------
  let peoplesTab: { names: string[]; regions: [number, number][][] } | null = null;
  const peoplesAt = async (lat: number, lon: number): Promise<[string, string][]> => {
    const pm = manifest.peoples;
    if (!pm || !grids[pm.grid]) return [];
    const r = nearest(pm.grid, lat, lon)!;
    if (r === grids[pm.grid].spec.nodata) return [];
    if (!peoplesTab) peoplesTab = await (await fetch(DATA + pm.url)).json();
    const top = peoplesTab!.regions[r];
    if (!top || !top.length) return [];
    return [["Peoples", top.map(([i, pct]) => `${peoplesTab!.names[i]} ${pct >= 1 ? Math.round(pct) : "<1"}%`).join(", ")]];
  };

  // ---- languages at a point (Stage 12: families spoken in the region) ------
  let langTab: { families: string[]; regions: [number, string, number][][] } | null = null;
  const languagesAt = async (lat: number, lon: number): Promise<[string, string][]> => {
    const lm = manifest.languages;
    if (!lm || !grids[lm.grid]) return [];
    const r = nearest(lm.grid, lat, lon)!;
    if (r === grids[lm.grid].spec.nodata) return [];
    if (!langTab) langTab = await (await fetch(DATA + lm.url)).json();
    const top = langTab!.regions[r];
    if (!top || !top.length) return [];
    return [["Languages", top.map(([i, code, pct]) =>
      `${langTab!.families[i]}, branch ${code.split(".").slice(1).join(".")} ${pct >= 1 ? Math.round(pct) : "<1"}%`).join("; ")]];
  };

  // ---- religions at a point (Stage 13: traditions followed in the region) ----
  let religTab: { traditions: string[]; regions: [number, number, string?][][] } | null = null;
  const religionsAt = async (lat: number, lon: number): Promise<[string, string][]> => {
    const rm = manifest.religions;
    if (!rm || !grids[rm.grid]) return [];
    const r = nearest(rm.grid, lat, lon)!;
    if (r === grids[rm.grid].spec.nodata) return [];
    if (!religTab) religTab = await (await fetch(DATA + rm.url)).json();
    const top = religTab!.regions[r];
    if (!top || !top.length) return [];
    return [["Religions", top.map(([i, pct, den]) =>
      `${religTab!.traditions[i]}${den ? `, ${den}` : ""} ${pct >= 1 ? Math.round(pct) : "<1"}%`).join("; ")]];
  };

  // ---- polities at a point (Stage 14: polity, realm below or above, fallen empires) ----
  let polTab: { polities: string[]; realms: string[]; empires: string[]; zones?: string[]; cultures?: string[]; regions: [number, number, number[], number?, number?][] } | null = null;
  const politiesAt = async (lat: number, lon: number): Promise<[string, string][]> => {
    const pm = manifest.polities;
    if (!pm || !grids[pm.grid]) return [];
    const r = nearest(pm.grid, lat, lon)!;
    if (r === grids[pm.grid].spec.nodata) return [];
    if (!polTab) polTab = await (await fetch(DATA + pm.url)).json();
    const ent = polTab!.regions[r];
    if (!ent) return [];
    const [p, rl, em, zn, cn] = ent;
    const z = zn ?? -1;
    const rows: [string, string][] = [["Polity", p >= 0 ? polTab!.polities[p]
      : z >= 0 ? "none: a patchwork of small polities" : "none: stateless land"]];
    if (p < 0 && z >= 0 && polTab!.zones) rows.push(["Zone", polTab!.zones[z]]);
    if (rl >= 0) rows.push(["Realm below or above", polTab!.realms[rl]]);
    if (em.length) rows.push(["Fallen empires", em.map((k) => polTab!.empires[k]).join("; ")]);
    if (cn !== undefined && cn >= 0 && polTab!.cultures) rows.push(["Human culture type", polTab!.cultures[cn]]);
    return rows;
  };

  // ---- climograph (monthly temperature + precipitation, 1-degree grid) -------
  let monthly: Int16Array | null = null;
  const climograph = async (lat: number, lon: number, elev: number): Promise<string> => {
    const mm = manifest.monthly;
    if (!mm) return "";
    if (!monthly) monthly = new Int16Array(await (await fetch(DATA + mm.url)).arrayBuffer());
    const i = Math.min(mm.nlat - 1, Math.max(0, Math.floor(90 - lat)));
    const j = Math.min(mm.nlon - 1, Math.max(0, Math.floor(lon + 180)));
    const n = mm.nlat * mm.nlon, off = 12 * n;
    const T = [...Array(12)].map((_, m) => monthly![m * n + i * mm.nlon + j] / 10 - mm.lapse_K_km * Math.max(elev, 0) / 1000);
    const P = [...Array(12)].map((_, m) => monthly![off + m * n + i * mm.nlon + j]);
    const W = 260, H = 120, bw = W / 12;
    const pMax = Math.max(100, ...P), tMin = Math.min(-10, ...T), tMax = Math.max(30, ...T);
    const ty = (t: number) => H - ((t - tMin) / (tMax - tMin)) * H;
    const bars = P.map((p, m) => `<rect x="${m * bw + 2}" y="${H - (p / pMax) * H}" width="${bw - 4}" height="${(p / pMax) * H}" fill="#5b8fd9"/>`).join("");
    const line = T.map((t, m) => `${m * bw + bw / 2},${ty(t)}`).join(" ");
    const zero = tMin < 0 && tMax > 0 ? `<line x1="0" x2="${W}" y1="${ty(0)}" y2="${ty(0)}" stroke="#999" stroke-dasharray="3 3"/>` : "";
    const lab = "JFMAMJJASOND".split("").map((c, m) => `<text x="${m * bw + bw / 2}" y="${H + 12}" font-size="9" text-anchor="middle" fill="#888">${c}</text>`).join("");
    const tA = T.reduce((a, b) => a + b, 0) / 12, pA = P.reduce((a, b) => a + b, 0);
    return `<div class="climograph"><div>Climate (approx., 1° grid): ${tA.toFixed(1)} °C, ${Math.round(pA).toLocaleString()} mm/yr</div>
      <svg viewBox="0 -4 ${W} ${H + 18}" width="100%">${bars}${zero}<polyline points="${line}" fill="none" stroke="#d9452b" stroke-width="2"/>${lab}
      <text x="2" y="8" font-size="9" fill="#d9452b">${Math.round(tMax)}°</text><text x="${W - 2}" y="8" font-size="9" fill="#5b8fd9" text-anchor="end">${Math.round(pMax)} mm</text></svg></div>`;
  };

  const pickLL = (pos: Cartesian2): { lat: number; lon: number } | null => {
    const c = viewer.camera.pickEllipsoid(pos, ellipsoid);
    if (!c) return null;
    const carto = Cartographic.fromCartesian(c, ellipsoid);
    return { lat: CMath.toDegrees(carto.latitude), lon: CMath.toDegrees(carto.longitude) };
  };
  const fmtLL = (lat: number, lon: number) =>
    `${Math.abs(lat).toFixed(2)}°${lat >= 0 ? "N" : "S"} ${Math.abs(lon).toFixed(2)}°${lon >= 0 ? "E" : "W"}`;

  const zone = (lat: number) => {
    const a = Math.abs(lat), t = manifest.planet.tropic_deg, p = manifest.planet.polar_circle_deg;
    const z = a <= t ? "Tropics" : a < p ? "Temperate zone" : "Polar zone";
    const w = a < 27 ? "trade winds (Hadley cell)" : a < 60 ? "westerlies (Ferrel cell)" : "polar easterlies";
    return { z, w };
  };

  // scale: km per screen pixel at the centre of the view -> Apple-style scale bar
  const kmPerPx = () => {
    const cw = scene.canvas.clientWidth, ch = scene.canvas.clientHeight;
    const a = viewer.camera.pickEllipsoid(new Cartesian2(cw / 2, ch / 2), ellipsoid);
    const b = viewer.camera.pickEllipsoid(new Cartesian2(cw / 2 + 10, ch / 2), ellipsoid);
    return a && b ? Cartesian3.distance(a, b) / 10 / 1000 : null;
  };
  const scalebar = $("#scalebar");
  const updateScale = () => {
    const k = kmPerPx();
    scalebar.style.visibility = k ? "visible" : "hidden";
    if (!k) return;
    const target = k * 110;                                   // ~110 px bar
    const p = Math.pow(10, Math.floor(Math.log10(target)));
    const nice = [1, 2, 2.5, 5, 10].map((m) => m * p).filter((v) => v <= target).pop() ?? p;
    const w = nice / k;
    const fmt = (km: number) => km >= 1 ? `${+km.toPrecision(3)}` : `${Math.round(km * 1000)}`;
    const unit = nice >= 1 ? "km" : "m";
    scalebar.querySelector<HTMLElement>(".ticks")!.style.width = `${w}px`;
    scalebar.querySelector(".mid")!.textContent = fmt(nice / 2);
    scalebar.querySelector(".end")!.textContent = `${fmt(nice)} ${unit}`;
  };

  const readout = $("#readout");
  let lastLL: { lat: number; lon: number } | null = null;
  const updateReadout = () => {
    updateScale();
    if (!lastLL) { readout.style.visibility = "hidden"; return; }
    readout.style.visibility = "visible";
    const e = elevAt(lastLL.lat, lastLL.lon);
    readout.textContent = `${fmtLL(lastLL.lat, lastLL.lon)}  ·  ${e >= 0 ? "" : "depth "}${Math.abs(Math.round(e)).toLocaleString()} m`;
  };
  viewer.camera.changed.addEventListener(updateReadout);
  viewer.camera.percentageChanged = 0.01;

  // ---- notes -----------------------------------------------------------------
  const notes = new Notes(viewer);
  const list = $("#notes");
  notes.onChange = () => {
    $("#note-count").textContent = `(${notes.local.length} new${notes.committed.length ? `, ${notes.committed.length} saved` : ""})`;
    list.innerHTML = "";
    for (const n of notes.all()) {
      const li = document.createElement("li");
      li.className = n.committed ? "committed" : "";
      li.innerHTML = `<span class="where"></span><span class="text"></span>
        <span class="act">${n.committed ? "" : '<button data-a="edit" title="Edit">✎</button><button data-a="del" title="Delete">✕</button>'}</span>`;
      li.querySelector(".where")!.textContent = fmtLL(n.lat, n.lon);
      li.querySelector(".text")!.textContent = n.text;
      li.addEventListener("click", (ev) => {
        const a = (ev.target as HTMLElement).dataset.a;
        if (a === "del") { if (confirm("Delete this note?")) notes.remove(n.id); return; }
        if (a === "edit") { openNoteDialog(n.lat, n.lon, n.text).then((t) => t !== null && notes.update(n.id, t)); return; }
        viewer.camera.flyTo({ destination: Cartesian3.fromDegrees(n.lon, n.lat, 1.5e6), duration: 1.2 });
      });
      list.appendChild(li);
    }
  };
  if (manifest.notes) await notes.loadCommitted(DATA + manifest.notes);
  else notes.render();

  const dlg = $<HTMLDialogElement>("#note-dialog");
  const openNoteDialog = (lat: number, lon: number, text = ""): Promise<string | null> => {
    $("#note-where").textContent = fmtLL(lat, lon);
    const ta = $<HTMLTextAreaElement>("#note-text");
    ta.value = text;
    dlg.showModal();
    ta.focus();
    return new Promise((res) => {
      dlg.addEventListener("close", () => res(dlg.returnValue === "save" && ta.value.trim() ? ta.value.trim() : null), { once: true });
    });
  };

  const editsPayload = () => JSON.stringify({
    format: "world-edits/1", build: manifest.build, created: new Date().toISOString(),
    notes: notes.toGeoJSON(true),
  }, null, 2);
  $("#export").addEventListener("click", () => {
    const blob = new Blob([editsPayload()], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `world-edits-${new Date().toISOString().slice(0, 16).replace(/[:T]/g, "")}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });
  $("#copy").addEventListener("click", async () => {
    await navigator.clipboard.writeText(editsPayload());
    $("#copy").textContent = "Copied ✓";
    setTimeout(() => ($("#copy").textContent = "Copy"), 1500);
  });

  // ---- modes & mouse -------------------------------------------------------
  let mode = "explore";
  const setMode = (m: string) => {
    mode = m;
    document.querySelectorAll<HTMLButtonElement>(".modes button").forEach((x) => x.classList.toggle("active", x.dataset.mode === m));
    scene.canvas.style.cursor = mode === "explore" ? "" : "crosshair";
  };
  document.querySelectorAll<HTMLButtonElement>(".modes button").forEach((b) =>
    b.addEventListener("click", () => setMode(b.dataset.mode!)));

  // ---- labels, points of interest and the encyclopedia ----------------------
  let feats: GFeature[] = [];
  try { feats = (await (await fetch(DATA + "gazetteer.json")).json()).features; } catch (e) { console.warn("gazetteer", e); }
  const wiki = new Wiki(feats, DATA, manifest.planet.radius_km);
  const labels = new LabelLayer(viewer, wiki.feats, {
    radius: R, elevAt,
    nameOf: (id) => wiki.nameOf(id),
    unnamed: (id) => !wiki.forFeature(id)?.named,
  });
  // river labels follow the channels drawn in the detail tiles
  if (pool) {
    for (const t of traceQueue) labels.addTraces(...t);
    traceQueue.length = 0;
    pool.onTraces = (l, x, y, tr) => labels.addTraces(l, x, y, tr);
  }
  const flyTo = (a: Article) => {
    const f = a.feature;
    if (!f) return;
    if (f.bbox && f.cat !== "poi") {
      let [w, s_, e, n] = f.bbox;
      if (e < w) e += 360;
      const padX = Math.max((e - w) * 0.25, 0.4), padY = Math.max((n - s_) * 0.25, 0.4);
      const span = Math.max(e - w, n - s_);
      // keep whole-hemisphere features at a sane distance
      if (span > 100) {
        viewer.camera.flyTo({ destination: Cartesian3.fromDegrees(f.anchor[0], f.anchor[1], R * 1.6), duration: 1.6 });
        return;
      }
      const rect = Rectangle.fromDegrees(w - padX, Math.max(-89, s_ - padY), e + padX, Math.min(89, n + padY));
      if (rect.east > Math.PI) rect.east -= 2 * Math.PI;
      viewer.camera.flyTo({ destination: rect, duration: 1.6 });
    } else {
      viewer.camera.flyTo({ destination: Cartesian3.fromDegrees(f.anchor[0], f.anchor[1], 90_000), duration: 1.6 });
    }
  };
  const editor = new Editor(wiki);
  const sidebar = new Sidebar(wiki, {
    flyTo,
    select: (id) => { labels.selected = id; scene.requestRender(); },
    edit: (a) => editor.open(a),
    newArticle: () => newArticle(),
  });
  // editing mode: show the features still under their placeholder names
  const editOn = $<HTMLInputElement>("#edit-on");
  const editHint = () => {
    const c = wiki.counts();
    $("#edit-count").textContent = `${c.named} named · ${c.unnamed} unnamed`;
  };
  editOn.checked = wiki.editing;
  editHint();
  const setEditClass = () => {
    document.body.classList.toggle("editing", wiki.editing);
    if (!wiki.editing && mode === "add") setMode("explore");
  };
  setEditClass();
  editOn.addEventListener("change", () => { wiki.setEditing(editOn.checked); setEditClass(); });
  wiki.onFeatures = () => labels.setFeatures(wiki.feats);

  // ---- new entries: settlements, sites, routes ... (editing mode) ------------
  const newDlg = $<HTMLDialogElement>("#new-dialog");
  const newName = $<HTMLInputElement>("#new-name");
  const newOk = $<HTMLButtonElement>("#new-ok");
  let pick: Template | null = null;
  const openNewDialog = (where: Where[], at?: { lat: number; lon: number }): Promise<{ t: Template; name: string } | null> => {
    $("#new-where").textContent = at ? `At ${fmtLL(at.lat, at.lon)}` : "An entry with no place on the map";
    const box = $("#new-templates");
    box.innerHTML = "";
    pick = null;
    newOk.disabled = true;
    newOk.textContent = "Create";
    $("#new-hint").textContent = "";
    const groups = new Map<string, Template[]>();
    for (const t of TEMPLATES) if (where.includes(t.where)) {
      if (!groups.has(t.group)) groups.set(t.group, []);
      groups.get(t.group)!.push(t);
    }
    const upd = () => { newOk.disabled = !pick || !newName.value.trim(); };
    for (const [g, list] of groups) {
      const h = document.createElement("h4"); h.textContent = g;
      const grid = document.createElement("div"); grid.className = "grid";
      for (const t of list) {
        const b = document.createElement("button");
        b.type = "button";
        const ic = t.where === "route" ? iconCanvas(t.icon[0], "dot", 8) : iconCanvas(t.icon[0], t.icon[1], 8);
        b.append(ic, document.createTextNode(t.label));
        b.addEventListener("click", () => {
          pick = t;
          box.querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
          newOk.textContent = t.where === "route" ? "Draw route" : "Create";
          $("#new-hint").textContent = t.where === "route"
            ? "Click along the map to draw it; click a settlement or site to pass through it."
            : `Sections: ${t.sections.join(", ")}.`;
          upd();
          newName.focus();
        });
        grid.appendChild(b);
      }
      box.append(h, grid);
    }
    newName.value = "";
    newName.oninput = upd;
    newDlg.showModal();
    newName.focus();
    return new Promise((res) => {
      newDlg.addEventListener("close", () => res(newDlg.returnValue === "ok" && pick && newName.value.trim()
        ? { t: pick, name: newName.value.trim() } : null), { once: true });
    });
  };
  newName.addEventListener("keydown", (e) => { if (e.key === "Enter" && newOk.disabled) e.preventDefault(); });
  const create = (t: Template, name: string, extra: { lat?: number; lon?: number; path?: [number, number][]; stops?: string[] }) => {
    const a = wiki.addDraft({ id: wiki.freeId(name, slugify), title: name, template: t.key, created: new Date().toISOString(), ...extra });
    sidebar.open(a.id);
    if (t.where === "none") editor.open(a);          // nothing to place: straight to writing
  };
  const newArticle = async () => {
    const r = await openNewDialog(["none"]);
    if (r) create(r.t, r.name, {});
  };
  $("#new-entry").addEventListener("click", newArticle);

  // drawing a route: clicked points, snapped to places when a symbol is clicked
  let drawing: { t: Template; name: string; pts: [number, number][]; stops: string[] } | null = null;
  const drawbar = $("#drawbar");
  const drawUpd = () => {
    labels.sketch = drawing ? drawing.pts : null;
    if (drawing) labels.sketchColour = drawing.t.icon[0];
    drawbar.hidden = !drawing;
    if (drawing) $("#draw-msg").textContent = `${drawing.name}: ${drawing.pts.length} point${drawing.pts.length === 1 ? "" : "s"}` +
      (drawing.pts.length < 2 ? " · click the map to continue" : "");
    $<HTMLButtonElement>("#draw-done").disabled = !drawing || drawing.pts.length < 2;
    scene.requestRender();
  };
  const drawAdd = (ll: { lat: number; lon: number } | null, snap: string | null) => {
    if (!drawing) return;
    const f = snap ? wiki.features.get(snap) : undefined;
    if (f && f.cat === "poi") {
      drawing.pts.push([f.anchor[0], f.anchor[1]]);
      drawing.stops.push(wiki.forFeature(f.id)?.id ?? f.id);
    } else if (ll) drawing.pts.push([ll.lon, ll.lat]);
    drawUpd();
  };
  const drawEnd = (save: boolean) => {
    const d = drawing;
    drawing = null;
    drawUpd();
    if (save && d && d.pts.length >= 2) create(d.t, d.name, { path: d.pts, stops: d.stops });
  };
  $("#draw-undo").addEventListener("click", () => {
    if (!drawing) return;
    const p = drawing.pts.pop();
    const last = drawing.stops[drawing.stops.length - 1];
    if (p && last && wiki.features.get(wiki.get(last)?.feature?.id ?? last)?.anchor.every((v, i) => v === p[i])) drawing.stops.pop();
    drawUpd();
  });
  $("#draw-done").addEventListener("click", () => drawEnd(true));
  $("#draw-cancel").addEventListener("click", () => drawEnd(false));
  window.addEventListener("keydown", (e) => {
    if (!drawing || (e.target as HTMLElement).closest("input, textarea")) return;
    if (e.key === "Escape") drawEnd(false);
    else if (e.key === "Enter") drawEnd(true);
    else if (e.key === "Backspace") $("#draw-undo").click();
  });
  const prevChange = wiki.onChange;
  wiki.onChange = () => { prevChange(); scene.requestRender(); };
  $<HTMLInputElement>("#names-on").addEventListener("change", (e) => { labels.showNames = (e.target as HTMLInputElement).checked; scene.requestRender(); });
  $<HTMLInputElement>("#poi-on").addEventListener("change", (e) => { labels.showPoi = (e.target as HTMLInputElement).checked; scene.requestRender(); });
  // a feature opened from a shared link: go there
  const startId = /^#\/a\/(.+)$/.exec(location.hash)?.[1];
  if (startId) { const a = wiki.get(decodeURIComponent(startId)); if (a) flyTo(a); }

  // ---- settings card -----------------------------------------------------------
  const settings = $("#settings");
  if (window.innerWidth < 900) settings.classList.add("min");
  $(".set-toggle").addEventListener("click", () => settings.classList.toggle("min"));
  $("#inspect-close").addEventListener("click", () => { $("#inspect-box").hidden = true; });

  const handler = new ScreenSpaceEventHandler(scene.canvas);
  handler.setInputAction((m: ScreenSpaceEventHandler.MotionEvent) => {
    lastLL = pickLL(m.endPosition);
    updateReadout();
    const h = labels.hit(m.endPosition.x, m.endPosition.y);
    if (h !== labels.hover) {
      labels.hover = h;
      scene.requestRender();
    }
    scene.canvas.style.cursor = h && !(mode === "add" && !drawing) ? "pointer" : mode === "explore" ? "" : "crosshair";
  }, ScreenSpaceEventType.MOUSE_MOVE);

  handler.setInputAction(async (c: ScreenSpaceEventHandler.PositionedEvent) => {
    const hit = labels.hit(c.position.x, c.position.y);
    if (drawing) {
      const ll = pickLL(c.position);
      drawAdd(ll, hit);
      return;
    }
    if (mode === "add") {
      const ll = pickLL(c.position);
      if (!ll) return;
      const r = await openNewDialog(["point", "route"], ll);
      if (!r) return;
      if (r.t.where === "route") {
        drawing = { t: r.t, name: r.name, pts: [], stops: [] };
        drawAdd(ll, hit);
      } else create(r.t, r.name, { lat: ll.lat, lon: ll.lon });
      return;
    }
    if (hit && mode !== "note") {
      sidebar.open(hit);
      return;
    }
    const ll = pickLL(c.position);
    if (!ll) return;
    if (mode === "note") {
      const t = await openNoteDialog(ll.lat, ll.lon);
      if (t) notes.add(ll.lon, ll.lat, t);
    } else if (mode === "inspect") {
      const e = elevAt(ll.lat, ll.lon);
      const { z, w } = zone(ll.lat);
      const rows: [string, string][] = [
        ["Location", fmtLL(ll.lat, ll.lon)],
        ["Surface", e >= 0 ? "Land" : "Sea"],
        [e >= 0 ? "Elevation" : "Depth", `${Math.abs(Math.round(e)).toLocaleString()} m`],
        ...(grids.plate ? [["Plate", `#${nearest("plate", ll.lat, ll.lon)}`] as [string, string]] : []),
        ...(grids.province ? [["Province", grids.province.spec.labels[nearest("province", ll.lat, ll.lon)!]] as [string, string]] : []),
        ...(grids.ice && nearest("ice", ll.lat, ll.lon) ? [["Ice", grids.ice.spec.labels[nearest("ice", ll.lat, ll.lon)!]] as [string, string]] : []),
        ...(grids.boundary && nearest("boundary", ll.lat, ll.lon) ? [["Plate boundary", grids.boundary.spec.labels[nearest("boundary", ll.lat, ll.lon)!] + " (within ~50 km)"] as [string, string]] : []),
        ...(grids.seafloor_age && e < 0 && nearest("seafloor_age", ll.lat, ll.lon)! < 255 ? [["Sea-floor age", `~${nearest("seafloor_age", ll.lat, ll.lon)} Myr`] as [string, string]] : []),
        // generic labelled fields (climate, glacial history, ...)
        ...Object.entries(grids).filter(([, g]) => g.spec.label).map(([k, g]) => {
          const v = nearest(k, ll.lat, ll.lon)!;
          if (g.spec.nodata !== undefined && v === g.spec.nodata) return [g.spec.label, "none"] as [string, string];
          const val = g.spec.log ? Math.pow(10, v / 1000) - 1 : v;
          if (g.spec.log && val < 0.5) return [g.spec.label, "none"] as [string, string];
          const shown = g.spec.log ? Number(val.toPrecision(val < 10 ? 2 : 3)) : val;
          const txt = g.spec.labels ? g.spec.labels[v] : `${shown.toLocaleString()} ${g.spec.unit ?? ""}`;
          return [g.spec.label, txt] as [string, string];
        }).filter(([, t]) => t !== "none"),
        ...(await peoplesAt(ll.lat, ll.lon)),
        ...(await languagesAt(ll.lat, ll.lon)),
        ...(await religionsAt(ll.lat, ll.lon)),
        ...(await politiesAt(ll.lat, ll.lon)),
        ["Latitude zone", z],
        ["Expected winds", w],
        ["Data", `Stage ${manifest.stage}: ${manifest.stageName}`],
      ];
      $("#inspect-box").hidden = false;
      settings.classList.remove("min");
      $("#inspect").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")
        + (e >= 0 ? await climograph(ll.lat, ll.lon, e) : "");
    }
  }, ScreenSpaceEventType.LEFT_CLICK);

  $("#build").textContent = `Stage ${manifest.stage} · build ${manifest.build}`;
  updateReadout();
  (window as any).viewer = viewer; // handy for debugging
  (window as any).labels = labels;
  (window as any).__wiki = wiki;
}

main().catch((e) => {
  console.error(e);
  document.body.insertAdjacentHTML("beforeend", `<pre class="fatal">${String(e?.stack || e)}</pre>`);
});
