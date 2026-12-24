# Family 5 sound changes

- `proto.tsv`: Proto-5 vocabulary (from `langfam-390s-1450w.md`), plus plurals, pronouns,
  particles and numerals added for the branch work.
- `5.1.rules`, `5.1.tsv`: Proto-5 to Proto-5.1 (the one major branch), full reconstruction.
- `5.2.rules`, `5.3.rules`, `5.4.rules` and their `.tsv`: short sketches of three small
  branches, used for the comparison table in the article (5.2 also for the note on that branch: vowel loss and lateral fricatives and affricates, spelled `lh zl tlh dzl`). The Southern group's shared
  steps are repeated at the top of 5.2 and 5.4.

Regenerate with:

    for b in 5.1 5.2 5.3 5.4; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F05/$b.rules \
        planning/conlang/sound-changes/F05/proto.tsv > planning/conlang/sound-changes/F05/$b.tsv
    done
