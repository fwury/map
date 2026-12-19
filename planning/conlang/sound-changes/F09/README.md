# Family 9 (Gulikhē) sound changes

- `proto.tsv`: Proto-9 vocabulary (from `langfam-046n-1135e.md`), plus pronouns, particles,
  numerals and a few derived forms added for the branch work.
- `9.1.rules`, `9.1.tsv`: Proto-9 to Proto-9.1 (the homeland branch).
- `9.2.rules`, `9.2.tsv`: Proto-9 to Proto-9.2 (the western irrigators). The Western group's
  shared steps (initial glottal stop lost; ng > n) are at the top. Hyphens are stripped, so
  fused verb words can be derived by writing them as hyphenated proto sequences, e.g.
  `le-pu-kita-tee` > `lepukiraria`.

Regenerate with:

    for b in 9.1 9.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F09/$b.rules \
        planning/conlang/sound-changes/F09/proto.tsv > planning/conlang/sound-changes/F09/$b.tsv
    done
