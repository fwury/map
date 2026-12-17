# Stage 6 report: Hydrology

**Status:** done; the river look has had several rounds of review. This report was written after the rest of Stage 6, together with a final river rendering pass (last section).

Code:
- `pipeline/worldgen/stages/s06_hydrology.py`: water balance, lakes, discharge, the river network, wetlands and features.
- `pipeline/worldgen/hydro.py`: the monthly soil-water bucket and groundwater store.
- `pipeline/worldgen/export/rivers.py`: smooths river courses on the sphere, derives the channel form and writes the river chunks.
- `viewer/src/detail/rivers.ts`: the deep-zoom river renderer. `worker.ts` composites it with lakes and wetlands.

## How it works

### 1. Water balance
Each cell runs a monthly soil-water bucket with three stores: snow (accumulates below freezing, melts with a degree-day rule), soil moisture and groundwater. Potential evaporation uses Thornthwaite, raised in dry air. What the soil cannot hold runs off, and groundwater drains slowly, which keeps rivers flowing in the dry season.

### 2. Closed basins come back
Stage 4 filled every depression so erosion could route water. In arid tectonic basins and rift valleys, part of the Stage 2 depth is restored: in a dry climate rivers cannot cut an outlet or fill the basin with sediment. Moraine-dammed and ice-scoured hollows from Stage 4 stay as they are.

### 3. Lakes by fill-and-spill
Every depression fills from upstream down. It either overflows, giving an open lake whose river leaves by the outlet, or stops where evaporation from its surface balances the inflow, giving a terminal salt lake. A terminal lake shrinks to that balance size and leaves salt flats around it. Lakes are classified by origin: glacial, rift, crater, tectonic basin, terminal salt lake, thermokarst, floodplain, coastal lagoon, volcanic-dammed and dry playa.

### 4. Discharge and regimes
Runoff is routed down the D8 network, across cube-face seams. In drylands, channels lose water to their beds: desert wadis die out, while rivers fed by distant mountains cross the desert (as the Nile does). Monthly routing gives each river a regime (perennial, seasonal or ephemeral) and its high- and low-water months.

