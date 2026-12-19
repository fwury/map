# Family 31 (langfam-612n-1340e): branch sound changes

Major branches 31.1, 31.2 and 31.3. 31.2's epenthesis rule (a raw regex) does not apply across morpheme hyphens.

Generated with `planning/conlang/sca.py`. Re-run from the repository root:

    for b in 31.1 31.2 31.3; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F31/$b.rules \
          planning/conlang/sound-changes/F31/proto.tsv > planning/conlang/sound-changes/F31/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F31/$b.rules \
          planning/conlang/sound-changes/F31/forms.tsv > planning/conlang/sound-changes/F31/$b.forms.tsv
    done

| File | Contents |
|---|---|
| `proto.tsv` | Proto-Family 31 core vocabulary (from the family article) |
| `forms.tsv` | Pronouns, numerals, particles, affixes, loans and example phrases used in the branch sections |
| `N.M.rules` | Ordered sound changes for each major branch (31.1 31.2 31.3) |
| `N.M.tsv` | Branch forms of the core vocabulary (proto, branch form, gloss) |
| `N.M.forms.tsv` | Branch forms of `forms.tsv` |
