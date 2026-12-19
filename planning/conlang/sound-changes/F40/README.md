# Family 40: branch sound changes

Files for the branch proto-languages of Family 40 (`encyclopedia/lore/languages/families/langfam-027n-0978w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 40 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: evidentials, particles, pronouns, relational nouns, numerals, a plural and a loan |
| `40.1.rules`, `40.2.rules` | Ordered sound changes from Proto-Family 40 to each major branch proto |
| `40.N.tsv` | `proto.tsv` run through `40.N.rules` (proto form, branch form, meaning) |
| `40.N.grammar.tsv` | `grammar.tsv` run through `40.N.rules` |

Regenerate with:

    for b in 40.1 40.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F40/$b.rules planning/conlang/sound-changes/F40/proto.tsv > planning/conlang/sound-changes/F40/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F40/$b.rules planning/conlang/sound-changes/F40/grammar.tsv > planning/conlang/sound-changes/F40/$b.grammar.tsv
    done

The rules write whispered vowels as capitals while they run and restore the ring (or, in 40.2, the low tone) at the end.

Branch looks, in brief:
- **40.1**: conservative grammar; s > h; b d g ḍ > v ð ɣ ɽ between vowels; aa ii > oo ee; final devoicing; evidential ladder split by the moons; copying for repeated acts.
- **40.2** (Southern): echo vowels after final obstruents; h lost; ṭ ḍ ṣ ṇ ḷ > č ǰ š n r; whispered vowels > low tone (two tones); verb-final under Family 2.
