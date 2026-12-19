# Next steps: brainstorm

A plan for the six phases that come after the physical world, in the order you set:

1. Redistribute settlements
2. Distribute species (no subspecies yet)
3. Distribute languages (indigenous layer)
4. Distribute polities (present day, plus fallen empires)
5. Redistribute species and languages under the polities
6. Long-distance routes (trade routes, imperial roads, sea lanes)

After these come the ethnolinguistic split of each species, religions, and the
open-ended brainstorming you mentioned (perhaps in Claude chat).

Nothing here is built. Decisions already made are in `roadmap-decisions.md`; the agreed
species plan is in `species-distribution-plan.md`. Where this plan disagrees with an
idea of yours, it says so and why.

---

## 0. Groundwork shared by every phase

Six phases that all place things on the land and spread them across it share a lot. It is
cheaper and more consistent to build the shared parts once, first.

### 0.1 A natural-regions graph
- **What:** the land cut into roughly 30,000–50,000 small regions, each about 60–100 km
  across. Region edges run along watersheds, ridge crests, rivers, coasts and biome edges.
  Each region knows its neighbours and what lies between them, such as a river, a crest, a
  strait or nothing.
- **Why:** species, languages and polities all spread over the same graph, so their
  borders land on the same natural lines. This gives you the hard borders on rivers and
  crests you asked for without extra work. Spreading on a graph is also hundreds of times
  faster than on the 1024² grid, so whole histories can be simulated.
- **How:** watershed basins from Stage 6 at several sizes, split further along ridges and
  biome edges, then merged until the regions are about even in area.
- **Raster link:** each grid cell records its region, so anything decided per region can
  be drawn as a raster with soft edges.

### 0.2 A travel-cost model
The **cost of a day's travel** through each cell, on foot, by pack animal, by wagon, by
riverboat and by ship. It is used for settlement spacing in Phase 1, for spreading in
Phases 2–5, for the reach of polities in Phase 4, and for the routes in Phase 6.
- **Terrain:** slope, elevation, snow and ice, marsh, dense forest, sand, and the
  magical biomes (each gets its own cost; some are impassable to most peoples).
- **Water:** dry country is crossable only between water points: rivers, lakes, oases
  and springs. That makes deserts barriers with gateways, as on Earth.
- **Rivers:** cheap downstream and costlier upstream. Navigability comes from discharge
  and slope (Stage 6 has both).
- **Sea:** coastal sailing is cheap. Open-sea crossings get a cost that depends on the
  winds and currents of Stage 5, including the monsoon reversal.
- **Per mode:** a horse-steppe people moves fast on grass. A sea people moves fast along
  coasts and slowly inland. Each species and way of life chooses its own mode weights.

### 0.3 A resource layer
Settlements (mining towns), routes (what is traded) and polities (what is worth
conquering) all need to know what is in the ground. A light version:
- **Metals:**
  - copper and gold at old and present arcs;
  - tin in granite belts;
  - iron almost everywhere, best in bog and banded ores;
  - silver and lead in fold belts.
- **Salt:** from evaporite basins, playas and dry coasts (Stage 6 already marks playas).
- **Stone:** obsidian at volcanoes and good building stone.
- **Gems:** in metamorphic belts.
- **Living goods:** spices, dyes, fine woods, ivory and silk equivalents, by biome.
- **Magical goods:** mana crystals and other substances at bloom-rich ground, mana wells
  and particular magical places.

The tectonic history of Stage 1 makes this realistic for little effort. It stays coarse:
a few hundred notable deposits plus broad fields.

### 0.4 A history skeleton
Languages and polities both need a timeline. From what you decided:

| Years ago | Era |
|---|---|
| ~30,000 | Farming begins in a few hearths |
| ~25,000 | First states |
| ~20,000 | The **Gnosiclysm** |
| 20,000 – ~8,000 | Recovery: slow, stunted, with repeated collapses |
| ~8,000 – present | The age that today's language families and polities come from |

One point to settle now, because it shapes everything after it:

> **Language families cannot be 20,000 years old and still be recognisable as
> families.** On Earth, the comparative method loses the signal at about 8,000–10,000
> years. So, whatever happened before, the families on today's map are the expansions of
> roughly the last 6,000–9,000 years. Older history survives as isolates, odd
> substrate words and areal features, the way Basque, Burushaski or Ainu do on Earth.

This works in the world's favour:
- The pre-Gnosiclysm civilisation leaves ruins and myths, not language families.
- Post-Gnosiclysm recovery explains why some families are vast: like Bantu or
  Austronesian, they spread into land that was thinly held.
- The long, slow recovery explains why development is stunted.

I'd write a one-page era table at the start of Phase 3: eras, the main expansions, the
major collapses, and the fallen empires. It would be skeleton only, for you to fill.

### 0.5 Pins and overrides
One file, `world/pins.yaml`, where you can fix anything the simulation would otherwise
choose. For example:
- a heartland or a capital;
- a family's homeland;
- "this polity is a magocracy";
- "no settlement here".

Each phase reads it, so a re-run never undoes a choice you made by hand.

### 0.6 Two snapshots, kept side by side
Phases 2 and 3 produce the **indigenous** layers; Phase 5 produces the **present** ones.
Both stay in the data and on the map as a toggle ("Indigenous / Today"). This shows what
conquest did, and it's what later work (ethnolinguistic groups, religions) needs.

---

## 1. Redistribution of settlements

### What's wrong now (measured)
- **Gaps:** half the ice-free land is more than 300 km from any settlement. More than
  500 km out lie 70% of the tundra, 56% of the steppe and 54% of the hot desert.
- **Cut-off:** the list stops at 20,000 people, and the gaps are filled on Earth by
  places smaller than that.
- **Seaports:** half the cities over 100,000 are seaports. That is realistic, but it
  leaves continental interiors thin.
- **Clustering:** fertile cores are dense and everything else is empty. That is right in
  kind, but too extreme for a world people travel across.

### Goals
- Most large cities stay in fertile lands.
- **Every biome, including the magical ones, gets at least one city or large town**
  wherever a people could live there.
- **No inhabited land more than about 3–4 days' travel from a settlement.** That is about
  100–150 km on foot, more on steppe or with animals. Truly barren ground such as ice
  sheets, waterless dune seas and high glaciers is exempt.
- **Hostile biomes:** a few towns of 100,000 to a few hundred thousand, sustained by
  magic, but not common.

### Tiers
| Tier | People | Shown | About how many |
|---|---|---|---|
| Metropolis | over 1 million | always | 7–10 |
| Great city | 500,000 – 1 million | always | 15–25 |
| City | 100,000 – 500,000 | always | 250–300 |
| Town | 20,000 – 100,000 | regional zoom | 1,100–1,500 |
| **Small town** (new) | 5,000 – 20,000 | closer zoom | 3,000–5,000 |
| **Village and way-station** (new) | 300 – 5,000 | deep zoom only | 8,000–15,000 |

- **What's mapped:** only notable places are mapped, not every village (2.5 billion
  people would mean millions).
- **Where the new tiers go:** they fill the gaps and the route corridors, not the dense
  cores, where they would add clutter and nothing else.
- **Articles:** only places of 20,000 or more get one. Smaller places get a map card
  (type, setting, population, way of life, water source) and can be given an article by
  hand in the editor.

### Kinds of place by setting
Each new place has a type, from where it is:
- **Water:** oasis town, spring town, well station, qanat village; desert river town
  (Nile-style, a thread of settlements along the river); lake shore and island villages.
- **Edges:** caravan city at a desert edge or steppe-sown boundary; market town at an
  ecological edge (forest/steppe, upland/lowland), where trade between ways of life
  happens.
- **Cold:** tundra and taiga trading posts and fishing camps; reindeer-herder winter
  camps (fixed sites of a moving people).
- **Uplands:** mining towns at the deposits of 0.3; pass towns and hospices; monasteries
  and hermitages in remote high places.
- **Coasts:** fishing villages, harbour villages, salt works, pearl and coral towns.
- **Wetlands:** stilt villages, floating villages, causeway towns.
- **Magic:** pilgrim towns and shrine towns at magical places and mana wells; settlements
  of magic-dependent peoples on magical ground.
