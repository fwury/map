# Cosmology

> Source: provided by the author (revised 2026-12-19). **Subject to change.** The encyclopedia
> article `encyclopedia/world/cosmology.md` is built from this text. Map-relevant
> consequences are summarised in `PLAN.md` → "Magic as a geographic sphere".

This article describes the nature of the world: the substrate that underlies matter, mana and its relation to ordinary energy, patterns, life and death, persistence after death, the powers, and magic. Its final section describes thaumaturgy, the scholarly discipline that studies magic, and how much of this it knows.

**Canon note.** Sections 1 to 12 state how the world actually works. **Nobody in the world knows this.** No religion, state or ordinary person explains the world in these terms. Every people has its own explanations, in terms of gods, spirits, ancestors, luck, purity, sin or law, and many of them have discovered true effects by practice while explaining them in their own way.

Within the world, the substrate-and-pattern model described here is held by **a minority of thaumaturgical scholars**. They consider it the best available explanation, and it is contested both inside the academies and outside them. The laws are given in the form that this school uses, where it has stated them at all. Several of them, especially those on persistence, ascension and powers (sections 4 to 7), are hypotheses even within the school, or are not known in the world at all. Their names here are descriptive. Symbols are listed in the appendix.

Mana itself has been understood well enough for practical use only recently. The measurements that made **mana-based industry** possible date from about the last hundred years (see section 13, History).

---

## 1. The Substrate

The substrate is a second medium that underlies the material world. It is present everywhere matter exists, though its density varies from place to place. The substrate was not created and has no origin; it is the foundation of existence, and nothing lies beneath it.

It is not a single kind of thing. It has been described as energy, spirit, and force, but it is several of these at once and cannot be reduced to any one of them. Its defining property is that it holds patterns, which are stable arrangements that can be read, maintained, altered, or destroyed. Anything with form or identity exists as a pattern in the substrate, including a body, a self, a god, or the character of a place. Matter is the visible expression of the organisation the substrate holds.

The density of the substrate is uneven. It changes only over geological time, growing denser as land ages, so the old cores of the continents are dense and young volcanic and sedimentary ground is thin. Where it is dense, patterns hold their shape more easily and mana collects, so these areas tend to attract shrines, healers, and magicians, and most holy sites are located in them.

All living things sense the substrate, but for most people the sense is faint and involuntary. It registers as vague impressions, such as discomfort in a thin place, the feeling of being watched near a grave, or unease around the dying. Perceiving the substrate deliberately, or acting on it, is a separate ability that requires both training and a degree of inborn sensitivity.

---

## 2. Mana and Energy

Holding a pattern in shape requires energy, because the substrate tends to pull every pattern apart over time. Mana is the energy available for this. It is the part of the substrate's energy that can do work, the substrate's free energy. A pattern deprived of mana loses its shape and disperses.

Mana is one form of a single conserved quantity that also includes heat, motion, light, chemical energy, and mass. It can be converted into these other forms and back again, but only certain patterns can convert material energy into mana. Living things turn part of the energy of their food into mana and spend nearly all of it maintaining their own pattern. Whatever is left over is what makes magic possible. The size of this surplus, together with a person's sensitivity, determines how much magic they can perform.

Mana is not bound to the body that produces it. It moves through the substrate, is released by the dead, and collects where the substrate is dense, so that some places hold a great deal of free mana and others almost none.

### The Law of Equivalence

```
E + mc² + U = constant
```

The total energy of the material world and the substrate together is conserved. Mana, heat, motion, and mass are forms of a single quantity and can be converted into one another, though never created or destroyed.

The establishment of this law is regarded as the most important discovery in the history of thaumaturgy. Before it, most traditions treated mana as a separate life-force or a divine substance unrelated to ordinary energy.

### The Law of Degradation

The combined entropy of the material world and the substrate never decreases. Mana, like any free energy, tends to degrade into disorder and ends as waste heat.

A direct consequence is that no working can sustain itself indefinitely without an outside supply of energy. This disproved the long-standing efforts of alchemists and artificers to build perpetual workings.

### Mana as free energy

```
M = U − T_s · S
```

Mana is the part of the substrate's energy that is available to do work. It falls as the substrate's entropy rises. When a pattern dissolves, its energy is released but its organisation is lost, which is why dissolution releases mana while the substrate as a whole grows more disordered.

### Converters

Only patterns coupled to both the material world and the substrate can convert material energy into mana. Living things do so continuously, turning part of the energy of their food into mana. Powers do so through the attention of their worshippers, the offerings made to them, and the life of the territory they hold. Devices can spend mana but cannot produce it. Why only living patterns and powers can act as converters is not understood.

---

## 3. Patterns

Anything with form or identity exists as a pattern in the substrate. The laws in this section govern how patterns are made, how they decay, and what it costs to keep them. They apply equally to a ward, a living body, a ghost, and a god.

### The Law of Least Cost

```
ε = k_s · T_s · ln 2
```

The minimum energy needed to impose or repair one unit of pattern is ε. It depends only on the universal substrate constant and on the local agitation. Measuring the substrate constant was one of the major achievements of the discipline and was only possible after the Law of Equivalence had been established.

### The Density Relation

```
T_s = T₀ / σⁿ
```

Substrate agitation falls as substrate density rises. `T₀` and `n` are constants found by measurement. Dense ground is therefore quiet ground, where patterns are cheap to make and slow to decay. This relation explains why magic is easiest, why the dead persist longest, and why holy sites are most common on the old, stable cores of the continents.

### The Dissolution Law

```
I(t) = I₀ · e^(−r·t)
r = ν · e^(−Q / (k_s · T_s))
```

A pattern that receives no mana loses its organisation exponentially over time. The dissolution rate `r` depends on the local agitation and on the pattern's coherence barrier `Q`, where `ν` is a constant. The dissolution half-life is:

```
t½ = ln 2 / r
```

For most people the half-life after death is a matter of days. For people whose patterns were sharply defined, it can be years. Because `Q` appears in an exponent, small differences in coherence produce large differences in persistence.

### The Maintenance Law

To hold a pattern at a constant size, the organisation it loses must be replaced as fast as it is lost. From the Dissolution Law, a pattern loses `r · I` units per unit time, each costing at least `ε` to restore. The minimum power needed to maintain it is therefore:

```
P_hold = r · I · ε
       = I · ν · e^(−Q / (k_s · T_s)) · k_s · T_s · ln 2
```

Agitation affects maintenance twice: lower agitation makes each repair cheaper and also slows decay. Maintenance costs therefore fall steeply on dense ground. A higher coherence barrier reduces the cost exponentially, which is why single-minded people are far more likely to persist after death than others.

### The Equilibrium Law

When a pattern receives a supply of mana `P` that differs from its maintenance cost, its size changes:

```
dI/dt = −r · I + P / ε
```

The pattern settles at an equilibrium size:

```
I* = P / (ε · r)
```

