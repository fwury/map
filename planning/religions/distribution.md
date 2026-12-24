# Where the religions are (Stage 16)

Made 2026-12-24 by `pipeline/worldgen/stages/s16_faiths.py`. It replaces the provisional
family map in `families/distribution.md`, which placed the eighty placeholder traditions of
Stage 13. This one places the religions as written (`world/` and `families/trees/`) on the
peoples, language families and states as the map now has them. Maps:
`planning/maps/world-religions.png`, with `world-peoples.png`, `world-languages.png` and
`world-states.png` beside it. The same data is on the site under Religions.

## How it was placed

- **A home country, not a border.** Each religion has a field built from the language branches
  and the geography its own file names. Smooth noise and two steps of spreading along the
  travel graph turn its edge into a blend zone.
- **States tilt, they do not decide.** Every state gets a seeded factor for every religion,
  and a larger one for the few ties the religion files fix (for example *Okhtsot* in State 9,
  *Pakhwan* in State 5). No other detail of any state is used or invented.
- **Town and trade faiths cross everything.** *Rettsirarë*, *Holsël*, *Wīslakhu*, *Kantsit*,
  *Kan Kuna*, *Pas Hap* and the *Orufirari Milā* sit in towns and ports. *Koltsap* and
  *Hir Sota* have seeded colonies on far coasts.
- **Peoples and religions are tied loosely.** A people with a religion of its own keeps it in
  about the stated proportion, and the rest follow their neighbours. Neighbours join too:
  *Tsapnu Gulikol* is 55 % Gulikhē, 45 % Humans; *Khemri Shimtërka* is 64 % Lamhankhē, 32 % Humans; *Tsutlakhu* is 86 % Humans, 7 % Hunkhē, 6 % Hirkhē.
- **Local traditions** hold remote and thinly peopled country, by an isolation index
  (density 60 %, way of life 40 %).
- Shares are of **main allegiance**. Faiths kept alongside others (as *Rō Dēlka* is) are not
  stacked here.

**Corrected 2026-12-24, during the review of State 1.** *Hurizëta* now has its home in the Violetleaf Meadows, where it is
half the people (it had been placed almost wholly on the northern steppe). *Holsël* is thin in Nuhmise away from the coast, where it is
banned. The *Orufirari Milā* are at most about a third of any city.

## How mixed the states are

Of the 123 states with a million people or more, by the share of the largest group:

| | under 60 % | 60–85 % | 85 % or more |
|---|---|---|---|
| Largest people | 7 | 17 | 99 |
| Largest language family | 18 | 26 | 79 |
| Largest religion | 71 | 41 | 11 |

The median state's largest religion holds 56 % of its people, and the average state has 2.4
religions with a tenth or more.

## Stated and placed numbers

Millions. "Largest in" counts followers who live where the religion is the largest one.

