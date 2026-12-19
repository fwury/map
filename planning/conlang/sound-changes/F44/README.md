# Family 44 sound changes

- `proto.tsv`: Proto-44 vocabulary (from `langfam-359s-1416w.md`), plus pronouns, verb endings,
  past stems, noun forms, prepositions and numerals, added for the branch work.
- `44.1.rules`, `44.1.tsv`: Proto-44 to Proto-44.1 (north of the homeland). Step 1 (hw > f)
  is the shared change of the Northern group.
- `44.2.rules`, `44.2.tsv`: Proto-44 to Proto-44.2 (the homeland hills, the most conservative).

The five small branches (44.3–44.7) have no rules files.

Regenerate with:

    for b in 44.1 44.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F44/$b.rules \
        planning/conlang/sound-changes/F44/proto.tsv > planning/conlang/sound-changes/F44/$b.tsv
    done
