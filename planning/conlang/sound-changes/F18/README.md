# Family 18 (northeast Ēkudō grain farmers): branch sound changes

Source article: `encyclopedia/lore/languages/families/langfam-434n-1217e.md` (section "The branches").

- `proto.tsv`: Proto-18 core vocabulary.
- `extra.tsv`: pronouns, endings, switch-reference markers, body-count numbers, kin and colour terms and example words used in the examples.
- `18.N.rules`: ordered sound changes from Proto-18 to Proto-18.N (N = 1–3).
- `18.N.tsv`, `18.N.extra.tsv`: output of `sca.py` on `proto.tsv` and `extra.tsv`.

Regenerate:

    for b in 1 2 3; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F18/18.$b.rules planning/conlang/sound-changes/F18/proto.tsv > planning/conlang/sound-changes/F18/18.$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F18/18.$b.rules planning/conlang/sound-changes/F18/extra.tsv > planning/conlang/sound-changes/F18/18.$b.extra.tsv
    done
    python3 planning/conlang/sca.py planning/conlang/sound-changes/F18/18.2.rules planning/conlang/sound-changes/F18/18.2.forms.tsv   # inflected forms and compounds printed in the 18.2 section
