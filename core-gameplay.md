# Core gameplay

The design, and the reasons for it. [CONTEXT.md](CONTEXT.md) says what each term means.

## The idea

You home-brew a war machine out of whatever you can find, cross a strip of hostile country in it, and come back with more to build with. The pleasure is in the tinkering, and the battles exist to test it. So the rules of battle must make every component show: where the armour is, how it moves, what each side carries, and how hot it runs.

The first version had ready-made parts with sliders, and it was dull. Nudging a number isn't building. Now every weapon, chassis and body is put together from components, on an exploded drawing.

## Building

There are 275 components. Each part starts with a main one, and that decides what else it takes.

| Part | Main component | Other places |
|---|---|---|
| Weapon | 1 of 27 types | A barrel, lens, nozzle or head, then a feed, a load, a mount and an extra. Guns and explosives also have a calibre |
| Chassis | 1 of 13 frames | Tyres, links or feet, then an engine and springs |
| Body | 1 of 9 frames | Plating, a layer, cooling, power and a system. Up to three gadgets, and on three of them a light gun on the roof |

- **Only matching sizes fit.** A weapon is light, medium or heavy, and so are most of the things that go on it. An adapter gets round that once, but fills the place for an extra.
- **Nothing is simply better.** Every component gives something up, and `./check.sh` fails if one is as good as another in every way and better in one.
- **Plain components never run out,** so losing a mech can't leave you with nothing to drive.
- **You start with four weapons:** an Autocannon, a Scattergun, a Laser and, for getting up close, a Chainsaw. They go on a Strider with a Hauler on top. Those and the simplest thing for each place on them are plain. Everything else has to be found, mostly on enemies, so every fight can give you something new to build with.
- **What you can't use yet isn't shown.** There's always another bit for a drill, but it only turns up in the bins once you have a drill.
- **Every change shows before and after,** for the whole mech, before you make it. The comparison comes from making the change on a copy, so it can't be wrong.
- **You can try it first,** on the test range, in the garage or in a workshop. Straw men don't shoot back.

Changing anything is free, everywhere. Tinkering is the point of the game, so nothing should discourage it.

### What pulls against what

| Limit | Settled | Going over it |
|---|---|---|
| Weight | On the bench | Costs speed |
| Power | On the bench | Makes heat every turn |
| Heat | In battle | Hurts the part that made it |

A laser is light, but it's hot and draws power. An autocannon is heavy and cool. A belt feeds a gun for longer and takes longer to change. A turbo buys four more moves with a turn's shooting.

## A turn

1. Every awake enemy has already shown its threat: the tiles it will hit, and how hard.
2. You get **three actions.** A move, a turn on the spot, a shot and a gadget take one each, in any order, and three diamonds at the bottom of the screen show what's left. Moving and both guns is all three. Moves still come out of your speed, so two moves go no further than one. Moves can be undone until you do something else.
3. The threats land, on whatever is there now, and the storm bites whatever has ended the turn in it.
4. Enemies move, and show their next threat.

**Nothing in a battle is left to chance.** No shot misses and no damage is rolled. You see what a shot will do before you fire it, and what the enemies will do to you before you end the turn. If something goes wrong, it was a decision.

## Facing

Facing does two jobs, and they pull against each other.

- **Reach.** A weapon fires the way you face, and to its own side.
- **Cover.** A hit from the front strikes the body, from a side that side's weapon, and from behind the chassis.

Turn a shoulder to the enemy, and the hit lands on a weapon and not the body. But then only that weapon can answer. Losing a weapon hurts for the rest of the map, and losing the body ends the run, and costs you everything that was fitted.

## Moving

| | Wheels | Tracks | Legs | Hover |
|---|---|---|---|---|
| Turning | Free while moving, 1 on the spot | 1 for each quarter turn, but reversing is free | Free | Free while moving, 1 on the spot |
| Road | 1 or 2 more moves | | | |
| Mud | 3 | 1 | 2 | 1 |
| Scrub | Most can't pass | Crushes it | 2 | 2 |
| Ledges | Only by ramp | Only by ramp | 2 to climb | Only by ramp |
| Water | With tyres that float | With links that float | With feet that float | 1 |

The chassis decides which fights you can avoid. Wheels run past, legs take the high ground, tracks go through the middle and take it on the armour, and a hover skirt goes where nobody can follow. Tyres, links and feet then bend those rules: balloon tyres and bog shoes float, claws grip, and spiked links hurt whatever you pass.

