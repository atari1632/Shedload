#!/usr/bin/env python3
"""Turns the pictures in art/source, which came from PixelLab, into the game's own files.

    python3 art/pack.py

It needs Pillow. The game doesn't need this, only whoever adds a picture.

Machines: one picture a frame, named <what>_<front or back>_<frame>.png. Frame 00 stands
still and the rest are its walk. They become one strip each. art/source/joints.json says
where the parts meet, in each picture's own pixels.

Weapons: a gun is painted without its barrel. The barrels, nozzles, lenses and heads are
solid shapes in shapes.py, and lathe.py draws them at exactly the angle of the ground.

Ground: the tiles are pulled towards one set of colours, and the ragged edges where one
kind of ground meets another are cut from them here.
"""
import colorsys
import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from lathe import JOINT, drawn, spot
from shapes import BARRELS, HOUSINGS, MUZZLES, furthest

HERE = Path(__file__).parent
FROM, TO = HERE / "source", HERE.parent / "game" / "art"

# Every kind of country has the same five kinds of ground, and three kinds of thing that
# stand on it. Of its painted tiles, these are the ones used for each, more than once if
# there should be more of them, and the colour they're pulled towards.
BIOMES = {
    "grass": {
        "grass": ([0, 0, 0, 1, 1, 3, 2], (108, 125, 70)),
        "lush": ([4, 4, 5], (127, 148, 74)),
        "road": ([6, 7, 8, 9], (121, 116, 104)),
        "mud": ([10, 11, 12], (84, 67, 49)),
        "water": ([13, 14, 13], (54, 93, 99)),
        "earth": (112, 84, 58),
    },
    "dunes": {
        "grass": ([0, 0, 3, 3, 1, 2], (194, 156, 94)),
        "lush": ([4, 5, 5], (217, 184, 122)),
        "road": ([6, 7, 9], (142, 122, 92)),
        "mud": ([10, 11, 12], (118, 80, 47)),
        "water": ([13, 13, 15], (38, 37, 45)),
        "earth": (168, 118, 70),
    },
    "coast": {
        "grass": ([0, 0, 3, 3, 1], (190, 174, 142)),
        "lush": ([4, 4, 5], (148, 168, 142)),
        "road": ([6, 6, 7], (124, 114, 98)),
        "mud": ([10, 11, 12], (98, 92, 80)),
        "water": ([13, 15, 13], (66, 142, 150)),
        "earth": (144, 124, 98),
    },
    "snow": {
        "grass": ([0, 3, 1, 2, 0, 3], (190, 206, 219)),
        "lush": ([4, 5, 4], (219, 233, 241)),
        "road": ([7, 9, 7], (88, 103, 116)),
        "mud": ([10, 11, 10], (118, 141, 163)),
        "water": ([15, 15, 14], (30, 51, 82)),
        "earth": (112, 128, 148),
    },
    "city": {
        "grass": ([0, 1, 3, 2, 3, 0], (112, 114, 103)),
        "lush": ([4, 5, 5], (152, 143, 120)),
        "road": ([6, 6, 6, 8, 9], (66, 66, 71)),
        "mud": ([10, 12, 10], (126, 88, 68)),
        "water": ([13, 14, 13], (40, 74, 60)),
        "earth": (106, 99, 90),
    },
    "bog": {
        "grass": ([0, 3, 3, 2, 0, 1], (72, 84, 43)),
        "lush": ([4, 5, 4], (102, 88, 74)),
        "road": ([6, 6, 7], (108, 98, 68)),
        "mud": ([10, 11, 12], (62, 42, 68)),
        "water": ([13, 14, 13], (146, 184, 42)),
        "earth": (78, 64, 48),
    },
    "moor": {
        "grass": ([0, 3, 0, 1, 2], (92, 80, 94)),
        "lush": ([4, 5, 5], (108, 88, 132)),
        "road": ([6, 9, 6, 7], (152, 142, 122)),
        "mud": ([10, 12, 10], (56, 41, 39)),
        "water": ([13, 15, 15], (48, 60, 86)),
        "earth": (86, 72, 80),
    },
    "mine": {
        "grass": ([0, 3, 0, 2, 1], (60, 74, 97)),
        "lush": ([5, 5, 4], (88, 116, 138)),
        "road": ([7, 7, 9, 8], (88, 78, 68)),
        "mud": ([10, 12, 10], (74, 58, 50)),
        "water": ([13, 13, 14], (14, 34, 44)),
        "earth": (58, 64, 84),
    },
    "ash": {
        "grass": ([0, 3, 3, 1, 0, 2], (68, 67, 73)),
        "lush": ([5, 4, 5], (134, 123, 108)),
        "road": ([6, 7, 9, 6], (99, 94, 85)),
        "mud": ([10, 11, 12], (136, 72, 52)),
        "water": ([13, 15, 14], (232, 104, 32)),
        "earth": (66, 57, 56),
    },
    "works": {
        "grass": ([0, 1, 3, 2, 3], (98, 107, 112)),
        "lush": ([4, 5, 4], (150, 154, 152)),
        "road": ([6, 6, 9, 8], (64, 66, 72)),
        "mud": ([10, 11, 10], (100, 76, 62)),
        "water": ([14, 13, 14], (50, 74, 52)),
        "earth": (92, 96, 104),
    },
}
WALLS = [12, 1, 13, 2, 4]
DEEP_WALLS = [12, 13, 15]
# What stands on it. The first biome's pictures were made before the rest, in two sheets.
# In the others, all of these are painted on ground of their own.
TREES = [0, 1, 2, 12, 14, 5, 11, 13]
SCRUB = [0, 2, 3, 5, 1]
ROCKS = [6, 7, 9, 14, 15]
STANDING = {"tree": range(6), "scrub": range(6, 10), "rock": range(10, 16)}
# The same gun in another colour: its picture, and what green turns into.
RECOLOURED = {"arm_fire": ("arm_acid", 0.06), "arm_foam": ("arm_acid", 0.54), "arm_napalm_lobber": ("arm_acid_lobber", 0.06)}
WIDE, TALL, MIDDLE = 64, 40, 24  # A tile's picture, and where its middle is.


