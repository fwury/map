# Family 25 (south Ēkudō resettlers) sound changes

- `proto.tsv`: Proto-25 vocabulary (from `langfam-038s-1026e.md`), plus case, verb and person
  suffixes, pronouns, numerals, colours, the proto loans and a few hyphenated phrases added
  for the branch work.
- `25.1.rules`, `25.1.tsv`: Proto-25 to Proto-25.1 (western hill forest). Step 2
  (spirantisation) is shared with the Highland West group (25.9, 25.11).
- `25.2.rules`, `25.2.tsv`: Proto-25 to Proto-25.2 (eastern dry forest). Step 1 (glottal stop
  split off the glottalised sonorants) is shared with the East group.
- `25.3.rules`, `25.3.tsv`: Proto-25 to Proto-25.3 (the floor beneath the canopy). Step 1
  (implosives) is shared with 25.7.

Hyphens are stripped; final-consonant rules apply only at the end of the whole word, so
`teŋ-dap-ŋa` > 25.3 `teŋdapŋa` but `teŋ-dap` > `teŋdá`.

Regenerate with:

    for b in 25.1 25.2 25.3; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F25/$b.rules \
        planning/conlang/sound-changes/F25/proto.tsv > planning/conlang/sound-changes/F25/$b.tsv
    done
