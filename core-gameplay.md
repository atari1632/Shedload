# Core gameplay

The design, and the reasons for it. [CONTEXT.md](CONTEXT.md) says what each term means.

## The idea

You cross a strip of hostile country in a mech you built yourself, then take it apart and build it better. The pleasure is in the tinkering, and the battles exist to test it. So the rules of battle must make every part of a build show: where the armour is, how it moves, what each side carries, and how hot it runs.

## A turn

1. Every awake enemy has already shown its threat: the tiles it will hit, and how hard.
2. You move up to your speed and fire each loaded weapon once, in any order, and you can split your moves around your shots. Moves can be undone until you fire.
3. The threats land, on whatever is there now.
4. Enemies move, and show their next threat.

**Nothing is left to chance.** No shot misses and no damage is rolled. You see what a shot will do before you fire it, and what the enemies will do to you before you end the turn. If something goes wrong, it was a decision.

## Facing

Facing does two jobs, and they pull against each other.

- **Reach.** A weapon fires the way you face, and to its own side.
- **Cover.** A hit from the front strikes the body, from a side that side's weapon, and from behind the chassis.

Turn a shoulder to the enemy, and the hit lands on a weapon and not the body. But then only that weapon can answer. Losing a weapon hurts for the rest of the map, and losing the body ends the run.

## Moving

| | Wheels | Tracks | Legs |
|---|---|---|---|
| Speed | 5, and 2 more when a turn starts on road | 4 | 4 |
| Carries | 9 | 16 | 11 |
| Turning | Free while moving, 1 on the spot | 1 for each quarter turn, but reversing is free | Free |
| Mud | 3 | 1 | 2 |
| Scrub | Can't pass | Crushes it | 2 |
| Ledges | Only by ramp | Only by ramp | 2 to climb |

The chassis decides which fights you can avoid. Wheels run past, legs take the high ground, and tracks go through the middle and take it on the armour. Tracks were meant to have 3 speed, but speed is worth so much here that they won only 17% of automatic runs, against 65% for legs. At 4 they win 61%, and pay in turning instead.

## Weapons

| Weapon | Shape | For |
|---|---|---|
| Chainsaw | The next tile | High damage and no waiting, if you dare |
| Shotgun | A cone 3 deep, weaker further out | Crowds, and shoving the nearest back |
| Laser | Straight through everything in a line | Lined-up enemies. Very hot |
| Autocannon | The first thing in a long line | Reliable work at range |
| Mortar | A tile and its neighbours, over cover | Things that hide. Not up close |
| Harpoon | The first thing in a line, pulled to you | Moving enemies into water, or into each other's fire |

**With no working weapon on a side, the mech rams with it,** for a little damage and a shove. Automatic battles showed why: with both weapons wrecked, a Clear map couldn't be won.

**Pushing and pulling matter as much as damage.** Threats land on tiles, so moving an enemy moves its aim. Deep water destroys anything that's pushed in, and two machines that collide are both hurt.

## Weight and heat

Two limits, pulling different ways. Weight is decided in the workshop: heavy weapons need a chassis that can carry them, or cost speed. Heat is decided in the battle: hot weapons can't be fired freely, and going over the limit hurts the weapon you fired. A laser is light and hot. An autocannon is heavy and cool.

## Tinkering

- **Dials.** Turning one down pays for turning another up, up to 3 steps each way. Nothing is free, so a dial is a choice about what you'll do with the part.
- **Mods** change how a part behaves. They're found, not bought, so each run's mech goes somewhere different.

Pointing at any change shows what it would do to the whole mech, before and after, even if you can't afford it yet. The comparison comes from making the change on a copy, so it can't be wrong.

A step up has a price in points, and a step down pays the same. The prices come from automatic battles that try thousands of random tunings. Speed costs 4 to 6 points a step, because nothing else is worth as much.

