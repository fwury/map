# Stage 13 report: Religions (first distribution)

**Status:** second version, a sketch. Review focus: **whether the spreading traditions sit in believable places and at believable sizes, and whether the mix of local tradition types feels right.** Doctrines, names and histories are left for the religions write-up.

Code and notes:
- `pipeline/worldgen/stages/s13_religions.py`: the simulation. The named traditions are in `GREAT` at the top of the file and the kinds for generated ones in `CATALOGUE`; edit, add or remove entries there.
- `planning/religions-brainstorm.md`: the brainstorm behind it.
- `planning/religions/`: the results as data (`traditions.json`, `stats.json`) and a brief for fleshing the religions out.

New map layers, under a **Religions** heading:
- **Spreading traditions:** the strongest spreading tradition in each region wherever it holds at least 20 % of people. The colour is paler where its share is smaller (20–60 %). Elsewhere the colour is the local tradition type, muted. The legend lists the 30 largest. Dark grey areas follow other peoples' own ways.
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
4. **Spreading traditions.** There are 80: 18 named ones at real places and 62 generated (see Results). They are spread oldest first, over the last 4,500 years. Each spreads from its homeland over the travel graph.
   - **Language:** crossing into another language family costs extra. State cults pay much more and trade and sea faiths little; the cost is halved inside the homeland's own family.
   - **Local powers resist:** where they are strong, spread is slower and more of the old practice stays (syncretism). Monastic teachings that starve the powers meet the most resistance.
   - **Earlier faiths resist:** land already held by an earlier spreading tradition is harder to take. Later traditions displace earlier ones in proportion to their share.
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

**Second version (after review):** many small traditions instead of a few large ones. No tradition is dominant; one, the caravan faith, has a wider reach (6.5 %).

| | Share of world population |
|---|---|
| Spreading traditions (main allegiance) | 45 % |
| Local traditions | 36 % |
| Other peoples' own ways | 19 % |

### Spreading traditions

There are 80: the 18 named ones anchored at real places, plus 62 generated.
- **Sizes:**
  - Apart from the caravan faith (6.5 %, below), the largest has 69M followers, under 3 % of the world.
  - The 10th has 33M and the 40th 7M.
  - The ten largest together hold about half of all followers of spreading traditions.
- **Powers:** 36 traditions involve powers that exist (54 % of followers), in 20 different roles:
  - captivity, contract, deception, hunting, husbandry, marriage, oblivion, patronage, self-ascension, starvation, union;
  - process-powers such as the monsoon and a returning fever;
  - ascended ancestors and founders, never-alive powers, worshipped beings;
  - and plain worship, in only one tradition.
- **Not about powers:** 44 traditions, among them:
  - rebirth lineages, law-keeping communities, diviners' networks, festival leagues;
  - memory schools, sceptics, ascetic wanderers, peace communes, healing orders;
  - mystery initiations, star reckoners, dream readers, guest-right covenants, warrior brotherhoods, millenarian movements.
- **How the 62 were generated:** their homelands are spread over the inhabited world in proportion to its people (most in Ēkudō, the most populous continent).
  - Each homeland draws a kind from a catalogue of 38, weighted by its land. River covenants arise on rivers, monsoon keepers in wet-rice country, god-hunters in mountains on thin ground, guest-right covenants in dry herding country, and so on.
  - Each kind is penalised the more often it has already been used.
  - Edit `CATALOGUE` in `s13_religions.py` to change the kinds.

The 20 largest:

| # | Kind | Powers | Homeland | Followers | In homeland family | Families |
|---|---|---|---|---|---|---|
| 1 | caravan founder-faith | ascended founder | Mirage Country | 163M | 10 % | 9 |
| 2 | ancestor-state cult | ascended ancestors | west Selidō | 69M | 72 % | 4 |
| 3 | rebirth lineages | — | southwest Ēkudō | 63M | 54 % | 2 |
| 4 | monsoon keepers | process power | southwest Ēkudō | 63M | 33 % | 8 |
| 5 | law-keeping community | — | northeast Ēkudō | 53M | 94 % | 2 |
| 6 | state god-husbandry | husbandry | northeast Ēkudō | 52M | 94 % | 1 |
| 7 | diviners' network | — | northeast Ēkudō | 46M | 95 % | 3 |
| 8 | temple pantheon and oracles | worship | west Bēsadō | 43M | 96 % | 1 |
| 9 | festival league | — | northwest Ēkudō | 34M | 45 % | 4 |
| 10 | festival league | — | south Ēkudō | 33M | 55 % | 5 |
| 11 | ancestor ladder | ascended ancestors | south Ēkudō | 25M | 92 % | 3 |
| 12 | lineage married to a power | marriage | west Bēsadō | 23M | 100 % | 1 |
| 13 | rebirth lineages | — | northeast Ēkudō | 22M | 93 % | 2 |
| 14 | bound-god wardens | captivity | northwest Ēkudō | 22M | 92 % | 3 |
| 15 | contemplative school | starvation | southeast Bēsadō | 21M | 43 % | 5 |
| 16 | mourning cult of a fallen god | oblivion refused | a Godfall | 20M | 54 % | 2 |
| 17 | mask-feeders | deception | central Selidō | 20M | 46 % | 2 |
| 18 | memory school | — | east Selidō | 16M | 95 % | 2 |
| 19 | spring pilgrimage faith | union | Bright Spring of the Crowned Plain | 16M | 100 % | 1 |
| 20 | diviners' network | — | north Ēkudō | 15M | 74 % | 3 |

"In homeland family" is the share of followers whose main language family is that of the homeland. "Families" counts the language families with at least 2 % of the followers. The full list is in `planning/religions/traditions.json`.

**Faith and language correlate without matching:**
- **Staying inside one family:** state cults, lineage cults and local pilgrimage faiths mostly do (75–100 %).
- **Crossing many families:**
  - The monsoon keepers span 8 families: the monsoon power is fed wherever the monsoon falls.
  - The festival leagues, the contemplative school and the sea-lane cult cross 4–5 families each.
- **The caravan faith** is the one wider faith, by your choice: 164M followers, 6.5 % of the world, across 9 language families. Only 10 % of its followers speak the language family of its homeland. It is the portable faith of an ascended founder, carried by caravans. It took root in four trading cities, three of them in Ēkudō, which now holds 52 % of its followers. It is split into six denominations: regional churches around the homeland, the trading cities and its far frontier, each with its own main language. The inspect panel names the denomination.

  | Denomination | Seat | Followers | Main language family |
  |---|---|---|---|
  | 1 | homeland, northwest Bēsadō | 51M | Family 15 (northwest Bēsadō steppe herders) |
  | 2 | trading city, northwest Ēkudō | 42M | Family 7 (northwest Ēkudō grain farmers) |
  | 3 | frontier, west Bēsadō | 25M | Family 2 (west Bēsadō grain farmers) |
  | 4 | trading city, north Ēkudō | 25M | Family 10 (north Ēkudō grain farmers) |
  | 5 | trading city, south Ēkudō | 12M | Family 1 (northwest Ēkudō grain farmers) |
  | 6 | trading city, south Ēkudō | 6M | Family 18 (northeast Ēkudō grain farmers) |

- **Grave-Fog Valley** itself is Gordër country, so the cult of the visible dead is rooted in the nearest human land.
- **The third bright spring** (1.8° N, 113.05° E) lies in Gulikhē country and has no human tradition; it is holy to the Gulikhē.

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

Sacrificial covenants, sacred-site memory and gift-feast are real but rare as the main type of a cluster. They also live inside spreading traditions (the Charnel Terraces cult) and among other peoples.

## 3. Known limits

- **No polities yet.** Conversion by conquest, royal conversion and real colonies need Phase 5. Today's "colonies" are only second centres of state cults.
- **Rough placement:**
  - The two largest farming-hearth cults sit where Stage 12's largest farming families started, so they repeat the language map more than a real history would.
  - Homelands are chosen by rule ("the densest wet-rice land", "the largest city"). To move one, pin it: give the `place` homeland form in `GREAT`.
- **Sizes vary with the random draws.** Changing one tradition can resize others, since they compete for the same land.
- **Labels are placeholders,** like the language families: "Tradition N (kind, where)".
