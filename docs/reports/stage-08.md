# Stage 8 report: Substrate, mana and the magical places

**Status:** second version (rework). Review focus: **where the one-of-a-kind places fall, and how they look.**

Code:
- `pipeline/worldgen/stages/s08_magic.py`: substrate, mana, conditions, tides and the placement rules.
- `pipeline/worldgen/places.py`: the catalogue and placement rules of every place.
- `pipeline/worldgen/volcanoes.py`: the volcano catalogue.
- `pipeline/worldgen/eclipse.py`: the two-moon calendar and eclipse simulation.
- `pipeline/worldgen/export/veg.py` and `viewer/src/detail/veg.ts`: the colours and textures of the places.
- `viewer/src/detail/volcano.ts` and `viewer/src/detail/crown.ts`: volcanoes and the Crowned Plain's tree at deep zoom.

New map layers: **Substrate density**, **Mana (density and flows)**, **Mana conditions**, **Magical places**, **Spring tidal range**, **Eclipse frequency**. There is also a **Magical places (labels)** toggle, and the inspect panel reports substrate, mana, condition, place, tidal range and eclipse frequency.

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

### 4. Calendar, moons and tides
The calendar and moons follow `world/planet.yaml`: a **385.08-day year**, Moon A with a 35-day month, Moon B much closer and smaller. Moon B raises tides about **3× stronger** than Moon A, and spring tides come every ~6 days. Coastal tidal range:
- median coast 1.3 m;
- top 1 %: 6.9 m;
- the three biggest-tide bays are the **Mega-Tidal Flats**.

Eclipses are still simulated (the **Eclipse frequency** layer), but the Eclipse Tracks were removed as places.

### 5. Volcanoes
Stage 2 now records every volcano it builds, so the map has a real list rather than guesses from the relief: **742 above sea level** plus **6 rift volcanic fields** (103 cinder cones). Each has a type (stratovolcano, caldera, shield, cinder cone, lava dome), an activity (extinct, dormant, active), a crater and sometimes a crater lake. At deep zoom each one is drawn as a cone with gullies, a crater or caldera, lava-flow tongues, ash, and a plume on active ones. 286 notable volcanoes and the 6 fields are map points; the 36 most notable have articles.

### 6. The places: one of each
Every place is now **unique** (one of each, with a few named exceptions). A rendered place grows from its seed over the ground that best fits its rule, so its edge follows the land (coasts, ridges, biome edges) rather than a circle. If the best site has no room, the next-best site is used.

