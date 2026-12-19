# Family 32 (Alakapkhē 2) sound changes

- `proto.tsv`: Proto-32 vocabulary (from `langfam-068s-0917e.md`), plus pronouns, case,
  layer, aspect and tense suffixes, numerals, some ideophones, the proto loans and a few
  hyphenated verb words added for the branch work.
- `32.1.rules`, `32.1.tsv`: Proto-32 to Proto-32.1 (southern rainforest). Note: ideophones
  were exempt from steps 3–4 (lenition and tonogenesis); the article says so, and ideophone
  forms in the .tsv (e.g. `tohhoh`) are therefore not used.
- `32.2.rules`, `32.2.tsv`: Proto-32 to Proto-32.2 (drier forest, farmers).

Hyphens are stripped, so `sïr-si-pi-ta-m` > 32.1 `sirsifitaŋ`.

Regenerate with:

    for b in 32.1 32.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F32/$b.rules \
        planning/conlang/sound-changes/F32/proto.tsv > planning/conlang/sound-changes/F32/$b.tsv
    done
