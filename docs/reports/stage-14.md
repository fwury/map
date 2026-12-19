# Stage 14 report: Polities (fifth version)

**Status:** fifth version, close to final for the map. Review focus: **whether the states, colonial empires and zones feel right before governance systems are assigned.** Governments are placeholders: they will be replaced by systems from `planning/governance-brainstorm.md`, fitted to each state. Names, rulers and histories come with the write-up.

History of this stage:
- The first version had 681 states covering nearly all inhabited land.
- The second had about 70, which left the world empty.
- The third found a middle point.
- The fourth added three colonial empires, a state for every populated biome, and structures that follow each state's situation instead of a generic "kingdom".
- This version builds the states around the **culture palette** (`docs/lore/cultures.md`): every region gets one of its 25 human culture types, and each type's own politics shapes the map (section 5).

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
| States | 58 % | 37 % | 176 |
| Patchwork zones | 14 % | 11 % | 38 |
| Stateless land | 28 % | 53 % | none: described by its peoples, languages and religions |

## 2. Size

The states range from 68 thousand to 97 million people. The median is 3.0M.

| People | States |
|---|---|
| under 0.5M | 30 |
| 0.5–1M | 13 |
| 1–3M | 46 |
| 3–10M | 43 |
| 10–30M | 34 |
| over 30M | 10 |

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
| mandala kingdom, court kingdom, oracle kingdom, sacred kingdom, fire-temple realm, maritime republic, high kingship, caravan kingdom | a mid-sized state whose people are mostly of one culture type (section 5) |
| temple-city, oasis city, free port, city-state | the city-states of the Canal Cities, the oases, the archipelago and the Olive Republics |
| league of city-states, trading league | Olive Republic cities or Cold-Sea chieftaincies bound together |
| island chiefdom, house chiefdom, sea chieftaincy | chiefdoms of the Ocean Navigators, the Salmon Coast and the Cold-Sea Raiders |
| caravan empire, caravan kingdom | the Sahel-edge caravan states |
| monastic realm | the high plateaus |
| thalassocracy | the sea powers of the bridging archipelago |
| steppe empire, tent confederation | the greatest horse confederation; the desert nomads |
| principality, elective kingdom, kingdom | the rest |
| city-state | a small state that is mostly one city |
| hold | a state of a non-human people |
| pastoral confederation | herding country |
| trading post, colony, colonial province | the colonies of the maritime empires |
| refuge, domain of a power | the Emptied Land, and ground held by a power |

Counts: 12 high kingship, 11 trading post, 10 city-state, 10 kingdom, 9 sacred kingdom, 8 temple-city, 7 colony, 7 empire, 7 principality, 6 oracle kingdom, 6 sea chieftaincy, 4 Berkapkhē hold, 4 Gulikhē hold, 4 great kingdom, 4 march, 4 maritime republic, 3 Hirkhē hold, 3 Nahkhē hold, 3 caravan empire, 3 caravan kingdom, 3 free port, 3 island chiefdom, 3 maritime empire, 3 pastoral confederation, 2 Alakapkhē hold, 2 Hunkhē hold, 2 Nukhkhē hold, 2 colonial province, 2 elective kingdom, 2 feudal kingdom, 2 house chiefdom, 2 league of city-states, 2 monastic realm, 2 oasis city, 2 sea kingdom, 2 temple realm, 2 thalassocracy, 1 Dalkhē hold, 1 Hittup hold, 1 Lamhankhē hold, 1 Mulpik hold, 1 Talkhē hold, 1 corridor state, 1 court kingdom, 1 federation of peoples, 1 oasis state, 1 paramount chiefdom, 1 rump empire, 1 steppe empire, 1 tent confederation.

## 4. Colonial empires

Three coastal great powers are maritime empires, at most two per landmass. Each holds 4–7 colonies on far coasts, at least 2,000 km from home:
- **trading posts:** a port and its hinterland of a few days' travel;
- **colonies:** a port and its surrounding country;
- **colonial provinces:** larger territories.

