# Family 42 (Alawankhē): branch sound changes

Source article: `encyclopedia/lore/languages/families/langfam-500n-0165e.md` (section "The branches").

- `proto.tsv`: Proto-42 core vocabulary.
- `extra.tsv`: pronouns, case and attention forms, numbers, colours and example words used in the examples.
- `42.N.rules`: ordered sound changes from Proto-42 to Proto-42.N (N = 1–2).
- `42.N.tsv`, `42.N.extra.tsv`: output of `sca.py` on `proto.tsv` and `extra.tsv`.

Regenerate:

    for b in 1 2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F42/42.$b.rules planning/conlang/sound-changes/F42/proto.tsv > planning/conlang/sound-changes/F42/42.$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F42/42.$b.rules planning/conlang/sound-changes/F42/extra.tsv > planning/conlang/sound-changes/F42/42.$b.extra.tsv
    done
    python3 planning/conlang/sca.py planning/conlang/sound-changes/F42/42.2.rules planning/conlang/sound-changes/F42/42.2.forms.tsv   # genitives and verb forms printed in the 42.2 section
