# Family 46 sound changes

- `proto.tsv`: Proto-46 vocabulary (from `langfam-322n-0922w.md`), plus pronouns, generation
  markers, case and verb suffixes, numerals and the old loans, added for the branch work.
- `46.1.rules`, `46.1.tsv`: Proto-46 to Proto-46.1 (the southern uplands; pitch became stress).
- `46.2.rules`, `46.2.tsv`: Proto-46 to Proto-46.2 (irrigated shrubland beside Family 39).
  Step 1 (ṣ > sh) is the shared change of the Northern group.

The five small branches (46.3–46.7) have no rules files.

Regenerate with:

    for b in 46.1 46.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F46/$b.rules \
        planning/conlang/sound-changes/F46/proto.tsv > planning/conlang/sound-changes/F46/$b.tsv
    done
