# Shedload

A turn-based tinkerer's game in which one home-made mech crosses a strip of hostile country at a time, and is rebuilt between crossings from whatever was found on the way.

## Language

### Building

**Component**:
The smallest thing that can be fitted, such as a barrel, an engine or a sheet of armour.
_Avoid_: Piece (except in code), item, mod, upgrade

**Part**:
A chassis, a body or a weapon, put together from components. Each has its own armour.
_Avoid_: Module, limb, assembly

**Place**:
Where on a part a component goes. Each takes one component, of one sort.
_Avoid_: Slot, socket (except for where it's drawn, and for a joint on a model)

**Frame**:
The main component of a chassis or a body, which decides what other places it has.
_Avoid_: Base, hull, platform

**Type**:
The main component of a weapon, which decides its size, how it hits and what other places it has.
_Avoid_: Receiver, class, kind

**Size**:
Light, medium or heavy. A weapon is the size of its type, and its components must match.
_Avoid_: Weight class, tier

**Adapter**:
A component that lets one other, a size up or down, fit anyway.
_Avoid_: Converter

**Plain**:
A component that never runs out, so there's always something to build with.
_Avoid_: Basic, common, starter

**Rare**:
A component that's never for sale, and is only found on an enemy now and then.
_Avoid_: Legendary, epic, unique

**Mech**:
The player's machine: one chassis, one body, and a weapon on each side. Some bodies take a third on the roof.
_Avoid_: Robot, player, character

**Chassis**:
The part the mech moves on: legs, wheels, tracks or a hover skirt.
_Avoid_: Motion type, legs (for all of them), drive

**Body**:
The part that carries the weapons and the gadgets and cools them, and whose loss ends the run.
_Avoid_: Torso, core, hull

**Weapon**:
The part on the left, the right or the roof of the body.
_Avoid_: Arm (except when describing where it is), gun (except for one with a barrel), tool

**Gadget**:
A component on the body's nose, back or belly that does something when it's used, and has its own button.
_Avoid_: Ability, skill, system

**Feed**:
The component that decides how many shots a weapon holds, how many it can fire in a turn, and how long it takes to reload.
_Avoid_: Magazine (that's one of them), ammo

**Load**:
The component that decides what happens when a weapon hits.
_Avoid_: Ammo, round

**Bench**:
The screen where a mech is built, as an exploded drawing. It's in the garage and in workshops.
_Avoid_: Editor, loadout screen

**Bins**:
Every component that's owned and not fitted. They come along on every run, and always get home.
_Avoid_: Inventory, stash, storage

**Test range**:
A field with things to shoot at, to try a mech that's still on the bench.
_Avoid_: Sandbox, tutorial

### Limits

**Weight**:
What the body, the weapons and their components add up to. More than the chassis carries costs speed.
_Avoid_: Mass

**Power**:
What lasers, coils and some gadgets draw, and the body supplies. Drawing more than that makes heat every turn.
_Avoid_: Energy (that's a kind of damage), electricity

**Heat**:
What firing adds to the mech, and the body takes away at the end of each turn.
_Avoid_: Temperature

**Speed**:
How many moves the mech has each turn.
_Avoid_: Action points, movement points

**Action**:
One order to the mech: a move, a turn on the spot, a shot or a gadget. There are three a turn, and moves still come out of its speed.
_Avoid_: Action point, AP

**Reload**:
How many turns a weapon must wait once its feed is empty.
_Avoid_: Cooldown, recharge

### Damage

**Armour**:
How much damage a part takes before it's wrecked.
_Avoid_: Health, hit points, defence

**Plating**:
What's taken off every round that hits, whatever its size, so many small rounds suffer most.
_Avoid_: Damage reduction, toughness

**Kind of damage**:
Ballistic, explosive, energy or chemical. Acid and fire are chemical.
_Avoid_: Element, damage type

**Wrecked**:
A part with no armour left. It does nothing until it's repaired.
_Avoid_: Destroyed, lost, broken

**Ram**:
What a side with no working weapon does: a little damage to the next tile, and a shove.
_Avoid_: Punch, melee, bash

**Hazard**:
Something lying on a tile: flames, acid, smoke, oil, a web or a mine.
_Avoid_: Trap, effect, zone

### The road

**Run**:
One attempt at an area, from the garage to the last map, the drive home or the loss of the mech.
_Avoid_: Campaign, expedition, playthrough

**Area**:
A stretch of country with its own biome, enemies, missions and boss, which one run takes place in. There are ten.
_Avoid_: Chapter, level, stage, zone, world

**World map**:
The screen with every area and the roads between them, where the lorry is driven from one to the next.
_Avoid_: Map (that's a strip of tiles), overworld

**Cleared**:
An area where a run has been won. It stays cleared, and can be gone back to.
_Avoid_: Completed, beaten, unlocked

**Open**:
An area the lorry can drive to, because one next to it has been cleared.
_Avoid_: Unlocked, available

**Biome**:
What an area looks like: its ground, what stands on it, its light and what's in the air. It changes no rules.
_Avoid_: Theme, tileset, terrain

**Twist**:
What an area does that no other does, such as the tide in Low Tide. It does change the rules. The first area has none.
_Avoid_: Modifier, mechanic, gimmick, event

**Cloud**:
The storm that shows up behind the mech on the third turn, comes three squares further every turn after, and hurts whatever ends a turn in it. Each biome has its own name and look for it, and it does the same everywhere.
_Avoid_: Storm (that's the Long Dry's twist), front (that's near facing), wall (that's rock)

**Gap**:
Two tiles of nothing across a road that has fallen in. It can be leapt, or gone round.
_Avoid_: Pit, hole, chasm

**Map**:
One strip of tiles, crossed from its start to its far edge.
_Avoid_: Level, stage, board

**Mission**:
What has to be done on a map: Cross, Find or Clear.
_Avoid_: Quest, objective, goal

**Turn**:
The player's three actions, then everything the enemies do.
_Avoid_: Round (that's one bullet), phase

**Facing**:
The one of four directions the mech or an enemy looks in, which decides where its weapons reach and what a hit strikes.
_Avoid_: Orientation, heading

**Ground**:
What a tile is made of: grass, road, mud or water, whatever they look like in the biome. Lava is water.
_Avoid_: Terrain, surface

**Ledge**:
The step between low and high ground.
_Avoid_: Cliff, wall, elevation

**Scrub**:
A small obstacle that tracks crush, legs step over and most wheels can't pass.
_Avoid_: Bush, debris

**Alarm**:
The turn from which hunters start to arrive behind the mech.
_Avoid_: Timer, turn limit

**Cache**:
A box on a map with scrap in it, opened by passing over it.
_Avoid_: Chest, crate, pickup

### Enemies and friends

**Enemy**:
Any machine that acts against the mech.
_Avoid_: Monster, mob, foe (except in code)

**Threat**:
What an enemy has shown it will do at the end of this turn, and the tiles it will hit.
_Avoid_: Intent, telegraph, warning

**Asleep**:
An enemy that hasn't noticed the mech, and does nothing.
_Avoid_: Idle, inactive, dormant

**Helper**:
An enemy with no weapon, that does something for the others.
_Avoid_: Support, healer

**Bubble**:
What some enemies have round them, that takes one whole shot and then grows back. A mech's dome is another thing: it takes an amount of damage.
_Avoid_: Shield, barrier

**Covered**:
An enemy that nothing fired can hurt, because a friend beside it is seeing to that.
_Avoid_: Shielded, immune, invulnerable

**Held**:
The mech, while an enemy has it on a line. It can't get further away than the line is long.
_Avoid_: Rooted, grappled, snared

**Boss**:
The one large enemy that an area's last map is about. All but the Warden have two attacks, and use them by turns.
_Avoid_: Elite, guardian

**Rival**:
Another tinkerer's mech, built from the same components as yours, and never the same twice.
_Avoid_: Elite

**Ally**:
Something a weapon lets out that fights on the mech's side, mostly.
_Avoid_: Pet, minion, summon

**Drop**:
A component an enemy was carrying, lying where it fell until something picks it up.
_Avoid_: Loot, reward

### Between maps

**Salvage**:
What can be taken after a map: a component or some scrap.
_Avoid_: Loot, reward, drop (that's from an enemy)

**Scrap**:
The currency collected on maps and spent in workshops.
_Avoid_: Gold, money, resources

**Workshop**:
The stop between two maps of a run, where the mech is repaired and rebuilt.
_Avoid_: Shop, garage, camp

**Lorry**:
What takes the mech from one area to the next on the world map. It carries nothing that has to be thought about.
_Avoid_: Van, truck, vehicle

**Driving home**:
Ending a run early from a workshop, with everything.
_Avoid_: Extract, retreat, quit

**Garage**:
Home, between runs, where the bins are and permanent upgrades are built.
_Avoid_: Workshop, base, hub

**Core**:
The currency earned by finishing maps, and spent in the garage.
_Avoid_: Gem, token, experience

**Lathe**:
A garage upgrade that copies a component you own, for cores.
_Avoid_: Crafting, printer

**Blueprint**:
A saved mech, with all its components.
_Avoid_: Loadout, preset, build

**Coat**:
One of the eight colours the mech can be painted.
_Avoid_: Skin, theme, livery

**Save**:
One of the three games that can be kept: a garage, how far it has got, and any unfinished run.
_Avoid_: Slot (except in code), profile, file

## Relationships

- A **Run** is in one **Area**, which is a series of **Maps** with a **Workshop** between each two
- An **Area** has exactly one **Biome** and at most one **Twist**, and is **Open** once any one of the areas it's reached from is **Cleared**
- A **Map** has exactly one **Mission**
- A **Mech** has exactly one **Chassis**, one **Body**, and up to two **Weapons**, or three if its **Body** has a roof mount. A roof **Weapon** is always light
- A **Part** has one main **Component**, a **Frame** or a **Type**, which decides its other **Places**
- A **Component** goes in one sort of **Place**, on the **Sizes** and sorts of **Part** it says it fits
- A **Weapon** reaches the way the **Mech** faces and to its own side, unless its mount says otherwise
- A hit from the front strikes the **Body**, from a side that side's **Weapon**, and from behind the **Chassis**
- A hit that would strike a **Wrecked** part strikes the **Body** instead
- Damage beyond a part's **Armour** is lost, and never carries over to another part
- A **Threat** is aimed at tiles, not at the **Mech**, and strikes whatever is there when it lands, including other **Enemies**
- One **Enemy**, the Gun Hound, is the exception: its **Threat** follows the **Mech** for as long as it can see it
- An **Enemy** attacks first and moves second, so a new **Threat** is always seen before it lands
- A side with no working **Weapon** can always **Ram**, so no battle is ever past winning
- Going past the **Heat** limit damages the **Part** that made the heat
- Your mine hops at the first **Enemy** to move within a tile of it. Theirs only go off under whatever steps on them. The **Mech** never walks over a mine on its way somewhere, but you can send it onto one
- An ordinary **Enemy** carries one **Component** at most. A mech **Drops** the best one of each **Part** that still worked when it was beaten
- A **Drop** is picked up by passing within a tile. Clearing the **Map** picks up all of them
- **Salvage** comes after each **Map** but the last, and then the **Workshop**
- Damage stays on a **Part** until it's repaired in a **Workshop**
- What's in the **Bins** always gets home. What's fitted to the **Mech** only does if the **Mech** does
- **Scrap** lasts for one **Run**. **Cores**, **Components** and what's built in the **Garage** are kept from run to run

## Example dialogue

> **Dev:** "If the left **Weapon** is **Wrecked** and something hits that side, is the hit wasted?"
> **Designer:** "No, it strikes the **Body**. A **Wrecked** part is a hole in your cover, not a shield."
>
> **Dev:** "And if the run is lost with that **Weapon** still fitted?"
> **Designer:** "Then every **Component** on it is gone, except the **Plain** ones, which never run out. Everything in the **Bins** is fine."

## Flagged ambiguities

- "part" could mean a whole weapon or one barrel. Resolved: a **Part** is the whole thing, and a barrel is a **Component**.
- "type" could mean a weapon or a kind of damage. Resolved: a **Type** is a weapon's main component. Damage comes in kinds.
- "garage" could mean home or the stop between maps. Resolved: the **Garage** is home, and a **Workshop** is on the road.
- "arm" could mean the weapon or where it is. Resolved: the part is a **Weapon**, on the left, the right or the roof.
- "level" could mean a map, height, or a part's quality. Resolved: a **Map**, and high or low ground. Components have no levels.
- "round" could mean a turn or a bullet. Resolved: a round is one bullet, and a **Turn** is a turn.
