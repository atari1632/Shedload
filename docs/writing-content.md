# Writing content

How to add or change chassis, bodies, weapons, enemies and missions. Each is a Luau script in `game/content`, and none of it needs Rust. The words are in [CONTEXT.md](../CONTEXT.md), and every field, with its type, is in [rules.luau](../game/content/rules.luau).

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
| `enemies/` | `rules.enemy({ ... })`, or `rules.rival({ ... })` for one that's a mech |
| `missions/` | `rules.mission({ ... })` |

## A weapon

```lua
--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Laser",
	text = "Burns through everything in a line. Very hot.",
	shape = "beam",
	damage = 3,
	reach = 7,
	reload = 0,
	heat = 5,
	weight = 2,
	armour = 4,
})
```

The shapes are listed at the top of `rules.luau`. A new shape needs Rust: add it to `Shape` in `rules/src/parts.rs` and to `trace` in `rules/src/shots.rs`.

`text` says what makes it different, not its numbers. The game writes those itself.

## Check it

```bash
./check.sh
```

Then see how it does. A part that wins far more or less often than its neighbours needs another look:

```bash
cargo run --release --example battles -- 600
```

Anything without a model of its own is drawn as a plain box. Models are in `game/app/battle/models.gd`.
