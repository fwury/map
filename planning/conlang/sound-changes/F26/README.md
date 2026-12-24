# Family 26: branch sound changes

Files for the branch proto-languages of Family 26 (`encyclopedia/lore/languages/families/langfam-078s-0783w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 26 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: endings, person prefixes, free pronouns, tally words, short verb roots, and whole verb forms used in the examples |
| `26.1.rules`, `26.2.rules` | Ordered sound changes from Proto-Family 26 to each major branch proto |
| `26.N.tsv` | `proto.tsv` run through `26.N.rules` (proto form, branch form, meaning) |
| `26.N.grammar.tsv` | `grammar.tsv` run through `26.N.rules` |

Regenerate with:

    for b in 26.1 26.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F26/$b.rules planning/conlang/sound-changes/F26/proto.tsv > planning/conlang/sound-changes/F26/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F26/$b.rules planning/conlang/sound-changes/F26/grammar.tsv > planning/conlang/sound-changes/F26/$b.grammar.tsv
    done

Branch looks, in brief:
- **26.1** (Homeland): o > u; tense (doubled) stops from CVCV- with like stops, from possessive ʔi- + stop, and from old coda + stop; plain stops voiced between vowels; old codas lost, leaving pitch accent (falling after a fricative, high otherwise); apocope of final vowels, giving free and bound noun stems; xʷ > w; keeps ejectives, lateral affricates, incorporation and ergative; wearing-away extended to illness and age.
- **26.2** (Northwestern): ejectives > high tone; all laterals > l; kʷ > kp, xʷ > f, x > h; VʔV > long vowel; final e, o > ə; all final consonants lost (open syllables); incorporation lost, optional ergative, serial verbs, -lá remote past.
