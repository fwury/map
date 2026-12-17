# Stage 7 report: Soils and biomes, satellite render v1

**Status:** first version. Rivers are paused, as you asked. Review focus: **the overall look and where the biomes fall.**

Code:
- `pipeline/worldgen/stages/s07_biomes.py`: the fields, soils, biome map and fantasy biomes.
- `pipeline/worldgen/export/veg.py`: how the fields turn into colours.
- `viewer/src/detail/veg.ts`: the deep-zoom renderer. It mirrors `veg.py` and adds texture.

## How it works

### 1. Vegetation as continuous fields
Vegetation is stored as continuous fields, not biome polygons, so neighbouring biomes blend:
- **Woody potential:** the tree cover the moisture regime allows. It comes from the moisture index (rain ÷ potential evaporation) and the length of the dry season, counting months with rain < 2 × temperature.
- **Bare ground:** land left bare by drought, plus dunes, badlands and salt pans.
- **Herb greenness:** from lush meadow to dry-season straw.
- **Warmest- and coldest-month temperatures.**

Tree, shrub, grass and bare fractions are composed from these fields. Savanna, for example, comes out as grass with scattered trees, and forest-steppe as groves in grassland.

Greenness is also saved month by month, with soil-moisture memory, for seasons and farming later.

### 2. Vertical zonation
The temperatures are stored at each cell's mean height. The renderer applies the lapse rate to the detailed relief, so the zones follow real contours: forest, then krummholz and dwarf shrub near the tree line (warmest month ≈ 10 °C), then alpine meadow, tundra or golden páramo in the tropics, then bare rock (fellfield), then permanent snow (warmest month < 0 °C, shed by cliffs).

The conifer share also comes from these temperatures: cool summers (boreal and subalpine belts, cold rainforest coasts) and hard continental winters. Tropical mountain forests stay broadleaf.

### 3. Riparian corridors
In dry country, floodplains and big rivers carry gallery forest and green meadows. At deep zoom this follows the drawn river's own floodplain band, not the 6 km cells.

### 4. Soils
Soils are set from climate, parent rock, age and glaciation:
- laterite in the wet tropics;
- podzol on glacial till and shields;
- chernozem and chestnut soils on the steppes;
- loess downwind of the old ice sheets;
- volcanic ash;
- desert, sand and red desert soils;
- alluvium on floodplains;
- peat in bogs and fens;
- permafrost;
- saline soils in salt pans and salt marshes.

Soils colour bare ground, blended across class borders.

### 5. Natural fantasy biomes
- **Canopy-deck jungle:** ~3.3 M km² in four blocks, in the ever-wet, ever-warm hill country rather than the flooding river basins. From above it is a continuous deep-emerald deck, parted by faint seams, with giant emergent crowns.
- **Coral-tower archipelagos:** ~0.33 M km² in three warm, clear, shallow seas full of small islands, far from big land. Zoomed in, they show turquoise lagoons and pillar islets ringed by pale reef flats, with green tops.

### 6. Natural biomes from `biomes-and-geography.md` (Part B)
Each biome is placed by its own rule:

| Biome | Rule | Area |
|---|---|---|
| **Plant lineages with other pigments** | Each lineage holds the most remote island of its climate. Isolation is what lets a lineage win, as you suggested. Boundaries are the coasts. | |
| — Violetleaf | Warm island, 2,600 km from any continent: your purple island | 57k km² |
| — Duskleaf (red-black, from the doc) | Temperate island | 77k km² |
| — Goldleaf | Subtropical island | 43k km² |
| — Rustleaf | Cool southern island | 17k km² |
| **Gypsum dune seas** | Dune fields within ~80 km of salt pans and salt lakes; white sand | 75k km² |
| **Ice-blade fields** | Snow and ice above 4,200 m, below 38° latitude, in dry air; blue-shadowed ranks of blades at close zoom | 7k km² |
| **Stone forests** | Karst under heavy, warm rain; grey pinnacles with green gaps | 42k km² |
| **Lily seas** | Five warm, shallow freshwater lakes covered in pads, with flowering drifts | |
| **Basalt and lava-river country** | Young hotspot volcanics with relief; black rock and ash | 385k km² |
| **Kelp coasts** | Inshore waters on cold-current coasts | 238k km² |
| **Coastal fog deserts** | Dry shores of cold-current coasts; grey lichen | 398k km² |
| **Singing stone country** | Badlands in windy deserts | 145k km² |

