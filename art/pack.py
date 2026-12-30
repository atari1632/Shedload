#!/usr/bin/env python3
"""Turns the pictures in art/source, which came from PixelLab, into the game's own files.

    python3 art/pack.py

It needs Pillow. The game doesn't need this, only whoever adds a picture.

Machines: one picture a frame, named <what>_<front or back>_<frame>.png. Frame 00 stands
still and the rest are its walk. They become one strip each. art/source/joints.json says
where the parts meet, in each picture's own pixels.

Weapons: a gun is painted without its barrel. BARRELS says which painted barrel each
component is, how long it's cut, and how many there are side by side.

Ground: the tiles are pulled towards one set of colours, and the ragged edges where one
kind of ground meets another are cut from them here.
"""
import colorsys
import json
import random
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
FROM, TO = HERE / "source", HERE.parent / "game" / "art"

# Which of the painted tiles are which kind of ground, and the colour to pull them towards.
GROUND = {
    "grass": ([0, 0, 0, 1, 1, 3, 2], (108, 125, 70)),
    "lush": ([4, 4, 5], (127, 148, 74)),
    "road": ([6, 7, 8, 9], (121, 116, 104)),
    "mud": ([10, 11, 12], (84, 67, 49)),
    "water": ([13, 14, 13], (54, 93, 99)),
}
WALLS = [12, 1, 13, 2, 4]
DEEP_WALLS = [12, 13, 15]
TREES = [0, 1, 2, 12, 14, 5, 11, 13]
SCRUB = [0, 2, 3, 5, 1]
ROCKS = [6, 7, 9, 14, 15]
# Each barrel or nozzle: its picture, how many pixels it sticks out (10, 15, 20, 25 or 35), and
# where each one goes if there's more than one.
SIDE_BY_SIDE, THREE = [(3, -2), (-3, 2)], [(4, -1), (-4, -1), (0, 4)]
BARRELS = {
    "carbine_barrel": ("light", 15, None), "snub_barrel": ("light", 10, None), "long_light_barrel": ("light", 25, None),
    "twin_light_barrel": ("light", 15, SIDE_BY_SIDE), "rotary_cluster": ("cluster", 15, None), "drainpipe": ("drainpipe", 15, None),
    "standard_barrel": ("medium", 15, None), "short_barrel": ("medium", 10, None), "long_barrel": ("medium", 25, None),
    "twin_barrel": ("light", 20, SIDE_BY_SIDE), "triple_barrel": ("light", 20, THREE), "ported_barrel": ("ported", 20, None),
    "choked_barrel": ("ported", 10, None), "flared_bell": ("bell", 20, None), "bent_barrel": ("drainpipe", 25, None),
    "siege_barrel": ("heavy", 15, None), "stub_barrel": ("heavy", 10, None), "extra_long_barrel": ("heavy", 35, None),
    "twin_heavy_barrel": ("medium", 20, [(4, -3), (-4, 3)]), "fluted_barrel": ("fluted", 20, None),
    "fan_nozzle": ("bell", 15, None), "jet_nozzle": ("light", 10, None), "fogger": ("ported", 10, None), "dripper": ("drainpipe", 10, None),
    "twin_nozzle": ("light", 10, SIDE_BY_SIDE), "long_lance": ("light", 25, None), "sprinkler": ("cluster", 10, None),
    "high_pressure_nozzle": ("fluted", 15, None),
}
# Where a painted barrel starts and ends. All of them lie the same way.
BREECH, MUZZLE = (6, 16), (41, 37)
# The same gun in another colour: its picture, and what green turns into.
RECOLOURED = {"arm_fire": ("arm_acid", 0.06), "arm_foam": ("arm_acid", 0.54)}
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


