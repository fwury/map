# Family 36: branch sound changes

Files for the branch proto-languages of Family 36 (`encyclopedia/lore/languages/families/langfam-033n-1165w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 36 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: numbers, particles, demonstratives, pronouns |
| `36.1.rules`, `36.2.rules` | Ordered sound changes from Proto-Family 36 to each major branch proto |
| `36.N.tsv` | `proto.tsv` run through `36.N.rules` (proto form, branch form, meaning) |
| `36.N.grammar.tsv` | `grammar.tsv` run through `36.N.rules` |

Regenerate with:

    for b in 36.1 36.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F36/$b.rules planning/conlang/sound-changes/F36/proto.tsv > planning/conlang/sound-changes/F36/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F36/$b.rules planning/conlang/sound-changes/F36/grammar.tsv > planning/conlang/sound-changes/F36/$b.grammar.tsv
    done

Branch looks, in brief:
- **36.1** (Eastern): five tones kept; chain shift h > ∅, s > h, th > s; ph > f, kh > x; b d > implosive ɓ ɗ; ai au > ɛ ɔ; lőm becomes an omen mood with reading verbs.
- **36.2** (Southern): extra-low merges with low (four tones); stop chain shift b d > w l, p t k c > b d g j, ph th kh > p t k; final nasals > ng; classifiers fuse into noun-class suffixes (Family 2 contact).