The legend also gains **subtropical humid forest** and **temperate woodland and heath**. Places too small for the map are new points on the Features layer:
- the two largest salt pans, as **mirrorflats**;
- **terrace-pool cascades** on volcanic ground;
- **skylight cavern-lands**;
- **stone forests**;
- **singing stones**.

Deferred:
- **Drowned tide-forests** and **mega-tidal flats** need a tide model. I'll build it in Stage 8, which needs tides for the mana-tide flats anyway.
- **Sky-meadow isles** and **living-root lattices** need mana or people.
- **Black vegetation in the scorched lands** and the other magical colours belong to the Part C places, which Stage 8 places.

## The satellite-v1 look
- **Colours are real vegetation hues, a little cleaner and lighter than a photograph:**
  - deep green tropical evergreen;
  - mid-green deciduous;
  - blue-black conifers;
  - olive scrub;
  - straw grass;
  - soil-coloured deserts.
- **Oceans** are deep blue, with turquoise only in warm, clear shallows.
- **Lakes and rivers** are a clear mid blue.
- **Relief shading is multiplicative**, so dark forest stays dark on shadowed slopes.
- **Zooming in, the cover fractions become patches whose finest scale tracks the zoom:**
  - humid country gets forest clearings with crisp edges;
  - dry country gets woodland density that fades gradually;
  - in drier margins, trees keep to shaded slopes and hollows;
  - beaches lie along gentle shores;
  - cliffs are bare rock.
- **The closest zooms add individual tree crowns, grass mottling and soil streaks.** At low zoom these average out to the baked overview colour, so tiles don't jump between levels.
- **Rivers are drawn at true width at every zoom**, like Google Maps. Most rivers vanish at the outermost views. Their green floodplains still show wherever they are big enough to see.
- **The grid-aligned valleys are gone.** Stage 4/6 drainage runs on the 5.9 km grid with eight flow directions, which made straight N–S, E–W and diagonal valleys joining at right angles. Two changes at export fix this:
  - the land surface is lightly smoothed;
  - every map layer is sampled through one gentle warp field (~4 km typical shift, never folding). River lines and point features get the inverse shift, so they stay in their valleys.

## Results (share of land, including ice sheets)

| Biome | Share |
|---|---|
| Tropical rainforest | 16.3 % |
| Ice sheet / glacier | 14.7 % |
| Temperate broadleaf and mixed forest | 11.2 % |
| Tropical dry forest | 9.7 % |
| Mediterranean woodland and scrub | 8.2 % |
| Tropical savanna | 5.6 % |
| Xeric shrubland / thornscrub | 4.9 % |
| Temperate grassland / steppe | 4.7 % |
| Cold desert | 4.0 % |
| Hot desert | 3.6 % |
| Forest-steppe | 3.6 % |
| Boreal forest | 3.4 % |
| Temperate rainforest | 3.0 % |
| Temperate conifer | 2.0 % |
| Tundra | 1.4 % |
| Canopy-deck jungle | 1.2 % |

The new layers are **Biomes**, **Soils** and **Tree cover**. Inspect also shows biome, soil and tree cover.

## Questions for you
1. **The look.** Is the balance between photo and map right? The knobs are lighter or darker forests, ocean darkness, how strong the turquoise is, and how patchy the land is up close.
2. **The four pigment islands.** Do their colours and places work? More lineages, or mainland lineage regions behind mountain barriers, are easy to add.
