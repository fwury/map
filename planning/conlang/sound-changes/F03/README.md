# Family 3 (langfam-434n-1542e): branch sound changes

Generated with `planning/conlang/sca.py`. Re-run from the repository root:

    for b in 3.1 3.2 3.3 3.4 3.6 3.7; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F03/$b.rules \
          planning/conlang/sound-changes/F03/proto.tsv > planning/conlang/sound-changes/F03/$b.tsv
    done
    python3 planning/conlang/sca.py planning/conlang/sound-changes/F03/3.5.rules \
        planning/conlang/sound-changes/F03/proto-3.5.tsv > planning/conlang/sound-changes/F03/3.5.tsv
    for b in 3.1 3.2 3.3 3.4 3.5 3.6 3.7; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F03/$b.rules \
          planning/conlang/sound-changes/F03/forms.tsv > planning/conlang/sound-changes/F03/$b.forms.tsv
    done

| File | Contents |
|---|---|
| `proto.tsv` | Proto-Family 3 core vocabulary (from the family article) |
| `proto-3.5.tsv` | The same, with the possessive prefixes that froze into 3.5's noun classes written on the nouns (joined by `=`) |
| `forms.tsv` | Numerals, pronouns, loans, compounds and prefixed verb forms used in the article's examples |
| `3.N.rules` | Ordered sound changes for each major branch (3.1–3.7); southern branches start with the shared Proto-Southern (and Western Southern / Eastern Isles) changes |
| `3.N.tsv` | Branch forms of the core vocabulary (proto, branch form, gloss) |
| `3.N.forms.tsv` | Branch forms of `forms.tsv` |

Notes:
- 3.6's borrowed clause-chain markers *-pa* and *-my* entered after its spirantization rule, so the
  article quotes *fasa-pa*, not the *fasa-ɸa* that `3.6.forms.tsv` gives.
- 3.4 compounds in `3.4.forms.tsv` are not meaningful (its tone rule applies to whole words);
  the article does not quote them.
- 3.8 has no rules file; it is in the Smaller branches table only.
