# Stage 8 report: Substrate, mana and the magical places

**Status:** first version. Review focus: **where the magical places fall, and how they look.**

Code:
- `pipeline/worldgen/stages/s08_magic.py`: substrate, mana, conditions, tides and the placement rules.
- `pipeline/worldgen/eclipse.py`: the two-moon eclipse simulation.
- `pipeline/worldgen/export/veg.py` and `viewer/src/detail/veg.ts`: the colours and textures of the magical places.

New map layers: **Substrate density**, **Mana (density and flows)**, **Mana conditions**, **Magical places**, **Spring tidal range**, **Eclipse frequency and Eclipse Tracks**. There is also a **Magical places (labels)** toggle, and the inspect panel reports substrate, mana, condition, place, tidal range and eclipse frequency.

## How it works

### 1. Substrate density (fixed in time)
Density starts from the geologic province:
- **dense:** shields 0.9, old orogens 0.74, platforms 0.68;
- **middling:** high plateaus 0.55, continental shelves 0.5;
- **thin:** young mountains 0.3, island arcs 0.2, trenches 0.15, hotspots 0.14, rifts 0.1, mid-ocean ridges 0.08;
- **ocean floor:** 0.22 to 0.62, rising with sea-floor age.

The province map is warped and blurred (~60 km transitions) so the old crust blocks don't keep straight edges. Density then thins near active plate boundaries (convergent and transform, within ~200 km). Continent-scale and local variation is added on top.

**Author edits:** a `world/magic.yaml` file with a `substrate:` list of `{lat, lon, radius_km, delta}` raises or lowers density anywhere. The file doesn't exist yet; nothing breaks without it.

### 2. Mana: a second hydrology
- **Production.** Living things make mana: actual evapotranspiration (Stage 6) × biomass (tree cover).
- **Flow.** Mana flows over a potential surface: smoothed height (~70 km) plus 1.6 km-equivalent × (1 − substrate). So it drains off heights and broken, thin ground toward low, dense ground.
- **Pools.** Enclosed hollows of that surface are the **mana pools**.
- **Retention.** Each cell keeps a share of what passes: 1–8 % depending on density, up to ~60 % in pools. The rest flows on and finally drains into the sea.
- **Outputs.** What is held is the **mana density**, shown relative to the land median. The flux traces the **mana flows** (the bright lines on the mana layer).

### 3. Conditions
Every place has one of these conditions:

| Condition | Rule | Share of land |
|---|---|---|
| Bloom-rich | top 10 % of mana on substrate > 0.4 | 8.8 % |
| Drained | bottom 7 % of mana (ice excluded), and the rings around Mana Sinks | 5.3 % |
| Torn | very thin substrate within 160 km of an active boundary | 2.9 % |
| Fading | around the Hollowed Uplands | ~0 % |
| Claimed | held by a power | ~0 % |

Fading and Claimed are tiny for now. History will add most of them in Phase 2.

Feedback into vegetation: bloom-rich land is a little greener and more wooded; drained land is paler.

### 4. Tides and eclipses
**Moon assumptions (placeholders).** `planet.yaml` only gives relative sizes, so I assumed:
- **Moon A:** Luna-sized, 384,400 km out, period 20 days.
- **Moon B:** 0.4 Luna mass, 270,000 km out, 11.6 days, so its synodic month is just over 12 days.
- **Year:** one Earth year (≈ 351 local days).

**Tides.** With the 1.2× planet radius, spring tides are about twice Earth's. Coastal range grows with shelf width and with funnel-shaped bays, and resonance varies along the coast:
- open coasts: 1–2 m;
- median coast: 1.6 m;
- top 1 %: 9 m;
- maximum: about 13 m.

**Eclipses.** Central eclipses of both moons were simulated over 400 years: 4,642 of them, about 1.4 per century at a typical place. Because Moon B's synodic month is close to 12 whole days, eclipses in one season land at nearly the same longitude. Their paths overlap into bright streaks.

The seven most re-hit paths are the **Eclipse Tracks**: long narrow belts across the continents, 6.3 M km² of land in all. These show on the eclipse layer but don't change the ground's look.

### 5. The magical places
Each place is placed by its catalogue entry's **Cause / Where**. The total is **145**, about 20 per continent; history-driven places come later. Sizes run from valley to province.

| Place | Rule (from the catalogue) | Count |
|---|---|---|
| Giant-Growth Basin | warm mana pool on dense ground, top mana | 6 |
| Hurried Valley | valleys with strong mana flow above giant-growth basins | 8 |
| Unrotting Forest | forest on very dense ground, far inland, cool | 6 |
| Climbing Waters | isolated massif on old crust, wet enough for springs | 5 |
| Witness Meadow | steppe, forest-steppe or alpine meadow on dense ground | 7 |
| Stillwater Lake | lakes above 900 m on dense ground | 8 |
| Living Stone | karst or sandstone country on dense ground | 5 |
| Mixing Fen | warm wetland on dense ground | 5 |
| Bright Spring (point + 6 km halo) | valleys with top mana on very dense ground | 26 |
| Fade Country | very thin ground in rifts, arcs and hotspots | 6 |
| Mana Sink (+ drained ring) | low ground, anywhere | 6 |
| Hollowed Upland | uplands near active faults, dense but low in mana | 5 |
| Battery Wood | mana-rich forest with irregular dry seasons, near eclipse or tide zones | 6 |
| Fish-Rain Coast | dry plateau within 450 km of a trench | 2 |
| Night-Pool | deep basins and gorges | 4 |
| Sky-Meadow Isles | high, mana-rich enclosed basins | 3 |
| Folded Pass (points) | saddles in remote high ranges | 6 |
| Mana-Tide Flats | low coasts with big tides and good mana | 4 |
| Drowned Tide-Forest (Part B) | tropical forested coasts with big tides | 4 |
| Mega-Tidal Flat (Part B) | shallow sea along the biggest-tide coasts | 8 |

