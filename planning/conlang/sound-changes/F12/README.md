# Family 12 sound changes

Branch reconstructions for `encyclopedia/lore/languages/families/langfam-366s-1352e.md` ("The branches").

- `proto.tsv`: Proto-12 core vocabulary (extracted from the article).
- `proto-extra.tsv`: numerals, pronouns, colours, loans and inflected forms.
- `proto-examples.tsv`: compounds and inflected forms used in the branch examples and new words.
- `12.N.rules`: ordered sound changes for each major branch (12.1 to 12.8).
- `12.N.tsv`, `12.N-extra.tsv`, `12.N-examples.tsv`: generated output (proto form, branch form, gloss).

Regenerate:

    for b in 1 2 3 4 5 6 7 8; do for f in proto proto-extra proto-examples; do
      out=12.$b$( [ $f = proto ] || echo -${f#proto-} ).tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F12/12.$b.rules \
        planning/conlang/sound-changes/F12/$f.tsv > planning/conlang/sound-changes/F12/$out
    done; done

All rules files share a first step that rewrites tones as letters after the vowel
(H high, L low, F falling, R rising); the tonal branches turn them back into accents at the end,
and 12.6 into tone numbers 1–7.
