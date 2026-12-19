# Family 1 (langfam-461n-0234e): branch sound changes

- `proto.tsv`: Proto-1 core vocabulary (from the family article).
- `grammar.tsv`: Proto-1 pronouns, inflected forms and phrase combinations used in the branch examples.
- `1.1.rules` … `1.6.rules`: ordered sound changes from Proto-1 to each major branch proto.
- `1.N.tsv`: branch forms of `proto.tsv`; `1.N.grammar.tsv`: branch forms of `grammar.tsv`.

Regenerate with:

    for b in 1.1 1.2 1.3 1.4 1.5 1.6; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F01/$b.rules planning/conlang/sound-changes/F01/proto.tsv > planning/conlang/sound-changes/F01/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F01/$b.rules planning/conlang/sound-changes/F01/grammar.tsv > planning/conlang/sound-changes/F01/$b.grammar.tsv
    done

The write-up is the `## The branches` section of
`encyclopedia/lore/languages/families/langfam-461n-0234e.md`.
