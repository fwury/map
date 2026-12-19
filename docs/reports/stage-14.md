# Stage 14 report: Polities (first map)

**Status:** first version, a sketch. Review focus: **whether the states have believable sizes, places and kinds, and whether the special features read well.** Names, rulers and histories are left for the polities write-up.

Code and notes:
- `pipeline/worldgen/stages/s14_polities.py`: the simulation. The government weights are in `GOVERNMENTS` and the special features in `SPECIAL` at the top of the file; edit, add or remove entries there.
- `planning/polities-brainstorm.md`: the brainstorm behind it.
- `planning/polities/`: the results as data (`polities.json`, `empires.json`, `realms.json`, `stats.json`).

Chosen defaults: no hand pins yet; 8 fallen empires; the underground and canopy peoples have realms of their own, on a separate layer; most states are about the size of Earth's pre-modern states.

New map layers, under a **Polities** heading:
- **Polities:** every state, each in its own colour. Vassals, tributaries and colonies are tinted toward their overlord's colour. Unclaimed land is left clear. The legend lists the great powers.
- **Fallen empires:** the extent of 8 empires that fell between 500 and 1,900 years ago, oldest underneath.
- **Realms below and above:** the cavern kingdoms, cave holds and mound colonies below the surface, and the canopy realms above it.

The inspect panel shows the polity at a point (structure, government, overlord), any realm below or above, and the fallen empires that once held it.

## 1. How it works

1. **Seats.** Polities grow from seats:
   - 13 great seats in the richest hinterlands, each with a city;
   - 7 herding confederations on the steppes;
   - holds for non-human peoples whose core holds at least 2.5M people;
   - a refuge in the Emptied Land and up to 3 domains held by powers;
   - mid and small seats, kept away from great capitals.
2. **Growth.** All seats grow at once over the travel graph; each region goes to the seat that reaches it most cheaply relative to its strength.
   - Thin country costs more to hold than dense farmland.
   - Language borders double the cost, religious borders add a third.
   - Confederations grow fast on grass and slowly elsewhere; holds grow fast in their people's country and hardly at all outside it; human states slow down where most people are not human.
   - Each seat has a reach budget, so a state stops at its frontier instead of filling the continent.
3. **Gaps.** A second round seeds up to 260 more small states and holds in land still unheld. Polities under 40,000 people are dropped; their land stays unclaimed (tribes, bands and wilderness).
4. **Ties between states.**
   - Up to 6 colonies, from coastal great powers to overseas ports: a city or a province.
   - Up to 8 leagues of 3–6 neighbouring coastal city-states.
   - Vassals and tributaries: a small state beside a power at least 4 times its size often owes it something, more often the longer their shared border.
5. **Fallen empires.** 8 empires are grown from old heartlands with a thinner cost than today's states. Each gets a rise and fall date, a cause of fall, a court language and today's successors. 204 states claim one as an ancestor.
6. **Attributes.** Each polity gets:
   - a structure from its size, people and place: empire, great kingdom, feudal kingdom, kingdom, principality, chiefdom, city-state, league, hold, colony, refuge, domain and others;
   - a government drawn from 29 base forms (more with the hold and realm forms), weighted by structure, with a second element mixed in a quarter of the time;
   - central cities: one for small polities, up to 8 for large ones, at least 500 km apart. The capital is the seat's city unless a much larger city grew elsewhere, which then becomes the capital;
   - a capital kind: capital, twin capitals, moving court, seasonal seat or member cities;
   - state and majority language, state religion and religion policy, its peoples and goods;
   - **a special feature**, chosen from about 120 that fit the place (magical sites, peoples, economy, institutions, history, oddities), with repeats penalised;
   - neighbours, vassals and a rival.
7. **Vertical realms.** Each underground or canopy people's core is split into realms of about 2.5M people. They overlap the surface states; each realm lists the states above or below it.

## 2. Results

| Measure | Value |
|---|---|
| Polities | 681 (15 great, 277 mid, 389 small) |
| People held by a polity | 86.7 % |
| Inhabited land held | 65 % |
| Median polity | 1.1M people (10th–90th percentile: 0.19M–7.0M) |
| Vassals and tributaries | 89 |
| Leagues, colonies | 8, 6 |
| Fallen empires | 8 |
| Realms below or above | 10 |

Largest polities:

| Polity | People | Area (km²) | Government | Special feature |
|---|---|---|---|---|
| Polity 1 (empire, north Ēkudō) | 61M | 6.5M | hereditary monarchy | rides war-beasts no neighbour has tamed |
| Polity 2 (empire, central Selidō) | 55M | 3.8M | council of elders | timber from the forest that never decays |
| Polity 3 (empire, west Bēsadō) | 51M | 2.5M | theocracy | Nukhkhē craft-quarters |
| Polity 4 (great kingdom, northeast Ēkudō) | 50M | 1.8M | temple state | famous quarantine laws |
| Polity 5 (empire, northwest Ēkudō) | 49M | 3.6M | elective monarchy | Lamhankhē advisers to every dynasty |
| Polity 6 (empire, south Ēkudō) | 44M | 4.6M | pact of founding houses | bell towers that carry the law |
| Polity 7 (empire, southeast Ēkudō) | 40M | 2.8M | chief and council | Hittup courier relays |
| Polity 8 (Hunkhē hold, central Bēsadō) | 40M | 3.9M | aristocracy with an oracle's veto | Nukhkhē craft-quarters |

Structures: 188 kingdoms, 129 principalities, 86 chiefdoms, 68 paramount chiefdoms, 41 feudal kingdoms, 33 city-states, 10 empires, 3 great kingdoms, 8 pastoral confederations, 8 leagues, 4 colonies, 1 refuge, 1 domain of a power, and 99 holds of 14 non-human peoples (most of them Nahkhē, Nukhkhē, Hirkhē and Gulikhē).

Capitals: 442 capitals, 220 chiefs' towns, 8 rotating member cities, 5 seasonal seats, 3 twin capitals, 3 moving courts. In 127 polities the court speaks a different language family from most of its people.

Fallen empires (largest first): central Selidō (11M km², fell ~1,900 years ago in a long drought), north Ēkudō (11M km², ~1,500 years ago), southwest Ēkudō (8.9M km², ~1,800 years ago in a Godfall), northeast Ēkudō, west Bēsadō, northwest Ēkudō, east Selidō and a second southwest Ēkudō empire.

Realms: 6 Hanëinkhē cavern kingdoms under west Bēsadō, 2 Yappakhkhē canopy realms, 1 Gawipakh cave hold and 1 Dōhak mound colony.

## 3. Known limits

- Only 1,392 settlements exist yet (Phase 1 is still undone), so some large polities have only a town for a capital, and smaller polities often have none (they get a chief's town).
- The great powers are mostly in Ēkudō, which has the most people.
- Polity numbers are ordered by population and will change if the stage is re-run with other settings.
- No pins: any state can be moved, merged or split by adding pins later.