Each also has 1–2 overseas protectorates: small coastal states that keep their own rulers. Colonies are placed only in land no state holds.

| Empire | People | Colonies | Protectorates |
|---|---|---|---|
| Polity 1 (maritime empire, northeast Ēkudō) | 97M | 3 colonies, 4 trading posts | Polity 138 (city-state, central Selidō), Polity 158 (island chiefdom, large-island) |
| Polity 7 (maritime empire, northwest Ēkudō) | 38M | 1 colonial province, 3 trading posts, 2 colonies | Polity 176 (free port, island) |
| Polity 25 (maritime empire, west Selidō) | 19M | 1 colonial province, 2 colonies, 4 trading posts | Polity 101 (Nahkhē hold, southeast Ēkudō) |

There are also 22 vassals and tributaries on land.

## 5. The culture palette

Each inhabited region gets the human culture type its landscape calls for (`pipeline/worldgen/cultures.py`): biome, way of life, height and relief, distance to the coast, islands, nearby volcanoes and deserts. Each type has a political form, taken from its description in the palette:
- **kingdoms grow here:** ordinary states form as before, and a mid-sized state mostly of one type takes that type's structure (a Temple-Kingdom becomes a mandala kingdom, the Oracle Towns oracle kingdoms, the Bronze Kingdoms sacred kingdoms).
- **rival small polities:** large states find the land costly to absorb (2.5 times for the Canal Cities and Terrace Patchwork, 1.7 for the Olive Republics, 1.4 for the Clan Kingdoms). The Canal Cities get rival temple-cities, the Olive Republics city-states and leagues, the Clan Kingdoms "clan lordships" zones, and each mountain pocket of the Terrace Patchwork a "hill lordships" zone of its own.
- **a form of its own:** seeded directly: up to 4 horse confederations (the strongest a steppe empire) and 2 desert tent confederations; caravan kingdoms on the desert edge; monastic realms on the high plateaus; two thalassocracies and three free ports in the bridging archipelago; oasis cities; island chiefdoms, house chiefdoms and sea chieftaincies.
- **mostly stateless:** states pay 3–4 times as much to absorb it, no ordinary state has its seat there, and patchwork zones form there less readily.

