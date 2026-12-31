# Decisions

Choices made while building, with the reason and how hard each is to undo. The ones most worth a look are marked **Check this**. Some of the early ones were replaced when everything became buildable, and say so.

## Before the first playtest

| # | Decision | Reason | To undo |
|---|---|---|---|
| 1 | **Check this.** The strip runs from top left to bottom right | You see the mech's front and both weapons. The other way, you mostly see its back. Press V to compare | Easy until there's art: `Iso.down` in `game/app/battle/iso.gd` |
| 2 | **Check this.** Facing decides which part a hit lands on, and which weapon can answer | It makes where you put your armour matter, and gives every move a second question | Hard |
| 3 | A wrecked part isn't lost. It stops working until it's repaired. Losing the whole mech is another matter: see 40 | Permanent losses were too stiff in DeckGame's playtest | Easy |
| 4 | **Check this.** Enemies aim at tiles, not at the mech | Stepping away works, and enemies can be made to hit each other | Hard |
| 5 | Scripts are read once and become plain data. DeckGame runs its scripts during a fight | Automatic battles run on every core, so balance can be measured in seconds. See [ADR 0002](adr/0002-scripts-are-read-once.md) | Moderate |
| 6 | Sentry guns cover all four lanes, husk walkers swing at three tiles, and groups have three or four enemies | With smaller threats, a careful automatic player almost never lost any armour | Easy |
| 7 | A side with no working weapon can ram, for 1 damage and a shove | With both weapons wrecked, a Clear map couldn't be won | Easy |
| 8 | You can move, fire, then move again with what's left | Tried both ways with automatic players, before 6, and win rates hardly changed. This way allows more plans | Easy |
| 9 | The map generator never blocks the route, whatever the chassis | Being stuck because of what you chose at the garage would feel unfair | Moderate |
| 10 | Mechs can't be shoved into water. Enemies can, and are destroyed | Losing a run to one shove would be too harsh | Easy |
| 11 | Everything was first drawn in code from boxes, at half size and shown doubled | It cost no PixelLab credits, and pictures could then replace the boxes one by one | |
| 12 | The colours are olive plate, amber for what you can act on, blue for where you can go and red for danger. Danger is striped as well | It suits chapter 1, and stripes can be told apart without seeing red | Easy |
| 13 | *Replaced by 52.* There's no sound yet | | |
| 14 | **Check this.** Gun hounds were added. Their gun follows the mech, unlike every other threat | On a map played by hand, everything else could be sidestepped every turn | Easy: leave them out of the missions |

## The run and the garage

| # | Decision | Reason | To undo |
|---|---|---|---|
| 15 | **Check this.** Runs are balanced so that an "ordinary" automatic player wins 50 to 70%. It now wins 56% | It's a careful player that stops looking every third turn. That's my guess at a person, so your own runs count for more | Easy, in `game/content` |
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
| 25 | **Check this.** The look: worn amber paint for your mech, rust red for everything hostile, dark outlines on machines, and softer, mossier ground | Machines have to stand out from the ground at a glance, and yours from theirs | Hard once more is painted |
| 26 | Each part is painted by itself, from two views, and mirrored for the other two | One picture works on every mech. It passed: every painted mix fits, in all four directions, and `./check.sh` now tests it | Hard |
| 27 | A mech is painted only if all its parts are. If not, all of it is blocks | A mech that's half painted looks broken | Easy |
| 28 | Enemy mechs use your parts, repainted by `art/pack.py` | The Warden has the same parts as you, and would have looked like your twin. It costs no credits | Easy |
| 29 | Only chassis and enemies that move have walking frames. The body follows the chassis, and arms kick back in code | Every part would otherwise need its own frames for every chassis | Easy to add to |
| 30 | Walking a tile takes 0.17 seconds, up from 0.12 | The steps couldn't be seen at the old speed | Easy, in `_play_moves` |
| 31 | Scrub is paler than trees | You can walk through one and not the other | Easy, in `art/pack.py` |
| 32 | Parts are shown on cards and buttons by their own field pictures. Components have icons | What you pick is what you see on the mech, and it cost nothing to paint | Easy |
| 33 | Wrecked parts smoke, as well as going dark | You can tell at a glance which arm is gone, on your mech and on the Warden | Easy |
| 34 | The pointer that shows which way a machine faces lies further out for wide ones, and over the next tile's ground | Tracks hid it going away from you, and the ground hid it coming towards you | Easy, in `unit_view.gd` |
| 35 | Only the dark belts of the tracks move | The painter let the yellow guards shimmer as well | Easy, in `art/pack.py` |

