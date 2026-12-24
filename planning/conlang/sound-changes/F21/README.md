# Family 21 (Alakapkhē 1) sound changes

- `proto.tsv`: Proto-21 vocabulary (from `langfam-007s-0980e.md`), plus pronouns, numerals,
  layer and aspect suffixes, prepositions, colour and light words, the two proto loans and a
  few hyphenated verb words added for the branch work.
- `21.1.rules`, `21.1.tsv`: Proto-21 to Proto-21.1 (western deck and dry forest). Starts with
  the Western group's shared step (h lost).
- `21.2.rules`, `21.2.tsv`: Proto-21 to Proto-21.2 (the homeland deck). Starts with the Eastern
  group's shared steps (k > č before front vowels; h lost between vowels).
- `21.3.rules`, `21.3.tsv`: Proto-21 to Proto-21.3 (northwestern rainforest). Starts with the
  Northern group's shared steps (w lost before o, u; s > š before i).
- `21.4.rules`, `21.4.tsv`: Proto-21 to Proto-21.4 (northern hills). Northern group steps first.
- `21.5.rules`, `21.5.tsv`: Proto-21 to Proto-21.5 (far western rainforest). Western group step first.
- `21.6.rules`, `21.6.tsv`: Proto-21 to Proto-21.6 (southeastern deck). Eastern group steps first.

Hyphens are stripped, so fused verb words can be derived by writing them as hyphenated
proto sequences, e.g. `wìra-ɗòmù-tá` > 21.6 `wìraɗòmǔt`.

Regenerate with:

    for b in 21.1 21.2 21.3 21.4 21.5 21.6; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F21/$b.rules \
        planning/conlang/sound-changes/F21/proto.tsv > planning/conlang/sound-changes/F21/$b.tsv
    done

`21.4.forms.tsv` holds the prefixed and suffixed 21.4 words printed in the article; `+` marks the end of a
subject prefix, which the vowel harmony needs. Run it with
`python3 planning/conlang/sca.py planning/conlang/sound-changes/F21/21.4.rules planning/conlang/sound-changes/F21/21.4.forms.tsv`.
