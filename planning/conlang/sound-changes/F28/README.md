# Family 28: branch sound changes

Files for the branch proto-languages of Family 28 (`encyclopedia/lore/languages/families/langfam-012s-1032w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 28 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: demonstratives, particles, pronouns, prepositions, numerals, echo-words |
| `28.1.rules` … `28.4.rules` | Ordered sound changes from Proto-Family 28 to each major branch proto |
| `28.N.tsv` | `proto.tsv` run through `28.N.rules` (proto form, branch form, meaning) |
| `28.N.grammar.tsv` | `grammar.tsv` run through `28.N.rules` |

Regenerate with:

    for b in 28.1 28.2 28.3 28.4; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F28/$b.rules planning/conlang/sound-changes/F28/proto.tsv > planning/conlang/sound-changes/F28/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F28/$b.rules planning/conlang/sound-changes/F28/grammar.tsv > planning/conlang/sound-changes/F28/$b.grammar.tsv
    done

The rules write whispered vowels as capitals while they run (so a rule on *o* cannot touch *o̥*) and restore the ring at the end.

Branch looks, in brief:
- **28.1** (Southern): clicks lost; glottal stop to glides; intervocalic voicing; final *-i -u* lost after sonorants; verb-final with postpositions; "seen/unseen" noun endings from the light demonstratives.
- **28.2** (Northern): s > h, c x > s, k > c before front vowels, p > f between vowels; ʔ lost with a high tone, h lost before voiced vowels, final *mi mu ni nu n* lost with a nasal vowel; whispered vowels kept; classifiers. `28.2.extra.tsv` holds the loan *luʔun*, which came in before the loss of ʔ.
- **28.3**: long vowels from whisper length; retroflex ṭ ṣ; three vowels; evidentials, possessor-first and plural copying from Family 40.
- **28.4**: clicks ʘ ǀ ǂ ǃ ǁ from stops before whispered vowels; voiceless sonorants; k > ʔ; nasal vowels; verb-initial; open echo-word class.
