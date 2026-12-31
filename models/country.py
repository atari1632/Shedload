"""Makes the lie and the colours of the country on the world map, out of sums:

    python3 models/build.py --textures

`country.png` is what colour it is. `country_lie.png` is how high it is, with a dot for every four
pixels of the other: red is whole steps and green is 256ths of one, and SEA steps are at the level of
the sea. `game/app/map/country.gd` knows how to read it. Places are in the same pixels as `at` in an
area's script.
"""
import glob
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textures
from textures import cloud, norm

WIDE, HIGH, EACH = 688, 384, 4
SEA = 64
# How high one step is, in tiles.
STEP = 0.01
# Each area's `at`.
SPOTS = {}
for file in sorted(glob.glob(os.path.join(textures.OUT, "..", "content", "areas", "*.luau"))):
    at = re.search(r"\bat = \{ x = (\d+), y = (\d+) \}", open(file).read())
    SPOTS[os.path.basename(file)[:-5]] = (int(at[1]), int(at[2]))

y, x = np.meshgrid(np.arange(HIGH) + 0.5, np.arange(WIDE) + 0.5, indexing="ij")


def spread(picture, times=1.0, dx=0, dy=0):
    """A square picture that repeats, over the whole country."""
    i = ((y * times + dy) % textures.SIDE).astype(int)
    j = ((x * times + dx) % textures.SIDE).astype(int)
    return picture[i, j]


rough = spread(norm(cloud(8, 5, 0.55)))
fine = spread(norm(cloud(32, 3, 0.7)))
hills = spread(norm(cloud(5, 4)))
ridges = 1 - np.abs(spread(cloud(7, 5, 0.5)) * 2.4)
bend_x = spread(cloud(6, 4), 1, 90, 40) * 44
bend_y = spread(cloud(6, 4), 1, 300, 200) * 44
u, v = x + bend_x, y + bend_y


def colour(code):
    return np.array([int(code[i:i + 2], 16) for i in (0, 2, 4)]) / 255


def far(ax, ay, wide=1.0):
    return np.hypot((x - ax) / wide, y - ay)


# Each country: places in it, its colours, and how high it is.
dunes = 0.5 + 0.5 * np.sin((x * 0.5 + y + bend_x * 1.4) * 0.16)
COUNTRIES = [
    ([(60, 350), (150, 268), (205, 205), (30, 300), (170, 350)], ("5a7034", "6f8440", "4a5c2c"), 0.13 + hills * 0.12),
    ([(128, 190), (108, 140), (112, 235)], ("d8c492", "e6d6ac", "c2aa78"), 0.06 + fine * 0.02),
    ([(120, 60), (50, 60), (190, 60), (60, 20)], ("d4e2ec", "f0f6fa", "a9bfd2"), 0.2 + np.clip(ridges, 0, 1) * 0.16 + hills * 0.12),
    ([(312, 60), (270, 40), (360, 50), (300, 100)], ("66547a", "83689a", "565038"), 0.24 + hills * 0.2),
    ([(300, 185), (270, 200), (335, 195)], ("77746c", "8f897c", "5c5a58"), 0.17 + fine * 0.02),
    ([(268, 325), (225, 345), (320, 335), (280, 290)], ("d09c58", "e8c080", "b5783e"), 0.1 + dunes * 0.12),
    ([(440, 318), (400, 340), (490, 325), (450, 280)], ("4a5628", "5e4a5c", "3c2c44"), 0.05 + rough * 0.09),
    ([(425, 175), (395, 150), (460, 190), (420, 225)], ("46607c", "6484a0", "2c3c56"), 0.2 + np.clip(ridges, 0, 1) ** 1.5 * 0.42),
    ([(560, 180), (590, 150), (540, 215), (600, 220), (555, 130)], ("4a4446", "5e5654", "2e2628"), 0.16 + np.clip(1 - far(562, 150) / 74, 0, 1) * 0.34 + rough * 0.08),
    ([(500, 60), (450, 40), (545, 50), (480, 90)], ("5a5c62", "74706c", "3e3c40"), 0.22 + fine * 0.02),
]