It approaches this size over a time of roughly `1 / r`. A pattern that receives more than it needs grows, and one that receives less shrinks. It disappears only when its equilibrium size falls below `I_min`, the smallest size at which a pattern can still hold together as a single self.

This law explains several observed features of powers. A power that loses worshippers does not vanish suddenly but dwindles over generations, often into a minor spirit, before it disappears. Its abilities are limited by the size its supply can support. A younger pattern can gradually take over the name and role of an older one as the older one shrinks.

### The Marking Law

When a pattern dissolves near a pattern that is forming, it can leave part of its structure in the new pattern. The probability of this is:

```
p ∝ Q · e^(−d / λ) · t_overlap
```

where `d` is the distance between the two patterns and `t_overlap` is the length of time during which one is dissolving while the other forms. Because the probability depends on the coherence of the dissolving pattern, ordinary deaths rarely mark anyone, while the deaths of people with very sharply defined patterns occasionally do. The law is the basis of the scientific study of inherited aptitude and of the traditions of rebirth.

---

## 4. Life and Death

A living thing is a pattern that maintains itself. The body is matter, but the organisation that makes it a single continuous individual is a pattern in the substrate, kept from dissolving by a constant supply of mana. The self is the most sharply defined part of this pattern.

When the body fails, it stops producing mana. Without a supply, the pattern begins to lose its shape, spreading and merging into the surrounding substrate until no distinct individual remains. This process is called dissolution. As it proceeds, the mana that held the pattern is released back into the substrate.

Dissolution is not destruction. The substrate retains everything it has ever held, and only the organisation of the pattern is lost. The process takes between a few days and a few years, depending on how sharply the pattern was defined during life. For nearly every living thing, dissolution is final. A strong pattern, however, can leave a mark on other patterns forming nearby as it dissolves.

---

## 5. Persistence and Ascension

Occasionally, dissolution stops before it is complete. If something other than the body continues to supply a pattern with mana, the self, or part of it, persists. Three factors determine whether this happens, and none of them is usually sufficient on its own.

**Self-coherence.** A pattern that was sharp, narrow, and consistent in life resists dissolution longer, because a strongly defined shape needs less mana to hold. This favours people who were obsessive or single-minded. It has nothing to do with morality: a tyrant and a saint persist equally well, while a contented, many-sided person persists poorly.

**Attention from the living.** This is the most important factor. When living people pay attention to a dead pattern by naming it, fearing it, mourning it, or invoking it in ritual, they spend their own mana on it and supply what the body no longer can. Attention does two things at once: it feeds the pattern, and it reshapes the pattern toward what those people believe it to be. A pattern that is remembered is maintained, and one that is forgotten dissolves.

**Stable ground.** Where the substrate is dense and mana collects, a pattern dissolves slowly and survives on much less attention than it would elsewhere.

Persistence is a matter of degree rather than a set of distinct stages. Almost all patterns remain at the lowest level and dissolve. Above that, persistence falls into a rough range:

- **Lingering remnant.** Has just enough mana to fade slowly and perhaps to be felt near its grave, but not enough to affect the world. Most hauntings are remnants, and they dissolve eventually in any case.
- **Persisted power.** Strong enough to affect the world, even slightly. This is the turning point. Once a pattern can act, its actions draw attention, attention brings more mana, and it can act more easily. Beyond a certain point, the incoming mana covers what the pattern spends to maintain itself, and it becomes self-sustaining for as long as the attention continues.
- **Great power.** Far advanced along this path. It can act at a distance and on a large scale, is sustained by the attention of thousands, and in turn shapes the lives of those who attend to it.

A persisting pattern also grows by absorption. The dissolving patterns of the unremembered dead nearby are drawn into it, both their mana and their structure, so a great power contains the remnants of many lesser dead.

The point at which a pattern becomes self-sustaining is what most cultures call ascension. The term is misleading, because nothing rises. The pattern simply fails to finish dissolving and continues to hold its shape because the living keep supplying it with mana. What worshippers understand as a soul raised to godhood is the organisation of a dead person that never finished dissolving, maintained on mana supplied by others.

The original self does not survive this process intact. Each repair restores a sustained pattern to the shape its supporters give it, so a newly persisted pattern is gradually reshaped by what people believe about it. A remnant worshipped for a few centuries may retain almost nothing of the person it began as. A pattern either dissolves, which ends the person, or is sustained and reshaped into something else.

Reshaping slows as a power grows. A power that persists long enough develops a **core**. Structure that a power holds steadily for a very long time hardens and gains a high coherence barrier, and this hardened structure holds the power's long memory and its will. The core is built from what the power has become and experienced, not from the person it began as, so it does not preserve the original self. Once a power has a core, worship reshapes only its **face**: the outer layers of personality, appearance, and manner through which it deals with worshippers. Powers that were never alive form their cores from the substrate of their place and have them from the beginning. Great powers can therefore remember events many thousands of years old, while showing their worshippers a face those worshippers have largely made.

No persisted being fully understands its own nature, since no one understands the substrate completely. Most have only a partial and often mistaken sense of what they are, and many have come to believe the myths told about them. The few that understand their condition accurately are considered the most dangerous.

### The Persistence Condition

A pattern is sustained by a power's worshippers and other sources. Each worshipper `i` contributes:

```
a_i = s_i · α_i · e^(−d_eff,i / λ)
```

where `s_i` is the worshipper's surplus mana, `α_i` is the fraction of it they direct through their attention, and `d_eff,i` is their effective distance from the pattern (see the Affinity Principle). Contributions vary widely: a priest at a shrine holding a relic contributes far more than a distant follower who prays once a year.

Since powers are converters, they also draw on offerings and on the life of their territory. The total supply is:

```
A = Σ a_i + η_p · (P_offerings + P_land)
```

where `η_p` is the power's conversion efficiency. Substituting this into the Equilibrium Law, a pattern persists as a self if:

```
I* = A / (ε · r) ≥ I_min
```

The point at which a dead pattern first meets this condition is what most religions call ascension.

**Periodic supply.** Worship is usually periodic rather than continuous. A pattern must not fall below `I_min` between periods of worship, as well as meeting the condition on average. A pattern supplied mainly by an annual festival needs a much higher average supply than one supplied by daily devotion. Thaumaturgists have suggested this as one reason religions tend toward frequent, regular ritual.

### Core and face

The pattern of an established power has two layers. Both obey the Dissolution Law, but the core's coherence barrier is far higher than the face's, so the core dissolves far more slowly. The core's barrier rises with the length of time a structure has been held unchanged, so a power's oldest memories are its most durable. On dense ground the core of a great power loses only a small fraction of its organisation over tens of thousands of years, even with no support at all. Worship does not reach the core. A great power can be made to forget only by damage to its core, such as a concentrated eroding working, and this is the most serious injury a power can suffer.

### The Template Law

A power maintains itself by shaping the mana it receives against its own pattern, which serves as a template. Shaping costs part of its supply. A power whose supply barely covers its maintenance cannot afford to shape all of its repair, and must accept part of it in the form its worshippers give it. The fraction of a power's face that remains after time `t` is:

```
f_face(t) = e^(−(1 − ρ) · r_face · t)
ρ ≈ min(1, (A − P_hold) / P_shape)
```

`ρ`, between 0 and 1, is the share of its repair the power shapes itself. It depends on the power's surplus above its maintenance cost (`A − P_hold`) compared with the cost of shaping all its repair (`P_shape`). A strong power, with `ρ` near 1, barely changes. A weak power, with `ρ` near 0, is rewritten at the same rate it would otherwise have dissolved. Young patterns that have no core are rewritten throughout, by the same law.

The law has two practical consequences. A starving power becomes whatever its last worshippers believe it to be. A power that gains worshippers quickly may also be reshaped, if the new worship arrives faster than it can shape it.

### Discordant worship

Worship carries the shape the worshippers believe in. Worship that matches a power's template can be used almost directly. Worship that conflicts with it must either be reshaped, at a cost to the power, or accepted unshaped, which rewrites the power's face. A worshipper's contribution is therefore only as useful as their belief is close to the power's template. The rest is either spent on reshaping or impressed onto the face.

Powers therefore have a direct interest in what their worshippers believe. Many intervene in doctrine through priests, dreams, and omens. To a power, heresy is a real cost and a real threat to its identity, and this is the underlying reason that powers care about orthodoxy and that disputes between sects can become disputes in which the powers themselves take part.

---

## 6. Powers

A power is a self-sustaining pattern strong enough to act on the material world. The gods, spirits, and demons of religion are all powers, although no culture's categories correspond exactly to the underlying reality, and the boundary between a power and a remnant is drawn differently in different places.

Powers differ in origin. Many are ascended, meaning they began as the patterns of the dead, usually people, that were sustained past dissolution. Others were never alive. Over long periods, the substrate produces self-sustaining patterns on its own:

- The accumulated character of a place, such as an old forest, a headland, or a strait, can settle into a pattern. It forms from the substrate's activity there and from the attention of everything that has feared or revered the place.
- A recurring process, such as a season, a tide, or a returning sickness, can gain persistence through repetition, becoming a standing pattern rather than a passing event.
- Some belong to no category at all, and are simply the substrate behaving like a mind without any mind behind it.

Origin does not affect how a power works. An ascended ancestor-god and a mountain that has become a power are the same kind of object, a self-sustaining pattern fed by attention, and they are hard to tell apart from the outside, because worship shapes the face of each in the same way. A power that was never a person can have a human name, a human story, and a human personality, all supplied by its worshippers, and can be venerated as an ancestor for generations without anyone realising the difference. The difference lies in the core. A land-born power's oldest memories are older than any worship, and powers that were never alive tend to be stranger and harder to understand, because their cores had no human starting point.

A power depends on a steady supply of mana, which for most powers means a steady supply of attention. If it is cut off, even a great power weakens, loses its reach, and eventually loses its face. Its core lasts far longer. A great power whose worship has ended can survive for many thousands of years as a core alone, with its memory and will intact but almost no ability to act, until new attention reaches it. Many of the sleeping gods of legend are of this kind. A power without a core simply dissolves. A power whose worship has ended but whose rituals continue out of habit may keep its name while doing nothing, and worshippers cannot distinguish its silence from a deliberate refusal to answer. When a power dissolves, another, younger pattern may take over its name and receive the prayers, offerings, and mana intended for the original.

Some powers are formed directly by worship, from the gathered remnants of many dead and the attention around them. City gods, the collective ancestors of a lineage, and the saints of popular devotion are often of this kind. They have little or no core for a long time, and they are the most changeable of all powers.

### Division

A power fed by two peoples whose beliefs conflict, and too weak to reshape their worship (see the Template Law), has its face pulled toward two incompatible shapes. If the pull lasts, the face can stop holding together as one self and part in two, each half fed by one people. Worship cannot reach the core, so a power whose face has parted remains one power showing two faces. The core divides only when it is injured: a concentrated eroding working along the same fault, or a violent wound of similar force, can tear it. The two powers that result share their oldest memories and nothing learned since. Each must meet the Persistence Condition on its own share of the supply, so the weaker half usually dwindles into a minor spirit over the following generations. Divided powers may treat each other as rivals, as kin, or as the same god misunderstood, depending on what their worshippers believe.

---

## 7. The Afterlife

There is no afterlife in the sense most believers intend, and the self does not continue after death. However, each of the major types of afterlife belief is based on a real process, so each is partly correct.

Belief in the continued presence of the dead is based on remnants. A recently dead pattern can persist for a time and can be contacted, which is why rites for honouring and consulting the dead are ancient and widespread and produce real results. What responds, however, is a fading remnant that loses coherence over the years and takes on whatever the living imagine of it, rather than the actual person. Without sustained attention, it disappears within a few generations.

Belief in rebirth is based on two processes. The first is the recycling of mana: the mana that held a person disperses at death and is later taken up by new life, so the energy of the dead repeatedly returns to the living. The second process involves more than energy. As a strong, well-defined pattern dissolves, it can press part of its shape onto a life forming nearby. The result is a line of descent from pattern to pattern, separate from the descent of bodies through birth. What is transferred is structure, not identity: a temperament, an aptitude, or sometimes a fragment that appears in the new life as a memory of something it never experienced. No self crosses over, and the new life is its own. The belief, found in some traditions, that a child carries an older soul is not entirely invented; it reflects this transfer, misunderstood. The transfer is rare, because most dissolving patterns are too weak to leave a mark, and what passes is only partial.

Belief in union with a god is based on absorption. The devout followers of a strong power may indeed have their dissolving remnants drawn into it, as promised, but no self survives the process. The remnant becomes part of the power, and no individual remains to experience it. The union also lasts only as long as the power does: when the power dissolves, everything it absorbed dissolves with it.

---

## 8. Time and Foreknowledge

Time in the material world moves forward in a single line and does not reverse, branch, or repeat. The substrate, however, carries the momentum of past patterns and tends toward certain futures without fixing them. Divination is the reading of these tendencies, not the perception of a settled future, and it is therefore unreliable. A skilled diviner reads the substrate's tendencies well enough that predictions come true often enough to keep the practice respected, but they also fail often enough to ruin people who rely on them. No form of foreknowledge is certain.

Certain physical events, especially eclipses and some alignments of the celestial bodies, coincide with measurable shifts in the substrate, including local thinning. This gives a few astrological systems some genuine predictive value, mixed in with a great deal that has none. It is part of why so many incompatible systems exist alongside one another: each has identified a real correlation and built a structure of invented meaning around it.

Scholars describe these regularities as the Horizon Rule and the Eclipse Correlation (see section 13). Why eclipses affect the substrate is not known in the world.

---

## 9. Magic

Magic is the act of a living self reaching into the substrate beyond its own body. It is the same activity as life, the holding and shaping of pattern, directed outward instead of inward. A magician does deliberately, and outside the body, what every living thing does automatically within it.