Speed is worth more than anything else in automatic battles, so everything that adds it costs dearly in heat, weight or armour.

## Weapons

| Kind of damage | Types | For |
|---|---|---|
| Ballistic | Autocannon, Rotary Gun, Long Rifle, Scattergun, Rail Driver | Reliable work, near or far. Plating stops small rounds |
| Explosive | Rocket Rack, Grenade Thrower, Mortar, Howitzer, Mine Layer | Groups, and things that hide |
| Energy | Laser, Pulse Gun, Arc Coil, Microwave Dish, Plasma Caster | Lined-up enemies and thick plating. Hot, and hungry for power |
| Chemical | Acid Sprayer, Acid Lobber, Foam Gun, Flamethrower, Napalm Lobber | Damage that carries on, and ground nobody wants to stand on |
| By hand | Chainsaw, Drill, Pile Driver, Wrecking Ball, Harpoon, Grabber | The most damage of all, if you dare |
| Lions | Lion Cannon | Fires lions |

**With no working weapon on a side, the mech rams with it,** for a little damage and a shove. Automatic battles showed why: with both weapons wrecked, a Clear map couldn't be won.

**Pushing and pulling matter as much as damage.** Threats land on tiles, so moving an enemy moves its aim. Deep water destroys any enemy that's pushed in and can't float, and two machines that collide are both hurt.

**Hazards** stay on the ground: flames, acid, smoke, oil and mines. They work on everybody, you included. A mine used to wait until something trod on it, and in automatic battles hardly anything did, because most enemies stop short of you. So yours now hop at the first enemy to move within a tile, and a mine layer can toss one straight under somebody.

## Gadgets

Up to three, on the nose, the back and the belly. Each has a button in battle, and needs a few turns to be ready again.

| Place | Gadgets |
|---|---|
| Nose | Ram Plate, Winch, Smoke Launcher, Repair Arm, Shock Pulse |
| Back | Turbo, Overdrive, Coolant Flush, Mine Dropper, Oil Slick |
| Belly | Jump Jets, Anchor Spikes, Shield Dome, Decoy |

## Enemies

| Enemy | Threat | The question it asks |
|---|---|---|
| Mine Crab | Runs up and blows up. Also when it's destroyed | Where will it be when it goes off? |
| Husk Walker | Swings at the three tiles in front of it | Can you beat it before it lands? |
| Flame Dog | Breathes fire over everything in front of it | Can you do without that ground? |
| Leaper | Lands beside you, over water and ledges | Who's behind you? |
| Burrower | Can't be hit until it comes up to bite | Can you save a shot for it? |
| Skiff | A burst down one lane, then it's across the water | Can you catch it? |
| Mortar Cart | A tile and its neighbours, from far off | Can you keep moving? |
| Gun Hound | Wherever you are when it lands, if it can see you | What will you turn towards it? |
| Spitter | Acid that lies where it lands | Where will you stand next turn? |
| Rocket Truck | One lane, with a bang at the end | What are you standing next to? |
| Minelayer | A mine where you're going | Do you need to go that way? |
| Harpooner | Reels you in to its friends | Where would you rather not be? |
| Sniper Stilt | One shot, from very far, straight through plating | Can you get to it, or behind something? |
| Shield Hauler | Shoves. Nothing gets through its front | Can you get round it? |
| Lancer | A beam through trees, friends and you | Whom else can you line up? |
| Bulldozer | Three tiles, and a long shove | How near is the water? |
| Sentry Gun | All four lanes at once. Never moves | Can you come at it from a corner? |
| Arc Pylon | The same, and you can't move after it | Can you be done before it fires? |
| Repair Drone, Carrier, Jammer, Magpie | None of their own | Will you go out of your way to deal with it first? |
| Rival, Warden | A mech like yours, whose parts can be wrecked | Do you want its weapon, or do you want to live? |

Those are the ones that turn up all over the country. Each area adds four or five of its own, which live nowhere else, for 73 in all:

| Area | Only there | What they have in common |
|---|---|---|
| The Long Dry | Dust Buggy, Scorpion, Sand Shark, Sun Mirror | They reach you over and under things |
| Low Tide | Gunboat, Anchor Crab, Depth Charge, Gull | Water is no protection |
| Bad Water | Bog Toad, Stinger, Gasbag, Sludge Tanker | What they leave on the ground is worse than the hit |
| Rush Hour | Riot Van, Street Sweeper, Traffic Light, Parking Warden | They hold the lanes, and fine you for standing in one |
| Whiteout | Snowplough, Snow Cannon, Frost Hound, Icicle Gun | They slow you down |
| Cinder Peak | Furnace, Ember Bat, Slag Beetle, Magma Mortar | Everything they do burns |
| High Wires | Wire Walker, Storm Kite, Substation, Thunder Ram | Lightning, and not moving after it |
| Lights Out | Drill Mole, Rock Crusher, Mine Cart, Crystal Gun | They're close before you know it |
| The Works | Arc Welder, Nailer, Stamping Press, Inspector, Assembler | They mend and make each other |