def load(path):
    return Image.open(FROM / path).convert("RGBA")


def strip(frames, name):
    wide, tall = frames[0].size
    out = Image.new("RGBA", (wide * len(frames), tall))
    for i, frame in enumerate(frames):
        out.paste(frame, (i * wide, 0))
    path = TO / name
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def biggest_piece(image):
    """Drops stray pixels that aren't joined to the rest."""
    wide, tall = image.size
    px, seen, best = image.load(), set(), []
    for start in ((x, y) for y in range(tall) for x in range(wide)):
        if start in seen or not px[start][3]:
            continue
        seen.add(start)
        piece, queue = [], [start]
        while queue:
            x, y = queue.pop()
            piece.append((x, y))
            for near in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if near not in seen and 0 <= near[0] < wide and 0 <= near[1] < tall and px[near][3]:
                    seen.add(near)
                    queue.append(near)
        best = max(best, piece, key=len)
    out = Image.new("RGBA", image.size)
    for at in best:
        out.putpixel(at, px[at])
    return out


def rises(frames, top):
    """How far the plate that the body sits on moves in each frame, so that the body can follow."""
    x, y = top
    area = (x - 9, max(y - 5, 0), x + 10, y + 6)
    still = list(frames[0].crop(area).get_flattened_data())
    out = []
    for frame in frames:
        def off(by):
            moved = frame.crop((area[0] + by[0], area[1] + by[1], area[2] + by[0], area[3] + by[1])).get_flattened_data()
            return sum(abs(a - b) for p, q in zip(still, moved) for a, b in zip(p, q)), abs(by[0]) + abs(by[1])
        out.append(list(min(((i, j) for i in range(-4, 5) for j in range(-4, 5)), key=off)))
    return out


def only_belts(frames):
    """Tracks as they roll. The painter let the yellow guards and the deck shimmer too, so only
    what's dark in the still picture may change."""
    def dark(p):
        h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in p[:3]))
        return p[3] and v < 0.36 and not (s > 0.5 and v > 0.25)
    still = frames[0]
    out = [still]
    for frame in frames[1:]:
        rolled = still.copy()
        rolled.putdata([b if dark(a) and dark(b) else a for a, b in zip(still.get_flattened_data(), frame.get_flattened_data())])
        out.append(rolled)
    return out


