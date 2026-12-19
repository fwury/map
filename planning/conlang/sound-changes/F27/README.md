# Family 27 sound changes

- `proto.tsv`: Proto-27 vocabulary (from `langfam-364s-1178w.md`), plus kin terms, pronouns,
  case and verb endings, avoidance words and the Galkhē loans, added for the branch work.
- `27.1.rules`, `27.1.tsv`: Proto-27 to Proto-27.1 (southeast coast).
- `27.2.rules`, `27.2.tsv`: Proto-27 to Proto-27.2 (west, beside Family 29).
- `27.3.rules`, `27.3.tsv`: Proto-27 to Proto-27.3 (southern taiga, beside the Gawikhē).
  Steps 1–2 of 27.1 and 27.3 are the shared changes of the Southern and Eastern groups.

The small branch 27.4 has no rules file.

Regenerate with:

    for b in 27.1 27.2 27.3; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F27/$b.rules \
        planning/conlang/sound-changes/F27/proto.tsv > planning/conlang/sound-changes/F27/$b.tsv
    done
