# Stage 10 report: Groundwork for peoples, polities and routes

**Status:** first version. Review focus: **whether region borders fall on sensible lines, and whether travel times feel right.**

Code:
- `pipeline/worldgen/stages/s10_groundwork.py`: travel cost, travel time to settlements, natural regions and their graph, resources.
- `pipeline/worldgen/pins.py` and `world/pins.yaml`: hand-made pins and overrides for every later stage.

New map layers:
- **Natural regions (groundwork)**
- **Travel on foot (days per 100 km)**
- **Days on foot to a settlement**
- **Resource deposits**

The inspect panel reports travel cost and the days to the nearest settlement.

This stage adds nothing you'd see on a finished map. It's the shared base for the next phases (settlements, peoples, languages, religions, polities, routes); see `planning/next-steps.md`, part 0. The era table that was listed with the groundwork comes at the start of the languages phase, as decided.

## 1. Travel cost

**What:** days per kilometre through every ~12 km cell, for four ways of travelling.

**On foot**, on tracks rather than pathless ground: 30 km a day on flat open land, times these factors:

| Factor | What raises it | Median | 90th percentile |
|---|---|---|---|
| Land cover | forest, rainforest, marsh, mangrove, dune sea, ice | 1.18 | 1.72 |
| Ruggedness | slope and the relief hidden inside a cell | 1.12 | 1.62 |
| Thirst | dry country more than ~40 km from water (rivers, lakes, oases, springs, wetland) | 1.0 | 1.82 |
| Height | above 2,500 m | 1.0 | 1.0 |
| Cold | mean temperature below −8 °C | 1.0 | 1.0 |
| Magical ground | hostile places: the Ice-Blade Field (×4), the Loosened Ground (×3), the Wandering Massif and the Weather-Scar (×2.5), and others; torn and drained land | 1.0 | 1.0 |

- **Overall:** the median is **5 days per 100 km**, about 20 km a day, which is right for loaded travel before roads.
- **Range:** open steppe and farmland about 3.5 days; rainforest, marsh and mountains 8–15; ice sheets 15 or more.
- **Deserts:** passable in strips along rivers and around oases, which gives them gateways as on Earth.

**Riding and pack animals:** up to 2.6× faster than on foot in open country (steppe, savanna, desert, tundra). Little gain in forest and mountains.

**Riverboat:** rivers carrying more than ~100 m³/s on gentle gradients. About 70 km a day, both ways for now; the routes phase will make upstream travel slower.

**Ship:**
- **Coastal sailing:** about 90 km a day.
- **Open sea:** a little slower, standing for the risk of crossing.
- **Ice:** seasonal sea ice ×2; perennial ice ×12.

## 2. Days on foot to a settlement

This is the measure the settlements phase will fill. With today's 1,391 settlements of 20,000 or more:
- the median ice-free land is **17 days** from a settlement;
- 92% is more than 4 days away and 70% more than 10.

| Biome | Median days | More than 4 days away | More than 10 days away |
|---|---|---|---|
| Hot desert | 42 | 99% | 94% |
| Polar desert | 42 | 99% | 94% |
| Tundra | 41 | 100% | 98% |
| Alpine meadow | 31 | 99% | 96% |
| Xeric shrubland | 30 | 98% | 90% |
| Cold desert | 29 | 98% | 88% |
| Temperate steppe | 27 | 97% | 90% |
| Forest-steppe | 22 | 96% | 84% |
| Tropical montane forest | 20 | 100% | 92% |
| Taiga | 16 | 95% | 71% |
| Tropical savanna | 15 | 90% | 67% |
| Mediterranean woodland | 13 | 88% | 61% |
| Tropical rainforest | 13 | 91% | 61% |
| Temperate broadleaf forest | 9 | 82% | 45% |
| Tropical dry forest | 9 | 82% | 44% |

The settlements phase aims at 3–4 days or less everywhere people can live, through the new small-town and village tiers.

## 3. Natural regions

**What:** the land, ice included, cut into **40,536 regions**:
- median area 6,700 km² (10–90%: 4,000–8,800 km²), about 80 km across;
- 2,640 separate landmasses: every island gets at least one region.

**How:**
1. **Seeds:** spread evenly, about 70 km apart, plus one on every island too small to catch one.
2. **Growth:** each region grows from its seed over the travel cost. Crossing a big river costs up to 2.6 extra days, climbing over a crest up to 2.2, and leaving a biome group 0.8. Region borders therefore settle on rivers, ridge crests and biome edges, where neighbouring regions meet.
3. **Merging:** regions under 30% of the target size join the neighbour they share most border with. Islands stay separate.

A great river is now mostly a border between regions. Some stretches still run through a region, where its bends wander from the line between two region centres. The polities phase will use these borders as its hard lines.