def shortened(barrel, long):
    """Takes a piece out of a barrel's middle, so that both its ends stay as they're painted."""
    cut = MUZZLE[0] - BREECH[0] - long
    if cut <= 0:
        return barrel
    start = BREECH[0] + 5
    out = Image.new("RGBA", barrel.size)
    out.paste(barrel.crop((0, 0, start, barrel.height)), (0, 0))
    rest = barrel.crop((start + cut, 0, barrel.width, barrel.height))
    out.paste(rest, (start, -(cut * 3 // 5)))
    return out


def stopped(barrel, long):
    """The same barrel with nothing to see into at its end."""
    out, end = barrel.copy(), BREECH[0] + long
    metal = [p for x in range(BREECH[0] + 3, end - 3) for y in range(barrel.height) if (p := barrel.getpixel((x, y)))[3] and max(p[:3]) > 60]
    dull = sorted(metal, key=sum)[len(metal) // 2]
    for x in range(end - 8, barrel.width):
        column = [y for y in range(barrel.height) if barrel.getpixel((x, y))[3]]
        for y in column[2:-2]:
            if max(barrel.getpixel((x, y))[:3]) < 60 and all(barrel.getpixel((min(x + i, barrel.width - 1), y))[3] for i in (1, 2)):
                out.putpixel((x, y), dull)
    return out


def from_behind(barrel, long, flared):
    """The same barrel going away, and its two ends. An even one is only mirrored, which puts
    its far end where you'd see it and keeps the light above. A flared one is turned over."""
    end = (BREECH[0] + long, BREECH[1] + long * 3 // 5)
    if flared:
        return stopped(barrel, long).transpose(Image.Transpose.FLIP_TOP_BOTTOM), (BREECH[0], barrel.height - 1 - BREECH[1]), (end[0], barrel.height - 1 - end[1])
    return stopped(barrel, long).transpose(Image.Transpose.FLIP_LEFT_RIGHT), (barrel.width - 1 - end[0], end[1]), (barrel.width - 1 - BREECH[0], BREECH[1])


def barrels(joints):
    for name, (picture, long, places) in BARRELS.items():
        whole = shortened(load(f"barrels/{picture}.png"), long)
        for view in ("front", "back"):
            one, start, end = whole, BREECH, (BREECH[0] + long, BREECH[1] + long * 3 // 5)
            if view == "back":
                one, start, end = from_behind(whole, long, picture == "bell")
            out = Image.new("RGBA", (60, 60))
            # The far one first.
            for x, y in sorted(places or [(0, 0)], key=lambda p: p[1]):
                spot = Image.new("RGBA", out.size)
                spot.paste(one, (6 + (x if view == "front" else -x), 6 + y))
                out.alpha_composite(spot)
            at = {"at": [start[0] + 6, start[1] + 6], "muzzle": [end[0] + 6, end[1] + 6]}
            save_machine(f"barrel_{name}", view, [out], at)
            joints.setdefault(f"barrel_{name}", {})[view] = at


def feeds(joints):
    for path in sorted((FROM / "feeds").glob("*.png")):
        for view in ("front", "back"):
            at = {"at": [7, 3]}
            save_machine(f"feed_{path.stem}", view, [load(path.relative_to(FROM))], at)
            joints.setdefault(f"feed_{path.stem}", {})[view] = at


def save_machine(name, view, frames, at):
    strip(frames, f"machines/{name}_{view}.png")
    if not name.startswith("foe_"):
        strip([repainted(f) for f in frames], f"machines/{name}_{view}_enemy.png")
    left, top, right, bottom = frames[0].getbbox()
    at["wide"], at["frames"], at["box"] = frames[0].width, len(frames), [left, top, right - left, bottom - top]


def machines():
    joints = json.loads((FROM / "joints.json").read_text())
    for name, (like, hue) in RECOLOURED.items():
        joints[name] = json.loads(json.dumps(joints[like]))
    for name, views in joints.items():
        for view, at in views.items():
            like, hue = RECOLOURED.get(name, (name, None))
            frames = [biggest_piece(load(p.relative_to(FROM))) for p in sorted((FROM / "machines").glob(f"{like}_{view}_[0-9][0-9].png"))]
            if hue is not None:
                frames = [recoloured(f, hue) for f in frames]
            if name == "chassis_tracks":
                frames = only_belts(frames)
            if "top" in at and len(frames) > 1:
                at["rises"] = rises(frames, at["top"])
            save_machine(name, view, frames, at)
    barrels(joints)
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


def ground():
    luck = random.Random(7)
    kinds = {}
    for name, (which, target) in GROUND.items():
        tiles = []
        for i in which:
            tile = load(f"ground/flat_{i:02}.png").crop((0, 8, WIDE, 8 + TALL))
            # The white tips the painter gave the tall grass sparkle like snow.
            tile.putdata([p if not (p[3] and min(p[:3]) > 190 and name == "lush") else (150, 170, 92, 255) for p in tile.get_flattened_data()])
            tiles.append(graded(tile, target, 0.6 if name == "road" else 0.8))
        kinds[name] = tiles
        strip(tiles, f"ground/{name}.png")
    for name, deep in {"grass": 0.17, "lush": 0.2, "mud": 0.13, "road": 0.08}.items():
        strip([edge(kinds[name][0], way, luck, deep) for _ in range(2) for way in range(4)], f"ground/{name}_edge.png")
        strip([lip(kinds[name][0], left, luck, {"grass": 5, "lush": 7}.get(name, 2)) for _ in range(2) for left in (True, False)], f"ground/{name}_lip.png")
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
                faces.append(graded(face, (112, 84, 58) if left else (82, 60, 42)))
        strip(faces, f"ground/{name}.png")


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


def props():
    strip([load(f"props/tree_{i:02}.png") for i in TREES], "props/tree.png")
    # Lighter than the trees, so that it's plain which of them a mech can walk through.
    strip([graded(load(f"props/prop_{i:02}.png"), (98, 112, 58), 0.72) for i in SCRUB], "props/scrub.png")
    strip([load(f"props/prop_{i:02}.png") for i in ROCKS], "props/rock.png")
    strip([load("props/prop_12.png")], "props/cache.png")


if __name__ == "__main__":
    machines()
    ground()
    props()
    effects()
    icons()
