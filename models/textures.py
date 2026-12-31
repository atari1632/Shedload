"""Makes the few tiling textures the game's shaders use, out of sums. It runs inside Blender, for its numpy:

    python3 models/build.py --textures

`grain` is what paint chips, grime and scratches follow. Each kind of ground has a picture whose
red is how light it is, green how high and blue how rough.
"""
import os
import struct
import zlib

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game", "land")
SIDE = 512
luck = np.random.default_rng(7)
v, u = np.meshgrid(np.arange(SIDE) / SIDE, np.arange(SIDE) / SIDE, indexing="ij")


def smooth(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def waves(cells, x=None, y=None, tall=None):
    """Perlin noise that repeats, from about -1 to 1."""
    x, y = (u if x is None else x) * cells, (v if y is None else y) * (tall or cells)
    a = luck.random((tall or cells, cells)) * 2 * np.pi
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    xf, yf = x - xi, y - yi

    def corner(dx, dy):
        g = a[(yi + dy) % (tall or cells), (xi + dx) % cells]
        return np.cos(g) * (xf - dx) + np.sin(g) * (yf - dy)
    sx, sy = smooth(xf), smooth(yf)
    top = corner(0, 0) * (1 - sx) + corner(1, 0) * sx
    low = corner(0, 1) * (1 - sx) + corner(1, 1) * sx
    return (top * (1 - sy) + low * sy) * 1.5


def cloud(cells, octaves, fall=0.5):
    total, much, size = 0, 1.0, 0
    for i in range(octaves):
        total = total + waves(cells * 2 ** i) * much
        size += much
        much *= fall
    return total / size


def cells_of(count, jitter=0.9):
    """How far each point is from its nearest dot and from its next, and which dot that is."""
    dots = (np.stack(np.meshgrid(np.arange(count), np.arange(count), indexing="ij"), -1) + 0.5 + (luck.random((count, count, 2)) - 0.5) * jitter) / count
    dots = dots.reshape(-1, 2)
    near, next_, which = np.full(u.shape, 9.0), np.full(u.shape, 9.0), np.zeros(u.shape, int)
    for i, (a, b) in enumerate(dots):
        dx, dy = np.abs(u - a), np.abs(v - b)
        far = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy)) * count
        closer = far < near
        next_ = np.where(closer, near, np.minimum(next_, far))
        which = np.where(closer, i, which)
        near = np.where(closer, far, near)
    return near, next_, which


def norm(a, low=0.0, high=1.0):
    a = (a - a.min()) / (a.max() - a.min())
    return low + a * (high - low)


def save(name, *channels):
    os.makedirs(OUT, exist_ok=True)
    data = np.stack([np.clip(c, 0, 1) * 255 for c in channels], -1).astype(np.uint8)
    rows = b"".join(b"\0" + row.tobytes() for row in data)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    with open(os.path.join(OUT, name + ".png"), "wb") as file:
        file.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIDE, SIDE, 8, 6 if len(channels) == 4 else 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


# Red is blotches, green is fine grain, blue is streaks that run down, and alpha is scratches.
scratches = np.zeros_like(u)
for _ in range(170):
    a, b, turn, long = *luck.random(2), luck.normal(0.4, 0.9), luck.random() ** 2 * 0.2 + 0.02
    dx, dy = (u - a + 0.5) % 1 - 0.5, (v - b + 0.5) % 1 - 0.5
    along, off = dx * np.cos(turn) + dy * np.sin(turn), -dx * np.sin(turn) + dy * np.cos(turn)
    scratches = np.maximum(scratches, np.clip(1 - np.abs(off + along ** 2 * 0.3) * 700, 0, 1) * (np.abs(along) < long) * luck.uniform(0.3, 1))
save("grain", norm(cloud(4, 5)), norm(cloud(24, 4, 0.7)), norm(waves(40, tall=4) + waves(80, tall=6) * 0.6 + cloud(6, 3) * 0.6), scratches)

# Short grass: blotches, with blades that all lean their own way.
blades = np.zeros_like(u)
for i in range(3):
    lean = cloud(5, 2) * 0.05
    blades = np.maximum(blades, norm(waves(64, u + lean, v + lean * 2, tall=22 + i * 6)))
save("grass", norm(cloud(5, 5)) * 0.55 + blades * 0.45, blades * 0.7 + norm(cloud(8, 4)) * 0.3, 0.86 + 0.1 * blades)

# Broken concrete: big slabs with cracks between, smaller cracks in them, and gravel in the gaps.
near, next_, which = cells_of(4, 0.7)
warp = cloud(12, 4) * 0.12
gap = np.clip((next_ - near + warp) * 9, 0, 1)
near2, next2, which2 = cells_of(11)
hair = np.clip((next2 - near2 + cloud(20, 3) * 0.1) * 16, 0, 1)
hair = np.where(luck.random(121)[which2] > 0.45, 1, hair)
shade = luck.random(16)[which] * 0.18
grit = norm(cloud(40, 3, 0.8))
save("road", (0.62 + shade + grit * 0.2) * (0.42 + 0.58 * gap) * (0.72 + 0.28 * hair), gap * (0.55 + 0.35 * hair) + grit * 0.12, 0.95 - gap * 0.12)

# Mud: ruts and lumps, wet in the hollows.
lumps = norm(cloud(6, 6, 0.6) + 0.35 * waves(5, u + cloud(3, 2) * 0.1, v, tall=18))
save("mud", 0.45 + lumps * 0.5 + norm(cloud(30, 3)) * 0.12, lumps, np.clip((lumps - 0.34) * 4, 0.12, 0.95))

# A cliff: beds of stone, broken into blocks, with earth between.
near, next_, which = cells_of(7)
beds = norm(waves(6, u, v + cloud(4, 3) * 0.06, tall=20))
blocks = np.clip((next_ - near + cloud(14, 4) * 0.25) * 4, 0, 1)
tone = luck.random(49)[which]
save("cliff", (0.4 + tone * 0.35 + beds * 0.25) * (0.45 + 0.55 * blocks), blocks * (0.5 + tone * 0.3) + beds * 0.25 + norm(cloud(16, 4)) * 0.12, 0.95 - blocks * 0.1)

# Water is two sets of ripples: red and green are the slopes of one, blue and alpha of the other.
ripples = []
for cells in (6, 9):
    high = cloud(cells, 4, 0.55)
    ripples += [np.roll(high, -1, 1) - np.roll(high, 1, 1), np.roll(high, -1, 0) - np.roll(high, 1, 0)]
save("ripples", *[0.5 + r / (np.abs(r).max() * 2) for r in ripples])
print("Made", sorted(os.listdir(OUT)))
