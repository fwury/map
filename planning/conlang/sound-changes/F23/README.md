# Family 23 (Hittup 1): branch sound changes

Inputs:
- `proto.tsv`: Proto-23 vocabulary (from the family article).
- `gram.tsv`: Proto-23 grammatical morphemes, numerals and postpositions.

Rules (apply with `python3 planning/conlang/sca.py RULES LEXICON`):
- `23.1.rules`: Branch 23.1 (Northern, Core group; tone from breathy stops and voiceless nasals).
- `23.2.rules`: Branch 23.2 (Southern group; long-vowel chain shift, breathy stops > fricatives).
- `23.3.rules`: Branch 23.3 (Northern, Western group; palatalization, lenition, long nasal vowels).

Outputs: `23.1.tsv`, `23.2.tsv`, `23.3.tsv` (vocabulary) and `23.1-gram.tsv`, `23.2-gram.tsv`,
`23.3-gram.tsv` (grammatical morphemes). The write-up is in
`encyclopedia/lore/languages/families/langfam-146s-1321e.md`, section "The branches".
