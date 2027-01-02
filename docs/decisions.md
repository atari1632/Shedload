# Decisions

Choices made while building, with the reason and how hard each is to undo. The ones most worth a look are marked **Check this**. Some of the early ones were replaced when everything became buildable, or when the game went 3D, and say so. Numbers 1 to 61 were made for the pixel art version, and everything in them about rules, content and sound still holds.

## Before the first playtest

| # | Decision | Reason | To undo |
|---|---|---|---|
| 1 | *Replaced by 66.* The strip runs from top left to bottom right | | |
| 2 | **Check this.** Facing decides which part a hit lands on, and which weapon can answer | It makes where you put your armour matter, and gives every move a second question | Hard |
| 3 | A wrecked part isn't lost. It stops working until it's repaired. Losing the whole mech is another matter: see 40 | Losing parts for good would be too stiff | Easy |
| 4 | **Check this.** Enemies aim at tiles, not at the mech | Stepping away works, and enemies can be made to hit each other | Hard |
| 5 | Scripts are read once and become plain data. None runs during a fight | Automatic battles run on every core, so balance can be measured in seconds. See [ADR 0002](adr/0002-scripts-are-read-once.md) | Moderate |
| 6 | Sentry guns cover all four lanes, husk walkers swing at three tiles, and groups have three or four enemies | With smaller threats, a careful automatic player almost never lost any armour | Easy |
| 7 | A side with no working weapon can ram, for 1 damage and a shove | With both weapons wrecked, a Clear map couldn't be won | Easy |
| 8 | You can move, fire, then move again with what's left | Tried both ways with automatic players, before 6, and win rates hardly changed. This way allows more plans | Easy |
| 9 | The map generator never blocks the route, whatever the chassis | Being stuck because of what you chose at the garage would feel unfair | Moderate |
| 10 | Mechs can't be shoved into water. Enemies can, and are destroyed | Losing a run to one shove would be too harsh | Easy |
| 11 | *Replaced by 62.* Everything was first drawn in code from boxes | | |
| 12 | The colours are olive plate, amber for what you can act on, blue for where you can go and red for danger. Danger is striped as well | It suits chapter 1, and stripes can be told apart without seeing red | Easy |
| 13 | *Replaced by 52.* There's no sound yet | | |
| 14 | **Check this.** Gun hounds were added. Their gun follows the mech, unlike every other threat | On a map played by hand, everything else could be sidestepped every turn | Easy: leave them out of the missions |

## The run and the garage

| # | Decision | Reason | To undo |
|---|---|---|---|
| 15 | **Check this.** Runs are balanced so that an "ordinary" automatic player wins 50 to 70%. It now wins 56% | It's a careful player that stops looking every third turn. That's a guess at a person, so real runs count for more | Easy, in `game/content` |
| 16 | **Check this.** Damage carries over from map to map, and repairs compete with buying | Otherwise scrap would have no hard choices in it | Easy |
| 17 | Changing anything on the mech is free, in the garage and in workshops | Tinkering is the point of the game, so nothing should discourage it | Easy |
| 18 | *Replaced by 36.* A dial's step up costs what its step down pays | | |
| 19 | Tracks go as fast as legs, not slower as planned | A move slower, they won 17% of automatic runs, against 65% for legs | Easy |
| 20 | Cores are paid for each finished map, even if the run is lost | A lost run still gets you somewhere | Easy |
| 21 | *Replaced by 40.* Weapons taken off an enemy mech are unlocked at home only if the run is won | | |
| 22 | A run is saved as its start and its choices, after every choice. Changing the scripts makes an unfinished run unloadable, and the file is set aside | A saved run can't disagree with the rules. While the numbers still change, expect to lose a run now and then. The garage always survives | Moderate |
| 23 | *Replaced by 39.* You start with some of the parts, and unlock the rest with cores | | |
| 24 | One place to build a mech, the garage, with a test drive on any map | There were two, and the other did nothing more | |

## The art test