| Religion | Stated | Placed | Largest in | Peoples | Most followers in states | In stateless land |
|---|---|---|---|---|---|---|
| *Kumdirnu* (the One Who Comes in Winter) | 120 | 164 | 163 | 100 % Humans | 4, 13, 29, 30, 41 | 31 % |
| *Rō Dēlka* (the Two Seasons) | 230 | 160 | 134 | 98 % Humans, 1 % Alakapkhē | 17, 42, 33, 50, 53 | 56 % |
| *Tsapnu Gulikol* (the Coil That Holds) | 145 | 144 | 131 | 55 % Gulikhē, 45 % Humans | 8, 16, 20, 37, 49 | 39 % |
| *Chenāri Lakhu* (the Mothers' Faith) | 105 | 134 | 119 | 100 % Humans | 1, 18, 23, 38 | 30 % |
| *Rettsirarë* (the Shown) | 110 | 110 | 21 | 96 % Humans, 1 % Hirkhē, 1 % Berkapkhē | 15, 11, 1, 10, 25 | 35 % |
| *Hir Sota* (the Warm House) | 100 | 100 | 81 | 100 % Humans | 31, 35, 56, 60, 64 | 58 % |
| *Pakhwan* (the Hands) | 95 | 95 | 87 | 99 % Humans | 5, 48 | 44 % |
| *Orduru* (the River Road) | 90 | 90 | 78 | 100 % Humans | 10, 15, 11, 25, 22 | 12 % |
| *Tsutlakhu* (the Becoming) | 85 | 85 | 58 | 86 % Humans, 7 % Hunkhē, 6 % Hirkhē | 11, 46, 27, 52, 57 | 61 % |
| *Durulakhu* (the Path) | 75 | 75 | 66 | 100 % Humans | 2, 71, 95 | 16 % |
| *Tē Jetarka* (the Unwritten) | 70 | 70 | 60 | 98 % Humans, 2 % Lamhankhē | 6, 62, 68, 58, 74 | 28 % |
| *Kan Khomnu* (the One Judge) | 70 | 70 | 37 | 89 % Humans, 6 % Berkapkhē, 4 % Lamhankhē | 7, 36, 28, 39, 6 | 38 % |
| *Sukdan* (the Feud) | 70 | 70 | 63 | 100 % Humans | 26, 32, 34, 28, 47 | 12 % |
| *Ornod* (the Confluence) | 65 | 64 | 58 | 99 % Humans | 3, 51 | 20 % |
| *Holsël* (the Reunion) | 60 | 60 | 13 | 97 % Humans, 1 % Berkapkhē, 1 % Nahkhē | 2, 1 | 19 % |
| *Pātar Harë* (the Brief Gods) | 56 | 56 | 56 | 100 % Nukhkhē | 15, 104, 11, 22 | 86 % |
| *Wīslakhu* (the Ending) | 45 | 47 | 0.8 | 98 % Humans, 1 % Berkapkhē | 23, 2, 1, 10 | 44 % |
| *Hiroruhol* (the Mountains' Kin) | 45 | 45 | 40 | 96 % Hirkhē, 4 % Humans | 27, 43, 113 | 72 % |
| *Rō Dōka* (the Two Grounds) | 45 | 44 | 43 | 99 % Humans, 1 % Nukhkhē | 14, 72, 81, 97 | 39 % |
| *Hūlëri Lakhu* (the Winds) | 38 | 38 | 23 | 95 % Hunkhē, 5 % Humans | 43, 66, 11, 27 | 66 % |
| *Dekri Lakhu* (the Horn Faith) | 35 | 35 | 33 | 100 % Berkapkhē | 7, 19, 21, 83 | 17 % |
| *Koltsap* (the Siege) | 35 | 35 | 21 | 99 % Humans | 31, 1, 67, 60, 6 | 45 % |
| *Okhtsot* (the Knife) | 35 | 35 | 28 | 98 % Humans, 2 % Alakapkhē | 9, 86, 40 | 15 % |
| *Khemri Shimtërka* (the Lake Courts) | 30 | 30 | 9 | 64 % Lamhankhē, 32 % Humans, 4 % Berkapkhē | 7, 36, 6, 84, 54 | 45 % |
| *Lēn* (the Crowns and the Line) | 30 | 29 | 28 | 100 % Alakapkhē | none | 95 % |
| *Hildō* (the Ground) | 45 | 26 | 17 | 98 % Humans, 2 % Hanëkhē | 12, 33, 39, 76, 101 | 14 % |
| *Hurizëta* (the Tent) | 25 | 25 | 11 | 100 % Humans | 1, 90, 18 | 29 % |
| *Kantsit* (the Common Well) | 22 | 22 | 8 | 99 % Humans | 45, 76, 1 | 57 % |
| *Lam Khorar* (the Long Message) | 20 | 19 | 12 | 100 % Hittup | 75, 16, 49, 5, 20 | 57 % |
| *Orufirari Milā* (the Exemplars) | 15 | 15 | 6 | 99 % Humans | 1, 18, 23, 87, 89 | 15 % |
| *Darwimri Lakhu* (the Shafts) | 15 | 14 | 13 | 100 % Hanëinkhē | 24, 129 | 83 % |
| *Yakortsi* (the Cold Current) | 12 | 12 | 2 | 90 % Humans, 10 % Nahkhē | 1, 23, 89 | 53 % |
| *Tsirkmēl* (the Voices in the Stone) | 9 | 9 | 9 | 100 % Mulpik | 1, 125, 150, 69 | 69 % |
| *Sōkhwan* (the Storm's Own) | 12 | 9 | 2 | 94 % Humans, 6 % Hanëkhē | 12, 33, 39, 101, 45 | 17 % |
| *Daninri Nalnwë* (the Moon's Lovers) | 8 | 8 | 0.3 | 100 % Humans | 26, 47, 32, 28, 2 | 21 % |
| *Kan Kuna* (the One Sea) | 8 | 8 | 3 | 96 % Humans, 2 % Nahkhē, 1 % Hapkap | 3 | 3 % |
| *Bils* (the Growing) | 8 | 7 | 7 | 100 % Talkhē | 14, 81, 147 | 29 % |
| *Soparhap* (the Still Water, kept alone) | 6 | 6 | 0.4 | 100 % Gulikhē | 8, 37 | 60 % |
| *Rō Rānka* (the Two Faces) | 5 | 5 | 0.0 | 100 % Tsutkhē | 1, 2, 3, 5, 6 | 34 % |
| *Pas Hap* (the Plain Water) | 4 | 4 | 0.0 | 96 % Humans, 2 % Hapkap, 1 % Wimkhē | 3, 152 | 3 % |
| *Wōntsap* (the Homesick Sea) | 2 | 2 | 0.6 | 100 % Humans | 2 | 73 % |
| *Okhkol* (the Rim) | 0.4 | 0.4 | 0.0 | 100 % Humans | 98 | 61 % |

Local traditions hold 293M (12 % of the world).

## Peoples whose religions are not written yet

They show on the map as "X ways". Millions of followers:
Nahkhē ways 52, Other Berkapkhē ways 30, Hartsapkhē ways 9, Galkhē ways 6, Folk ways of the other Tsutkhē kinds 5, Oruinkhē ways 5, Dalkhē ways 4, Yappakhkhē ways 3, Alawankhē ways 3, Hapkap ways 3, Dōhak ways 2, Watsipik ways 1.4, Berepkhē ways 1.3, Hemgawi ways 1.3, Mukpik ways 1.1.

## Where the stated numbers do not fit the map

- ***Rō Dēlka*** is stated at 230M. Its language branch holds about 245M speakers, but *Kan
  Khomnu*, *Kantsit*, *Okhtsot* and *Hildō* are placed inside the same branch. It is steered to
  160M as a main allegiance.
- ***Hildō*** (45M) and ***Sōkhwan*** (12M): the islands of the central sea hold about 33M
  people and its coasts about 12M. They are placed at 26M and 9M.
- ***Chenāri Lakhu*** is stated at 105M. Its country holds about 250M humans and the four
  religions of its family state 157M between them, so it comes out at 134M.
- ***Kumdirnu*** is stated at 120M of 142M. Selidō now holds about 216M, and it comes out at
  164M.
- ***Wōntsap***: the salt sea was put at the driest low basin of the southern interior of
  Ēkudō (31.8°S 114.7°E), since no file fixes it.
- ***Sōkhwan***'s isle was put at about 6°S 14°E, on the largest island of the central sea.
- **State 27** is named in *Rettsirarë* as the Examined State. On the map 65 % of its people are
  Hirkhē, so *Hiroruhol* is its largest religion and *Rettsirarë* a ruling minority.

## Country with no written religion

Cells of 15° where local traditions hold 40 % or more of at least 3M people (the latitude and
longitude are those of the cell's south-west corner):

| Cell | People (M) | Local traditions |
|---|---|---|
| -15°, -180° | 3 | 85 % |
| -15°, -150° | 6 | 60 % |
