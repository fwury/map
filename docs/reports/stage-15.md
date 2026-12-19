# Stage 15: migration within states and colonisation

States move people. Officials, soldiers, settlers and traders from a state's heartland
spread through its provinces; provincials are drawn to the capital and the other central
cities; the three colonial empires settle their trading posts, colonies and colonial
provinces. This stage nudges the distributions of peoples (Stage 11) and language
families (Stage 12) to match the states of Stage 14. It is a light touch, not a redraw.

## How it works

Each state has a **core**: its regions within 250 km of its seat. The mix of peoples and
of languages in the core, weighted by population, is what the state spreads. For every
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
updated; Stages 11 and 12 themselves are left as they were, and the map uses this stage's
tables.

## Results

- **People shifted:** about 7.9 million, 0.3 % of the world. Most states are mainly human
  and their cores look like their provinces, so few people change in the peoples table.
- **Speakers shifted:** about 33 million, 1.3 % of the world. Language moves more than
  ancestry, as state languages spread through provinces that speak something else.
- **Regions whose main language family changed:** 14 of 40,577.
- **Colonists and settlers abroad:** Polity 7 (northwest Ēkudō) about 1.2 million, Polity 3
  (south Ēkudō) about 0.6 million, Polity 21 (west Selidō) about 0.4 million.
- **Families that gained most:** the state languages of the large Ēkudō and Bēsadō powers
  (Families 12, 48, 2 and 7, each about +1 to 1.3 million speakers).
- **Families that lost most:** languages of the provinces and of the minorities under
  those powers (Family 4, the southeast Ēkudō steppe herders, −2.2 million; Families 1, 10,
  6 and 5, −0.5 to −1.2 million).
- **Peoples spreading:** humans now reach 1 % or more in 330 more regions; among the other
  peoples, the Hanëinkhē (160 → 257 regions) and the Nahkhē (1,337 → 1,494) spread most,
  carried by the states they live in.

## Known limits

- Migration follows today's states only; the movements of fallen empires are already in
  Stage 12's history of expansions.
- Mixing is uniform within a state: no corridors along roads or rivers, no ghettos or
  quarters within a city.
- Religion is not adjusted here; it could be in a later pass, along the same lines.
