# Family 16 sound changes

Branch reconstructions for Family 16 (Hirkhē 1), used in
`encyclopedia/lore/languages/families/langfam-022s-0566w.md`, section "The branches".
The rules first rewrite the digraphs *sh zh gh ts* as single letters and write them back at the end.

| File | Contents |
|---|---|
| `proto.tsv` | Proto-16 core vocabulary (extracted from the article) |
| `proto-grammar.tsv` | Proto-16 case endings, auxiliary parts, pronouns, reversal partners and Hunkhē loans (supplement) |
| `16.1.rules`, `16.1.tsv`, `16.1.grammar.tsv` | Branch 16.1 (homeland): *ṣ ẓ* > *sh zh*, *h* lost, *x* > *h* |
| `16.2.rules`, `16.2.tsv`, `16.2.grammar.tsv` | Branch 16.2 (Western): *gh* > *g*, *ts* > *s*; *ë* > *e*, *v* > *b*, echo vowels after final obstruents |
| `16.3.rules`, `16.3.tsv`, `16.3.grammar.tsv` | Branch 16.3 (Southern): *b d g* > *v dh gh* between vowels; *o* > *u*, final devoicing |
| `16.4.rules`, `16.4.tsv`, `16.4.grammar.tsv` | Branch 16.4 (Western, coastal): retroflex harmony becomes vowel harmony, *d* > *l* between vowels, final *m* > *n*, *f v* > *h w* |

Regenerate:

    for b in 16.1 16.2 16.3 16.4; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F16/$b.rules \
        planning/conlang/sound-changes/F16/proto.tsv > planning/conlang/sound-changes/F16/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F16/$b.rules \
        planning/conlang/sound-changes/F16/proto-grammar.tsv > planning/conlang/sound-changes/F16/$b.grammar.tsv
    done
