# Stage 11 report: Where the peoples live

**Status:** first version. Review focus: **whether each people sits where its article says, and whether the mixing at the edges looks believable.**

Code:
- `pipeline/worldgen/stages/s11_peoples.py`: the peoples, their spread, calibration, ancestry, lineages and city mixes.
- `pipeline/worldgen/peoples_articles.py`: writes populations and a generated **Distribution** section into each species article, and updates the tables in *The World*.

New map layers, under a **Peoples** heading:
- **Main people**: the largest group in each region, paler where it is a thin majority.
- **Mixing**: how evenly the region is shared.
- **Overlap and frontiers**: where two peoples are close in number.
- **Nomadic ranges**.
- **One people**: a drop-down with one map per people (ancestry for Khēhol, share for the others), with the edge of the heartland outlined.

The inspect panel lists the top peoples at a point, and every city's fact box has a peoples breakdown.

## 1. How it works

1. **Heartlands and habitat.** Each people has one or more heartlands (`world/pins.yaml` can move them) and a habitat score from the Stage 10 region fields: temperature, rain, height, ruggedness, mana, substrate, biome, coast, rivers, farmland, sky-isles and Stage 8 conditions.
2. **Early spread.** A shortest-path search over the regions graph from the heartlands, where poor habitat is slow to cross and nomads move faster. Presence falls off with travel days past the people's reach.
3. **Farmers' pressure.** Older peoples (*relicts*) are pushed back from dense farmland except where the ground is a refuge: rugged, marshy, small islands, forest off the farmland, magical ground, or dry land nobody farms.
4. **Calibration.** Each people's weight is scaled until its world total matches its target; humans take the rest. A cap can stop a thin people from forming a solid block (Lamhankhē, Hartsapkhē at 30 %).
5. **Peoples without a heartland** (Tsutkhē, Lomep, Aruseli) are a smoothly varying small share of the humans: everywhere for Tsutkhē, weighted to towns for Lomep, and to old, dense farmland for Aruseli. The Wimkhē are placed city by city near their valley.
6. **Ancestry** (Khēhol only): shares diffuse along borders, more easily across low passes and wet country and more in cities, plus a 3 % background.
7. **Lineages**: the separate pieces of each people's core range.
8. **City mixes**: each city draws migrants from a catchment that grows with its size, weighted by how urban each people is.

## 2. Results

Humans are **77.2 %** of 2.5 billion. 7,278 of 40,577 regions have a non-human majority.

Peoples that can't reach their target because there isn't enough suitable land (share of target reached): Nukhkhē 0.70, Yappakhkhē 0.66, Talin 0.65, Watsipik 0.81, Mulpik 0.86, Berkapkhē 0.88, Dalkhē 0.93. The Wimkhē reach only about 420,000 of 2 million, because few large cities lie near their valley. Their articles carry the simulated figure.

New species added in this pass: **Oruinkhē** (~6 million), **Hartsapkhē** (~10 million), **Hittup** (~20 million), **Hemgawi** (~1.5 million), **Lomep** (~1 million) and **Aruseli** (~0.8 million).

## 3. Known issues

- Subspecies sections were written before the map and carry a note that they will be revised in the ethnolinguistic pass.
- Figures are provisional until polities redistribute peoples (Phase 6).
