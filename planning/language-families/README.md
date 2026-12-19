# Language families: brief for conlanging

The data on every language family on the map, for creating proto-languages and
sub-family proto-languages. It comes from Stage 12, the indigenous layer: languages
before states levelled them. Re-generate it with `python -m worldgen.languages_brief`
from `pipeline/` after re-running the stage.

## Files

| File | What it holds |
|---|---|
| `families.json` | All 239 families, largest first, with branches and sub-branches (fields below) |
| `../era-table.md` | The timeline, and every simulated expansion with its start date |
| `../../docs/reports/stage-12.md` | How the simulation works |
| `../../encyclopedia/lore/languages/families/` | One article per large and medium family |
| `../../encyclopedia/lore/languages/language-families.md` | The overview, with every small family |
| `../../encyclopedia/lore/languages/retari-chiw.md` | Retachiw, the scholarly language (extinct family) |

## Scale

| Size | Families | Branches | Sub-branches |
|---|---|---|---|
| Large (≥ 75 million speakers) | 12 | 159 | 287 |
| Medium (3–75 million) | 36 | 272 | 512 |
| Small and isolates (< 3 million) | 191 (71 isolates) | 455 | 324 |

That is far more than anyone should build in full. A suggested order:
1. A proto-language for each of the 48 large and medium families.
2. Branch proto-languages for the large families.
3. Everything else when a story needs it. Small families can stay sketches.

## Fields in `families.json`

- **id**: the article id (`langfam-461n-0234e`, from the homeland's coordinates). It is stable across re-runs.
- **code, label**: the rank by speakers and the placeholder name, e.g. "Family 7 (west Vēsadō grain farmers)". Both are placeholders, to be replaced by real names.
- **people, modality**: who speaks it, and how it is carried.
  - Human families are spoken. 13 families of other peoples are not spoken aloud: they use scent, sign, crest colour, drumming, stamping, ultrasound, mind-coupling and others.
  - Species anatomy is in `encyclopedia/peoples/species/`.
- **speakers_by_people**: human families are also spoken by the Khēhol peoples outside their own cores, and by the peoples who live hidden among humans (Tsutkhē, Oruinkhē, Hartsapkhē, Wimkhē, Lomep, Aruseli).
- **kind**:
  - farming, herding, seafaring or foraging (early resettlement): a family that spread with that way of life;
  - background: a survivor of the older mosaic.
- **age_years**: how long ago the expansion began. The proto-language is roughly that old. Background families are 9,000 years old or more.
- **expansion**: when it started, how many regions it reached, and how many it kept. Later expansions took the rest.
- **env**: the land the speakers live in, weighted by speakers. It gives the main biomes, mean temperature, rainfall, height, coastal share and way of life. Use it for the proto-lexicon: a steppe family has no inherited word for "coral".
  - The env of the homeland era may differ, since the family may have spread into new land.
  - Every branch and sub-branch has its own env, for vocabulary that was innovated later.
- **neighbours**: families it borders, with the share of its borders. These are the sources of loanwords and of shared areal features (sprachbünde).
- **relic_pockets_inside / enclave_in**: small families surrounded by a larger one. They are likely substrates.
- **branches → subs**: the codes (7.2, 7.2.3), speakers, centre and env of each.
  - Branches split where speakers lost touch for 1,000–1,500 years, across sea, high crests or long distances.
  - Branches and sub-branches are numbered by speakers, largest first; branch 1 is not necessarily at the homeland.

## Fixed points from the world

- **Time depth:** the families on today's map are at most ~9,000 years old. Anything older survives only as isolates, substrate words and place names.
- **The ancient learned language:** the language of the civilization destroyed in the Gnosiclysm, about 20,000 years ago. It survives only through the Lamhankhē Lake Courts, whose court language changed very little. Old learned loanwords may come from there, as Retachiw's *har* and *shim* did.
- **Retachiw:** a dead family. Proto-Retachiw is about 5,500 years old and the empire lasted 4,800–3,000 years ago. Its words can be loans into the families the empire ruled.
- **Ēkudō, Vēsadō, Selidō, Nuzudō** are the native names of the continents (East, West, South, the Isle).
- **States:** they will level these families later, in Phase 5. Expect some branches to become imperial languages and others to shrink.
