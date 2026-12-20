# Stage 14 report: Polities (sixth version)

**Status:** sixth version, close to final for the map. Review focus: **whether the states, colonial empires and zones feel right before governance systems are assigned.** Governments are placeholders: they will be replaced by systems from `planning/governance-brainstorm.md`, fitted to each state. Names, rulers and histories come with the write-up.

History of this stage:
- The first version had 681 states covering nearly all inhabited land.
- The second had about 70, which left the world empty.
- The third found a middle point.
- The fourth added three colonial empires, a state for every populated biome, and structures that follow each state's situation instead of a generic "kingdom".
- The fifth built the states around the **culture palette** (`docs/lore/cultures.md`), the 25 human culture types.
- This version gives the non-human peoples their own politics, subgroup by subgroup, from their articles (section 5c), and softens the culture palette: it is a **diversity check only** (there should be one plausible state for each type), not a design rule. Every state will be designed on its own.

Code and notes:
- `pipeline/worldgen/stages/s14_polities.py`: the simulation. The tunable numbers are at the top of the file:
  - `TIERS`, `N_ZONES`, `ZONE_REACH`, `THIN_K`;
  - `BIOME_MIN_POP` and `N_COLONIAL`;
  - `GOVERNMENTS`, `SPECIAL` and `ZONE_FEATURES`.
- `planning/polities-brainstorm.md` and `planning/governance-brainstorm.md`: the brainstorms behind it.
- `planning/polities/`: the results as data and a brief.

Map layers, under a **Polities** heading:
- **Polities:** each state in its own colour. Vassals, tributaries, protectorates and colonies are tinted toward their overlord, patchwork zones are hatched, and stateless land is uncoloured.
- **Fallen empires:** 8 fallen empires, oldest underneath.
- **Realms below and above:** the cave and canopy realms.
- **Human culture types:** the 25 types of the culture palette, region by region.

The inspect panel shows the polity, zone or "stateless land" at a point, any realm below or above, the fallen empires that once held it, and the human culture type.

## 1. Three kinds of land

| | People | Inhabited land | Entries to write |
|---|---|---|---|
| States | 58 % | 35 % | 183 |
| Patchwork zones | 15 % | 13 % | 45 |
| Stateless land | 27 % | 52 % | none: described by its peoples, languages and religions |

## 2. Size

The states range from 57 thousand to 119 million people. The median is 2.3M.

| People | States |
|---|---|
| under 0.5M | 40 |
| 0.5–1M | 20 |
| 1–3M | 39 |
| 3–10M | 45 |
| 10–30M | 28 |
| over 30M | 11 |

The smallest are trading posts, colonies, city-states and the states of thin biomes. The largest are the 16 great powers.

## 3. Structure

Structures now follow from each state's situation:

| Structure | Where it comes from |
|---|---|
| empire, great kingdom, mandala empire | great powers, by how many peoples and languages they hold and whether they are rice country |
| maritime empire | a great power with at least 3 colonies |
| rump empire | a state whose land holds the old core of a fallen empire |
| temple realm | a state that holds the homeland of a spreading tradition |
| federation of peoples, dual kingdom | several peoples or language families of similar size |
| march | a frontier state beside a great power five or more times its size |
| sea kingdom, island realm | mostly coastal or island populations |
| feudal kingdom | temperate farmland |
| corridor state | a great river valley |
| desert kingdom, oasis state, highland kingdom, mountain principality, marsh realm, northern realm, forest kingdom | mostly desert, mountains, marsh, tundra and taiga, or jungle |
| temple-city, oasis city, free port, city-state | the city-states of the Canal Cities, the oases, the archipelago and the Olive Republics |
| league of city-states, trading league | Olive Republic cities or Cold-Sea chieftaincies bound together |
| island chiefdom, house chiefdom, sea chieftaincy | chiefdoms of the Ocean Navigators, the Salmon Coast and the Cold-Sea Raiders |
| caravan empire, caravan kingdom | the Sahel-edge caravan states |
| monastic realm | the high plateaus |
| thalassocracy | the sea powers of the bridging archipelago |
| steppe empire, tent confederation | the greatest horse confederation; the desert nomads |
| principality, elective kingdom, kingdom | the rest |
| city-state | a small state that is mostly one city |
| iron khanate, red city, delta empire, stilt-city kingdom, port principality, lagoon kingdom, hunting kingdom, grown city, martial order, giants' basin realm | the states of non-human subgroups (section 5c) |
| pastoral confederation | herding country |
| trading post, colony, colonial province | the colonies of the maritime empires |
| refuge, domain of a power | the Emptied Land, and ground held by a power |