| # | Decision | Reason | To undo |
|---|---|---|---|
| 25 | **Check this.** The look: worn amber paint for your mech, rust red for everything hostile, and mossy, overgrown ground | Machines have to stand out from the ground at a glance, and yours from theirs. The 3D version keeps these colours | Easy, in `models/palette.json` |
| 26 | *Replaced by 63.* Each part is painted by itself, from two views | | |
| 27 | A part or an enemy without a model is a plain box | New content can be played before anybody has made it a model | Easy, `stand_in` in `model.gd` |
| 28 | Enemy mechs use your parts, in rust instead of paint | The Warden has the same parts as you, and would have looked like your twin | Easy, in `paints.gd` |
| 29 | *Replaced by 64.* Only chassis and enemies that move have walking frames | | |
| 30 | Walking a tile takes 0.17 seconds, up from 0.12 | The steps couldn't be seen at the old speed | Easy, in `_play_moves` |
| 31 | Scrub is low and round, and trees have a trunk you can see | You can walk through one and not the other | Easy, in `models/shapes_props.py` |
| 32 | A part that shows on the mech has a picture of its own model on cards and buttons. Other components have a model of their own for it | What you pick is what you see on the mech | Easy, in `art/make_icons.gd` |
| 33 | Wrecked parts smoke, as well as going dark | You can tell at a glance which arm is gone, on your mech and on the Warden | Easy |
| 34 | The pointer that shows which way a machine faces lies further out for long ones | It has to be seen past the tracks | Easy, in `unit_view.gd` |
| 35 | *Replaced by 64.* Only the dark belts of the tracks move | | |

## Building everything yourself

Added after playing: at least 200 components, a proper building screen, drops from enemies and more variety. Only matching sizes fit, what's fitted is lost with the mech, building is done on an exploded drawing, and there's a gun on the roof.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 36 | Dials, points, honing and mods are gone. Everything is built from 275 components | Nudging a number wasn't tinkering | Hard |
| 37 | Damage, armour, heat and weight went up tenfold | An autocannon that did 3 left no room for 20 kinds of barrel to differ | Hard |
| 38 | There's a third limit, power. Going over it makes heat every turn, and doesn't stop anything working | Lasers and coils needed a cost that guns don't have, and a hard limit would only be in the way | Easy |
| 39 | Plain components never run out. *Replaced by 143:* a new garage has 46 others | Losing a mech can't leave you stuck, and the first one can already be odd | Easy, in `garage/start.luau` |
| 40 | **Check this.** Lose the mech and you lose what's fitted. Everything in the bins always gets home, and you can drive home from any workshop | So that keeping something safe is a choice, and not only luck | Moderate |
| 41 | No component is simply better than another, and a test makes sure | Otherwise a bigger number would replace tinkering | Easy, but don't |
| 42 | *How often is replaced by 145.* Enemies carry a component about one time in three, and you can see what before you decide to fight | It gives you a reason to go out of your way | Easy, in `battle.rs` |
| 43 | A beaten mech drops the best component of each part that still worked | How you beat it matters, and not only whether | Easy |
| 44 | Missions ask for "any gun" and not for names, and rivals are built at random | No two runs should match | Easy |
| 45 | Seven daft components are never for sale, and turn up about once a run | Comedy, but not too much of it, so they're rare drops | Easy |
| 46 | Lions with nobody left to bite come after the mech | It's the only thing that makes a lion a risk | Easy |
| 47 | *Replaced by 62.* Barrels, nozzles, lenses and heads are drawn by a script | | |
| 48 | *Replaced by 62.* A weapon's back is made by tilting its side view | | |
| 49 | Eight coats of paint for the mech are made by changing its yellow in code | More can be added in one line | Easy, in `coats.gd` |
| 50 | **Check this.** Your mines hop at the first enemy to move within a tile, and a mine layer can toss one under somebody | When they waited to be trodden on, a Mine Layer won 29% of automatic battles and doubling its damage barely helped, because most enemies stop short of you. Now it wins 71%, against 79% for all mechs | Easy |
| 51 | The Clear and Warden maps have one gun fewer, and no extra armour on anybody | With all the new enemies, an ordinary player won only 32% of runs | Easy |

