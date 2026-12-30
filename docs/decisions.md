# Decisions

Choices made while building, with the reason and how hard each is to undo. The ones most worth a look are marked **Check this**.

## Before the first playtest

| # | Decision | Reason | To undo |
|---|---|---|---|
| 1 | **Check this.** The strip runs from top left to bottom right | You see the mech's front and both weapons. The other way, you mostly see its back. Press V to compare | Easy until there's art: `Iso.down` in `game/app/battle/iso.gd` |
| 2 | **Check this.** Facing decides which part a hit lands on, and which weapon can answer | It makes where you put your armour matter, and gives every move a second question | Hard |
| 3 | A wrecked part isn't lost. It stops working until it's repaired | Permanent losses were too stiff in DeckGame's playtest | Easy |
| 4 | **Check this.** Enemies aim at tiles, not at the mech | Stepping away works, and enemies can be made to hit each other | Hard |
| 5 | Scripts are read once and become plain data. DeckGame runs its scripts during a fight | Automatic battles run on every core, so balance can be measured in seconds. See [ADR 0002](adr/0002-scripts-are-read-once.md) | Moderate |
| 6 | Sentry guns cover all four lanes, husk walkers swing at three tiles, and groups have three or four enemies | With smaller threats, a careful automatic player almost never lost any armour | Easy |
| 7 | A side with no working weapon can ram, for 1 damage and a shove | With both weapons wrecked, a Clear map couldn't be won | Easy |
| 8 | You can move, fire, then move again with what's left | Tried both ways with automatic players, before 6, and win rates hardly changed. This way allows more plans | Easy |
| 9 | The map generator never blocks the route, whatever the chassis | Being stuck because of what you chose at the garage would feel unfair | Moderate |
| 10 | Mechs can't be shoved into water. Enemies can, and are destroyed | Losing a run to one shove would be too harsh | Easy |
| 11 | Everything was first drawn in code from boxes, at half size and shown doubled | It cost no PixelLab credits, and pictures could then replace the boxes one by one | |
| 12 | The colours are olive plate, amber for what you can act on, blue for where you can go and red for danger. Danger is striped as well | It suits chapter 1, and stripes can be told apart without seeing red | Easy |
| 13 | There's no sound yet | Planned with the art, in step 7 | |
| 14 | **Check this.** Gun hounds were added. Their gun follows the mech, unlike every other threat | On a map played by hand, everything else could be sidestepped every turn | Easy: leave them out of the missions |

## The run and the garage

| # | Decision | Reason | To undo |
|---|---|---|---|
| 15 | **Check this.** Runs are balanced so that an "ordinary" automatic player wins 50 to 70%. It now wins 63% | It's a careful player that stops looking every third turn. That's my guess at a person, so your own runs count for more | Easy, in `game/content` |
| 16 | **Check this.** Damage carries over from map to map, and repairs compete with buying and honing | Otherwise scrap would have no hard choices in it | Easy |
| 17 | Changing anything on the mech is free, in the garage and in workshops | Tinkering is the point of the game, so nothing should discourage it | Easy |
| 18 | A dial's step up costs what its step down pays, and speed costs most | In 6,000 automatic battles, speed was worth far more than anything else | Easy, in each part's script |
| 19 | Tracks have 4 speed, not the 3 that was planned | At 3 they won 17% of automatic runs, against 65% for legs. At 4 they win 61% | Easy |
| 20 | Cores are paid for each finished map, even if the run is lost | A lost run still gets you somewhere | Easy |
| 21 | Weapons taken off an enemy mech are unlocked at home only if the run is won. Mods are known at home however it ends | It gives the last map a prize, and keeps a lost run from feeling empty | Easy |
| 22 | A run is saved as its start and its choices, after every choice. Changing the scripts makes an unfinished run unloadable, and the file is set aside | A saved run can't disagree with the rules. While the numbers still change, expect to lose a run now and then. The garage always survives | Moderate |
| 23 | You start with legs or tracks, two bodies and four weapons. Wheels, the Bulwark, the harpoon and the mortar cost 4 to 6 cores each | Something to look forward to after the first run | Easy, `unlock` in each script |
| 24 | The test bench is gone. The garage's test drive does its job | One place to build a mech, not two | |

**Known weak spots,** from the automatic battles: the Swivel Mount and Climbing Claws hardly help, and neither does the armour dial on a chassis. On tracks, the speed dial is still worth more than it costs, so it only goes up 1 step.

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
| 32 | Parts are shown on cards and buttons by their own field pictures. Only mods, upgrades, scrap and cores have icons | What you pick is what you see on the mech, and it cost nothing to paint | Easy |
| 33 | Wrecked parts smoke, as well as going dark | You can tell at a glance which arm is gone, on your mech and on the Warden | Easy |
| 34 | The pointer that shows which way a machine faces lies further out for wide ones, and over the next tile's ground | Tracks hid it going away from you, and the ground hid it coming towards you | Easy, in `unit_view.gd` |
| 35 | Only the dark belts of the tracks move | The painter let the yellow guards shimmer as well | Easy, in `art/pack.py` |
