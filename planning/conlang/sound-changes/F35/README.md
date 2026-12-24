# Family 35: branch sound changes

Files for the branch proto-languages of Family 35 (`encyclopedia/lore/languages/families/langfam-096s-0866w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 35 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: case endings, demonstratives, verb endings, pronouns, numbers, and word forms used in the examples |
| `35.1.rules`, `35.2.rules` | Ordered sound changes from Proto-Family 35 to each major branch proto |
| `35.N.tsv` | `proto.tsv` run through `35.N.rules` (proto form, branch form, meaning) |
| `35.N.grammar.tsv` | `grammar.tsv` run through `35.N.rules` |

Regenerate with:

    for b in 35.1 35.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F35/$b.rules planning/conlang/sound-changes/F35/proto.tsv > planning/conlang/sound-changes/F35/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F35/$b.rules planning/conlang/sound-changes/F35/grammar.tsv > planning/conlang/sound-changes/F35/$b.grammar.tsv
    done

Branch looks, in brief:
- **35.1** (Upland): mora timing kept; voiced geminates > prenasalised; c j > sh zh; k g > c j before front vowels; chain shift t d > ts dz, old ṭ ḍ > t d; new ṭ ḍ ẓ from r-clusters (tiiru > triiru > ṭiiru; past -ri-ṭa > -ṭṭə); kw gw > p b; q > ʔ; ee oo > ie uo; s > h between vowels; short vowels after the first syllable reduced (a o > ə, i u > ɨ after a retroflex); ergative subject prefixes.
- **35.2** (Southwestern): final long vowels short (fronting length lost); geminates short; other long vowels > accent; t d > θ ð; retroflexes lost; q > k; kw > p before front vowels; "beyond" evidential prefix lu-, remote past da-.