## Building everything yourself

You asked for this after playing: at least 200 components, a proper building screen, drops from enemies and more variety. You chose that only matching sizes fit, that what's fitted is lost with the mech, an exploded drawing, and a gun on the roof.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 36 | Dials, points, honing and mods are gone. Everything is built from 275 components | Nudging a number wasn't tinkering | Hard |
| 37 | Damage, armour, heat and weight went up tenfold | An autocannon that did 3 left no room for 20 kinds of barrel to differ | Hard |
| 38 | There's a third limit, power. Going over it makes heat every turn, and doesn't stop anything working | Lasers and coils needed a cost that guns don't have, and a hard limit would only be in the way | Easy |
| 39 | Plain components never run out, and a new garage has 46 others | Losing a mech can't leave you stuck, and the first one can already be odd | Easy, in `garage/start.luau` |
| 40 | **Check this.** Lose the mech and you lose what's fitted. The van always gets home, and you can drive home from any workshop | You chose the first. The rest is so that keeping something safe is a choice, and not only luck | Moderate |
| 41 | No component is simply better than another, and a test makes sure | Otherwise a bigger number would replace tinkering | Easy, but don't |
| 42 | Enemies carry a component about one time in three, and you can see what before you decide to fight | It gives you a reason to go out of your way | Easy, in `battle.rs` |
| 43 | A beaten mech drops the best component of each part that still worked | How you beat it matters, and not only whether | Easy |
| 44 | Missions ask for "any gun" and not for names, and rivals are built at random | No two runs should match | Easy |
| 45 | Seven daft components are never for sale, and turn up about once a run | You asked for comedy, not too much of it, as rare drops | Easy |
| 46 | Lions with nobody left to bite come after the mech | You asked for it. It's also the only thing that makes a lion a risk | Easy |
| 47 | Barrels, nozzles, lenses and heads are drawn by a script at the exact angle of the ground, and not painted | Painted ones looked bent, because the painter guessed at the angle | Moderate |
| 48 | A weapon's back is made by tilting its side view, for the same reason | | Easy, for each weapon |
| 49 | Eight coats of paint for the mech are made by changing its yellow in code | They cost nothing to paint, and more can be added in one line | Easy, in `coats.gd` |
| 50 | **Check this.** Your mines hop at the first enemy to move within a tile, and a mine layer can toss one under somebody | When they waited to be trodden on, a Mine Layer won 29% of automatic battles and doubling its damage barely helped, because most enemies stop short of you. Now it wins 71%, against 79% for all mechs | Easy |
| 51 | The Clear and Warden maps have one gun fewer, and no extra armour on anybody | With all the new enemies, an ordinary player won only 32% of runs | Easy |

**Known weak spots,** from the automatic battles:

- The Skeleton body is the riskiest, as it should be. It wins 70% of battles, against 79% for all mechs.
- Jump Jets and the Ram Plate have been cut twice, and may still be a little too good.

## Sound

