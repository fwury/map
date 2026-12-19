# Family 2: branch sound changes

Files for the branch proto-languages of Family 2 (`encyclopedia/lore/languages/families/langfam-009s-1129w.md`, section *The branches*).

| File | What it is |
|---|---|
| `proto.tsv` | Proto-Family 2 core vocabulary, extracted from the article |
| `grammar.tsv` | Extra proto forms: plurals, object and possessor forms, class pronouns, pronouns, particles, verb forms for the example sentences, compounds coined in single branches, and the early loans (Nukhkhē; Proto-Western loans from pre-Family 38) |
| `2.1.rules` … `2.7.rules` | Ordered sound changes from Proto-Family 2 to each major branch proto |
| `2.N.tsv` | `proto.tsv` run through `2.N.rules` (proto form, branch form, meaning) |
| `2.N.grammar.tsv` | `grammar.tsv` run through `2.N.rules` |

Regenerate with:

    for b in 2.1 2.2 2.3 2.4 2.5 2.6 2.7; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F02/$b.rules planning/conlang/sound-changes/F02/proto.tsv > planning/conlang/sound-changes/F02/$b.tsv
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F02/$b.rules planning/conlang/sound-changes/F02/grammar.tsv > planning/conlang/sound-changes/F02/$b.grammar.tsv
    done

Branch looks, in brief:
- **2.1** (Core): conservative grammar; implosives ɓ ɗ; a third (mid) tone after voiced consonants; k > c before front vowels.
- **2.2** (Southern): tone lost; no fricatives (f > p, s > ṯ); five vowels; first-syllable stress and syncope; retroflexes from r + dental; verb–subject–object.
- **2.3** (Far Southern): tone lost; chain shift (p t k > f θ x, b d g > p t k, mb nd ŋg > b d g); rounding harmony; general plural *-lɔ*; trace evidential.
- **2.4** (Far Southern): tone lost; umlaut before *-i*; uvular q; suffix vowels lost, classes become final consonants; plurals and perfective by vowel change.
- **2.5** (Western): three vowels; syncope after high tone makes clusters; ergative from the passive.
- **2.6** (Western, Island): all suffixes lost; monosyllables with falling tones and final -p -t -k -m -n -ŋ -l; isolating, object by "take", classifiers.
- **2.7** (Western, Island): tone lost; no voiceless stops; four vowels; b > v; suffixes fused; verb–object–subject with a class-agreeing subject marker.
