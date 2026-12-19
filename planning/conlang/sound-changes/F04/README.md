# Family 4 sound changes

Regular sound changes from Proto-Family 4 (about 4,200 years ago) to the protos of its
eight major branches. Used for the "The branches" section of
`encyclopedia/lore/languages/families/langfam-406s-1216e.md`.

Rebuild everything from the repository root with:

    sh planning/conlang/sound-changes/F04/build.sh

## Inputs

| File | Holds |
|---|---|
| `proto.tsv` | the core proto vocabulary, extracted from the family article |
| `proto-extra.tsv` | pronouns, verb and rank prefixes, suffixes, postpositions, numerals, colours, early loans, and two Hittup loans into 4.4 |

## Rule fragments

The branch rules files are put together by `build.sh` from shared fragments, so that a change
shared by a subgroup is written once.

| File | Holds |
|---|---|
| `_cats.txt` | sound categories used by every branch |
| `_prelude.txt` | turns the proto digraphs (*qh, lh, tl, kw* ...) into single symbols; not a sound change |
| `_western.txt` | Proto-Western changes (4.1, 4.8) |
| `_northern.txt` | Proto-Northern changes (4.3, 4.4, 4.6) |
| `_central.txt` | Proto-Central changes (4.2, 4.5, 4.7; also 4.9 and 4.10, which have no rules file) |
| `_4.N.txt` | the changes of one branch, ending with its spelling rules |

## Outputs

| File | Holds |
|---|---|
| `4.N.rules` | the full ordered rules for branch 4.N (generated; edit the fragments instead) |
| `4.N.tsv` | proto form, branch form, meaning, for `proto.tsv` |
| `4.N.extra.tsv` | the same for `proto-extra.tsv` |

## Notes

- Bound forms keep their hyphens, so changes do not cross a morpheme boundary. The example
  sentences in the article are built from the branch form of each morpheme, as if speakers
  had levelled each stem to its free form. Only sibilant and vowel harmony, which spread
  across a whole word, cross the hyphen.
- Loans taken after a branch's changes (from Families 12, 41, 47, 9 and 25, and from the
  Hittup) are given in the article with their sources, not run through these rules.
