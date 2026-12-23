# Review of the rework conversion (commit 50a83ba)

*Every line changed in 50a83ba under `planning/religions/` was checked against `rework-names.md` for
number, capitalisation, leftovers, the grammar rules and fit. Then the terms that weren't placed
were found places. Line numbers are for HEAD at 50a83ba. Tree files are not edited here.*

**Serious: three wrong placements.**
1. `brief-gods.md` 225: the script put *tē yēlar* (the kept, i.e. the lowland converts) into "the
   Kept Kingdom". The era is ***Tsapar Henudō***. Meanwhile line 246, where the converts are
   actually called "the kept", is still in English.
2. `mountains-kin.md` 83–96: the named *Hirorwë* kept their English headings (the Anvil, the
   Daughter, the Sleeper, the White One, the Two Sisters). *Qasuntal* was placed first inside the
   Daughter's bullet. `shafts.md` 62, 68 and 71 have the same problem for the Old Broad One, the
   Widow and the Twins.
3. `answerer.md` 681: *Galkapdīms* duplicates an institution already named. The month on the ridge
   is the existing ***Rettërka*** (the Watch, lines 590–591, 616). *Galkapdīms* should be withdrawn
   and the levy bullet should read *Rettërka*. `rework-names.md` is corrected. The same applies to the
   River Road's banks: they are already ***Nēkwan*** / ***Yārwan*** (`river-road.md` 35), so
   *Nēkdō* / *Yārdō* is withdrawn as well.

**Era headings.** The files write eras as `N. ***Name*** (gloss; date)`. The script wrote
`N. ***Name* (gloss)** (date)`. Where `rework-names.md` gave an era name (*X-ri Lām*), the era name
belongs in the heading.

## 1. Fixes

