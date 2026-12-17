# World Map — Master Plan

An interactive, physically derived map of the world, explorable from a whole-planet globe
down to individual valleys and town footprints (~15–30 m per pixel). Everything is
**derived in order** — tectonics → elevation → climate → ice → erosion → water → biomes →
magic → (later) people — so the geography stays consistent. **Your edits steer the
inputs**, never the outputs by hand, so every change ripples through correctly.

Related docs:
- `docs/lore/cultures.md` — culture palette (humanistic peoples)
- `docs/lore/cosmology.md` — substrate, mana, powers, magic
- `docs/lore/magical-biomes.md` — abnormal/magical biome catalogue
- `reference/continent-sketch-v1.jpg` — rough continental outlines (a suggestion, not a constraint)

---

## 1. Planet parameters

| Parameter | Value | Notes / consequences |
|---|---|---|
| Radius | **7,645 km** (1.2 × Earth) | Circumference 48,040 km; surface 734 M km² (1.44 × Earth) |
| Land fraction | **~35 %** | ≈ 257 M km² of land — **1.73 × Earth's land area** |
| Mean density | Earth-like (assumed) | Mass 1.73 M⊕ |
| Surface gravity | **≈ 1.2 g (11.8 m/s²)** | Escape velocity 13.4 km/s. Mountains top out ~15–20 % lower than Earth's (highest non-magical peaks ≈ 7–7.5 km). Air thins faster with height (scale height ≈ 7 km vs 8.5 km). |
| Lapse rate | ≈ 7.5 K/km (Earth 6.5) | Steeper → **lower treelines and snowlines**: equatorial treeline ≈ 3.1 km, snowline ≈ 4.3 km. A 4 km plateau here feels like ~4.8 km on Earth. |
| Axial tilt | **28°** | Tropics at ±28°, polar circles at ±62°. Stronger seasons, wider ITCZ swing → broader savanna/monsoon belts, larger polar day/night zones. |
| Day | 25 Earth-hours, prograde (sun rises in the east) | Earth-like 3-cell circulation; Hadley cell slightly narrower (trades to ~27°). |
| Moons | A ≈ Luna-sized; B smaller | Tides ≈ Earth's, with irregular two-moon spring/neap beats. Frequent eclipses → eclipse tracks (magic layer). Magic may amplify tides locally. |
| Climate state | Interglacial, ice caps like today's Earth | Last glacial maximum (LGM) similar to Earth's: ice sheets, ~-120 m sea level → exposed shelves and land bridges (important for where species could spread). |
| Mean climate | ≈ Earth's | |

### Reading your sketch
The five horizontal lines in the sketch are Earth's tropics (±23.4°) and polar circles
(±66.6°), so I will keep landmass **latitudes** as drawn (they decide the climate) and shift
the climate lines to this planet's ±28° / ±62°. What the sketch says:
- A large **western complex** from ~72°N to the equator, splitting south into a SW lobe and a
  long southern lobe reaching ~-75°.
- A **north-central** continent with an enclosed Mediterranean-like sea.
- A **north-eastern** mass with a large northern bay/sea, joined to a long **east-central**
  continent (~45°N to ~-50°) with a ring-shaped southern gulf.
- A rotated **south-eastern archipelago** piece (~-35° to -75°).
- A wide central southern ocean (Pacific-like) and a narrower ocean at the map seam
  (Atlantic-like). The globe has no seam; I will choose a central meridian later.

I'll redesign freely: break up blobs, add peninsulas, isthmuses, inland seas, island
continents and archipelagos, and give the **southern hemisphere** more land (it's sparse
in the sketch), including a **south-polar continent** carrying the southern ice cap. The
north pole stays an ice-covered ocean ringed by the northern continents, as on Earth.

---

## 2. Required landscapes (from the culture palette)

The physical map must *offer* a home to each culture type. These are design targets for
Stage 1 and are checked at every later stage. Exact settlement placement waits for Phase 2.

