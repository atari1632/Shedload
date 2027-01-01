# Writing content

How to add or change components, enemies, missions and areas. They're Luau scripts in `game/content`, and none of it needs Rust. The words are in [CONTEXT.md](../CONTEXT.md), and every field, with its type and what it does, is in [rules.luau](../game/content/rules.luau).

## The rules every file follows

- The first lines are always `--!strict` and `local rules = require("../rules")`. Nothing else can be loaded.
- Files name things by display name, such as `"Husk Walker"`. A thing's id is its name in lower case, with `_` for spaces and hyphens: `husk_walker`.
- Numbers are whole. Only a component's can be negative.
- A field that isn't in `rules.luau` is an error, and so is a missing one that isn't marked with `?`.
- Scripts are read once, when the game starts. Restart to see a change.

| Folder | Returns | One file for |
|---|---|---|
| `components/` | `rules.components({ place = ..., list = { ... } })` | A family of them, such as `barrels_light` |
| `enemies/` | `rules.enemy`, `rules.helper` or `rules.rival`, or `rules.target` for something on the test range | Each. The file has its id |
| `allies/` | `rules.ally` or `rules.bait` | Each |
| `garage/` | `rules.start` | What a new garage has in its bins |
| `missions/` | `rules.mission` | Each |
| `areas/` | `rules.area` | Each |

## A component

```lua
{ name = "Mine Dropper", text = "Leaves a mine on the next tile.", price = 13, does = "mine", damage = 60, reach = 1, reload = 1, weight = 3 },
```

- **Each number is added** to those of everything else on the same part. An autocannon has a `reach` of 7, so a barrel with `reach = 2` makes it 9.
- **`sizes`** and **`fits`** say what it goes on. `fits` names tags, which the main components list in `tags`. Leave either out, and it goes on anything.
- **`plain`** means it never runs out. Every place that must be filled needs a plain component in every size, or some weapon couldn't be built. Of the main ones, only four weapons, a chassis and a body are plain, because that's all a new game starts with.
- **`rare`** means it's never for sale.
- **`price`** is what it costs in a workshop. It sells for half, and the lathe's price goes by it as well.
- **`word`** is what it adds to a weapon's name, such as "Twin" or "Belt-Fed".
- **`text`** says what makes it different, and the game writes the numbers itself. If you do put a number in it, change it when the number changes. Nothing checks that.

**It must give something up.** `./check.sh` fails if a component is as good as another for the same place in every way, and better in one. Heavier, hotter, slower or weaker will do. It also fails if a component changes nothing.

A main component, a type or a frame, also lists the places it `takes`. The shapes a type can have are at the top of `rules.luau`. A new one needs Rust: add it to `Shape` in `rules/src/parts.rs`, and to `trace` in `rules/src/shots.rs`.

A gadget says what it `does`. The tricks are listed in `rules.luau`, and a new one goes in `rules/src/tricks.rs`.

## An enemy

- **`class`** is what missions ask for: `light`, `gun`, `heavy`, `fixed` or `helper`. Leave it out, and it only turns up where it's named.
- **`tier`** is the first mission tier it can turn up in.
- **`resist`** is what makes your choice of weapon matter. Below 0, it takes more.
- **`drops`** limits what it may carry to some places, so that an Arc Pylon has something electrical on it.
- **`second`** is another attack, written the same way as the first. It uses the two by turns, or whichever can reach. It's meant for bosses.
- **`hatches`** names an enemy that it lets out every other turn, up to three.
- **What it does besides shooting** is what makes a player change plans, so give it that before you give it more armour:

| Say | And it |
|---|---|
| `bubble = 3` | Has a bubble that takes one whole shot, and grows back three turns later |
| `dodges = true` | Hops aside from the first straight shot each turn, if there's room |
| `mirror = true` | Sends a straight shot at its front back to whoever fired it |
| `covers = 2` | Keeps its friends within two tiles from being hurt by anything fired. It can't cover itself, or anybody else who covers |
| `padded = 10` | Never loses more than 10 to one round |
| `splits = "Slimelet"`, `into = 2` | Leaves two of those when it's beaten |
| `grows = "Bog Toad"`, `grown = 3` | Turns into that after three turns awake |
| `web = 2` | Leaves webs for two turns where its shot lands. The mech stops in one, and getting out takes all its moves |
| `tether = 3` | Ties the mech to it with three tiles of line, until one of them breaks it. For `next` and `line` |
| `sees = true` | Shoots as far as ever in the dark and in a storm |

