# Family 7: branch sound changes

Branch proto-languages for Family 7 (`langfam-428n-0576e`), written up in the article's
`## The branches` section.

| File | Contents |
|---|---|
| `proto.tsv` | Proto-7 core vocabulary, extracted from the article |
| `extra.tsv` | Proto-7 numerals, pronouns, kin and colour terms, loans, and the inflected words used in the branch example sentences |
| `7.1.rules` … `7.6.rules` | Ordered sound changes from Proto-7 to each major branch proto. Each file starts with a spelling step (digraphs to single symbols) and ends with a romanization step; these are not sound changes |
| `7.1.tsv` … `7.6.tsv` | SCA output for `proto.tsv` |
| `7.1.extra.tsv` … `7.6.extra.tsv` | SCA output for `extra.tsv` |

Subgroups: West (7.3, 7.6), South (7.4, 7.5, 7.7), Inner (7.1, 7.2). Shared group changes are
repeated at the top of each member's rules file and marked as shared.

Regenerate:

    for b in 7.1 7.2 7.3 7.4 7.5 7.6; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F07/$b.rules planning/conlang/sound-changes/F07/proto.tsv > planning/conlang/sound-changes/F07/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F07/$b.rules planning/conlang/sound-changes/F07/extra.tsv > planning/conlang/sound-changes/F07/$b.extra.tsv
    done

Hand-made (not SCA) forms in the article are marked there: the 7.2 replacement *irkhar* "eye",
the 7.4 article *su* (worn down from *sulu*), the 7.5 root-vowel aspect (entered in
`extra.tsv` as pre-7.5 forms whose root vowel already echoes the aspect), later loans and
branch-internal compounds.
