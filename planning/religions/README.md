# Religions: brief for fleshing out

This folder holds the results of Stage 13, the first distribution of religions, for whoever
writes the religions themselves (doctrine, practice, names, history). Read these first:

1. `planning/religions-brainstorm.md`: the ideas behind it, including how religion here
   differs from Earth's (allegiance rather than belief, powers fed by attention, conversion
   starving old powers).
2. `docs/lore/cosmology.md`: powers, the dead, afterlives, priests and sacrifice.
3. `docs/lore/cultures.md`: culture types with their religious notes.
4. `docs/reports/stage-13.md`: how the distribution was made and what came out.

## The data

`traditions.json` holds one entry per tradition, in three groups:

- **great** (80): traditions that spread beyond their homelands: 18 named ones at real places and 62 generated from a catalogue of kinds. Fields:
  - `kind`, `powers` (the role powers play, or null when it is not about powers), `mode` (how it spread), `note` (the seed idea);
  - `homeland` (lat, lon, where, the named place if any), `start_years_ago`;
  - `followers`, `regions_majority`, `regions_present`;
  - `homeland_language` (the Stage 12 family label), `liturgical_language` (whether it carries one);
  - `followers_in_homeland_family`, `language_families_reached`, `top_language_families`;
  - `by_continent`, `second_centres` (trading cities, missions, colonies), `denominations` (the caravan faith: six regional churches, each with seat and main language).
- **people** (32): the own ways of peoples with languages of their own, with a one-line
  seed (`kind`).
- **local** (15): the types of local tradition, with how many local traditions of each type
  there are and their followers.

`stats.json` has the totals.

## What to do with it

- **Names.** Give each spreading tradition a name, and a name in its liturgical language where
  it has one. Language families and proto-languages are in `planning/language-families/`;
  the conlang session can coin names from the right family.
- **Doctrine and practice.** For each spreading tradition: what it feeds (or, for the many not about powers, what it holds instead) and why, its afterlife
  aim, its organisation, its medium of practice, its ethics (see the axes in the
  brainstorm). Keep them varied: few are creeds with scriptures.
- **Relations.** Which traditions absorbed which local powers, which fought, where
  syncretic forms arose at the edges, and what became of starved powers.
- **Local types.** A short description of each of the 15 local types, with regional
  variants.
- **Other peoples.** Expand the one-line seeds for each people's ways.
- **Changes to the map.** To move a homeland, change a size or add a tradition, edit
  `GREAT` in `pipeline/worldgen/stages/s13_religions.py` (or ask for it). The labels on the map
  are placeholders until names exist.
