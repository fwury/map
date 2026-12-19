# Stage 14 report: Polities (third version)

**Status:** third version, a sketch. Review focus: **whether the balance of states, zones and stateless land feels right.** Governments are placeholders: a new set of governance systems is being brainstormed in `planning/governance-brainstorm.md` and will replace the current list. Names, rulers and histories are left for the polities write-up.

History of this stage:
- The first version had 681 states covering nearly all inhabited land: realistic, but far too many to write up.
- The second had about 70 states, which left the world feeling empty.
- This version is the middle point: 146 states, 30 patchwork zones, and stateless land between them.

Code and notes:
- `pipeline/worldgen/stages/s14_polities.py`: the simulation. The tunable numbers are at the top of the file:
  - `TIERS`: the number and reach of states;
  - `N_ZONES` and `ZONE_REACH`;
  - `THIN_K`: how costly thin land is to hold;
  - `GOVERNMENTS`, `SPECIAL` (state features) and `ZONE_FEATURES`.
- `planning/polities-brainstorm.md` and `planning/governance-brainstorm.md`: the brainstorms behind it.
- `planning/polities/`: the results as data and a brief.

Chosen defaults: no hand pins yet; 8 fallen empires; the underground and canopy peoples have realms of their own on a separate layer.

Map layers, under a **Polities** heading:
- **Polities:** each state in its own colour, with patchwork zones hatched and stateless land uncoloured. Vassals, tributaries and colonies are tinted toward their overlord. The legend lists the 20 largest states.
- **Fallen empires:** the extent of 8 fallen empires, oldest underneath.
- **Realms below and above:** the cavern kingdoms, cave hold and mound colony below the surface, and the canopy realms above it.

The inspect panel shows the polity at a point, or the zone, or "stateless land". It also shows any realm below or above, and the fallen empires that once held the point.

## 1. Three kinds of land

| | People | Inhabited land | Entries to write |
|---|---|---|---|
| States | 65 % | 40 % | 146 |
| Patchwork zones | 10 % | 8 % | 30 |
| Stateless land | 25 % | 52 % | none: described by its peoples, languages and religions |

- **States** hold the farmland, river valleys and trade coasts. The median state has about 6.5M people. There are 16 great powers, 110 mid-sized states and 20 small ones (mostly city-states and refuges).
- **Patchwork zones** are populous land with no single ruler: petty kingdoms, free cities, chiefdoms, temple lands, or the scattered holds of a non-human people. Each zone records:
  - roughly how many small polities it holds (578 in all);
  - its main towns, languages, traditions and peoples;
  - the states it borders;
  - one feature for the whole zone.

  The small polities inside a zone are not mapped, so they can be invented as needed.
- **Stateless land** is bands, clans, villages and wilderness: deserts, tundra, deep forest and high mountains, and some crowded land that no capital reaches. The peoples, languages and religions layers describe it.

## 2. How it works

1. **Seats.** States grow from seats:
   - 14 great powers in the richest hinterlands;
   - up to 80 mid-sized states;
   - up to 30 small states around towns in dense land;
   - 6 herding confederations;
   - holds for non-human peoples whose core holds at least 4M people (1–4 each);
   - a refuge in the Emptied Land;
   - up to 2 domains held by powers.
2. **Growth.** All seats grow at once over the travel graph. Each region goes to the seat that reaches it most cheaply relative to its strength.
   - Thinly peopled land costs up to 5.5 times as much to hold as dense farmland.
   - Language borders double the cost, and religious borders add a third.
   - Each seat has a reach budget.
   - States under 0.8M people are dropped, or under 0.3M for small states.
3. **Colonies and vassals.** Up to 3 coastal great powers hold an overseas port. A state beside a great power at least 4 times its size often owes it something; there are 27 such ties.
4. **Zones.** Crowded land left outside the states (at least 6 people per km²) seeds candidate zones at least 800 km apart, which grow over unheld land. The 30 most populous become zones. A zone's kind comes from its land, with repeats penalised:

   | Land | Zone kind |
   |---|---|
   | coast and towns | free cities |
   | hills | hill lordships |
   | herding | herding clans |
   | power-held ground or a religious homeland | temple lands |
   | few towns | chiefdoms |
   | farmland | petty kingdoms |
   | mostly non-human | scattered holds of that people |
