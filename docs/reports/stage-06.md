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

These are after the climate was dried toward Earth's (see the last section). The earlier, wetter values are in brackets.

| | This world | Earth (for scale) |
|---|---|---|
| Land area | ~257 M km² | 149 M km² |
| Rain and snow on land | 892 mm (1,294) | ~800 mm |
| Runoff to the sea and lakes | 100,000 km³/yr, 381 mm on land (182,000; 691 mm) | ~40,000 km³/yr (~270–300 mm) |
| Evaporation from land | 508 mm (591) | ~500 mm |
| Land draining to no sea (endorheic) | 26 % (19 %) | ~18 % |
| Lakes | 8,204 lakes, 2.45 M km² (0.95 % of land) | ~2.7 M km² incl. the Caspian |
| of which terminal salt lakes | 1.26 M km² (0.88) | Caspian 0.37 M km² |
| Salt flats (playas) | 29,000 km² (22,000) | |
| Highest Strahler order (6 km cells) | 6 | |
| Channel regimes | 85 % perennial, 4 % seasonal, 11 % ephemeral (90 / 3 / 7) | |
| Wetlands | 5.4 % of land (7.3 %); floodplains 3 %, swamp forest 1 % | ~6–9 % |
| Deltas | 60 at the sea, 10 inland | |
| Features | 400 waterfalls, 80 cataracts, 113 karst springs, 60 sinking rivers, 160 oases, 120 hot springs | |

Runoff per area is still ~1.3× Earth's; drying further made the deserts and closed basins grow faster than the wet regions shrank (see the last section). The biggest rivers:

| Mouth (lat, lon) | Discharge m³/s | Basin M km² | Length km | Peak month |
|---|---|---|---|---|
| 6.4, 113.0 | 117,000 (212,000) | 2.7 | 4,233 | 12 |
| −4.5, 135.8 | 114,000 (167,000) | 3.1 | 6,461 | 1 |
| −1.2, −110.8 | 113,000 (195,000) | 1.5 | 2,793 | 6 |
| 18.1, −120.8 | 79,000 (124,000) | 2.4 | 4,647 | 8 |
| −0.4, −99.7 | 70,000 (117,000) | 2.5 | 3,981 | 6 |
| 14.7, 104.3 | 65,000 (128,000) | 5.1 | 5,941 | 5 |

Three are still in the Amazon's class (the Amazon carries ~209,000 m³/s); the rest are Congo-sized (~41,000 m³/s) or larger.

The largest lakes are terminal salt lakes in the dry interiors. The biggest, 344,000 km² at 35.6, −89.4, is Caspian-sized: with less rain its basin no longer fills to the outlet. Next come 159,000, 113,000 and 81,000 km². The largest open lakes are two rift lakes of ~19,000 km² (at −1.5, 80.7 and −1.8, −57.7).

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

## Drier continents

You asked for land about as dry as Earth's. Two changes in the Stage 5 moisture model (`climate2.py`, `s05_climate.py`):
- **Less ocean evaporation:** the evaporation scale went from 0.62 to 0.40, so the air carries less water inland. Global rain fell from 1,343 to 938 mm/yr (Earth ~1,000).
- **Lower ceiling on the wettest places:** rainfall above 1.4 m/yr (was 2.5) is compressed logarithmically. This dries the wettest mountains and rainforest cores without pushing more land into desert.

Climate groups (share of land, before → after): tropical 23 → 21 %, dry 20 → 27 %, temperate 24 → 21 %, continental 15 → 13 %, polar 18 → 18 %. On Earth the dry group covers ~30 % of land.

Going all the way to Earth's ~800 mm on land would have meant cutting ocean evaporation further. That grew the desert under 250 mm/yr to nearly 30 % of the land, so I stopped at 892 mm.

![Four continents before (left) and after (right) the drying](img/stage-06-drier-before-after.jpg)

The encyclopedia followed the new feature list: 111 articles moved to their feature's new ID with their text kept, and new features were trimmed by the same rules as before (sub-regions, lakes under 10,000 km², deltas, rivers outside the top 40). 63 new articles were added, mostly salt lakes, basins and top-level dry regions; 58 articles whose feature disappeared went to `encyclopedia/trash/`.

## Open questions

1. **Even drier?** Land rain is now 892 mm against Earth's ~800, and runoff is ~1.3× Earth's per area. I can go further, but every step mostly grows the deserts and the closed basins.
2. **The new Caspian.** The 344,000 km² salt lake at 35.6, −89.4 is new with the drier climate. Keep it, or should that basin drain to the sea?