### 5. River network
- Channels are traced into links with Strahler order, main stems (Hack's law), distance from the mouth, and width and depth from hydraulic geometry (width ≈ 4.5 √Q).
- Deltas get distributary fans.
- Rivers ending in flat dry basins get inland deltas (Okavango type).
- Karst rivers sink and rise again at springs.

### 6. Wetlands and features
- **Wetlands** are typed by climate, soil and flooding: floodplain, swamp forest, marsh, bog, fen, permafrost mire, inland delta, salt marsh, salt pan and mangrove.
- **Features:** waterfalls and cataracts at knickpoints, karst springs, sinking rivers, oases and hot springs.

## Numbers

| | This world | Earth (for scale) |
|---|---|---|
| Land area | ~257 M km² | 149 M km² |
| Runoff to the sea and lakes | 182,000 km³/yr (691 mm on land) | ~40,000 km³/yr (~300 mm) |
| Evaporation from land | 591 mm | ~500 mm |
| Land draining to no sea (endorheic) | 19 % | ~18 % |
| Lakes | 7,739 lakes, 2.22 M km² (0.86 % of land) | ~2.7 M km² incl. the Caspian |
| of which terminal salt lakes | 0.88 M km² | Caspian 0.37 M km² |
| Salt flats (playas) | 22,000 km² | |
| Highest Strahler order (6 km cells) | 6 | |
| Channel regimes | 90 % perennial, 3 % seasonal, 7 % ephemeral | |
| Wetlands | 7.3 % of land; floodplains 4 %, swamp forest 2 % | ~6–9 % |
| Deltas | 60 at the sea, 7 inland | |
| Features | 400 waterfalls, 80 cataracts, 120 karst springs, 60 sinking rivers, 160 oases, 120 hot springs | |

The world is wetter than Earth: about 1,300 mm of rain on land against Earth's ~800 mm. This comes from the Stage 5 climate. The biggest rivers are therefore Amazon-sized and there are several of them:

| Mouth (lat, lon) | Discharge m³/s | Basin M km² | Length km | Peak month |
|---|---|---|---|---|
| 6.4, 113.0 | 212,000 | 2.8 | 4,281 | 12 |
| −1.2, −110.8 | 195,000 | 1.5 | 2,793 | 6 |
| −4.5, 135.8 | 167,000 | 3.0 | 6,590 | 2 |
| 14.7, 104.3 | 128,000 | 5.5 | 5,949 | 5 |
| 18.1, −120.8 | 124,000 | 2.8 | 4,839 | 8 |
| −40.1, 144.3 | 52,000 | 5.8 | 7,896 | 1 |

The largest lakes are terminal salt lakes in the dry interiors (188,000, 116,000, 114,000 and 106,000 km²); the largest open lake is a 20,000 km² rift lake at −1.5, 80.7.

## How rivers are drawn

The pipeline exports river lines with a channel form per vertex:
- meander angle;
- braiding and anabranching;
- floodplain width;
- slope and confinement;
- estuary funnel;
- a continuous meander phase.

The viewer builds each river at deep zoom from:
- **Course:** a smoothed valley axis plus a lateral offset. The offset combines irregular bends on the meander phase, valley-scale loops on lowland small and mid-sized rivers, and wander at fixed scales from 90 m to 12 km. It stays inside the valley the relief carved.
- **Channel:** width varies along the river (pools, narrows, lake-like broads). Point bars and islands are drawn in one along/across frame per river. Braided rivers draw their whole belt of threads and bars. Rapids appear in steep, confined reaches.
- **Floodplain:** a green band that follows the meander belt, with a lobed edge.
- **Junctions:** tributaries join at 20–35° to the main river's flow.
- **Deltas and estuaries:** deltas branch three levels deep; estuaries widen 3–8× toward the mouth.
- **Lakes beside the river:** oxbow lakes on lowland meanders; small lakes along big rivers fill in with sediment.

## Final river pass (this session)

You said the rivers still looked off. Before and after (left and right) for the same views:

![Rivers before and after](img/stage-06-rivers-before-after.jpg)

 The screenshots showed six problems; all are dealt with below.

1. **Rivers jumped at tile edges.** This was the main cause of the broken look. It was a real bug: the river raster squeezed east–west distances by cos(latitude), so at 39° a river was drawn up to ~60 px away from where the next tile drew it. There were two further sources of mismatch:
   - A tile merged a river's segments only when all of them were near that tile.
   - A tributary's link to the bent main river depended on which part of the main river the tile happened to draw.
   
   I fixed all three. Bends also now switch on at a fixed size instead of fading in with zoom. A test that renders a tile and its four children now agrees to within anti-aliasing: on a mountain river, mismatched pixels went from 81–89 % to 7–19 %.
2. **Oversized oxbows.** Oxbows were near-closed rings up to ~30 km across. They are now crescents about 1–2 channel widths in radius, at most 3.5 km.
3. **Long streaky bars.** Braided bars were stretched about 8:1 along the flow. They are now lens-shaped (about 3–4:1). A braided river that is too narrow to resolve now shows as a water-and-gravel line instead of a thin thread with dashes.
4. **Flat blue water.** Water colour now varies: silt-laden rivers (braided rivers and big lowland rivers) run grey-green to brown, upland streams stay clear blue, and wide channels darken along the deep line.
5. **Pond confetti.** Wetland ponds now cluster in patches instead of sprinkling evenly.
6. **Small rivers missing from some views.** Not a rendering failure: the drawn course wanders up to ~2.5 km from the raw line, so the river was outside a 5 km-wide test frame. Checking this turned up two real bugs:
   - **Straight creeks.** On lowland plains, a small river's wander added up to more than the "stay in the valley" limit allows. The limit then pinned the course at a fixed offset, flattening every bend into a dead-straight run. Now only the broad swing is limited, and bends and loops ride on top of it.
   - **Dead-end delta channels.** Side branches were grown on every delta stretch, including inner ones that end at a fork on land, so they stopped short as round-ended stubs. Delta stretches also drifted apart at their forks. Branches now grow only on stretches that reach the sea, and every stretch keeps both of its ends in place.

## Open questions

1. **Wetter than Earth.** Do you want this? Runoff is about 2.3× Earth's per unit of land. If you want drier continents, the lever is in Stage 5 (precipitation), not here.
2. **Several Amazon-class rivers.** Five rivers carry over 120,000 m³/s. That follows from the climate, but the scale of the drawn deltas and floodplains follows from it too.