| Culture type | Politics | People | In states | In zones | Stateless | Main structures there |
|---|---|---|---|---|---|---|
| Canal Cities | rival small polities | 22M | 46 % | 37 % | 17 % | 8 temple-city, 1 pastoral confederation |
| Temple-Kingdoms | kingdoms grow here | 19M | 90 % | 6 % | 4 % | 2 Gulikhē hold, 1 great kingdom, 1 colony |
| Clan Kingdoms | rival small polities | 781M | 71 % | 16 % | 13 % | 12 high kingship, 5 empire, 4 Berkapkhē hold, 4 maritime republic, 4 sea chieftaincy |
| Courtly Rice States | kingdoms grow here | 77M | 82 % | 1 % | 17 % | 2 empire, 2 high kingship, 1 maritime empire, 1 great kingdom, 1 caravan empire |
| Olive Republics | rival small polities | 193M | 63 % | 24 % | 13 % | 7 city-state, 4 maritime republic, 3 maritime empire, 3 high kingship, 3 kingdom |
| Terrace Patchwork | rival small polities | 25M | 12 % | 41 % | 48 % | 1 feudal kingdom, 1 Nukhkhē hold |
| Plateau Monasteries | a form of its own | 11M | 30 % | 0 % | 70 % | 2 monastic realm |
| Ash-Soil Farmers | kingdoms grow here | 32M | 31 % | 7 % | 62 % | 1 empire, 1 feudal kingdom, 1 caravan kingdom |
| Horse Confederations | a form of its own | 49M | 35 % | 11 % | 54 % | 3 pastoral confederation, 1 city-state, 1 steppe empire, 1 Talkhē hold, 1 oasis state |
| Cattle Age-Sets | mostly stateless | 31M | 21 % | 10 % | 69 % | 1 Hittup hold, 1 Hirkhē hold |
| Bronze Kingdoms | kingdoms grow here | 451M | 60 % | 12 % | 28 % | 9 sacred kingdom, 5 oracle kingdom, 5 kingdom, 4 Gulikhē hold, 3 trading post |
| Caravan Empires | a form of its own | 180M | 55 % | 9 % | 36 % | 3 caravan empire, 3 caravan kingdom, 2 Hirkhē hold, 2 great kingdom, 2 kingdom |
| Tent-and-Oasis Peoples | a form of its own | 69M | 34 % | 4 % | 62 % | 2 high kingship, 2 oasis city, 1 steppe empire, 1 city-state, 1 pastoral confederation |
| Dryland Foragers | mostly stateless | 1M | 2 % | 2 % | 96 % | — |
| Canopy Peoples | mostly stateless | 19M | 62 % | 10 % | 28 % | 2 Alakapkhē hold |
| River-Forest Horticulturalists | mostly stateless | 67M | 14 % | 14 % | 72 % | 1 Hunkhē hold, 1 colony, 1 march, 1 corridor state, 1 oracle kingdom |
| Oracle Towns | kingdoms grow here | 284M | 57 % | 14 % | 29 % | 6 oracle kingdom, 6 kingdom, 5 trading post, 4 march, 4 sacred kingdom |
| Reed-Marsh Folk | mostly stateless | 11M | 51 % | 27 % | 22 % | 1 city-state, 1 pastoral confederation, 1 oasis state |
| Taiga Herder-Hunters | mostly stateless | 22M | 20 % | 12 % | 69 % | 1 Lamhankhē hold, 1 Dalkhē hold |
| Ice-Coast Hunters | mostly stateless | 8M | 4 % | 1 % | 95 % | — |
| Salmon Coast | a form of its own | 33M | 39 % | 21 % | 40 % | 2 house chiefdom, 1 Berkapkhē hold, 1 sea kingdom |
| Archipelago Traders | a form of its own | 60M | 58 % | 1 % | 40 % | 3 free port, 2 thalassocracy |
| Ocean Navigators | a form of its own | 6M | 24 % | 0 % | 76 % | 3 island chiefdom |
| Cold-Sea Raiders | a form of its own | 47M | 45 % | 14 % | 40 % | 6 sea chieftaincy, 2 high kingship, 1 trading post, 1 city-state, 1 sea kingdom |

Some types still have many people in states: the canopy jungle is held by Alakapkhē holds (a non-human people, whose own politics differ), and the Temple-Kingdoms' wet-rice land is mostly Gulikhē. The Clan Kingdoms, the largest type, hold most of the old empires.

## 5b. A state in every biome

After the main growth, every biome with at least 2M people and no state of its own gets one, unless most of its people belong to stateless culture types (so the marshes of the Reed-Marsh Folk stay free). Ice sheets and very small biomes are left to zones and stateless land.

| Biome | People | States mostly in it |
|---|---|---|
| Ice sheet / glacier | 3M | 0 |
| Tundra | 9M | 0 |
| Alpine meadow / páramo | 12M | 2 |
| Boreal forest (taiga) | 122M | 4 |
| Temperate conifer forest | 58M | 6 |
| Temperate broadleaf & mixed forest | 448M | 29 |
| Temperate rainforest | 73M | 5 |
| Mediterranean woodland & scrub | 377M | 26 |
| Temperate grassland / steppe | 51M | 9 |
| Cold desert | 41M | 4 |
| Hot desert | 32M | 1 |
| Xeric shrubland / thornscrub | 81M | 4 |
| Tropical savanna | 173M | 11 |
| Tropical dry forest | 413M | 27 |
| Tropical rainforest | 416M | 42 |
| Tropical montane / cloud forest | 2M | 1 |
| Flooded grassland / marsh | 11M | 0 |
| Canopy-deck jungle | 19M | 1 |
| Forest-steppe / wooded grassland | 69M | 2 |
| Subtropical humid forest | 88M | 2 |

