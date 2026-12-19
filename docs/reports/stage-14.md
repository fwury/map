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
| States | 60 % | 38 % | 169 |
| Patchwork zones | 14 % | 12 % | 47 |
| Stateless land | 26 % | 51 % | none: described by its peoples, languages and religions |

## 2. Size

The states range from 68 thousand to 122 million people. The median is 3.4M.

| People | States |
|---|---|
| under 0.5M | 31 |
| 0.5–1M | 10 |
| 1–3M | 38 |
| 3–10M | 50 |
| 10–30M | 29 |
| over 30M | 11 |

The smallest are trading posts, colonies, city-states and the states of thin biomes. The largest are the 18 great powers.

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

Counts: 23 kingdom, 12 city-state, 10 march, 9 federation of peoples, 9 trading post, 8 principality, 7 temple realm, 6 colony, 6 empire, 6 great kingdom, 5 elective kingdom, 5 temple-city, 4 Berkapkhē iron khanate, 4 Berkapkhē red city, 4 Nahkhē lagoon kingdom, 4 colonial province, 4 dual kingdom, 4 sea chieftaincy, 3 Hunkhē hunting kingdom, 3 caravan empire, 3 feudal kingdom, 3 island chiefdom, 3 maritime empire, 3 pastoral confederation, 2 Gulikhē stilt-city kingdom, 2 free port, 2 house chiefdom, 2 thalassocracy, 1 Gulikhē delta empire, 1 Gulikhē port principality, 1 Hanëkhē giants' basin realm, 1 Mulpik martial order, 1 Talkhē grown city, 1 chiefdom, 1 corridor state, 1 desert kingdom, 1 monastic realm, 1 oasis city, 1 sea kingdom, 1 steppe empire, 1 tent confederation.

## 4. Colonial empires

Three coastal great powers are maritime empires, at most two per landmass. Each holds 4–7 colonies on far coasts, at least 2,000 km from home:
- **trading posts:** a port and its hinterland of a few days' travel;
- **colonies:** a port and its surrounding country;
- **colonial provinces:** larger territories.

Each also has 1–2 overseas protectorates: small coastal states that keep their own rulers. Colonies are placed only in land no state holds.

| Empire | People | Colonies | Protectorates |
|---|---|---|---|
| Polity 1 (maritime empire, northeast Ēkudō) | 122M | 2 colonial provinces, 1 colony, 3 trading posts | Polity 81 (kingdom, southeast Bēsadō) |
| Polity 2 (maritime empire, south Ēkudō) | 93M | 3 colonies, 4 trading posts | Polity 47 (federation of peoples, central Bēsadō), Polity 100 (Nahkhē lagoon kingdom, island) |
| Polity 14 (maritime empire, west Selidō) | 26M | 2 colonial provinces, 2 colonies, 2 trading posts | Polity 106 (city-state, southwest Ēkudō) |

There are also 34 vassals and tributaries on land.

## 5. The culture palette (a diversity check)

The palette is only a check that the map has room for each kind of human society; when a state is designed, its culture type is a rough hint at most. Each inhabited region gets the human culture type its landscape calls for (`pipeline/worldgen/cultures.py`): biome, way of life, height and relief, distance to the coast, islands, nearby volcanoes and deserts. Each type has a political form, taken from its description in the palette:
- **kingdoms grow here:** ordinary states form as before.
- **rival small polities:** large states find the land costly to absorb (2.5 times for the Canal Cities and Terrace Patchwork, 1.2 for the Olive Republics). The Canal Cities get rival temple-cities, the Olive Republics city-states and leagues, the Clan Kingdoms "clan lordships" zones, and each mountain pocket of the Terrace Patchwork a "hill lordships" zone of its own.
- **a form of its own:** seeded directly: up to 4 horse confederations (the strongest a steppe empire) and 2 desert tent confederations; caravan kingdoms on the desert edge; monastic realms on the high plateaus; two thalassocracies and two free ports in the bridging archipelago; oasis cities; island chiefdoms, house chiefdoms and sea chieftaincies.
- **mostly stateless:** states pay 3–4 times as much to absorb it, no ordinary state has its seat there, and patchwork zones form there less readily.

