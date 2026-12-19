# Family 8 sound changes

Branch reconstructions for Family 8 (central Bēsadō grain farmers), used in
`encyclopedia/lore/languages/families/langfam-084n-0920w.md`, section "The branches".

| File | Contents |
|---|---|
| `proto.tsv` | Proto-8 core vocabulary (extracted from the article) |
| `proto-grammar.tsv` | Proto-8 pronouns, demonstratives, particles, postpositions and numbers (supplement) |
| `8.1.rules`, `8.1.tsv`, `8.1.grammar.tsv` | Branch 8.1: tone to stress, vowel harmony, lenition, apocope |
| `8.2.rules`, `8.2.tsv`, `8.2.grammar.tsv` | Branch 8.2: three tones kept; prenasalisation, h-loss and f > h, nasal vowels, contour tones |
| `8.3.rules`, `8.3.tsv`, `8.3.grammar.tsv` | Branch 8.3: mid/low merger, syncope, apocope, final fricatives |
| `8.4.rules`, `8.4.tsv`, `8.4.grammar.tsv` | Branch 8.4: high tone to vowel length, tone lost, stop shift (p t k > f θ x, b d g > p t k) |

Regenerate (8.2 output is NFC-normalised because rule 6 adds a combining tilde):

    for b in 8.1 8.2 8.3 8.4; do
      for l in proto proto-grammar; do
        out=planning/conlang/sound-changes/F08/$b$( [ $l = proto ] && echo .tsv || echo .grammar.tsv )
        python3 planning/conlang/sca.py planning/conlang/sound-changes/F08/$b.rules \
          planning/conlang/sound-changes/F08/$l.tsv \
          | python3 -c "import sys,unicodedata;sys.stdout.write(unicodedata.normalize('NFC',sys.stdin.read()))" > $out
      done
    done
