# Stage 1 report: Continents and tectonics (first pass)

**Status:** first pass published; this is the big feedback round.

## What changed
- **Landmasses redesigned.** Your sketch is now only a heavily blurred guide (~230 km blur): it sets roughly where land is, not the shapes. The shapes come from domain-warped fractal noise across 9+ octaves, down to the ~6 km grid, plus extra roughness on high-latitude coasts (future fjords and skerries) and on active margins. The straight edges from the pasted sketch pieces are gone.
- **Land fraction: 34.1 %** (target 35 %).
- **Additions** (all listed in `world/landmass/intents.yaml`, which is easy to edit):
  - a south-polar continent (it will carry the southern ice cap)
  - an Australia-sized island continent in the southern central ocean
  - an equatorial **bridging archipelago** joining the western and eastern landmasses, with a southern spur
  - a south-eastern archipelago
  - an enclosed **Middle Sea** (Mediterranean-type) with a strait
  - an equatorial sea of islands in the far east
  - a north-polar ocean
  - a **Great Plateau** (Tibet analogue) with a rim range
- **Plates:** 35 plates (13 major, 22 minor), each rotating about its own Euler pole at realistic speeds (mostly 10–60 mm/yr). Turn on *Tectonic plates & boundaries* to see the arrows and hotspots.
- **Boundaries** are classified convergent, divergent or transform, crossed with the crust type on each side:
  - continent–continent → broad collision belts and plateaus
  - ocean–continent → coastal cordilleras with a trench offshore
  - ocean–ocean → **island arcs** with trenches
  - divergent on land → **rift valleys** with raised shoulders
  - divergent at sea → **mid-ocean ridges**
- **16 hotspots** with age-graded island and seamount chains trailing along their plate's motion.
- **Geologic provinces layer:** shields, platforms, young and old orogens, plateaus, rifts, arcs, shelves, ridges, trenches, abyssal basins and hotspot volcanics. The *Inspect* tool shows the plate, province and boundary type at any point.

## Revision 1.1 (after your feedback)
- **Plate boundaries no longer show as seams.** Every feature along a boundary (mountain belts, cordilleras, trenches, arcs, rifts) now varies in width, wanders up to ~140 km off the mathematical boundary, and comes and goes along its length. Where plates barely converge it fades out, and switches between boundary types are smoothed, so ranges and arcs come out segmented and irregular rather than as continuous lines.
- **Polar ice added** (provisional, from an Earth-calibrated temperature-by-latitude-and-altitude rule; the climate model in Stage 3 will replace it):
  - ice sheets cover 2.1 % of the surface (Earth: ~2.9 %): the south-polar continent plus Greenland-type caps
  - mountain glaciers on cold peaks
  - perennial sea ice on 4.3 %, around the north pole and the southern ice coast
  - the ice sheets add up to ~3 km of thickness to the land surface beneath
  - *Inspect* shows the ice type

## Not yet (by design)
- **Relief is structural, not eroded.** Mountains are smooth belts with no valleys. Stage 2 refines the heights, and Stage 4 erosion carves the actual valleys, river networks, fjords and lake districts.
- **The 2D sketch distortion isn't explicitly corrected.** High-latitude shapes are re-made by the noise anyway, and the 3D globe shows true sizes.
- **Plates are randomly seeded.** Their motions are physically consistent, but not yet hand-tuned to put specific ranges where the cultures need them (see the checklist below).

## Required-landscape check (first look)
| Need | Status |
|---|---|
| Bridging archipelago | ✅ equatorial, between the western and eastern continents |
| Mediterranean-type inland sea | ✅ "Middle Sea", ~30–40°N; its climate is confirmed in Stage 5 |
| Tibet-type plateau | ✅ Great Plateau (intent), plus collision plateaus elsewhere |
| Remote ocean island chains | ✅ hotspot tracks; more can be added |
| Island arcs / volcanic highlands | ✅ several arcs and cordilleras |
| Rift lakes | 🟡 rifts exist; lakes come in Stage 6 |
| Coral-tower archipelagos | 🟡 warm shallow shelves exist; placed in Stage 7 |
| Great rivers, twin-river basin, monsoon delta, steppe, Sahel, deserts, rainforest basins | ⏳ depend on climate (Stage 5) and hydrology (Stage 6) |

## Questions for you
1. **Shapes:** which continents or coasts do you like, and which don't you? Pins are best for this.
2. **More or less fragmented?** Do you want more inland seas, fewer big lumps, more peninsulas?
3. **Mountains:** any range you want moved, added or removed? I can steer plate boundaries directly in `world/tectonics/plates.yaml`.

## Revision 1.2: fractal plates, natural volcanism, real mountain texture, deep zoom

Feedback addressed: pixels and squares when zooming, straight and regular archipelago, blob islands, plate borders not fractal enough, artificial Hawaii-like chain, tube-like ridges along boundaries, too many tiny islands, Google-terrain palette.

**Plates.** Power-law sizes (8 large, 10 medium, 30 micro). Two more warp octaves make boundaries wiggle at every scale down to the grid. Mid-ocean ridges are cut into ~420 km segments offset by up to 230 km along transform faults (the classic stair-step), fading out where the boundary turns transform or convergent.

**Mountains.** Collision belts, cordilleras, rift margins and old orogens are now smooth, segmented envelopes multiplied by a ridge-and-valley texture. The ridged noise is stretched along strike in each plate pair's frame, mixed with isotropic dissection. That gives belts of many parallel crests instead of single smooth tubes. Rift shoulders were reduced. Uplifted belts no longer contain sea-level holes.

