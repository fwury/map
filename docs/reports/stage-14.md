# Stage 14 report: Polities (fourth version)

**Status:** fourth version, close to final for the map. Review focus: **whether the states, colonial empires and zones feel right before governance systems are assigned.** Governments are placeholders: they will be replaced by systems from `planning/governance-brainstorm.md`, fitted to each state. Names, rulers and histories come with the write-up.

History of this stage:
- The first version had 681 states covering nearly all inhabited land.
- The second had about 70, which left the world empty.
- The third found a middle point.
- This version adds three colonial empires, a state for every populated biome, and structures that follow each state's situation instead of a generic "kingdom".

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

The inspect panel shows the polity, zone or "stateless land" at a point, any realm below or above, and the fallen empires that once held it.

## 1. Three kinds of land

| | People | Inhabited land | Entries to write |
|---|---|---|---|
| States | 66 % | 41 % | 168 |
| Patchwork zones | 10 % | 9 % | 30 |
| Stateless land | 24 % | 50 % | none: described by its peoples, languages and religions |

## 2. Size

The states range from 57 thousand to 96 million people. The median is 5.1M.

| People | States |
|---|---|
| under 0.5M | 16 |
| 0.5–1M | 10 |
| 1–3M | 32 |
| 3–10M | 60 |
| 10–30M | 38 |
| over 30M | 12 |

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
| principality, elective kingdom, kingdom | the rest |
| city-state | a small state that is mostly one city |
| hold | a state of a non-human people |
| pastoral confederation | herding country |
| trading post, colony, colonial province | the colonies of the maritime empires |
| refuge, domain of a power | the Emptied Land, and ground held by a power |

Counts: 33 kingdom, 15 principality, 8 dual kingdom, 8 elective kingdom, 8 federation of peoples, 8 temple realm, 8 trading post, 7 empire, 7 feudal kingdom, 6 colony, 5 city-state, 5 great kingdom, 5 march, 4 Berkapkhē hold, 4 Gulikhē hold, 4 colonial province, 4 pastoral confederation, 4 sea kingdom, 3 Hirkhē hold, 3 Nahkhē hold, 3 maritime empire, 2 Alakapkhē hold, 2 Hunkhē hold, 2 Nukhkhē hold, 2 paramount chiefdom, 1 Dalkhē hold, 1 Hittup hold, 1 Lamhankhē hold, 1 Mulpik hold, 1 Talkhē hold, 1 corridor state, 1 marsh realm, 1 rump empire.

## 4. Colonial empires

Three coastal great powers are maritime empires, at most two per landmass. Each holds 4–7 colonies on far coasts, at least 2,000 km from home:
- **trading posts:** a port and its hinterland of a few days' travel;
- **colonies:** a port and its surrounding country;
- **colonial provinces:** larger territories.

Each also has 1–2 overseas protectorates: small coastal states that keep their own rulers. Colonies are placed only in land no state holds.

| Empire | People | Colonies | Protectorates |
|---|---|---|---|
| Polity 3 (maritime empire, south Ēkudō) | 69M | 3 colonies, 1 colonial province, 2 trading posts | Polity 103 (federation of peoples, west Selidō) |
| Polity 7 (maritime empire, northwest Ēkudō) | 50M | 3 colonial provinces, 2 colonies, 2 trading posts | Polity 65 (federation of peoples, west Bēsadō) |
| Polity 21 (maritime empire, west Selidō) | 19M | 1 colony, 4 trading posts | Polity 123 (federation of peoples, northwest Ēkudō), Polity 144 (city-state, northeast Ēkudō) |

There are also 19 vassals and tributaries on land.

## 5. A state in every biome

After the main growth, every biome with at least 2M people that has no state of its own (one whose land is mostly in that biome) gets one. Its seat is in the most populous unheld part of that biome, and it grows cheaply within the biome and expensively outside it. This added states for the biomes that had none, such as hot desert, tundra, alpine meadow, marsh and cloud forest. Ice sheets are excluded. The magical biomes and other very small ones (under 2M people) are left to zones and stateless land.