Counts: 25 kingdom, 16 city-state, 7 empire, 7 march, 7 sea kingdom, 6 Berkapkhē red city, 6 colony, 6 dual kingdom, 6 trading post, 5 Alakapkhē crown-town, 5 principality, 5 temple realm, 5 temple-city, 4 Hirkhē forge principality, 4 Nahkhē pearl house, 4 colonial province, 4 federation of peoples, 4 feudal kingdom, 4 great kingdom, 4 sea chieftaincy, 3 Gulikhē port principality, 3 Hirkhē pilgrim town, 3 caravan empire, 3 elective kingdom, 3 island chiefdom, 3 maritime empire, 3 pastoral confederation, 2 Berkapkhē iron khanate, 2 Hunkhē hunting kingdom, 2 Mulpik martial order, 2 free port, 2 house chiefdom, 2 thalassocracy, 1 Alawankhē forest confederacy, 1 Gulikhē delta empire, 1 Gulikhē stilt-city kingdom, 1 Hanëkhē giants' basin realm, 1 Nahkhē lagoon kingdom, 1 Nukhkhē island commonwealth, 1 Talkhē grown city, 1 corridor state, 1 desert kingdom, 1 monastic realm, 1 oasis city, 1 oasis state, 1 paramount chiefdom, 1 rump empire, 1 steppe empire, 1 tent confederation.

## 4. Colonial empires

Three coastal great powers are maritime empires, at most two per landmass. Each holds 4–7 colonies on far coasts, at least 2,000 km from home:
- **trading posts:** a port and its hinterland of a few days' travel;
- **colonies:** a port and its surrounding country;
- **colonial provinces:** larger territories.

Each also has 1–2 overseas protectorates: small coastal states that keep their own rulers. Colonies are placed only in land no state holds.

| Empire | People | Colonies | Protectorates |
|---|---|---|---|
| Polity 2 (maritime empire, south Ēkudō) | 91M | 3 colonies, 2 trading posts | Polity 73 (federation of peoples, west Bēsadō), Polity 77 (kingdom, east Bēsadō) |
| Polity 6 (maritime empire, northwest Ēkudō) | 46M | 2 colonial provinces, 1 colony, 2 trading posts | Polity 52 (dual kingdom, southeast Bēsadō), Polity 159 (island chiefdom, island) |
| Polity 13 (maritime empire, west Selidō) | 28M | 2 colonial provinces, 2 colonies, 2 trading posts | Polity 108 (city-state, northwest Bēsadō) |

There are also 33 vassals and tributaries on land.

## 5. The culture palette (a diversity check)

The palette is only a check that the map has room for each kind of human society; when a state is designed, its culture type is a rough hint at most. Each inhabited region gets the human culture type its landscape calls for (`pipeline/worldgen/cultures.py`): biome, way of life, height and relief, distance to the coast, islands, nearby volcanoes and deserts. Each type has a political form, taken from its description in the palette:
- **kingdoms grow here:** ordinary states form as before.
- **rival small polities:** large states find the land costly to absorb (2.5 times for the Canal Cities and Terrace Patchwork, 1.2 for the Olive Republics). The Canal Cities get rival temple-cities, the Olive Republics city-states and leagues, the Clan Kingdoms "clan lordships" zones, and each mountain pocket of the Terrace Patchwork a "hill lordships" zone of its own.
- **a form of its own:** seeded directly: up to 4 horse confederations (the strongest a steppe empire) and 2 desert tent confederations; caravan kingdoms on the desert edge; monastic realms on the high plateaus; two thalassocracies and two free ports in the bridging archipelago; oasis cities; island chiefdoms, house chiefdoms and sea chieftaincies.
- **mostly stateless:** states pay 3–4 times as much to absorb it, no ordinary state has its seat there, and patchwork zones form there less readily.

