# Family 11 sound changes

Branch reconstructions for [Family 11 (Berkapkhē)](../../../../encyclopedia/lore/languages/families/langfam-448n-0251e.md), section "The branches".

| File | Contents |
|---|---|
| `proto.tsv` | Proto-Family 11 core vocabulary (from the article) |
| `grammar.tsv` | Proto case and verb forms, pronouns, numerals and loans, for checking affixes |
| `11.1.rules`, `11.1.tsv`, `11.1.grammar.tsv` | Branch 11.1 (homeland, eastern group): ejective affricates, long vowels, palatals |
| `11.2.rules`, `11.2.tsv`, `11.2.grammar.tsv` | Branch 11.2 (west): ejectives > voiced stops, uvulars > velars, new e and o |
| `11.3.rules`, `11.3.tsv`, `11.3.grammar.tsv` | Branch 11.3 (far west): lenition to fricatives, plain ejectives, epenthetic ə |

Regenerate with, for example:

    python3 planning/conlang/sca.py planning/conlang/sound-changes/F11/11.1.rules \
        planning/conlang/sound-changes/F11/proto.tsv > planning/conlang/sound-changes/F11/11.1.tsv