| File | Line | Now | Should be | Reason |
|---|---|---|---|---|
| `families/trees/answerer.md` | 260 | `**The *tē jetar* (the unentered).**` | `***Tē Jetarë* (the unentered).**` | Number: plural (foundlings, children) |
| `families/trees/answerer.md` | 681 | `***Galkapdīms* (the Watch) is a levy.**` | `***Rettërka* is a levy.**` | Already named; *Galkapdīms* withdrawn |
| `families/trees/answerer.md` | 688 | `**The *ebtsirar* (the fed).**` | `***Ebtsirarë* (the fed).**` | Number: plural |
| `families/trees/feud.md` | 460 | `***Wakhharokhnu* (cutters for hire).**` | `***Wakhharokhnwë* (cutters for hire).**` | Number: plural |
| `families/trees/mothers.md` | 656 | `coast is *lēpseli* (born owing) it.` | `coast is born owing it, a *lēpseli*.` | Broken sentence |
| `families/trees/mothers.md` | 663 | `***Wakhwurnu* (mourning for hire).**` | `***Wakhwurnwë* (mourners for hire).**` | Fit: the form names persons; and plural |
| `world/becoming.md` | 153 | `**The *tē cherar* (the unmended).**` | `***Tē Cherarë* (the unmended).**` | Number: plural |
| `world/brief-gods.md` | 157 | `***Okhdōri Holka*** (the rift farmers and *Qasunpelholka* (the smith-clans))` | `***Okhdōri Holka*** (the rift farmers and smith-clans)` | Nested gloss. *Okhdōri Holka* already covers both |
| `world/brief-gods.md` | 225 | `5. **The *tē yēlar* (the kept) Kingdom** (about 3,400 to 2,900 years ago).` | `5. ***Tsapar Henudōri Lām*** (the Kept Kingdom; about 3,400 to 2,900 years ago).` | Wrong form; era style |
| `world/brief-gods.md` | 232 | `6. ***Watsinemar Khumāka* (the years without song)** (about 2,300 years ago).` | `6. ***Watsinemar Khumākari Lām*** (the years without song; about 2,300 years ago).` | Era style |
| `world/brief-gods.md` | 246 | `The rifts call them *the kept*.` | `The rifts call them *Tē Yēlarë* (the kept).` | Leftover English |
| `world/brief-gods.md` | 283 | `**The *Tsapar Henudō*'s god**` | `***Tsapar Henudō*'s god**` | "The" before a proper name |
| `world/coil.md` | 186 | `**The *dāmar seli* (the watched children).**` | `***Dāmar Selyë* (the watched children).**` | Number: plural |
| `world/growing.md` | 87 | `A *huri* (one of the quick) person who sets` | `A *huri* (one of the quick) who sets` | Leftover English ("person") |
| `world/growing.md` | 158 | `**The *Wimtaldō*.**` | `***Wimtaldō*.**` | "The" before a proper name |
| `world/growing.md` | 198 | `4. ***Wimtalri Kos* (the crystal quarrel)** (about 8,000 years ago).` | `4. ***Wimtalri Kosri Lām*** (the crystal quarrel; about 8,000 years ago).` | Era style |
| `world/growing.md` | 208 | `8. ***Okhar Gūp* (the cut hall)** (about 1,100 years ago).` | `8. ***Okhar Gūpri Lām*** (the cut hall; about 1,100 years ago).` | Era style |
| `world/growing.md` | 212 | `9. ***Selitīs* (the young walk out)** (about 400 years ago).` | `9. ***Selitīsri Lām*** (the young walk out; about 400 years ago).` | Era style |
| `world/holsel.md` | 256 | `**The *tē hēmar* (the unvisited).**` | `***Tē Hēmarë* (the unvisited).**` | Number: plural |
| `world/holsel.md` | 264 | `**The *hararpārnu* (the carriers of the dead)** are` | `***Hararpārnwë* (the carriers of the dead)** are` | Number: plural |
| `world/homesick-sea.md` | 207 | `**The *sotanemar* (the houseless).**` | `***Sotanemarë* (the houseless).**` | Number: plural |
| `world/mountains-kin.md` | 83 | `- **The Anvil** (forge country).` | `- ***Qasuntal* (the Anvil)** (forge country).` | Not converted |
| `world/mountains-kin.md` | 87 | `- **The Daughter** (forge country). A cone that rose on *Qasuntal*'s (the Anvil's) shoulder` | `- ***Hirseli* (the Daughter)** (forge country). A cone that rose on *Qasuntal*'s shoulder` | Not converted; gloss repeated |
| `world/mountains-kin.md` | 91 | `- **The Sleeper** (the eastern arc).` | `- ***Lomoru* (the Sleeper)** (the eastern arc).` | Not converted |
| `world/mountains-kin.md` | 93 | `- **The White One** (the mirror flat).` | `- ***Pasoru* (the White One)** (the mirror flat).` | Not converted |
| `world/mountains-kin.md` | 96 | `- **The Two Sisters** (the central arc).` | `- ***Rō Ēkwë* (the Two Sisters)** (the central arc).` | Not converted |
| `world/mountains-kin.md` | 193 | `**The *Yak Mundō*.**` | `***Yak Mundō*.**` | "The" before a proper name |
| `world/mountains-kin.md` | 239 | `7. ***Sēmkhumā* (the Buried Year)** (about 2,100 years ago). One of *Rō Ēkwë* (the Two Sisters)` | `7. ***Sēmkhumāri Lām*** (the Buried Year; about 2,100 years ago). One of *Rō Ēkwë*` | Era style; the gloss is already given at 96 |
| `world/mountains-kin.md` | 243 | `8. **The one fire** (about 1,400 years ago).` | `8. ***Pumihurri Lām*** (the one fire; about 1,400 years ago).` | Not converted |
| `world/mountains-kin.md` | 244 | `*Hirorwë* are *Pumihur* (the one fire) under the ground` | `*Hirorwë* are *Pumihur*, one fire under the ground` | Gloss repeated after the heading |
| `world/mountains-kin.md` | 250 | `10. ***Uzhiri Kos* (the salt war)** (about 600 years ago).` | `10. ***Uzhiri Kosri Lām*** (the salt war; about 600 years ago).` | Era style |
| `world/mountains-kin.md` | 253 | `11. **The dying springs** (now).` | `11. ***Yaktsitkari Lām*** (the dying springs; now).` | Not converted |
| `world/mountains-kin.md` | 284 | `**The *Lomoru*'s (the Sleeper's) floor` | `***Lomoru*'s floor` | "The"; gloss repeated |
| `world/mountains-kin.md` | 296 | `**The *Hirseli* (the Daughter) chose nobody.**` | `***Hirseli* chose nobody.**` | "The"; gloss repeated |
| `world/mountains-kin.md` | 303 | `**The *Lomoru* is waking,**` | `***Lomoru* is waking,**` | "The" before a proper name |
| `world/shafts.md` | 62 | `- **The Old Broad One** lights` | `- ***Aru Rokë* (the Old Broad One)** lights` | Not converted |
| `world/shafts.md` | 68 | `- **The Widow** stopped coming` | `- ***Wurchena* (the Widow)** stopped coming` | Not converted |
| `world/shafts.md` | 71 | `- **The Twins** fall from two holes` | `- ***Rōwim* (the Twins)** fall from two holes` | Not converted |
| `world/shafts.md` | 106 | `***Eptsirnu hurtsirnu lā.***` | `***Ebtsirnu hurtsirnu lā.***` | Spelling: *ebtsir*, as everywhere else |
| `world/shafts.md` | 160 | `**The *remnemar* (the unlit).**` | `***Remnemarë* (the unlit).**` | Number: plural |
| `world/shafts.md` | 164 | `**The *hurtsirar* (the burned).**` | `***Hurtsirarë* (the burned).**` | Number: plural ("Some were pushed") |
| `world/shafts.md` | 185 | `3. **The measuring** (about 9,000 years ago).` | `3. ***Ralhalikari Lām*** (the measuring; about 9,000 years ago).` | Not converted |
| `world/shafts.md` | 193 | `7. ***Darhufaokhka* (the breaking of the roofs)** (about 1,300 years ago).` | `7. ***Darhufaokhkari Lām*** (the breaking of the roofs; about 1,300 years ago).` | Era style |
| `world/shafts.md` | 197 | `8. **The *Dumdāmnwë* set apart** (about 900 years ago).` | `8. ***Dumdāmnwëri Lām*** (the Watch set apart; about 900 years ago).` | Era style |
| `world/shafts.md` | 228 | `**The *Wurchena*'s (the Widow's) people**` | `***Wurchena*'s people**` | "The"; gloss repeated |
| `world/shafts.md` | 241 | `***Rōwim*'s crossing (the Twins')**` | `***Rōwim*'s crossing**` | Misplaced and repeated gloss |
| `world/siege.md` | 251 | `**The *dantsaptër* (the posts abroad).**` | `***Dantsaptërka* (the posts abroad).**` | Number: plural |
| `world/still-water.md` | 256 | `**The *tē hantsefar* (the unbreathed) poor.**` | `***Tē Hantsefarë* (the unbreathed poor).**` | Number: plural; leftover English |
| `world/two-faces.md` | 182 | `**The *tē tsutnu* (the single).**` | `***Tē Tsutnwë* (the single).**` | Number: plural ("They cannot sleep") |
| `world/two-faces.md` | 242 | `4. **The quiet centuries** (2,000 to 1,500 years ago).` | `4. ***Dūri Lām*** (the quiet centuries; 2,000 to 1,500 years ago).` | Not converted |
| `world/two-faces.md` | 248 | `7. ***Lopokh* (the seal schism)** (about 700 years ago).` | `7. ***Lopokhri Lām*** (the seal schism; about 700 years ago).` | Era style |
| `world/voices-stone.md` | 190 | `5. ***Tsirk Yapri Hirs* (the fall of the fourth)** (about 2,600 years ago).` | `5. ***Tsirk Yapri Hirs*** (the fall of the fourth; about 2,600 years ago).` | Era style (an event name, as with *Mēlrukhnu*) |
| `world/voices-stone.md` | 195 | `6. ***Kosholka* (the orders)** (from about 1,800 years ago).` | `6. ***Kosholkari Lām*** (the orders; from about 1,800 years ago).` | Era style |
| `world/voices-stone.md` | 200 | `8. **The plain word** (about 500 years ago).` | `8. ***Uk lāri Shim*** (the plain word; about 500 years ago).` | Not converted |
| `world/voices-stone.md` | 244 | `**The *Uk lāri Shim* (the plain word) has done` | `***Uk lāri Shim* has done` | "The"; gloss repeated |
| `world/crowns-line.md` | 204 | `6. ***Lēnokh* (the cutting of lines)** (about 1,700 years ago).` | `6. ***Lēnokhri Lām*** (the cutting of lines; about 1,700 years ago).` | Era style |
| `world/crowns-line.md` | 210 | `8. ***Mulsopnwëri Tsō* (the handlers' strike)** (about 450 years ago).` | `8. ***Mulsopnwëri Tsō*** (the handlers' strike; about 450 years ago).` | Era style |
| `world/winds.md` | 220 | `8. ***Rukharimël* (the false season)** (about 1,700 years ago).` | `8. ***Rukharimël*** (the false season; about 1,700 years ago).` | Era style |
| `world/winds.md` | 225 | `9. ***Ortīs* (the river parting)** (about 1,100 years ago).` | `9. ***Ortīs*** (the river parting; about 1,100 years ago).` | Era style |
| `world/long-message.md` | 206 | `6. ***Khamhalikari Tsukh* (the count of mouths)** (about 1,300 years ago).` | `6. ***Khamhalikari Tsukh*** (the count of mouths; about 1,300 years ago).` | Era style |
| `world/winter.md` | 506 | `**The *hurkhilanemar* (the unclaimed).**` | `***Hurkhilanemarë* (the unclaimed).**` | Number: plural ("people no hearth has named") |
| `world/wislakhu.md` | 254 | `**The *Nodar Kan* (the first knot).**` | `***Nodar Kan* (the first knot).**` | "The" before a proper name |

