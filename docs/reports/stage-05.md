# Stage 5 report: Final climate

**Status:** published overnight together with Stages 2–4b. This is where the overnight run stops. Review focus: **where deserts, rainforests and monsoon zones fall.**

Code: `pipeline/worldgen/climate2.py` (currents, ITCZ, pressure, winds, moisture, Köppen) and `pipeline/worldgen/stages/s05_climate.py`. The model works on a 1° grid month by month, then is downscaled to the 5.9 km terrain.

## How it works
1. **Temperature.** The Stage 3 energy-balance model, now run on the eroded terrain and today's ice. Two additions:
   - **Ocean heat transport.** Western-boundary currents carry warm water poleward (Gulf Stream, Kuroshio). Eastern-boundary currents and upwelling bring cold water towards the equator (California, Humboldt, Benguela).
   - **Land heat capacity.** Land now holds more heat (soil, boundary layer, evaporation). This avoids the 35 °C+ July means the rough model gave inside high-latitude continents.
   - A second pass makes deserts brighter, which cools them slightly.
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
7. **Köppen–Geiger classes** use the standard Peel/Beck thresholds. Sea ice is split into winter-only and perennial. **Monsoon** marks land where the winds reverse between seasons, at least ~72 % of the rain falls in the wettest six months, and the yearly total tops 600 mm.

## Results
| | This world | Earth (pre-industrial) |
|---|---|---|
| Global mean temperature | 14.9 °C | ~14 °C |
| Global mean precipitation | 1,118 mm/yr | ~1,000 mm/yr |
| Land mean precipitation (incl. ice caps) | 1,146 mm/yr | ~800 mm/yr |
| ITCZ extremes | 24° N (July) / 24° S (January) over land | ~20–25° over South Asia, Africa, Australia |
| Monsoon share of land | 20 % | ~20–25 % ("global monsoon" domain) |
| Sea ice, winter extent | 14 % of ocean | ~9 % |
| Sea ice, perennial | 9 % of ocean | ~2–3 % |

**Köppen main groups (share of land)**

| Group | This world | Earth |
|---|---|---|
| A tropical | 17.5 % | ~19 % |
| B dry | 26 % | ~28–30 % |
| C temperate | 21 % | ~14 % |
| D continental | 13 % | ~22 % |
| E polar (tundra + ice cap) | 22 % | ~17 % |

Your world is a bit more oceanic-temperate and less continental than Earth. Earth's huge northern continents make D climates common. Here the big northern landmasses sit further poleward, so much of that latitude band is ice or tundra. The 28° tilt also widens the tropics and the polar zones.

## Where things fall
- **Deserts** sit in the subtropics (15–35°) on both big continents, with the largest in the interiors. There are rain-shadow deserts behind the coastal cordilleras, and cold deserts and steppes in the mid-latitude continental interiors (40–50° N on the western continent).
  - The trade winds and the ITCZ leave a few dry pockets close to the equator, in the lee of mountain ranges (~10° N and ~5–20° S on the eastern continent). On Earth the Horn of Africa is the nearest equivalent.
- **Rainforest (Af) and tropical monsoon forest (Am)** grow on equatorial islands and on windward coasts and slopes facing the trade winds. Savanna (Aw) covers the broad tropical interiors.
- **Monsoon climates** form a belt at ~5–25° on the tropical flanks of both big continents. Summer heat lows pull the ITCZ inland there, as in South Asia and West Africa.
- **Mediterranean climates (Cs)** sit on the 30–40° west coasts, especially across the southern continents, where winter fronts bring the rain and summer highs keep it dry.
- **Oceanic (Cfb)** climates line the windward mid-latitude coasts. **Humid subtropical (Cfa / Cwa)** climates sit on east coasts at 25–35°.
- **Continental (D)** climates are concentrated on the north-eastern continent and the southern continents' highlands. The ice-free northern lands beyond them are tundra.

## New layers
- **Climate classes (Köppen–Geiger)**, with a full legend; *Inspect* names the class at a point.
- **January / July temperature** and **January / July precipitation**. The annual versions are now Stage 5's.
- **Winds & pressure (Jan / Jul):** isobars every 4 hPa and surface wind arrows.
- **Ocean currents & sea-surface temperature anomaly:** warm and cold currents with arrows. The arrows are schematic; a proper current model comes with Stage 9's month slider.
- **Sea ice:** winter-only and perennial.
- **Monsoon regions.**
- **Climograph:** *Inspect* on any land point shows monthly temperature and rain bars. They come from the 1° grid, adjusted to the point's elevation.

## Known limitations
- **Perennial sea ice is extensive.** Polar oceans freeze over poleward of ~70°. Your polar continents and the 28° tilt's long polar nights make this plausible, but it is on the high side.
- **Wet tropical coasts.** Land rainfall averages more than Earth's, mostly because windward tropical coasts and islands get 3–5 m a year. Totals in the interiors are realistic.
- **Grid scale.** Climate is resolved at ~110 km; local effects below that (valley winds, lake-effect snow, fog deserts) aren't modelled yet.

## Questions for you
1. **Deserts:** any desert you want larger, smaller or gone? Or a region you picture as desert that isn't? I can force it by adjusting moisture, mountains or currents locally.
2. **Rainforests:** do you want a great rainforest interior (Amazon or Congo type) on one of the big continents? The equatorial interiors are mostly savanna now, which suits a seasonal world but means few huge jungles.
3. **Monsoons:** the monsoon belts follow the big tropical landmasses. Is any culture or region in your lore supposed to be monsoonal, or explicitly not?
4. **Sea ice:** should the polar seas open up more in summer (milder) or stay as they are?