**Known weak spots,** from the automatic battles:

- The Skeleton body is the riskiest, as it should be. It wins 70% of battles, against 79% for all mechs.
- Jump Jets and the Ram Plate have been cut twice, and may still be a little too good.

## Sound

The sounds are PixelLab's, with at least three versions of each, picked by chance. For the music, see 139 to 142.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 52 | Every sound was chosen by its numbers, and then listened to and passed | Claude can't listen. It can tell a silent one, or a noise where there should be a knock, but not a dull one. `python3 sound/listen.py` plays them all, and any can be made again | Easy, one at a time |
| 53 | Every sound has three takes or more. Chance picks one, but never the one just heard | With pure chance, a third of all shots would sound the same as the last | Easy, in `sound.gd` |
| 54 | A shot sounds like its shape and its kind of damage, and not like its name | There are 27 weapons and more to come. Thirteen kinds of shot cover them all | Easy, in `noises.gd` |
| 55 | A machine sounds like the way it gets about, and deeper the more armour it has | You can hear a heavy one coming | Easy |
| 56 | **Check this.** Whatever makes ten noises at once makes one instead, such as a row of tiles that catch fire | Ten of the same at once are only louder | Easy, `GAPS` in `sound.gd` |
| 57 | Every file is equally loud, and a table in the game says how loud each is beside the others | Turning one down doesn't mean making it again | Easy |
| 58 | A button clicks only if what it did made no sound of its own | Otherwise every clunk on the bench would come with a click | Easy |
| 59 | The six button sounds are sums in code, and not recordings | They're too small to be worth a recording | Easy |
| 60 | The volume is kept apart from the garage and the run, and M turns the sound off anywhere | A new garage, or a broken save, shouldn't change how loud the game is | Easy |
| 61 | Too hot is a boiler's whistle, and losing ends with a wheel that rolls away and falls over | Comedy, but not too much of it. The rest is played straight | Easy |

## In 3D

Next, the game was copied into a proper 3D environment, with proper models of everything, inspired by the pixel art.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 62 | Every model is a script that Blender builds. SolidCraft wasn't used | It's made for exact parts to print or machine, and a game needs worn edges, few triangles and moving pieces. See [ADR 0003](adr/0003-models-are-scripts.md) | Hard |
| 63 | A mech is put together from separate models of its parts, wherever their joints are | Any chassis goes with any body and any weapons, as in the rules. `./check.sh` tries every pair | Hard |
| 64 | Wheels, tracks and legs move by how far a machine has really gone | Nothing slides over the ground, whatever its speed | Easy |
| 65 | Only the drawing was replaced. The rules, content, sounds and saves work as they did | Both versions played the same, so whatever changed in one could be copied to the other. See 80 | |
| 66 | **Check this.** The view starts from the same corner as before, and now turns all the way round. V turns it a quarter, and dragging with the middle button turns and tilts it | Something could always be hiding behind a ledge | Easy, `Compass.QUARTER` |
| 67 | **Check this.** Trees and ruins turn see-through while they're in front of a machine, or of the tile you're pointing at | In 3D they hide more than they did | Easy, `FADED` in `growth.gd` |
| 68 | What's marked on tiles is part of the ground, so it runs up ramps and over water | Flat tiles laid on top would have floated over the slopes | Moderate |
| 69 | *Replaced by 74.* The country goes on past the map, with hills, woods and wrecks, into the mist | | |
| 70 | Paint chips, dirt and shade are added by one shader, from what Blender worked out for each corner of a model | Three hundred models with painted textures would have been a hundred times the size | Moderate |
| 71 | It keeps its own saves, in `Shedload` since 105 | You can play both without one spoiling the other | Easy, but don't |

## After playing the 3D version

