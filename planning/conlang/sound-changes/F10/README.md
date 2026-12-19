# Family 10 sound changes

Branch reconstructions for Family 10 (`encyclopedia/lore/languages/families/langfam-264n-0991e.md`, section "The branches").

- `proto.tsv` — the proto vocabulary (extracted from the article).
- `grammar.tsv` — pronouns, prepositions, numerals, colours, Hapkap loans and sample verb forms, with hyphens at morpheme boundaries.
- `10.N.rules` — ordered sound changes for each major branch (10.1–10.9). Each file starts with the same spelling step that rewrites proto *h* and *'* as breathy (ä…) and creaky (ã…) vowels and aspirates as P T C K Q.
- `10.N.tsv` — `proto.tsv` run through the branch rules.
- `10.N.grammar.tsv` — `grammar.tsv` run through the branch rules.

Regenerate with:

    for b in 1 2 3 4 5 6 7 8 9; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F10/10.$b.rules planning/conlang/sound-changes/F10/proto.tsv > planning/conlang/sound-changes/F10/10.$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F10/10.$b.rules planning/conlang/sound-changes/F10/grammar.tsv > planning/conlang/sound-changes/F10/10.$b.grammar.tsv
    done

Notes: 10.2 output keeps hyphens where the old prefixes were; the article writes them as separate words. In 10.8 the article splits the prefix cluster off as a second-position clitic (`wo-su-gwele` is written `=wosu gwele`).