**Shapes.** A place is not a disc stamped onto a biome. From its seed it grows outward, cell by cell, into the neighbouring ground that best fits its own rule. Growth stops at a target area: π r² ± 40 %, with r set per kind.

Each kind follows its own ground:
- **Giant-Growth Basins** fill their mana pool and basin floor.
- **Hurried Valleys, Night-Pools and Halted Seasons** run along valley floors.
- **Climbing Waters** take the massif.
- **Unrotting Forest, Battery Wood and Turning Wood** follow the forest.
- **Witness Meadows** follow the grassland.
- **Mixing Fens and Fever Marshes** follow the wetland.
- **Fade Country** spreads over the thinnest ground.

Noise at the place's own scale adds lobes, embayments and ragged edges. The outlines are as irregular as the biome boundaries, and each place reads as a small biome of its own. Total land area is about 1.9 M km², with places from ~1,000 km² (valleys) to 60–90,000 km² (basins, fade country).

**Powers, placed by design.** Powers hold the land of each of these places, so it counts as Claimed:

| Place | Where | Count |
|---|---|---|
| Standing Storm | a 260 km storm over a small island in warm sea | 1 |
| Heaped Sea | open ocean far from land | 2 |
| Wandering Massif | moving mountain with trench and rubble trail | 1 |
| Turning Wood | old forest | 3 |
| Fever Marsh | warm swamp | 3 |
| Lake of Wrong Tides | a large lake near the coast | 1 |
| Halted Season | one autumn valley, one late-winter valley | 2 |

**Standing Storm (19.1° E, 9.2° N).** It is drawn as a spiral of cloud bands around a clear eye, on both the overview and the deep zoom; from close in the cloud thins so you can see the island. Its rain bands make the nearby coasts lush, through a local override of the Stage 7 vegetation.

**Wandering Massif (95.8° E, 42.0° S).** It is a real change to the terrain: a ~3.4 km mountain, a 320 m trench ploughed ahead of it, and ~300 km of rubble ridges behind it. Rivers were computed before it, so they don't yet bend around it.

### 6. Colours
Most plants stay green. The colourful places are:
- **Blackleaf Scorch:** black foliage on ash-grey ground. **This entry is new; see question 1.**
- **Giant-Growth Basin:** saturated emerald.
- **Hurried Valley:** vivid yellow-green.
- **Witness Meadow:** silvery.
- **Battery Wood:** amber-copper crowns.
- **Night-Pool:** dark red and pale plants under permanent dusk.
- **Mana-Tide Flats:** magenta salt-marsh blooms.
- **Turning Wood:** blue-green.
- **Fever Marsh:** sickly yellow-green.
- **Halted autumn valley:** orange and red; the winter valley is under permanent snow.
- **Mixing Fen:** a mosaic of teal, magenta and ochre.
- **Fade Country:** pale and dusty.
- **Mana Sink:** bleached.
- **Bright Spring:** luminous green.
- **Sky-Meadow Isles:** floating meadow islands, each casting a shadow.
- **Stillwater Lake:** a mirror-pale surface.

The Stage 7 pigment islands (violetleaf, duskleaf, goldleaf, rustleaf) are unchanged.

## Waiting for Phase 2 (history)
- Grounds of the dead: Marked Field, Grave-Fog Valley, Remnant Reef, Charnel Terraces, Emptied Land.
- Residues of workings: Ember Steppe, Metal Wood, Crawling Stones, Mirage Country, Ward-Line Country, Leaning Country, Held Valley, Ageless Grove, Blurred Coast, Rust Waste, Unlinked Ground, Twinned Lakes, Sympathetic Forest, Misplaced Land.
- Cataclysms: Godfall, Imprinted Province, Flicker Country, Brought Sea, Weather-Scar, Starving Shrine-Land.
- Industry: Mill-Blight, Spoil Heaps.
- From Part B: Living-Root Lattice.

## Questions
1. **Black vegetation.** The docs have no natural "scorched land", so I invented **Blackleaf Scorch**: a seasonally dry, dense-substrate savanna where a recurring wildfire gained persistence and became a standing pattern (cosmology §"recurring process"). Plants there evolved black, char-proof foliage. There are two of them. Keep it, rename it, or move the black plants to the Ember Steppe once history exists?
2. **Moons.** Are the placeholder orbits acceptable? Moon B's ~12-day month is what creates the Eclipse Tracks. If you have real values (distances, periods, year length), the tides and eclipses recompute automatically.
3. **Density.** 145 places now, before any history. More, fewer, or different proportions?
4. **Wandering Massif.** Should the rivers be re-routed around it? That means re-running Stage 6 with the massif included.