### Aptitude

Everyone is capable of magic, because it is only life directed outward. Two things determine what a person can do. The first is sensitivity, or how deeply they can reach into the substrate. The second is surplus, or how much mana they can spare beyond maintaining their own pattern.

Sensitivity varies widely and is partly hereditary. It runs unevenly in families, so that sensitive parents usually but not always pass it on, and a strong talent can appear in a family that has shown none for generations. Sensitivity can also be inherited from the dead, when a strongly sensitive pattern marks a new life as it dissolves. On its own, however, sensitivity does nothing. Acting on the substrate requires training, and a person's inborn sensitivity only sets the limit that training can reach. High sensitivity is uncommon, which is why magicians are few.

### Operations

Magic is not a fixed set of effects such as fire or frost. It consists of a small number of operations performed on pattern itself, and every named form of magic is one of these operations or a combination of them.

**Reading** is perceiving the patterns held in the substrate. It is the cheapest operation, and much of it costs almost no mana, so nearly everyone can do a little of it. It underlies divination and the reading of omens, the tracking of a thing by the trace it leaves, the diagnosis a healer makes before a cure, dowsing for water, metal, or mana, the sensing of remnants, powers, and thin places, and the judging of a thing's nature, age, or history. Speaking with the dead is also reading, since a remnant answers only because its pattern can still be read. Reading something far away requires first reaching it through coupling or conveyance.

**Impressing** is forcing a new pattern onto the substrate until matter takes it on. It is the most demanding operation, because matter resists any shape that is not already its own, and overcoming that resistance costs mana. It includes the conjured effects, such as flame, light, force, and the movement of objects by will, as well as more difficult work: transmuting one substance into another, creating illusions, changing a body's form, animating lifeless matter into something that moves, raising storms, and building a new ward or barrier. Inscription and enchantment are forms of impressing meant to last, in which a pattern is driven into an object so firmly that the matter holds it without further effort.

**Sustaining** is feeding mana to a pattern that would otherwise weaken, in order to keep it as it is. It includes healing, in which a failing body is helped to hold its own shape; the preservation of food, flesh, and objects against decay; holding something in stasis; and maintaining any impressed work, such as a ward, a construct, or an illusion, that would otherwise fade once it was left unfed. A magician can also use it to slow their own aging, by sustaining their pattern against the gradual dissolution of age, which is why some grow unusually old and unusually worn. Feeding a dead pattern is the same operation, and is the reason a tended ghost can persist.

**Eroding** is accelerating a pattern's dissolution. It requires some mana to begin, but a dissolving pattern releases its own mana as it comes apart, so eroding can cost the user very little or even return more mana than it took. It includes curses and blights that break down health, luck, or coherence; rot, rust, and the destruction of matter; severing a bond or connection; breaking another magician's ward or enchantment; banishing or destroying a remnant or power; and true-killing, the complete destruction of a self so that nothing can persist. It is dangerous nonetheless, because the dissolution it starts can spread back to the one who began it.

**Coupling** is linking two patterns so that each affects the other, after which anything done to one is done to both. All sympathetic magic depends on it, including the use of a doll, a lock of hair, a name, or a drop of blood to affect a person. So do bonds and oaths, the joining of two minds in thought or feeling, the link between a magician and a familiar, and the connection through which a curse is delivered at a distance. A priest drawing on a power is using coupling, as is the possession of a body, in which the link is opened and a new pattern is then impressed across it.

**Conveyance** is moving a pattern through the substrate from one place to another. Because the substrate underlies every location at once, a pattern does not have to cross the space between two points and can instead pass through the medium common to both. Matter resists being moved, however, so conveying a large amount of it, or moving it a long way, is expensive. Conveyance includes moving from one place to another, summoning an object to the hand, banishing something to elsewhere, and sending words, images, or a power's presence over a long distance.

A wall of flame is an impressed pattern that matter releases as heat, which is very wasteful, and skilled magicians regard such effects as among the crudest uses of the substrate. Most real workings combine several operations: an illusion is impressed and then sustained, a curse is coupled and then eroded, and a reanimated corpse is impressed into motion and held in place by sustaining. The most refined magic is usually the least visible.

### Traditions

The substrate has no categories of its own. Its patterns are not labelled or sorted the way a mind sorts things, but exist all together at once. To work on the substrate, a magician must impose some structure on it, a way of dividing it into units the will can grip. This structure is a tool for directing intent and does not describe the substrate accurately. The substrate responds to disciplined intent regardless of the framework used.

For this reason, magical traditions differ from one culture to the next, and their methods often cannot be combined. One tradition grips the substrate through precise names, another through sustained song, another through written symbols, another through inherited blood, and another through hunger or trance. Each method works, and each is incomplete. A magician trained in one tradition may be unable to teach one trained in another, and the two may not even agree that they are doing the same thing. There is no universal magic and no shared vocabulary of practice, and methods that spread from one culture to another tend to change in the process. Systems that treat magic as the manipulation of physical elements are only one tradition among many and are no more accurate than the rest. They describe one culture's way of working with the substrate, not the substrate itself.

---

## 10. Laws of Working

### The General Cost Equation

```
M = [ I · ε · (1 + τ₀ / τ) + ΔE ] · e^(d_eff / λ)
```

The mana needed for a working depends on four things:

- **Pattern cost** (`I · ε`): the amount of organisation imposed.
- **Speed** (`1 + τ₀ / τ`): faster workings are more wasteful, where `τ` is the time taken and `τ₀` is a natural time scale. Closing a wound over three days is cheap, while closing it instantly is very expensive.
- **Energy** (`ΔE`): any net material energy added. Energy drawn from the surroundings, such as heat, gravity, or wind, costs nothing beyond the pattern needed to direct it. Much of practical skill consists in reducing this term.
- **Distance** (`e^(d_eff / λ)`): the cost rises exponentially with effective distance.

Healers knew the speed rule, and sympathetic magicians knew the distance rule, long before either was written as an equation.

### The Affinity Principle

```
d_eff = d · (1 − φ)
```

A link to the target, such as hair, blood, a true name, or a personal possession, gives an affinity `φ` between 0 and 1, which shortens the effective distance. With a perfect link, distance ceases to matter. This principle is the formal basis of sympathetic magic and explains why curses so often require a part or possession of the victim, and why many cultures keep their true names secret.

### The Reading Principle

Reading imposes no pattern, so it has no minimum cost. Storing what has been read does have a cost, because recording information means overwriting something else, at `ε` per unit. A reader can perceive almost without limit but can retain only as much as they can pay to record. This is the accepted explanation for the forgetfulness common among heavy diviners, and some traditions deliberately train diviners to forget.

### The Flow Law

```
J = −κ · ∇μ
μ = ρ_M / C(σ) + γ · h
```

Mana flows from regions of high potential to regions of low potential, at a rate set by the conductivity `κ`. Potential is the local density of mana `ρ_M` divided by the substrate's capacity `C`, plus a small term proportional to elevation `h`. Capacity rises with substrate density. Dense, low-lying ground therefore holds large amounts of mana at low potential, which is why mana collects there and drains from high ground.

