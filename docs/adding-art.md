# Adding art

Pictures are painted with [PixelLab](https://www.pixellab.ai), kept as they came in `art/source`, and turned into the game's own files by a script. The game works without any of them: whatever has no picture is drawn as a plain box.

## A frame, a weapon or an enemy

1. **Paint the front.** It faces the lower right, from above, at a 2:1 angle. Frames and weapons are 48 pixels square, and wide chassis and enemies 64. Give PixelLab a finished picture from the same set for the style, and one for the pose. `game/tests/references.gd` saves block models to use as the pose. Leave a gun's barrel off: see below.
2. **Turn it for the back.** PixelLab's `rotate_image` gives all eight directions for 1 generation. The one facing the upper right is the back. If the front came out facing the lower left, mirror it first. It keeps the size right, which painting a back by itself doesn't. Weapons come out at a slightly wrong angle, so take the one from the side and tilt it to exactly 2:1.
   Bosses are 96 pixels square, and fill more than their tile.
3. **Animate the walk,** if it moves, from each of the two. For wheels and tracks, give the first frame as the last frame too, or the whole vehicle swivels.
4. **Save them** in `art/source/machines`, as `<kind>_<name>_front_00.png` and `<kind>_<name>_back_00.png`. The kind is `chassis`, `body`, `arm` or `foe`, and the name is the component's `look`, or its id if it hasn't one. Frame `00` stands still, and `_01` onwards are the walk.
5. **Say where it joins on,** in `art/source/joints.json`, in the picture's own pixels, for the front and the back:

| Kind | Joints |
|---|---|
| `chassis` | `foot`, the middle of its tile, and `top`, where the body sits |
| `body` | `base`, where it sits, and its shoulders, `near` you and `far` from you. `roof` as well, if it takes a gun there |
| `arm` | `at`, where it meets the shoulder, and `feed`, where its feed clips on. `socket`, where a barrel or head goes in, or `housing`, for one that's drawn in `shapes.py`. `muzzle`, if nothing goes in |
| `foe` | `foot`, and `muzzle` if it shoots. Something without a walk can have `"moves": "rumble"`, for wheels and tracks, or `"bob"`, for whatever floats or hops, and `pack.py` moves the still picture |

6. **Pack and check:**

```bash
python3 art/pack.py && ./check.sh
```

The script needs Pillow. The `fit-parts` check tries every two parts that can touch, in all four directions, and says where a gap would show. It also fails if a frame or an enemy has no picture. Then look at it yourself: `game/tests/parade.gd` saves a picture of any body with any chassis and weapons, or of every enemy. The command is at the top of the file.

`pack.py` makes the rest, so don't paint these:

- **The enemy's version** of every part, in rust red.
- **The roof version** of every light weapon, without its shoulder.
- **Weapons that differ only in colour,** from a list called `RECOLOURED`.

A part's front is also its picture on cards and buttons.

## Barrels, nozzles, lenses and heads

These aren't painted. `art/shapes.py` describes each as a few solid shapes, and `art/lathe.py` draws them at exactly the angle of the ground, from the front and the back, so nothing can look bent. Add one under its component's id and pack.

## A component or an upgrade

Save a 32 pixel icon as `art/source/icons/<its id>.png` and pack. Upgrades use their id from `rules/src/garage.rs`. One PixelLab request for 32 pixel objects gives up to 64 icons for 10 generations, each with its own description.

## A coat of paint

Add a line to `ALL` in `game/app/battle/coats.gd`. The game changes the yellow in the mech's own pictures, so there's nothing to paint.

## Effects

These are in `art/source/effects`, one picture a frame. Bursts, splashes and smoke are animated by PixelLab. Flashes, sparks and laser hits are one picture each, which `art/pack.py` makes fly outwards.

## Ground and scenery

Every biome has the same things: four kinds of ground, a second kind of grass for variety, and trees, scrub and rocks.

1. **Paint 16 tiles** with PixelLab's `create_tiles_pro`, isometric and 64 pixels wide, and save them as `art/source/ground/<biome>/flat_00.png` to `flat_15.png`. Then 16 things to stand on them, as `art/source/props/<biome>/prop_00.png` to `prop_15.png`.
2. **Add it to `BIOMES`** in `art/pack.py`: which tiles are grass, lush, road, mud and water, and the colour each is pulled towards. `STANDING` says which of the 16 things are trees, scrub and rocks.
3. **Name everything in it** in `ALL` in `game/app/battle/biome.gd`. `air` is what drifts across the screen, from `weather.gd`. On pale ground, give it a darker `reach`, or nobody can see where the mech can go.
4. **Name it** as the `biome` of an area.

`pack.py` also cuts the ragged edges between two kinds of ground, so those don't need painting. Look out for tiles with a pale border: on a battlefield they look as if they've been marked.

A biome that isn't painted looks like Overgrown War.

## The menu and the world map

The title picture is `art/source/title.png`. The map is `art/source/map/world.png`, and the van, the flags, the signpost and the barrier are beside it.

## What it costs

A part takes 10 generations for its front, where you pick one of 25, and 1 for its back. A walk is 1 or 2 for each view. Painting all 49 frames, weapons and enemies that came with the components took 204 in all, including everything that wasn't used.
