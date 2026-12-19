# Family 30 (langfam-473n-1479e): branch sound changes

Major branches 30.1 and 30.2; tones are written as superscript digits, which the rules treat as ordinary characters. Loans from Family 3 quoted in the 30.2 section are not in proto.tsv: they keep their human shape and do not go through the rules.

Generated with `planning/conlang/sca.py`. Re-run from the repository root:

    for b in 30.1 30.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F30/$b.rules \
          planning/conlang/sound-changes/F30/proto.tsv > planning/conlang/sound-changes/F30/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F30/$b.rules \
          planning/conlang/sound-changes/F30/forms.tsv > planning/conlang/sound-changes/F30/$b.forms.tsv
    done

| File | Contents |
|---|---|
| `proto.tsv` | Proto-Family 30 core vocabulary (from the family article) |
| `forms.tsv` | Pronouns, numerals, particles, affixes, loans and example phrases used in the branch sections |
| `N.M.rules` | Ordered sound changes for each major branch (30.1 30.2) |
| `N.M.tsv` | Branch forms of the core vocabulary (proto, branch form, gloss) |
| `N.M.forms.tsv` | Branch forms of `forms.tsv` |
