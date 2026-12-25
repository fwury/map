# How to write one state language

Work from `/home/user/map`. Read first: `planning/conlang/state-dictionaries/plan.md` (the approved plan). SD = `planning/conlang/state-dictionaries`,
LD = `planning/conlang/languages/Fnn` for your family (make it if missing). A finished older example of the readable file: `planning/conlang/languages/F03/3.1.1.md`.

## What has been dealt to you
- `SD/deal/CODE.tsv`: every meaning your language needs, with a decision: `inherit` (automatic: you write nothing), `drift` (another inherited root, whose old
  meaning shifted, now has this meaning), `coin` (compound or derived at home, or sound-imitating), `loan X` (from X; the lender's form is given or
  can be found with `python3 SD/tools/look.py BRANCH "meaning"`), `from file` (state religion etc.).
- `SD/deal/CODE.md`: pairs of meanings that share one word, and drift paths. Use at least two thirds of each list where they make sense; add your own.
- `SD/roots/Fnn.tsv`: the root bank. Roots marked `attested` are fixed in the family article. Roots marked `bank` were generated, so if one contradicts the article
  (pronouns, numbers, small words, grammar words above all), **the article wins**: put the right form in your choices file. Also reject, with a new root of the
  same style, any bank root that happens to resemble a real language's word for the same meaning.
You may overrule a deal where it is silly (a neighbour cannot lend what it does not have), but keep the overall shares near the dealt ones. Do not default to compounds.

## Steps
1. Read your family's article in `encyclopedia/lore/languages/families/` (`grep -lE "title: Family N\b"`): the proto-language and your branch in full; the sound-change files of
   your branch; the state data (`planning/conlang/state-languages.md` entries and `planning/polities/polities.json` for your states).
2. Write `LD/CODE.rules`: 6 to 14 ordered, natural sound laws from the branch language to today's local language (`sca.py` syntax, see the docstring in `planning/conlang/sca.py`), each with a comment. They must give the
   language a look and sound of its own, different from its family's other branches and from its neighbours. For the common form, keep distinctions that some states' standards need.
3. Write `LD/CODE.choices.tsv` (format in the docstring of `SD/tools/derive.py`). Stages matter: an old loan enters at `branch` and suffers the sound laws; a recent one is `late` and is adapted
   by hand to today's sounds. Give the origin in plain words, starting with one of: `inherited`, `drift`, `compound`, `derived`, `loan`, `imitative`, `unknown`; e.g. `loan from 14.1 (*tsoli), old`,
   `drift: once "table"`, `compound: iron + road`. Older words left in compounds may be worn down. Word classes follow YOUR language: if qualities are verbs, say `verb (stative)`; note gender, class, measure word or irregular forms where the grammar has them.
   In notes, mark `court`, `country`, `taboo`, `slang`, `learned`, `women's`, and say so when a word covers more or less than its English gloss. Real dictionaries have
   doublets, false friends, euphemisms and lost words; so should yours. Use `same` for shared words and `gap` where the people have no word (10 to 40 gaps).
   For meanings like "the main crop here", choose what the land really has and say what it is in the note. Add 30 to 80 extra words (`x1`...) this people needs and the list lacks.
   Existing roots that yield names for faiths: take the finished religion files listed for you, and give each religion's central terms a local word (loan-translation, loan, or its own), 15 to 25 for the state religion
   and 5 to 10 for each other faith named; its Retachiw names are the scholars' names and go in the note.
4. Run `python3 SD/tools/derive.py CODE` until nothing is unchosen, no warnings remain, homophones are few and believable (repair the awkward ones as real languages do), and the letter counts
   show only sounds the language has. Add `LD/CODE.rules` changes or rejected roots as needed.
5. State standards: for every state of your language, `LD/states/Snnn.rules` (first line a comment that contains CODE; 0 to 6 regular differences applied to today's common forms; the state whose
   speech is nearest may have none) and lines in `LD/CODE.states.tsv` (60 to 120 for a state far away or long separate, 25 to 60 for a close one; mostly offices, law, food, goods, faith, land words, a few surprising basic ones). Differences should fade across the map: neighbours
   share some of each other's features and words. Colonies keep some old words and borrow from the local peoples.
6. Write the readable file `LD/CODE.md` (for 3.1.1 extend the existing one): who speaks it, the dialect chain, whose speech each standard is based on and what others think of it; sounds, spelling and look; grammar in brief for
   names and sentences, worked out from the branch, with tables; the history of the vocabulary in layers with examples, best drifts and doublets; how this people's world shows in its words;
   naming section (5 to 10 place-name patterns with invented generic examples, worn endings, names from older peoples, given names, titles); a table per state with its sound rules and 15 of its words;
   ten sentences with gloss and translation and five proverbs, all built from dictionary words, correctly inflected (check every word by script against the dict file). Name no real place; do not name the states.

## Quality
- Think like a historical linguist: every form must follow from its origin, stage and the laws. No word may be there because it "sounds right" in English. No accidental look-alikes with the same meaning in a real language.
- Folk words for gods, ghosts and mana show folk belief. Railways, telegraphs, steamers and guns are new; name them as a people would who met them recently.
- Style: plain, simple English; short sentences; no dramatic tone, no filler, few dashes. No English proper names for peoples, places or faiths: use their own names. Earth comparisons only when true.
- Do not edit the encyclopedia, the root banks, the word list, tools or other languages' files. If you replace a bank root, list it in `LD/CODE.newroots.tsv` (id, meaning, new proto form, why) so that sister languages can follow.
- Generate long TSV files with care: write them in parts, use heredocs, check columns by script. Keep scratch files in your own subfolder of the scratchpad, named after CODE. Do not run git. Do not start other agents.
- `SD/coined-loans.tsv` lists words that finished languages borrowed in a form their writers had to invent. If your language or branch is a lender there, take the word into your dictionary in that form (or an older shape of it), or report why it cannot be so.
Report in at most 20 lines: counts, what you overruled, problems with the tools or the plan, anything the author must decide.
