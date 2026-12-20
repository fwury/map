# Official languages of the states: plan

Goal: decide, for each of the 183 states, which language or languages it uses officially (or
that it has none), and why. Also note the lingua francas of the 45 patchwork zones. The
result feeds naming: each state's name and capital name will be coined in the language
chosen here.

## What "official" means here

Most states in this world are pre-modern. "Official language" is shorthand for the
language(s) the state actually works in, and these are often different from one another.
For each state, record each of these roles that applies:

| Role | Question |
|---|---|
| **Court** | What do the ruler and council speak among themselves? |
| **Chancery** | What are laws, charters, tax rolls and treaties written in? |
| **Law-courts** | What are cases heard in? (Sometimes the local language, through interpreters.) |
| **Army / fleet** | What are orders given in? |
| **Liturgy** | What does the state religion pray and read in? Only if it differs and matters to the state. |
| **Learning** | Retachiw, or a classical language, where the state keeps scholars. |
| **Trade / lingua franca** | What do markets and ports use between peoples? |
| **Recognised** | Languages of peoples with protected rights (a treaty, a federation, a charter). |

A state's entry names its **state language** (the one its name is coined in), then lists the
other roles only where they differ.

The language is given at sub-branch level where the data allows (e.g. "3.2.1"), with the
branch as a fallback. The languages are not yet named.

## Kinds of language regime (to keep the 183 diverse)

1. **One people, one tongue.** The court speaks the majority's language. Most common.
2. **Conquest elite.** The court speaks a minority language, the people another
   (Norman England, Manchu Qing). 50 states already have `court_language_differs`.
3. **Prestige of a fallen empire.** The chancery writes the claimed empire's court
   language, as an old form (Latin in medieval Europe, Classical Chinese in Korea and Japan).
4. **Two co-equal languages.** Dual kingdoms, federations of peoples (Belgium, Finland,
   the Polish–Lithuanian Commonwealth).
5. **Many recognised, one working.** Empires that let each province keep its own law-court
   language and use one tongue at the top (Persia's Aramaic, the Ottoman millets).
6. **Colonial.** Colonies, colonial provinces and trading posts use the metropole's language
   at the top, and a contact language or pidgin with the local people.
7. **Liturgical state.** Temple realms, temple-cities and monastic realms work in the
   language of their scriptures, which may be no one's mother tongue.
8. **Learned state.** A state that works in Retachiw, or puts it above its own tongue. Not used for now: no state governs in Retachiw. One academy state will add it as an official academic language when the states are planned in detail.
9. **Trade-language state.** Free ports, city-states and thalassocracies working in a
   lingua franca or a port pidgin (Sabir, Malay as trade language, Swahili).
10. **No official language.** Confederacies, tent confederations and chiefdoms that never
    write and negotiate by interpreters and go-betweens.
11. **Cross-species states.** States of one species ruling another, or mixed federations,
    where the languages cannot be shared physically (sign, scent, song). These need
    interpreter castes, pidgins in a shared channel, or a writing system both can read.
12. **Non-human states.** The species' own family, plus how it deals with human subjects or
    neighbours.

The final table will be checked against this list so that every kind appears where the
data supports it, and none is forced.

## What to get from the main session (in batches)

The main session holds the region-level data. Ask for one file per round, not many
messages.

**Round 1 (data).** One JSON with, per state and per zone:
- speakers by family, branch and sub-branch, with shares, for the whole state, its core
  (within 250 km of the seat) and each central city;
- peoples by subgroup, whole and core;
- for colonies, protectorates and vassals: the overlord's state language at sub-branch level;
- claimed fallen empires and their court language at branch level;
- the state religion's homeland and the language it came from;
- trade: ports, major routes, main partners;
- whether shares are before or after Stage 15's levelling;
- anything already decided about writing, scripts, literacy or academies.

**Round 2 (questions).** After a first draft, one message with the open questions
(for example, which states keep archives, which have scholars, where Retachiw is used,
what writing systems exist).

**Round 3 (hand-over).** The final table, so the main session can add a field to
`polities.json` if it wants one.

## Steps

1. Ask the main session for the round 1 data. While waiting, draft the rules below.
2. Write rules that turn the data into a first guess for each state (majority language
   of the core; court language; overlord; empire; religion; species).
3. Go through the states region by region (by hand or with helpers), adjusting the guesses
   with judgement and keeping the regime kinds diverse.
4. Round 2 questions to the main session; settle them.
5. Write `planning/conlang/state-languages.md` (a table and a short note per state) and a
   JSON version; push; notify the main session.
6. Zones: one line each on lingua francas and go-betweens.

## Constraints from the world

- Families are named by code until named; branches by codes from `families.json`.
- Retachiw was revived by the academies about 900 years ago and is regulated by academies on
  both continents: it is the learned language of scholars, not of any state's people.
- Non-vocal families cannot shift to spoken ones; cross-species states need go-betweens.
- Folk belief, not thaumaturgy, in how people talk about languages (a sacred tongue,
  a cursed tongue, the language of the dead).
