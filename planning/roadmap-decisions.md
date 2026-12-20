# Roadmap decisions

Answers given while planning the next stages (settlements, species, languages,
polities). Nothing here is built yet; this records what was decided.

## Settlements
- Add a lower tier of places under 20,000 people (villages, way-stations, oases, camps).
- Routes later, as their own project: which routes are worth it, terrain-following
  pathing, not just lines between places.
- Hostile biomes still get some large towns, borderline cities of up to a few hundred
  thousand (magic lets them survive); not common.
- Magical biomes: a small settlement even where barely livable.

## Species
- The widespread, long-lived, never-in-cities forest people are the **Lamhankhē**.
- Push the larger non-human groups up until humans are about 70 % of all sapient beings.
- Native names for every group except Humans; no English words kept as search terms.
- Subspecies sections are temporary: leave them for the ethnolinguistic pass.

## Timeline
- Farming began ~30,000 years ago; first states ~25,000 years ago.
- The cataclysm ~20,000 years ago is the **Gnosiclysm** (Greek *gnōsis* "knowledge" +
  *klyzō* "to wash away"), replacing "the Great Punishment".
- Industrialisation came late because magic met most needs and development was stunted
  after the Gnosiclysm.

## Languages
- Scale: ~10 large families, 30–40 medium, 150–250 small families and isolates; all
  mapped, large and medium described in detail.
- Non-vocal communication (scent, light, drumming, sign, ultrasound, coupling) counts as
  language, with families of its own.
- Depth: family, branch, sub-branch where applicable (small families need less).
- Placeholder names for now; later, at least one lingua franca per family.

## Polities
- Bands and tribes are not drawn; chiefdoms and anything larger are polities.
- ~10–15 great powers, 60–120 mid-sized states, a few hundred small ones, with stateless
  areas between.
- Magic speeds communication and travel but is costly in mana (equations later), needs an
  existing link and advanced magic; most communication is still physical travel.
- Include major fallen empires across the long history.
- A few colonies of the larger imperial states: some city-sized (like Hong Kong or
  Qingdao), some larger; not a peak colonial era, since most empires expand over land.
- The culture palette (`docs/lore/cultures.md`) is only a diversity check: the map should
  have one plausible state for each of its 25 human culture types. It is not a design rule;
  every state is designed on its own.
- Non-human peoples follow their own articles, subgroup by subgroup
  (`pipeline/worldgen/species_politics.py`). Not every people has a state: small peoples
  never do, some live in assemblies, clans or lineages with no state above them (Nukhkhē,
  Dalkhē, Hittup), and some are stateless by nature (most Lamhankhē, Storm Mulpik).
  Each subgroup holds its article's share of the people, in the land that fits it best.
  States: the Gulikhē delta empire, a stilt-city kingdom and port principalities; Berkapkhē
  iron khanates and red cities; Nahkhē pearl houses and a lagoon kingdom; Hunkhē hunting
  kingdoms; Hirkhē forge principalities and pilgrim towns; Alakapkhē crown-towns; a Nukhkhē
  island commonwealth; an Alawankhē forest confederacy; a Talkhē grown city; a Hanëkhē basin
  realm; Mulpik martial orders. The Lamhankhē Lake Courts are a patchwork zone, not a state.

## Migration (Stage 15)
- The distributions of peoples, language families and religions are nudged to match the states: each
  state's core peoples and languages spread a little through its provinces, provincials
  move to the capital, and the colonial empires settle their colonies. No large-scale
  change: about 0.3 % of the world's people, 1.2 % of its speakers and 1.0 % of its
  faithful shift.

## Answers to the next-steps brainstorm (`next-steps.md`)
- **Order:** settlements → species → languages → **religions sketch** → polities →
  redistribution of species and languages → routes. Languages come before polities.
- **Language age:** the families on today's map come from roughly the last 9,000
  years; the earlier past survives as isolates, ruins and myths. The era table is drafted
  at the start of the languages phase.
- **Villages and way-stations:** about 8,000–15,000 mapped, shown only up close, no
  articles.
- **Polities:** a history simulation with pins as overrides; expect hand edits after.
- **Religions:** a light sketch of the major traditions after peoples and languages,
  before polities.
- **Dragons and ensouled vessels:** removed.
- **Map views:** only the present ("Today") layers are shown; the indigenous layers are
  working data, not a map view.
- **Standing Storm:** its cloud visual is removed (the place, its rain and its label stay).
- **New species (Phase 2):** Oruinkhē, Hartsapkhē (Khēhol); Hittup, Hemgawi, Lomep, Aruseli (other
  genera); the phenomenon Khēpils. Names coined by the conlang session from Retachiw roots
  (*tup* "hoof", *lop* "seal", *lom* "dream" are new). Gulikhē ~90M, Hunkhē ~45M, humans ~77 %.
- **Languages (Phase 3, Stage 12):** indigenous layer simulated over the last 9,000 years;
  peoples who live hidden among others (Tsutkhē, Oruinkhē, Hartsapkhē, Wimkhē, Lomep,
  Aruseli) speak their hosts' languages; Khēhol peoples keep their own only in their core.
  The era table is `planning/era-table.md`.
- **Religions (Phase 3b, Stage 13):** a distribution, not doctrine. Much more varied than Earth, with no dominant faith: 80 smaller spreading traditions (the caravan faith is largest at 6.5 %, with 6 denominations; the rest under 3 %), many about powers in varied roles and more not about powers. About 1,200 local
  traditions of 15 types and the own ways of other peoples. Named traditions spread
  from homelands at real places (bright springs, godfalls, Mirage Country, the Emptied
  Land, the farming hearths). Faith follows language loosely: cheaper within the homeland's
  family, much cheaper for trade and sea faiths. Brainstorm: `planning/religions-brainstorm.md`;
  brief: `planning/religions/`.
- **Polities (Phase 4, Stage 14):** sixth version, close to final for the map; no pins yet.
  - 183 states hold 58 % of people and 35 % of land; 45 zones hold 15 %.
  - States range from trading posts and city-states to empires of about 100M people.
  - Structures follow each state's situation: rump empires, temple realms, marches, federations of peoples, desert and highland kingdoms, and so on.
  - Three maritime empires (at most two per landmass) hold 4–7 colonies each, as trading posts, colonies and colonial provinces, plus overseas protectorates.
  - Every biome with at least 2M people has a state of its own.
  - The patchwork zones are written up as one entry each; the rest is stateless land.
  - State religions: every great tradition with 5M followers or more is favoured by at least one state, except two spread too thinly to lead any state (Traditions 41 and 42, the peace communes and name-forgetters); non-human states favour their own people's ways where most follow them. Most people's ways and local religions have no state, as their peoples have none.
  - Governance systems will come from `planning/governance-brainstorm.md`, fitted to each state.
  - 8 fallen empires, and cave and canopy realms on their own layer.
  - Data and brief: `planning/polities/`.
