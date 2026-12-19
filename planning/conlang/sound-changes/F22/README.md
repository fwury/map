# Family 22 (Lamhankhē 1): branch sound changes

Source article: `encyclopedia/lore/languages/families/langfam-486n-0245e.md` (section "The branches").

- `proto.tsv`: Proto-22 core vocabulary.
- `extra.tsv`: pronouns, case forms, verb grades, numbers and learned-register words used in the examples.
- `22.N.rules`: ordered sound changes from Proto-22 to Proto-22.N (N = 1–5).
- `22.N.tsv`, `22.N.extra.tsv`: output of `sca.py` on `proto.tsv` and `extra.tsv`.

Regenerate:

    for b in 1 2 3 4 5; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F22/22.$b.rules planning/conlang/sound-changes/F22/proto.tsv > planning/conlang/sound-changes/F22/22.$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F22/22.$b.rules planning/conlang/sound-changes/F22/extra.tsv > planning/conlang/sound-changes/F22/22.$b.extra.tsv
    done
