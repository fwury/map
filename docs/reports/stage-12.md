# Stage 12 report: Language families (indigenous layer)

**Status:** first version. Review focus: **whether the spread zones and the residual zones fall in believable places, and whether any family looks too large or too small.**

Code:
- `pipeline/worldgen/stages/s12_languages.py`: the simulation.
- `pipeline/worldgen/languages_articles.py`: family articles, the overview article, and the expansion list in `planning/era-table.md`.
- `planning/era-table.md`: the era table (skeleton for you to fill), with the simulated expansions appended.
- `world/pins.yaml`, `languages.homelands`: add your own expansions.

New map layers, under a **Languages** heading:
- **Language families**: the main family in each region. Large families are bright, medium ones softer, small families and isolates muted grey-ish. Shades of one colour are its branches. Dark lines are borders between families.
- **Language diversity**: families per 100,000 km² within 300 km. Pale areas are spread zones; dark red to purple areas are residual zones.

The inspect panel lists the families spoken at a point, with their branch codes and shares.

This is the **indigenous** layer: it shows languages before states levelled them, which is Phase 5.

## 1. How it works

1. **Speech communities.** Humans, and each people with languages of its own, are simulated separately on the regions where they live.
   - Khēhol peoples keep their own speech only in their core (≥ 6 % of the region, or their heartland). Elsewhere they speak the regional human language.
   - The peoples who live hidden among others speak their hosts' languages: Tsutkhē, Oruinkhē, Hartsapkhē, Wimkhē, Lomep and Aruseli.
   - Other genera always keep their own families. 13 families are not spoken aloud: scent, sign, crest colour, drumming, stamping, ultrasound, mind-coupling and others.
2. **Background mosaic.** Before the 9,000-year window every inhabited region has languages. The mosaic is densest where Earth's is: long growing seasons, rugged ground, rainforest, islands. It is sparse on steppe, desert and in the far north. For humans it has 3,500 languages in 900 small old families.
3. **Expansions,** oldest first, so later ones re-sweep earlier ones. There are 43 in all:
   - 13 farming expansions from the densest farmland;
   - 9 herding expansions from the middle of the large herding lands;
   - 6 seafaring expansions from warm archipelagos (islands and thinly settled shores only; a continent's coast is someone's farmland);
   - 6 early resettlements of thinly held land;
   - one each for the larger non-human peoples (Gulikhē, Berkapkhē, Nahkhē, Hirkhē, Hunkhē, Nukhkhē, Alakapkhē, Lamhankhē, Hittup).

   Each spreads over the travel graph within a budget. Land that doesn't suit its way of life costs more to cross, and so do dense populations. Dense farmers resist other farmers most.
4. **Branches** come from farthest-point sampling on each family's own part of the graph. Older and larger families get more; land cut off by sea or high crests splits first. Families with at least 0.5 million speakers also get sub-branches.

## 2. Results

| | Target | Result |
|---|---|---|
| Large families (≥ 75 million speakers) | ~10 | 12 |
| Medium families (3–75 million) | 30–40 | 36 |
| Small families and isolates | 150–250 | 191, of which 71 are isolates |
| Speakers in the 10 largest families | most | 66 % |

Of the 239 families, 181 are human and 58 belong to other peoples. 40 of the 43 expansions survive as families; 3 were swallowed by later ones. The largest is **Family 1**, farmers from northwest Ēkudō about 8,600 years ago, with about 320 million speakers and 43 branches.

**Spread zones:** Ēkudō's interior (two farming families and a herding family), the northern forests and tundra of both continents, and Selidō.
**Residual zones:** the rugged, wet east of Bēsadō and Ēkudō's long east coast and its islands, with many small families and isolates.

## 3. Placeholder names

Families are called "Family 7 (west Bēsadō grain farmers)" until they are named. The number is the family's rank by speakers. Article ids come from the homeland coordinates (`langfam-461n-0234e`), so they stay put when the numbers change on a re-run. Re-running the stage with the same inputs gives the same families.

## 4. Known issues and choices for you

- **Lomep and Aruseli** speak their hosts' languages, since they have no land of their own. This bends the rule that other genera always have their own families.
- Many farming families are labelled "grain farmers", since most farmland is rain-fed. The labels are only placeholders.
- No language family is tied to a polity yet; Phase 5 levels them under the states.
- The Retachiw family is extinct and not on the map. Its homeland near a Lamhankhē Lake Court could be pinned once you place it.
