# MechGame

A turn-based tinkerer's game in which one mech crosses a strip of hostile country at a time, and is rebuilt between crossings.

"MechGame" is a working title.

## Language

**Run**:
One attempt at a chapter, from the home garage to the last map or the loss of the body.
_Avoid_: Campaign, expedition, playthrough

**Chapter**:
A stretch of country with its own look, enemies and missions, which one run takes place in.
_Avoid_: World, biome, act

**Map**:
One strip of tiles, crossed from its start to its far edge.
_Avoid_: Level, stage, board

**Mission**:
What has to be done on a map: Cross, Find or Clear.
_Avoid_: Quest, objective, goal

**Mech**:
The player's machine: one chassis, one body and two weapons.
_Avoid_: Robot, player, character

**Part**:
A chassis, a body or a weapon. Each has its own armour.
_Avoid_: Component, module, limb

**Chassis**:
The part the mech moves on: wheels, tracks or legs.
_Avoid_: Motion type, legs (for all three), drive

**Body**:
The part that carries the weapons and cools them, and whose loss ends the run.
_Avoid_: Torso, core, hull

**Weapon**:
The part on one side of the body. The left one and the right one.
_Avoid_: Arm (except when describing where it is), gun, tool

**Facing**:
The one of four directions the mech or an enemy looks in, which decides where its weapons reach and what a hit strikes.
_Avoid_: Orientation, heading

**Armour**:
How much damage a part takes before it's wrecked.
_Avoid_: Health, hit points, defence

**Wrecked**:
A part with no armour left. It does nothing until it's repaired.
_Avoid_: Destroyed, lost, broken

**Heat**:
What firing adds to the mech, and the body takes away at the end of each turn.
_Avoid_: Energy, power

**Reload**:
How many turns a weapon must wait after it's fired. A weapon that waits for none can fire every turn.
_Avoid_: Cooldown, recharge

**Ram**:
What a side with no working weapon does: a little damage to the next tile, and a shove.
_Avoid_: Punch, melee, bash

**Speed**:
How many moves the mech has each turn.
_Avoid_: Action points, movement points

**Turn**:
The player's moves and shots, then everything the enemies do.
_Avoid_: Round, phase

**Threat**:
What an enemy has shown it will do at the end of this turn, and the tiles it will hit.
_Avoid_: Intent, telegraph, warning

**Enemy**:
Any machine that acts against the mech.
_Avoid_: Monster, mob, foe

**Asleep**:
An enemy that hasn't noticed the mech, and does nothing.
_Avoid_: Idle, inactive, dormant

**Alarm**:
The turn from which hunters start to arrive behind the mech.
_Avoid_: Timer, turn limit

**Ground**:
What a tile is made of: grass, road, mud or water.
_Avoid_: Terrain, surface

**Ledge**:
The step between low and high ground.
_Avoid_: Cliff, wall, elevation

**Scrub**:
A small obstacle that tracks crush, legs step over and wheels can't pass.
_Avoid_: Bush, debris

**Dial**:
A stat of a part that can be turned up or down, paid for by turning another the other way.
_Avoid_: Slider, tuning, setting

**Mod**:
Something fitted into a part's slot that changes how it behaves.
_Avoid_: Upgrade, attachment, perk

**Scrap**:
The currency collected on maps and spent in workshops.
_Avoid_: Gold, money, resources

**Workshop**:
The stop between two maps of a run, where the mech is repaired and rebuilt.
_Avoid_: Shop, garage, camp

**Garage**:
Home, between runs, where parts are unlocked and permanent upgrades are built.
_Avoid_: Workshop, base, hub

**Salvage**:
What can be taken after a map: a part, a mod or some scrap.
_Avoid_: Loot, reward, drops

**Cache**:
A box on a map with scrap in it, opened by passing over it.
_Avoid_: Chest, crate, pickup

**Point**:
What a step on a dial costs or pays. Each part has its own.
_Avoid_: Skill point, budget

**Hone**:
To buy a part one more point in a workshop, for the rest of the run.
_Avoid_: Upgrade, level up

**Stash**:
The spare parts and loose mods carried on a run.
_Avoid_: Inventory, bag, storage

**Core**:
The currency earned by finishing maps, and spent in the garage.
_Avoid_: Gem, token, experience

**Blueprint**:
A saved mech, with its parts, dials and mods.
_Avoid_: Loadout, preset, build

## Relationships

- A **Run** is one **Chapter**, which is a series of **Maps** with a **Workshop** between each two
- A **Map** has exactly one **Mission**
- A **Mech** has exactly one **Chassis**, one **Body**, and up to two **Weapons**
- A **Weapon** reaches the way the **Mech** faces, and to its own side
- A hit from the front strikes the **Body**, from a side that side's **Weapon**, and from behind the **Chassis**
- A hit that would strike a **Wrecked** part strikes the **Body** instead
- Damage beyond a part's **Armour** is lost, and never carries over to another part
- A **Threat** is aimed at tiles, not at the **Mech**, and strikes whatever is there when it lands, including other **Enemies**
- One **Enemy**, the Gun Hound, is the exception: its **Threat** follows the **Mech** for as long as it can see it
- An **Enemy** attacks first and moves second, so a new **Threat** is always seen before it lands
- A side with no working **Weapon** can always **Ram**, so no battle is ever past winning
- Going past the **Heat** limit damages the **Weapon** that was fired
- Weight beyond what the **Chassis** carries costs **Speed**
- Height matters: a shot can't pass a **Ledge** from below, and passes over trees and scrub from above
- **Salvage** comes after each **Map** but the last, and then the **Workshop**
- Damage stays on a **Part** until it's repaired in a **Workshop**
- **Scrap** and **Honed** points last for one **Run**. **Cores** are kept however a **Run** ends. Unlocks and what's built in the **Garage** last for good

## Example dialogue

> **Dev:** "If the left **Weapon** is **Wrecked** and something hits that side, is the hit wasted?"
> **Designer:** "No, it strikes the **Body**. A **Wrecked** part is a hole in your cover, not a shield."

## Flagged ambiguities

- "garage" could mean home or the stop between maps. Resolved: the **Garage** is home, and a **Workshop** is on the road.
- "arm" could mean the weapon or where it is. Resolved: the part is a **Weapon**, on the left or the right.
- "level" could mean a map, height, or a part's quality. Resolved: a **Map**, and high or low ground. Parts have no levels.