**Rendered places** (they change the ground's look; area in km²):

| Place | Kind | Area | Where (lat, lon) |
|---|---|---|---|
| Canopy-Deck Jungle | landscape | 1,513,000 | 1.2, 108.6 |
| Violetleaf Meadows | landscape | 674,000 | 36.9, −124.2 |
| Banded Grassland | landscape | 230,000 | −37.4, 126.0 |
| Duskleaf Forest | landscape (whole island) | 154,000 | 35.1, 14.4 |
| Coral-Tower Archipelago | landscape | 106,000 | 2.0, 137.3 |
| Heaped Sea | magic (sea) | 95,000 | −39.7, −3.0 |
| Basalt Cliff Country | landscape | 74,000 | −20.3, −59.3 |
| Brought Sea | magic (salt lake in desert) | 65,500 | −35.8, 117.5 |
| Sky-Meadow Isles | magic (high basin) | 42,000 | −23.5, 131.5 |
| Singing Stone Country | landscape | 39,000 | 28.1, −111.5 |
| Lily Sea | landscape (nearly enclosed sea) | 39,000 | 0.2, −141.1 |
| Gypsum Dune Sea | landscape | 38,000 | −39.8, 108.0 |
| Loosened Ground | magic (whole island) | 31,000 | −18.4, −19.0 |
| Fade Country | magic | 29,000 | 62.1, 47.1 |
| Weather-Scar | magic (1,410 km rain band through desert) | 24,000 | 24.1, −112.4 |
| Stone Forest | landscape | 19,000 | −2.9, −148.2 |
| Cloud-Pillar Country | landscape | 18,000 | −0.4, −45.4 |
| Crystal Steppe | landscape | 17,000 | 35.1, −94.0 |
| Arch Country | landscape | 16,000 | −27.9, 125.7 |
| Cenote Plain | landscape | 15,000 | −2.3, −101.4 |
| Thousand Falls Escarpment | landscape (+12 waterfalls) | 8,000 | 34.7, 106.6 |
| Hollowed Upland | magic | 7,000 | 61.9, 30.6 |
| Misplaced Land | magic (tundra in rainforest) | 6,000 | −16.4, 132.4 |
| Striped Hills | landscape | 5,900 | −23.9, −60.4 |
| Drowned Tide-Forest | magic | 5,800 | 8.2, 68.5 |
| Lantern Fen | landscape | 4,300 | −7.1, 85.9 |
| Rime Forest | landscape (frosted all year) | 3,800 | −18.4, −38.8 |
| Crowned Plain | landscape (one tree over a Bright Spring) | 3,300 | 9.0, −102.2 |
| Remnant Reef | magic | 3,000 | −21.3, −109.8 |
| Hoodoo Valley | landscape | 3,000 | −35.3, −45.5 |
| Grown Orchard Range | human | 2,900 | 40.3, 156.3 |
| Mirror Terraces | human | 2,500 | −1.5, −123.8 |
| Climbing Waters | magic | 2,500 | −25.1, 135.1 |
| Hundred Stacks Coast | landscape | 1,700 | −29.8, 96.5 |
| Ice-Blade Field | landscape | 1,700 | −33.2, 119.6 |
| Polder Country | human | 1,500 | 45.8, −133.8 |
| Steam Forest | landscape | 900 | −30.3, −62.2 |
| Mega-Tidal Flat (×3) | coast | 1,600–3,000 | the three biggest-tide bays |

**Map points only** (one each unless noted): Giant-Growth Basin, Unrotting Forest, Witness Meadow, Stillwater Lakes (one cluster), Hurried Valley, Living Stone, Mixing Fen, Bright Spring (×3, one under the Crowned Plain's tree), Mana Sink, Fish-Rain Coast, Night-Pool, Folded Pass (×3), Mana-Tide Flats (×4), Fever Marsh (an existing marsh), Lake of Wrong Tides (an existing lake), Halted Season, Godfall (×5), Drifter Skies, Flowing-Sand Desert, Marked Field, Grave-Fog Valley, Charnel Terraces, Emptied Land, Ember Steppe, Crawling Stones, Mirage Country, Ward-Line Country, Leaning Country, Held Valley, Ageless Grove, Blurred Coast, Unlinked Ground, Sympathetic Forest, Standing Storm, Wandering Massif.

**Removed:** duskleaf, goldleaf and rustleaf forests, kelp coast, fog desert, mirrorflat, skylight cavern-land, terrace-pools, Glass Shallows, Stormstruck Plain, Twinned Lakes, Battery Wood, Turning Wood, Eclipse Tracks, Metal Wood, Rust Waste, Imprinted Province, Flicker Country, Starving Shrine-Land, and the industrial sites.

### 7. Map and encyclopedia
- In editing mode, the **Add** tool creates new entries from the map: settlements, sacred and historic sites, magical and natural places, and routes drawn point by point. See `encyclopedia/README.md`.
- Rendered places get an italic region label; map points get the purple star.
- The encyclopedia has three new sections: **Natural wonders**, **Magical places** and **Shaped landscapes**. They show without editing mode, because every place already has its name.
- Each article's text is your own description from `docs/lore/` (`landscapes.md`, `magical-biomes.md`, `biomes-and-geography.md`), matched by name. Violetleaf Meadows had no description there; I drafted one in `landscapes.md` (marked as a draft) for you to revise. Duskleaf Forest (which replaced Blackleaf Forest) uses your existing entry in `biomes-and-geography.md`.

## Questions
1. **Wandering Massif.** Should the rivers be re-routed around it? That means re-running Stage 6 with the massif included.