### The Mana Engine Limit

```
η ≤ 1 − μ_low / μ_high
```

A device that does work using mana flowing from a region of high potential to one of low potential can convert at most the fraction `η` of that mana into work. This is the founding law of artificery. It explains why mana-powered mills are built near mana-rich ground, why they fail on drained ground, and why each mill lowers the potential of the land around it, producing mill-blight.

---

## 11. Laws of Conveyance and Matter

### The Conveyance Balance

An object moved by conveyance keeps its energy and momentum, so the worker must pay for any difference between its starting and ending positions. This includes differences in height and differences in the motion of the ground. Because the world rotates, the ground near the equator moves at several hundred metres per second, while the ground near the poles hardly moves. An object conveyed a long way east or west, or between very different latitudes, without paying for this difference arrives moving very fast relative to the ground.

For this reason, sending words, images, and the presence of a power over long distances is common, while conveying people or goods over long distances is rare, expensive, and dangerous. Early attempts led to a number of well-recorded deaths.

The rotation energy is rarely the largest cost, however. Conveyance must also carry the object's pattern intact, at a cost that rises with its size and with distance. A short written message is about one chirsokh and costs a few dozen hirhap to send a thousand kilometres, or about one hirhap between two linked message-stones. A human body is about ten million chirsokh, so conveying a person costs millions of hirhap, about a year's surplus for a town of a few thousand. Unpaid rotation energy is what makes failed conveyances deadly. A traveller who arrives without it hits the ground at the speed of the ground they left.

### The Matter Barrier

Matter is the deepest and most stable form of pattern. Theory predicts that unmaking it would release its full stored energy, `m · c²`, but only after an activation barrier `B_m` has been overcome. The barrier is extremely high, so the reaction does not occur naturally and cannot be started by ordinary workings. The prediction followed from the Law of Equivalence and was one of the first major theoretical results after it.

The same reasoning sets the costs of conjuration and transformation. Creating matter from nothing costs at least `m · c²`, which is effectively impossible, so conjured objects are in practice brought from elsewhere, assembled from nearby material, or consist of energy alone, such as fire, light, or force. Transforming matter costs only the pattern cost plus the energy difference between the original and the result. Reshaping an object is cheap, changing one compound into another is moderate, and changing one element into another is very expensive.

`B_m` is not a coherence barrier. A pattern's coherence barrier `Q` sets how fast it loses organisation (the Dissolution Law), while `B_m` sets whether matter can be unmade and its energy released. Matter has both: a coherence barrier so high that its pattern does not measurably dissolve, and the activation barrier `B_m` beneath it. Lowering `B_m` would make unmaking easier and, by the Criticality Criterion, could make it self-sustaining.

**Barriers and immortality.** Raising a pattern's own coherence barrier is cheap, by the same reasoning as Erosion Leverage, but a high barrier means a narrow structure that does not change. A self that raised its own barrier toward matter's would become a core: deathless, but unable to learn or change. Theory also allows a barrier to be imposed on a pattern from outside, as a shell, so that the pattern within almost stops dissolving without hardening. Such a shell is not part of the pattern's own structure, so it relaxes and must be renewed, and raising it anywhere near matter's level takes far more energy than any mana supply can give. The only source large enough is the unmaking of matter, so a pattern kept by such a shell would slowly loosen the matter around it. No shell of this kind is known today. Scholars of the Gnosiclysm believe its makers sought one, and that the weapon that ended their civilization came from the same research turned around.

### The Criticality Criterion

```
k = (energy captured by neighbouring matter per unmaking) / B_m
```

If `k` is less than one, an unmaking reaction dies out. If it is one or greater, the reaction sustains itself. Whether a self-sustaining reaction is physically possible is unknown.

Research in this area is forbidden in many polities, in several on pain of death. The criterion circulates anonymously, because its author was executed under these laws. Some scholars believe a damaged version of it appears in one of the surviving ancient texts. See **The Gnosiclysm**.

---

## 12. Cost and Limits

Magic draws on mana, and a magician has only a limited amount to spare. Light work spends the surplus and causes no harm. Reaching beyond the surplus means spending the mana that holds the magician's own pattern together. This does not cause ordinary tiredness but a breakdown of the self, including gaps in memory, loss of personality, and loss of definition, and if pushed far enough, the magician begins to dissolve while still alive. Those who work at their limit for a long time become strange and can deteriorate into a state resembling madness. This is the main reason magic does not dominate the world even though everyone is capable of it. Sustainable practice is small and slow, and those who hold great power tend to be old, careful, partly dissolved, or short-lived.

Several factors affect the cost of a working. Sudden change costs far more than gradual change: a wound closed over three days is cheap, while the same wound closed instantly is very expensive. Distance and unfamiliarity also raise the cost, because a magician works most easily on what is nearby and well known. Location matters as well, since the substrate is uneven: where it is dense and mana collects, magic is easy, and where it is thin, magic is difficult or impossible.

A magician does not have to use their own mana. A dying pattern releases its mana as it comes apart, and that release can be captured and used, which is the basis of sacrificial rites and the reason they often require a death. A priest uses not their own mana but a power's, drawing on a reservoir far larger than any individual could hold; this is why priestly workings can far exceed what a lone magician can do, and why they involve dependence on, and obligation to, the power being used. A magician can also petition a power to act on their behalf, paying in attention or offerings. These four sources, a magician's own surplus, a captured death, a borrowed power, and a petitioned power, supply the same set of operations.

A congregation engaged in sustained worship is carrying out the impressing operation without realising it, building and feeding its god with mana gathered over generations. Creating a god and casting a spell are fundamentally the same act, differing only in scale and duration.

### Laws of application

The laws of application apply the General Cost Equation to particular operations and kinds of working. They are partly derived from the fundamental laws and partly fitted to measurement, so most contain coefficients that vary between traditions and places. They are the main mathematical content of practical training. Figures are given in the standard units, the hirhap and the chirsokh (see section 13), at standard agitation.

#### The Tradition Efficiency

The General Cost Equation gives the minimum cost of a working. A real tradition performs each operation with an efficiency between 0 and 1, recorded in the comparative tables of the systematics of traditions, and pays the minimum cost divided by that efficiency. The wasted mana becomes heat and stray marks on nearby patterns. A tradition badly suited to an operation therefore pays more and leaves more side effects, which is why practitioners who work outside their tradition's strengths are known for scorched rooms and uneasy neighbours.

#### The Draw Limit

A worker can spend mana only as fast as it is supplied. There are three sources: the surplus their own body converts, stored mana such as battery wood, and inflow from the ground. Ground inflow is limited by the substrate's conductivity, the area the worker draws from, and the difference in mana potential between the ground and the worker. On drained ground that difference is small, so large workings fail there however skilled the worker. Most of the craft of ritual sites, circles and long chants consists of widening the area drawn from or raising the difference in potential.

