# Stage 15: migration within states and colonisation

States move people. Officials, soldiers, settlers and traders from a state's heartland
spread through its provinces; provincials are drawn to the capital and the other central
cities; the three colonial empires settle their trading posts, colonies and colonial
provinces. This stage nudges the distributions of peoples (Stage 11), language
families (Stage 12) and religions (Stage 13) to match the states of Stage 14. It is a light touch, not a redraw.

## How it works

Each state has a **core**: its regions within 250 km of its seat. The mix of peoples and
of languages and of religions in the core, weighted by population, is what the state
spreads. For every
region in a state:

    new = (1 − m) × old + m × core

| Where | Rate m |
|---|---|
| Province of a great power | 0.06 |
| Province of a mid-sized state | 0.04 |
| Province of a small state | 0.025 |
| Older states (× founding age / 500 years, from 0.5 to 1.5) | scaled |
| A central city's region | + 0.06 |
| The capital: provincials moving in (the state's average mix) | + 0.08 |
| Trading post (overlord's core) | 0.35 |
| Colony | 0.25 |
| Colonial province | 0.12 |
| A colony's port city | + 0.15 |
| A protectorate's capital (overlord's core) | 0.03 |

Rates are capped at 0.6 in total. Stateless land and patchwork zones are untouched.
Languages are mixed the same way, branch by branch, and each region keeps its top four at
1 % or more, as in Stage 12. Each family's speakers, regions, area and regions-as-main are
updated.

Religions are mixed the same way and at the same rates: each region's table of
traditions (top five at 1 % or more, as in Stage 13) and its share of each great
tradition. Newcomers bring their own church: where a faith arrives from the core, it keeps
the core's denomination unless the region already had one. Each tradition's followers,
regions as main and regions present are updated. The local tradition type of each region
(the Local traditions layer) stays as it was.

Stages 11 to 13 themselves are left as they were, and the map uses this stage's tables.

## Results

These numbers are for the sixth version of the states (non-human peoples with their own politics).

- **People shifted:** about 6.5 million, 0.3 % of the world. Most states are mainly one
  people and their cores look like their provinces, so few people change in the peoples table.
- **Speakers shifted:** about 30 million, 1.2 % of the world. Language moves more than
  ancestry, as state languages spread through provinces that speak something else.
- **Regions whose main language family changed:** 11 of 40,577.
- **Followers shifted:** about 25 million, 1.0 % of the world. **Regions whose main
  tradition changed:** 202, more than for languages, because many regions already had two
  faiths close in size, so a small push tips them.
- **Colonists and settlers abroad:** Polity 6 (northwest Ēkudō) about 1.3 million,
  Polity 13 (west Selidō) about 1.1 million, Polity 2 (south Ēkudō) about 0.65 million.
- **Families that gained most:** the state languages of the large powers (Family 7 +1.4
  million; Families 5, 12 and 2, about +0.7 million each), and Hirkhē 1 (+0.25 million),
  spread by the Hirkhē forge principalities.
- **Families that lost most:** languages of provinces and minorities under those powers
  (Family 6 −1.0 million, Families 24 and 3 about −0.7 million each), and the Berkapkhē
  and Nahkhē languages spoken inside human states (about −0.5 to −0.6 million each).
- **Traditions that gained most:** the state faiths of the large powers: Tradition 3
  (+2.8 million), 1 (+1.3 million), 7, 6 and 5 (each about +0.7 to 0.9 million); and the
  hearth and field powers, the farmers' local religion, carried by settlers (+0.6 million).
- **Traditions that lost most:** place-power covenants (−0.7 million), Tradition 20, the
  Nahkhē ways, rain contracts, and Traditions 27 and 31 (each −0.4 to −0.6 million).
- **Peoples spreading:** humans now reach 1 % or more in 390 more regions; among the other
  peoples, the Hanëinkhē (160 → 266 regions) and the Nahkhē (1,337 → 1,473) spread most,
  carried by the states they live in.

## Known limits

- Migration follows today's states only; the movements of fallen empires are already in
  Stage 12's history of expansions.
- Mixing is uniform within a state: no corridors along roads or rivers, no ghettos or
  quarters within a city.
- A state religion spreads only as fast as the state's people do; official conversion
  campaigns are not modelled.