- **Later phases:** forts, border towns and capitals come in Phase 4; caravanserais and
  post stations come in Phase 6.

### Magic-sustained cities in hostile biomes
- **What:** a special rule for 5–12 cities of 100,000–400,000 in tundra, desert, ice
  margin, high plateau or barren magical ground.
- **Requirements:** each needs a reason: a mana well, a magical spring, a rich deposit
  or a key crossing. Each is noted as such ("fed by water-calling from …", "grain brought
  by …").
- **Why few:** they are expensive to keep alive, which makes them good story material:
  fragile, important, and politically valuable.

### Method
1. **Keep** the Stage 9 density and the existing cities over 20,000.
2. **Gap field:** compute travel time (from 0.2) from every inhabited cell to the
   nearest settlement.
3. **Fill:** add sites where the gap is largest, at the best local site (water first,
   then site score), until the gap targets are met. Spacing is in **travel days**, not
   kilometres, so steppe settlements can be further apart than forest ones.
4. **Per-biome minimum:** every biome (and every magical biome that is livable at all)
   gets its best site promoted to a town, or to a city if the region has the people for
   it.
5. **Sizes:** the new places continue the existing rank-size curve below 20,000, scaled
   by the local density, so a desert village is smaller than a delta village.
6. **Less clustering:** raise the "shadow" a little in the densest cores, so their
   second-rank cities move out toward the interiors; weight inland river and confluence
   sites a little more (open question 3 of the Stage 9 report).

### The ordering problem, and the fix
Settlements depend on things that come later: who lives there (Phase 2), which polity
rules (Phase 4), and which routes pass by (Phase 6). Rather than wait, each later phase
adjusts settlements:

| Phase | What it changes |
|---|---|
| 1 | Sites and provisional sizes from geography alone |
| 2 | Each place gets its species make-up; niche-people towns (Hirkhē desert towns, Nahkhē reef towns) grow or shrink to match where those peoples ended up |
| 4 | Capitals grow, border forts appear, colonial ports appear, places in war-emptied land shrink |
| 5 | Final sizes |
| 6 | Caravanserais and post stations every 25–40 km along the major routes; bridge and ferry towns; some villages promoted where routes cross |

So sizes printed in articles are "provisional" until Phase 5.

### Outputs
- Settlements in five tiers, with type, setting, water source and way of life.
- Map: zoom-dependent density with a symbol per type (oasis, fort, mine, shrine,
  harbour, …).
- Updated settlement articles, and a Stage 9b report with the same measures as before
  (the gap table by biome, before and after).

---

## 2. Distribution of species

The plan is agreed (`species-distribution-plan.md`). In brief:

- **Habitat:** a habitat score per species from the map's data.
- **Spread:** each people spreads from one heartland over the regions graph (0.1), at a
  cost per kilometre from 0.2 and its mobility. Outposts appear only where a route
  exists.
- **Two eras:**
  - first, early spread;
  - then the expansion of farmers (mostly humans), which leaves earlier peoples as
    relicts in refuges such as mountains, marshes, islands and their own magical ground.
- **Population:** the 2.5 billion from Stage 9 is shared among the peoples present. Then
  the larger non-human groups are raised until **humans are about 70%**.
- **Ancestry maps:** ancestry flows only within the genus Khēhol, across borders by
  their openness, in cities, and as a low background everywhere.
- **Lineages:** separated pieces of a people's range are recorded as lineages. They feed
  Phase 3 (a long-separated lineage gets its own language family) and the later
  ethnolinguistic pass.
- **Cities:** every city gets a peoples breakdown (Wimkhē court-dwellers, Nukhkhē
  quarters, hidden Tsutkhē; Lamhankhē, Hanëkhē and the persecuted small peoples never in
  cities).

### Things to add to that plan
1. **Way of life per people and region:** farming, herding, foraging, fishing, raiding,
   trading. It comes from the Stage 9 capacity layers and the people's habitat. Phases 3
   and 4 need it: herders carry languages fast, foragers keep them diverse, and farmers
   form states.
2. **Population density by species:**
   - some peoples live sparsely even in their own heartland (Lamhankhē, Hanëkhē);
   - some densely (Gulikhē in the deltas).
   - The share of a region's people should be weighted by these densities, not split by
     area.
3. **Calibration check:** after reaching 70% humans, check that no non-human group grew
   beyond what its habitat could feed. If one did, spread the increase over the other
   large groups instead.
4. **The renames** (native titles; no English search terms except for Humans) and the
   **Gnosiclysm** rename. These are text edits across about 40 species articles and the
   world articles, done in the same pass.
5. **Flagging:** subspecies sections get a "to be revised in the ethnolinguistic pass"
   note.

### Outputs
- Map layers under "Peoples":
  - one per species (ancestry concentration, with the heartland edge marked);
  - main people;
  - mixing;
  - frontiers;
  - nomadic ranges.
- Inspect tool (the top peoples at any point), new populations, and a Distribution
  section in each species article.
- A Stage 10 report.

---

## 3. Distribution of languages (indigenous layer)

### What has to come out
- **Families:** about 10 large, 30–40 medium, and 150–250 small families and isolates.
- **Depth:** family, branch and sub-branch where it applies.
- **Diversity like Earth's:**
  - **spread zones** where one family covers a vast area (steppe, plains, recently
    settled archipelagos);
  - **residual zones** with dozens of families packed together (rugged mountains,
    rainforests, large rugged islands like New Guinea, long-settled regions without large
    states);
  - **fragmented families**, broken into islands by later expansions (like Dravidian,
    Austroasiatic, Uralic).
- **Indigenous only:** this layer comes before the polities' influence (Phase 5).

### Principles, from Earth
1. **Families spread with ways of life, not with states.**
   - The great families spread with farming (Bantu, Austronesian, probably Indo-European
     in part), with herding (Turkic, Mongolic) or with seafaring.
   - States later levelled language diversity within their borders (Latin, Arabic,
     Quechua, Chinese), which is Phase 5.
2. **Diversity is highest where:**
   - growing seasons are long and crops rarely fail, so small groups can be
     self-sufficient (Nettle's "ecological risk");
   - terrain is rugged;
   - settlement is old;
   - large states are absent.

   It is lowest on open grassland, in harsh, risky climates where groups must keep wide
   networks, and in recently settled land.
3. **Spread zones get re-swept.** A steppe hosts one family after another: the newest one
   wipes out most of the last, and the older ones survive at the edges.
4. **Families stop at ecological edges.** A farming family stops where its crops fail;
   a herding family stops at the forest edge.
5. **Mountains hold relics; seas join peoples.** On Earth, coasts and archipelagos are
   often more alike in language than the valleys of a single mountain range.
6. **Contact zones:** long neighbours share features (sprachbünde: the Balkans, South
   Asia, Mainland Southeast Asia). They can be recorded as areas for later conlanging.

### Principles for this world
1. **Non-Khēhol species always have their own families**, one or several:
   - several if the species is large, or split into lineages separated for long enough
     (more than about 6,000 years apart gives separate families; less gives branches of
     one family);
   - the lineages from Phase 2 decide this directly.
2. **Other modalities:** non-vocal languages (scent, light, drumming, sign, ultrasound,
   coupling) cannot shift to a vocal family, nor the reverse. So they are always their
   own families, and their contact with neighbours is through go-betweens, pidgins and
   sign systems. Those contact systems can be recorded too.
3. **Khēhol species** (the humanlike genus) may:
   - keep their own families (where long isolated or dominant in their land);
   - or speak the families of neighbouring humans, where there's a long history of
     intermixing or of being ruled.

   A score per people decides: mixing (from the ancestry maps), length of contact, and
   dominance. Expected results:
   - Gulikhē and Berkapkhē mostly their own;
   - Tsutkhē always the speech of whoever they live among.
4. **Magic:** the Gnosiclysm emptied regions, and resettlement after it gives some of
   the spread zones. Magical places that drive people out also break up families.

### Method: a simulated expansion history
On the regions graph, over the ~9,000-year window of 0.4, in steps of ~100 years:
1. **Background:**
   - before the window, every inhabited region already has languages.
   - Seed a dense mosaic of small families: their number per region follows the
     diversity factors above, so you get many in rainforest and mountains and few on
     steppe.
   - Non-human species get their families from their lineages.
2. **Expansions:**
   - **What:** a few dozen expansion events, each a family spreading from a homeland with
     a way of life.
   - **Kinds:** farming from the farming hearths (the best farmland of the Stage 9
     capacity layer), herding from the steppes, seafaring from archipelagos, plus the
     post-Gnosiclysm resettlement.
   - **Speed and limits:** each spreads over the travel-cost graph at a speed set by its
     way of life, stopping where its way of life fails.
   - **Who switches:** it replaces or absorbs the existing languages by density. Sparse
     foragers are absorbed; dense farmers resist.
   - **Size classes:** the large and medium families come from these events; the small
     families and isolates are the survivors of the background.
3. **Splits:**
   - **When:** a family splits into branches when its regions lose contact, either
     separated by a barrier or too far apart in travel time for ~1,000–1,500 years.
   - **Depth:** branches split again into sub-branches. The tree is recorded as it
     forms, so it matches the map by construction.
4. **Calibration:** tune the number and strength of expansions until the counts match the
   targets (10 / 30–40 / 150–250) and the size spread looks like Earth's: a few families
   with most speakers, a long tail of small ones.

### Outputs
- **Rasters:** family, branch and sub-branch per region.
- **Multilingual areas:** frontier zones and cities.
- **Tree:** a classification tree with **placeholder names**: codes and descriptive
  labels such as "Family 7 (river-delta farmers)". Real names come later with
  conlanging: at least one lingua franca per family.
- **Map:** a "Languages" layer, coloured by family with shades by branch, plus a
  diversity map (families per 100,000 km²).
- **Articles:**
  - each large and medium family gets one (homeland, expansion, branches, speakers by
    species, neighbours, notable relic pockets);
  - small families and isolates are listed in a single overview article.
- A Stage 11 report.

### Your "maybe polities first" question
You suggested doing polities before languages. I'd keep languages first, because it's
the order history ran in:
- the families mostly spread before states;
- states then levelled them.

Your point stands in Phase 5: where empires lasted long, diversity drops and relics
survive in refuges; where no state ever reached, diversity stays high. The indigenous
layer is built to be levelled.

---

## 4. Distribution of polities

### Scope
- **Present-day snapshot:** about 10–15 great powers, 60–120 mid-sized states and a few
  hundred small ones (chiefdoms, city-states, holds, temple states). Large stateless
  areas lie between them.
- **Bands and tribes:** not drawn as polities. Their land is shown as stateless.
- **Fallen empires:** the major empires of the long history, with their greatest extent,
  dates and successors. They feed Phase 5 (language levelling), Phase 6 (old imperial
  roads, ruins) and later lore.
- **Colonies:** a few, sea-borne. Some are a single port or city (like Hong Kong or
  Qingdao); a few are larger.

### Kinds of polity
Their structure (how territory is held) and their **government** (who rules) are
recorded separately, since they vary independently on Earth.

**Structure:**

| Structure | Typical land and people | Rough share |
|---|---|---|
| Chiefdom and paramount chiefdom | forest farmers, islands, savanna | many small |
| City-state | coasts, river oases, trading nodes | common |
| League or confederation of city-states | coasts, a lake basin, a river system | several |
| Pastoral confederation (khanate-like) | steppe, desert edge | a few, some very large |
| Kingdom or dynastic state | farming lowlands | most common mid-sized |
| Feudal or aristocratic state | temperate farmland with castles | several |
| Mandala polity (overlapping rings of tribute, no fixed border) | monsoon deltas and islands | several |
| Empire (many peoples, provinces, vassals) | great river valleys and their surroundings | the great powers |
| Tributary system (a core and loosely bound tributaries) | around one or two great powers | a few |
| Hold or warren-state of a non-human people | in that people's heartland | one per larger people |

**Government** (on Earth's mix, adjusted for magic):
- **Most:** monarchies (hereditary, elective or sacred) and aristocracies.
- **Fairly common:** oligarchies and merchant republics (on trade coasts); councils of
  elders (gerontocracy) among chiefdoms and long-lived peoples; theocracies and temple
  states.
- **A few each:**
  - military states (statocracy, on frontiers);
  - magocracies (rule by mages, around mana wells);
  - academic or technocratic states (around one great school);
  - guild states (at craft and trade centres);
  - direct or representative democracies, flawed in their own ways (Athens-style:
    citizens only).
- **One or two each:**
  - a kritocracy (rule by judges or a law order);
  - a demarchy (rulers chosen by lot);
  - an anarchist or sociocratic confederation;
  - a small communal (socialist-like) state.
- **This world's own:**
  - **Ascended-power states:** a power with a physical form rules, often through priests
    or a bureaucracy. Stage 8 already has "Claimed" land held by powers; this is their
    political form.
  - **Mana-well holds:** whoever controls the well rules.
  - **Pact states:** rule by a binding magical contract among founding houses.
  - **Memory-councils** of long-lived peoples: Lamhankhē, Hanëkhē and Nukhkhē archives
    as institutions.
  - **Hidden governments:** Tsutkhē networks inside human states, recorded as a layer
    rather than a polity.
- **Mixed forms:** recorded as such, for example a monarchy with a magocratic council,
  or a theocratic city league.

**What decides the mix:**
- **Land and economy:** steppe gives confederations; deltas give mandalas and temple
  states; trading coasts give republics and leagues; mana wells give magocracies.
- **Species:** each people has tendencies that are not rules, for example long-lived
  peoples and councils.
- **History:** successor states inherit forms.
- **Chance:** within these.

### Method: a simple history simulation
On the regions graph, over the last ~3,000–4,000 years in 25-year steps (earlier fallen
empires come from the same model run over earlier windows, kept coarse):
1. **Power** of each polity: the people and food of its regions, how cohesive it is,
   its military edge (cavalry on steppe, ships on coasts, magic for some), and its reach
   from the capital in travel days. Magic links lower the cost for the few with advanced
   magic, at a mana cost: links are expensive and few, as you set.
2. **Growth and collapse:**
   - **Growth:** polities take neighbouring regions when stronger.
   - **Weakening:** cohesion falls with size and time (a Turchin-style rise-and-fall
     cycle). Empires that grow too large for their reach fragment into successor states.
   - **Frontiers:** frontiers between very different peoples (steppe and sown) breed new
     strong states, as on Earth.
3. **States form only where they can:** where density and surplus are high enough. That
   leaves foragers, high mountains and deep forest stateless, or ruled only loosely.
4. **The present map is the last step.** Fallen empires are polities that once
   reached a large size and then broke up; the ~10–15 most important are recorded with
   their extent per century.
5. **Colonies:** a few strong maritime powers found ports at good harbours on far coasts
   along their sea lanes (Phase 6 refines these). A few grow into larger territories.
6. **Your pins override:** for example the Floodland Empire on its great river, or the
   Canal Cities on their twin rivers.

### Borders
- **Between two states:** a definite line along a natural feature: a river, a crest, the
  edge of a marsh or desert. The regions graph gives these.
- **Into stateless land:** a fade. Control weakens with travel time from the centres.
- **Mandala and tributary systems:** overlapping rings, drawn as soft shaded zones, not
  lines.
- **Contested land:** marked as disputed, shared by two colours.
- **Data:** a "control strength" raster per polity, plus polygons for the hard lines.

### Effects on settlements
- Capitals grow.
- Provincial centres and border forts appear.
- Ports of maritime powers grow; colonial ports appear.
- Land emptied by war shrinks.

### Outputs
- **Map:** a "Polities" layer: present day with fill, hard and soft borders, and colonies
  marked; a "Fallen empires" layer at greatest extent, with a selector.
- **Records:**
  - each polity: structure, government, capital, population, peoples, languages,
    founded, overlord or vassals;
  - each fallen empire: dates, peak extent, successors.
- **Articles:**
  - great powers and mid-sized states get one each (stubs in a fixed template, with
    government and structure, peoples, languages, history skeleton);
  - small polities are listed in regional overview articles.
- A Stage 12 report.

### A gap: religions
Theocracies, temple states, ascended-power states and holy-site pilgrim towns all need
at least the names and homelands of the major faiths. I'd add a **light sketch of
religions** before Phase 4, kept outside the full religions step that comes later:
- 5–10 major traditions with a homeland, a central place (often a magical place or a
  power) and a rough spread;
- the many local faiths as a background, unnamed.

See question 4.

---

## 5. Redistribution of species and languages under the polities

The indigenous layers (Phases 2–3) are reshaped by the history of Phase 4 into the
present layers.

### Languages
**Language shift:**
- Under a long-lasting, centralised polity, the ruling language spreads. Its strength
  depends on how long the polity lasted, how centralised it was, how urban, and how
  many settlers it sent, and whether the rulers were many or few.
- Rulers who were few and lasted briefly leave only loanwords and a court language, like
  the Mongols in China or the Normans in England.
- Settler empires leave their language, like Latin in the west of the Roman Empire.

**Refuges:**
- Older languages survive where the polity's reach was weak: mountains, marshes,
  islands, forest, and the far side of a frontier (the Basque pattern).
- The travel-cost reach of each polity decides this, so the relics land in sensible
  places.

**Lingua francas:**
- A trade language along the major routes (Phase 6 feeds back later), a court or
  liturgical language for empires and faiths, and pidgins at ports.
- These are recorded as second languages, not as replacements.

**Fallen empires:**
- They level language before they fall. Their successors often keep the language (like
  the Romance languages after Rome), so families inherited from fallen empires are part
  of the present map.

**Colonies:** a pocket of the colonising language in the port, with a contact language
around it.

**Diversity check:** after levelling, diversity should be low in old imperial cores and
on steppes, and high in stateless highlands and rainforests. That is your expectation
and Earth's pattern.

### Species
- **Displacement:** conquest moves peoples. Rulers settle in conquered land, and the
  conquered retreat to refuges or are pushed across frontiers.
- **Diaspora:** capitals, ports and trade cities draw peoples from far away. Merchant and
  craft quarters (Nukhkhē) and slave or servile populations (the Pumiin, reachable by
  raiders' ships, as in the species plan) are recorded per city.
- **Persecution and protection:** some polities expel or hunt certain peoples; others
  protect them. This shapes the small peoples' present ranges.
- **Ancestry:** mixing increases in old imperial cores and cities.
- **Colonies:** a small population of the colonising people (mostly in the port),
  plus local peoples drawn in.

### Outputs
- **Present-day layers** for peoples and languages, shown next to the indigenous ones
  with the "Indigenous / Today" toggle.
- **Final city sizes and make-up.**
- **Article updates:** the Distribution sections; language articles get "Present
  distribution" and "Relic pockets".

---

## 6. Long-distance routes

### Kinds
| Route | What decides it | Drawn as |
|---|---|---|
| **Trade routes** (caravan, river, coastal) | goods that differ between regions (0.3), city sizes, the cost of the way | trunk lines with branches |
| **Imperial and military roads** | a great polity's capital to its provincial centres and frontiers | straighter, engineered, with bridges, causeways and passes |
| **Old imperial roads** | fallen empires (Phase 4) | ruined, partly reused |
| **Sea lanes** | winds and currents (Stage 5), monsoon seasons, ports | curved lines across the sea, seasonal ones marked |
| **River routes** | navigable rivers (Stage 6) | the river itself, with portages between basins |
| **Pilgrim routes** | the religion sketch's holy places | footpaths and their hospices |
| **Magical links** | the few teleport or communication links of advanced polities | dotted lines between fixed stations, not travelled |

### Method
1. **Terrain-following paths:** least-cost paths on the travel-cost model (0.2) for each
   mode. They follow valleys, cross ridges at passes, keep to water in deserts, and
   bridge or ford rivers where crossing is cheapest. This is what makes routes look real
   instead of like wiggly lines between cities.
2. **Which routes are worth it:**
   - **Demand:** a gravity model of trade. Volume grows with both cities' sizes and with
     how different their goods are, and falls with travel cost.
   - **Supply:** only pairs with enough expected trade get a route.
3. **Trunks, not spaghetti:**
   - Routes are built in order of value; each one built makes travel along it cheaper.
   - Later routes then merge onto existing ones and share trunks, like real road networks
     and the Silk Road's main corridors.
   - The result is a network with a few great trunks and branches, not a mesh.
4. **Roads of states:**
   - **Who:** great polities connect their capital to every provincial centre and
     frontier fort, over their own territory only.
   - **How:** the path cost is lowered to reflect engineering (bridges, cuttings,
     causeways), so imperial roads are straighter than caravan tracks.
   - **Old roads:** fallen empires' roads are kept as "old roads", partly reused by
     successors.
5. **Sea lanes:**
   - **Paths:** shortest-time paths over the ocean with winds and currents, between
     ports by value.
   - **Seasons:** monsoon lanes reverse with the season (stored as two variants).
   - **Coasting:** a coasting network along every settled shore.
6. **Feedback into settlements:** way-stations every 25–40 km along trunks (a day's walk
   or a camel stage), bridge and ford towns, pass towns, and junction towns promoted.
   This is where most of the village tier from Phase 1 gets its final placement.

### Drawing
- **At a distance:** a vector network.
- **Up close:** routes are refined on the deep-zoom tiles like rivers are: the path is
  re-traced at tile resolution, so a road climbs switchbacks, follows a valley floor or
  runs along a causeway.
- **Sea lanes:** stay smooth.

### Outputs
- A "Routes" layer by kind and importance, with a seasonal toggle for sea lanes.
- Articles for the ~20–40 great routes: their course, goods, who controls them, history.
- Updated settlements, with way-stations and junction towns.
- A Stage 14 report.

---

## 7. After these six

1. **Ethnolinguistic groups:** each larger species is split into peoples by language,
   polity, way of life and lineage. The old "peoples" lists in the species articles (the
   Floodland Empire, the Olive Republics and so on) become guides here: at least one of
   each type appears, but as many separate groups with their own cultures.
2. **Religions:** the full version, building on the sketch.
3. **Names:** once languages have lingua francas, real names for families, polities,
   cities and geography can be generated from the regions' languages. This replaces the
   placeholders everywhere at once.
4. **Brainstorming in chat:** with all layers on the map, the open-ended lore work you
   mentioned.

---

## 8. Effort and order of work

| Step | Size | Notes |
|---|---|---|
| 0. Groundwork (regions graph, travel cost, resources, era table) | medium | built once and used by every phase |
| 1. Settlements | medium | a new stage after 9; mostly the gap filling and the new tiers |
| 2. Species | large | the agreed plan, plus about 40 article rewrites and renames |
| 3. Languages | large | the expansion simulation and the family tree; articles for 40–50 families |
| (religion sketch) | small | only if you want it before polities |
| 4. Polities | very large | the history simulation, borders, fallen empires, 70–130 articles |
| 5. Redistribution | medium | runs on the outputs of 2–4 |
| 6. Routes | large | path-finding and network building; deep-zoom drawing |

- **Build time:** every phase adds a pipeline stage. The site build already takes 45–60
  minutes, so these stages should cache their inputs and only re-run when something
  upstream changed.
- **Review:** a report and a review checkpoint with you after each phase, as with the
  physical stages.

---

## 9. Open questions

Each has my recommendation, so "go with your recommendations" works.

1. **Era table:** shall I draft the history skeleton (0.4) at the start of Phase 3, with
   today's families no older than about 9,000 years and the earlier past surviving as
   isolates, ruins and myths? *I'd say yes.*
2. **Village tier:** 8,000–15,000 mapped villages and way-stations, shown only at deep
   zoom, without articles? *I'd say yes.*
3. **Polity method:** a history simulation with your pins as overrides (recommended), or
   hand-designed great powers with the rest generated around them?
4. **Religion sketch:** a light sketch of 5–10 major traditions before Phase 4, so
   theocracies and holy sites have something to refer to? *I'd say yes.*
5. **Dragons and the ensouled vessels:** the agreed species plan removes their articles.
   Keep that, or keep them as special beings outside the species counts?
   *I'd keep them as special beings.*
6. **Map toggle:** keep both "Indigenous" and "Today" views of peoples and languages on
   the map? *I'd say yes.*