#### The Overdraw Rule

A worker who spends faster than their sources supply draws the difference from their own pattern. The damage is measured in chirsokh of the worker's own organisation. Small overdraws cause nosebleeds, tremors, greying hair and lost memories. Large ones cause lasting injury or death. Medical thaumaturgy treats overdraw injuries as a distinct class of wound, and they are the most common cause of death among practitioners.

#### The Divination Cost

```
M_div ≈ I_rec · ε · e^(t / τ_c) · e^(d_eff / λ)
```

This combines the Horizon Rule with the Reading Principle. Perceiving is free, but recording what is perceived costs `ε` per unit, and holding a reading's accuracy further ahead requires repeating it and recording more. The cost therefore grows exponentially with the look-ahead `t`. In a tradition with a time constant of about a month, a reading of next month's harvest costs about three times as much as a reading of tomorrow's, and a reading a year ahead costs about two hundred thousand times as much. Long-range prophecy is therefore either the work of powers, which have far larger supplies, or not real divination at all.

#### The Lifetime Rule

```
I₀ = I_min · e^(r · T)
```

An impressed pattern left without upkeep loses organisation according to the Dissolution Law. To keep it above its working minimum `I_min` for a time `T`, it must be impressed larger at the start. Each additional half-life of lifetime doubles the starting size, so a ward meant to last ten half-lives must begin about a thousand times larger than its working minimum. This is why lasting enchantments are made only on materials with a high coherence barrier, which have a small `r`, and why most wards are renewed on a schedule instead of being made to last.

#### The Healing Cost

Healing is impressing combined with sustaining. It restores the wound's organisation at the cost given by the General Cost Equation, which rises steeply with speed. For the human body the natural time scale is about one day. It does not create flesh. New tissue has a chemical energy that must come from the patient's own reserves or be supplied as food.

A broken forearm is about 200 chirsokh. Healed over a week, it costs about 120 hirhap, within the surplus of a trained healer working for a few days. Healed in a minute, it costs about 150,000 hirhap, which no single healer can supply. Fast healing also leaves patients starving and exhausted, so healers feed patients before and after a working, and starving patients heal badly.

#### Holds

A hold keeps a living body from dying by supplying its pattern with mana continuously from outside, under the Maintenance Law. It does not defeat dissolution but repairs it as fast as it happens, and it lasts only as long as its supply. A hold also stops the body's own processes, because pattern work cannot supply the chemical energy a living body burns: a held body neither eats nor ages. Each repair restores the pattern to the snapshot taken when the hold began, so whatever the held person might experience is overwritten before it can set into memory, and they experience no passage of time. Repair is never perfect. What the restoration misses accumulates as drift and as fragments of half-lived time, so those held for long wake damaged. Holds are cheapest on dense ground, where repair is cheap and decay slow (the Density Relation), and the best couple the held pattern to a dense place that supplies it, as in the Held Valley. Every hold depends on its supply: keepers who stop feeding it, or a heavy draw on the ground nearby, let it fail.

#### Erosion Leverage

```
r' = r · e^(ΔQ / (k_s · T_s))
M_erode = I · ΔQ · e^(d_eff / λ)
```

An eroding working lowers a pattern's coherence barrier by `ΔQ`. The cost rises in proportion to `ΔQ`, but the dissolution rate rises exponentially. Lowering the barrier by twice the local agitation energy, which costs about one and a half hirhap per chirsokh, makes the pattern dissolve about seven times faster.

Together with the Lifetime Rule, this sets a basic asymmetry. A defender pays exponentially for each additional half-life of a ward, while an attacker pays only in proportion for an exponential increase in its decay. Destroying is cheaper than making. This is the formal reason that curses, blights and ward-breaking are cheap compared with the work they undo, and why defensive traditions rely on constant renewal.

#### The Curse Balance

Living things sustain their own patterns. An eroding working against a living target does lasting harm only if the extra dissolution it causes outruns the target's own repair power. Healthy people therefore shake off weak curses without noticing them, while the sick, the old, the starving and the grieving, whose repair power is low, are vulnerable. Most curse traditions wait for their targets to weaken, and most counter-curse practice consists of feeding, resting and caring for the target.

#### The Backflow Rule

A coupling transmits a fraction of any change from one linked pattern to the other, falling exponentially with effective distance. The fraction is the same in both directions. Whatever a caster sends along a link can travel back to them at the same strength, so harm done to a well-linked target can return to the caster. Traditions of sympathetic magic protect their workers with intermediaries, such as effigies, assistants, animals or sacrificed objects, placed on the link to absorb what returns.

#### Reference figures

These figures are approximate, given at standard agitation, and assume a tradition of average efficiency. Costs on quiet ground are lower.

| Quantity | Approximate value |
|---|---|
| A person's daily food | 250 hirhap |
| A labourer's day of work | 40 hirhap |
| Daily mana surplus of an untrained person | 2 to 5 hirhap |
| Daily mana surplus of a trained practitioner | 20 to 60 hirhap |
| A short written message | 1 chirsokh |
| A simple ward sign | 1 to 5 chirsokh |
| A standard cut | 1 chirsokh |
| A broken forearm | 200 chirsokh |
| A persisting remnant of an ordinary person | 10,000 to 100,000 chirsokh |
| A whole human body | about 10 million chirsokh |
| Holding a human body in stasis, per day | about 170,000 hirhap |

The last figure explains why stasis is known only from places where a body has been coupled to the mana of a whole valley.

---

## 13. Thaumaturgy

**Thaumaturgy** is the scholarly study of magic: of the substrate, of mana, and of the operations that living things and powers perform on them. It is a research discipline rather than a practical one. Thaumaturgists study how magic works and why, while practitioners are trained separately in schools of applied magic. The two fields overlap, and many thaumaturgists are practitioners, but they are distinct professions with different institutions.

There is no universal way of practising magic. Each culture works through its own tradition, using names, song, written symbols, blood, trance, or other means. Thaumaturgy therefore proceeds comparatively. Thaumaturgists study many traditions, measure what each can and cannot do, and look for the general principles that lie beneath all of them, in the same way that linguists study many languages to find the principles common to human language.

The discipline has two main branches.

**Quantitative thaumaturgy** studies the general laws of magic, stated mathematically. It is young: most of it dates from the last two centuries, and its central result, the Law of Equivalence, from about a century ago. Its best-established part is mana theory and the costs of workings, which made mana-based industry possible. Its more ambitious part is the substrate-and-pattern model: the claim that matter, life, magic, the dead and the powers are all patterns in one underlying substrate. A minority of thaumaturgists, mostly in a few academies, hold this model. Many colleagues regard it as an elegant overreach, and religious authorities almost everywhere reject it or have never heard of it. The true laws, which this school has only partly found, are given in sections 2 to 12 of this article.

