# Family 19: branch sound changes

Files for the branch proto-languages of Family 19 (`encyclopedia/lore/languages/families/langfam-022n-1267w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 19 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: directions and other tunes of roots, pronouns, numbers, case endings, particles, verb forms |
| `19.1.rules`, `19.2.rules`, `19.3.rules` | Ordered sound changes from Proto-Family 19 to each major branch proto |
| `19.N.tsv` | `proto.tsv` run through `19.N.rules` (proto form, branch form, meaning) |
| `19.N.grammar.tsv` | `grammar.tsv` run through `19.N.rules` |

Regenerate with:

    for b in 19.1 19.2 19.3; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F19/$b.rules planning/conlang/sound-changes/F19/proto.tsv > planning/conlang/sound-changes/F19/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F19/$b.rules planning/conlang/sound-changes/F19/grammar.tsv > planning/conlang/sound-changes/F19/$b.grammar.tsv
    done

Branch looks, in brief:
- **19.1** (Highland): conservative; five vowels by uvular lowering; kʷ > p, xʷ > f; voiceless lh; preaspirated hp- ht- hk-; four tunes; ergative split by aspect.
- **19.2** (Western): first of two initial obstruents lost; Cr/Cl > ch, j, sh, py; final stops > ʔ, fricatives > h; verb endings lost; accusative with -ku; rock directions = uphill/downhill.
- **19.3** (Eastern): aspirated pʰ tʰ kʰ from clusters; codas only m n ŋ ʔ; tunes flattened to four level tones; shape classifiers from Family 36; ergative particle ra.
