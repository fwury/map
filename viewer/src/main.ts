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
  for (const spec of manifest.layers) {
    if (spec.kind === "terrain") continue;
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
    const [cb, op] = row.querySelectorAll("input");
    cb.addEventListener("change", () => {
      layer.show = cb.checked;
      const lg = row.querySelector<HTMLElement>(".legend");
      if (lg) lg.hidden = !cb.checked;
      if (spec.id === "plates") motion.show = cb.checked;
      scene.requestRender();
    });
    op.addEventListener("input", () => { layer.alpha = +op.value; scene.requestRender(); });
    layerBox.appendChild(row);
  }

  // ---- water features (Stage 6): waterfalls, springs, oases, deltas ... --------
  if (manifest.features) {
    const KIND: Record<string, [string, string]> = {
      "waterfall": ["#1f5fd1", "Waterfall"], "cataract": ["#3a86c8", "Cataract / rapids"],
      "karst spring": ["#11a39b", "Karst spring"], "sinking river": ["#7c6bb0", "Sinking river (karst)"],
      "oasis": ["#2e9e3e", "Oasis"], "hot springs": ["#d9534f", "Hot springs / geysers"],
      "delta": ["#a0703c", "Delta (apex)"], "inland delta": ["#c49a3a", "Inland delta"],
      "mirrorflat": ["#f4f1e8", "Mirrorflat (great salt pan)"], "terrace-pools": ["#e0a030", "Terrace-pool cascades"],
      "skylight-cavern": ["#6b5b45", "Skylight cavern-land"], "stone-forest": ["#8a8a96", "Stone forest"],
      "singing-stones": ["#d4875a", "Singing stone country"],
    };
    const fs = new CustomDataSource("water-features");
    fs.show = false;
    viewer.dataSources.add(fs);
    const feats: any[] = await (await fetch(DATA + manifest.features)).json();
    // Stage 8: magical places get their own toggle
    const magic = feats.filter((f) => f.kind === "magic");
    if (magic.length) {
      const ms = new CustomDataSource("magic-places");
      ms.show = false;
      viewer.dataSources.add(ms);
      for (const f of magic) {
        const bits = [f.label];
        if (f.km2) bits.push(`${Number(f.km2).toLocaleString()} km²`);
        ms.entities.add({
          position: Cartesian3.fromDegrees(f.lon, f.lat),
          point: { pixelSize: 8, color: Color.fromCssColorString(f.color || "#c060ff"), outlineColor: Color.BLACK, outlineWidth: 1.5,
                   disableDepthTestDistance: Number.POSITIVE_INFINITY },
          label: { text: bits.join(" · "), font: "italic 11px system-ui, sans-serif", fillColor: Color.fromCssColorString("#f3e6ff"),
                   outlineColor: Color.BLACK, outlineWidth: 3, style: LabelStyle.FILL_AND_OUTLINE,
                   pixelOffset: new Cartesian2(0, -12), distanceDisplayCondition: new DistanceDisplayCondition(0, 2.5e6),
                   disableDepthTestDistance: Number.POSITIVE_INFINITY },
        });
      }
      const mrow = document.createElement("div");
      mrow.className = "layer";
      mrow.innerHTML = `<label><input type="checkbox"/> Magical places (labels)</label>`;
      const mcb = mrow.querySelector("input")!;
      mcb.addEventListener("change", () => { ms.show = mcb.checked; scene.requestRender(); });
      layerBox.appendChild(mrow);
    }
    for (const f of feats) {
      const k = KIND[f.kind];
      if (!k) continue;
      const bits = [k[1]];
      if (f.drop_m) bits.push(`~${f.drop_m} m drop`);
      if (f.Q != null) bits.push(`${Number(f.Q).toLocaleString()} m³/s`);
      if (f.channels) bits.push(`${f.channels} channels`);
      fs.entities.add({
        position: Cartesian3.fromDegrees(f.lon, f.lat),
        point: { pixelSize: 7, color: Color.fromCssColorString(k[0]), outlineColor: Color.WHITE, outlineWidth: 1.5,
                 disableDepthTestDistance: Number.POSITIVE_INFINITY },
        label: { text: bits.join(" · "), font: "11px system-ui, sans-serif", fillColor: Color.WHITE,
                 outlineColor: Color.BLACK, outlineWidth: 3, style: LabelStyle.FILL_AND_OUTLINE,
                 pixelOffset: new Cartesian2(0, -12), distanceDisplayCondition: new DistanceDisplayCondition(0, 9e5),
                 disableDepthTestDistance: Number.POSITIVE_INFINITY },
      });
    }
    const row = document.createElement("div");
    row.className = "layer";
    row.innerHTML = `<label><input type="checkbox"/> Features (waterfalls, springs, deltas, natural wonders)</label>`;
    const lg = document.createElement("div");
    lg.className = "legend"; lg.hidden = true;
    lg.innerHTML = Object.values(KIND).map(([c, n]) => `<span><i style="background:${c}"></i>${n}</span>`).join("");
    row.appendChild(lg);
    const cb = row.querySelector("input")!;
    cb.addEventListener("change", () => { fs.show = cb.checked; lg.hidden = !cb.checked; scene.requestRender(); });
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

  // ---- inspect grids ---------------------------------------------------------
  const grids: Record<string, { spec: any; data: Int16Array | Uint8Array | Int8Array }> = {};
  await Promise.all(Object.entries(manifest.inspect).map(async ([k, g]) => {
    const buf = await (await fetch(DATA + g.url)).arrayBuffer();
    grids[k] = { spec: g, data: g.type === "int16" ? new Int16Array(buf) : g.type === "int8" ? new Int8Array(buf) : new Uint8Array(buf) };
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
        ...(grids.plate ? [["Plate", `#${nearest("plate", ll.lat, ll.lon)}`] as [string, string]] : []),
        ...(grids.province ? [["Province", grids.province.spec.labels[nearest("province", ll.lat, ll.lon)!]] as [string, string]] : []),
        ...(grids.ice && nearest("ice", ll.lat, ll.lon) ? [["Ice", grids.ice.spec.labels[nearest("ice", ll.lat, ll.lon)!]] as [string, string]] : []),
        ...(grids.boundary && nearest("boundary", ll.lat, ll.lon) ? [["Plate boundary", grids.boundary.spec.labels[nearest("boundary", ll.lat, ll.lon)!] + " (within ~50 km)"] as [string, string]] : []),
        ...(grids.seafloor_age && e < 0 && nearest("seafloor_age", ll.lat, ll.lon)! < 255 ? [["Sea-floor age", `~${nearest("seafloor_age", ll.lat, ll.lon)} Myr`] as [string, string]] : []),
        // generic labelled fields (climate, glacial history, ...)
        ...Object.entries(grids).filter(([, g]) => g.spec.label).map(([k, g]) => {
          const v = nearest(k, ll.lat, ll.lon)!;
          const val = g.spec.log ? Math.pow(10, v / 1000) - 1 : v;
          if (g.spec.log && val < 0.5) return [g.spec.label, "none"] as [string, string];
          const shown = g.spec.log ? Number(val.toPrecision(val < 10 ? 2 : 3)) : val;
          const txt = g.spec.labels ? g.spec.labels[v] : `${shown.toLocaleString()} ${g.spec.unit ?? ""}`;
          return [g.spec.label, txt] as [string, string];
        }).filter(([, t]) => t !== "none"),
        ["Latitude zone", z],
        ["Expected winds", w],
        ["Data", `Stage ${manifest.stage}: ${manifest.stageName}`],
      ];
      $("#inspect-box").hidden = false;
      $("#inspect").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")
        + (e >= 0 ? await climograph(ll.lat, ll.lon, e) : "");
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
