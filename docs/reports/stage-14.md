# Stage 14 report: Polities (second version)

**Status:** second version, a sketch. Review focus: **whether the number and size of states is right, and whether the zones and stateless land feel right.** Names, rulers and histories are left for the polities write-up.

The first version had 681 states covering nearly all inhabited land: realistic, but far too many to write up. This version keeps about 70 states that each earn an article, groups the busy land between them into 22 patchwork zones (one article each), and leaves most land outside any state.

Code and notes:
- `pipeline/worldgen/stages/s14_polities.py`: the simulation. The tunable numbers are at the top of the file: `TIERS` (number and reach of states), `N_ZONES`, `ZONE_REACH`, `THIN_K` (how costly thin land is to hold), `GOVERNMENTS`, `SPECIAL` (state features) and `ZONE_FEATURES`.
- `planning/polities-brainstorm.md`: the brainstorm behind it.
- `planning/polities/`: the results as data and a brief.

Chosen defaults: no hand pins yet; 8 fallen empires; the underground and canopy peoples have realms of their own on a separate layer.

Map layers, under a **Polities** heading:
- **Polities:** each state in its own colour. Patchwork zones are hatched. Uncoloured land is stateless. The legend lists the 20 largest states.
- **Fallen empires:** the extent of 8 fallen empires, oldest underneath.
- **Realms below and above:** the cavern kingdoms, cave holds and mound colony below the surface, and the canopy realms above it.

The inspect panel shows the polity at a point, or the zone, or "stateless land"; any realm below or above; and the fallen empires that once held it.

## 1. Three kinds of land

| | People | Inhabited land | Entries to write |
|---|---|---|---|
| States | 46 % | 23 % | 70 |
| Patchwork zones | 13 % | 10 % | 22 |
| Stateless land | 41 % | 67 % | none: described by its peoples, languages and religions |

- **States** hold the dense farmland, the river valleys and the trade coasts. Most are kingdoms or empires of a few million to tens of millions of people (median about 9M).
- **Patchwork zones** are populous land with no single ruler: petty kingdoms, free cities, chiefdoms, temple lands, or the scattered holds of a non-human people. Each zone lists roughly how many small polities it holds (731 in all), its main towns, languages, traditions and peoples, the states it borders, and one feature for the whole zone. Individual small polities inside a zone are not mapped: invent them as you need them.
- **Stateless land** is bands, clans, villages and wilderness. It holds many people, but no one rules it from a capital. The peoples, languages and religions layers already describe it.

## 2. How it works

1. **Seats.** 12 great powers in the richest hinterlands, up to 36 mid-sized states, 4 herding confederations, holds for non-human peoples whose core holds at least 6M people (1–3 each), a refuge in the Emptied Land and up to 2 domains held by powers.
2. **Growth.** All seats grow at once over the travel graph, each region going to the seat that reaches it most cheaply relative to its strength. Thinly peopled land is up to 7 times as costly to hold as dense farmland, so states fill the cores and stop at the edges. Language borders double the cost and religious borders add a third. Each seat has a reach budget. States under 1M people are dropped.
3. **Colonies.** Up to 3 coastal great powers hold an overseas port, as a city or a province.
4. **Zones.** Populous land left outside the states (at least 6 people per km²) seeds up to 66 candidate zones, at least 900 km apart, which grow over unheld land. The 22 most populous become zones. A zone's kind comes from its land: coast and towns make free cities, hills make hill lordships, herding makes clans, power-held ground or a religious homeland makes temple lands, few towns make chiefdoms, and farmland makes petty kingdoms. Repeats are penalised, and mostly non-human land becomes the scattered holds of that people.
5. **Fallen empires.** 8 empires of at least 1.2M km², grown from old heartlands. Each has a rise and fall date, a cause of fall, a court language and today's successors.
6. **Attributes.** Each state gets a structure, a government (chief-style governments only for chiefdoms; add-ons that repeat the base form are skipped), central cities, a capital kind, state and majority language, state religion and policy, peoples, goods, a founding age, relations, and **a special feature that no other state shares** (from 127).
7. **Realms below and above** are unchanged: each underground or canopy people's core is split into realms of about 2.5M people.

## 3. Results

Largest states:

| State | People | Area (km²) | Government | Special feature |
|---|---|---|---|---|
| Polity 1 (empire, northeast Ēkudō) | 107M | 3.6M | hereditary monarchy with a priestly senate | its rulers hold a mana well, and the well's rent pays for everything |
| Polity 2 (empire, south Ēkudō) | 77M | 3.9M | military state | forgives all debts every fiftieth year |
| Polity 3 (empire, north Ēkudō) | 69M | 3.5M | oligarchy of great houses | a citizen's rank and history are tattooed, and the tattoo is the record |
| Polity 4 (empire, east Selidō) | 54M | 2.1M | theocracy | its capital is built among the bones of a giant beast |
| Polity 5 (great kingdom, west Bēsadō) | 47M | 1.7M | elective monarchy | lies on an eclipse track; its law turns on the eclipses, when oaths and debts end |
| Polity 6 (empire, southeast Ēkudō) | 46M | 2.2M | hereditary monarchy | its courts employ Oruinkhē to ask the dead for testimony |
| Polity 7 (great kingdom, northwest Ēkudō) | 44M | 2.1M | communal federation with an oracle's veto | Lamhankhē advisers have served every dynasty for two thousand years |
| Polity 8 (Berkapkhē hold, northwest Ēkudō) | 44M | 1.4M | magocracy | keeps the heirs of six neighbours as honoured hostages at its court |
| Polity 9 (empire, southwest Ēkudō) | 37M | 1.4M | rule by a power | invented its own paper and keeps the method secret |
| Polity 10 (empire, southeast Ēkudō) | 32M | 1.4M | theocracy | the relay stations of Hittup couriers are the backbone of its rule |

