# Stage 3 report: Rough climate and glacial history

**Status:** published overnight together with Stages 2, 4, 4b and 5. Review focus: **which regions were glaciated.**

Code: `pipeline/worldgen/climate.py` (energy-balance model, mass balance) and `pipeline/worldgen/stages/s03_glacial.py` (ice-sheet history, downscaling).

## How it works
- **Energy-balance climate model** on a 1° grid, solved month by month.
  - Sunlight follows your 28° tilt.
  - Land and ocean have different heat capacities, and snow and sea ice raise the albedo.
  - Heat moves by local mixing, by zonal transport within latitude bands, and downwind with the prevailing winds of the three-cell circulation.
- **Ice sheets.** Ice grows where the yearly snow budget is positive. Melt is counted in positive degree-days, as glaciologists do.
  - Sheets take a plastic-ice profile: thick domes with steep margins.
  - They depress the bedrock and raise their own surface, so they cool themselves and starve their interiors of snow (the elevation-desert effect).
- **Last Glacial Maximum (LGM):**
  - weaker greenhouse (8.5 W/m² less forcing);
  - sea level 120 m lower;
  - extra cooling over large northern and southern landmasses, standing in for the ice-albedo and dust feedbacks a 1° model can't resolve.
  - It runs for two cycles so the sheets can grow into equilibrium.
- **Deglaciation:** a warm pulse melts what can't survive, then today's climate runs from the leftover ice. Sheets that sustain themselves (Greenland-like) persist. Low-lying ones in reach of warm air (Laurentide-like) vanish.
- **Downscaling to the 5.9 km grid:**
  - temperature with a 7.5 K/km lapse rate;
  - mountain glaciers wherever the local snow budget is positive;
  - ice-sheet margins warped by noise so they don't follow the 1° grid.

## Results
| | Today | LGM |
|---|---|---|
| Global mean temperature | 15.9 °C | 9.5 °C |
| Ice-sheet area | 37.9 Mkm² (15 % of land) | 68.0 Mkm² (21 % of land) |
| Thickest ice | | 5.1 km |
| Land exposed by low sea level | | 44 Mkm² |

- Earth's LGM was ~5–6 K colder than today; this world's is 6.4 K colder.
- Earth today: ~16 Mkm² of ice sheets (10 % of land), ~33 Mkm² at the LGM.
- The extra land exposed at the LGM comes from your wide shelves and shelf seas.

**Glaciated share of land by latitude band**

| Latitude | Today | LGM |
|---|---|---|
| 0–40° | 0 % | 0 % (mountain glaciers only) |
| 40–50° | 19 % | 31 % |
| 50–60° | 40 % | 64 % |
| 60–65° | 48 % | 77 % |
| 65–70° | 66 % | 96 % |
| 70–80° | 98 % | 100 % |

Ice covers more land today than on Earth because:
- the 28° tilt gives colder polar winters;
- this world has two large polar landmasses;
- several southern continents reach 50–60° S with high ground, so they grow and keep ice caps like Greenland's.

## Which regions were glaciated
- **North polar continent:** fully ice-covered today and at the LGM. The ice spilled onto the shelves at the LGM.
- **Northern coasts of the big northern continents (~60–70° N):** glaciated at the LGM but mostly ice-free now. This is where the **lake districts** sit:
  - one big one (~2.3 Mkm², like the Canadian Shield);
  - five smaller ones (0.7–1.2 Mkm², like Scandinavia and the Scottish Highlands).
- **Southern continents (45–60° S):** large LGM sheets on the southern coasts. Today ice caps remain on the high ground of the south-eastern continent, at ~50–62° S.
- **South polar continent:** ice sheet today and at the LGM.
- **Mountain glaciers:** in every high range today, including small tropical glaciers on the highest volcanoes. They reached further downslope at the LGM.

## Layers
- **Last Glacial Maximum: ice & coastline.** Ice sheets are shaded by thickness. The layer also shows valley glaciers, perennial sea ice, exposed shelf land (tan) and today's coastline.
- **Permafrost (today)**: continuous and discontinuous.
- Mean annual temperature and annual precipitation are now Stage 5's final versions.
- *Inspect* shows the LGM ice class at a point.

## Questions for you
1. **Glaciation:** is the overall amount right?
   - Pick any region you want ice-free today: I'll weaken the ice there or lower the high ground.
   - Pick any region you want more strongly glaciated: I'll extend the LGM sheet.
   - Candidates: the southern ice caps at ~50–60° S and the north polar continent's southern lobes.
2. **Lake districts:** the biggest is on the large northern continent. Is that the right place for your Canadian Shield?
3. **LGM land bridges:** the tan areas on the LGM layer were dry land 20,000 years ago. This matters later for where peoples, plants and animals could walk. Any bridges you want to force open or closed?
