#!/usr/bin/env python3
"""Writes wordlist.tsv. Entry: meaning, optionally '!' (keep if at all possible: resists borrowing) or '~' (borrowed easily).
Block head: domain | tier | default borrowing | condition."""
B = r'''
@pronouns and small words|core|low|
I!; you (one)!; he, she, it!; we (with you)!; we (without you)!; you (many)!; they!; this!; that!; who; what; where; when; how; why; not!; no; yes; and; or; if; because; all; some; none; other; same; only; again; very; perhaps; here; there; now; then; soon; long ago; always; never; already; self
@numbers and measure|core|low|
one!; two!; three!; four!; five!; six; seven; eight; nine; ten!; twenty; hundred~; thousand~; half; first; last; many; few; enough; count; measure; heavy load (a unit)~; a pace or arm's length (a unit); a day's journey (a unit); pair; part, share
@people|core|low|
person!; man!; woman!; child!; boy; girl; infant; old person; name!; a people, folk; friend; enemy; stranger; guest; neighbour; crowd
@kin|core|low|
mother!; father!; elder sibling!; younger sibling!; son; daughter; grandparent; grandchild; mother's sibling; father's sibling; husband; wife; parent-in-law; ancestor; clan, lineage; household; orphan; widow, widower
@body|core|low|
head!; hair!; face; eye!; ear!; nose!; mouth!; tooth!; tongue!; neck; throat; shoulder; arm; hand!; finger; nail, claw; chest; breast; back; belly; heart!; liver!; lung; bone!; skin, hide!; blood!; flesh; fat; leg; knee; foot!; voice; breath; tear; sweat; spit; urine; dung; body; tail!; horn!; wing; feather!; egg!; scar
@body actions and states|core|low|
see!; look at; hear!; listen; smell; touch; taste; eat!; drink!; bite!; chew; swallow; suck; breathe; cough; vomit; laugh; weep; sing; sleep!; dream; wake; be born; bear a child; grow; live!; die!; kill!; be ill; heal; ache; bleed; be tired; hunger; thirst; fear; blush
@movement and position|core|low|
go!; come!; walk; run; climb; fall; jump; swim; fly; crawl; dance; stand!; sit!; lie!; hang; turn; return; arrive; leave; enter; go out; follow; lead; flee; hide; seek; find; lose; stay; meet; pass by; cross over
@handling and work|core|low|
hold!; take!; give!; put; carry; throw; pull; push; tie!; untie; cut!; split; break; hit!; rub; scratch; wash; wipe; press, squeeze; fold; open; shut; dig!; cover; fill; pour; mix; make; use; mend; sew; weave; plait; beat with a hammer; burn (something); cook; roast; boil; grind; sharpen; light (a fire); put out (a fire)
@mind and speech|core|low|
know!; think; understand; remember; forget; learn; teach; want; love; hate; hope; trust; be angry; be ashamed; be glad; grieve; say!; speak; ask; answer; call; shout; whisper; tell a story; promise; lie, deceive; praise; mock; curse (swear at); thank; greet; agree; quarrel; play; joke
@being and becoming|core|low|
be, exist; become; have; be like; be able; must; begin; end; happen; wait; change; help; hinder; share; belong
@sky, weather, fire|core|low|
sun!; the great moon!; the small moon!; star!; sky!; cloud!; rain!; snow!; ice!; frost; hail; fog, mist!; dew; wind!; storm; thunder; lightning; rainbow; fire!; flame; smoke!; ash!; ember; light; dark; shadow; heat; cold; an eclipse; the two moons full together
@time|core|low|
day!; night!; dawn; noon; dusk; yesterday; today; tomorrow; week of the market or the rite~; month (great moon)!; round of the small moon; year!; season; dry season; wet season; winter; spring; summer; autumn; age, era
@qualities|core|low|
big!; small!; long!; short; tall; wide; narrow; thick; thin; deep; shallow; full!; empty; heavy; light in weight; hard; soft; rough; smooth; sharp; blunt; wet; dry!; hot!; cold to the touch!; warm; cool; new!; old (of things)!; young; good!; bad!; true; false; strong; weak; fast; slow; clean; dirty; beautiful; ugly; straight; crooked; round!; flat; ripe; rotten; raw; sweet; salty; bitter; sour; loud; silent; wild; tame; rich; poor; brave; wise; foolish; kind; cruel; holy, set apart; alone; hollow; steep; shining; broken; left; right
@colours|core|low|
white!; black!; red!; green; yellow; blue; brown; grey; violet; spotted; striped
@directions and places|core|low|
up, above; down, below; inside; outside; front; behind; near; far; middle; edge; side; end, tip; bottom, base; top, summit; between; around; sunrise side (east); sunset side (west); north; south; upstream; downstream; inland; seaward; this side; the far side; the frame the language itself uses (wind, slope, bank)
@water on the land|land|low|
water!; river!; great river; stream, brook; spring, source; seasonal stream, dry bed; headwaters; tributary; confluence!; river fork; river mouth; delta; estuary; meander, bend; oxbow; ford; rapids; waterfall; gorge; river island; sandbar; bank (of a river); floodplain; flood; canal~; ditch; dam, weir; pool; pond; lake!; lake with no outlet; lagoon; marsh; reed swamp; bog; well; hot spring; still water, slack; whirlpool; wide water crossing, ferry place
@high ground|land|low|
earth, ground!; land, country!; mountain!; mountain range; peak; ridge; saddle, pass; spur; slope; foot of a mountain; hill!; low round hill; lone hill; plateau, tableland; cliff; ledge, terrace; valley!; side valley; hollow, basin; cave!; overhang; sinkhole; ravine; boulder; stone!; gravel; scree; landslide; sunny side; shaded side; crater; earthquake
@open ground|land|low|
plain; meadow; pasture; steppe; heath; waste ground; clearing; burnt ground; forest!; grove; dense wood, thicket; edge of the forest; lone tree; mud; clay; sand; silt; black soil; red soil; chalk, pale rock; salt pan; dust; field; fallow; terrace field; orchard; garden; hedge, boundary strip
@coast and sea|land|mid|sea
sea!; open sea; coast, shore; beach; cape; peninsula; bay; gulf; strait; island!; islet; chain of islands; reef; sea cliff; sea cave; tidal flat; salt marsh; harbour~; anchorage; current; tide; the double spring tide; ebb; wave; surf; foam; shoal; the drop to deep water
@dry lands|land|mid|dry
dune; dune sea; stony desert; dry wash; oasis~; mirage; dust storm; salt lake; date or desert palm; thornbush; caravan track; well shaft; underground channel~; a rain that never reaches the ground
@cold lands|land|low|cold
glacier; snowfield; snow on the ground; snowdrift; frozen ground; sea ice; ice edge; crevasse; tundra; northern forest; thaw; polar night; midnight sun; sledge road; lights in the night sky
@wet forest|land|low|rainforest
rainforest; canopy; forest floor; liana; buttress root; flooded forest; mangrove; cloud forest; giant tree; bamboo or cane; tree fern; leaf rain, drip
@fire mountains|land|low|volcanic
volcano; lava; hardened lava; steam vent; pumice; ash fall; crater lake; sulphur~; obsidian
@settled land|land|mid|
homestead; hamlet; village!; market town~; town; city~; capital, seat~; quarter of a town; street; square; road; path; crossroads; bridge; gate; wall; tower; fort; camp; way station, inn~; mill; kiln; mine; quarry; salt works; granary; landing; border; border stone; ruin; mound over a ruin; grave; graveyard; shrine; temple~; watch hill; abandoned village; new settlement; land held by a lord; common land
@words that finish a place name|land|low|
place of; people of; land of; upper; lower; great (in names); little (in names); old (in names); new (in names); double; seven (or the lucky number); high (in names); long (in names); beyond; between two; mouth of; head of; foot of; the one that has, abounding in
@plants|everyday|low|
tree!; leaf!; root!; bark!; branch; trunk; flower!; fruit!; seed!; berry; nut; thorn; grass!; reed; moss; mushroom; vine; herb; wood; resin; sap; straw; the main timber tree here; the tree that marks water here; the tree of the high ground here; the holy or feared tree here; the commonest weed here; a healing plant here; a poison plant here; a dye plant here
@wild animals|everyday|low|
animal; bird!; fish!; snake!; louse!; fly (insect); mosquito; ant; bee; spider; worm; butterfly or moth; frog; lizard; turtle; mouse, rat; bat; hare; deer; wild pig; wolf or wild dog; bear; the great cat here; fox; monkey; seal; whale; eagle; crow; owl; dove; waterbird; crane; crab; shellfish; eel; the large grazer here; the beast people fear here; the bird that marks a season here
@farm animals|everyday|mid|
dog!; cattle; ox; cow; calf; sheep; goat; pig; fowl; horse~; donkey~; camel or other pack beast~; milk; wool; herd; flock; herder; bridle~; yoke; cart; wheel; ride; graze; slaughter
@crops and food|everyday|mid|
grain; the main crop here!; the second crop here; a foreign grain~; bean; onion or garlic; root crop; gourd; fruit tree; oil; oil tree; flour; bread or the staple dish!; porridge; soup; meat; salt!; honey!; cheese or curd; beer; wine or fruit drink~; strong drink~; tea or steeped leaf~; spice~; pepper~; sugar~; smoke leaf~; food; meal; feast; famine
@farm work|everyday|low|
sow; reap; plough (noun); plough (verb); hoe; sickle; thresh; winnow; harvest; dung the field; graft; prune; water the fields; plant out; store; millstone; sack; furrow; scarecrow, field guard
@house and things|everyday|mid|
house!; door; window~; roof; wall of a house; floor; hearth; room; bed; mat; lamp; pot!; bowl; basket!; jar; box, chest; knife!; axe!; hammer; needle; thread; rope!; net; stick; ladder; broom; spoon; key~; lock~; bell~; mirror~; candle~; paper~; glass~; table~; chair~; blanket; cradle; toy
@clothing|everyday|mid|
cloth; garment; shirt or upper wrap; lower garment; coat, cloak; belt; shoe; hat; ring; bead; veil; silk~; cotton~; linen; leather; fur; dye; wear; naked; tattoo or body mark; comb
@craft, metal, trade|everyday|high|
smith; potter; weaver; carpenter; iron; copper; gold; silver; tin~; lead (metal)~; steel~; coal; tool; saw; nail; forge; bellows; wheel for pots; trade; buy; sell; price; money, coin~; debt; pay; market; merchant~; goods; weigh; scales~; profit; cheat; caravan~; bank, money-house~; guild~; contract; wage; hire
@boats|everyday|mid|sea or river
boat!; ship~; canoe or skin boat; raft; paddle; sail; mast; rudder~; anchor~; steersman; sailor; ferry; fisherman; fish hook; harpoon; tar; hull; row; float along; sink; wreck; pilot
@rule and rank|society|high|
ruler!; the ruler's title here; queen or ruler's spouse; heir; lord; council; assembly; elder; judge; official~; tax~; tribute; law; custom; court of law; witness; oath; crime; theft; murder; punishment; fine; prison~; free person; bound servant, slave; citizen, member; realm; province~; colony~; envoy; treaty; crown or badge of rule; seal (stamp)~; flag, standard; census~; inherit; rule (verb); obey; rebel; petition; decree~
@war|society|high|
war; battle; army~; soldier; warrior; guard; captain~; scout; spear; sword~; bow; arrow; shield; armour~; gun~; gunpowder~; cannon~; siege; raid; victory; defeat; peace; truce; captive; ransom; plunder; wound; spy
@learning and letters|society|high|
write~; read~; letter of a script~; book~; scribe; school~; student; teacher; academy~; scholar~; map~; number (written)~; clock~; medicine; healer; surgeon~; disease; plague; fever; madness; history; poem; song; riddle; proverb; language; translate; interpreter
@arts and pleasure|society|mid|
drum; flute; string instrument~; dance (noun); mask; play, theatre~; paint; carve; picture; statue; game; dice~; wrestling; race; festival; gift; story; joke (noun); toy or puppet; colour
@new things of the age|society|high|
railway~; steam engine~; steamship~; telegraph~; newspaper~; factory~; printed page~; photograph or light-picture~; passport or travel paper~; inspector, clerk~
@life's turnings|society|low|
birth; naming; coming of age; betrothal; marriage; bride-wealth or dowry; divorce; old age; death; corpse; burial or other way with the dead; funeral; mourning; will, inheritance; birthday or year-count
@virtue and fault|society|mid|
honour; shame; duty; mercy; justice; freedom; courage; patience; greed; pride; envy; wisdom; luck; fate; guilt; debt of thanks; insult; revenge; truth; peace of mind; abundance; beauty; order; danger; secret; the virtue this people prizes most
@the unseen|world|mid|
power, god!; small local spirit; demon, hostile power; remnant, ghost!; soul or self; breath-soul, if separate; the remembered dead; the forgotten dead; mana, as common people name it; mana well; dense, strong ground; thin, bad ground; the uneasy feeling of a strong place; haunted; sign, omen; magic; magician; witch or harmful magician; diviner; medium for the dead; sensitive person; familiar beast; enchanted thing; ward; curse; blessing; prophecy; sleeping god; a power that has two faces; land spoiled by magic; a gate or passing between far places
@workings of magic|world|mid|
read the unseen; press a shape on things, conjure; keep from fading, sustain; wear away, blight; bind two things; send across distance; feed a power; starve a power; banish; summon; raise the dead; true-killing (leaving nothing to linger); overreach and be spent; lift a curse; preserve food by craft
@learned words of thaumaturgy|world|high|academy or city
the substrate~; mana (learned word)~; pattern~; dissolution~; persistence~; coupling~; thaumaturge~; mana store, battery wood~; artificer~; mana engine~; flow of mana through the land~; academy degree~; the Gnosiclysm~
@peoples of the world|world|high|
human; this people's name for itself!; its name for its own speech!; each neighbouring people (own row each); each neighbouring state (own row each); the hidden peoples among us; a child of two peoples; foreigner; trader's go-between; the elder makers or lost civilisation; ruins of the lost civilisation; the nearest great ocean; the continent, the known world; the world; the academy language (Retachiw)
@worship, for every religion|faith|mid|
worship, serve; pray or address; offering; sacrifice; vow; go without food for a rite; pilgrimage; holy day; rite; hymn or chant; incense~; altar or place of offering; image of a power; priest or keeper of rites~; teacher or preacher~; monk, renouncer~; follower of the faith; stranger to the faith; convert; heretic; purity; impurity; sin, fault before the powers; atonement; holy text~; saint or honoured dead; miracle; the first beginning; the end of things; fate after death; holy hill; holy water or spring; swear by a power; taboo; amulet; religion, way
@state religion, from its own file|faith|high|the state's main religion
its self-name; what outsiders call it; the god, power or first principle; second and third figures; the founder or first act; the central rite; the daily act; the weekly or monthly rite; the great feast; the officiant; the assembly; the building; the object kept at home; the text or teaching; the chief virtue; the chief fault; the state after death; the word for an outsider; the greeting of the faithful; the oath formula; the name of its great holy place; a term used wrongly by outsiders; 10-20 more terms from its article
@second faith and local rites|faith|mid|where a tenth or more follow it
its self-name (second faith); its god or principle; its officiant; its place; its feast; its mocking name among others; the local household rite; the local power of the place; the local rite for crops, herds or catch
@each people's own senses and body|kin of the speakers|low|non-human speakers
the sense humans lack; words of that sense (5-10); the body part humans lack; care of that part; its sickness; insult that uses it; how the species names humans; home form (deck, burrow, lagoon, nest); the young at each stage; the group (herd, clutch, line); what humans call a colour or smell, split finer; what has no word here because the body does not do it
'''
rows=[];n=0;seen={}
for blk in B.strip().split('\n@'):
    head,_,body=blk.partition('\n'); dom,tier,bor,cond=head.lstrip('@').split('|')
    if tier=='kin of the speakers': tier='species'
    for e in body.replace('\n',' ').split('; '):
        e=e.strip()
        k=e[-1:] ; b=bor
        if k=='!': e,b=e[:-1],'very low'
        if k=='~': e,b=e[:-1],'very high'
        if e in seen: print('DUP',e,dom,seen[e])
        seen[e]=dom
        n+=1; rows.append((f'{n:04d}',e,dom,tier,b,cond))
import collections,os
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','wordlist.tsv'),'w') as f:
    f.write('id\tmeaning\tdomain\ttier\tborrowing\tonly if\n'); [f.write('\t'.join(r)+'\n') for r in rows]
print(n,collections.Counter(r[3] for r in rows)); print(collections.Counter(r[4] for r in rows)); print('conditional',sum(bool(r[5]) for r in rows))
c=collections.Counter((r[2],r[3]) for r in rows); print(c)
