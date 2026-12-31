# Making models

Every model is a short Python function that puts shapes together, in `models/shapes_*.py`. Blender builds it, and the game loads what comes out. `models/kit.py` has the shapes, with a note on each. Read it first, and then `models/shapes_first_mech.py`, which is the mech everybody starts with and the standard for everything else.

```bash
python3 models/build.py --look foe_mite     # builds it, and saves models/looks/foe_mite.png to look at
python3 models/build.py 'arm_*'             # builds some of them
python3 models/build.py                     # builds everything, in about five minutes
python3 models/build.py --check             # finds shapes that are inside out, which pictures from Blender don't show
```

A look shows the model from the front, the back, the side and the far side. If the archived pixel-art game is in a folder called `MechGame` beside this one, its picture comes first. If it's somewhere else, put its path in `FIRST_GAME`.

## The look

Chunky, home-made and worn: big simple shapes first, then a few details that say what it is. Think of a die-cast toy that's been left in the garden.

- **It has to read from far away.** On the field a machine is about 150 pixels tall. Make what matters a bit too big: eyes, muzzles, wheels, teeth.
- **Break up big faces** with a second plate, a panel, rivets, vents or a stripe. A bare box looks unfinished.
- **Yours are `paint`, theirs are `rust`.** Use `paint` and `paint_dark` on anything the player drives, because the coats change those two and nothing else. Enemies use `rust` and `rust_dark`, with a `glow_red` eye.
- **Shading and chipped edges are added for you.** Don't model scratches.
- **3,000 to 9,000 triangles** for a chassis, a body or an enemy, up to 4,000 for a weapon, and up to 2,500 for anything smaller.
- **Nothing floats.** Shapes push into each other wherever they join.
- **Shade is worked out at the corners of each face.** A large face beside something that sticks out can go dark all over. Cut it into a few pieces, as `sheet` does in `shapes_signs.py`.
- **Leaves, petals and moss can be single faces.** Use `leaf`, `leaf_light`, `leaf_autumn` or `moss`, which are lit the same from both sides.
- **Framed vents and gears cost the most,** at several hundred triangles each. `grille` and `studs` in `shapes_arms.py` are cheaper.

## Measurements

One unit is one tile. X is forwards, Y is to the machine's left, Z is up.

| Kind | Where 0 is | Size | Joints it must have |
|---|---|---|---|
| `chassis_` | The ground, in the middle | Up to 0.95 long and 0.9 wide. The top is 0.36 to 0.64 up | `top`, in the middle of its turntable, on whatever part carries the body |
| `body_` | The middle of its underside | About 0.6 long, 0.4 to 0.48 wide and 0.35 to 0.5 tall | `shoulder_left` and `shoulder_right`, on its sides at about z 0.19. `roof` if it takes a gun there |
| `arm_` | The shoulder joint | See below | `bolt`, `feed` if it takes one, and `socket` or `muzzle` |
| `barrel_` | Its back end | Runs along X, straight out from the socket | `muzzle`, at its front end |
| `feed_` | Where it clips on | Hangs down from 0, up to 0.22 | |
| `foe_` | The ground, in the middle | Up to 0.95 long and wide, unless it's tiny. A boss is 1.2 to 1.5, and up to 1.4 tall | `muzzle`, if it shoots |
| `prop_` | The ground, in the middle | Up to 1 tile | |
| `piece_`, `sign_` | The middle | About 1 across, whichever way is longest | |

**An arm** is made as the right-hand one, and the game mirrors it for the left. It has two parts. `shoulder` is an amber box from the joint outwards: x -0.14 to 0.14, y 0 to -0.28, z -0.09 to 0.19. `gun` hangs under it, about y -0.155, z -0.15, and points along X. On a roof the game hides `shoulder` and stands the gun on its `bolt`, so the gun has to look finished without it. `bolt` is in the middle of the gun's underside. `socket` is at the front of the gun, on its axis. All three are `on=` the gun.

**Barrels** have the radius of what they go into: about 0.035 for a light one, 0.05 for a medium one and 0.075 for a heavy one. A standard barrel is 0.29 long.

**A `piece_` is a component by itself,** for the bins, for shops and for lying on the ground where an enemy dropped it. It's seen from the front, a little above, usually at 64 pixels. So it's one bold object, turned to show its best side: something long runs from the back left to the front right, along X, or better, tilted up a little. No thin wires.

## Things that move

Each thing that moves by itself is a `part`, with its pivot at `at`.

| Say | And it |
|---|---|
| `part.rolls(r)` | Turns like a wheel as the machine goes along |
| `part.track(...)` | Is a whole caterpillar track that runs |
| `stride(hip, knee, foot, phase)` | Walks. Legs that take turns are 0.5 apart |
| `part.swings(axis, by, phase, how)` | Swings with each step, for anything else on a walker |
| `part.bobs(by)` | Sinks as the legs go apart, and rises again |
| `part.spins(axis, per_second)` | Turns all the time |
| `part.sways(axis, by, seconds)` | Rocks gently all the time |