| Culture | Landscape it needs |
|---|---|
| Floodland Empire | A **great monsoon/humid-subtropical river** with a huge alluvial plain and delta, sheltered by mountains or desert, with an adjacent cold steppe frontier |
| Canal Cities | A **twin-river floodplain in an arid subtropical basin** fed by distant mountain snowmelt |
| Temple-Kingdoms | A **tropical monsoon delta / lake-basin** (Tonle Sap-like seasonal flood lake) |
| Clan Kingdoms | **Temperate broadleaf** west-coast/oceanic-to-continental lowlands with hills |
| Courtly Rice States | **Warm-temperate humid east coast**, mountainous islands or peninsulas |
| Olive Republics | A **Mediterranean-climate inland sea** with many peninsulas, islands and harbours |
| Terrace Patchwork | A **deeply dissected mountain maze** between two seas or lowlands (Caucasus/Yunnan) |
| Plateau Monasteries | A **high cold plateau behind a continental collision** (Tibet/Altiplano) |
| Ash-Soil Farmers | **Volcanic highlands** in the tropics/subtropics (arc or hotspot) |
| Horse Confederations | A vast **cold continental steppe** (BSk) bordering river civilizations |
| Cattle Age-Sets | **Warm savanna highlands**, ideally with rift lakes |
| Bronze Kingdoms / Oracle Towns | A **forest–savanna transition** belt, with forest basins next to it |
| Caravan Empires | A **Sahel belt** fronting a great hot desert with gold and salt sources |
| Tent-and-Oasis Peoples | **Great hot desert** with oases, wadis and mountain springs |
| Dryland Foragers | **Arid thornscrub/desert** on an isolated continent or edge |
| Canopy Peoples | **Equatorial super-wet lowland** for canopy-deck jungle |
| River-Forest Horticulturalists | **Great equatorial forest river basin** (Amazon/Congo-scale) |
| Reed-Marsh Folk | **Vast inland deltas / reed wetlands** (Mesopotamian marshes, Sudd, Okavango) |
| Taiga Herder-Hunters | **Huge boreal forest** belt on a large northern continent |
| Ice-Coast Hunters | **Arctic coasts** and tundra |
| Salmon Coast | **Cold temperate rainforest west coast** (45–60°) with fjords and salmon rivers |
| Archipelago Traders | A **bridging archipelago** of thousands of islands between two continents |
| Ocean Navigators | **Remote island chains** (hotspot tracks, atolls) across a wide ocean |
| Cold-Sea Raiders | **Stormy fjord and skerry coasts** at high latitude, with a sheltered sea to raid across |
| Reef-Builders | Warm, clear shelves for **coral-tower archipelagos** |

---

## 3. Architecture

### 3.1 Big picture

```
world/            ← SOURCE OF TRUTH (small, human-readable, versioned in git)
  planet.yaml       planet constants, seeds
  tectonics/        plates, motions, geological provinces (GeoJSON)
  landmass/         continent intent shapes, land/sea paint strokes
  features/         named intents: "inland sea here", "rift here", "fjord coast", …
  magic/            substrate field controls, anomaly placements
  locks.geojson     approved regions that must not change
  notes.geojson     your located comments (pins on the map)
pipeline/         ← Python world generator (numpy/numba), staged and cached
viewer/           ← TypeScript web app: globe + map + layers + editor
docs/             ← lore, plan, stage reports
```

Generated outputs (heightmaps, climate grids, tiles) are **build products**: they're
rebuilt from `world/` and never edited by hand. They're stored outside git (GitHub release
assets for caches, static hosting for viewer tiles).

### 3.2 The three resolution tiers (how 200×+ zoom works)

Pre-rendering the whole planet at 20 m/pixel would take hundreds of GB, so detail comes in tiers:

| Tier | Resolution | What lives here | How it's made |
|---|---|---|---|
| **T0: Tectonic** | ~80 km cells (~100k spherical Voronoi cells) | plates, crust age/type, provinces, motions | simulated + your edits |
| **T1: Physical** | ~2–3 km cells on a **cube-sphere** (6 faces × ~4–8k²) | elevation, monthly climate, ice, rivers, lakes, coasts, soils, biomes, magic fields, plus per-cell **terrain character** | full physical simulation (erosion, flow, climate) |
| **T2: Detail** | down to ~15–30 m/px | landform micro-relief, small streams, lake clusters, coastline intricacy, dunes, karst | **generated on your GPU in the browser** from T1 data and fixed seeds: identical every visit, consistent with T1 |