**Qualitative thaumaturgy** studies particular kinds of patterns, workings, materials, and traditions, and how to identify, combine, and use them. It is the older and larger branch, and it produces most of the knowledge that practitioners and artificers use. Its relationship to quantitative thaumaturgy is similar to the relationship between the study of particular substances and reactions and the study of the general laws of energy and rates that govern them.

#### Methods

Thaumaturgy combines several methods:

- **Comparative study** of magical traditions, including the collection and translation of texts and the observation of practitioners.
- **Controlled experiment.** Standardised workings are performed under varied conditions and the results measured. Experiments require practitioners, so research teams usually pair theorists with sensitive practitioners.
- **Surveying.** Substrate density, agitation, and mana potential are measured across regions and mapped.
- **Mathematical theory.** Laws are stated as equations, and new results are derived from them and then tested.

#### Measurement

Mana cannot be observed directly, so it is measured through its effects. Comparing traditions required units based on workings that every tradition can perform, so that results from a song-mage, a name-carver and a trance healer could be set side by side. The academies chose two such workings: warming water, which every culture does for cooking, washing or tea, and closing a cut, which every healing tradition knows. The resulting units are now standard across the academies of both continents. Their names are learned compounds in Retachiw, the academies' shared language.

- **The hirhap** ("warm-water," from *hir*, warm, and *hap*, water) is the unit of mana and energy. It was defined as the mana that warms one standard cup of water from the temperature of melting ice to blood warmth, corrected for the efficiency of the tradition performing the working. After the Law of Equivalence was established, the hirhap was recognised as a unit of energy like any other. It is a small amount, about the energy in a bite of bread.
- **The chirsokh** ("healing-cut," from *chirs*, healing, and *okh*, cut) began as a healers' unit of work: the effort of closing a standard cut, a clean cut through the skin one thumb-width long, closed slowly enough that speed adds no cost. Healers used it to compare cures. The pattern school reinterprets it as a unit of "pattern size" and gives the sizes of wards, wounds and bodies in it. Outside that school it remains a healers' and ward-makers' measure of effort.

The pattern school links the two units by its Law of Least Cost. Under the standard agitation of the calibration hall where the units were fixed, imposing one chirsokh costs at least about half a hirhap. On quieter ground it costs less, and on agitated ground more.

Mana potential is measured with instruments that register the direction and strength of mana flow. They are less than a century old, and the mills depend on them. What the pattern school calls substrate agitation is measured indirectly, from how fast a standard ward fades at a given place. Its "substrate density" is an inference from that, and only adherents of the model use the term.

#### Practitioners and theorists

Only sensitive people can perform experiments, but sensitivity does not make someone a good theorist, and practitioners find it difficult to describe their own perceptions objectively. Non-sensitive scholars can build models and instruments but cannot test them directly. Most research is therefore done in pairs or teams, and the relationship between theorists and practitioners is a long-standing source of tension within the discipline.

---

### Qualitative thaumaturgy

Qualitative thaumaturgy is research into particular patterns, workings, materials, places, and traditions. It differs from the training given in schools of applied magic: those schools teach practitioners to perform workings, while qualitative thaumaturgists investigate how workings behave, how to identify them, and how to design better ones. Most of its results are descriptive or practical rather than mathematical, and many of its findings cannot yet be predicted from the quantitative laws. Its main subfields are described below.

#### Systematics of traditions

This field describes and classifies magical traditions. It records each tradition's method (such as names, song, written symbols, blood, or trance), which operations it performs well or poorly, how it is taught, and how it has spread and changed over time. Its main products are large comparative tables of how efficiently each tradition performs each operation, and family trees of traditions descended from common ancestors. These tables supplied the evidence for the Principle of Traditions.

#### Pattern morphology

This field exists only within the pattern school. It describes and classifies what the school takes to be kinds of patterns: living patterns, remnants, powers, impressed patterns, the patterns of places, and the patterns of recurring processes. Each kind has characteristic features that a skilled reader can recognise, and the field produces keys for identifying them.

Because the substrate has no categories of its own, every classification is imposed by the scholars who make it. Several rival systems are in use, each suited to different purposes, and debates between them are long-running. Most scholars accept that no system is correct in any absolute sense.

#### Analytical thaumaturgy

This field develops methods for determining what is present in a place or object, or what has been done to it. Its work includes:

- detecting curses, wards, couplings, and enchantments
- identifying the tradition that produced a working from the traces it leaves
- measuring the mana content of materials
- dating patterns by how far they have dissolved, using the Dissolution Law, which allows remnants, relics, and enchanted objects to be dated

Analytical methods are used in medicine and in law. In many courts, a thaumaturgist's analysis is accepted as evidence that a curse was cast or a ward was broken.

#### Composition of workings

This field studies how operations can be combined into compound workings. It examines which combinations are possible, in which order the operations should be performed, how to reduce costs, and what side effects a working produces, such as waste heat, unintended couplings, or stray marks on nearby patterns. It also studies the translation of workings from one tradition into another, which is often difficult and sometimes impossible. The field produces manuals of tested compound workings, which are among the most valuable texts in the discipline.

#### Thaumaturgical materials

This field studies substances with useful properties for magic, including:

- materials that store mana, such as battery wood
- materials that hold impressed patterns for a long time, used in wards and enchantments
- materials with high affinity for particular targets
- materials that block coupling or reading, used to shield objects and people from distant workings

The oldest works in this field are tables of correspondences, which list substances believed to work well together. Many of these tables contain accurate observations mixed with errors and religious associations. The field overlaps heavily with alchemy and metallurgy and supplies much of the knowledge used in artificery.

#### Substrate geography

This field surveys and describes regions according to their substrate density, agitation, mana potential, and mana flow. It maps mana-rich and drained ground, describes magical and abnormal places, and studies how mana moves across a landscape over the seasons. Its results are used to site shrines, mills, and settlements, to predict the spread of mill-blight, and in agriculture.

#### Study of remnants and powers

This is the smallest and most contested field. A handful of scholars try to describe how the dead and the powers respond to ritual, offerings and worship, and how they change over time. They cannot measure a god. Their evidence is mostly comparative: temple records, the histories of cults, the ledgers of oracles, and testimony. The conclusion of the pattern school, that gods are sustained patterns shaped by their worshippers, is a theory. Most scholars think it unproven, and every major religion that knows of it considers it false or blasphemous. Much of the field's work is done by scholars working inside religious institutions, who frame it in their own theology.

#### Medical thaumaturgy

This field studies healing workings, the injuries caused by overreaching, the inheritance of sensitivity, and the marking of children by dissolving patterns. It is shared with the study of medicine, and most of its researchers are trained in both.

#### Relationship between the branches

Quantitative thaumaturgy explains why workings behave as they do, but it cannot yet predict most of the specific results that qualitative thaumaturgists discover, such as which tradition will perform a given operation best or which material will hold a given ward longest. Qualitative research supplies much of the data on which quantitative laws are tested.

The two branches have a long rivalry. Quantitative thaumaturgists have often dismissed qualitative work as the collecting of recipes, and qualitative thaumaturgists point out that most of the discipline's practical discoveries came from their branch.