**Each region records:**
- centre, area and landmass;
- people (from Stage 9) and settlement count;
- mean and highest elevation, temperature, rainfall, mana and ice share;
- main biome, way of life, magical place (if one covers a quarter or more);
- coast, largest river;
- its goods and deposits.

**The graph** (`edges.json`):
- **106,851 land edges.** Each has:
  - the shared border's length;
  - the travel time between the two centres on foot (median 5.6 days);
  - the largest river along the border (8,947 edges have one over 1,000 m³/s);
  - the highest crest;
  - the pass height: the lowest point where the border can be crossed.
- **8,946 sea edges** between coastal regions whose stretches of sea meet. Each has a sailing time between centres, including embarking (median 4.4 days). These cover both coasting along one shore and crossings between landmasses.

## 4. Resources

**457 notable deposits**, each with a size (1–3; the top tenth of each kind is size 3). Each is the best site of its kind, spaced out, with some randomness:

| Kind | Count | Where |
|---|---|---|
| Iron | 80 | old shields (banded ores), old fold belts; bog iron in taiga and wetland |
| Copper | 70 | island arcs and young mountains, near volcanoes (porphyry copper) |
| Gold | 55 | young and old mountains, shields |
| Salt | 55 | salt flats and dry basins; dry coasts |
| Silver and lead | 40 | young and old fold belts |
| Mana crystal | 40 | mana wells, magical places, bloom-rich ground |
| Coal | 35 | lowland basins beside old or young mountains, in wetter climates |
| Obsidian | 30 | calderas and lava domes |
| Gems | 30 | old mountains and shields, rugged ground |
| Tin | 22 | old granite belts, inland: rare, so tin routes matter |

**Goods of the land:**
- **Staples** (grain, rice, fish, timber, wool, horses, reindeer) go to every region whose main biomes produce them.
- **Luxuries** come only from particular districts (patches of ~1,000 km), so they are worth trading:

  | Luxury | Regions |
  |---|---|
  | Dyes | 2,716 |
  | Spices | 1,893 |
  | Fine woods | 1,835 |
  | Incense and resins | 1,619 |
  | Ivory | 1,245 |
  | Wine and oil | 899 |
  | Feathers and hides | 819 |
  | Silk | 665 |
  | Furs | 611 |
  | Pearls | 164 |

## 5. Pins

`world/pins.yaml` holds choices made by hand, read by every later stage, so re-runs keep them:
- region seeds;
- settlements to add or forbid;
- peoples' heartlands;
- language family homelands;
- religious centres;
- fixed polities.

It's empty for now. Its comments show an example of each. A typo in a section or key name stops the build rather than being ignored.

## Found along the way: elevation spikes from Stage 4

**What:** Stage 4 (erosion) leaves needle spikes in the terrain. This is also the cause of
the impossible "highest point" figures:
- 47 cells stand more than 5 km above where they started, in 15 places around the world;
- at one cube corner (35.3°S 45.0°W) the ground reaches 716 km.

**Cause:** when depressions are filled, each filled cell steps up by a small random amount
so rivers wander across the flats. That step has an extremely long tail: its median is
0.02 m, but its largest values reach tens of kilometres, and a chain of them stacks up.

**Fixed in Stage 4:** the random step is now capped at 2 m. After the re-run:
- the highest ground is 7,682 m;
- no cell rises more than 3.6 km above where it started (the 94 cells above 3 km are deep
  basins legitimately filled to their spill level);
- the climate is unchanged; 119 coast cells flipped.

**What moved:** river courses changed wherever they crossed filled flats, and the terminal
lakes shrank (endorheic lake area 1.26 → 0.93 million km², all lakes 2.45 → 2.16 million
km²). Stage 9 picks city sites greedily, so small changes cascaded: 72 of 279 cities moved
more than 20 km. Of the 1,883 articles, 186 were keyed to a feature that changed:
- all 186 were untouched stubs (no hand edits), so they were replaced by fresh stubs for
  the new features;
- 64 links in other articles were moved to the matching new feature (by overlap, or by
  source and mouth for rivers); 3 with no match became plain text;
- features you had trashed came back with new ids, so 153 of the new stubs went
  straight to the trash, matched to the trashed feature they replace.

This stage's temporary cap is gone.

## Open questions

1. **Region size.** ~80 km regions are fine-grained enough for the borders of small polities and language pockets, and coarse enough that whole histories can be simulated quickly. Smaller regions would follow rivers more closely; larger ones would run faster. I'd keep them.
2. **Travel pace.** A median of 20 km a day is a cautious, loaded pace. Fast couriers and mounted travel are handled by the riding cost, and magic is left to the polities phase. Faster or slower?
