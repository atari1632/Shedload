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
2. You move up to your speed, fire what's loaded and use your gadgets, in any order, and you can split your moves around your shots. Moves can be undone until you do something else.
3. The threats land, on whatever is there now.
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

Missions ask for sorts of enemy, such as "any gun", and not for names, so no two runs meet the same ones. The harder ones only turn up on later maps.

**Every threat covers ground.** The first version's threats covered a tile or two, and a careful automatic player lost no armour at all, because there was always somewhere to step.

**Dodging can't always work,** or slow mechs would have no place and fast ones no worries. So enemies don't all aim at where you are. Each picks the tiles you'd most like to be on that nobody else has covered yet.

**One gun follows you.** Playing by hand showed that every other threat could be sidestepped, turn after turn, so where the armour was hardly mattered. The Gun Hound's threat is a dashed line to your mech, and it lands unless you get out of its sight, beat it first, or turn something thick towards it.

## Drops

About one enemy in three is carrying a component. Point at it to see which. Beat it, and what it carried lies where it fell until you pass within a tile, or until a Magpie takes it. If you beat everybody on a map, you get the lot.

A beaten mech drops the best component of each part that still worked. So the way you beat it decides what you get: wreck its left arm to save yourself, and there's nothing left of it to take.

**Seven daft components are never for sale.** One enemy in 55 has one, which is about one a run. The Lads, five of them, will carry the mech on their shoulders. The Lion Cannon fires lions, which go for whoever they can reach, and when there's nobody left to bite, they come after you.

## Keeping it moving

A map can't be won by waiting. From the turn of the alarm, hunters arrive behind you every few turns.

## Missions

| Mission | What it takes |
|---|---|
| Cross | Reach the far edge |
| Find | Open every cache, then reach the far edge |
| Clear | Beat every enemy |

Later: **Outrun** (something huge closes in from behind), **Escort** (a convoy crosses with you), **Hold out** (survive at a relay halfway) and **Big game hunt** (one giant with parts to shoot off).

**Caches** are off the straight way, on ground that every chassis can get to. Each holds a little scrap, and a map with caches gives you a second pick from the salvage. An arrow points to the nearest one that's out of view.

## A run

Chapter 1, Overgrown War, is four maps: Cross, Find, Clear, then Clear with the Warden. Damage stays with you from map to map until you pay to repair it.

After each of the first three maps:

1. **Salvage.** You take one thing from what's lying about: a component, or some scrap.
2. **Workshop.** You spend scrap on repairs, or on one of five components for sale, and sell what you don't want for half its price. You can rebuild the mech from anything in the van, as often as you like, for nothing.

Repairs and components both cost scrap, and there's never enough for everything. That's the choice a workshop is there to give you.

**What you stand to lose** is what's fitted. If the mech is destroyed, everything on it that isn't plain is gone, and what's in the van gets home. So each time you find something good, there's a question: fit it and win with it, or keep it safe?

**You can drive home from any workshop** with everything you have, and the cores for the maps you finished. Giving up in the middle of a battle leaves the mech there.

## Home

Every finished map earns **cores**, whether or not the run is won, so no run is wasted. They build three things in the garage:

| Upgrade | Levels | Each level |
|---|---|---|
| Stores | 3 | 10 more scrap at the start of a run |
| Bigger van | 3 | Room for 4 more spares, on top of 10 |
| Lathe | 1 | Copies any component you own, for a few cores |

- Everything you bring home goes in the bins, for good or until you lose it.
- Before a run, you choose which spares go in the van.
- Blueprints keep a whole mech, with all its components.
- A test drive takes the mech onto any map, with nothing to win or lose.
- The mech can be painted in eight colours.

You can stop at any time. The run is saved after every choice, and waits for you.

## Whom it's balanced for

An automatic player called **ordinary** plays carefully, but every third turn it stops looking at the threats. That's a guess at a person, and it hasn't been checked against any. The target is that it wins 50 to 70% of runs, starting with a random mech made only of plain components.

| Player | Runs won, of 600 |
|---|---|
| Ordinary | 56% |
| Careful, every turn | 66% |
| Expert, who also works out what the enemies will do next | 72% |
| Clumsy, who never looks at threats | 26% |

All of them build their first mech at random, which no person would. You should do better.