| Culture type | Politics | People | In states | In zones | Stateless | Main structures there |
|---|---|---|---|---|---|---|
| Canal Cities | rival small polities | 22M | 53 % | 36 % | 11 % | 5 temple-city, 1 pastoral confederation |
| Temple-Kingdoms | kingdoms grow here | 19M | 84 % | 14 % | 2 % | 2 colony, 1 great kingdom, 1 Gulikhē port principality |
| Clan Kingdoms | rival small polities | 781M | 74 % | 15 % | 11 % | 15 kingdom, 5 empire, 5 march, 4 feudal kingdom, 3 maritime empire |
| Courtly Rice States | kingdoms grow here | 77M | 84 % | 1 % | 15 % | 3 kingdom, 2 empire, 2 dual kingdom, 2 march, 1 great kingdom |
| Olive Republics | rival small polities | 193M | 80 % | 10 % | 10 % | 8 city-state, 6 kingdom, 4 Berkapkhē red city, 3 maritime empire, 3 temple realm |
| Terrace Patchwork | rival small polities | 25M | 7 % | 46 % | 47 % | 1 kingdom |
| Plateau Monasteries | a form of its own | 11M | 18 % | 0 % | 81 % | 1 monastic realm |
| Ash-Soil Farmers | kingdoms grow here | 32M | 41 % | 6 % | 53 % | 2 kingdom, 1 empire, 1 federation of peoples, 1 trading post, 1 dual kingdom |
| Horse Confederations | a form of its own | 49M | 35 % | 13 % | 52 % | 3 pastoral confederation, 1 steppe empire, 1 oasis state |
| Cattle Age-Sets | mostly stateless | 31M | 17 % | 16 % | 67 % | 1 Hirkhē forge principality |
| Bronze Kingdoms | kingdoms grow here | 451M | 54 % | 18 % | 28 % | 8 kingdom, 4 principality, 3 empire, 3 caravan empire, 3 temple realm |
| Caravan Empires | a form of its own | 180M | 48 % | 15 % | 36 % | 3 caravan empire, 2 temple realm, 2 kingdom, 1 Gulikhē delta empire, 1 great kingdom |
| Tent-and-Oasis Peoples | a form of its own | 69M | 30 % | 10 % | 61 % | 2 kingdom, 1 steppe empire, 1 Talkhē grown city, 1 oasis city, 1 pastoral confederation |
| Dryland Foragers | mostly stateless | 1M | 10 % | 0 % | 90 % | — |
| Canopy Peoples | mostly stateless | 19M | 4 % | 30 % | 66 % | 1 Alakapkhē crown-town |
| River-Forest Horticulturalists | mostly stateless | 67M | 10 % | 11 % | 79 % | 2 sea kingdom |
| Oracle Towns | kingdoms grow here | 284M | 51 % | 16 % | 32 % | 10 kingdom, 4 city-state, 4 dual kingdom, 3 great kingdom, 3 sea kingdom |
| Reed-Marsh Folk | mostly stateless | 11M | 42 % | 26 % | 32 % | 1 pastoral confederation, 1 oasis state |
| Taiga Herder-Hunters | mostly stateless | 22M | 12 % | 10 % | 78 % | — |
| Ice-Coast Hunters | mostly stateless | 8M | 3 % | 1 % | 96 % | — |
| Salmon Coast | a form of its own | 33M | 45 % | 17 % | 38 % | 2 house chiefdom, 1 federation of peoples, 1 colonial province, 1 Nukhkhē island commonwealth |
| Archipelago Traders | a form of its own | 60M | 58 % | 0 % | 42 % | 2 thalassocracy, 2 free port, 1 Hanëkhē giants' basin realm |
| Ocean Navigators | a form of its own | 6M | 29 % | 0 % | 71 % | 3 island chiefdom |
| Cold-Sea Raiders | a form of its own | 47M | 43 % | 20 % | 37 % | 4 sea chieftaincy, 2 kingdom, 2 city-state, 1 sea kingdom, 1 march |

