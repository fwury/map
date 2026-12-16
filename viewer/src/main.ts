import {
  Cartesian2, Color, Ellipsoid, EllipsoidTerrainProvider, GeographicProjection, GeographicTilingScheme,
  ImageryLayer, Math as CMath, Rectangle, ScreenSpaceEventHandler, ScreenSpaceEventType,
  SingleTileImageryProvider, UrlTemplateImageryProvider, Viewer, Cartographic, Cartesian3,
} from "cesium";
import { makeGraticule } from "./graticule";
import { Notes } from "./notes";
import { makeTerrain } from "./terrain";
import type { Manifest } from "./types";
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
  const terrain = terrainSpec ? makeTerrain(DATA, terrainSpec.url, terrainSpec.maxZoom ?? 0, tilingScheme) : undefined;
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
  scene.verticalExaggeration = 8;
  (viewer.cesiumWidget.creditContainer as HTMLElement).style.display = "none";

  // ---- imagery layers ------------------------------------------------------
  const layerBox = $("#layers");
  for (const spec of manifest.layers) {
    if (spec.kind === "terrain") continue;
    let layer: ImageryLayer;
    if (spec.kind === "single") {
      const p = await SingleTileImageryProvider.fromUrl(DATA + spec.url, { rectangle: Rectangle.MAX_VALUE, tilingScheme } as any);
      layer = new ImageryLayer(p);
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
    const [cb, op] = row.querySelectorAll("input");
    cb.addEventListener("change", () => { layer.show = cb.checked; scene.requestRender(); });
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
  viewer.dataSources.add(grat);
  $<HTMLInputElement>("#grat-on").addEventListener("change", (e) => {
    grat.show = (e.target as HTMLInputElement).checked;
    scene.requestRender();
  });

  // ---- inspect grid --------------------------------------------------------
  const ig = manifest.inspect.elevation;
  const elevGrid = new Int16Array(await (await fetch(DATA + ig.url)).arrayBuffer());
  const elevAt = (lat: number, lon: number) => {
    const x = ((lon + 180) / 360) * ig.width - 0.5;
    const y = ((90 - lat) / 180) * ig.height - 0.5;
    const x0 = Math.floor(x), y0 = Math.max(0, Math.min(ig.height - 2, Math.floor(y)));
    const fx = x - x0, fy = Math.max(0, Math.min(1, y - y0));
    const xa = ((x0 % ig.width) + ig.width) % ig.width, xb = (xa + 1) % ig.width;
    const g = (yy: number, xx: number) => elevGrid[yy * ig.width + xx];
    return (g(y0, xa) * (1 - fx) + g(y0, xb) * fx) * (1 - fy) + (g(y0 + 1, xa) * (1 - fx) + g(y0 + 1, xb) * fx) * fy;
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

  // scale readout: km per screen pixel at the centre of the view
  const scaleText = () => {
    const cw = scene.canvas.clientWidth, ch = scene.canvas.clientHeight;
    const a = viewer.camera.pickEllipsoid(new Cartesian2(cw / 2, ch / 2), ellipsoid);
    const b = viewer.camera.pickEllipsoid(new Cartesian2(cw / 2 + 10, ch / 2), ellipsoid);
    if (!a || !b) return "";
    const kmPx = Cartesian3.distance(a, b) / 10 / 1000;
    const planetKmPx = manifest.planet.circumference_km / cw; // whole world across the screen
    const zoom = planetKmPx / kmPx;
    const s = kmPx >= 1 ? `${kmPx.toFixed(1)} km/px` : `${(kmPx * 1000).toFixed(0)} m/px`;
    return `${s} · zoom ≈ ${zoom < 10 ? zoom.toFixed(1) : Math.round(zoom)}×`;
  };

  const readout = $("#readout");
  let lastLL: { lat: number; lon: number } | null = null;
  const updateReadout = () => {
    const parts = [];
    if (lastLL) {
      const e = elevAt(lastLL.lat, lastLL.lon);
      parts.push(fmtLL(lastLL.lat, lastLL.lon), `${e >= 0 ? "" : "depth "}${Math.abs(Math.round(e)).toLocaleString()} m`);
    }
    parts.push(scaleText());
    readout.textContent = parts.filter(Boolean).join("  ·  ");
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
  document.querySelectorAll<HTMLButtonElement>(".modes button").forEach((b) =>
    b.addEventListener("click", () => {
      mode = b.dataset.mode!;
      document.querySelectorAll(".modes button").forEach((x) => x.classList.toggle("active", x === b));
      scene.canvas.style.cursor = mode === "explore" ? "" : "crosshair";
    }));

  const handler = new ScreenSpaceEventHandler(scene.canvas);
  handler.setInputAction((m: ScreenSpaceEventHandler.MotionEvent) => {
    lastLL = pickLL(m.endPosition);
    updateReadout();
  }, ScreenSpaceEventType.MOUSE_MOVE);

  handler.setInputAction(async (c: ScreenSpaceEventHandler.PositionedEvent) => {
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
        ["Latitude zone", z],
        ["Expected winds", w],
        ["Data", `Stage ${manifest.stage}: ${manifest.stageName}`],
      ];
      $("#inspect-box").hidden = false;
      $("#inspect").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
    }
  }, ScreenSpaceEventType.LEFT_CLICK);

  $("#build").textContent = `· stage ${manifest.stage} · build ${manifest.build}`;
  updateReadout();
  (window as any).viewer = viewer; // handy for debugging
}

main().catch((e) => {
  console.error(e);
  document.body.insertAdjacentHTML("beforeend", `<pre class="fatal">${String(e?.stack || e)}</pre>`);
});