5. **Fallen empires.** 8 empires of at least 1.2M km², grown from old heartlands. Each has a rise and fall date, a cause of fall, a court language and today's successors.
6. **Attributes.** Each state gets a structure, a placeholder government, central cities, a capital kind, its languages, state religion and policy, peoples, goods, a founding age, relations, and **a special feature**, repeated as rarely as possible (93 distinct features among 146 states; more will come with the governance work).
7. **Realms below and above:** each underground or canopy people's core is split into realms of about 2.5M people.

## 3. Results

Largest states (governments are placeholders):

| State | People | Area (km²) | Government | Special feature |
|---|---|---|---|---|
| Polity 1 (empire, northeast Ēkudō) | 96M | 3.3M | rule by lot with a magocratic council | its rulers hold a mana well, and the well's rent pays for everything |
| Polity 2 (empire, north Ēkudō) | 77M | 4.7M | hereditary monarchy with a merchants' chamber | guest-right so strict that enemies may visit in safety |
| Polity 3 (empire, south Ēkudō) | 69M | 4.0M | hereditary monarchy | a plague once emptied it, and its laws of quarantine are famous |
| Polity 4 (empire, east Selidō) | 62M | 2.6M | council of elders | has no written law, and a famous memory of judgements |
| Polity 5 (empire, southeast Ēkudō) | 53M | 2.8M | rotating crown | its rulers must belong to a different faith from the majority, by law |
| Polity 6 (great kingdom, west Bēsadō) | 51M | 2.0M | rotating crown with a merchants' chamber | lies on an eclipse track; its law turns on the eclipses, when oaths and debts end |
| Polity 7 (empire, northwest Ēkudō) | 50M | 2.7M | council of elders | Lamhankhē advisers have served every dynasty for two thousand years |
| Polity 8 (empire, southeast Ēkudō) | 37M | 1.8M | temple state with a council of the dead | the relay stations of Hittup couriers are the backbone of its rule |
| Polity 9 (Gulikhē hold, south Ēkudō) | 37M | 2.0M | council of elders with an oracle's veto | holds a bright spring: a fortress-temple, a pilgrim economy and centuries of wars over it |
| Polity 10 (great kingdom, northeast Ēkudō) | 37M | 1.7M | military state | settles disputes between its towns by annual games |

Structures: 69 kingdom, 16 principality, 14 feudal kingdom, 9 empire, 6 great kingdom, 4 Berkapkhē hold, 4 Gulikhē hold, 3 Hirkhē hold, 3 Nahkhē hold, 2 Alakapkhē hold, 2 Hunkhē hold, 2 Nukhkhē hold, 2 chiefdom, 2 pastoral confederation, 1 Dalkhē hold, 1 Hittup hold, 1 Lamhankhē hold, 1 Mulpik hold, 1 Talkhē hold, 1 colonial province, 1 colony, 1 corridor state.

Zones:

| Zone | People | Small polities | Feature |
|---|---|---|---|
| Zone 1 (petty kingdoms, west Bēsadō) | 14M | about 11 | a buffer between great powers, each bribing its lords against the other |
| Zone 2 (temple lands, west Bēsadō) | 13M | about 27 | pirate harbours that every navy hunts and none has cleared |
| Zone 3 (chiefdoms, central Selidō) | 12M | about 41 | every lord in it claims the crown of the same fallen empire |
| Zone 4 (chiefdoms, southeast Ēkudō) | 12M | about 39 | its villages elect a new war-leader each spring and depose them each autumn |
| Zone 5 (petty kingdoms, east Ēkudō) | 12M | about 10 | a borderland of forts abandoned by an empire, now held by their garrisons' heirs |
| Zone 6 (petty kingdoms, west Selidō) | 11M | about 9 | a single great market town that everyone shares and nobody rules |
| Zone 7 (scattered Hunkhē holds, central Bēsadō) | 10M | about 33 | mercenary companies that hire out to the great powers on every side |
| Zone 8 (free cities, central Ēkudō) | 10M | about 16 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 9 (free cities, northwest Ēkudō) | 9M | about 16 | a moving war: some part of it is always fighting, never the same part twice |
| Zone 10 (chiefdoms, southeast Bēsadō) | 9M | about 30 | an outlaw country where the great powers send their exiles |
| Zone 11 (temple lands, west Ēkudō) | 9M | about 17 | a common temple whose priests arbitrate between its rulers |
| Zone 12 (scattered Hunkhē holds, central Bēsadō) | 9M | about 29 | an old marriage web: every ruling family is cousin to every other |
| Zone 13 (chiefdoms, large-island) | 8M | about 27 | a mana-rich ground that no state has held for long |
| Zone 14 (petty kingdoms, west Selidō) | 8M | about 7 | refugees from every neighbouring war, who brought their own laws |
| Zone 15 (chiefdoms, southeast Ēkudō) | 8M | about 26 | its towns pay one another in hostages, not coin |
| Zone 16 (scattered Gulikhē holds, south Ēkudō) | 8M | about 26 | a sacred grove at its heart where no war may be fought |
| Zone 17 (scattered Alakapkhē holds, southwest Ēkudō) | 8M | about 26 | its peoples keep a calendar of truces, and break it only on fixed days |
| Zone 18 (chiefdoms, southeast Ēkudō) | 7M | about 25 | a league that forms only in war and dissolves when peace returns |
| Zone 19 (chiefdoms, southwest Ēkudō) | 7M | about 24 | two great houses whose feud divides every town in it |
| Zone 20 (petty kingdoms, southeast Bēsadō) | 7M | about 6 | its rulers are chosen by a power that favours none of them for long |
| Zone 21 (hill lordships, southeast Ēkudō) | 7M | about 17 | a common law court that every member obeys and no single ruler controls |
| Zone 22 (free cities, west Bēsadō) | 7M | about 11 | an annual peace-fair where all its lords meet, trade and settle feuds |
| Zone 23 (chiefdoms, north Ēkudō) | 7M | about 22 | a road of shrines that pilgrims walk end to end, protected by custom |
| Zone 24 (chiefdoms, southeast Bēsadō) | 7M | about 22 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 25 (scattered Gulikhē holds, south Ēkudō) | 6M | about 21 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 26 (petty kingdoms, east Bēsadō) | 6M | about 5 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 27 (petty kingdoms, central Nuzudō) | 6M | about 5 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 28 (petty kingdoms, southwest Ēkudō) | 6M | about 5 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 29 (petty kingdoms, southeast Bēsadō) | 6M | about 5 | a shared trade tongue, spoken by everyone and native to no one |
| Zone 30 (chiefdoms, northeast Ēkudō) | 6M | about 20 | a shared trade tongue, spoken by everyone and native to no one |

Fallen empires:

| Empire | Area (km²) | Cause of fall |
|---|---|---|
| Fallen empire 1 (west Selidō, fell ~3450 years ago) | 4.8M | civil war over the succession |
| Fallen empire 2 (south Ēkudō, fell ~3150 years ago) | 7.9M | a long drought |
| Fallen empire 3 (northwest Ēkudō, fell ~3100 years ago) | 2.5M | its state power grew too strong and turned on it |
| Fallen empire 4 (northeast Ēkudō, fell ~2300 years ago) | 4.6M | the trade routes moved away |
| Fallen empire 5 (northwest Ēkudō, fell ~1900 years ago) | 2.3M | over-extension and revolt of the provinces |
| Fallen empire 6 (west Bēsadō, fell ~2400 years ago) | 3.6M | over-extension and revolt of the provinces |
| Fallen empire 7 (southeast Ēkudō, fell ~1300 years ago) | 2.0M | its state power grew too strong and turned on it |
| Fallen empire 8 (north Ēkudō, fell ~300 years ago) | 4.1M | a magical disaster at its capital |

## 4. Known limits

- Governments are placeholders, mostly Earth's forms. The next step is to assign systems from `planning/governance-brainstorm.md` to each state by its land, peoples, powers and faiths.
- Only 1,392 settlements exist yet (Phase 1 is still undone), so some zones' main towns are small.
- Most great powers and fallen empires are in Ēkudō, which has the most people.
- Numbers (Polity 6, Zone 3) are ordered by population and change if the stage is re-run.
