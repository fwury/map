# Family 17 sound changes

Branch reconstructions for Family 17 (Hunkhē 1), used in
`encyclopedia/lore/languages/families/langfam-056n-0619w.md`, section "The branches".

| File | Contents |
|---|---|
| `proto.tsv` | Proto-17 core vocabulary (extracted from the article) |
| `proto-grammar.tsv` | Proto-17 prefixes, pronouns, prepositions, smell words, old loans and prefixed example words (supplement) |
| `17.1.rules`, `17.1.tsv`, `17.1.grammar.tsv` | Branch 17.1 (homeland): long vowels from lost glottal stops, final devoicing, *t* > *ts* before *i*, final *ñ* > nasal vowel, final *e* > *i* |
| `17.2.rules`, `17.2.tsv`, `17.2.grammar.tsv` | Branch 17.2 (Southern): *ŝ* > *s*, *x* > *h*; *s* > *z* between vowels, final *a e* > *ë*, *ĥ* kept only in the smell evidential, nasal vowels lost |
| `17.3.rules`, `17.3.tsv`, `17.3.grammar.tsv` | Branch 17.3 (Western): breathy vowels from *h*, *x*; implosives *ɗ ɠ*; *s* > *ś* before *i* |
| `17.4.rules`, `17.4.tsv`, `17.4.grammar.tsv` | Branch 17.4 (Western): initial mutations from fused agent prefixes, apocope, *x* > *k*, *u* > *ə* |
| `17.5.rules`, `17.5.tsv`, `17.5.grammar.tsv` | Branch 17.5 (Eastern): three vowels, prefix and root syncope, ejectives |
| `17.6.rules`, `17.6.tsv`, `17.6.grammar.tsv` | Branch 17.6 (Western): tonogenesis (³ high, ² mid, ¹ low, as in Family 8) from lost inhaled consonants, glottal stops and voiced stops |
| `17.7.rules`, `17.7.tsv`, `17.7.grammar.tsv` | Branch 17.7 (Southern): nasal harmony, final stops > glottal stop, final *s* > *h*, *r* > *l* |
| `proto-17.8-extra.tsv`, `17.8.extra.tsv` | inflected verbs and possessed nouns run through the 17.8 rules, to show its syncope (made by the same command as below) |
| `17.8.rules`, `17.8.tsv`, `17.8.grammar.tsv` | Branch 17.8 (Eastern): *ŝ* > dental click *c* (*nc* before nasal vowels), umlaut *a* > *e*, rhythmic syncope of prefix vowels, breathy vowels from *d g*, creaky vowels from the glottal stop |

Regenerate:

    for b in 17.1 17.2 17.3 17.4 17.5 17.6 17.7 17.8; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F17/$b.rules \
        planning/conlang/sound-changes/F17/proto.tsv > planning/conlang/sound-changes/F17/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F17/$b.rules \
        planning/conlang/sound-changes/F17/proto-grammar.tsv > planning/conlang/sound-changes/F17/$b.grammar.tsv
    done