The Temple-Kingdoms' wet-rice land is mostly Gulikhē, so its states are theirs. The Clan Kingdoms, the largest type, hold most of the old empires.

## 5b. A state in every biome

After the main growth, every biome with at least 2M people and no state of its own gets one, unless most of its people belong to stateless culture types (so the marshes of the Reed-Marsh Folk stay free). Ice sheets and very small biomes are left to zones and stateless land.

| Biome | People | States mostly in it |
|---|---|---|
| Ice sheet / glacier | 3M | 0 |
| Tundra | 9M | 0 |
| Alpine meadow / páramo | 12M | 1 |
| Boreal forest (taiga) | 122M | 4 |
| Temperate conifer forest | 58M | 6 |
| Temperate broadleaf & mixed forest | 448M | 28 |
| Temperate rainforest | 73M | 4 |
| Mediterranean woodland & scrub | 377M | 32 |
| Temperate grassland / steppe | 51M | 5 |
| Cold desert | 41M | 4 |
| Hot desert | 32M | 1 |
| Xeric shrubland / thornscrub | 81M | 4 |
| Tropical savanna | 173M | 17 |
| Tropical dry forest | 413M | 32 |
| Tropical rainforest | 416M | 36 |
| Tropical montane / cloud forest | 2M | 1 |
| Flooded grassland / marsh | 11M | 0 |
| Canopy-deck jungle | 19M | 1 |
| Forest-steppe / wooded grassland | 69M | 3 |
| Subtropical humid forest | 88M | 4 |

## 5c. Non-human peoples

Each non-human people's article describes its subgroups and their sizes (`encyclopedia/peoples/species/`). `pipeline/worldgen/species_politics.py` gives each subgroup its share of the people, as in the article, in the land that fits it best (a rough score on landscape: closeness to its biome, relief, dryness, shore, cities, volcanoes), and the political form its article describes. Only some forms make states:
- **one large state, kingdoms, principalities, city-states, a confederacy:** states, seeded where at least 1.2M of the subgroup live in their own heartland (30 % or more of the people there). They grow cheaply through their own people and dearly outside them.
- **assemblies and clans:** a patchwork zone, not a state (the Nukhkhē smith-clans and rebuilding communes, the Dalkhē summit hermitages, the Hittup herd-lineages).
- **stateless:** bands, lineages, herders, hidden forest holds (most Lamhankhē and Alawankhē, the Hirkhē caravaneers and herders, the Talkhē crystal wardens, the Storm Mulpik).
- The Lamhankhē Lake Courts, though they have monarchs, rule only their own lake communities, so they are a patchwork zone, not a state.
- A non-human state finds land where its people are few very costly to take, so most stay mostly their own people (the Alawankhē forest confederacy is about half Alawankhē, the Hunkhē kingdoms about 60 % Hunkhē).
- **inside other states:** guild quarters and river communities (the Nukhkhē harbour guilds, the River Hunkhē).

Small peoples (under about 1.2M) never form states. The underground and canopy realms (section 3) are separate. Each article now has a "Politics today" section (`python -m worldgen.politics_articles`).

