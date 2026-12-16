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
