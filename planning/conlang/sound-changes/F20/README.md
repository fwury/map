# Family 20: branch sound changes

Files for the branch proto-languages of Family 20 (`encyclopedia/lore/languages/families/langfam-468s-0306w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 20 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: slope words, demonstratives, pronouns, numerals, particles, inflected words used in the examples |
| `20.1.rules`, `20.2.rules` | Ordered sound changes from Proto-Family 20 to each major branch proto |
| `20.N.tsv` | `proto.tsv` run through `20.N.rules` (proto form, branch form, meaning) |
| `20.N.grammar.tsv` | `grammar.tsv` run through `20.N.rules` |

Regenerate with:

    for b in 20.1 20.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F20/$b.rules planning/conlang/sound-changes/F20/proto.tsv > planning/conlang/sound-changes/F20/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F20/$b.rules planning/conlang/sound-changes/F20/grammar.tsv > planning/conlang/sound-changes/F20/$b.grammar.tsv
    done

The rules first rewrite the fortis consonants (written double in the proto) as capitals and *hl*, *hw* as single symbols, so that no rule mistakes them for two sounds. In the proto, *y* is a vowel (ɨ) except before a vowel, where it is the glide.

Branch looks, in brief:
- **20.1** (Northern): fortis/lenis > voiceless/voiced; hw > f, hl > ł; x > h; five vowels; verb-second kept; trace evidential *-sik* from Family 13; article *ła*.
- **20.2** (Western): fortis stops > ejectives; x > χ; final vowel lost after a single consonant, erasing vowel case endings; subject-first order; slope words as postpositions; past in *-wa*.