| People | Subgroup | Form | People | States | In own states | In zones |
|---|---|---|---|---|---|---|
| Gulikhē | The Lily-Sea Folk | stateless | 9.9M | — | 0 % | 42 % |
| Gulikhē | The Terrace Serpent-Clans | assemblies and clans (zones) | 10.8M | — | 0 % | 58 % |
| Gulikhē | The Marsh Clans | stateless | 9.9M | — | 0 % | 48 % |
| Gulikhē | The Monsoon Port-Principalities | principalities | 12.2M | 109, 116, 124 | 10 % | 12 % |
| Gulikhē | The Stilt-City Kingdoms | kingdoms | 15.3M | 37 | 23 % | 32 % |
| Gulikhē | The Coiled Throne | one large state | 31.7M | 8 | 63 % | 19 % |
| Berkapkhē | The Red Cities | city-states | 20.0M | 83, 115, 136, 144, 161, 162 | 25 % | 0 % |
| Berkapkhē | The Thorn-Country Herders | stateless | 12.5M | — | 0 % | 0 % |
| Berkapkhē | The Valley Clans | assemblies and clans (zones) | 20.0M | — | 0 % | 13 % |
| Berkapkhē | The Iron Khanates | kingdoms | 26.7M | 19, 21 | 64 % | 0 % |
| Nukhkhē | The Dust Wanderers | stateless | 3.2M | — | 0 % | 12 % |
| Nukhkhē | The Harbour Guild-Towns | inside other states | 10.1M | — | 0 % | 17 % |
| Nukhkhē | City Nukhkhē | inside other states | 7.3M | — | 0 % | 45 % |
| Nukhkhē | The Pumice Drifters | stateless | 6.3M | — | 0 % | 18 % |
| Nukhkhē | The Ash-Isle Commons | confederacy | 12.0M | 104 | 7 % | 9 % |
| Nukhkhē | The Rift Smith-Clans | assemblies and clans (zones) | 10.1M | — | 0 % | 60 % |
| Nukhkhē | The Fault-Line Farmers | assemblies and clans (zones) | 13.9M | — | 0 % | 49 % |
| Nahkhē | The Kelp Coast Clans | stateless | 12.1M | — | 0 % | 13 % |
| Nahkhē | The Upwelling Fleets | stateless | 7.2M | — | 0 % | 6 % |
| Nahkhē | The Coral-Tower Peoples | stateless | 12.0M | — | 0 % | 0 % |
| Nahkhē | The Lagoon Kingdoms | kingdoms | 12.0M | 126 | 6 % | 2 % |
| Nahkhē | The Pearl Houses | principalities | 16.5M | 128, 133, 135, 138 | 17 % | 12 % |
| Hirkhē | The Singing Stone Clans | stateless | 7.7M | — | 0 % | 12 % |
| Hirkhē | The Mirrorflat Pilgrim Towns | city-states | 7.5M | 167, 173, 177 | 5 % | 8 % |
| Hirkhē | The Lava-Country Forges | principalities | 15.0M | 113, 142, 145, 170 | 12 % | 7 % |
| Hirkhē | The Ember Steppe Herders | stateless | 9.9M | — | 0 % | 7 % |
| Hirkhē | The Salt Caravaneers | stateless | 14.9M | — | 0 % | 24 % |
| Alakapkhē | The Root-Bridge Builders | stateless | 7.0M | — | 0 % | 50 % |
| Alakapkhē | The Upper-Crown Towns | city-states | 12.3M | 154, 171, 174, 175, 178 | 6 % | 27 % |
| Alakapkhē | The Deck Lineages | stateless | 15.7M | — | 0 % | 74 % |
| Talkhē | The Pinnacle Refuges | stateless | 1.8M | — | 0 % | 0 % |
| Talkhē | The Crystal Wardens | stateless | 2.8M | — | 0 % | 0 % |
| Talkhē | The Grown Cities | city-states | 3.3M | 147 | 14 % | 0 % |
| Lamhankhē | The Lake Courts | assemblies and clans (zones) | 11.9M | — | 0 % | 15 % |
| Lamhankhē | The Valley Retreats | stateless | 5.0M | — | 0 % | 9 % |
| Lamhankhē | The Forest Holds | stateless | 7.9M | — | 0 % | 16 % |
| Alawankhē | Duskleaf Alawankhē | confederacy | 1.5M | 54 | 91 % | 0 % |
| Alawankhē | Turning-Wood Alawankhē | stateless | 1.0M | — | 0 % | 0 % |
| Alawankhē | Old-Growth Alawankhē | stateless | 1.4M | — | 0 % | 0 % |
| Dalkhē | The Isle-Crossers | stateless | 0.4M | — | 0 % | 0 % |
| Dalkhē | The Cloudsea Herders | stateless | 2.1M | — | 0 % | 0 % |
| Dalkhē | The Summit Hermitages | assemblies and clans (zones) | 1.6M | — | 0 % | 2 % |
| Hanëkhē | The Herd-Keepers | stateless | 0.8M | — | 0 % | 0 % |
| Hanëkhē | The Basin Farmers | principalities | 1.2M | 141 | 39 % | 0 % |
| Hunkhē | River Hunkhē | inside other states | 18.0M | — | 0 % | 55 % |
| Hunkhē | Savanna Hunkhē | kingdoms | 26.9M | 43, 66 | 19 % | 47 % |
| Mulpik | Storm Mulpik | stateless | 3.1M | — | 0 % | 13 % |
| Mulpik | Mountain Mulpik | principalities | 7.3M | 125, 150 | 18 % | 26 % |
| Hittup | Hittup herd-lineages | assemblies and clans (zones) | 20.0M | — | 0 % | 47 % |