near = np.stack([np.min([np.hypot(u - a, v - b) for a, b in places], 0) for places, _, _ in COUNTRIES])
share = np.exp(-(near - near.min(0)) / 3.2)
share /= share.sum(0)
soft = np.exp(-(near - near.min(0)) / 9.0)
soft /= soft.sum(0)
high = sum(s * h for s, (_, _, h) in zip(soft, COUNTRIES))
paint = 0
for s, (_, (usual, light, dark), _) in zip(share, COUNTRIES):
    t = norm(hills * 0.5 + rough * 0.5)[..., None]
    own = colour(usual) + (colour(light) - colour(usual)) * np.clip(t * 2 - 1, 0, 1) + (colour(dark) - colour(usual)) * np.clip(1 - t * 2.4, 0, 1)
    paint = paint + own * s[..., None]
paint = paint * (0.9 + fine * 0.2)[..., None]

# The places themselves are level.
for ax, ay in SPOTS.values():
    level = np.clip(1.6 - far(ax, ay) / 13, 0, 1)
    here = high[ay - 6:ay + 7, ax - 6:ax + 7].mean()
    high = high * (1 - level) + min(here, 0.34) * level

# How far inland a place is, in pixels: the bay in the west, and the sea all down the east.
bay = far(12, 186, 0.92) - 92 + bend_x * 0.3 + (fine - 0.5) * 7
coast = np.interp(y, [0, 60, 130, 200, 260, 300, 384], [604, 598, 628, 640, 600, 552, 512])
east = coast - x + bend_y * 0.5 + (fine - 0.5) * 9
inland = np.minimum(bay, east)
shore = np.clip(inland / 17, 0, 1)
high = high * textures.smooth(shore) + np.clip(inland / 60, -0.55, 0) * 0.9 - 0.02 * (inland < 0)
sand = np.clip(1.25 - np.abs(inland - 2) / 6, 0, 1)[..., None] * 0.75
paint = paint * (1 - sand) + colour("cdb98a") * sand
paint = np.where((inland < -2)[..., None], colour("5c7a70") * (0.9 + fine * 0.2)[..., None], paint)

# Roads run level across the slopes. Their ways are in country.gd.
script = open(os.path.join(textures.OUT, "..", "app", "map", "country.gd")).read()
smooth = high
for _ in range(3):
    total = 0
    for dy in (-6, 0, 6):
        for dx in (-6, 0, 6):
            total = total + np.roll(smooth, (dy, dx), (0, 1))
    smooth = total / 9
off = np.full(x.shape, 1e9)
for a, b, between in re.findall(r'"(\w+)>(\w+)": \[(.*?)\],\n', script):
    points = [SPOTS[a]] + [(float(p), float(q)) for p, q in re.findall(r"Vector2\((\d+), (\d+)\)", between)] + [SPOTS[b]]
    for i in range(len(points) - 1):
        for t in np.linspace(0, 1, 14):
            off = np.minimum(off, (x - points[i][0] * (1 - t) - points[i + 1][0] * t) ** 2 + (y - points[i][1] * (1 - t) - points[i + 1][1] * t) ** 2)
level = np.clip(2.1 - np.sqrt(off) / 7, 0, 1)
high = high * (1 - level) + smooth * level

# Streams: from the snow to the bay, and from the hills by the city to the sea.
for bends in ([(196, 40), (206, 96), (176, 130), (150, 150), (96, 150)], [(372, 236), (384, 270), (470, 252), (520, 262), (600, 292)]):
    points = np.array(bends, float)
    t = np.linspace(0, len(bends) - 1, 240)
    px = np.interp(t, range(len(bends)), points[:, 0]) + np.sin(t * 5) * 5
    py = np.interp(t, range(len(bends)), points[:, 1]) + np.cos(t * 4.3) * 5
    off = np.full(x.shape, 1e9)
    for a, b in zip(px, py):
        off = np.minimum(off, (x - a) ** 2 + (y - b) ** 2)
    off = np.sqrt(off)
    bed = np.clip(1.5 - off / 4.5, 0, 1)
    high = high * (1 - np.clip(1.7 - off / 9, 0, 1) * 0.8) * (1 - bed) + -0.07 * bed
    paint = paint * (1 - 0.35 * bed[..., None])

textures.save("country", *[paint[..., i] for i in range(3)])
i, j = np.meshgrid(np.linspace(0, HIGH - 1, HIGH // EACH + 1).round().astype(int), np.linspace(0, WIDE - 1, WIDE // EACH + 1).round().astype(int), indexing="ij")
steps = np.clip(high[i, j] / STEP + SEA, 0, 255.99)
textures.save("country_lie", np.floor(steps) / 255, (steps % 1) * 256 // 1 / 255, np.zeros_like(steps))
print("The country goes from %.2f to %.2f" % (high.min(), high.max()))