| Biome | People | States mostly in it |
|---|---|---|
| Ice sheet / glacier | 3M | 0 |
| Tundra | 9M | 1 |
| Alpine meadow / páramo | 12M | 1 |
| Boreal forest (taiga) | 122M | 6 |
| Temperate conifer forest | 58M | 6 |
| Temperate broadleaf & mixed forest | 448M | 27 |
| Temperate rainforest | 73M | 4 |
| Mediterranean woodland & scrub | 377M | 22 |
| Temperate grassland / steppe | 51M | 3 |
| Cold desert | 41M | 3 |
| Hot desert | 32M | 1 |
| Xeric shrubland / thornscrub | 81M | 3 |
| Tropical savanna | 173M | 8 |
| Tropical dry forest | 413M | 35 |
| Tropical rainforest | 416M | 39 |
| Tropical montane / cloud forest | 2M | 1 |
| Flooded grassland / marsh | 11M | 2 |
| Canopy-deck jungle | 19M | 1 |
| Forest-steppe / wooded grassland | 69M | 2 |
| Subtropical humid forest | 88M | 3 |

## 6. How it works (summary)

1. **Seats:**
   - 14 great powers;
   - up to 80 mid-sized and 30 small states;
   - 6 herding confederations;
   - holds for non-human peoples whose core holds at least 4M people;
   - a refuge in the Emptied Land;
   - up to 2 domains held by powers.
2. **Growth:** competitive flooding over the travel graph.
   - Thinly peopled land costs up to 5.5 times as much to hold as dense farmland.
   - Language borders double the cost, and religious borders add a third.
   - Each seat has a reach budget.
3. **Biome round:** as in section 5.
4. **Drop:** states under 0.8M people are dropped. The thresholds are lower for small states and confederations (0.3M), biome states (0.1M), and the refuge and domains.
5. **Colonies and protectorates:** as in section 4. **Vassals and tributaries:** a state beside a great power at least four times its size often owes it something.
6. **Zones:** the populous land left outside states, grouped into the 30 most populous patchworks.
7. **Attributes:** each state gets:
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
| Polity 1 (empire, northeast Ēkudō) | 96M | 3.3M | its rulers hold a mana well, and the well's rent pays for everything |
| Polity 2 (empire, north Ēkudō) | 77M | 4.7M | a plague once emptied it, and its laws of quarantine are famous |
| Polity 3 (maritime empire, south Ēkudō) | 69M | 4.0M | every citizen must learn a craft, its rulers included |
| Polity 4 (empire, east Selidō) | 62M | 2.6M | its rulers must belong to a different faith from the majority, by law |
| Polity 5 (empire, southeast Ēkudō) | 53M | 2.8M | settles disputes between its towns by annual games |
| Polity 6 (great kingdom, west Bēsadō) | 51M | 2.0M | lies on an eclipse track; its law turns on the eclipses, when oaths and debts end |
| Polity 7 (maritime empire, northwest Ēkudō) | 50M | 2.7M | Lamhankhē advisers have served every dynasty for two thousand years |
| Polity 8 (empire, southeast Ēkudō) | 37M | 1.8M | the relay stations of Hittup couriers are the backbone of its rule |
| Polity 9 (Gulikhē hold, south Ēkudō) | 37M | 2.0M | holds a bright spring: a fortress-temple, a pilgrim economy and centuries of wars over it |
| Polity 10 (great kingdom, northeast Ēkudō) | 37M | 1.7M | its rulers are chosen among the young and retire at thirty |

Zones:

| Zone | People | Small polities | Feature |
|---|---|---|---|
| Zone 1 (petty kingdoms, west Selidō) | 16M | about 13 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 2 (petty kingdoms, west Bēsadō) | 15M | about 12 | a single great market town that everyone shares and nobody rules |
| Zone 3 (chiefdoms, central Selidō) | 14M | about 46 | mercenary companies that hire out to the great powers on every side |
| Zone 4 (temple lands, west Bēsadō) | 13M | about 25 | a buffer between great powers, each bribing its lords against the other |
| Zone 5 (chiefdoms, southeast Ēkudō) | 11M | about 37 | its villages elect a new war-leader each spring and depose them each autumn |
| Zone 6 (scattered Gulikhē holds, central Ēkudō) | 10M | about 34 | a road of shrines that pilgrims walk end to end, protected by custom |
| Zone 7 (scattered Hunkhē holds, central Bēsadō) | 10M | about 33 | refugees from every neighbouring war, who brought their own laws |
| Zone 8 (temple lands, northeast Ēkudō) | 10M | about 20 | pirate harbours that every navy hunts and none has cleared |
| Zone 9 (chiefdoms, southeast Ēkudō) | 9M | about 31 | an annual peace-fair where all its lords meet, trade and settle feuds |
| Zone 10 (free cities, northwest Ēkudō) | 9M | about 15 | a league that forms only in war and dissolves when peace returns |
| Zone 11 (petty kingdoms, east Ēkudō) | 9M | about 7 | its rulers are chosen by a power that favours none of them for long |
| Zone 12 (scattered Hunkhē holds, central Bēsadō) | 8M | about 27 | a common temple whose priests arbitrate between its rulers |
| Zone 13 (petty kingdoms, west Ēkudō) | 8M | about 7 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 14 (chiefdoms, southeast Bēsadō) | 8M | about 27 | two great houses whose feud divides every town in it |
| Zone 15 (chiefdoms, southeast Bēsadō) | 8M | about 26 | a moving war: some part of it is always fighting, never the same part twice |
| Zone 16 (scattered Nukhkhē holds, south Bēsadō) | 8M | about 26 | an old marriage web: every ruling family is cousin to every other |
| Zone 17 (petty kingdoms, west Selidō) | 8M | about 6 | every lord in it claims the crown of the same fallen empire |
| Zone 18 (chiefdoms, southeast Ēkudō) | 7M | about 24 | an outlaw country where the great powers send their exiles |
| Zone 19 (chiefdoms, north Bēsadō) | 7M | about 23 | a common law court that every member obeys and no single ruler controls |
| Zone 20 (petty kingdoms, central Nuzudō) | 7M | about 6 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 21 (petty kingdoms, large-island) | 7M | about 6 | a mana-rich ground that no state has held for long |
| Zone 22 (chiefdoms, north Ēkudō) | 6M | about 21 | a sacred grove at its heart where no war may be fought |
| Zone 23 (scattered Gulikhē holds, south Ēkudō) | 6M | about 21 | its towns pay one another in hostages, not coin |
| Zone 24 (chiefdoms, southwest Ēkudō) | 6M | about 21 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 25 (chiefdoms, southeast Bēsadō) | 6M | about 20 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 26 (petty kingdoms, east Bēsadō) | 6M | about 5 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 27 (petty kingdoms, southwest Ēkudō) | 6M | about 5 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 28 (free cities, southeast Bēsadō) | 6M | about 10 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 29 (chiefdoms, west Bēsadō) | 6M | about 19 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 30 (herding clans, southeast Ēkudō) | 6M | about 19 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |

Fallen empires:

| Empire | Area (km²) | Cause of fall |
|---|---|---|
| Fallen empire 1 (northwest Ēkudō, fell ~3500 years ago) | 2.5M | civil war over the succession |
| Fallen empire 2 (northeast Ēkudō, fell ~3000 years ago) | 6.7M | over-extension and revolt of the provinces |
| Fallen empire 3 (southeast Ēkudō, fell ~2850 years ago) | 2.7M | a magical disaster at its capital |
| Fallen empire 4 (southwest Ēkudō, fell ~1950 years ago) | 1.6M | its state power grew too strong and turned on it |
| Fallen empire 5 (west Bēsadō, fell ~1800 years ago) | 2.3M | its state power grew too strong and turned on it |
| Fallen empire 6 (west Selidō, fell ~1750 years ago) | 2.8M | civil war over the succession |
| Fallen empire 7 (north Ēkudō, fell ~500 years ago) | 5.9M | the trade routes moved away |
| Fallen empire 8 (south Ēkudō, fell ~300 years ago) | 3.7M | a long drought |

## 8. Known limits

- Governments are placeholders, until the governance systems are assigned.
- Special features repeat across the 168 states: there are only 99 distinct ones. More will come with the governance work.
- Only 1,392 settlements exist yet (Phase 1 is still undone), so many colonies and zones have small towns.
- Numbers (Polity 6, Zone 3) are ordered by population and change if the stage is re-run.