## 6. How it works (summary)

1. **Seats:**
   - 14 great powers;
   - up to 62 mid-sized and 20 small states;
   - the culture seats of section 5 (city-states, chiefdoms, caravan states, monastic realms, thalassocracies);
   - 4 horse confederations (the strongest a great steppe empire) and 2 tent confederations;
   - the states of the non-human subgroups that form them (section 5c);
   - a refuge in the Emptied Land;
   - up to 2 domains held by powers.
2. **Growth:** competitive flooding over the travel graph.
   - Thinly peopled land costs up to 5.5 times as much to hold as dense farmland.
   - Language borders double the cost, and religious borders add a third.
   - Each culture type adds its own cost for ordinary states (section 5); special forms grow cheaply within their own culture and dearly outside it, and sea powers cross water cheaply.
   - Each seat has a reach budget.
3. **Biome round:** as in section 5b.
4. **Drop:** states under 0.8M people are dropped. The thresholds are lower for small states and confederations (0.3M), monastic realms (0.2M), biome states and chiefdoms (0.1M), and city-states, the refuge and the domains (40k).
5. **Colonies and protectorates:** as in section 4. **Vassals and tributaries:** a state beside a great power at least four times its size often owes it something.
6. **Leagues:** up to 3 leagues of Olive Republic city-states or Cold-Sea chieftaincies.
7. **Zones:** the populous land left outside states, grouped into the 30 most populous patchworks (seeded more readily in patchwork cultures, and with a kind that follows the culture), plus a zone for each mountain pocket of the Terrace Patchwork.
8. **Attributes:** each state gets:
   - a structure (section 3) and a placeholder government;
   - its central cities and capital kind;
   - its languages, state religion and policy. The state religion is the main faith at its capital, with two corrections: a non-human state favours its own people's ways where most of its people follow them, and every great tradition with 5M followers or more is the favoured faith of at least one state (where it is strongest, never taking a tradition's only state). A faith held by under 15 % of the people is marked as the court's faith;
   - its peoples, goods and founding age;
   - its relations;
   - a special feature, repeated as rarely as possible.

## 7. Results

Largest states:

| State | People | Area (km²) | Special feature |
|---|---|---|---|
| Polity 1 (empire, northeast Ēkudō) | 119M | 4.1M | its rulers hold a mana well, and the well's rent pays for everything |
| Polity 2 (maritime empire, south Ēkudō) | 91M | 4.6M | its officials wear masks in office, and are known only by the office |
| Polity 3 (empire, north Ēkudō) | 74M | 3.8M | its ancestors' halls are the seats of government |
| Polity 4 (empire, east Selidō) | 60M | 2.4M | hires its judges from a neighbouring state, so that none are local |
| Polity 5 (empire, southeast Ēkudō) | 52M | 2.5M | built on a godfall: the dead god's body is quarry and relic, and mourners keep its gates |
| Polity 6 (maritime empire, northwest Ēkudō) | 46M | 2.4M | Lamhankhē advisers have served every dynasty for two thousand years |
| Polity 7 (empire, northwest Ēkudō) | 39M | 1.2M | its high council deliberates in silence, by written tablets |
| Polity 8 (Gulikhē delta empire, southeast Ēkudō) | 37M | 2.2M | its royal house claims descent from a Gulikhē princess, and may be right |
| Polity 9 (empire, southwest Ēkudō) | 35M | 1.4M | has fought a frozen war with a neighbour for three hundred years, behind a fortified line |
| Polity 10 (great kingdom, west Bēsadō) | 34M | 1.2M | lies on an eclipse track; its law turns on the eclipses, when oaths and debts end |

Zones:

| Zone | People | Small polities | Feature |
|---|---|---|---|
| Zone 1 (clan lordships, northeast Ēkudō) | 26M | about 52 | a single great market town that everyone shares and nobody rules |
| Zone 2 (The Deck Lineages (Alakapkhē, no states), south Ēkudō) | 10M | about 34 | mercenary companies that hire out to the great powers on every side |
| Zone 3 (petty kingdoms, east Bēsadō) | 18M | about 15 | a buffer between great powers, each bribing its lords against the other |
| Zone 4 (clan lordships, central Selidō) | 18M | about 36 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 5 (free cities, northwest Ēkudō) | 9M | about 15 | pirate harbours that every navy hunts and none has cleared |
| Zone 6 (petty kingdoms, west Bēsadō) | 16M | about 14 | an old marriage web: every ruling family is cousin to every other |
| Zone 7 (The Stilt-City Kingdoms (Gulikhē, small polities), south Ēkudō) | 15M | about 51 | a road of shrines that pilgrims walk end to end, protected by custom |
| Zone 8 (Savanna Hunkhē (Hunkhē, small polities), central Bēsadō) | 15M | about 50 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 9 (River Hunkhē (Hunkhē, no states), central Bēsadō) | 13M | about 44 | two great houses whose feud divides every town in it |
| Zone 10 (clan lordships, northeast Ēkudō) | 12M | about 25 | a common law court that every member obeys and no single ruler controls |
| Zone 11 (temple lands, southwest Ēkudō) | 6M | about 12 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 12 (chiefdoms, southeast Ēkudō) | 12M | about 40 | a league that forms only in war and dissolves when peace returns |
| Zone 13 (The Coiled Throne (Gulikhē, small polities), central Ēkudō) | 12M | about 39 | its villages elect a new war-leader each spring and depose them each autumn |
| Zone 14 (free cities, west Selidō) | 11M | about 18 | a sacred grove at its heart where no war may be fought |
| Zone 15 (sea chieftaincies, northwest Ēkudō) | 11M | about 36 | its towns pay one another in hostages, not coin |
| Zone 16 (Savanna Hunkhē (Hunkhē, small polities), central Bēsadō) | 11M | about 36 | refugees from every neighbouring war, who brought their own laws |
| Zone 17 (clan lordships, central Selidō) | 11M | about 21 | its rulers are chosen by a power that favours none of them for long |
| Zone 18 (chiefdoms, northeast Ēkudō) | 10M | about 33 | a moving war: some part of it is always fighting, never the same part twice |
| Zone 19 (chiefdoms, north Ēkudō) | 10M | about 33 | a common temple whose priests arbitrate between its rulers |
| Zone 20 (clan lordships, northeast Ēkudō) | 10M | about 20 | an outlaw country where the great powers send their exiles |
| Zone 21 (chiefdoms, central Selidō) | 10M | about 32 | an annual peace-fair where all its lords meet, trade and settle feuds |
| Zone 22 (petty kingdoms, central Selidō) | 5M | about 4 | an old marriage web: every ruling family is cousin to every other |
| Zone 23 (The Deck Lineages (Alakapkhē, no states), south Ēkudō) | 9M | about 31 | an old marriage web: every ruling family is cousin to every other |
| Zone 24 (City Nukhkhē (Nukhkhē, no states), west Bēsadō) | 9M | about 31 | an old marriage web: every ruling family is cousin to every other |
| Zone 25 (smith-clans (Nukhkhē), south Bēsadō) | 5M | about 15 | an old marriage web: every ruling family is cousin to every other |
| Zone 26 (chiefdoms, southwest Ēkudō) | 9M | about 30 | an old marriage web: every ruling family is cousin to every other |
| Zone 27 (temple lands, southeast Ēkudō) | 9M | about 18 | an old marriage web: every ruling family is cousin to every other |
| Zone 28 (clan lordships, southeast Bēsadō) | 8M | about 17 | an old marriage web: every ruling family is cousin to every other |
| Zone 29 (temple lands, northeast Ēkudō) | 8M | about 16 | an old marriage web: every ruling family is cousin to every other |
| Zone 30 (The Deck Lineages (Alakapkhē, no states), southwest Ēkudō) | 8M | about 26 | a mana-rich ground that no state has held for long |
| Zone 31 (smith-clans (Nukhkhē), west Bēsadō) | 2M | about 6 | an old marriage web: every ruling family is cousin to every other |
| Zone 32 (hill lordships, southeast Ēkudō) | 2M | about 17 | every valley is its own realm, and their councils meet once a generation |
| Zone 33 (hill lordships, southeast Bēsadō) | 1M | about 15 | an old marriage web: every ruling family is cousin to every other |
| Zone 34 (hill lordships, southeast Bēsadō) | 1M | about 15 | an old marriage web: every ruling family is cousin to every other |
| Zone 35 (hill lordships, southeast Bēsadō) | 1M | about 11 | an old marriage web: every ruling family is cousin to every other |
| Zone 36 (hill lordships, southeast Bēsadō) | 1M | about 9 | an old marriage web: every ruling family is cousin to every other |
| Zone 37 (hill lordships, south Bēsadō) | 1M | about 9 | an old marriage web: every ruling family is cousin to every other |
| Zone 38 (hill lordships, southeast Bēsadō) | 1M | about 8 | an old marriage web: every ruling family is cousin to every other |
| Zone 39 (serpent-clans (Gulikhē), south Ēkudō) | 3M | about 9 | an old marriage web: every ruling family is cousin to every other |
| Zone 40 (serpent-clans (Gulikhē), central Ēkudō) | 1M | about 4 | an old marriage web: every ruling family is cousin to every other |
| Zone 41 (valley clan assemblies (Berkapkhē), northwest Ēkudō) | 3M | about 8 | an old marriage web: every ruling family is cousin to every other |
| Zone 42 (smith-clans (Nukhkhē), west Bēsadō) | 2M | about 7 | an old marriage web: every ruling family is cousin to every other |
| Zone 43 (rebuilding communes (Nukhkhē), west Bēsadō) | 1M | about 4 | an old marriage web: every ruling family is cousin to every other |
| Zone 44 (lake courts (Lamhankhē), northwest Ēkudō) | 1M | about 4 | every lord in it claims the crown of the same fallen empire |
| Zone 45 (herd-lineages (Hittup), southeast Ēkudō) | 11M | about 38 | an old marriage web: every ruling family is cousin to every other |

