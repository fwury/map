# Family 3 present-day languages (drafts for Polity 1)

Drafts for the author's review: the Old Court tongue and the three 3.1 languages of Polity 1,
built so that the state's names can be coined later. **No names are coined here** for the
state, its cities or its features; the languages and their lexicons come first. Language
names are codes or English placeholders until the naming session.

## Files

| File | What it is |
|---|---|
| `lexicon.tsv` | The shared root lexicon: 326 roots in Proto-3 / Old Court form, with gloss, domain and source (`art` = in the family article, `tsv` = in `sound-changes/F03`, `new` = coined here). Every root obeys Proto-3 shape and harmony |
| `forms.tsv` | Grammatical forms (articles, possessives, participles, plurals) and old fused place names, used to check the grammar and the worn forms |
| `old-court.md` | The Old Court tongue: sounds, spelling (with a proposal for the Canon hand), grammar for titles and names, edict and Canon formulae, and how its words appear in later names |
| `3.1.1.md` | 3.1.1, the court and core language: sound changes, sounds, spelling, stress, grammar for naming, 24 worked name patterns, worn against learned names, and the full naming lexicon by domain |
| `3.1.1.rules` | Ordered sound changes Proto-3.1 > 3.1.1 (applied after `sound-changes/F03/3.1.rules`) |
| `3.1.2-3.1.3.md` | Sketches of 3.1.2 (north) and 3.1.3 (south): sound changes, look, grammar and word differences, name patterns, comparison table |
| `3.1.2.rules`, `3.1.3.rules` | Their sound changes from Proto-3.1 |
| `3.1.tsv`, `3.1.forms.tsv` | Generated: the lexicon and forms in Proto-3.1 |
| `3.1.1.tsv`, `3.1.2.tsv`, `3.1.3.tsv` | Generated: the lexicon in each language (Proto-3 form, language form, gloss) |
| `3.1.1.forms.tsv`, `3.1.2.forms.tsv`, `3.1.3.forms.tsv` | Generated: `forms.tsv` in each language |
| `retachiw-adaptation.md` | How the academies write these names in Retachiw, with 14 worked examples |
| `build.sh` | Regenerates every `.tsv` above |

## Regenerating the word lists

From the repository root:

    bash planning/conlang/languages/F03/build.sh

This runs `planning/conlang/sca.py` over `lexicon.tsv` and `forms.tsv`: first the Proto-3.1
rules (`planning/conlang/sound-changes/F03/3.1.rules`) alone, then those rules followed by
each language's own rules. The concatenation is done by hand because sca.py reads one rules
file; the equivalent single command is, for example:

    cat planning/conlang/sound-changes/F03/3.1.rules planning/conlang/languages/F03/3.1.1.rules > /tmp/3.1.1.combined
    python3 planning/conlang/sca.py /tmp/3.1.1.combined planning/conlang/languages/F03/lexicon.tsv

Add `--trace` to see each rule fire. Notes for editing:
- sca.py resolves categories when it applies a rule, so the *last* definition of a category
  in the combined file wins. The language files redefine `V` with the same vowels as 3.1
  (3.1.1 adds the length mark `ː`), which does not change 3.1's results.
- A hyphen is a morpheme boundary: rules needing a vowel on each side do not cross it. Write
  old fused names without hyphens, transparent compounds and affixed forms with them.
- Inputs must be lower case (sca.py's categories are lower case).

## Naming convention for later articles

When the names are coined, articles follow the author's convention:

- **Title**: the English form, built from the conlanged specific plus an English generic,
  e.g. "Mount Khanorsipat". Where the local name is a genitive ("sea of X"), the title is
  "Sea of X", e.g. "Sea of Chittamura". Other forms (the full local name, the learned Old
  Court spelling, the Retachiw form) go in the aliases.
- **Opening line**: the English name in bold, then the local name with its gloss, then the
  Retachiw form:

  > The **Bay of Qwerty** ([[Local language]]: **Tala Qwertyan**, "bay of [[Qwerty]]";
  > [[Retachiw]]: **…**) …

- For Family 3 names in particular:
  - possessive names ("lake of the founder", *Y-Nyr Se-Tegyr*) take the "X of Y" title;
  - phrase names ("river great", *Sa-Qah Soh*) take "Specific + generic" ("Soh River");
  - a place with both a worn and a learned form (*Tarah* / *Taqaxa*) should give both, one
    as the title and one as an alias. The suggestion in `3.1.1.md` §6 is the worn form as
    the title.

## Open choices for the author

- The colour system (`3.1.1.md`, `lexicon.tsv`): six basic colour words, white/clean
  (*iłek*), black (*qoru*), red (*mıłaq*), yellow (*tsöle*), green (*nöwü*) and violet
  (*qıłma*), with blue covered by violet and the sky's colour said as "sky-coloured". Violet
  is a basic term because the meadows' plants are violet-leaved.
- "White" and "clean, pure" are one word (*iłek*), so the Clean Table is in plain words "the
  white table", which matches the white empty bowl of the proposed state symbols.
- The Canon hand as a syllabary with a "bright stroke" for front harmony is a proposal; the
  script is not yet described anywhere else.
- Homophones produced by the rules: 3.1.1 *pey* (earth; seven, already merged in Proto-3.1)
  and *syhr* (wind; 144); 3.1.3 has ten such pairs.
