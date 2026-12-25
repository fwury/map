# Dictionaries for the state languages: plan

*Approved by the author on 2026-12-25 ("Start the pilot"). The pilot is written: 3.1.1, 7.1.1, 1.1.1 and 16.1.1, in `../languages/`. The other 105 languages wait for the author's view of the pilot.*

Goal: one government language for each of the 183 states, each with a dictionary large enough to name
its cities, land, offices and faith, and to write a sentence or a proverb. Second official languages come later.

## 1. How many languages there are

The 183 states use **109 local languages** (sub-branches such as 7.1.1) from 71 branches and 39 families.
78 are used by one state each; the other 31 are shared by 105 states (1.1.1, 2.1.1 and 5.1.1 by nine each).

So there are three levels, and most of a dictionary is written once:

| Level | What it is | How alike |
|---|---|---|
| **Family root bank** (39) | the old roots, coined once per family and carried down by its sound laws | cousins match by rule |
| **Local language** (109) | a chain of dialects, village to village | neighbours understand each other; the two ends may not |
| **State standard** (183) | the speech of one court or city, written down | see below |

**A standard is one dialect among many.** Each state's file says whose speech it is based on, who does not
speak that way, and where on the chain the state sits. Two states with the same local language get:

- 2 to 6 regular sound differences, chosen so that they fade gradually across the map between the two seats;
- 60 to 120 different words, mostly law, offices, food, trade goods and religion, and few of the basic ones;
- a few grammar habits (another future, another polite "you"), and usually different spelling.

| Two standards | Basic words the same or plainly alike | Understanding |
|---|---|---|
| same local language, neighbours | 95 % and more | free talk; they mock each other's accent |
| same local language, across a sea or a colony | 90 % | easy after a few days |
| same branch (7.1.1 and 7.1.2) | 75–88 % | with goodwill and slow speech |
| same family, other branch | 30–60 % | none, though merchants spot the likeness |

Nothing spreads a standard to a whole nation yet. Railways, printed papers and army service have
begun to, but only near them. Files therefore mark words that are used only at court or only in the country.

## 2. The word list

`wordlist.tsv` holds **1,289 meanings** (made by `build_wordlist.py`). Each has a domain, a tier, how easily it is borrowed, and
the condition under which it applies.

| Tier | Meanings | What it holds |
|---|---|---|
| Core | 467 | small words, numbers, people, kin, body, common verbs, sky, time, qualities, colours, directions |
| Land | 237 | water, high ground, open ground, coast, dry land, cold land, wet forest, fire mountains, settled land, and the small words that finish a place name |
| Everyday | 263 | plants, animals, farming, food, house, clothing, craft, trade, boats |
| Society | 168 | rule, war, learning, arts, life's turnings, virtues, the new things of the age |
| World | 74 | gods and remnants, mana wells, strong and thin ground, magic, the peoples, the lost civilisation |
| Faith | 68 | worship in general; the state religion from its own file; second faiths and household rites |
| Species | 12 | for non-human speakers: their extra senses, body, home and young |

**These are meanings, not words.** No language needs 1,289 words for them:

- **Parts of speech are the language's own.** "Big" may be a verb ("to be big"), a noun ("bigness") or an adjective. Some languages have
  only a handful of true adjectives; others have none.
- **One word may cover several meanings** (hand and arm, blue and green), and one meaning may need several words
  (elder and younger sibling, three kinds of "carry"). Each language gets its own pattern, chosen before any word.
- **Gaps are recorded.** A desert people has no word for "glacier", only a description or a borrowing. A gap is as telling as a word.
- Rows such as "the feared beast here" are filled from the state's own land.

**Size follows the state.** A language of a great power gets nearly all that applies (about 900 meanings, 650 to 700 separate words). A middle
one gets core, land, world, faith and half the rest (about 600 meanings). A small one gets about 400, with the land and the
faith always complete, because every town in every state will be named.

## 3. Where the words come from

Each word gets one origin: inherited, compounded or derived at home, borrowed (from whom, when), sound-imitating, or
unknown (left from an older people of the land). Each language is given a profile first, from its real neighbours and history.

| Profile | Basic words inherited | Whole dictionary inherited | Like |
|---|---|---|---|
| Sheltered | 95 % | 80 % | Icelandic |
| Ordinary | 90 % | 60 % | Russian |
| Heavy borrower | 80 % | 30 % | English, whose learned words are mostly French and Latin |
| Two-storey | 90 % | 45 % | Japanese and Persian: a home word and a learned word for the same thing, used on different occasions |
| Conquerors' court | 75 % | 50 % | a ruling people's language filled with its subjects' words for land and food |
| Home-coiner | 90 % | 75 % | Icelandic and Finnish purists: "iron road" for railway |
| Mixed | 60 % | 30 % | the grammar of one people and most of the nouns of another; two or three in the whole world |

