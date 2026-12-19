# Stage 13 report: Religions (first distribution)

**Status:** first version, a sketch. Review focus: **whether the great traditions sit in believable places and at believable sizes, and whether the mix of local tradition types feels right.** Doctrines, names and histories are left for the religions write-up.

Code and notes:
- `pipeline/worldgen/stages/s13_religions.py`: the simulation. The great traditions are listed in `GREAT` at the top of the file; edit, add or remove entries there.
- `planning/religions-brainstorm.md`: the brainstorm behind it.
- `planning/religions/`: the results as data (`traditions.json`, `stats.json`) and a brief for fleshing the religions out.

New map layers, under a **Religions** heading:
- **Great traditions:** the strongest great tradition in each region wherever it holds at least 20 % of people. The colour is paler where its share is smaller (20–60 %). Elsewhere the colour is the local tradition type, muted. Dark grey areas follow other peoples' own ways.
- **Local traditions:** the local tradition type underneath, in every inhabited region.
- **Religious mix:** how mixed allegiances are. Pale areas have one tradition; dark red to purple areas have several, none above a third.

The inspect panel lists the traditions followed at a point and their shares.

## 1. How it works

1. **Allegiance, not creed.** Powers are real here, so a share is the part of the population that feeds a tradition, not the part that believes in it. Most people also keep household and local rites. A share counts their main allegiance.
2. **Local traditions.** There are 1,200 clusters on the travel graph.
   - Crossing into another language family costs 2.5 times as much, and a change of livelihood 1.5 times. So local religion follows language and way of life, but loosely: a cluster can span a language border, and one language family can hold several clusters.
   - Each cluster gets one of 15 types, from:
     - the land, the livelihood and the climate;
     - how strong local powers are there: substrate density, mana and the Stage 8 conditions (fading and drained ground weakens powers; claimed ground strengthens them).
3. **Other peoples.** A people with languages of its own (Stage 12) keeps its own ways and converts little: about a third as readily as humans for Khēhol peoples, very rarely for other genera. Khēhol peoples away from their core, and the hidden peoples, follow the religion of the humans around them.
4. **Great traditions.** These are spread oldest first, over the last 4,000 years. Each spreads from its homeland over the travel graph.
   - **Language:** crossing into another language family costs extra. State cults pay much more and trade and sea faiths little; the cost is halved inside the homeland's own family.
   - **Local powers resist:** where they are strong, spread is slower and more of the old practice stays (syncretism). Monastic teachings that starve the powers meet the most resistance.
   - **Earlier faiths resist:** land already held by an earlier great tradition is harder to take. Later traditions displace earlier ones in proportion to their share.
   - **Ways of spreading:**

     | Way | How it spreads |
     |---|---|
     | pilgrimage | evenly around a holy place |
     | state | through farmland, not across the sea |
     | trade | along drylands and herding country and into towns |
     | maritime | along coasts and across the sea |
     | monastic | into the hills |
     | prophetic | among herders |
     | elite | towns only |
   - **Second centres:** trade, sea and monastic faiths and the civic philosophy also take root in distant large cities, beyond their main spread, and spread again from there (as Islam did on the Indian Ocean coasts). State cults can plant a colony across the sea.
   - **Partial conversion:** shares fall off with distance. Towns convert more than the countryside, and strong local powers keep more of the old.

## 2. Results

| | Share of world population |
|---|---|
| Great traditions (main allegiance) | 38 % |
| Local traditions | 43 % |
| Other peoples' own ways | 19 % |

A great tradition is the largest allegiance in about 9,200 of 40,577 regions. Much of the world is local tradition, as you'd expect before colonial-era mass conversion.

### Great traditions

"In homeland family" is the share of followers whose main language family is that of the homeland. "Families" is the number of language families with at least 2 % of the followers.

