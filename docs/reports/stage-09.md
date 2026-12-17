# Stage 9 report: People and settlements

**Status:** first version. Review focus: **where the cities fall, and whether the mix of sizes and settings suits the lore.**

Code:
- `pipeline/worldgen/stages/s09_settlements.py`: carrying capacity, population density, site scores and placement.
- `pipeline/worldgen/export/gazetteer.py`: cities and towns as map features.
- `pipeline/worldgen/encyclopedia.py`: starter articles for the cities (`encyclopedia/places/settlements/`).

New map layers: **Population density (suggested)** and **Ways of life (suggested)**. The inspect panel reports both.

The sites are suggestions. Like every other feature, a city shows on the map only in **editing mode** until you give it a name. Cities of 100,000 or more have an article you can rename, rewrite or trash. Towns are map points only.

## Targets

From the planning talk:
- **About 2.5 billion people.** That is Earth around 1800 (~1 billion), scaled by ~1.7× the habitable land, plus a boost from magic.
- **About 280 settlements over 100,000.** Earth in 1800 had ~65; magic lets cities grow beyond what their farms alone would feed.
- **7 cities over a million**, and about 1,500 towns of 20,000 or more.

Cities should sit in almost every biome, densest on good farmland. Some peoples don't farm, and some species thrive where humans can't.

## How it works

### 1. What the land can feed
Each ~12 km cell gets a carrying capacity in people per km². It is the best of these ways of life, plus fishing:
- **Rain-fed farming.** It needs a warm enough season, moisture, good soil and gentle slopes.
  - Soils: volcanic ash, black earth, loess and river alluvium are the richest; thin, sandy, salty, peaty and frozen soils are the poorest.
  - Rainforest farming stays thin (×0.4): leached soils, pests and fevers. Very hot lowlands lose up to 30%.
- **Wet rice:** up to 1.5× on warm, wet floodplains and rich soils.
- **Irrigation:** in dry country, along rivers carrying over ~150 m³/s and on floodplains.
- **Herding:** grass, shrub, tundra and cold-desert pasture, at ~5 people/km² at best.
- **Foraging:** everywhere, at a fraction of a person per km².
- **Fishing:** sea coasts, especially cold rainy forest coasts (the salmon coasts), plus big lake shores and rivers.
- **Niche peoples:** species at home where humans struggle. Each niche is lived in over about half its extent, in patches 500–1,500 km across, so some deserts are empty and others are home to a desert people. The niches:
  - high mountains, 30/km²;
  - deep forest, 22/km²;
  - desert, 7/km²;
  - marsh, mangrove and lily sea, 30/km²;
  - the cold (tundra and taiga), 5/km²;
  - the strange lands (the magical biomes and places), 20/km²;
  - reef and kelp coasts, 30/km².

Then three adjustments:
- **Mana** raises capacity up to +35% (magic-tended fields, preserved food).
- **Mana conditions** change it: bloom-rich land +30%; fading −20%, drained −50%, torn −65%.
- **Regional fortunes** make some lands crowded old cores and others thin frontiers. This broad factor (~1,500 km scale) varies about ±3×.

### 2. Population density
The capacity is scaled so the world holds 2.5 billion: 9.5 people/km² of land on average (Earth in 1800: ~7). Dense cores reach 100–200/km².

Share of people by their main way of life:

| Way of life | Share |
|---|---|
| Rain-fed farming | 67% |
| Niche peoples | 18% |
| Wet-rice farming | 6% |
| Irrigated farming | 6% |
| Herding | 2% |
| Fishing, foraging | <1% |

Herders and foragers are spread so thinly that they are few in number, though they cover much of the land.

![The population density layer](img/stage-09-population-layer.jpg)

### 3. Where towns grow
A site's score combines:
- the people within a day or two's travel (40 km) and within its region (150 km). For a port, the sea counts as reachable land, so a coastal site isn't penalised for the water half of its circle;
- the best feature of the site:

| Setting | Score multiplier |
|---|---|
| Navigable river (200 to 20,000 m³/s) | 1.25–2.15× |
| Confluence (the smaller branch over 300 m³/s) | 1.35–2.5× |
| Seaport (by coast type and shelter) | 1.55–2.75× |
| River mouth | 1.7–2.7× |
| Big lake shore | 1.45× |
| Oasis | 2.6× |
| Mountain pass (a saddle between high ground) | 1.35–1.85× |
| Mana well (mana pooled well above its surroundings: the top 1.5% of land) | 1.3–2.7× |
| Near a magical place | 1.4× |

- less on steep, very high or frozen ground, and a little more where the region is dense (trade and rule concentrate there).

The score grows slowly with population, so good sites in thinner lands still make the list.

