# Stage 4 report: Erosion and coasts

**Status:** published overnight together with Stages 2, 3, 4b and 5. Review focus: **terrain character and coastline types.**

Code: `pipeline/worldgen/erosion.py` (numba-compiled erosion kernels) and `pipeline/worldgen/stages/s04_erosion.py`.

## Rivers carve the terrain
The Stage 2 relief was "fresh" tectonic relief: smooth-flanked ranges with no drainage. Stage 4 runs a landscape-evolution model on the whole 5.9 km grid (25 million cells). It uses the **stream-power law** that geomorphologists use, solved implicitly as in the FastScape model.

- **Drainage.**
  - Every land cell drains to its lowest neighbour, including across the cube-face seams.
  - Closed depressions are filled to their spill level, which creates flat sediment-floored basins.
- **Rivers and slopes.**
  - Erosion grows with the water a channel carries. Water is weighted by Stage 3 rainfall, so wet windward ranges are cut deeper than dry ones.
  - Below a channel-head threshold, slopes only creep (hillslope diffusion). This keeps sharp crests and spurs between the valleys instead of rounding everything off.
- **Rock strength.**
  - Soft platform sediments and fold belts erode fastest.
  - Old shields and volcanic plateaus erode slowest.
  - A noise field varies the rock strength within each province, so neighbouring valleys differ.
- **Totals.** Land lost 22 m on average (up to 6.7 km in the deepest gorges).
  - The highest rock peaks are ~7.5 km, and they all carry glaciers.
  - The highest ice-free summit is 6.2 km.
  - Ice-sheet domes on the polar continents rise to 8.2 km at their surface.

The result is a **dendritic valley network** on every range, with major valleys following the structural grain. The largest drainage basins are 9.6, 7.7, 7.6 and 7.4 Mkm². The Amazon basin is 7 Mkm², for comparison. The rivers themselves are drawn in Stage 6. The *Drainage (preliminary)* layer shows where they will run.

## Glacial landforms
Inside the LGM ice footprint from Stage 3:
- **U-shaped troughs:** valleys are widened and deepened towards their floors.
- **Fjords:** where glacial troughs reach the sea poleward of ~38°, they are overdeepened 250–750 m below sea level. These are the long, deep inlets of the Norway and Patagonia type, found on high-relief glaciated coasts.
- **Moraine belts:** low ridges of piled-up debris along the LGM ice-sheet margin, like the Great Lakes or the North German Plain.
- **Glacial scour:** knock-and-lochan country on the shields the ice scraped bare. Stage 3's lake districts sit here.

## Coast types
Every coastal cell gets one of 14 types. They are decided by:
- tectonic setting (active or passive margin, volcanic);
- glacial history;
- relief, shelf width, river discharge and wave exposure;
- climate (rainfall, sea temperature).

| Type | Where |
|---|---|
| Fjord | Glaciated, high-relief coasts with deep troughs |
| Skerry / strandflat | Glaciated low coasts: rocky islets (Finland, Maine) |
| Ria | Drowned river valleys on hilly, unglaciated coasts (Galicia, Brittany) |
| Cliffed | Active margins and steep coasts |
| Delta | Mouths of the biggest rivers |
| Estuary | Mouths of mid-sized rivers |
| Barrier island & lagoon | Wide sandy shelves off low plains (US Gulf and Atlantic coasts) |
| Tidal flat | Very wide shelves with gentle relief (Wadden Sea) |
| Mangrove | Warm, wet, sheltered coasts |
| Coral reef | Warm, clear water with narrow shelves |
| Volcanic | Arcs and hotspot islands |
| Dune coast | Dry low coasts (Namibia, Sahara) |
| Ice coast | Ice-sheet fronts |
| Plain / beach | Everything else |

The *Coast types* layer shows them as a coloured band; *Inspect* gives the type at a point.

**Share of coastline by type**

| Type | Share |
|---|---|
| Plain / beach | 26 % |
| Ice coast | 20 % |
| Barrier island & lagoon | 13 % |
| Skerry / strandflat | 9 % |
| Mangrove | 7 % |
| Tidal flat | 7 % |
| Coral reef | 6 % |
| Dune coast | 4 % |
| Ria | 3 % |
| Cliffed | 2 % |
| Fjord | 1 % |
| Volcanic | 2 % |
| Estuary and delta | 0.6 % |

- In the first pass about a third of the coast was barrier islands, against roughly a tenth on Earth. They now need a wider shelf and lower relief, and come in broken chains.
- **Cliffs are under-counted.** On Earth most coasts are rocky. Here the 5.9 km grid smooths coastal cliffs into gentle slopes, so they rarely register. Cliffs belong to the deep-zoom detail (Stage 9).

## Other landforms
- **Dune seas (ergs):** in the driest warm basins.
- **Karst:** in wet limestone platforms.
- **Badlands:** in semi-arid sedimentary uplands.

## Layers
*Coast types*, *Landforms* and *Drainage (preliminary)*. The shaded relief and elevation now show the eroded terrain.

## Questions for you
1. **Terrain character:** zoom into a few ranges. Are the valleys deep and dense enough, or too much? Erosion can be stronger (older, more worn ranges, like the Appalachians) or weaker (younger, sharper, like the Himalaya). This can differ by continent.
2. **Coastlines:** any coast you picture differently? Examples: "the west coast of X should be fjords", "the inner sea should have deltas and lagoons". I can override types by region.
3. **Fjords:** these depend on the Stage 3 glaciation. If you want fjords somewhere specific, that region needs high relief and LGM ice.
