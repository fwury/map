# Family 24: branch sound changes

Files for the branch proto-languages of Family 24 (`encyclopedia/lore/languages/families/langfam-417n-1296w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 24 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: inverse forms, particles and prepositions, pronouns, numbers, verb forms, the Nukhkhē loans |
| `24.1.rules`, `24.2.rules` | Ordered sound changes from Proto-Family 24 to each major branch proto |
| `24.N.tsv` | `proto.tsv` run through `24.N.rules` (proto form, branch form, meaning) |
| `24.N.grammar.tsv` | `grammar.tsv` run through `24.N.rules` |

Regenerate with:

    for b in 24.1 24.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F24/$b.rules planning/conlang/sound-changes/F24/proto.tsv > planning/conlang/sound-changes/F24/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F24/$b.rules planning/conlang/sound-changes/F24/grammar.tsv > planning/conlang/sound-changes/F24/$b.grammar.tsv
    done

Branch looks, in brief:
- **24.1** (Mainland): pretonic syncope of the first vowel (dacor > dcor, tulasel > tlasel) giving heavy initial clusters, but not after q; ʔ lost before a consonant; w-, y- > u-, i- before a consonant; q > pharyngeals ħ (at the end or after a voiceless consonant) and ʕ (elsewhere), with i e u > e a o beside them (namuq > nmoħ, qedum > ʕadum); inverse shows as l + the returning root vowel; particles di, fe, gu, ci fused as prefixes d- f- g- c-.
- **24.2** (Island): conservative; q > ʔ; b d g > v ð gh between vowels; final b d g > p t k; c > s, j > y; pair class grew; sea creatures "many"; di became a definite article.
