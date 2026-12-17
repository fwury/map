# Stage 5 report: Final climate

**Status:** published overnight together with Stages 2–4b, then revised after your review. You asked for huge rainforests and a Sahara-scale desert. Review focus: **where deserts, rainforests and monsoon zones fall.**

Code: `pipeline/worldgen/climate2.py` (currents, ITCZ, pressure, winds, moisture, Köppen) and `pipeline/worldgen/stages/s05_climate.py`. The model works on a 1° grid month by month, then is downscaled to the 5.9 km terrain.

## How it works
1. **Temperature.** The Stage 3 energy-balance model, now run on the eroded terrain and today's ice. Two additions:
   - **Ocean heat transport.** Western-boundary currents carry warm water poleward (Gulf Stream, Kuroshio). Eastern-boundary currents and upwelling bring cold water towards the equator (California, Humboldt, Benguela).
   - **Land heat capacity.** Land now holds more heat (soil, boundary layer, evaporation). This avoids the 35 °C+ July means the rough model gave inside high-latitude continents.
   - A second pass heats the great deserts. Their cloud-free skies absorb more sunlight than the cloudy planet average, which outweighs their bright ground.
2. **ITCZ.** The rain belt follows the warmest latitude each month. It swings further over land, out to ~24°, which drives the monsoons.
3. **Pressure belts.** Three cells per hemisphere, as you chose:
   - equatorial trough;
   - subtropical highs at ~31°;
   - subpolar lows at ~60°;
   - polar highs.
   - The belts shift with the seasons.
   - Summer continents add **heat lows** and winter continents add **cold highs** (like the Siberian High).
4. **Winds.** They follow the pressure field, with a 25 h day's Coriolis force and surface friction. Winds cross the isobars more strongly in the tropics, where they become the trade winds.
5. **Rain and snow** come from a moisture budget:
   - Water evaporates from the sea, more from warm water and under strong wind.
   - The wind carries it.
   - It falls where air converges (ITCZ, fronts), rises over mountains, or nears saturation.
   - Subsiding air and lee sides stay dry.
   - Land recycles part of its rain by evapotranspiration. Warm, wet land recycles more, which is how rainforest interiors far from the sea stay wet.
6. **Downscaling.**
   - Temperature uses the lapse rate.
   - Rain is shifted from lee slopes to windward slopes within each ~100 km area, keeping the regional total.
7. **Climate intents** (`world/climate/intents.yaml`). You place the great rainforests and deserts, as with the landmass intents. They stand in for two feedbacks a 1° model can't grow by itself:
   - **Wet (rainforest):** deep-rooted forest keeps transpiring through the dry season (~3 mm a day), recycles most of its rain and triggers daily convection, with a slight convergent low. This is how the Amazon and Congo stay wet.
   - **Dry (desert):** a local high strengthens the sinking air; little rain is recycled; the clear-sky heating from item 1 applies. This is how the Sahara and the Empty Quarter stay dry.
   - Edges are noise-warped so they never read as circles. Move, resize or add intents, and Stage 5 reruns in ~4 minutes.
8. **Köppen–Geiger classes** use the standard Peel/Beck thresholds. Sea ice is split into winter-only and perennial. **Monsoon** marks land where the winds reverse between seasons, at least ~72 % of the rain falls in the wettest six months, and the yearly total tops 600 mm.

## Results
| | This world | Earth (pre-industrial) |
|---|---|---|
| Global mean temperature | 16.0 °C | ~14 °C |
| Global mean precipitation | 1,354 mm/yr | ~1,000 mm/yr |
| Land precipitation (incl. ice caps): mean / median | 1,678 / 705 mm/yr | ~800 / ~550 mm/yr |
| ITCZ extremes | 24° N (July) / 24° S (January) over land | ~20–25° over South Asia, Africa, Australia |
| Monsoon share of land | 23 % | ~20–25 % ("global monsoon" domain) |
| Sea ice, winter extent | 13 % of ocean | ~9 % |
| Sea ice, perennial | 7 % of ocean | ~2–3 % |

**Köppen main groups (share of land)**

| Group | This world | Earth |
|---|---|---|
| A tropical | 23 % | ~19 % |
| B dry | 21 % | ~28–30 % |
| C temperate | 23 % | ~14 % |
| D continental | 14 % | ~22 % |
| E polar (tundra + ice cap) | 19 % | ~17 % |

Your world is a bit more oceanic-temperate and less continental than Earth. Earth's huge northern continents make D climates common. Here the big northern landmasses sit further poleward, so much of that latitude band is ice or tundra. The 28° tilt also widens the tropics and the polar zones.

