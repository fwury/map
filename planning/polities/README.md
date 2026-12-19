# Polities: data and brief

Results of Stage 14 (`pipeline/worldgen/stages/s14_polities.py`), for writing up the polities. The report is `docs/reports/stage-14.md`; the brainstorm is `planning/polities-brainstorm.md`.

Files (per-region lists removed; the full data is in `build/stages/s14/`):
- `polities.json`: 681 polities. Each has a code, tier, structure, government, population, area, where, capital kind, central cities, seat, state and majority language, state religion and policy, peoples, special feature, goods it is known for, founding age, fallen empires it claims, and relations (neighbours, vassals and tributaries, rival, overlord).
- `empires.json`: 8 fallen empires, with rise and fall dates, cause of fall, court language and successors.
- `realms.json`: 10 realms below or above the surface, with the states they lie under or over.
- `stats.json`: counts.

## Brief

When fleshing a polity out, keep its structure, size, government and special feature, and give it:
- a name in its state language (ask the conlang session), and its capital's name;
- a short history tied to its fallen empire, if it claims one, and its founding age;
- how its special feature works in daily life, and how it deals with the powers in its land;
- its rival and overlord, if any, and why.

Labels such as "Polity 6" and "Family 4" are placeholders until names exist.