Playing it raised five things: the inventory, the edge of the map, the way a move will go, something to unlock everything, and the speed.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 72 | The van is gone. Whatever isn't fitted is in the bins, and the bins come on every run. Cores spent on a bigger van are given back | It was a second place to look, with a limit, between what you had and what you'd found | Moderate |
| 73 | The bins show everything at once. What was found on this run comes first, in amber, and cells shrink until all of it fits | You couldn't tell stock from finds, or see it all | Easy, in `bins.gd` |
| 74 | The map is a slab cut out of the ground, with its layers showing in the sides, and pipes and rocks sticking out | The edge is now plain to see | Moderate, in `cut.gd` |
| 75 | An arrow shows the way before a move, and the mech goes round every mine it knows of. It still steps on one if you pick that very tile | The mech could walk over a mine that was in plain sight | Easy, in `reach.rs` |
| 76 | "Unlock everything" opens a separate garage, and is only there in a debug build | Trying things out can't spoil the real garage or an unfinished run | Easy, in `saves.gd` |
| 77 | Godot's Mobile renderer, without ambient occlusion | A frame took half as long and looked the same | Easy, in `project.godot` |
| 78 | **Check this.** The picture is Automatic, and gives up grass, smooth edges and sharpness, in that order, to stay near 60 frames a second | A laptop on battery is several times slower than one that's plugged in | Easy, `STEPS` in `picture.gd` |
| 79 | Each map has one funny thing buried in it, out of 28, and it's nearly always along the front. It never sits near a waterfall | With one every few tiles there were too many, and none of them was a surprise | Easy, `_bury` in `cut.gd` |

## The country

Then came a menu, save slots, and a world map with ten areas to travel between. Each area is the run of four maps there was before, with a biome and enemies of its own. It was made in the pixel version first, by mistake, and then moved here.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 80 | The pixel version is archived, and this is the one that's carried on | Nothing has to work in both any more, so 65 no longer holds. The old one is in this repository's history up to `b038566`. Its very last state is tagged `pixel-final` | Easy |
| 81 | A run is an "area" now, not a "chapter" | There's no order to read them in | Easy |
| 82 | **Check this.** Areas open along roads, with two or three to choose from. The Works needs seven of the others first | Ten in a row would be a corridor, and ten open at once would have no way through. Nobody has to win an area they hate | Easy, `from` and `needs` in each area |
| 83 | A cleared area can be gone back to, and pays the same again | Being stuck with a weak mech should always have a way out | Easy |
| 84 | **Check this.** Each area adds four or five enemies and a boss that live nowhere else, and shares the rest | 48 new ones. If everything were new, there'd be nothing to know from the last area | Easy, `enemies` in each area |
| 85 | Ground works the same everywhere. Lava, tar, acid and sea are water in the rules | Ten sets of rules would be too many to learn. Heat, darkness and the lie of the land make the places play differently | Moderate |
| 86 | Two areas are hot, one is cold and two are dark | It makes what's in the garage matter to where you go. It's written on the map before you leave | Easy, `cooling` and `sight` |
| 87 | A boss has two attacks and takes turns with them | One attack can be learnt in a turn. Two, for near and far, can't both be stood away from | Easy |
| 88 | The Warden is still the first boss | It was there already, and it drops a weapon you'll want | Easy |
| 89 | **Check this.** Three saves. A garage from before there were three is Save 1 | Enough to share, or to start again without losing one. Its cores, bins, paint and blueprints are kept | Easy, `SLOTS` in `saves.gd` |
| 90 | Runs won before there was a map count as wins in Overgrown War | It was the only place there was, so one such win already opens two roads | Easy |
| 91 | A run that was under way when the areas arrived can't be carried on. Its file is set aside | A run is saved as a seed and every move made since, and the maps have changed under it. The garage loses nothing | Hard |
| 92 | A save that's thrown away is renamed, and stays on the disk | Nobody should lose a garage to one wrong click | Easy |
| 93 | Each save has an unlocked garage of its own | It goes with the save, so nothing you try out in one shows up in another | Easy, in `saves.gd` |
| 94 | "Carry on" goes straight back to an unfinished run | Going through the garage first was a click for nothing | Easy, `App.play` |
| 95 | A lorry drives along the road to where you click | The van that held your spares is still gone. This one only shows where you are and how the areas join. A second click hurries it | Easy, in `country.gd` |
| 96 | The world map is a slab of ground too, with its own layers, waterfalls and one thing buried in it | It's the same country, seen from further up | Moderate, in `country.gd` |
| 97 | The menu stands in the last area you were in, with your own mech | It's a reminder of where you'd got to, and it costs no new models | Easy, `LAND` in `menu_screen.gd` |
| 98 | A test drive only offers maps from the area the lorry is in | Otherwise the tenth area could be seen on the first day | Easy |
| 99 | Danger is never more damage from the same enemy. It was mostly more armour until decision 107 | A number you've learnt stays true | Easy, `tough` in each mission |
| 100 | A boss may stick out of its tile, by up to a quarter on each side | It should look like one. It still stands on a single tile, and the marks on the ground say which | Easy, `BOSS` in `fit_parts.gd` |
| 101 | **Check this.** Every area has its own light and weather | Snow, sand, embers, rain and spores are drawn all at once by the graphics card, so they cost next to nothing | Easy, in `biome.gd` |
| 102 | The new enemies make the sounds that others like them make | Sounds go by how a thing moves and shoots, so all 48 had them already. There's still no music |  |
| 103 | In dark country, a light that touches nothing but machines comes from over your shoulder | The bosses of the mine and the volcano are black, and so is the ground there | Easy, `lamp` in `biome.gd` |
| 104 | The woods on the world map are made of three simple trees of their own | The real ones have 5,000 triangles each. With them the map took 17 ms to draw, which is too slow for 60 frames a second. Now it takes 12, about the same as a battle | Easy, `WOODS` in `country.gd` |

