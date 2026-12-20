# Polities: data and brief

Results of Stage 14 (`pipeline/worldgen/stages/s14_polities.py`), for writing up the polities. The report is `docs/reports/stage-14.md`; the brainstorm is `planning/polities-brainstorm.md`.

The world has three kinds of land: about 180 states (including colonies, trading posts and city-states), 45 patchwork zones of many small polities, and stateless land (bands, clans, villages, wilderness), which needs no entries of its own.

Files (per-region lists removed; the full data is in `build/stages/s14/`):
- `polities.json`: the states. Each has a code, tier, structure, government (a placeholder; see `planning/governance-brainstorm.md`), population, area, where, capital kind, central cities, seat, state and majority language, state religion and policy, peoples, a special feature (some repeat), goods it is known for, founding age, fallen empires it claims, and relations.
- `zones.json`: the patchwork zones. Each has a kind, population, area, roughly how many small polities it holds, main towns, language families, main traditions, peoples, a feature, the states it borders and the fallen empires it lay in.
- `empires.json`: 8 fallen empires, with rise and fall dates, cause of fall, court language and successors.
- `realms.json`: 10 realms below or above the surface, with the states they lie under or over.
- `cultures.json`: the 25 human culture types of the culture palette (`docs/lore/cultures.md`), with their politics, people, how much of each lies in states, zones and stateless land, and the structures found there. Each state also names its main culture type. The palette is only a diversity check (one plausible state for each kind of society); it is not a design rule.
- `subgroups.json`: the non-human peoples by subgroup (from their articles in `encyclopedia/peoples/species/`), with each subgroup's political form, population, states and how much of it lives in its own states, other states and zones. A state of a non-human subgroup names it in its `subgroup` field.
- **State languages are decided in `planning/conlang/state-languages.md` (and `.json`, with a sub-branch per state).** It supersedes the `state_language` and `majority_language` fields of `polities.json`, which were picked before Stage 15's levelling.
- `state-languages-data.json`: for choosing official languages: each state's and zone's language mix (family, branch, sub-branch) for the whole state, its core and its central cities; its peoples and non-human subgroups; its overlord and settlers; the court languages of the empires it claims; its state religion's homeland; and its ports and trade towns. Made by `python -m worldgen.polity_language_data`; notes inside.
- `stats.json`: counts.

## Brief

Every state is designed on its own. Its culture type is a rough hint at most. When fleshing out a **state**, keep its structure, size and special feature (the government is a placeholder), and give it:
- a name in its state language (ask the conlang session), and its capital's name;
- a short history tied to its fallen empire, if it claims one, and its founding age;
- how its special feature works in daily life, and how it deals with the powers in its land;
- its rival and overlord, if any, and why.

When fleshing out a **zone**, write it as one entry: what kind of patchwork it is, how its feature holds it together or keeps it apart, two or three of its notable small polities, and how the bordering states see it. Other small polities can be invented later as needed.

Labels such as "Polity 6", "Zone 3" and "Family 4" are placeholders until names exist.