| # | Kind | Homeland | Began | Followers | In homeland family | Families |
|---|---|---|---|---|---|---|
| 1 | caravan founder-faith | Mirage Country, northwest Vēsadō | ~1,750 y ago | 339M | 6 % | 11 |
| 2 | state god-husbandry | northeast Ēkudō | ~3,000 | 131M | 92 % | 3 |
| 3 | ancestor-state cult | west Selidō | ~3,400 | 126M | 60 % | 4 |
| 4 | temple pantheon and oracles | west Vēsadō | ~1,800 | 63M | 96 % | 2 |
| 5 | state god-husbandry | northwest Ēkudō | ~2,900 | 51M | 75 % | 2 |
| 6 | contemplative school | high plateau, southeast Vēsadō | ~3,000 | 39M | 31 % | 5 |
| 7 | sea-lane cult | islands near 39° N, 9° W | ~1,200 | 36M | 6 % | 9 |
| 8 | god-king conduit | wet-rice country, southeast Ēkudō | ~1,400 | 35M | 47 % | 6 |
| 9 | mourning cult of a fallen god | a Godfall, southeast Ēkudō | ~1,300 | 27M | 44 % | 2 |
| 10 | spring pilgrimage faith | Bright Spring of the Crowned Plain | ~3,900 | 27M | 95 % | 2 |
| 11 | civic philosophy | the largest city, central Nuzudō | ~2,250 | 17M | 44 % | 5 |
| 12 | herders' prophet movement | northwest Ēkudō | ~650 | 13M | 62 % | 2 |
| 13 | cult of the visible dead | Grave-Fog Valley | ~1,500 | 12M | 2 % | 4 |
| 14 | spring pilgrimage faith | bright spring, west Vēsadō | ~3,600 | 12M | 21 % | 3 |
| 15 | sacrificial temple cult | Charnel Terraces | ~1,550 | 8M | 80 % | 3 |
| 16 | eclipse-hour faith | an island on an eclipse track | ~1,200 | 7M | 8 % | 3 |
| 17 | witness and oath faith | Witness Meadow | ~1,600 | 4M | 100 % | 1 |
| 18 | the godless Quiet | the Emptied Land | ~400 | 60k | 68 % | 2 |

Faith and language correlate without matching:
- **State cults** stay inside their language family (75–96 %).
- **Trade and sea faiths** cross many families.
  - The caravan faith is the clearest case: its liturgical language belongs to a small desert-herder family, but 94 % of its followers speak other languages.
  - It took root in three trading cities in Ēkudō, and 60 % of its followers are now on that continent.
- **Second centres:**
  - The god-king cult planted a colony in south Vēsadō.
  - The sacrificial temple cult planted one on an island.
  - The contemplative school spread to two mission centres.
- **Grave-Fog Valley** itself is Gordër country, so the cult of the visible dead is rooted in the nearest human land. Almost none of its followers speak the language of its holy valley.
- **The third bright spring** (1.8° N, 113.05° E) lies in Gulikhē country, with no human majority within 400 km. It has no human pilgrimage faith; it is holy to the Gulikhē (their "cave-shrines of the deep powers").

### Local tradition types (followers)

- Hearth and field powers: 388M
- Ancestor-tending: 197M
- Place-power covenants: 149M
- Rain contracts: 145M
- Mask societies: 97M
- Shamanic bargaining: 23M
- River and marsh powers: 22M
- Sky and ancestors: 21M
- Custom without powers: 15M
- Peak and pass powers: 11M
- Sea and weather powers: 2M
- Taboo and navigator lore: 1M
- Sacrificial covenants, sacred-site memory, gift-feast: under 1M each

Sacrificial covenants, sacred-site memory and gift-feast are real but rare as the main type of a cluster. They also live inside the great traditions (the Charnel Terraces cult) and among other peoples.

## 3. Known limits

- **No polities yet.** Conversion by conquest, royal conversion and real colonies need Phase 5. Today's "colonies" are only second centres of state cults.
- **Rough placement:**
  - The two largest farming-hearth cults sit where Stage 12's largest farming families started, so they repeat the language map more than a real history would.
  - Homelands are chosen by rule ("the densest wet-rice land", "the largest city"). To move one, pin it: give the `place` homeland form in `GREAT`.
- **Sizes vary with the random draws.** Changing one tradition can resize others, since they compete for the same land.
- **Labels are placeholders,** like the language families: "Tradition N (kind, where)".
