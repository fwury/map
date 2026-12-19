# Family 6 sound changes

Branch reconstructions for [Family 6](../../../../encyclopedia/lore/languages/families/langfam-392s-0811e.md), section "The branches".

| File | Contents |
|---|---|
| `proto.tsv` | Proto-Family 6 core vocabulary (from the article) |
| `grammar.tsv` | Proto grammatical forms, numerals, demonstratives and early loans, for checking affixes |
| `6.1.rules`, `6.1.tsv`, `6.1.grammar.tsv` | Branch 6.1 (homeland): umlaut, fricative b d g, preaspiration |
| `6.2.rules`, `6.2.tsv`, `6.2.grammar.tsv` | Branch 6.2 (west): loss of final nasality, s > h, palatalization, penultimate stress |
| `6.3.rules`, `6.3.tsv`, `6.3.grammar.tsv` | Branch 6.3 (north): tone, nasal harmony, kw > kp, p > f |
| `6.4.rules`, `6.4.tsv`, `6.4.grammar.tsv` | Branch 6.4 (east): implosives, long vowels, loss of final vowels |

Regenerate with, for example:

    python3 planning/conlang/sca.py planning/conlang/sound-changes/F06/6.1.rules \
        planning/conlang/sound-changes/F06/proto.tsv > planning/conlang/sound-changes/F06/6.1.tsv

While the rules run, accented vowels are written as capital letters; each file converts them back at the end.