Missions ask for sorts of enemy, such as "any gun", and not for names, so no two runs meet the same ones. They get whichever of that sort live in the area. The harder ones only turn up on later maps.

**Every area ends in a boss.** The first is the Warden, a mech like yours. The other nine have two attacks and use them by turns, one for near and one for far, so there's no one distance that's safe from both. You can always see which is coming.

**Every threat covers ground.** The first version's threats covered a tile or two, and a careful automatic player lost no armour at all, because there was always somewhere to step.

**Dodging can't always work,** or slow mechs would have no place and fast ones no worries. So enemies don't all aim at where you are. Each picks the tiles you'd most like to be on that nobody else has covered yet.

**One gun follows you.** Playing by hand showed that every other threat could be sidestepped, turn after turn, so where the armour was hardly mattered. The Gun Hound's threat is a dashed line to your mech, and it lands unless you get out of its sight, beat it first, or turn something thick towards it.

## Drops

About every other enemy is carrying a component. An automatic player picks up three on the first map, and brings about 16 new ones home from a run, with what it salvages and buys. Point at an enemy to see what it has. Beat it, and what it carried lies where it fell until you pass within a tile, or until a Magpie takes it. If you beat everybody on a map, you get the lot.

A beaten mech drops the best component of each part that still worked. So the way you beat it decides what you get: wreck its left arm to save yourself, and there's nothing left of it to take.

**Seven daft components are never for sale.** One enemy in 55 has one, which is about one a run. The Lads, five of them, will carry the mech on their shoulders. The Lion Cannon fires lions, which go for whoever they can reach, and when there's nobody left to bite, they come after you.

## Keeping it moving

A map can't be won by waiting. **On turn 3 a storm shows up behind you, and comes three squares further up the map every turn after.** Dots mark the squares it takes next.

- **It bites when a turn ends.** The first turn you end in it takes a quarter of a whole body's armour, the second in a row takes half, and the third finishes you. Get out and the count starts again. Plating and domes don't help. So it can be clipped and lived through, and can't be lived in.
- **It takes enemies as well,** on the same count. One that it finishes off leaves no scrap and no components.
- **Where everything has to be beaten, it stops a screen short of the far end.** Anywhere else it takes the lot, so a cache left behind is one you have to go back into the storm for.
- **Every country has its own,** and they all do the same:

| Area | Behind you |
|---|---|
| Overgrown War | A pollen storm |
| The Long Dry | A dust wall |
| Low Tide | A sea squall |
| Bad Water | An acid cloud |
| Rush Hour | A smog bank |
| Whiteout | An ice storm |
| Cinder Peak | An ash cloud |
| High Wires | A thunderstorm |
| Lights Out | Rockfall dust |
| The Works | Scalding steam |

From the turn of the alarm, hunters arrive behind you as well, every few turns, just ahead of it.

## Missions

| Mission | What it takes |
|---|---|
| Cross | Reach the far edge |
| Find | Open every cache, then reach the far edge |
| Clear | Beat every enemy |

Later: **Outrun** (something huge closes in from behind), **Escort** (a convoy crosses with you), **Hold out** (survive at a relay halfway) and **Big game hunt** (one giant with parts to shoot off).

**Caches** are off the straight way, on ground that every chassis can get to. Each holds a little scrap, and a map with caches gives you a second pick from the salvage. An arrow points to the nearest one that's out of view.

## The country

There are ten areas on the world map, joined by roads. You start in Overgrown War. Winning a run clears the area, and that opens the roads to the next ones.

