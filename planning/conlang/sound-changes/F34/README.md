# Family 34 (langfam-070n-0098w): branch sound changes

Major branches 34.1 and 34.2; 34.3 is in the Smaller branches table only. High tone is the acute accent; the rules list toned vowels separately.

Generated with `planning/conlang/sca.py`. Re-run from the repository root:

    for b in 34.1 34.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F34/$b.rules \
          planning/conlang/sound-changes/F34/proto.tsv > planning/conlang/sound-changes/F34/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F34/$b.rules \
          planning/conlang/sound-changes/F34/forms.tsv > planning/conlang/sound-changes/F34/$b.forms.tsv
    done

| File | Contents |
|---|---|
| `proto.tsv` | Proto-Family 34 core vocabulary (from the family article) |
| `forms.tsv` | Pronouns, numerals, particles, affixes, loans and example phrases used in the branch sections |
| `N.M.rules` | Ordered sound changes for each major branch (34.1 34.2) |
| `N.M.tsv` | Branch forms of the core vocabulary (proto, branch form, gloss) |
| `N.M.forms.tsv` | Branch forms of `forms.tsv` |