- **Cube-sphere, not equirectangular:** cells have near-equal area, nothing distorts at the poles, and erosion and flow-routing behave the same everywhere.
- **Terrain character channels** are what keep T2 looking right. Each T1 cell records which local generator applies and with what parameters: alpine, glacial trough, shield-lake country, dune field (plus wind direction), karst, badlands, volcanic, floodplain, delta, and so on. Without these, the detail would be generic noise.
- **Rivers and coasts are vectors.** The river network comes out of T1 flow routing as graph data (order, discharge, width). In T2 it's refined further (meanders, braids, distributaries), and the detail terrain is carved to fit the river, so channels and valleys always agree. Small streams below T1's resolution are spawned procedurally per tile and always drain into the parent network.
- **Zoom range:** the whole planet on screen is ~30 km/px. The baked T1 data covers about 15× zoom. T2 extends it to ~1000–2000× (15–30 m/px). Street-level detail (~1–2 m/px) is possible later for cities only.

### 3.3 Viewer

- **CesiumJS** (to be confirmed in Stage 0), configured with this planet's ellipsoid. It supports a 3D globe, a 2D map, smooth deep zoom with no polar cut-off, terrain level-of-detail, vector lines and labels, and clicking to inspect. If it fights us, the fallback is a custom WebGL2 cube-sphere renderer.
- **Rendering on the GPU from data**, not pre-painted pictures. The viewer receives data tiles (height, biome mix, vegetation, snow, water) and paints them in a shader. Switching styles or seasons is instant, and the download stays small.
- **Styles:** realistic satellite-like shaded relief (default); hypsometric atlas; antique/parchment atlas (later); a plain data view for each layer.
- **Month slider:** snow cover, monsoon green-up, dry-season browning, sea ice and flood extents through the year.
- **Inspect tool:** click anywhere to see elevation, plate, rock/province, climate class and monthly charts, biome, drainage basin, river order and discharge, substrate density and mana, and any anomaly.
- **Version compare:** a swipe slider between builds (e.g. v0.3 and v0.4) so you can see what your feedback changed.

### 3.4 Layers (all toggleable)
Elevation/bathymetry · hillshade · tectonic plates & motions · boundary types · geologic
provinces (cratons, shields, orogens by age, rifts, LIPs, hotspot tracks) · crust age ·
LGM ice extent & glacial landforms · coast types · monthly temperature · monthly
precipitation · winds (by season) · pressure belts / ITCZ · ocean currents & SST · sea ice ·
climate classes (Köppen + extended) · biomes · vegetation fields · soils · drainage basins
& divides · rivers (by order) · lakes (fresh/saline/ephemeral) · wetlands & floodplains ·
substrate density · mana flow & pools · magical anomalies · eclipse tracks · biogeographic
realms · graticule & scale · labels (placeholder feature names) · *(Phase 2: peoples,
settlements, routes, polities, sites)*.

### 3.5 Editing and feedback loop

1. **Text feedback**, e.g. "more fjords on the north-west coast". I translate it into changes in `world/`.
2. **In-map editor**, built into the viewer:
   - **Comment pins.** Drop a note at a location ("make this a long rift lake"). Text feedback with an exact location attached is the most useful kind.
   - **Paint and draw tools:** land/sea, raise/lower (an intent, not a final height), draw or move plate boundaries and set their type, place features (rift, hotspot, inland sea, delta, volcano, archipelago, magical anomaly), terrain-character brushes (fjord, karst, dunes, badlands), and **lock region**.
   - **Export** saves an edits file. You attach it in chat (or upload it to `world/inbox/` on GitHub); I merge it, rebuild and publish a new version.
3. **Determinism and locks.** Every stage is seeded and cached, so a change re-runs only the stages it affects. Locked regions keep their outputs exactly, and the boundary around them is feathered so the seams don't show.

### 3.6 Hosting and compute
- The pipeline runs in these cloud sessions. Heavy intermediate results are cached as GitHub release assets, so a later session doesn't recompute everything.
- The viewer and its data tiles go on **GitHub Pages** (~1 GB limit, which should be enough for T1 data). If we outgrow it, the tiles move to Cloudflare R2.
- Targets: a modern Mac with desktop Chrome or Safari. WebGL2 is required, WebGPU is optional.

---

## 4. The physical pipeline (what each stage computes)

Each stage reads only earlier outputs plus `world/` controls, so changing an input
recomputes everything downstream of it.