def repainted(image):
    """The same part on an enemy mech: rust red where yours is yellow, and a red visor."""
    out = image.copy()
    colours = []
    for r, g, b, a in image.get_flattened_data():
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if a and 0.06 < h < 0.17 and s > 0.42:
            r, g, b = (round(c * 255) for c in colorsys.hsv_to_rgb(0.028 + (h - 0.1) * 0.25, min(s * 0.92, 1), v * 0.74))
        elif a and 0.45 < h < 0.56 and s > 0.3:
            r, g, b = (round(c * 255) for c in colorsys.hsv_to_rgb(0.0, 0.85, min(v * 1.25, 1)))
        colours.append((r, g, b, a))
    out.putdata(colours)
    return out


def recoloured(image, hue):
    """What's green in it, in another colour."""
    out = image.copy()
    colours = []
    for r, g, b, a in image.get_flattened_data():
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if a and 0.2 < h < 0.45 and s > 0.12:
            r, g, b = (round(c * 255) for c in colorsys.hsv_to_rgb(hue + (0.33 - h) * 0.12, s, v))
        colours.append((r, g, b, a))
    out.putdata(colours)
    return out


def bare(gun, view, at):
    """A gun without its yellow shoulder, for the roof, with `bolt` where it's bolted down."""
    def yellow(p):
        h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in p[:3]))
        return p[3] and 0.06 < h < 0.15 and s > 0.6 and v > 0.28
    wide, tall = gun.size
    out, px = gun.copy(), gun.load()
    # The shoulder is the yellow round where it joins. Its outline goes with it.
    shoulder, queue = set(), [tuple(at["at"])]
    while queue:
        x, y = queue.pop()
        if (x, y) in shoulder or not (0 <= x < wide and 0 <= y < tall) or not px[x, y][3]:
            continue
        if yellow(px[x, y]):
            shoulder.add((x, y))
            queue += [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    for x, y in shoulder:
        out.putpixel((x, y), (0, 0, 0, 0))
    for y in range(tall):
        for x in range(wide):
            near = [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if 0 <= x + i < wide and 0 <= y + j < tall]
            if px[x, y][3] and max(px[x, y][:3]) < 60 and any(n in shoulder for n in near):
                if not any(px[n][3] and n not in shoulder and max(px[n][:3]) >= 60 for n in near):
                    out.putpixel((x, y), (0, 0, 0, 0))
    out = biggest_piece(out)
    left, top, right, bottom = out.getbbox()
    x = left + round((right - left) * 0.42)
    painted = [y for y in range(tall) if out.getpixel((x, y))[3]]
    want = painted[-1] - (3 if view == "front" else 8)      # From behind it slopes up, so it sits lower.
    at["bolt"] = [x, min(painted, key=lambda y: abs(y - want))]
    return out


def housed(name, view, gun, at):
    """The gun with the tube that's part of it, underneath, and its socket at the tube's end."""
    shape = HOUSINGS[name]
    x, y = at["housing"]
    from_left, from_top = x - JOINT[view][0], y - JOINT[view][1]
    out = Image.new("RGBA", gun.size)
    out.paste(drawn(shape, view), (from_left, from_top))
    out.alpha_composite(gun)
    end = spot((max(part["end"][0] for part in shape), 0, 0), view)
    at["socket"] = at["muzzle"] = [end[0] + from_left, end[1] + from_top]
    return out


def barrel(name, view):
    shape = BARRELS[name]
    at = {"at": list(JOINT[view]), "muzzle": spot(MUZZLES.get(name) or (furthest(shape), 0, 0), view)}
    save_machine(f"barrel_{name}", view, [drawn(shape, view)], at)
    return at


def feeds(joints):
    for path in sorted((FROM / "feeds").glob("*.png")):
        for view in ("front", "back"):
            at = {"at": [7, 3]}
            save_machine(f"feed_{path.stem}", view, [load(path.relative_to(FROM))], at)
            joints.setdefault(f"feed_{path.stem}", {})[view] = at


def jolted(still, moves):
    """A walk for what has no legs: a vehicle shakes, and what floats goes up and down."""
    frames = [still]
    for up in {"rumble": (1, 0, 1, 1, 0, 1, 0, 0), "bob": (1, 2, 3, 3, 2, 1, 0, 0)}[moves]:
        frame = Image.new("RGBA", still.size)
        frame.paste(still, (0, -up))
        frames.append(frame)
    return frames


def save_machine(name, view, frames, at):
    strip(frames, f"machines/{name}_{view}.png")
    if not name.startswith("foe_"):
        strip([repainted(f) for f in frames], f"machines/{name}_{view}_enemy.png")
    left, top, right, bottom = frames[0].getbbox()
    at["wide"], at["frames"], at["box"] = frames[0].width, len(frames), [left, top, right - left, bottom - top]


def machine(name, view, at):
    like, hue = RECOLOURED.get(name, (name, None))
    frames = [biggest_piece(load(p.relative_to(FROM))) for p in sorted((FROM / "machines").glob(f"{like}_{view}_[0-9][0-9].png"))]
    if "moves" in at:
        frames = jolted(frames[0], at["moves"])
    if hue is not None:
        frames = [recoloured(f, hue) for f in frames]
    if name in HOUSINGS:
        frames = [housed(name, view, f, at) for f in frames]
    if name == "chassis_tracks":
        frames = only_belts(frames)
    if "top" in at and len(frames) > 1:
        at["rises"] = rises(frames, at["top"])
    if name.startswith("arm_"):
        roofed = bare(frames[0], view, at)
        strip([roofed], f"machines/{name}_{view}_roof.png")
        strip([repainted(roofed)], f"machines/{name}_{view}_roof_enemy.png")
    save_machine(name, view, frames, at)
    return at


def machines():
    joints = json.loads((FROM / "joints.json").read_text())
    for name, (like, hue) in RECOLOURED.items():
        joints[name] = json.loads(json.dumps(joints[like]))
    # Each picture is worked out by itself, so they're shared out between processors.
    with ProcessPoolExecutor(max_workers=8) as pool:
        made = {(name, view): pool.submit(machine, name, view, at) for name, views in joints.items() for view, at in views.items()}
        made.update({(f"barrel_{name}", view): pool.submit(barrel, name, view) for name in BARRELS for view in ("front", "back")})
        for (name, view), at in made.items():
            joints.setdefault(name, {})[view] = at.result()
    feeds(joints)
    (TO / "machines" / "joints.json").write_text(json.dumps(joints, indent="\t", sort_keys=True) + "\n")


def mean(image):
    shown = [p for p in image.get_flattened_data() if p[3]]
    return [sum(p[i] for p in shown) / len(shown) for i in range(3)]


def graded(image, target, contrast=0.8):
    """Moves a picture's average colour to the target, and calms it down."""
    now = mean(image)
    out = image.copy()
    out.putdata([
        tuple(max(0, min(255, round(target[i] + (p[i] - now[i]) * contrast))) for i in range(3)) + (p[3],) if p[3] else (0, 0, 0, 0)
        for p in image.get_flattened_data()
    ])
    return out


def place(x, y):
    """Where a pixel is on its tile: 0 to 1 towards the lower right, and towards the lower left."""
    across, down = (x + 0.5 - WIDE / 2) / (WIDE / 2), (y + 0.5 - MIDDLE) / 16
    return (down + across) / 2 + 0.5, (down - across) / 2 + 0.5


def edge(tile, way, luck, deep):
    """A ragged band of one ground, to lay over the next tile along the side they share.
    `way` is that side of the next tile: 0 lower right, 1 lower left, 2 upper left, 3 upper right."""
    out = Image.new("RGBA", tile.size)
    big = [luck.uniform(0.4, 1.0) for _ in range(9)]
    small = [luck.uniform(0.0, 1.0) for _ in range(33)]
    kept = {}
    for y in range(TALL):
        for x in range(WIDE):
            a, b = place(x, y)
            if not (0 <= a < 1 and 0 <= b < 1):
                continue
            far, along = [(1 - a, b), (1 - b, a), (a, b), (b, a)][way]
            i = along * 8
            wave = big[int(i)] * (1 - i % 1) + big[int(i) + 1] * (i % 1)
            reach = deep * (wave * 0.7 + small[int(along * 32)] * 0.5)
            if far < reach:
                kept[x, y] = far
    for (x, y) in kept:
        colour = tile.getpixel((x, y))
        if colour[3]:
            out.putpixel((x, y), colour)
    # A line of shade where it ends.
    for (x, y) in kept:
        for near in ((x, y + 1), (x + 1, y), (x - 1, y)):
            if near not in kept and 0 <= near[0] < WIDE and 0 <= near[1] < TALL and out.getpixel(near)[3] == 0:
                a, b = place(*near)
                if 0 <= a < 1 and 0 <= b < 1:
                    out.putpixel(near, (22, 26, 14, 90))
    return out


def lip(tile, left, luck, most):
    """What hangs over the top of a wall. 32 wide, for one of the two sides that show."""
    out = Image.new("RGBA", (32, 32))
    long = 0
    for x in range(32):
        top = x // 2 if left else 15 - x // 2
        if x % 2 == 0:
            long = luck.randint(1, most)
        for i in range(long):
            colour = tile.getpixel((32 + luck.randint(-8, 8), MIDDLE + luck.randint(-6, 6)))
            shade = 0.86 - 0.1 * i / most if left else 0.7 - 0.1 * i / most
            out.putpixel((x, top + i), tuple(round(c * shade) for c in colour[:3]) + (255,))
        if long and top + long < 32:
            out.putpixel((x, top + long), (22, 18, 10, 110))
    return out


def flat(biome, i):
    """One painted tile. Where the painter gave it a thickness, that's painted over with what's
    next to it, since every tile but the ones at the edge has another beside it."""
    if biome == "grass":
        return load(f"ground/flat_{i:02}.png").crop((0, 8, WIDE, 8 + TALL))
    tile = load(f"ground/{biome}/flat_{i:02}.png").crop((0, 8, WIDE, 8 + TALL))
    px, out = tile.load(), Image.new("RGBA", tile.size)
    rim = 0.13
    for y in range(TALL):
        for x in range(WIDE):
            a, b = place(x, y)
            if a >= 1 or b >= 1:
                continue
            if a < 0 or b < 0:
                out.putpixel((x, y), px[x, y] if px[x, y][3] > 200 and biome in ("coast", "bog", "moor") else (0, 0, 0, 0))
                continue
            a, b = (min(max(c, rim - c, 0.03), 2 * (1 - rim) - c if c > 1 - rim else 1) for c in (a, b))
            from_x, from_y = (a - b) * 32 + 32 - 0.5, (a + b - 1) * 16 + MIDDLE - 0.5
            colour = px[min(max(round(from_x), 0), WIDE - 1), min(max(round(from_y), 0), TALL - 1)]
            out.putpixel((x, y), colour if colour[3] else px[32, MIDDLE])
    return out


def ground(biome):
    luck = random.Random(7)
    kinds = {}
    about = BIOMES[biome]
    for name in ("grass", "lush", "road", "mud", "water"):
        which, target = about[name]
        tiles = []
        for i in which:
            tile = flat(biome, i)
            if biome == "grass" and name == "lush":
                # The white tips the painter gave the tall grass sparkle like snow.
                tile.putdata([p if not (p[3] and min(p[:3]) > 190) else (150, 170, 92, 255) for p in tile.get_flattened_data()])
            tiles.append(graded(tile, target, 0.6 if name == "road" else 0.8))
        kinds[name] = tiles
        strip(tiles, f"ground/{biome}/{name}.png")
    for name, deep in {"grass": 0.17, "lush": 0.2, "mud": 0.13, "road": 0.08}.items():
        strip([edge(kinds[name][0], way, luck, deep) for _ in range(2) for way in range(4)], f"ground/{biome}/{name}_edge.png")
        strip([lip(kinds[name][0], left, luck, {"grass": 5, "lush": 7}.get(name, 2)) for _ in range(2) for left in (True, False)], f"ground/{biome}/{name}_lip.png")
    earth = about["earth"]
    for name, which in {"wall": WALLS, "deep_wall": DEEP_WALLS}.items():
        faces = []
        for i in which:
            block = load(f"ground/deep_{i:02}.png")
            for left in (True, False):
                face = block.crop((0 if left else 32, 24, 32 if left else 64, 56))
                # Only the side itself: not the top of the block above it.
                # The painter gave it a bright top and a dark bottom, which would show between two.
                for x in range(32):
                    top = x // 2 if left else 15 - x // 2
                    for y in range(32):
                        if not top <= y < top + 16:
                            face.putpixel((x, y), (0, 0, 0, 0))
                        elif y < top + 2 and name == "deep_wall":
                            face.putpixel((x, y), face.getpixel((x, 2 * (top + 2) - y)))
                        elif y >= top + 14:
                            face.putpixel((x, y), face.getpixel((x, 2 * (top + 13) - y)))
                faces.append(graded(face, earth if left else tuple(round(c * 0.73) for c in earth)))
        strip(faces, f"ground/{biome}/{name}.png")


def outwards(image, rings):
    """One picture of sparks, made to fly out: each frame shows what's between two distances
    from its middle."""
    frames = []
    for near, far in rings:
        frame = Image.new("RGBA", image.size)
        for y in range(image.height):
            for x in range(image.width):
                if near <= ((x + 0.5 - image.width / 2) ** 2 + (y + 0.5 - image.height / 2) ** 2) ** 0.5 < far:
                    frame.putpixel((x, y), image.getpixel((x, y)))
        frames.append(frame)
    return frames


def effects():
    def painted(name):
        return [load(p.relative_to(FROM)) for p in sorted((FROM / "effects").glob(f"{name}_[0-9][0-9].png"))]
    for name in ("burst", "splash"):
        strip(painted(name), f"effects/{name}.png")
    # The thin end of the wisp, fading as it rises.
    wisps = []
    for frame in painted("smoke"):
        frame = frame.crop((12, 22, 52, 62))
        frame.putdata([p[:3] + (round(p[3] * 0.8 * min((i // 40 + 1) / 20, 1)),) for i, p in enumerate(frame.get_flattened_data())])
        wisps.append(frame)
    strip(wisps, "effects/smoke.png")
    strip(outwards(painted("flash")[0].crop((14, 14, 50, 50)), [(0, 11), (0, 30), (5, 30)]), "effects/flash.png")
    strip(outwards(painted("spark")[0], [(0, 14), (6, 27), (16, 45), (25, 45)]), "effects/spark.png")
    strip(outwards(painted("glow")[0], [(0, 12), (0, 40), (0, 40), (9, 40)]), "effects/glow.png")


def icons():
    for path in sorted((FROM / "icons").glob("*.png")):
        strip([load(path.relative_to(FROM))], f"icons/{path.name}")


def stood(image, foot):
    """The picture moved so that the middle of what it stands on is at `foot`."""
    px, (_, top, _, bottom) = image.load(), image.getbbox()
    rows = [[x for x in range(image.width) if px[x, y][3]] for y in range(max(top, bottom - 16), bottom)]
    left, right = min(min(r) for r in rows if r), max(max(r) for r in rows if r)
    out = Image.new("RGBA", image.size)
    out.paste(image, (foot[0] - (left + right) // 2, foot[1] - (bottom - round(min(max((right - left) / 4, 4), 16)))))
    return out


def props(biome):
    if biome == "grass":
        strip([load(f"props/tree_{i:02}.png") for i in TREES], "props/grass/tree.png")
        # Lighter than the trees, so that it's plain which of them a mech can walk through.
        strip([graded(load(f"props/prop_{i:02}.png"), (98, 112, 58), 0.72) for i in SCRUB], "props/grass/scrub.png")
        strip([load(f"props/prop_{i:02}.png") for i in ROCKS], "props/grass/rock.png")
        return
    for name, which in STANDING.items():
        # Where these stand is also in ground.gd.
        strip([stood(load(f"props/{biome}/prop_{i:02}.png"), (40, 66 if name == "tree" else 60)) for i in which], f"props/{biome}/{name}.png")


def pictures():
    """The title, and what's on the world map."""
    strip([load("title.png")], "title.png")
    for path in sorted((FROM / "map").glob("*.png")):
        strip([load(path.relative_to(FROM))], f"map/{path.name}")


if __name__ == "__main__":
    machines()
    with ProcessPoolExecutor(max_workers=8) as pool:
        done = [pool.submit(work, biome) for biome in BIOMES for work in (ground, props)]
        [each.result() for each in done]
    strip([load("props/prop_12.png")], "props/cache.png")
    pictures()
    effects()
    icons()