Structures: 30 kingdom, 9 empire, 5 feudal kingdom, 4 great kingdom, 3 Berkapkhē hold, 3 Gulikhē hold, 2 Hirkhē hold, 2 Nahkhē hold, 2 Nukhkhē hold, 2 colony, 1 Alakapkhē hold, 1 Hittup hold, 1 Hunkhē hold, 1 Lamhankhē hold, 1 Mulpik hold, 1 Talkhē hold, 1 colonial province, 1 pastoral confederation.

Zones:

| Zone | People | Small polities | Feature |
|---|---|---|---|
| Zone 1 (petty kingdoms, southwest Ēkudō) | 20M | about 17 | mercenary companies that hire out to the great powers on every side |
| Zone 2 (scattered Hunkhē holds, central Bēsadō) | 19M | about 65 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 3 (petty kingdoms, southwest Ēkudō) | 19M | about 16 | pirate harbours that every navy hunts and none has cleared |
| Zone 4 (petty kingdoms, central Nuzudō) | 18M | about 15 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 5 (scattered Alakapkhē holds, south Ēkudō) | 18M | about 60 | a single great market town that everyone shares and nobody rules |
| Zone 6 (petty kingdoms, west Bēsadō) | 18M | about 15 | a buffer between great powers, each bribing its lords against the other |
| Zone 7 (temple lands, east Bēsadō) | 17M | about 35 | a moving war: some part of it is always fighting, never the same part twice |
| Zone 8 (chiefdoms, southeast Ēkudō) | 17M | about 56 | a sacred grove at its heart where no war may be fought |
| Zone 9 (petty kingdoms, southeast Bēsadō) | 15M | about 13 | two great houses whose feud divides every town in it |
| Zone 10 (chiefdoms, central Selidō) | 14M | about 48 | every lord in it claims the crown of the same fallen empire |
| Zone 11 (temple lands, northeast Ēkudō) | 14M | about 29 | a common temple whose priests arbitrate between its rulers |
| Zone 12 (chiefdoms, central Bēsadō) | 14M | about 48 | its villages elect a new war-leader each spring and depose them each autumn |
| Zone 13 (scattered Hunkhē holds, east Bēsadō) | 14M | about 46 | its towns pay one another in hostages, not coin |
| Zone 14 (petty kingdoms, southwest Bēsadō) | 13M | about 11 | a mana-rich ground that no state has held for long |
| Zone 15 (scattered Gulikhē holds, central Ēkudō) | 13M | about 43 | its rulers are chosen by a power that favours none of them for long |
| Zone 16 (chiefdoms, north Ēkudō) | 13M | about 43 | a common law court that every member obeys and no single ruler controls |
| Zone 17 (petty kingdoms, west Bēsadō) | 13M | about 10 | refugees from every neighbouring war, who brought their own laws |
| Zone 18 (chiefdoms, southwest Ēkudō) | 12M | about 41 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 19 (scattered Gulikhē holds, south Ēkudō) | 12M | about 40 | a league that forms only in war and dissolves when peace returns |
| Zone 20 (free cities, west Selidō) | 12M | about 20 | an old marriage web: every ruling family is cousin to every other |
| Zone 21 (chiefdoms, central Selidō) | 12M | about 40 | an outlaw country where the great powers send their exiles |
| Zone 22 (free cities, south Ēkudō) | 12M | about 20 | an annual peace-fair where all its lords meet, trade and settle feuds |

Fallen empires:

| Empire | Area (km²) | Cause of fall |
|---|---|---|
| Fallen empire 1 (northeast Ēkudō, fell ~3550 years ago) | 8.6M | a Godfall in its heartland |
| Fallen empire 2 (southeast Ēkudō, fell ~2600 years ago) | 2.5M | a magical disaster at its capital |
| Fallen empire 3 (west Bēsadō, fell ~1350 years ago) | 1.7M | civil war over the succession |
| Fallen empire 4 (southwest Ēkudō, fell ~750 years ago) | 1.3M | plague and famine |
| Fallen empire 5 (central Selidō, fell ~500 years ago) | 2.8M | its state power starved when the cult was abandoned |
| Fallen empire 6 (north Ēkudō, fell ~750 years ago) | 3.6M | a Godfall in its heartland |
| Fallen empire 7 (west Selidō, fell ~600 years ago) | 3.8M | a long drought |
| Fallen empire 8 (south Ēkudō, fell ~300 years ago) | 3.4M | its state power starved when the cult was abandoned |

## 4. Known limits

- The governments are still mostly Earth's forms; a list of new forms is the next step.
- Only 1,392 settlements exist yet (Phase 1 is still undone), so some zones' main towns are small.
- With the states far apart, there are almost no vassals or tributaries now (1). Relations between states will come with the write-up.
- 6 of the 8 fallen empires and most great powers are in Ēkudō, which has the most people.
- Numbers (Polity 6, Zone 3) are ordered by population and change if the stage is re-run.
