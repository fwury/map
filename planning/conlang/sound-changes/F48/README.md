# Family 48 (southwest Ēkudō lowland relics): branch sound changes

Inputs: `proto.tsv` (vocabulary, with nasal harmony already applied inside roots),
`gram.tsv` (person prefixes, aspect and evidential suffixes, pronouns, numerals).
Nasal harmony across morphemes is not modelled by the rules; the article applies each
branch's harmony by hand in its examples.

Rules: `48.1.rules` (Lowland group; glottal stop lost, labio-velars > labials, final oral
vowels lost); `48.2.rules` (Lowland group; palatalization, *p* > *f*, lenition, tone from the
voicing of the consonant before each vowel, first-syllable clusters, *kp gb* from *kʷ gʷ* and from stops
before a new *w*).

`proto-48.2-extra.tsv` holds inflected verbs and a few prefixes for 48.2; run it through `48.2.rules` to get
`48.2-extra.tsv`.

Outputs: `48.1.tsv`, `48.2.tsv`, `48.1-gram.tsv`, `48.2-gram.tsv`. Write-up in
`encyclopedia/lore/languages/families/langfam-127s-0792e.md`, section "The branches".