| Culture type | Politics | People | In states | In zones | Stateless | Main structures there |
|---|---|---|---|---|---|---|
| Canal Cities | rival small polities | 22M | 49 % | 40 % | 11 % | 5 temple-city, 1 pastoral confederation |
| Temple-Kingdoms | kingdoms grow here | 19M | 83 % | 14 % | 3 % | 1 great kingdom, 1 trading post |
| Clan Kingdoms | rival small polities | 781M | 76 % | 14 % | 11 % | 8 kingdom, 5 march, 4 empire, 4 Berkapkhē iron khanate, 4 temple realm |
| Courtly Rice States | kingdoms grow here | 77M | 86 % | 1 % | 13 % | 3 kingdom, 2 empire, 2 dual kingdom, 2 march, 1 great kingdom |
| Olive Republics | rival small polities | 193M | 77 % | 13 % | 10 % | 7 city-state, 5 kingdom, 3 march, 2 maritime empire, 2 Berkapkhē red city |
| Terrace Patchwork | rival small polities | 25M | 12 % | 50 % | 38 % | 1 feudal kingdom |
| Plateau Monasteries | a form of its own | 11M | 19 % | 11 % | 70 % | 1 monastic realm |
| Ash-Soil Farmers | kingdoms grow here | 32M | 45 % | 14 % | 40 % | 1 kingdom, 1 empire, 1 feudal kingdom, 1 federation of peoples |
| Horse Confederations | a form of its own | 49M | 35 % | 11 % | 54 % | 3 pastoral confederation, 1 steppe empire, 1 desert kingdom |
| Cattle Age-Sets | mostly stateless | 31M | 19 % | 16 % | 66 % | — |
| Bronze Kingdoms | kingdoms grow here | 451M | 61 % | 14 % | 25 % | 7 kingdom, 6 principality, 4 federation of peoples, 3 empire, 3 city-state |
| Caravan Empires | a form of its own | 180M | 49 % | 16 % | 36 % | 3 caravan empire, 2 temple realm, 2 kingdom, 2 march, 1 great kingdom |
| Tent-and-Oasis Peoples | a form of its own | 69M | 36 % | 4 % | 61 % | 2 kingdom, 1 steppe empire, 1 oasis city, 1 pastoral confederation, 1 principality |
| Dryland Foragers | mostly stateless | 1M | 14 % | 2 % | 84 % | — |
| Canopy Peoples | mostly stateless | 19M | 6 % | 25 % | 69 % | — |
| River-Forest Horticulturalists | mostly stateless | 67M | 14 % | 8 % | 78 % | 1 colony, 1 colonial province, 1 march, 1 kingdom |
| Oracle Towns | kingdoms grow here | 284M | 55 % | 17 % | 28 % | 10 kingdom, 6 march, 4 principality, 3 great kingdom, 3 Nahkhē lagoon kingdom |
| Reed-Marsh Folk | mostly stateless | 11M | 48 % | 27 % | 25 % | 1 Gulikhē port principality, 1 pastoral confederation, 1 desert kingdom |
| Taiga Herder-Hunters | mostly stateless | 22M | 12 % | 24 % | 64 % | — |
| Ice-Coast Hunters | mostly stateless | 8M | 3 % | 2 % | 95 % | — |
| Salmon Coast | a form of its own | 33M | 48 % | 16 % | 36 % | 2 house chiefdom, 1 federation of peoples, 1 colonial province |
| Archipelago Traders | a form of its own | 60M | 56 % | 0 % | 44 % | 2 free port, 2 thalassocracy, 1 Hanëkhē giants' basin realm |
| Ocean Navigators | a form of its own | 6M | 28 % | 0 % | 72 % | 3 island chiefdom |
| Cold-Sea Raiders | a form of its own | 47M | 50 % | 7 % | 43 % | 4 sea chieftaincy, 2 city-state, 2 federation of peoples, 2 colonial province, 1 colony |

The Temple-Kingdoms' wet-rice land is mostly Gulikhē, so its states are theirs. The Clan Kingdoms, the largest type, hold most of the old empires.

## 5b. A state in every biome