## The name

MechGame was only ever a working title. Shedload was picked from a list of seven.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 105 | The game is called Shedload, and so are its folder, its GitHub repository and the folder its saves are in | It's British for "an awful lot", which suits 275 components. It also sounds like something built in a shed, and a lorry that spills its cargo has shed its load | Moderate: Godot names the folder after the game, so the saves must be moved by hand |
| 106 | Saves start with `shedload` now, and ones that start with `mechgame` still load | A new name shouldn't cost anybody their garage | Easy, `WORKING_TITLE` in `save.rs` |

## Making players change mech

One good mech seemed to walk through everything. Measured, it did: two long rifles won 90 to 100% of battles in every area, and a player who never changed mech won about half to two thirds of its runs in them. So the nine later areas each do something of their own now, and there are 28 new enemies.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 107 | Harder means enemies that do more, not ones with more armour. The extra armour in later areas is down by about half | More armour only asks for more of the same gun | Easy, `tough` in each mission |
| 108 | Overgrown War is exactly as it was | It was to be left alone. The same seven mechs get the same results there, to the digit, apart from those changed since | |
| 109 | Each twist can be seen coming, and where you'd be safe is marked in green | It should be a puzzle, not bad luck. What ending the turn would cost already counts it | Easy, `expect` in `field.gd` |
| 110 | **Check this.** Twists hit you harder than they hit the enemies. The tide and the rain leave them alone, because they live there | Otherwise the weather would win your battles for you. Wires, rocks and wind don't care who you are | Moderate, `twist.rs` |
| 111 | No mech is ever pushed into a gap, yours or a rival's, but every other enemy that isn't flying can be | Losing a run to one shove wouldn't be fair, and doing it to them is the best thing about a gap | Easy, `shove` in `battle.rs` |
| 112 | A leap takes a run-up of 5 moves, or Jump Jets, which reach three tiles now instead of two | Two tiles wouldn't clear a gap that's two wide. Everybody else has a way round, one tile wide, with something watching it | Easy, `run` in `rush_hour.luau` |
| 113 | Whatever covers its friends can't cover itself or another like it | Two of them side by side would never be beaten | Hard |
| 114 | **Check this.** Bullets do badly against slime, packed snow and shells | Hardly anything resisted them, so there was never a reason to carry anything else | Easy, `resist` in each enemy |
| 115 | A player who never changes mech now wins 20 to 60% of its runs after the first area, where it was half to two thirds | A person who builds for the place does better. A hovering mech wins 96% of its battles in Low Tide, where the one you start with wins 56% | Easy, `twist` in each area |
| 116 | Runs that were under way can't be carried on with | They're saved as a list of choices, and the same choices would lead somewhere else now. The garage is kept | |
| 117 | On ice, every move ends with a slide of one tile, any way at all. It was slow going before, at 3 moves a tile | Slow ice would only be annoying | Easy, `slides_to` in `twist.rs` |
| 118 | Grip, spikes and hovering stop the slide, and so do a web and the far edge. Turning on the spot isn't a move | There should be something to build for it, and you have to be able to aim | Easy, `slides` in `twist.rs` |
| 119 | A slide never goes into water, a rock, a machine or off a ledge, but it can set off a mine or put you in the way of a shot | It should upset a plan, not do damage by itself. The screen shows every way it could go, and what the worst of them would cost | Easy, `slides_to` in `twist.rs` |
| 120 | A slide can't be taken back | Otherwise you could try each move until it slid the right way | Easy, in `session.rs` |