**Volcanism** (`worldgen/volcanic.py`).
- Hotspot chains:
  - eruptions at irregular, exponentially spaced intervals
  - a waxing and waning plume, lateral wander, and twin or triple edifices (Kea/Loa-like)
  - elongated shields with noisy outlines
  - a bend where the plate motion changed
  - thermal subsidence and erosion with age, and atolls in the tropics
  - a broad swell around the active end
- Continental hotspots make small volcanic fields, not domes.
- About 20k seamounts follow a power-law height distribution, clustered in provinces. About 200 of them breach the surface.

**Archipelagos.** Islands thin out gradually toward the region edge (no rim). Big shelf islands get ridged arms. There are more and denser volcanic arcs, plus scattered islets inside the region only.

**Palette.** Google-terrain-like: mint lowlands, pale grey-white highlands, flat light-cyan water, slope shading.

**Deep zoom (T2, `viewer/src/detail/`).** Above the baked zoom (z4, ~5.9 km/px), relief tiles are synthesised in web workers:
- bicubic upsampling of the elevation tiles
- 3D fractal detail on the sphere, so tiles are seamless; amplitude follows local relief, ridged in mountains, livelier at coasts so new coves and islets appear
- re-thresholded coastline, hillshade, and ice from the tile blue channel with ragged edges

This works down to ~25 m wavelengths (z13). The 3D mesh uses the smooth upsampled surface; fine relief is in the shading. Default vertical exaggeration is now 2×.

## Revision 1.3: author masks, inland seas, polar ice

Feedback addressed: the southern inland sea should be a Mediterranean with a strait and an Italy/Greece-like archipelago; unnatural large inland seas; an odd polar archipelago; abrupt green-to-ice jumps.

**Author masks** (`worldgen/masks.py`, `world/landmass/masks.yaml`). An image the author paints can now set the coastline exactly. The relief under it stays procedural.
- Blue pixels are sea and green or white pixels are land.
- With `outline_defines_coast`, the thin dark line is the coast: each region it encloses takes its majority colour, so painted-over leftovers follow the line.
- The image is placed by its lon/lat footprint and blended in over `feather_px`. A few km of fractal wiggle is added at full-grid scale.
- Seas inside a mask are always kept, even if landlocked.
- The southern Mediterranean now comes from `reference/southern-mediterranean-edit-v1.jpg`: one sea, open to the ocean through the western strait, with the Greek-style archipelago opening into the eastern sea.

To add another edit, drop the image in `reference/` and add an entry to `masks.yaml`.

**Inland seas.**
- Land-locked seas smaller than ~3M km² are filled as lowland basins unless an intent or mask marks them as lakes or seas. They will return as lakes when hydrology arrives in Stage 5.
- The eastern marginal sea opens to the ocean through gaps in its island arc and gains two islands.
- The northern sea is reached through a winding two-step strait with an inner basin.
- The western gulf has an outlet.

**Polar.** The south-eastern polar archipelago was removed.

**Ice and tundra.**
- Ice is driven by temperature: sheets grow from cold cores outward with a ragged edge, and valley glaciers appear on cold highlands.
- Land shades through a grey-green tundra tint as it gets colder before turning to ice, so there is no hard green/white step.
- Mean temperature is stored in the elevation tiles (blue channel) so deep-zoom tiles blend the same way.

## Revision 1.4: archipelago tweaks, snowline palette, coasts, lakes

**Bridging archipelago.** The procedural archipelago is kept, with the author's tweaks applied from an annotated screenshot (`reference/bridging-archipelago-edit-v1.png`):
- Closed black outlines guide the new shapes of the islands they surround. They are rough pen drawings, so the island actually used is a real island shape from the author's reference `reference/island-shapes-v1.jpg`. That can be a whole island or a piece carved from a big one; pieces cut by the image frame are skipped. It is tried at every rotation and mirror, and the most irregular coastline that still fits the outline wins.
- A black X removes the island under it.
- Everything else stays generated.
- `pipeline/scripts/annotated_edit_to_mask.py` turns the annotations into an author mask. Magenta in a mask means "leave to the generator", and annotation lines (equator, tropics, red marks) are ignored. The screenshot is registered on the graticule.
- The mask is written at 24 px/degree so the borrowed coastlines keep their detail. Masks drawn on coarse screenshots can also set `roughen_km` to add fractal coast noise.

An attempt to compose the archipelago from cut-out island shapes was rejected: clusters of small islands beside big ones looked wrong.

**Palette.** Mountains no longer turn white with height alone. Slopes stay green, and colour is set by mean annual temperature after the lapse rate:
- bare grey rock from about the tree line (≈0 °C)
- perennial snow only on high ground colder than about −6 °C, so the snowline rises toward the equator

Deep-zoom tiles apply the lapse rate to the added fine relief, so snow sits on peaks, not in valleys.

**Coasts meet the sea at sea level.** Land used to keep its full height right up to the shoreline cell, so every mountain coast was a cliff several km high. That showed as a dark rim in the shading and as a wavy ledge with lumps at deep zoom, from upsampling overshoot. Now:
- Land rises from sea level over ~3 cells (~18 km, steep where mountains reach the sea).
- The sea floor deepens over ~2.5 cells.
- Volcanic edifices keep their own profiles.
- Distances are measured across cube-face edges (`sphere.cube_edt`).

**Lakes.** There used to be ice-scour-looking lakes everywhere. They came from the filled landlocked seas: those basins sat a few metres above sea level, and deep-zoom detail dipped them below it.
- Filled basins are now ordinary lowland.
- Deep-zoom detail can no longer cut pits below sea level anywhere inland.
- Lake country is placed on purpose: one large glacial lake district and up to four smaller ones. They sit on old hard rock at high latitude, ice-free today but recently deglaciated (`lake_district.npy`, exported as `lakes.png`).
- The deep-zoom renderer draws many small lakes there, elongated along the old ice flow and denser toward each district's core.