After the main growth, every biome with at least 2M people and no state of its own gets one, unless most of its people belong to stateless culture types (so the marshes of the Reed-Marsh Folk stay free). Ice sheets and very small biomes are left to zones and stateless land.

| Biome | People | States mostly in it |
|---|---|---|
| Ice sheet / glacier | 3M | 0 |
| Tundra | 9M | 0 |
| Alpine meadow / páramo | 12M | 1 |
| Boreal forest (taiga) | 122M | 3 |
| Temperate conifer forest | 58M | 7 |
| Temperate broadleaf & mixed forest | 448M | 29 |
| Temperate rainforest | 73M | 3 |
| Mediterranean woodland & scrub | 377M | 30 |
| Temperate grassland / steppe | 51M | 6 |
| Cold desert | 41M | 4 |
| Hot desert | 32M | 1 |
| Xeric shrubland / thornscrub | 81M | 3 |
| Tropical savanna | 173M | 10 |
| Tropical dry forest | 413M | 30 |
| Tropical rainforest | 416M | 35 |
| Tropical montane / cloud forest | 2M | 1 |
| Flooded grassland / marsh | 11M | 0 |
| Canopy-deck jungle | 19M | 0 |
| Forest-steppe / wooded grassland | 69M | 2 |
| Subtropical humid forest | 88M | 4 |

## 5c. Non-human peoples

Each non-human people's article describes its subgroups (`encyclopedia/peoples/species/`). `pipeline/worldgen/species_politics.py` gives each subgroup the landscape it lives in and the political form its article describes. Only some forms make states:
- **one large state, kingdoms, principalities, city-states, a confederacy:** states, seeded where at least 1.2M of the subgroup live in their own heartland (30 % or more of the people there). They grow cheaply through their own people and dearly outside them.
- **assemblies and clans:** a patchwork zone, not a state (the Nukhkhē smith-clans and rebuilding communes, the Dalkhē summit hermitages, the Hittup herd-lineages).
- **stateless:** bands, lineages, herders, hidden forest holds (the Lamhankhē, the Alawankhē, the Talkhē crystal wardens, the Storm Mulpik).
- **inside other states:** guild quarters and river communities (the Nukhkhē harbour guilds, the River Hunkhē).

Small peoples (under about 1.2M) never form states. The underground and canopy realms (section 3) are separate. Each article now has a "Politics today" section (`python -m worldgen.politics_articles`). Subgroups whose landscape the people barely reach on today's map are listed there as "hardly any on the map".