## Where things fall
- **Great Western Desert (Sahara type).** About 7 Mkm² of hot desert across the western continent at 15–30° N (8.6 Mkm² including its cold-desert edges), wrapped in steppe. To its south is a **Sahel** belt of steppe and savanna (~8–14° N). This is the Caravan Empires' frontage and the Tent-and-Oasis Peoples' home. Smaller deserts:
  - 16° S on the western continent (3 Mkm²);
  - the eastern continent's south (20–30° S, 4.5 Mkm² including cold desert);
  - rain shadows behind the coastal ranges.
- **Two great rainforests (Af + Am).**
  - **Western equatorial basin:** ~5 Mkm², 0–8° N and 0–6° S, 150° W–95° W.
  - **Eastern equatorial basin:** ~6 Mkm², 85–118° E.
  - Both are Amazon-scale, with an ever-wet core (Af) and a monsoon-forest rim (Am). Savanna (Aw) surrounds them, giving the forest–savanna transition the Bronze Kingdoms need.
  - Equatorial islands and the bridging archipelago are also rainforest.
- **Monsoon climates:** a belt at ~5–25° on the tropical flanks of both big continents. Summer heat lows pull the ITCZ inland there, as in South Asia and West Africa.
- **Mediterranean climates (Cs):** the 30–40° west coasts, especially across the southern continents.
- **Oceanic (Cfb):** windward mid-latitude coasts. **Humid subtropical (Cfa / Cwa):** east coasts at 25–35°.
- **Continental (D):** the north-eastern continent (boreal forest, ~4.5 Mkm² including hemiboreal) and the southern continents' highlands. Tundra lies beyond.

## Lore checklist (climate side)
| Need | Status |
|---|---|
| Great equatorial forest basin / super-wet lowland (Canopy Peoples, River-Forest Horticulturalists) | ✓ two basins |
| Great hot desert + Sahel (Tent-and-Oasis Peoples, Caravan Empires) | ✓ western continent |
| Forest–savanna transition (Bronze Kingdoms) | ✓ around both rainforests |
| Monsoon river plains (Floodland Empire, Temple-Kingdoms) | ✓ climate is there; rivers come in Stage 6 |
| Cold continental steppe (Horse Confederations) | ✓ mid-latitude interiors, ~3 Mkm² per continent |
| Mediterranean inland sea (Olive Republics) | ✓ |
| Cold temperate rainforest west coast (Salmon Coast) | ✓ windward 45–60° coasts |
| Huge boreal forest (Taiga Herder-Hunters) | ◐ ~4.5 Mkm² on the north-eastern continent. Earth's Siberian taiga is ~7 Mkm². Much of 50–65° N is ice sheet or tundra here, so it can only grow if some ice gives way. |

## New layers
- **Climate classes (Köppen–Geiger)**, with a full legend; *Inspect* names the class at a point.
- **January / July temperature** and **January / July precipitation**. The annual versions are now Stage 5's.
- **Winds & pressure (Jan / Jul):** isobars every 4 hPa and surface wind arrows.
- **Ocean currents & sea-surface temperature anomaly:** warm and cold currents with arrows. The arrows are schematic; a proper current model comes with Stage 9's month slider.
- **Sea ice:** winter-only and perennial.
- **Monsoon regions.**
- **Climograph:** *Inspect* on any land point shows monthly temperature and rain bars. They come from the 1° grid, adjusted to the point's elevation.

## Known limitations
- **Sea ice is on the high side** (7 % of the ocean is perennial ice). You've approved this.
- **Wet tropics.** Mean land rainfall is about twice Earth's. About an eighth of the land (the two rainforests, windward tropical coasts and islands) gets 3–5 m a year. The median, 705 mm, is close to Earth's.
- **Grid scale.** Climate is resolved at ~110 km; local effects below that (valley winds, lake-effect snow, fog deserts) aren't modelled yet.

## Questions for you
1. **Desert and rainforests:** are these the right places and sizes? Each is one line in `world/climate/intents.yaml`.
2. **Boreal forest:** is ~4.5 Mkm² enough for the Taiga Herder-Hunters, or should I shrink the ice on the northern continents to make room?
3. **Monsoons:** the monsoon belts follow the big tropical landmasses. Is any culture or region in your lore supposed to be monsoonal, or explicitly not?

## Later change: drier continents

After the Stage 6 review you asked for land about as dry as Earth's. Ocean evaporation in the moisture model was lowered (scale 0.62 → 0.40) and rainfall above 1.4 m/yr (was 2.5) is compressed logarithmically. Mean rain on land fell from 1,294 to 892 mm/yr (Earth ~800), and globally from 1,343 to 938 mm/yr. Climate groups by share of land: tropical 23 → 21 %, dry 20 → 27 %, temperate 24 → 21 %, continental 15 → 13 %, polar 18 %. See the Stage 6 report for the effect on rivers and lakes.