The other changed lines pass. None breaks the rules: no *-ëka*, *-vin*, *g*/*j*, pronoun or
numeral errors, and the softened forms (*Dovarë*, *Dovar Mettalka*, *Tē Hantsefarë*) are right.
No stray characters or broken markdown were found.

## 2. Placements

| File | Line | Now | Should be |
|---|---|---|---|
| `world/winds.md` | 70 | `brought false. The false one was caught` | `brought false. The false one, *Rukhhūl*, was caught` |
| `world/winds.md` | 77 | `which are not. He keeps the bargain about two years in three.` | `which are not. He keeps *Hurhūlri Wakh* (the bargain) about two years in three.` |
| `world/winds.md` | 168 | `his news westward: a runner carries a reading,` | `his news westward: a *nētpārnu* (a runner) carries a reading,` |
| `world/shafts.md` | 45 | `hold, and say a person is *broad* or *narrow* as others say rich or poor.` | `hold, and say *Sa rokë lā* (broad) or *Sa jiw lā* (narrow) of a person as others say rich or poor.` |
| `world/shafts.md` | 76 | `yet said whether he is a *Darwim* or a wound.` | `yet said whether he is a *Darwim* or an *okhwim* (a wound).` |
| `world/shafts.md` | 195 | `shafts that came were called wounds and were never greeted,` | `shafts that came were called *okhwimka* and were never greeted,` |
| `world/growing.md` | 45–46 | `*I will set a` / `stone on it* means that the answer comes` | `*Tal tsidë` / `hakanin* (I will set a stone on it) means that the answer comes` |
| `world/growing.md` | 164 | `is said to have forgotten its wall,` | `is said to have forgotten its wall (*Tal wār lakōl*),` |
| `world/growing.md` | 172 | `- **Unfinished walls.** A marriage that fails leaves a wall half grown.` | `- ***Tē Tsōar Wārka* (unfinished walls).** A marriage that fails leaves a wall half grown.` |
| `world/growing.md` | 176–177 | `living kin is closed: nobody may set a stone on it. … is closed` / `walls.` | `living kin is a *jēpwār* (a closed wall): nobody may set a stone on it. … is` / `*jēpwārka*.` |
| `world/two-faces.md` | 147 | `thousand such, and they are called *the trusted*.` | `thousand such, and they are called *Rānretnwë* (the trusted).` |
| `world/two-faces.md` | 236 | `2. **The fox shrines** (from about 6,000 years ago).` | `2. ***Hūssipsëkari Lām*** (the fox shrines; from about 6,000 years ago).` |
| `world/two-faces.md` | 237 | `offerings for the fox of the fields.` | `offerings at *hūssipsëka* (fox shrines) for the fox of the fields.` |
| `world/voices-stone.md` | 148 | `- **On the sea cliffs** the surf takes` | `- **On *Kunatsirkëka* (the sea cliffs)** the surf takes` |
| `world/voices-stone.md` | 163 | `- **Hired throats.** Giving needs a perfect copy,` | `- ***Kēlwakhnwë* (hired throats).** Giving needs a perfect copy,` |
| `world/long-message.md` | 209 | `called the grey and the dun after` | `called *Pasmulhol* (the grey) and *Tsukahol* (the dun) after` |
| `world/long-message.md` | 242 | `The grey and the dun differ in forty` | `*Pasmulhol* and *Tsukahol* differ in forty` |
| `world/crowns-line.md` | 179 | `- **Town vows.** In the crown towns a *lēn* may be tied` | `- ***Bēnlēnka* (town vows).** In the crown towns a *lēn* may be tied` |
| `world/still-water.md` | 244 | `- **Whose dead.** A house belongs` | `- ***Piri hararë?* (Whose dead?)** A house belongs` |
| `world/winter.md` | 270 | `measured by temple checkers and` | `measured by temple *haliretnwë* (checkers) and` |
| `world/winter.md` | 274 | `- **Checkers** are paid by the measure they find.` | `- ***Haliretnwë*** are paid by the measure they find.` |
| `world/coil.md` | 181 | `- **Bought sittings.** The roster falls` | `- ***Wakhsipsëka* (bought sittings).** The roster falls` |
| `world/hands.md` | 278 | `- **A grudge can be dressed as his.** A barn burned` | `- **A grudge can be dressed as his,** with a *rukhar mōrokh* (a planted chip). A barn burned` |
| `world/shown.md` | 271 | `- **Sold readings.** Papers are bought,` | `- ***Wakhjitsniksëka* (sold readings).** Papers are bought,` |
| `world/warm-house.md` | 389 | `Such people cannot inherit,` | `Such people, *Khelannemarë* (the unlisted), cannot inherit,` |
| `world/holsel.md` | 256 | `… who comes. The hired visitors read` | `… who comes. The *wakhhēmnwë* (hired visitors) read` (together with the plural fix above) |
| `world/two-grounds.md` | 139 | `It is called *Durutsips* (being given to the road), and the cairn people bury them.` | `It is called *Durutsips* (being given to the road), and people say *Duruwë tsefar*. The *Gāttalsopnwë* bury them.` |
| `families/trees/confluence.md` | 378 | `one river, and changing is called a drowning.` | `one river, and changing is called *ornims* (a drowning).` |
| `world/river-road.md` | 152 | `A person is of the left bank or the right by birth,` | `A person is of *Nēkwan* or *Yārwan* by birth,` (the existing bank names; *Nēkdō* / *Yārdō* withdrawn) |

Every listed term found a place. *ornims* goes in as the singular: a single change of river is
"a drowning", so the plural *ornimsëka* isn't needed there.

## Counts

**Fixes (62):**
- 1 each: feud, becoming, coil, homesick-sea, siege, still-water, long-message, winter, wislakhu
- 2 each: mothers, crowns-line, holsel, winds
- 3 each: answerer, two-faces
- 4: voices-stone
- 5 each: brief-gods, growing
- 11: shafts
- 14: mountains-kin

**Placements (29):**
- winds 3
- shafts 3
- growing 4
- two-faces 3
- voices 2
- long-message 2
- crowns 1
- still-water 1
- winter 2
- coil 1
- hands 1
- shown 1
- warm-house 1
- holsel 1
- two-grounds 1
- confluence 1
- river-road 1

**Names files corrected:**
- `rework-names.md`: *Galkapdīms* is replaced by the existing *Rettërka*, and *Nēkdō* / *Yārdō* by the existing *Nēkwan* / *Yārwan*.
- `shafts-names.md`: *ebtsir* (done earlier).

## Spot-check after the fixes were applied

Checked on 2026-12-23 against the branch after the religions session applied this review. The check covered every approved file in `world/` and the five family trees, for four things:
- forms missing from the names files and the dictionary;
- *-ëka* and *-vin* slips;
- stray `\1` leftovers;
- withdrawn forms (*Galkapdīms*, *Nēkdō*, *Yārdō*, *Eptsirnu*), and doubled glosses.

Nothing is wrong. The only forms not found verbatim are regular ones:
- *tsōnu yamkhirsëka*, a plural;
- *Derdë bēnka* and *Hōpdë bēnka*, the approved standing pattern;
- the two halves of the Siege's verse, given in siege-names.md as *Wēk nodardë, kaptal / hufa nikël*.

The rework conversion is complete.
