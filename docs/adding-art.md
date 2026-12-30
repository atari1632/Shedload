# Adding art

Pictures are painted with [PixelLab](https://www.pixellab.ai), kept as they came in `art/source`, and turned into the game's own files by a script. The game works without any of them.

## A part or an enemy

1. **Paint the front.** It faces the lower right, from above, at a 2:1 angle. Parts are 48 pixels square, tracks and enemies 64. Give PixelLab a finished picture from the same set for the style, and one for the pose. `game/tests/references.gd` saves block models to use as the pose.
2. **Turn it for the back.** PixelLab's `rotate_image` gives all eight directions for 1 generation. The one facing the upper right is the back. It keeps the size right, which painting a back by itself doesn't.
3. **Save both** in `art/source/machines`, as `<kind>_<name>_front_00.png` and `<kind>_<name>_back_00.png`. The kind is `chassis`, `body`, `arm` or `foe`, and the name is the script's. Walking frames are `_01` onwards.
4. **Say where it joins on,** in `art/source/joints.json`, in the picture's own pixels:

| Kind | Joints |
|---|---|
| `chassis` | `foot`, the middle of its tile, and `top`, where the body sits |
| `body` | `base`, where it sits, and its shoulders, `near` you and `far` from you |
| `arm` | `at`, where it meets the shoulder, and `muzzle` |
| `foe` | `foot`, and `muzzle` if it shoots |

5. **Pack and check:**

```bash
python3 art/pack.py && ./check.sh
```

The script needs Pillow. The `fit-parts` check puts the new part on every other one, in all four directions, and says where a gap would show.

## Ground and scenery

`art/pack.py` lists which tiles, trees and rocks it uses, and the colour each kind of ground is pulled towards. It also cuts the ragged edges between two kinds of ground, so those don't need painting.

## What it costs

A part takes 10 generations for its front, where you pick one of 25, and 1 for its back. A walk is 1 or 2 for each view. The art test took 274 in all, including everything that wasn't used.