Fallen empires:

| Empire | Area (km²) | Cause of fall |
|---|---|---|
| Fallen empire 1 (northeast Ēkudō, fell ~3300 years ago) | 2.8M | invasion from the steppe |
| Fallen empire 2 (west Bēsadō, fell ~2800 years ago) | 3.2M | the trade routes moved away |
| Fallen empire 3 (northwest Ēkudō, fell ~2650 years ago) | 2.4M | its state power starved when the cult was abandoned |
| Fallen empire 4 (southwest Ēkudō, fell ~2650 years ago) | 1.3M | a Godfall in its heartland |
| Fallen empire 5 (west Bēsadō, fell ~1900 years ago) | 2.6M | a Godfall in its heartland |
| Fallen empire 6 (south Ēkudō, fell ~1850 years ago) | 4.3M | the trade routes moved away |
| Fallen empire 7 (north Ēkudō, fell ~1700 years ago) | 2.3M | civil war over the succession |
| Fallen empire 8 (central Selidō, fell ~300 years ago) | 2.0M | the trade routes moved away |

## 8. Known limits

- Governments are placeholders, until the governance systems are assigned.
- Special features repeat across the 183 states: there are only 97 distinct ones. More will come with the governance work.
- Only 1,392 settlements exist yet (Phase 1 is still undone), so many colonies and zones have small towns.
- Numbers (Polity 6, Zone 3) are ordered by population and change if the stage is re-run.
- The non-human subgroups are placed by a rough score on landscape, so a subgroup tied to a biome its people barely reach (the Lily-Sea Folk, the Coral-Tower Peoples, the Singing Stone Clans) sits on the land nearest to it instead.
- The culture types are placed by rules on landscape, not simulated: their edges are sharp, and a few land in odd spots (small patches of one type inside another).
- Ash-Soil Farmers are placed near volcanoes, but their dense states did not all survive; most of that land is stateless or in zones.
