# Family 15: branch sound changes

Files for the branch proto-languages of Family 15 (`encyclopedia/lore/languages/families/langfam-307n-0948w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 15 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: pronouns, numerals, inflected words used in the examples, the coupling frame, loans |
| `15.1.rules`, `15.2.rules`, `15.3.rules` | Ordered sound changes from Proto-Family 15 to each major branch proto |
| `15.N.tsv` | `proto.tsv` run through `15.N.rules` (proto form, branch form, meaning) |
| `15.N.grammar.tsv` | `grammar.tsv` run through `15.N.rules` |

Regenerate with:

    for b in 15.1 15.2 15.3; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F15/$b.rules planning/conlang/sound-changes/F15/proto.tsv > planning/conlang/sound-changes/F15/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F15/$b.rules planning/conlang/sound-changes/F15/grammar.tsv > planning/conlang/sound-changes/F15/$b.grammar.tsv
    done

Branch looks, in brief:
- **15.1** (Eastern): umlaut before *i*; kw > p; ś ź ć dź > š ž č dž; final devoicing; article from the 3rd-person pronoun; future with "come".
- **15.2** (Desert): final clusters broken by an echo vowel; e o > i u after the stress; v > w, þ ð > f v; ś ź ć dź > s z ts dz; accusative only for known objects.
- **15.3** (Western): last consonant of a final cluster lost with a long vowel; f > h; þ ð > t d; ś ź ć dź > x j č j; first person in the past marked by vowel length; Family 24 nouns with their inverse forms.
