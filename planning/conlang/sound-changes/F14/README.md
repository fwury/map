# Family 14 (langfam-443n-1188e): branch sound changes

Major branches 14.1 and 14.2; the other twelve branches are in the article's Smaller branches table only and have no rules files.

Generated with `planning/conlang/sca.py`. Re-run from the repository root:

    for b in 14.1 14.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F14/$b.rules \
          planning/conlang/sound-changes/F14/proto.tsv > planning/conlang/sound-changes/F14/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F14/$b.rules \
          planning/conlang/sound-changes/F14/forms.tsv > planning/conlang/sound-changes/F14/$b.forms.tsv
    done

| File | Contents |
|---|---|
| `proto.tsv` | Proto-Family 14 core vocabulary (from the family article) |
| `forms.tsv` | Pronouns, numerals, particles, affixes, loans and example phrases used in the branch sections |
| `N.M.rules` | Ordered sound changes for each major branch (14.1 14.2) |
| `N.M.tsv` | Branch forms of the core vocabulary (proto, branch form, gloss) |
| `N.M.forms.tsv` | Branch forms of `forms.tsv` |