### 4. Placement and size
- **Spacing.** The best sites are taken first. Each keeps the others at a distance that grows with its score: ~30 km for a market town, ~290 km for the greatest cities.
- **Size.** Sizes follow a rank-size curve through the targets: 5 million for the greatest city, slope 0.62 between the millionth and the hundred-thousandth city, down to 20,000 near rank 1,500.
- **A great city's shadow.** Sites are sized best first, and each city over 200,000 lowers the score of the sites still waiting around it: by up to 35% next to it, fading out over 220 km (200,000 people) to 1,100 km (5 million). Its neighbours drop down the ranking and stay market towns, so rich farmland gets one great city with smaller ones around it, not a cluster of great cities.
- **Noise.** ±20% random noise (lognormal) on every size, so similar sites don't come out identical.
- **Biome quotas.** Every biome over 0.4% of the land gets a share of cities and towns. The best site in an under-served biome trades its population with the smallest city of a well-served one.

## Results

![Settlements over population density: red over 1 million, blue 100,000 to 1 million, white towns](img/stage-09-settlements.jpg)

| Size | Count | Suggested population |
|---|---|---|
| Metropolis | 7 | 1.2–5.8 million |
| Great city | 18 | 500,000–1 million |
| City | 253 | 100,000–500,000 |
| Town | 1,113 | 20,000–100,000 |

- **278** settlements over 100,000. Together they hold 72 million people (2.9%); all settlements together hold 120 million (4.8%).
- **The shadow at work.** Before it, each city over 500,000 had on average 0.55 others of that size within 500 km; now 0.16. Cities over 100,000 within 600 km of a great city fell from 4.0 to 2.8 on average. Half the cities over 100,000 now fall between 107,000 and 458,000 (was 105,000–403,000).
- **The largest:**
  - 5.8 M at a river mouth in an equatorial marsh delta (1.0°S 110.9°W);
  - 2.5 M on a mana well in temperate forest (40.9°S 147.6°W);
  - 1.8 M on a mana well (44.0°N 119.7°E);
  - 1.4 M on a mana well in rainforest (25.3°N 23.5°E);
  - 1.25 M at an irrigated confluence (5.8°N 111.8°E).

**Settings of the cities over 100,000:**

| Setting | Cities |
|---|---|
| Seaport | 139 |
| Confluence | 51 |
| River port | 40 |
| Mana well | 25 |
| River-mouth port | 13 |
| Market town | 6 |
| Oasis | 3 |
| Pass | 1 |
| Highland | 1 |

Among the towns there are also 12 oasis towns and 10 pass towns.

**Biomes** (cities over 100,000 / all settlements / share of land):

| Biome | Cities | All | Land |
|---|---|---|---|
| Temperate broadleaf & mixed forest | 57 | 195 | 8.7% |
| Tropical dry forest | 52 | 285 | 10.0% |
| Tropical rainforest | 49 | 340 | 13.3% |
| Mediterranean woodland & scrub | 40 | 145 | 12.0% |
| Flooded grassland / marsh | 12 | 59 | 0.8% |
| Temperate conifer forest | 10 | 36 | 2.3% |
| Tropical savanna | 9 | 115 | 8.1% |
| Subtropical humid forest | 8 | 42 | 1.5% |
| Xeric shrubland | 7 | 20 | 8.7% |
| Temperate steppe | 7 | 18 | 7.7% |
| Cold desert | 5 | 13 | 5.6% |
| Hot desert | 5 | 13 | 5.9% |
| Mangrove | 4 | 43 | 0.2% |
| Forest-steppe | 4 | 22 | 5.1% |
| Taiga | 3 | 13 | 3.5% |
| Temperate rainforest | 2 | 14 | 1.9% |
| Tundra | 2 | 4 | 1.7% |
| Alpine meadow | 2 | 3 | 1.1% |
| Canopy-deck jungle | 1 | 9 | 0.5% |

Each city's article and map card list its suggested population, size class, setting, hinterland, surroundings, elevation, continent and (for river cities) its river.

## Open questions

1. **Pinning cities.** Sizes come from site quality alone. If a people needs its capital somewhere specific (the Floodland Empire on its great river, the Canal Cities on their twin rivers), tell me where. I can pin or promote sites and re-run; the rest rearrange around them.
2. **Peoples and species.** The niche peoples are generic (mountain, forest, desert, marsh, cold, strange-land, reef). Once you define the part-human and non-human species, each niche can be assigned to a species, and their cities can carry them.
3. **Seaports dominate** (half the cities over 100,000). That matches Earth's history, but I can weight inland river and pass cities more if you want more continental interiors.
4. **Development levels.** Every region currently urbanises by its density alone. A technology map (where the early-industrial cores and the forager lands are) would let advanced regions grow bigger cities and keep forager lands nearly town-free. That fits better once the peoples are placed.