A leg of about 0.5 swings 20 to 28 degrees. Everything that isn't a leg should be on a part that `bobs`, so that the legs carry it.

## Putting it in the game

```bash
python3 models/build.py foe_mite                                                                 # 1. makes game/models/foe/mite.glb
./prepare.sh                                                                                     # 2. Godot reads it in
WLR_BACKENDS=headless cage -- <godot> --path game --script res://art/make_icons.gd -- drum       # 3. only for a component or a sign: takes its picture
./check.sh                                                                                       # 4. `fit-parts` says what's missing or doesn't meet
```

The name is what ties a model to the game, so there's nothing to register:

| Name | For |
|---|---|
| `foe_<id>` | An enemy or an ally, by the name of its script |
| `chassis_<look>`, `body_<look>` | A frame, by the `look` in its script, or its id if it has none |
| `arm_<id>` | A type of weapon |
| `barrel_<id>` | A barrel, nozzle, lens or head. `barrel_chainsaw_<id>` is what it looks like on a chainsaw only |
| `feed_<id>` | A feed |
| `piece_<id>` | Any other component |
| `sign_<name>` | A picture for the screens, such as `scrap` |
| `prop_tree_`, `prop_scrub_`, `prop_rock_` and the small things that lie about | Scenery. Add a new one to a biome, in `game/app/battle/land/biome.gd` |
| `prop_map_` | What stands on the world map. Add a new one to `SIGHTS` in `game/app/map/country.gd` |
| `prop_buried_` | Buried in the sides of the map, and seen from +X. 0 is its middle, and it's at most 3 tiles high. Each map gets one of them. Add a new one to `BURIED` in `game/app/battle/land/cut.gd` |
| `prop_sunk_` | Pipes and rocks that stick out of the sides, seen from +X. x = 0 is where the earth is, so whatever is behind that can't be seen. Add a new one to `PIPES` or `ROCKS` in the same file |
| `prop_far_` | From when the country went on past the map. Nothing uses them now |

A part or an enemy without a model is shown as a plain box.

To see machines side by side in the game's own light, use `game/tests/parade.gd`. The command is at the top of the file. With `walk` it shows each one at five points in a stride, which is where loose legs show up.

## Colours

A model never has a colour of its own, only the name of one in `models/palette.json`. `python3 models/build.py` copies that file into the game, which has a shader that adds chips, dirt and shade. Each colour says how much metal, roughness, wear and grime it has, what shows where it's chipped, and whether it glows.

A coat of paint is one line in `ALL` in `game/app/machines/coats.gd`. It changes `paint` and `paint_dark`.

## The ground

The land isn't a model. `game/app/battle/land/land.gd` builds it from the map's tiles, and `ground.gdshader` colours it. The patterns for grass, road, mud, rock and water in `game/land` come from sums in `models/textures.py`:

```bash
python3 models/build.py --textures
```

`models/country.py` makes the lie and the colours of the world map in the same way, and the same command runs it.

## A biome

Each biome is one entry in `ALL` in `game/app/battle/land/biome.gd`, and there's no other code for it. Leave anything out, and it's as it is in the meadow.

| Fact | What it is |
|---|---|
| `ground`, `things` | What grass, road, mud and water are called there, and scrub, trees and walls |
| `trees`, `scrub`, `walls` | The models that stand on tiles that block the way, tiles that some machines can crush, and tiles of rock |
| `trifles`, `shore`, `afloat`, `tufts`, `blades` | The small things that lie about, grow by the water, float on it, and cover the ground. They change nothing |
| `land`, `cut`, `water` | The colours and patterns of the ground, the sides of the slab, and the water. `glow` makes water into lava |
| `reach` | The colour of the tiles the mech can get to, where the usual one wouldn't show |
| `sky` | The colour, strength and direction of the sun, the shade and the background. In dark country `lamp` adds a light that falls on machines only, so that they stand out from the ground |
| `air` | What's in the air, out of `KINDS` in `weather.gd` |

To see it, take pictures of an area that uses it:

```bash
WLR_BACKENDS=headless cage -- <godot> --path game --script res://tests/shoot.gd -- /tmp/pictures area=whiteout
```

Check three things: that you can tell at a glance what can be walked on, that enemies stand out from the ground, and that the marks on the tiles still show.

## Shots, smoke and fire

These are made in code, in `game/app/battle/show`. `effects.gd` has whatever lasts a moment, `puffs.gd` everything made of particles, and `litter.gd` what stays on a tile.