**Rules for borrowing**
1. The lender must have been there: a neighbour, an overlord, a fallen empire, a faith, a sea trade or an older people of the land.
2. **Each loan comes in at a date** and passes through every sound change after it. The same word borrowed twice gives two words, as
   English has *chief* and *chef*.
3. Lenders lend what they were known for: herders lend beasts, conquerors law, sailors harbours, older peoples plants and place names.
4. Even basic words can be lost. English took "they" and "sky" from Norse. Every language loses a few this way, never the same ones.
5. Wandering words (a new grain, a drug, a machine) travel along the trade routes and change as they go, so a map of
   the word for "tea" or "coin" shows the roads.
6. *Retachiw* supplies learned words where there are academies. It is never the main lender of a whole language.

**Meanings drift.** `drift.tsv` lists 90 paths, most with a real case (Latin "enemy" and "guest" from one root; "stable hand" to "marshal") and
nine that belong to this world: *feed a power* to "remember", *eclipse* to "bad debt", *thin ground* to "false".
Each language gets 40 to 80 drifts, and about a fifth of its cousins' shared roots end up meaning different things.
No path is used by more than a tenth of the languages unless it is common on Earth too.

## 4. Names of places

Place names are the first use, so each dictionary ends with a short naming section:

- 5 to 10 **patterns** of its own: "river big", "big-river-at", "people of X", "where the ox drowned", one bare word;
- the usual endings, and what they have **worn down** to (as *-tūn* became English *-ton*);
- a stock of **older names** nobody can explain, from the peoples before, in those peoples' sounds;
- what each people names after: some use the land, some the founder, some a vow, an event, a saint or a joke;
- names kept from a conqueror, and pairs where two peoples use different names for one river.

## 5. Keeping them different

Learned from the audit (`audit-2026-12.md`): separate writers repeat each other. So this time the choices that make a language
different are dealt out by script **before** anyone writes:

- the roots, generated from each family's own sounds;
- the borrowing profile, the lenders and the share from each;
- which meanings share a word, which paths of drift, which place-name patterns;
- the part-of-speech system, already fixed by each family's grammar.

After each batch a script checks:

- unrelated languages match no more than chance, apart from recorded loans;
- related ones match by rule and as closely as the table in section 1 says;
- no drift, shared meaning or naming pattern is overused;
- every word obeys its language's sounds, and every loan exists in the lender;
- no accidental copy of a real word with the same meaning.

## 6. What each language's file contains

`languages/Fnn/<code>.md` (readable) and `.tsv` (data), in the pattern already used for 3.1.1:

1. Who speaks it, where on the chain, whose speech the standard is.
2. Sounds and spelling; the look of the language.
3. Grammar in brief, only what a name or a sentence needs, worked out from its branch.
4. History of the vocabulary: the layers, with examples.
5. The dictionary: word, word class, meanings, origin, notes (court, country, taboo, slang).
6. Faith: the religion's own terms in this language, matched to its approved *Retachiw* names.
7. Naming section.
8. For each state: the standard, and how it differs.
9. Ten sentences and five proverbs, as a test that the dictionary works.

## 7. Order of work

1. **Family root banks.** The branch languages have about 100 to 200 words each now, so most roots must be added at family level and run
   through the sound laws. Seven branches with no sound laws yet need them first: 8.8, 32.3, 56.2, 60.2, 73.1, 113.1 and 128.2.
2. **Pilot of four**, which together test the whole method:

   | Language | States | Tests |
   |---|---|---|
   | 3.1.1 | 1, 18, 89, 90 | an existing draft of about 330 words brought up to the full list; approved names do not change |
   | 7.1.1 | 6, 58, 122, 129, 179 | a heavy borrower with colonies overseas |
   | 1.1.1 | nine | a long dialect chain and many standards |
   | 16.1.1 | five Hirkhē states | a non-human people |

3. The rest, **lenders before borrowers**, in regional batches of six to eight languages, so that neighbours are built together.
4. Whole-world check, then the second official languages.

All drafts go to `planning/conlang/` for the author. Names enter `encyclopedia/` only with approval.

## 8. Limits kept from earlier decisions

- No state has *Retachiw* as its government language.
- Families 3, 6, 8, 14 and 30 keep their sounds, and all approved religion names stay.
- Where the state data still names a placeholder tradition, the faith words follow the finished religions and their map
  (`religions/distribution.md`), checked state by state.
- Common people's words for gods, ghosts and mana show folk belief, not the academies' theory.
- Railways, telegraphs, steamers and guns exist but are new and uneven, so their names are recent: borrowed, coined or mocking.
