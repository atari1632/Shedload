# Writing content

How to add or change parts, mods, enemies, missions and chapters. Each is a Luau script in `game/content`, and none of it needs Rust. The words are in [CONTEXT.md](../CONTEXT.md), and every field, with its type, is in [rules.luau](../game/content/rules.luau).

## The rules every file follows

- The file's name is the thing's name in lower case, with `_` for spaces: "Husk Walker" is in `husk_walker.luau`.
- The first lines are always `--!strict` and `local rules = require("../rules")`. Nothing else can be loaded.
- Files name each other by display name, such as `"Husk Walker"`.
- Numbers are whole and never negative.
- A field that isn't in `rules.luau` is an error, and so is a missing one that isn't marked with `?`.
- Scripts are read once, when the game starts. Restart to see a change.

| Folder | Returns |
|---|---|
| `chassis/` | `rules.chassis({ ... })` |
| `bodies/` | `rules.body({ ... })` |
| `weapons/` | `rules.weapon({ ... })` |
| `mods/` | `rules.mod({ ... })` |
| `enemies/` | `rules.enemy({ ... })`, or `rules.rival({ ... })` for one that's a mech |
| `missions/` | `rules.mission({ ... })` |
| `chapters/` | `rules.chapter({ ... })` |

## A weapon

```lua
--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Laser",
	text = "Burns through everything in a line. Very hot.",
	shape = "beam",
	damage = 4,
	reach = 7,
	reload = 0,
	heat = 5,
	weight = 2,
	armour = 4,
	dials = {
		firepower = { step = 1, price = 3 },
		reload = { step = 1, price = 4 },
		range = { step = 1, price = 1 },
		heat = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 1,
	price = 20,
})
```

- **`dials`** lists the ones it has. `step` is how much one step changes the stat, and `price` is what a step costs in points, or pays when it's turned down. `up` and `down` limit how far it goes, and are 3 if they're left out.
- **`slots`** is how many mods it can hold.
- **`price`** is what it costs in a workshop, in scrap.
- **`unlock`** is what it costs in the garage, in cores. Without it, you have the part from the start.

Chassis and bodies have the same four.

The shapes are listed at the top of `rules.luau`. A new shape needs Rust: add it to `Shape` in `rules/src/parts.rs` and to `trace` in `rules/src/shots.rs`.

`text` says what makes it different, not its numbers. The game writes those itself.

## A mod

A mod says what it `fits` (`"weapon"`, `"body"` or `"chassis"`), and what it changes. It can also be limited to some `shapes` of weapon or `drives` of chassis. Give it something that dials can't do.

## A mission and a chapter

- A mission's `groups` are placed in order along the strip. `alarm` is the turn that `hunters` start to arrive.
- `tough` is extra armour for every enemy, `caches` is how many to hide, `picks` is how many things can be taken from the salvage, and `pay` is scrap for finishing.
- A chapter lists its `maps`, which are missions, and the `cores` each is worth.

## Check it

```bash
./check.sh
```

Then see how it does. A part that wins far more or less often than its neighbours needs another look:

```bash
cargo run --release --example battles -- 600     # single battles with random mechs
cargo run --release --example builds -- 6000     # every dial and mod: what it adds. ! marks a bad price
cargo run --release --example runs -- 400        # whole runs, by the ordinary player
```

Changing a script makes any unfinished run unloadable. The garage isn't affected.

Anything without a model of its own is drawn as a plain box. Models are in `game/app/battle/models.gd`. To paint it as well, see [adding-art.md](adding-art.md).