| Mod | On | What it does |
|---|---|---|
| Autoloader | Weapon | Fires twice in a turn |
| Sawn-off | Weapon | Shorter, much harder, and shoves further |
| Swivel Mount | Weapon | Fires in every direction, whichever way you face |
| Piercing Rounds | Weapon | Goes through the first thing it hits |
| Heat Sink | Body | The first shot each turn is free of heat |
| Shock Plate | Body | Softens the first hit on the body each turn |
| Spiked Hubs | Chassis | Hurts everything you pass, once a turn each |
| Gimbal Drive | Chassis | Turns for nothing |
| Climbing Claws | Chassis | Rough ground costs no more than open ground |

## Enemies

| Enemy | Threat | The question it asks |
|---|---|---|
| Sentry gun | All four straight lanes at once. Never moves | Can you come at it from a corner? |
| Mine crab | Runs up and blows up. Also when it's killed | Where will it be when it goes off? |
| Husk walker | Swings at the three tiles in front of it | Can you kill it before it lands? |
| Mortar cart | A tile and its neighbours, from far off | Can you keep moving? |
| Shield hauler | Shoves. Nothing gets through its front | Can you get round it? |
| Gun hound | Wherever you are when it lands, if it can see you | What will you turn towards it? |
| Warden | A mech like yours, whose parts can be wrecked | Do you want its weapon, or do you want to live? |

**Every threat covers ground.** The first version's threats covered a tile or two, and a careful automatic player lost no armour at all, because there was always somewhere to step. So a sentry covers four lanes and a husk its whole front, and there are three or four enemies in a group.

**Dodging can't always work,** or slow mechs would have no place and fast ones no worries. So enemies don't all aim at where you are. Each picks the tiles you'd most like to be on that nobody else has covered yet.

**One gun follows you.** Playing by hand showed that every other threat could be sidestepped, turn after turn, so where the armour was hardly mattered. The gun hound's threat isn't on a tile. It's a dashed line to your mech, and it lands unless you get out of its sight, beat it first, or turn something thick towards it. With hounds about, a careful automatic player loses more than twice the armour, and still wins.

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

Chapter 1, Overgrown War, is four maps: Cross, Find, Clear, then Clear with the Warden. Enemies get tougher as you go. Damage stays with you from map to map until you pay to repair it.

After each of the first three maps:

1. **Salvage.** You take one thing from what's lying about: a damaged part, a mod, some scrap, or any weapon that was still working on an enemy mech when you beat it.
2. **Workshop.** You spend scrap on repairs, on one of three parts for sale, or on **honing**: one more point for a part's dials, for the rest of the run. You can rebuild the mech from anything you hold, as often as you like, for nothing.

Repairs, parts and points all cost scrap, and there's never enough for everything. That's the choice a workshop is there to give you.

A wrecked part is repaired at the next workshop. It's never lost, because a part you've tuned is work you've done.

## Home

Every finished map earns **cores**, whether or not the run is won, so no run is wasted. Cores unlock parts and build three things in the garage:

| Upgrade | Each level |
|---|---|
| Stores | 10 more scrap at the start of a run |
| Tool Bench | 1 more point for every part, wherever it's found |
| Mod Rack | 1 mod to set out with, from those you've brought home |

- A weapon taken off an enemy mech is unlocked for good, if you win the run.
- Mods you hold when a run ends are known at home from then on.
- Each part remembers how it was tuned, so trying something else costs nothing.
- Blueprints keep a whole mech, with its dials and mods.
- A test drive takes the mech onto any map, with nothing to win or lose.

You can stop at any time. The run is saved after every choice, and waits for you.

## Whom it's balanced for

An automatic player called **ordinary** plays carefully, but every third turn it stops looking at the threats. That's a guess at a person, and it hasn't been checked against any. The target is that it wins 50 to 70% of runs with what you have at the start.

| Player | Runs won, of 600 |
|---|---|
| Ordinary | 63% |
| Ordinary, with every part unlocked and everything built | 76% |
| Careful, every turn | 91% |
| Clumsy, who never looks at threats | 6% |
