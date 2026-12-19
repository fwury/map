# Family 38 (langfam-082s-1375w): branch sound changes

Major branches 38.1 and 38.2. Both rules files first rewrite the proto digraph gh as ɣ (one sound), so that rules on h do not touch it; neither branch keeps ɣ in its output. Loans from Families 5 and 2 quoted in the article are cited by their source forms and were adapted by hand.

Generated with `planning/conlang/sca.py`. Re-run from the repository root:

    for b in 38.1 38.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F38/$b.rules \
          planning/conlang/sound-changes/F38/proto.tsv > planning/conlang/sound-changes/F38/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F38/$b.rules \
          planning/conlang/sound-changes/F38/forms.tsv > planning/conlang/sound-changes/F38/$b.forms.tsv
    done

| File | Contents |
|---|---|
| `proto.tsv` | Proto-Family 38 core vocabulary (from the family article) |
| `forms.tsv` | Pronouns, numerals, particles, affixes, loans and example phrases used in the branch sections |
| `N.M.rules` | Ordered sound changes for each major branch (38.1 38.2) |
| `N.M.tsv` | Branch forms of the core vocabulary (proto, branch form, gloss) |
| `N.M.forms.tsv` | Branch forms of `forms.tsv` |