## Packing it up

| # | Decision | Reason | To undo |
|---|---|---|---|
| 121 | The game is released as an AppImage, for 64-bit Linux only | It's a single file with nothing to install | Easy, `package.sh` |
| 122 | The rules are built inside Debian 12 for a release | Built on a newer system, they'd only run on systems at least as new | Easy, `debian` in `package.sh` |
| 123 | The AppImage shares its saves with `./play.sh` | They're the same game, so you can go from one to the other | Moderate: Godot names the folder after the game |
| 124 | "Unlock everything" isn't in the garage in a release, unless it's started with `unlocked` | The button was only ever for trying things out | Easy, in `garage_screen.gd` |
| 125 | The first release is 0.1.0 | It's the number the rules already had, and the README calls it an early build | |

## Making it harder

| # | Decision | Reason | To undo |
|---|---|---|---|
| 126 | The mech gets three actions a turn. A move, a turn on the spot, a shot and a gadget take one each | With the enemy's moves shown, there was time to dodge everything and shoot as well | Easy, `ACTIONS` in `battle.rs` |
| 127 | **Check this.** Moves still come out of one pool of speed, so two short moves go no further than one long one | If every move were a full one, a fast mech would be across a map before the storm showed up, and getting out of the way would be easier still | Moderate, `walk` in `battle.rs` |
| 128 | A storm follows every mech up every map. It shows up on turn 3, and comes 3 squares further every turn after | It forces the pace. "Starts on turn 3" is read as showing up then: taking its first squares on turn 3 as well left the ordinary player winning 10%, before anything else was eased | Easy, `CLOUD_FROM` and `CLOUD_PACE` in `cloud.rs` |
| 129 | It takes a quarter of a whole body's armour, then half, and the third turn running finishes the mech. Plating and domes don't stop it | A chunk, then a lot, then the end. It can be clipped and lived through | Easy, `BITES` in `cloud.rs` |
| 130 | It takes enemies too, on the same count, and one that it finishes off leaves nothing behind | So that something left behind can't stop a map being cleared, and running away doesn't pay out | Easy, `cloud.rs` and `destroy` |
| 131 | **Check this.** It stops a screen short of the far end only where everything has to be beaten. On maps with caches to open it takes the lot | A fight to clear a map needs somewhere to happen. With cache maps stopping short as well, the ordinary player won 43% of first-area runs, over the target | Easy, `cloud_stops` |
| 132 | The automatic ordinary player should win 20 to 40% of runs, where it was 50 to 70 | For a person playing, 50 to 70 was super easy | |
| 133 | Runs that were under way can't be carried on with | The same choices would lead somewhere else now. The garage is kept | |
| 134 | **Check this.** Every chassis has one more move than it had, so a strider or a crawler has 3 where it had 2 | The storm takes 3 squares a turn and most chassis had 2, so they could never keep ahead of it. It does make dodging easier, though the aim was less of it | Easy, `speed` in `frames_chassis.luau`, but the later areas are near impossible without it |
| 135 | **Check this.** The nine later areas have up to two fewer enemies in each cluster, and never fewer than two. The first area's maps are as they were | With the storm and three actions, the automatic player won 1 to 10% of runs there | Easy, the `groups` in each mission |