| People | Subgroup | Form | People | States | In own states | In zones |
|---|---|---|---|---|---|---|
| Gulikhē | The Marsh Clans | stateless | 2.0M | — | 0 % | 66 % |
| Gulikhē | The Monsoon Port-Principalities | principalities | 2.0M | 141 | 22 % | 0 % |
| Gulikhē | The Stilt-City Kingdoms | kingdoms | 21.9M | 35, 55 | 64 % | 0 % |
| Gulikhē | The Coiled Throne | one large state | 64.0M | 4 | 80 % | 3 % |
| Berkapkhē | The Red Cities | city-states | 9.7M | 99, 131, 140, 155 | 26 % | 2 % |
| Berkapkhē | The Valley Clans | assemblies and clans (zones) | 1.1M | — | 0 % | 8 % |
| Berkapkhē | The Iron Khanates | kingdoms | 68.5M | 13, 20, 24, 36 | 96 % | 0 % |
| Nukhkhē | The Dust Wanderers | stateless | 0.6M | — | 0 % | 0 % |
| Nukhkhē | The Harbour Guild-Towns | inside other states | 0.6M | — | 0 % | 10 % |
| Nukhkhē | The Rift Smith-Clans | assemblies and clans (zones) | 14.4M | — | 0 % | 71 % |
| Nukhkhē | The Fault-Line Farmers | assemblies and clans (zones) | 47.3M | — | 0 % | 61 % |
| Nahkhē | The Coral-Tower Peoples | stateless | 0.1M | — | 0 % | 0 % |
| Nahkhē | The Kelp Coast Clans | stateless | 12.6M | — | 0 % | 0 % |
| Nahkhē | The Upwelling Fleets | stateless | 0.2M | — | 0 % | 0 % |
| Nahkhē | The Lagoon Kingdoms | kingdoms | 47.1M | 75, 98, 100, 124 | 19 % | 5 % |
| Hirkhē | The Mirrorflat Pilgrim Towns | city-states | 0.1M | — | 0 % | 0 % |
| Hirkhē | The Lava-Country Forges | principalities | 0.5M | — | 0 % | 0 % |
| Hirkhē | The Ember Steppe Herders | stateless | 7.5M | — | 0 % | 0 % |
| Hirkhē | The Salt Caravaneers | stateless | 46.8M | — | 0 % | 12 % |
| Alakapkhē | The Root-Bridge Builders | stateless | 1.2M | — | 0 % | 96 % |
| Alakapkhē | The Upper-Crown Towns | city-states | 1.0M | — | 0 % | 0 % |
| Alakapkhē | The Deck Lineages | stateless | 32.8M | — | 0 % | 44 % |
| Talkhē | The Crystal Wardens | stateless | 5.8M | — | 0 % | 0 % |
| Talkhē | The Grown Cities | city-states | 2.1M | 137 | 24 % | 0 % |
| Lamhankhē | The Lake Courts | kingdoms | 0.8M | — | 0 % | 19 % |
| Lamhankhē | The Valley Retreats | stateless | 0.2M | — | 0 % | 27 % |
| Lamhankhē | The Forest Holds | stateless | 23.9M | — | 0 % | 13 % |
| Alawankhē | Old-Growth Alawankhē | stateless | 4.0M | — | 0 % | 0 % |
| Dalkhē | The Cloudsea Herders | stateless | 1.4M | — | 0 % | 0 % |
| Dalkhē | The Summit Hermitages | assemblies and clans (zones) | 2.8M | — | 0 % | 78 % |
| Hanëkhē | The Basin Farmers | principalities | 2.0M | 138 | 20 % | 0 % |
| Hunkhē | Savanna Hunkhē | kingdoms | 41.7M | 31, 41, 61 | 44 % | 21 % |
| Hunkhē | River Hunkhē | inside other states | 3.2M | — | 0 % | 15 % |
| Mulpik | Storm Mulpik | stateless | 8.7M | — | 0 % | 0 % |
| Mulpik | Mountain Mulpik | principalities | 1.6M | 153 | 16 % | 0 % |
| Hittup | Hittup herd-lineages | assemblies and clans (zones) | 20.0M | — | 0 % | 44 % |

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
   - its languages, state religion and policy;
   - its peoples, goods and founding age;
   - its relations;
   - a special feature, repeated as rarely as possible.

## 7. Results

Largest states:

| State | People | Area (km²) | Special feature |
|---|---|---|---|
| Polity 1 (maritime empire, northeast Ēkudō) | 122M | 4.2M | its rulers hold a mana well, and the well's rent pays for everything |
| Polity 2 (maritime empire, south Ēkudō) | 93M | 4.7M | its rulers adopt their heirs from among orphans |
| Polity 3 (empire, north Ēkudō) | 72M | 3.7M | only women may hold office |
| Polity 4 (Gulikhē delta empire, south Ēkudō) | 64M | 4.2M | its royal house claims descent from a Gulikhē princess, and may be right |
| Polity 5 (empire, east Selidō) | 61M | 2.5M | has fought a frozen war with a neighbour for three hundred years, behind a fortified line |
| Polity 6 (empire, southeast Ēkudō) | 52M | 2.5M | built on a godfall: the dead god's body is quarry and relic, and mourners keep its gates |
| Polity 7 (great kingdom, northwest Ēkudō) | 46M | 2.4M | Lamhankhē advisers have served every dynasty for two thousand years |
| Polity 8 (great kingdom, northeast Ēkudō) | 37M | 1.8M | builds roads for its neighbours in return for their tolls |
| Polity 9 (empire, southwest Ēkudō) | 34M | 1.4M | moves its court to a winter capital each year |
| Polity 10 (thalassocracy, large-island) | 32M | 3.9M | a Hanëkhē guild runs its locks, canals and river traffic |

Zones:

| Zone | People | Small polities | Feature |
|---|---|---|---|
| Zone 1 (The Deck Lineages (Alakapkhē, no states), south Ēkudō) | 15M | about 50 | mercenary companies that hire out to the great powers on every side |
| Zone 2 (clan lordships, central Selidō) | 21M | about 42 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 3 (petty kingdoms, west Bēsadō) | 16M | about 13 | a buffer between great powers, each bribing its lords against the other |
| Zone 4 (free cities, west Selidō) | 15M | about 26 | every lord in it claims the crown of the same fallen empire |
| Zone 5 (temple lands, west Ēkudō) | 7M | about 15 | pirate harbours that every navy hunts and none has cleared |
| Zone 6 (clan lordships, south Bēsadō) | 14M | about 29 | a single great market town that everyone shares and nobody rules |
| Zone 7 (rival temple-cities, northwest Ēkudō) | 7M | about 14 | refugees from every neighbouring war, who brought their own laws |
| Zone 8 (clan lordships, northeast Ēkudō) | 12M | about 25 | a road of shrines that pilgrims walk end to end, protected by custom |
| Zone 9 (chiefdoms, southeast Ēkudō) | 12M | about 41 | a common law court that every member obeys and no single ruler controls |
| Zone 10 (The Deck Lineages (Alakapkhē, no states), south Ēkudō) | 11M | about 38 | its towns pay one another in hostages, not coin |
| Zone 11 (temple lands, east Ēkudō) | 11M | about 23 | two great houses whose feud divides every town in it |
| Zone 12 (petty kingdoms, east Bēsadō) | 11M | about 9 | an outlaw country where the great powers send their exiles |
| Zone 13 (clan lordships, northwest Ēkudō) | 11M | about 22 | its villages elect a new war-leader each spring and depose them each autumn |
| Zone 14 (clan lordships, central Selidō) | 11M | about 21 | an annual peace-fair where all its lords meet, trade and settle feuds |
| Zone 15 (Savanna Hunkhē (Hunkhē, small polities), central Bēsadō) | 10M | about 33 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 16 (chiefdoms, central Selidō) | 10M | about 32 | its rulers are chosen by a power that favours none of them for long |
| Zone 17 (chiefdoms, northeast Ēkudō) | 9M | about 31 | a moving war: some part of it is always fighting, never the same part twice |
| Zone 18 (rebuilding communes (Nukhkhē), west Bēsadō) | 9M | about 30 | a common temple whose priests arbitrate between its rulers |
| Zone 19 (Savanna Hunkhē (Hunkhē, small polities), central Bēsadō) | 9M | about 29 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 20 (chiefdoms, southeast Ēkudō) | 9M | about 29 | a league that forms only in war and dissolves when peace returns |
| Zone 21 (temple lands, southwest Bēsadō) | 8M | about 17 | a mana-rich ground that no state has held for long |
| Zone 22 (petty kingdoms, southwest Ēkudō) | 8M | about 7 | an old marriage web: every ruling family is cousin to every other |
| Zone 23 (chiefdoms, southeast Bēsadō) | 4M | about 14 | a sacred grove at its heart where no war may be fought |
| Zone 24 (clan lordships, north Ēkudō) | 8M | about 16 | refugees from every neighbouring war, who brought their own laws |
| Zone 25 (petty kingdoms, south Ēkudō) | 8M | about 6 | refugees from every neighbouring war, who brought their own laws |
| Zone 26 (free cities, northwest Bēsadō) | 7M | about 12 | refugees from every neighbouring war, who brought their own laws |
| Zone 27 (petty kingdoms, west Bēsadō) | 7M | about 6 | refugees from every neighbouring war, who brought their own laws |
| Zone 28 (chiefdoms, southeast Ēkudō) | 7M | about 24 | refugees from every neighbouring war, who brought their own laws |
| Zone 29 (clan lordships, central Selidō) | 7M | about 14 | refugees from every neighbouring war, who brought their own laws |
| Zone 30 (temple lands, northeast Ēkudō) | 7M | about 14 | refugees from every neighbouring war, who brought their own laws |
| Zone 31 (smith-clans (Nukhkhē), west Bēsadō) | 2M | about 6 | refugees from every neighbouring war, who brought their own laws |
| Zone 32 (hill lordships, southeast Ēkudō) | 2M | about 17 | every valley is its own realm, and their councils meet once a generation |
| Zone 33 (hill lordships, southeast Bēsadō) | 1M | about 15 | refugees from every neighbouring war, who brought their own laws |
| Zone 34 (hill lordships, southeast Bēsadō) | 1M | about 11 | refugees from every neighbouring war, who brought their own laws |
| Zone 35 (hill lordships, southeast Bēsadō) | 1M | about 9 | refugees from every neighbouring war, who brought their own laws |
| Zone 36 (hill lordships, south Bēsadō) | 1M | about 9 | refugees from every neighbouring war, who brought their own laws |
| Zone 37 (hill lordships, southeast Bēsadō) | 1M | about 8 | refugees from every neighbouring war, who brought their own laws |
| Zone 38 (smith-clans (Nukhkhē), west Bēsadō) | 2M | about 7 | refugees from every neighbouring war, who brought their own laws |
| Zone 39 (smith-clans (Nukhkhē), west Bēsadō) | 1M | about 4 | refugees from every neighbouring war, who brought their own laws |
| Zone 40 (smith-clans (Nukhkhē), south Bēsadō) | 1M | about 4 | refugees from every neighbouring war, who brought their own laws |
| Zone 41 (smith-clans (Nukhkhē), south Bēsadō) | 1M | about 4 | refugees from every neighbouring war, who brought their own laws |
| Zone 42 (rebuilding communes (Nukhkhē), south Bēsadō) | 8M | about 27 | refugees from every neighbouring war, who brought their own laws |
| Zone 43 (rebuilding communes (Nukhkhē), west Bēsadō) | 3M | about 9 | refugees from every neighbouring war, who brought their own laws |
| Zone 44 (rebuilding communes (Nukhkhē), west Bēsadō) | 2M | about 8 | refugees from every neighbouring war, who brought their own laws |
| Zone 45 (rebuilding communes (Nukhkhē), west Bēsadō) | 2M | about 6 | refugees from every neighbouring war, who brought their own laws |
| Zone 46 (summit hermitages (Dalkhē), southeast Ēkudō) | 2M | about 8 | refugees from every neighbouring war, who brought their own laws |
| Zone 47 (herd-lineages (Hittup), southeast Ēkudō) | 10M | about 34 | refugees from every neighbouring war, who brought their own laws |