You asked for PixelLab's sounds, and later for at least three versions of each, picked by chance. There's no music, because you haven't asked for any.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 52 | Every sound was chosen by its numbers, and then you listened and were happy with them | Claude can't listen. It can tell a silent one, or a noise where there should be a knock, but not a dull one. `python3 sound/listen.py` plays them all, and any can be made again | Easy, one at a time |
| 53 | Every sound has three takes or more. Chance picks one, but never the one just heard | With pure chance, a third of all shots would sound the same as the last | Easy, in `sound.gd` |
| 54 | A shot sounds like its shape and its kind of damage, and not like its name | There are 27 weapons and more to come. Thirteen kinds of shot cover them all | Easy, in `noises.gd` |
| 55 | A machine sounds like the way it gets about, and deeper the more armour it has | You can hear a heavy one coming | Easy |
| 56 | **Check this.** Whatever makes ten noises at once makes one instead, such as a row of tiles that catch fire | Ten of the same at once are only louder | Easy, `GAPS` in `sound.gd` |
| 57 | Every file is equally loud, and a table in the game says how loud each is beside the others | Turning one down doesn't mean making it again | Easy |
| 58 | A button clicks only if what it did made no sound of its own | Otherwise every clunk on the bench would come with a click | Easy |
| 59 | The six button sounds are sums in code, and not recordings | They're too small to be worth a recording | Easy |
| 60 | The volume is kept apart from the garage and the run, and M turns the sound off anywhere | A new garage, or a broken save, shouldn't change how loud the game is | Easy |
| 61 | Too hot is a boiler's whistle, and losing ends with a wheel that rolls away and falls over | You asked for comedy, not too much of it. The rest is played straight | Easy |

## The country

You asked for a menu, save slots, and a world map with ten areas to travel between. Each area is the run of four maps you already had, with a biome and enemies of its own.

| # | Decision | Reason | To undo |
|---|---|---|---|
| 62 | A run is an "area" now, not a "chapter" | That's what you called it, and there's no order to read them in | Easy |
| 63 | **Check this.** Areas open along roads, with two or three to choose from. The Works needs seven of the others first | Ten in a row would be a corridor, and ten open at once would have no way through. Nobody has to win an area they hate | Easy, `from` and `needs` in each area |
| 64 | A cleared area can be gone back to, and pays the same again | Being stuck with a weak mech should always have a way out | Easy |
| 65 | **Check this.** Each area adds four or five enemies and a boss that live nowhere else, and shares the rest | 48 new ones. If everything were new, there'd be nothing to know from the last area | Easy, `enemies` in each area |
| 66 | Ground works the same everywhere. Lava, tar, acid and sea are water in the rules | Ten sets of rules would be too many to learn. Heat, darkness and the lie of the land make the places play differently | Moderate |
| 67 | Two areas are hot, one is cold and two are dark | It makes what's in the garage matter to where you go. It's written on the map before you leave | Easy, `cooling` and `sight` |
| 68 | A boss has two attacks and takes turns with them | One attack can be learnt in a turn. Two, for near and far, can't both be stood away from | Easy |
| 69 | The Warden is still the first boss | It was there already, and it drops a weapon you'll want | Easy |
| 70 | **Check this.** Three saves. The garage you had is Save 1 | Enough for a household. Your cores, bins and blueprints are kept | Easy, `SLOTS` in `saves.gd` |
| 71 | Runs won before there was a map count as wins in Overgrown War | It was the only place there was. Your garage hasn't any yet, so its map starts closed | Easy |
| 72 | A save that's thrown away is renamed, and stays on the disk | Nobody should lose a garage to one wrong click | Easy |
| 73 | "Carry on" goes straight back to an unfinished run | Going through the garage first was a click for nothing | Easy, `App.play` |
| 74 | The van drives along the road to where you click | It's quick, and it shows how the areas join. A second click hurries it | Easy |
| 75 | A test drive only offers maps from the area the van is in | Otherwise the tenth area could be seen on the first day | Easy |
| 76 | Danger is mostly more armour, and never more damage from the same enemy | A number you've learnt stays true | Easy, `tough` in each mission |
| 77 | The new enemies make the sounds that others like them make | Sounds go by how a thing moves and shoots, so all 48 had them already. There's still no music | |