## 6. How it works (summary)

1. **Seats:**
   - 14 great powers;
   - up to 62 mid-sized and 20 small states;
   - the culture seats of section 5 (city-states, chiefdoms, caravan states, monastic realms, thalassocracies);
   - 4 horse confederations (the strongest a great steppe empire) and 2 tent confederations;
   - holds for non-human peoples whose core holds at least 4M people;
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
| Polity 1 (maritime empire, northeast Ēkudō) | 97M | 3.1M | its rulers hold a mana well, and the well's rent pays for everything |
| Polity 2 (empire, south Ēkudō) | 72M | 3.5M | taxes are paid in attention: days at the state's festivals |
| Polity 3 (empire, north Ēkudō) | 66M | 3.0M | builds roads for its neighbours in return for their tolls |
| Polity 4 (empire, east Selidō) | 53M | 2.0M | an oracle holds a veto, unreliable and known to be |
| Polity 5 (empire, southeast Ēkudō) | 43M | 2.0M | its courts employ Oruinkhē to ask the dead for testimony |
| Polity 6 (great kingdom, west Bēsadō) | 38M | 1.4M | lies on an eclipse track; its law turns on the eclipses, when oaths and debts end |
| Polity 7 (maritime empire, northwest Ēkudō) | 38M | 1.8M | a banking republic that holds its neighbours' debts |
| Polity 8 (Gulikhē hold, south Ēkudō) | 37M | 2.0M | holds a bright spring: a fortress-temple, a pilgrim economy and centuries of wars over it |
| Polity 9 (empire, southwest Ēkudō) | 34M | 1.4M | rings the hours from bell towers in every village, and the bells carry the law |
| Polity 10 (great kingdom, west Bēsadō) | 30M | 1.6M | its craft-quarters of Nukhkhē make the finest instruments of the continent |

Zones:

| Zone | People | Small polities | Feature |
|---|---|---|---|
| Zone 1 (clan lordships, west Selidō) | 23M | about 46 | every lord in it claims the crown of the same fallen empire |
| Zone 2 (scattered Gulikhē holds, central Ēkudō) | 10M | about 32 | a buffer between great powers, each bribing its lords against the other |
| Zone 3 (clan lordships, southeast Ēkudō) | 16M | about 32 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 4 (petty kingdoms, west Selidō) | 15M | about 13 | pirate harbours that every navy hunts and none has cleared |
| Zone 5 (petty kingdoms, west Bēsadō) | 15M | about 13 | mercenary companies that hire out to the great powers on every side |
| Zone 6 (free cities, southwest Ēkudō) | 15M | about 25 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 7 (chiefdoms, northeast Ēkudō) | 13M | about 44 | its villages elect a new war-leader each spring and depose them each autumn |
| Zone 8 (temple lands, east Ēkudō) | 13M | about 26 | a single great market town that everyone shares and nobody rules |
| Zone 9 (clan lordships, south Bēsadō) | 13M | about 25 | an annual peace-fair where all its lords meet, trade and settle feuds |
| Zone 10 (clan lordships, central Selidō) | 13M | about 25 | a sacred grove at its heart where no war may be fought |
| Zone 11 (chiefdoms, northeast Ēkudō) | 13M | about 42 | its towns pay one another in hostages, not coin |
| Zone 12 (petty kingdoms, southwest Ēkudō) | 6M | about 5 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 13 (scattered Hunkhē holds, central Bēsadō) | 12M | about 41 | a common law court that every member obeys and no single ruler controls |
| Zone 14 (clan lordships, northeast Ēkudō) | 12M | about 24 | an old marriage web: every ruling family is cousin to every other |
| Zone 15 (chiefdoms, central Selidō) | 12M | about 40 | an outlaw country where the great powers send their exiles |
| Zone 16 (clan lordships, north Selidō) | 12M | about 24 | two great houses whose feud divides every town in it |
| Zone 17 (chiefdoms, southeast Bēsadō) | 11M | about 36 | refugees from every neighbouring war, who brought their own laws |
| Zone 18 (temple lands, east Bēsadō) | 11M | about 21 | a league that forms only in war and dissolves when peace returns |
| Zone 19 (scattered Hunkhē holds, central Bēsadō) | 10M | about 35 | a moving war: some part of it is always fighting, never the same part twice |
| Zone 20 (free cities, northwest Bēsadō) | 10M | about 17 | a road of shrines that pilgrims walk end to end, protected by custom |
| Zone 21 (clan lordships, south Ēkudō) | 10M | about 19 | a common temple whose priests arbitrate between its rulers |
| Zone 22 (petty kingdoms, central Ēkudō) | 9M | about 8 | its rulers are chosen by a power that favours none of them for long |
| Zone 23 (chiefdoms, southeast Ēkudō) | 9M | about 31 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 24 (temple lands, west Bēsadō) | 9M | about 17 | a mana-rich ground that no state has held for long |
| Zone 25 (free cities, northwest Ēkudō) | 8M | about 14 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 26 (temple lands, central Nuzudō) | 8M | about 16 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 27 (scattered Alakapkhē holds, southwest Ēkudō) | 8M | about 26 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 28 (temple lands, southwest Ēkudō) | 8M | about 16 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 29 (sea chieftaincies, northwest Ēkudō) | 8M | about 26 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 30 (free cities, southwest Ēkudō) | 8M | about 13 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 31 (hill lordships, southeast Ēkudō) | 2M | about 17 | every valley is its own realm, and their councils meet once a generation |
| Zone 32 (hill lordships, southeast Bēsadō) | 1M | about 15 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 33 (hill lordships, southeast Bēsadō) | 1M | about 15 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 34 (hill lordships, southeast Bēsadō) | 1M | about 11 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 35 (scattered Nukhkhē holds, west Bēsadō) | 1M | about 4 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 36 (hill lordships, southeast Bēsadō) | 1M | about 9 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 37 (hill lordships, south Bēsadō) | 1M | about 9 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 38 (hill lordships, southeast Bēsadō) | 1M | about 8 | its peoples keep a calendar of truces, and break it only on fixed days |

Fallen empires:

| Empire | Area (km²) | Cause of fall |
|---|---|---|
| Fallen empire 1 (east Bēsadō, fell ~3350 years ago) | 1.2M | a magical disaster at its capital |
| Fallen empire 2 (west Bēsadō, fell ~3150 years ago) | 2.9M | a magical disaster at its capital |
| Fallen empire 3 (northeast Ēkudō, fell ~2850 years ago) | 4.9M | over-extension and revolt of the provinces |
| Fallen empire 4 (west Selidō, fell ~2500 years ago) | 4.8M | plague and famine |
| Fallen empire 5 (north Ēkudō, fell ~2400 years ago) | 2.1M | a magical disaster at its capital |
| Fallen empire 6 (southwest Ēkudō, fell ~2200 years ago) | 1.3M | plague and famine |
| Fallen empire 7 (northwest Ēkudō, fell ~1550 years ago) | 2.3M | a long drought |
| Fallen empire 8 (west Bēsadō, fell ~900 years ago) | 2.6M | plague and famine |

## 8. Known limits

- Governments are placeholders, until the governance systems are assigned.
- Special features repeat across the 176 states: there are only 101 distinct ones. More will come with the governance work.
- Only 1,392 settlements exist yet (Phase 1 is still undone), so many colonies and zones have small towns.
- Numbers (Polity 6, Zone 3) are ordered by population and change if the stage is re-run.
- The culture types are placed by rules on landscape, not simulated: their edges are sharp, and a few land in odd spots (small patches of one type inside another).
- Ash-Soil Farmers are placed near volcanoes, but their dense states did not all survive; most of that land is stateless or in zones.