Fallen empires:

| Empire | Area (km²) | Cause of fall |
|---|---|---|
| Fallen empire 1 (northeast Ēkudō, fell ~3350 years ago) | 6.3M | a magical disaster at its capital |
| Fallen empire 2 (west Selidō, fell ~2700 years ago) | 3.2M | its state power grew too strong and turned on it |
| Fallen empire 3 (southeast Ēkudō, fell ~1500 years ago) | 1.8M | civil war over the succession |
| Fallen empire 4 (central Nuzudō, fell ~1650 years ago) | 2.0M | over-extension and revolt of the provinces |
| Fallen empire 5 (west Bēsadō, fell ~1550 years ago) | 4.5M | over-extension and revolt of the provinces |
| Fallen empire 6 (northeast Ēkudō, fell ~450 years ago) | 3.1M | a magical disaster at its capital |
| Fallen empire 7 (north Ēkudō, fell ~500 years ago) | 2.4M | over-extension and revolt of the provinces |
| Fallen empire 8 (southwest Ēkudō, fell ~500 years ago) | 1.5M | its state power starved when the cult was abandoned |

## 8. Known limits

- Governments are placeholders, until the governance systems are assigned.
- Special features repeat across the 169 states: there are only 98 distinct ones. More will come with the governance work.
- Only 1,392 settlements exist yet (Phase 1 is still undone), so many colonies and zones have small towns.
- Numbers (Polity 6, Zone 3) are ordered by population and change if the stage is re-run.
- The non-human subgroups are placed by rules on landscape too; some subgroups in the articles (the Thorn-Country Herders, the Ash-Isle Commons, the Pearl Houses) find almost none of their people on today's map.
- The culture types are placed by rules on landscape, not simulated: their edges are sharp, and a few land in odd spots (small patches of one type inside another).
- Ash-Soil Farmers are placed near volcanoes, but their dense states did not all survive; most of that land is stateless or in zones.