| Area | Country | Danger | Open after | Boss | Cores |
|---|---|---|---|---|---|
| Overgrown War | Meadow over old battlefields | 1 | | Warden | 15 |
| The Long Dry | Desert. Hot: the mech cools by 4 less | 2 | Overgrown War | Landship | 19 |
| Low Tide | Drained harbour | 2 | Overgrown War | Kraken | 19 |
| Bad Water | Poisoned marsh | 3 | The Long Dry | Toad Queen | 23 |
| Rush Hour | City with nobody in it | 3 | The Long Dry or Low Tide | Number Nine | 23 |
| Whiteout | Snow. Cold: the mech cools by 5 more | 3 | Low Tide | Mammoth | 23 |
| Cinder Peak | Volcano. Hot: the mech cools by 6 less | 4 | Bad Water | Smelter | 28 |
| High Wires | Moor in a storm. Enemies notice you within 7 tiles, not 9 | 4 | Whiteout or Rush Hour | Conductor | 28 |
| Lights Out | Mine. Enemies notice you within 6 tiles | 4 | Rush Hour or Bad Water | Excavator | 28 |
| The Works | Factory where they're made | 5 | Any danger 4 area, and 7 cleared in all | Foreman | 44 |

- **There's always more than one way to go,** after the first win. If one area is too much for the mech you have, try its neighbour, or go back to one you've cleared. It pays the same again.
- **The Works needs seven others first,** so that most of the country gets seen, but nobody has to finish an area they hate.
- **Lava, tar, acid and sea are all water in the rules.** A biome changes what the ground looks like and is called, not what it does. What does change is the heat, how far enemies see, and how much water, cover and road there is.
- **You see who lives there before you go,** on the map, with what's unusual about the place. So you can build for it.
- **Danger is mostly more armour,** and enemies that ask harder questions. Nothing hits you harder just because it's later.

## A run

Every area is four maps: one to cross, one with caches to find, one to clear, and then the boss. Damage stays with you from map to map until you pay to repair it.

After each of the first three maps:

1. **Salvage.** You take one thing from what's lying about: a component, or some scrap.
2. **Workshop.** You spend scrap on repairs, or on one of five components for sale, and sell what you don't want for half its price. You can rebuild the mech from anything in your bins, as often as you like, for nothing.

Repairs and components both cost scrap, and there's never enough for everything. That's the choice a workshop is there to give you.

**What you stand to lose** is what's fitted. If the mech is destroyed, everything on it that isn't plain is gone, and everything in your bins gets home. So each time you find something good, there's a question: fit it and win with it, or keep it safe?

**You can drive home from any workshop** with everything you have, and the cores for the maps you finished. Giving up in the middle of a battle leaves the mech there.

## Home

Every finished map earns **cores**, whether or not the run is won, so no run is wasted. They build two things in the garage:

| Upgrade | Levels | Each level |
|---|---|---|
| Scrap heap | 3 | 10 more scrap at the start of a run |
| Lathe | 1 | Copies any component you own, for a few cores |

- Everything you bring home goes in the bins, for good or until you lose it.
- Everything in the bins comes along on every run.
- Blueprints keep a whole mech, with all its components.
- A test drive takes the mech onto any map of the area the lorry is in, with nothing to win or lose.
- The mech can be painted in eight colours.

You can stop at any time. The run is saved after every choice, and waits for you. There's room for three games, each with its own garage and its own progress across the country.

## Whom it's balanced for

An automatic player called **ordinary** plays carefully, but every third turn it stops looking at the threats. That's a guess at a person. The target is that it wins 20 to 40% of runs, starting with any two of the four plain weapons. The target was 50 to 70%, and that played as super easy, so take these players as a rough guide and no more.

| Player | Runs won, of 600 |
|---|---|
| Ordinary | 38% |
| Careful, every turn | 48% |
| Expert, who also works out what the enemies will do next | 54% |
| Clumsy, who never looks at threats | 19% |

All of them pick their first weapons at random, which no person would. You should do better.

Those are runs in Overgrown War, from an empty garage. Later areas are measured by playing whole games, with the garage carried over from run to run. 145 of 160 games got to the end, in 40 runs each on average:

| Area | Runs won | Tries before a win |
|---|---|---|
| Overgrown War | 41% | 2.4 |
| Low Tide | 20% | 4.9 |
| The Long Dry | 29% | 3.4 |
| Bad Water | 13% | 7.1 |
| Rush Hour | 16% | 5.5 |
| Whiteout | 24% | 3.9 |
| Cinder Peak | 39% | 2.5 |
| High Wires | 33% | 3.1 |
| Lights Out | 32% | 3.0 |
| The Works | 27% | 3.5 |

The first area is won a little more often here than in the table above, because whatever a lost run brought home is there for the next try. The rest are harder than the first, and Bad Water is the hardest.

The automatic player starts each of these games with a Scattergun and a Laser, and only ever changes to something it has found. So it never picks up the Chainsaw it starts with, and a person who does may find them easier than this.