### Stage P1: Tectonics
- About 12 major plates and 20–30 microplates, each with an Euler rotation pole, so motions are physically valid on a sphere. Every boundary point is classified as convergent (ocean–continent, ocean–ocean or continent–continent), divergent or transform, with a relative speed.
- **Geologic history layer** (authored, then checked by the sim): cratons and shields, old eroded orogens (Appalachian/Ural-type sutures from former collisions), failed rifts (aulacogens), large igneous provinces, past and present hotspot tracks, and matching coastlines left by a supercontinent breakup.
- The landmass shapes are refined to agree with the tectonics: active margins get narrow shelves, passive margins wide ones, and island arcs, back-arc seas and microcontinents go where the plates put them.

### Stage P2: Base elevation and bathymetry
- Uplift fields from boundary type and speed: collision belts with plateaus behind them, Andean coastal cordilleras with volcanic arcs, island arcs with trenches, rift shoulders with grabens, old orogens worn down, low shield interiors.
- Seafloor depth follows crust age (ridges ~-2.6 km, abyssal plains ~-5.5 km), with trenches to ~-9 km, fracture zones, seamounts and guyots, oceanic plateaus, shelves, slopes, submarine canyons and fans.
- Isostasy is applied, and heights are capped to match the 1.2 g gravity (magic exceptions come later).

### Stage P3: Climate pass 1 (rough)
- A quick annual-mean climate, run for **today** and for the **LGM** (colder, with sea level 120 m lower).
- Output: the extent of the last glaciation (ice sheets, mountain glaciers, permafrost), which feeds the erosion stage.

### Stage P4: Erosion and landform sculpting
- **Fluvial erosion** with a stream-power model (FastScape-style implicit solver), plus hillslope diffusion and sediment deposition. This produces dendritic valleys, alluvial fans, piedmonts, floodplains and deltas.
- **Glacial sculpting** inside the LGM ice footprint: U-shaped valleys, fjords overdeepened below sea level, cirques, moraines, drumlin fields, and scoured shields studded with irregular lakes (Canadian Shield / Finland style).
- **Special landforms by conditions:** wind-aligned dune seas, karst on wet limestone, badlands on dry soft rock, canyons where rivers cut through rising plateaus, volcano cones and calderas.
- **Coast classification:** fjord, ria, cliffed, skerry, barrier island and lagoon, tidal mudflat, delta, estuary, mangrove, coral reef and atoll, volcanic, dune coast. Driven by tectonics, glacial history, sediment supply, wave energy, tidal range and temperature.
- Elevation and climate are run alternately twice, since each affects the other.

### Stage P5: Climate (final)
- Monthly time steps. Insolation from the 28° tilt; energy balance; lapse rate; continentality, which in deep interiors produces huge summer–winter swings.
- **Pressure belts and winds:** the ITCZ, subtropical highs, subpolar lows and polar highs migrate with the seasons. Thermal lows over continents in summer and cold highs in winter drive **monsoons**. Trade winds, westerlies and polar easterlies come out of these belts rather than being drawn in.
- **Ocean currents:** wind-driven gyres with western intensification. Warm poleward currents run along east coasts and cold equatorward currents along west coasts, with upwelling, coastal fog deserts, and sea ice.
- **Moisture transport:** evaporation from the ocean is carried by the winds and rained out by orographic lift, convergence and convection. This produces realistic **rain shadows**, wet windward slopes and dry interiors.
- **Climate intents** (`world/climate/intents.yaml`): the author places the great rainforests and deserts. They stand in for the forest-transpiration and desert-subsidence feedbacks a 1° model can't grow by itself.
- **Climate classes:** full Köppen–Geiger, plus extended classes this world has and Earth lacks or merges (e.g. distinct cold-fog coasts, hyper-continental cold steppe, perhumid montane cloud zones). Fantasy climate effects are applied in P8.

### Stage P6: Hydrology
- Depressions are filled with lakes (priority-flood), flow is routed downhill, and **discharge** comes from runoff (precipitation minus evaporation, plus snow and glacier melt by month).
- **Rules:** rivers only merge downstream. They split only at deltas, alluvial fans, inland deltas or rare bifurcations, and **never run coast to coast**. Their sources are wet highlands and glaciers.
- **Lakes by origin:** rift (long, deep), glacial (clustered), crater, oxbow, tectonic, and endorheic. A normal lake has a single outflow. An arid endorheic basin gets a salt lake, salt pan or playa, decided by a water-balance calculation.
- **Wetlands and floodplains:** marsh, swamp, bog and fen, inland deltas, permafrost mires. Driven by flatness, wetness, drainage and permafrost.
- Watersheds and drainage divides, waterfalls at knickpoints, karst disappearing rivers and springs, seasonal (ephemeral) rivers in drylands. River width and depth are scaled by discharge.