- Each of these needs an answer that anybody could build: a second weapon, a lob, a flame, a shove, or going round. Put the answer in its `text`.
- To find it a home, add its name to the `enemies` of an area. One that's in no area only turns up where a mission names it.
- A **helper** has no attack. A **rival** is a mech, made from the names of its components, or at random without any.

## A mission and an area

- A mission's `groups` are met in order along the strip. Name an enemy, or ask for `"any light"` and so on. `alarm` is the turn that `hunters` start to arrive.
- `tough` is extra armour for every enemy, `caches` is how many to hide, `picks` is how many things can be taken from the salvage, and `pay` is scrap for finishing.
- An area lists its `maps`, which are missions, and the `cores` each is worth.
- Its `enemies` are who lives there. `"any light"` in one of its missions is one of these, so it needs some of every sort its missions ask for.
- `from` names the areas it's reached from. Clearing any one of them opens it. `needs` is how many must be cleared as well, whichever they are.
- `at` is where it is on the world map, in the pixels of `game/land/country.png`. Add the bends in the roads to it to `WAYS` in `game/app/map/country.gd`, then run `python3 models/build.py --textures`, which levels the ground under them. What stands there is in `SIGHTS` and `WOODS` in the same file.
- `land` is how its maps are laid out: how much water, mud, high ground and cover. `sight` is how near the mech can come before it's noticed, and `cooling` is added to the mech's own. Leave any of them out for the usual.
- `twist` is what it does that no other area does. The numbers are in the script, and the rest is in `rules/src/twist.rs`:

| `kind` | What happens | What helps |
|---|---|---|
| `tide` | Every so many turns, whoever is on low ground and can't float takes damage to the chassis and the body | Hover, ledges |
| `storm` | Shots fall short, and the wind blows everybody back | Something solid to stand behind, short range, an anchor |
| `rain` | Acid on every part | Trees |
| `gap` | The road has fallen in at two places. There's a way round each, one tile wide | Jump Jets, or enough moves for the run-up |
| `ice` | Every move ends with a slide of one tile, any way at all | Grip, spikes, hover, Jump Jets, shooting before moving |
| `eruption` | Rocks come down around the mech, and one on it, then burn | Moving every other turn |
| `wires` | Lines across the map that hurt whoever is under them, and leave them stuck | Counting |
| `dark` | Nothing shoots far | Radar, short range |
| `learns` | The rest take less from whatever kind of damage beat the last one | Two kinds of damage |

- `biome` is what it looks like. The rules only know grass, road, mud and water, and `game/app/battle/land/biome.gd` says what each is called there. To make a new one, see [making-models.md](making-models.md#a-biome).

An area is a good place for one joke, in its text or on its last map. Two is too many.

## Check it

```bash
./check.sh
```

Then see how it does. Whatever wins far more or less often than its neighbours needs another look:

```bash
cargo run --release --example runs -- 400             # whole runs, by the ordinary player. Aim for 50 to 70%
cargo run --release --example runs -- 400 area=low_tide    # the same, in another area, from an empty garage
cargo run --release --example campaign -- 100         # whole games, which is how to judge every area but the first
cargo run --release --example strong -- 12            # seven good mechs in every area. None should win nearly always everywhere
cargo run --release --example battles -- 2000 plain   # each type and frame, with only plain components on it
cargo run --release --example builds -- 4000          # what each component adds. + and - mark the odd ones
```

`campaign` keeps one mech from start to finish and never changes it for an area, so it does worse than a person would from the second area on. About 20 to 60% of its runs should be won there. `strong` says which sort of mech each area suits.

`builds` is good at judging gadgets, engines and plating. It's poor at judging weapon types, because what's fitted to them depends on the type, and it can't tell the two apart. Use `battles` with `plain` for those. And check that the automatic player knows how to use what you've added. The Mine Layer looked hopeless until it did: see `choices` in `rules/src/planner.rs`.

Changing a script makes any unfinished run unloadable. The garage is put right when it's loaded, without anything that's gone or renamed.

A part or an enemy without a model is shown as a plain box, so you can play it straight away. To make it one, see [making-models.md](making-models.md).
