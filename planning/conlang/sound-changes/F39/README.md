# Family 39 sound changes

- `proto.tsv`: Proto-39 vocabulary (from `langfam-290n-0901w.md`), plus case, aspect, evidential
  and person suffixes, pronouns, numerals and the enduring stem, added for the branch work.
- `39.1.rules`, `39.1.tsv`: Proto-39 to Proto-39.1 (the centre, the most conservative).
- `39.2.rules`, `39.2.tsv`: Proto-39 to Proto-39.2 (the east, beside Family 15). Step 1
  (þ ð > s z) is the shared change of the Northeastern group.

The five small branches (39.3–39.7) have no rules files.

Regenerate with:

    for b in 39.1 39.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F39/$b.rules \
        planning/conlang/sound-changes/F39/proto.tsv > planning/conlang/sound-changes/F39/$b.tsv
    done