- **Local geology at deep zoom (with Stage 9's T2 detail):** the kind of relief that makes a city's setting (Toronto: ravines, creeks, the Niagara Escarpment, the Oak Ridges Moraine, an old glacial-lake shoreline).
  - Dipping sedimentary layers make **cuestas and escarpments** with waterfalls where rivers cross them.
  - Small streams cut **ravine networks** into soft till and clay.
  - Glaciated plains get **drumlins, eskers, kames and moraine ridges**.
  - Old **glacial-lake and sea shorelines** become bluffs and terraces.
  - Lava plateaus get basalt cliffs, and river terraces step down valley sides.
  - Driven by the geologic province, LGM ice, rock layering and the Stage 6 river network, so every creek drains somewhere real.

### Stage P7: Soils and biomes
- **Soils** from climate, parent rock, age and glaciation: loess, volcanic ash, laterite, podzol, chernozem, permafrost, saline, alluvial. They're needed for vegetation now and for farming in Phase 2.
- **Continuous vegetation fields** (tree cover, leaf type, evergreen vs deciduous, greenness by month) rather than hard polygons, so biomes **blend gradually**. Rivers form **riparian corridors** through dry land, and hard edges appear only at crests, coasts and faults.
- **Vertical zonation** from the steeper lapse rate: forest, then montane, then subalpine, then alpine meadow/páramo, then bare rock, then permanent snow.
- **Natural fantasy biomes** placed where their conditions occur: canopy-deck jungle, coral-tower archipelagos, and the rest of `biomes-and-geography.md` once you send it.

### Stage P8: Magic as a geographic sphere
Magic acts on land, water, air and life just as geophysics does, and it is computed the same way.
- **Substrate density (fixed in time):** dense on old, stable ground (cratons, ancient basins, old forests); thin on young, broken ground (recent rifts, volcanic margins, active faults). Derived from the tectonic age and stability layers, plus your edits.
- **Mana flow and pooling:** mana collects in low, enclosed, long-lived ground and drains from heights and broken land. This is modelled like a second hydrology over the substrate, giving mana basins, flows and sinks.
- **Anomalies placed by rule**, using the *Cause* and *Where* fields of each catalogue entry. Examples: Giant-Growth Basins in dense, ringed, warm basins; Fade Country on thin rift land; Stillwater Lakes on dense plateau lakes; Climbing Waters on isolated old massifs; Mana-Tide Flats on broad coasts with large tides; Eclipse Tracks computed from the two moons' orbits. Power-held places (Standing Storm, Heaped Sea, Wandering Massif) are placed by design.
- **Physics-breaking geography:** floating rock masses over extreme substrate nodes, a Standing Storm's permanent rain field, uphill streams, a Heaped Sea's raised water. Each anomaly feeds back into the earlier stages (P2, P5, P6, P7) as a modifier: a Ward-Line cuts the rain field, Climbing Waters reverses flow routing locally, a Weather-Scar adds a band of rain.
- History-driven anomalies (battlefields, Godfalls, Brought Sea, Mill-Blight and so on) wait for Phase 2, when there's history to explain them. Some slots can be reserved earlier.
- Density target: **rare.** A few dozen anomalies per continent, mostly valley- to province-sized, and only a handful large enough to see on a continent-wide view.

### Stage P9: Biogeography (groundwork)
- **Barrier analysis:** distance across open water (including LGM land bridges), mountain crests, desert width and climate gaps. These define **biogeographic realms and provinces** and an **endemism index**, so isolated continents and islands get distinct ecosystems.
- Flora and fauna come later (see Bookmarks).

---

## 5. Stage-by-stage iteration plan (deliverables and feedback checkpoints)

Every stage ends with a **published viewer build** and a short **stage report**
(`docs/reports/`). The report covers what changed, the decisions I made, and specific
questions for you. Early stages are cheap to change; later ones build on what you've approved.

| # | Stage | You get | Your review focus |
|---|---|---|---|
| **0** | **Foundations** | Repo skeleton, planet constants, cube-sphere grid, viewer shell (globe/map, graticule, layer panel, inspect, comment pins, edits export), your sketch digitised and draped on the globe, deploy pipeline | Does the viewer feel right? Is the sketch read correctly? |
| **1** | **Continents and tectonics** | Plate map and motions, boundary types, geologic provinces, **revised landmasses** (peninsulas, isthmuses, inland seas, archipelagos, southern lands, polar continent), coarse land/sea with a rough relief preview, required-landscape checklist marked on the map | **The biggest feedback round.** Shapes, sizes, positions, where the ranges go |
| **2** | **Elevation and bathymetry** | Pre-erosion relief, plateaus, arcs, trenches, ridges, shelves, hotspot chains | Mountain placement and height, ocean floor |
| **3** | **Rough climate and glacial history** | Annual climate for today and the LGM; ice-sheet extent | Which regions were glaciated |
| **4** | **Erosion and coasts** | Eroded T1 terrain, glacial landforms, coast types | Terrain character, coastline types |
| **4b** | **Deep-zoom prototype** | T2 detail synthesis for one test region, from planet view down to ~25 m/px | Is the detail convincing? Tune the generators |
| **5** | **Final climate** | Monthly temperature and precipitation, winds, pressure belts, currents, SST, sea ice, monsoons, climate classes | Where deserts, rainforests and monsoon zones fall |
| **6** | **Hydrology** | Rivers, lakes (fresh/salt), wetlands, deltas, watersheds, waterfalls | River courses, great rivers, lake districts |
| **7** | **Soils and biomes** | Vegetation fields, biome map, vertical zonation, riparian corridors, natural fantasy biomes, satellite render v1 | The overall look; biome distribution |
| **8** | **Magic** | Substrate and mana layers, natural and power-held anomalies, magical landforms fed back into terrain, climate and rivers | Which wonders go where, and how rare |
| **9** | **Full deep zoom and polish** | T2 everywhere, atlas style, placeholder feature labels, month slider, version compare | Exploration feel; performance |
| **10** | **Biogeographic realms** | Realms, barriers, endemism | Groundwork for flora and fauna |

After **Stage 1**, locks let you freeze approved continents while others are still being revised.

### Phase 2: Human (and non-human) geography (later)
1. **Peoples and their habitats:** a habitat-preference model for each people, including non-human ones that may prefer what humans avoid (e.g. cold, dense-substrate, aquatic, high-altitude or subterranean settings).
2. **Carrying capacity:** from climate, soils, water and magic (Charnel Terraces, Bright Springs, mana-fed farmland).
3. **Culture placement:** match the palette to its required landscapes and spread cultures across regions, with cultures and polities kept separate.
4. **Settlements:** at confluences, fall lines, harbours, fords, passes, oases and resource nodes, with a rank hierarchy (many small places, few large). **Most land stays wild.**
5. **Routes:** least-cost overland paths through valleys and passes, navigable rivers, sea lanes that follow winds and currents, straits and isthmuses, with fortified border towns and toll points.
6. **Polities:** borders only where people actually are, bent by history, with frontiers, unclaimed wilds and collapsing states.
7. **Non-settlement sites:** shrines, oracles, Bright Springs, dangerous anomaly zones, ruins, and history-driven anomalies (battlefields, Godfalls, Brought Sea, Mill-Blight…).
8. **Settlement footprints** at deep zoom: walls, districts and fields, with streets later for selected cities.
9. **Names:** placeholder feature names for now, then layered names in conlang phonologies.

### Bookmarks (deferred by agreement)
- Flora and fauna for each biogeographic realm
- Non-human and part-human peoples, and their habitat needs
- `biomes-and-geography.md` (the natural fantasy biomes) — to be added to `docs/lore/`
- Street-level city detail
- Conlangs and real naming

---

## 6. Decisions log

- **D1 — Day length:** 25 Earth-hours, 3 circulation cells per hemisphere (Earth-like belts; Hadley cell edge ≈ 27°). *(decided)*
- **D2 — Hosting:** public repository, GitHub Pages. *(decided)*
- **D3 — `biomes-and-geography.md`:** received; saved as `docs/lore/biomes-and-geography.md`. Part B (natural biomes) is placed in Stage 7; Part C (magical places) belongs to Stage 8.