## The piano

| # | Decision | Reason | To undo |
|---|---|---|---|
| 136 | A piano load drops an upright piano out of the sky, whatever weapon it's in, and no shell is seen | The description had promised one | Easy, `_drop_pianos` in `battle_screen.gd` |
| 137 | The piano is boxes put together by `piano.gd`, and its noise is sums in `blips.py` | It needs neither a model made in Blender nor a recording | Easy, swap in a model or a recording |
| 138 | The second release is 0.2.0 | The rules of a battle have changed, and runs from 0.1.0 can't be carried on with | |

## Music

| # | Decision | Reason | To undo |
|---|---|---|---|
| 139 | The music is four Suno tracks. The theme plays at the front door, in the garage and on the map, and the other three are the runs' songs | There are only four, and the garage and the map are between runs | Easy, `_song` in `app.gd` |
| 140 | A run keeps one song from start to finish, and the runs in each garage take the three in turn | It goes by how many runs have been finished, so there's nothing new to save, and a run carried on with has the song it started with | Easy, `song` in `music.gd` |
| 141 | A song starts from the beginning each time it comes back, such as after a look in the garage during a run | Simpler than keeping each one's place | Easy, `play` in `music.gd` |
| 142 | Music has its own volume, at half to begin with. The sound's volume and **M** apply to it too | It should sit under the other sounds, and be easy to turn down without losing them | Easy |

## Starting with less

Added after playing: there was too much to choose from at the very start, and beating enemies is meant to be how you get more.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 143 | A new garage has an Autocannon, a Scattergun, a Laser and a Chainsaw, and nothing in the bins. The Harpoon and the Mortar now have to be found | Everything else is something to go and get. The Chainsaw is there so that fighting up close is a choice from the start | Easy, `plain` on a component, and `garage/start.luau` |
| 144 | **Check this.** There's one plain chassis, the Strider, and one plain body, the Hauler. The Four-Wheeler, Crawler, Scout and Bulwark have to be found | A mech has to stand on something, and these are what a new game always started with | Easy, `plain` in `frames_chassis.luau` and `frames_body.luau` |
| 145 | Every other enemy carries a component, where it was one in three | To make up for the empty bins. An automatic player finds 3 on the first map, where it found 2, and wins about as often as before | Easy, `CARRIES` in `battle.rs` |
| 146 | The bins leave out plain components that go on nothing you have | A drill bit isn't a choice until there's a drill | Easy, `no_use` in `build.rs` |
| 147 | Garages from before this keep everything in their bins. Runs that were under way can't be carried on with | Nobody should lose what they've found | |
| 148 | The third release is 0.3.0 | A new game starts with less, and runs from 0.2.0 can't be carried on with | |

## In a browser

Added so that anyone can try the game without downloading it. [ADR 0004](adr/0004-the-web-version-is-the-same-game.md) has the technical side.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 149 | The game also runs in a browser, on GitHub Pages | It's free and it's where the code is. It can't send the headers that threads need, so the web version does everything in one | Easy, it's only a folder of files |
| 150 | The web version is matched to the desktop's picture, and the desktop's isn't touched | The two are the same game, and only one of them had been tuned | Easy, whatever asks `Picture.plain()` |
| 151 | **Check this.** Phones get a message, and can try anyway | Every choice is made by pointing at something before you press it, and a finger can't | Moderate: it would need controls of its own |
| 152 | A second tab won't open the game | Two of them would save over each other | Easy, in `package/web.html` |
| 153 | Automatic only ever makes the picture plainer in a browser | A browser doesn't say how hard the graphics are working, so there's no telling when there's room for more | Easy, in `picture.gd` |
| 154 | It goes on the web only when somebody runs the workflow | A release can be looked at first | Easy, in `.github/workflows/pages.yml` |
| 155 | The fourth release is 0.4.0 | The game runs in a browser, which is more than a mend | |