---

### Empirical rules and open problems

Several regularities are well established but not explained:

- **The Eclipse Correlation.** Wards fade faster, and mana instruments register disturbance, during eclipses, by an amount that depends on how complete the eclipse is. It was discovered by astronomers rather than thaumaturgists and is one of the major unsolved problems of the field.
- **The Horizon Rule.** Diviners in many traditions have long known in their own terms that readings blur with distance in time. Scholars have formalised this: the accuracy of divination falls roughly exponentially with how far into the future it reaches, `accuracy ∝ e^(−t / τ_c)`. The time constant `τ_c` varies between traditions and between places, for reasons that are not understood.
- **The Principle of Traditions.** Every magical tradition studied so far uses the same six operations, but each tradition's efficiency at each operation varies widely. This is the central finding of comparative thaumaturgy. Why the substrate responds to such different methods, and why each method suits some operations better than others, is an open question.
- **The nature of the substrate.** Why the substrate exists, why its density varies, and why the substrate constant has the value it does are unknown.
- **The converter problem.** Why only living patterns and powers can convert material energy into mana is unknown.
- **The criticality question.** Whether a self-sustaining unmaking reaction is possible is unknown, and research into it is largely forbidden.

---

### History

#### Empirical traditions

For most of history, magic was studied only within individual traditions, as a body of practical rules passed from teacher to student. Many of these rules were accurate. Healers knew that slow cures cost less than fast ones, sympathetic magicians knew that links to a target reduce the effect of distance, and priests knew that frequent ritual keeps a power stronger than occasional ritual. None of these traditions had a general theory, and each explained its rules in its own terms, usually religious ones. In modern terms, this was qualitative thaumaturgy without a theoretical basis, and much of the later qualitative branch grew directly out of it.

#### Comparison and measurement

Thaumaturgy as a discipline began when scholars in large, literate societies began collecting and comparing the practices of many traditions. This required translation, travel, and institutions able to support long-term research: the academies revived about 900 years ago, with Classical Retachiw as their shared language. For most of the following centuries, the work was comparative and descriptive: tables of traditions, correspondences and materials. The first standardised units, the first surveys of mana-rich and drained ground, and the empirical rule now called the Dissolution Law (that wards and enchantments fade at a regular, datable rate) came from this long period. Much of it is credited to one major civilization's scientific golden age.

#### The unification

The Law of Equivalence, about a century ago, was established by experiments showing that a given amount of mana always produced the same amount of heat or mechanical work, whatever tradition performed the working. It is credited to scholars of one of the great academies, though a rival civilization claims priority for parts of it, and the question remains disputed.

The unification transformed the field, and the world. It gave artificery a theoretical basis, and within a few decades it led to the first mana mills and the start of mana-based industry. It also produced the substrate-and-pattern model. Its proponents derived the Law of Least Cost and the Maintenance Law, claimed to have measured a substrate constant, and predicted the Matter Barrier. The mills' success lent the model prestige, but most of its wider claims remain disputed. It also changed the qualitative branch, as many older rules and tables were reinterpreted in terms of energy and cost, and some were shown to be wrong.

#### The Rewriting Theorem

An early, notorious proposal of the pattern school, the Rewriting Theorem, held that every sustained pattern is replaced by its worshippers' beliefs at the rate it would otherwise dissolve, `f(t) = e^(−r·t)`, so that an ancient power would keep nothing of its origin. It fitted studies of young cults and ancestor spirits, and several priesthoods condemned it. Some scholars associated with it were persecuted.

The theorem was later abandoned even by most of the school, because of reports of powers that recalled events far older than any of their worship, including powers that answer in dead languages. A few of its scholars proposed in its place what this article calls the Template Law. Within the world it is a speculative hypothesis, discussed in a small literature and unknown to almost everyone else. The few priesthoods that heard of the Rewriting Theorem cite its abandonment as a vindication.

#### After the unification

The prediction that matter holds an enormous amount of stored energy produced a strong reaction. Older religious prohibitions on related questions were revived, prophecies associated with the legend of the Gnosiclysm gained new followings, and many polities passed laws forbidding research into the unmaking of matter. Some scholars were executed under these laws.

---

### Training

Thaumaturgy is among the most mathematically demanding fields of study. Its laws involve exponential growth and decay, logarithms, rates of change, and flows across space, and its practical problems require solving equations that describe change over time.

The field's needs have shaped the development of mathematics itself. The study of dissolution and maintenance drove the systematic study of exponential and logarithmic relationships, and large tables of logarithms and exponentials were first compiled for thaumaturgical calculation. The study of how patterns change over time, and of how mana flows across a landscape, contributed to the development of methods for calculating rates of change and accumulated totals.

A thaumaturgist's training typically includes:

- **Mathematics:** arithmetic, geometry, algebra, logarithms and exponentials, and the methods of rates and accumulation.
- **Natural philosophy:** mechanics, heat, and optics, since thaumaturgy now shares its central quantity with them.
- **Languages and philology:** the languages and scripts of the traditions being studied, including dead and liturgical languages.
- **Comparative traditions:** the methods and beliefs of many magical traditions.
- **Experimental method:** the design of controlled workings, measurement, and the use of instruments.

Students in the qualitative branch need less advanced mathematics but more training in materials, analytical methods, and the traditions they specialise in. Non-sensitive students study the same curriculum and specialise in theory and instrumentation. Sensitive students also receive practical training, usually in partnership with a school of applied magic.

---

## Appendix: Symbols and units

| Symbol | Quantity | Notes |
|---|---|---|
| `E` | material energy | heat, motion, light, chemical energy |
| `m` | mass | |
| `U` | substrate energy | energy stored in the substrate |
| `S` | substrate entropy | the disorder of the substrate |
| `σ` | substrate density | grows as land ages |
| `T_s` | substrate agitation | the background noise that pulls patterns apart |
| `M` | mana | the substrate's free energy |
| `μ` | mana potential | determines the direction of mana flow |
| `κ` | conductivity | how easily mana flows through the substrate |
| `I` | pattern size | measured in chirsokh |
| `Q` | coherence barrier | how strongly a pattern resists dissolution |
| `r` | dissolution rate | |
| `ε` | least cost | minimum energy per unit of pattern |
| `k_s` | substrate constant | universal; links pattern to energy |
| `λ` | coupling length | the distance over which coupling weakens |
| `φ` | affinity | strength of a link to a target, 0 to 1 |
| `A` | supply | total mana reaching a sustained pattern |
| `ρ` | shaping share | share of its repair a power shapes itself |
| `η` | efficiency | of a tradition at an operation, or of an engine |
| `τ_c` | horizon constant | sets how fast divination loses accuracy |

| Unit | Measures | Definition |
|---|---|---|
| hirhap ("warm-water") | mana and energy | the mana that warms one standard cup of water from melting ice to blood warmth |
| chirsokh ("healing-cut") | pattern size | the organisation restored in closing a standard cut, one thumb-width long |
