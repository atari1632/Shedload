"""The signs that screens use: what's stored where, what a number means, and what's burning on the ground.

Flat ones are built facing +X, on a part that's turned to look at the camera. On that part Y is to the right of
the picture and Z is up it."""
import math
from random import Random

from kit import both, model, ring_of
from mathutils import Vector


def facing(m, up=30):
    """A part whose +X looks at the camera."""
    return m.part("it", turn=(0, -up, -45))


def blob(p, points, mat, seg=10, smooth=3, flat=1.0, side=(1, 0, 0)):
    """A smooth, soft shape along some (x, y, z, radius): a flame, a drop, a splash. `flat` thins it along `side`."""
    spots = [Vector(q) for q in points]
    line = []
    for i in range(len(spots) - 1):
        p0, p1, p2, p3 = spots[max(i - 1, 0)], spots[i], spots[i + 1], spots[min(i + 2, len(spots) - 1)]
        for s in range(smooth):
            t = s / smooth
            line.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    line.append(spots[-1])
    side = Vector(side)
    verts, faces = [], []
    for i, q in enumerate(line):
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).to_3d().normalized()
        a = (side - way * side.dot(way)).normalized()
        b = way.cross(a)
        for k in range(seg):
            turn = math.tau * k / seg
            verts.append(q.to_3d() + (a * math.cos(turn) * flat + b * math.sin(turn)) * max(q.w, 0.001))
    for i in range(len(line) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            faces.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
    faces += [tuple(reversed(range(seg))), tuple(range(len(verts) - seg, len(verts)))]
    return p._solid(verts, faces, (0, 0, 0), (0, 0, 0), mat, 0)


def arc(r, wide, start, end, steps=16, thin=1.0):
    """The outline of a piece of a ring, for a slab. `thin` is how wide its end is beside its start."""
    spots = [math.radians(start + (end - start) * i / steps) for i in range(steps + 1)]
    outer = [(math.cos(a) * (r + wide / 2 * (1 + (thin - 1) * i / steps)), math.sin(a) * (r + wide / 2 * (1 + (thin - 1) * i / steps))) for i, a in enumerate(spots)]
    inner = [(math.cos(a) * (r - wide / 2 * (1 + (thin - 1) * i / steps)), math.sin(a) * (r - wide / 2 * (1 + (thin - 1) * i / steps))) for i, a in enumerate(spots)]
    return outer + inner[::-1]


def star(points, out, deep, start=90, luck=None, rough=0.0):
    """The outline of a star."""
    line = []
    for i in range(points * 2):
        a = math.radians(start + 180 * i / points)
        r = (out if i % 2 == 0 else deep) * (1 + (luck.uniform(-rough, rough) if luck else 0))
        line.append((math.cos(a) * r, math.sin(a) * r))
    return line


LIGHTNING = [(0.1, 0.5), (-0.24, -0.04), (-0.03, -0.04), (-0.13, -0.5), (0.25, 0.1), (0.05, 0.1), (0.22, 0.5)]


def scaled(line, by, at=(0, 0)):
    return [(a * by + at[0], b * by + at[1]) for a, b in line]


# ---- Where things are kept ----

def nut(p, r, h, at, turn, mat="steel_dark"):
    p.cyl(r, h, at, turn, mat=mat, seg=6)
    p.cyl(r * 0.5, h * 1.06, at, turn, mat="black", seg=8, bevel=0)


def oddments(p, wide, deep, z, seed, count=16, size=0.1):
    """A heap of small parts that fills a box."""
    luck = Random(seed)
    p.box((wide, deep, 0.06), (0, 0, z - 0.06), mat="black", bevel=0)
    for i in range(count):
        # Spread over the box in turn, so that there are no holes in the heap.
        far, a = math.sqrt((i + 0.5) / count) * 0.56, i * 2.4 + 0.3
        x, y = max(-0.41, min(0.41, math.cos(a) * far)) * wide, max(-0.41, min(0.41, math.sin(a) * far)) * deep
        high = z + 0.07 * (1 - far * 1.6) + luck.uniform(-0.01, 0.03)
        turn = (luck.uniform(-50, 50), luck.uniform(-50, 50), luck.uniform(0, 180))
        big, mat = size * luck.uniform(0.8, 1.15), ("steel", "chrome", "steel_dark", "steel", "iron", "chrome", "steel", "brass")[i % 8]
        kind = i % 3
        if kind == 0:
            line = star(8, big * 1.05, big * 0.8, luck.random() * 40)
            p._placed(lambda q: q.slab(line, big * 0.4, mat=mat, bevel=0), _at((x, y, high), turn))
            p.cyl(big * 0.35, big * 0.44, (x, y, high), turn, mat="black", seg=8, bevel=0)
        elif kind == 1:
            p.cyl(big * 0.8, big * 0.6, (x, y, high), turn, mat=mat, seg=6)
            p.cyl(big * 0.4, big * 0.64, (x, y, high), turn, mat="black", seg=7, bevel=0)
        else:
            p.cyl(big * 0.38, big * 2.2, (x, y, high), turn, mat=mat, seg=8, bevel=0)
            p._placed(lambda q: q.cyl(big * 0.7, big * 0.45, (0, 0, big * 1.1), mat=mat, seg=6), _at((x, y, high), turn))


def sheet(p, x, wide, high, at, mat, across=6, up=6):
    """A flat face towards +X, cut into squares so that shadows stay where they belong."""
    verts = [(x, at[0] + wide * (i / across - 0.5), at[1] + high * (j / up - 0.5)) for j in range(up + 1) for i in range(across + 1)]
    faces = [(j * (across + 1) + i, j * (across + 1) + i + 1, (j + 1) * (across + 1) + i + 1, (j + 1) * (across + 1) + i) for j in range(up) for i in range(across)]
    p._solid(verts, faces, (0, 0, 0), (0, 0, 0), mat, 0)


def _at(at, turn):
    from kit import _turned
    from mathutils import Matrix
    return Matrix.Translation(Vector(at)) @ _turned(turn)


@model("sign_bins", ground=False)
def bins(m):
    # A cardboard box of parts, with its flaps open.
    p = m.part("it", (0, 0, -0.08))
    w, d, h, t = 0.62, 0.62, 0.44, 0.025
    both(lambda s: p.box((t, d, h), (s * w / 2, 0, -0.06), mat="cardboard", bevel=0.005))
    both(lambda s: p.box((w, t, h), (0, s * d / 2, -0.06), mat="cardboard", bevel=0.005))
    p.box((w, d, t), (0, 0, -0.06 - h / 2 + t / 2), mat="cardboard", bevel=0)
    oddments(p, w - 0.04, d - 0.04, 0.12, 3, 14, 0.108)
    top = -0.06 + h / 2
    p.box((0.3, d, t), (w / 2 + 0.125, 0, top + 0.055), (0, -28, 0), mat="cardboard", bevel=0.005)
    p.box((0.3, d, t), (-w / 2 - 0.09, 0, top + 0.115), (0, 52, 0), mat="cardboard", bevel=0.005)
    p.box((w, 0.3, t), (0, -d / 2 - 0.12, top + 0.06), (-30, 0, 0), mat="cardboard", bevel=0.005)
    p.box((w, 0.3, t), (0, d / 2 + 0.08, top + 0.12), (55, 0, 0), mat="cardboard", bevel=0.005)
    # Tape down its front, a label, and two that got away.
    p.box((0.008, 0.085, h * 0.99), (w / 2 + t / 2 + 0.002, 0.0, -0.06), mat="canvas", bevel=0)
    p.box((0.008, 0.17, 0.13), (w / 2 + t / 2 + 0.002, 0.18, 0.0), mat="cream", bevel=0)
    for i in range(3):
        p.box((0.01, 0.11 - 0.03 * (i == 2), 0.014), (w / 2 + t / 2 + 0.004, 0.18, 0.035 - i * 0.034), mat="black", bevel=0)
    p.box((0.13, 0.008, 0.13), (-0.1, -d / 2 - t / 2 - 0.002, -0.08), mat="red", bevel=0)
    nut(p, 0.075, 0.07, (0.44, 0.12, -0.24), (0, 0, 10), "steel")
    nut(p, 0.065, 0.06, (0.42, -0.2, -0.245), (70, 0, 40), "steel")


@model("sign_stores", ground=False)
def stores(m):
    # An ammunition chest full of parts, with its lid up, seen from the front.
    p = m.part("it", (0, 0, 0), (0, -6, -45))
    p.box((0.46, 0.9, 0.04), (0.06, 0, -0.38), mat="olive")
    both(lambda s: p.box((0.03, 0.9, 0.4), (0.06 + s * 0.215, 0, -0.2), mat="olive", bevel=0.006))
    both(lambda s: p.box((0.46, 0.03, 0.4), (0.06, s * 0.435, -0.2), mat="olive", bevel=0.006))
    p._placed(lambda q: oddments(q, 0.86, 0.4, 0.0, 9, 12, 0.108), _at((0.06, 0, -0.03), (0, 0, 90)))
    p.box((0.05, 0.96, 0.055), (0.285, 0, -0.015), mat="wood", bevel=0.008)
    both(lambda s: p.box((0.48, 0.05, 0.055), (0.06, s * 0.455, -0.015), mat="wood", bevel=0.008))
    for y in (-0.29, 0.29):
        p.box((0.05, 0.08, 0.36), (0.285, y, -0.215), mat="wood", bevel=0.008)
        p.box((0.05, 0.08, 0.44), (-0.115, y, 0.265), (0, -10, 0), mat="wood", bevel=0.008)
    # The lid, leaning back, dark inside.
    p.box((0.05, 0.9, 0.42), (-0.2, 0, 0.23), (0, -10, 0), mat="olive")
    p.box((0.06, 0.8, 0.34), (-0.17, 0, 0.23), (0, -10, 0), mat="dark", bevel=0)
    p.box((0.12, 0.94, 0.05), (-0.2, 0, 0.45), (0, -10, 0), mat="wood", bevel=0.008)
    both(lambda s: p.box((0.12, 0.04, 0.42), (-0.165, s * 0.45, 0.235), (0, -10, 0), mat="olive", bevel=0.006))
    p.box((0.03, 0.12, 0.13), (0.315, 0, -0.09), mat="steel_dark", bevel=0.008)
    p.box((0.03, 0.06, 0.06), (0.335, 0, -0.12), mat="brass", bevel=0.008)


@model("sign_blueprint", ground=False)
def blueprint(m):
    # A plan of a mech, on a sheet that would rather be rolled up.
    p = facing(m)
    p.box((0.024, 0.84, 0.86), (0, 0, -0.02), mat="blue", bevel=0)
    sheet(p, 0.0135, 0.84, 0.86, (0, -0.02), "blue", 10, 6)
    for s in (-1, 1):
        p.cyl(0.062, 1.0, (0.025, s * 0.44, 0.0), mat="blue", seg=14)
        p.cyl(0.036, 1.01, (0.025, s * 0.44, 0.0), mat="cloth_blue", seg=10, bevel=0)

    def line(points, wide=0.022):
        for a, b in zip(points, points[1:]):
            p.beam((0.019, *a), (0.019, *b), (wide, 0.012) if abs(a[0] - b[0]) > abs(a[1] - b[1]) else (wide, 0.012), "white", 0)

    def boxed(y, z, w, h):
        for q, size in (((y, z + h / 2), (w + 0.022, 0.022)), ((y, z - h / 2), (w + 0.022, 0.022)), ((y - w / 2, z), (0.022, h)), ((y + w / 2, z), (0.022, h))):
            p.box((0.014, *size), (0.019, *q), mat="white", bevel=0)
    boxed(0, -0.02, 0.68, 0.74)
    boxed(0, 0.24, 0.12, 0.1)
    boxed(0, 0.06, 0.24, 0.24)
    for s in (-1, 1):
        boxed(s * 0.2, 0.1, 0.1, 0.12)
        boxed(s * 0.2, -0.08, 0.075, 0.18)
        boxed(s * 0.085, -0.17, 0.1, 0.17)
        boxed(s * 0.1, -0.31, 0.14, 0.07)
    p.ring(0.05, 0.011, (0.018, 0, 0.06), axis="x", mat="white", seg=14, sides=4)


@model("sign_core", ground=False)
def core(m):
    # A drive core: a heavy ring round something very bright.
    p = facing(m)
    p.lathe([(0.0, -0.1), (0.46, -0.1), (0.5, -0.06), (0.5, 0.04), (0.46, 0.08), (0.37, 0.08), (0.33, 0.03), (0.33, -0.04), (0, -0.04)], axis="x", mat="steel", seg=24, bevel=0.012)
    p.ring(0.335, 0.036, (0.05, 0, 0), axis="x", mat="gunmetal", seg=26, sides=6)
    p.cyl(0.33, 0.02, (-0.03, 0, 0), axis="x", mat="black", seg=24, bevel=0)
    for (y, z, _), a in ring_of(4, 0.415, 45):
        p.bolt(0.055, 0.07, (0.075, y, z), axis="x", mat="brass")
    for (y, z, _), a in ring_of(4, 0.415, 0):
        p.box((0.06, 0.06, 0.13), (0.07, y, z), (a, 0, 0), mat="gunmetal", bevel=0.01)
    p.slab(star(8, 0.29, 0.21, 90), 0.06, (0.01, 0, 0), plane="yz", mat="glass", bevel=0.012)
    p.slab(star(8, 0.21, 0.15, 90), 0.06, (0.035, 0, 0), plane="yz", mat="glow_cyan", bevel=0.012)
    p.slab([(-0.03, -0.32), (0.03, -0.32), (0.03, -0.1), (-0.03, -0.1)], 0.05, (0.01, 0, 0), plane="yz", mat="glass", bevel=0)
    p.dome(0.1, (0.06, 0, 0), axis="x", mat="glow_white", squash=(1, 1, 0.6), seg=14)


@model("sign_scrap", ground=False)
def scrap(m):
    # A rusty cog, and some bolts that have seen better days.
    p = facing(m)
    p.gear(0.33, 0.13, 9, (0, -0.17, 0.12), (8, 0, 0), axis="x", mat="rust", deep=0.075)
    p.ring(0.175, 0.035, (0.065, -0.17, 0.12), axis="x", mat="rust_dark", seg=20, squash=0.8)
    p.cyl(0.115, 0.14, (0, -0.17, 0.12), axis="x", mat="black", seg=16, bevel=0)

    def screw(q, mat, long):
        q.cyl(0.055, long, (0, 0, -long / 2), mat=mat, seg=10)
        for i in range(4):
            q.ring(0.055, 0.012, (0, 0, -long * 0.42 - i * long * 0.15), mat=mat, seg=10, sides=4)
        q.cyl(0.115, 0.09, (0, 0, 0.03), mat=mat, seg=6)
    p._placed(lambda q: screw(q, "rust", 0.3), _at((0.03, 0.4, 0.36), (52, 0, 0)).copy())
    p._placed(lambda q: screw(q, "steel", 0.36), _at((0.06, 0.36, -0.12), (-32, 0, 0)))
    p.pipe([(0.02, -0.4, -0.22), (0.02, -0.33, -0.36), (0.02, -0.18, -0.42), (0.02, -0.08, -0.5)], 0.055, "rust_dark", 8, 3)
    nut(p, 0.09, 0.08, (0.05, 0.1, -0.38), (0, 90, 0), "iron")


@model("sign_lathe", ground=False)
def lathe(m):
    # A little workshop lathe: motor and gears at one end, a tailstock at the other, and a tool between.
    p = m.part("it", (0, 0, -0.02), (0, 0, -45))
    p.box((0.3, 0.98, 0.09), (0, 0, -0.16), mat="steel", bevel=0.012)
    both(lambda s: p.box((0.05, 0.94, 0.05), (s * 0.09, 0.02, -0.1), mat="chrome", bevel=0.008))
    p.box((0.36, 0.34, 0.2), (0, -0.33, -0.29), mat="paint", bevel=0.016)
    p.box((0.36, 0.2, 0.2), (0, 0.37, -0.29), mat="paint", bevel=0.016)
    p.box((0.37, 0.2, 0.03), (0, -0.33, -0.24), mat="paint_dark", bevel=0.005)
    # The head, with its chuck.
    p.box((0.34, 0.3, 0.44), (0, -0.33, 0.11), mat="steel_dark", bevel=0.02)
    p.box((0.36, 0.3, 0.12), (0, -0.33, 0.36), mat="paint", bevel=0.02)
    p.box((0.02, 0.17, 0.1), (0.172, -0.33, 0.2), mat="cream", bevel=0.004)
    p.box((0.024, 0.02, 0.07), (0.176, -0.31, 0.2), (28, 0, 0), mat="red", bevel=0)
    for y, mat in ((-0.4, "red"), (-0.33, "green"), (-0.26, "yellow")):
        p.cyl(0.026, 0.035, (0.18, y, 0.07), axis="x", mat=mat, seg=10)
    p.cyl(0.17, 0.09, (0, -0.13, 0.15), axis="y", mat="steel", seg=18)
    p.cyl(0.1, 0.05, (0, -0.075, 0.15), axis="y", mat="steel_dark", seg=14)
    for (x, z, _), a in ring_of(3, 0.1, 30):
        p.box((0.06, 0.08, 0.06), (x, -0.06, 0.15 + z), (0, -a, 0), mat="gunmetal", bevel=0.008)
    p.cyl(0.05, 0.5, (0, 0.14, 0.15), axis="y", mat="brass", seg=12)
    p.cyl(0.07, 0.12, (0, 0.06, 0.15), axis="y", mat="brass", seg=12)
    # The tailstock with its wheel, and the tool post.
    p.box((0.2, 0.16, 0.24), (0, 0.39, 0.02), mat="paint", bevel=0.016, taper=(0.7, 1))
    p.cyl(0.075, 0.24, (0, 0.38, 0.15), axis="y", mat="steel", seg=12)
    p.ring(0.1, 0.018, (0, 0.52, 0.15), axis="y", mat="steel_dark", seg=16, sides=6)
    p.box((0.18, 0.025, 0.025), (0, 0.52, 0.15), mat="steel_dark", bevel=0)
    p.box((0.32, 0.17, 0.08), (0.03, 0.14, -0.07), mat="steel_dark", bevel=0.01)
    p.box((0.13, 0.12, 0.13), (0.13, 0.14, 0.02), mat="paint", bevel=0.012)
    p.cyl(0.045, 0.03, (0.13, 0.14, 0.1), mat="steel", seg=10)
    p.ring(0.06, 0.013, (0.21, 0.14, -0.08), axis="x", mat="chrome", seg=14, sides=6)


@model("sign_van_upgrade", ground=False)
def van_upgrade(m):
    # The old brown van, coming towards you to the left.
    p = m.part("it", (0, 0, -0.3), (0, 0, -90))
    p.slab([(-0.5, 0.1), (0.5, 0.1), (0.52, 0.28), (0.36, 0.33), (0.24, 0.6), (0.17, 0.64), (-0.47, 0.64), (-0.5, 0.6)], 0.44, plane="xz", mat="mane", bevel=0.025)
    p.box((0.98, 0.45, 0.05), (0, 0, 0.12), mat="rust_dark", bevel=0.01)
    p.box((0.96, 0.452, 0.035), (-0.02, 0, 0.31), mat="rust_dark", bevel=0.005)
    p.box((0.62, 0.36, 0.03), (-0.15, 0, 0.645), mat="mane", bevel=0.012)
    # The windscreen, the side windows, and the door.
    p.box((0.02, 0.36, 0.21), (0.313, 0, 0.462), (0, -23.5, 0), mat="glass_dark", bevel=0.004)
    p.box((0.026, 0.02, 0.22), (0.314, 0, 0.462), (0, -23.5, 0), mat="mane", bevel=0)
    both(lambda s: p.slab([(0.05, 0.36), (0.29, 0.36), (0.2, 0.56), (0.05, 0.56)], 0.012, (0, s * 0.221, 0), plane="xz", mat="glass_dark", bevel=0.003))
    both(lambda s: p.box((0.012, 0.012, 0.44), (0.02, s * 0.221, 0.37), mat="rust_dark", bevel=0))
    both(lambda s: p.box((0.012, 0.012, 0.44), (-0.26, s * 0.221, 0.37), mat="rust_dark", bevel=0))
    both(lambda s: p.box((0.06, 0.02, 0.018), (-0.02, s * 0.226, 0.34), mat="steel", bevel=0.004))
    both(lambda s: p.box((0.03, 0.05, 0.09), (0.29, s * 0.255, 0.4), mat="dark", bevel=0.008))
    # Its face.
    p.box((0.03, 0.3, 0.08), (0.512, 0, 0.225), mat="dark", bevel=0.006)
    for z in (0.205, 0.24):
        p.box((0.04, 0.28, 0.014), (0.514, 0, z), mat="steel", bevel=0)
    both(lambda s: p.cyl(0.043, 0.04, (0.512, s * 0.17, 0.235), axis="x", mat="steel", seg=12))
    both(lambda s: p.cyl(0.033, 0.045, (0.516, s * 0.17, 0.235), axis="x", mat="glow_amber", seg=10, bevel=0))
    p.box((0.06, 0.47, 0.055), (0.52, 0, 0.12), mat="steel", bevel=0.012)
    for x in (-0.3, 0.32):
        for s in (-1, 1):
            p.cyl(0.125, 0.05, (x, s * 0.205, 0.11), axis="y", mat="black", seg=16, bevel=0)
            p.cyl(0.105, 0.09, (x, s * 0.2, 0.1), axis="y", mat="rubber", seg=16, bevel=0.014)
            p.cyl(0.058, 0.1, (x, s * 0.2, 0.1), axis="y", mat="steel", seg=10)


# ---- What happens to things ----

@model("sign_fx_foam", ground=False)
def fx_foam(m):
    # A lump of foam, and three bubbles that got away.
    p = facing(m)
    for x, y, z, r in ((0.0, 0.0, 0.05, 0.25), (0.05, -0.25, 0.0, 0.18), (0.05, 0.24, 0.02, 0.2), (0.1, -0.08, 0.2, 0.17), (0.08, 0.14, 0.19, 0.15), (0.14, -0.14, -0.1, 0.16), (0.16, 0.08, -0.08, 0.18), (0.08, 0.29, -0.13, 0.13),
                       (0.04, -0.34, -0.15, 0.12), (0.12, -0.02, -0.21, 0.13), (0.2, 0.02, 0.09, 0.13), (0.06, 0.38, -0.02, 0.1)):
        p.ball(r, (x, y, z), mat="white", seg=12)
    for y, z, r in ((-0.36, 0.28, 0.065), (0.22, 0.43, 0.06), (0.34, -0.34, 0.06)):
        p.ball(r, (0.05, y, z), mat="white", seg=8)
    for y, z, r in ((-0.2, 0.12, 0.03), (0.09, 0.05, 0.035), (0.27, 0.14, 0.03), (-0.1, -0.06, 0.028)):
        p.ball(r, (0.26, y, z), mat="glass_clear", seg=8)


@model("sign_fx_mark", ground=False)
def fx_mark(m):
    # A red sight.
    p = facing(m)
    p.ring(0.36, 0.045, axis="x", mat="red", seg=32, squash=0.8)
    for a in (0, 90, 180, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.beam((0, c * 0.17, s * 0.17), (0, c * 0.52, s * 0.52), (0.085, 0.085), "red", 0.014)
    p.ball(0.055, mat="red", seg=12)


@model("sign_fx_shock", ground=False)
def fx_shock(m):
    # Sparks, jumping every way at once.
    p = facing(m)
    luck = Random(7)
    for i in range(8):
        a = math.radians(i * 45 + 22 + luck.uniform(-7, 7))
        long = 0.52 if i % 2 else 0.44
        c, s = math.cos(a), math.sin(a)

        def at(far, off):
            return c * far - s * off, s * far + c * off
        kink = 0.055 * (1 if i % 2 else -1)
        middle = [(0.05, 0.0), (long * 0.42, kink), (long * 0.5, -kink * 0.8), (long, kink * 0.4)]
        for mat, wide, x, thick in (("blue", 1.25, 0.0, 0.05), ("glow_cyan", 0.5, 0.025, 0.05)):
            wides = (0.055, 0.045, 0.045, 0.004)
            line = [at(far, off + w * wide) for (far, off), w in zip(middle, wides)] + [at(far, off - w * wide) for (far, off), w in zip(reversed(middle), reversed(wides))]
            p.slab(line, thick, (x, 0, 0), plane="yz", mat=mat, bevel=0)
    p.slab(star(8, 0.21, 0.12, 22), 0.06, (0.005, 0, 0), plane="yz", mat="blue", bevel=0)
    p.ball(0.12, (0.02, 0, 0), mat="glow_cyan", seg=14, squash=(0.6, 1, 1))
    p.ball(0.085, (0.05, 0, 0), mat="glow_white", seg=12, squash=(0.6, 1, 1))


def puddle(p, mat, r, thick, seed, points=26, rough=0.2, z=0.0):
    """A splash lying on the ground, with a wavy edge that rounds over."""
    luck = Random(seed)
    waves = [(luck.uniform(0, 6), luck.uniform(0.4, 1) * rough / (1 + 0.25 * k), k) for k in (2, 3, 5, 7)]

    def far(a):
        return 1 + sum(math.sin(a * k + s) * by for s, by, k in waves) * 0.5
    verts, faces = [(0, 0, z + thick)], []
    rows = ((0.55, 1.0), (0.86, 0.85), (0.98, 0.45), (1.0, 0.0))
    for share, high in rows:
        for i in range(points):
            a = math.tau * i / points
            d = r * far(a) * share
            verts.append((math.cos(a) * d, math.sin(a) * d, z + thick * high))
    for i in range(points):
        j = (i + 1) % points
        faces.append((0, 1 + i, 1 + j))
        for k in range(len(rows) - 1):
            faces.append((1 + k * points + i, 1 + (k + 1) * points + i, 1 + (k + 1) * points + j, 1 + k * points + j))
    faces.append(tuple(1 + (len(rows) - 1) * points + i for i in reversed(range(points))))
    p._solid(verts, faces, (0, 0, 0), (0, 0, 0), mat, 0)


@model("sign_ground_acid", ground=False)
def ground_acid(m):
    # A pool of something green, spitting.
    p = m.part("it", (0, 0, -0.12))
    puddle(p, "green", 0.5, 0.05, 4, 22, rough=0.3)
    puddle(p, "acid", 0.43, 0.09, 4, 22, rough=0.3)
    for x, y, r, high, bend in ((-0.04, 0.05, 0.1, 0.46, 0.03), (0.17, -0.2, 0.085, 0.27, -0.03), (-0.22, -0.18, 0.075, 0.3, 0.03), (0.1, 0.27, 0.07, 0.25, 0.02)):
        blob(p, [(x, y, 0.03, r * 1.7), (x, y, 0.1, r * 0.75), (x + bend * 0.3, y, high * 0.6, r * 0.42), (x + bend, y + bend, high, r * 0.42), (x + bend, y + bend, high + r * 0.45, 0.004)], "acid", 7, 2)
        p.ring(r * 1.55, 0.016, (x, y, 0.085), mat="green", seg=10, sides=3)
    for x, y, z, r in ((0.02, 0.1, 0.63, 0.05), (0.2, -0.28, 0.43, 0.036), (-0.26, -0.24, 0.47, 0.036), (-0.02, 0.36, 0.4, 0.034)):
        p.ball(r, (x, y, z), mat="acid", seg=7, squash=(1, 1, 1.25))
    for x, y, r in ((0.17, 0.05, 0.05), (0.3, 0.1, 0.036), (0.02, -0.28, 0.045), (0.31, -0.12, 0.03), (-0.26, 0.14, 0.04)):
        p.dome(r, (x, y, 0.07), mat="acid", seg=7)
    for x, y, r in ((0.32, -0.46, 0.05), (0.52, 0.14, 0.045), (-0.2, 0.52, 0.05)):
        p.ball(r, (x, y, 0.02), mat="acid", seg=8, squash=(1.2, 1, 0.5))


@model("sign_ground_fire", ground=False)
def ground_fire(m):
    # A proper bonfire of a flame, red outside and yellow in its heart.
    p = facing(m, 18)

    def flame(y, z, r, high, lean, mat, x=0.0, flat=0.6):
        blob(p, [(x, y, z - r * 0.75, r * 0.35), (x, y - lean * 0.15, z - r * 0.2, r * 0.95), (x, y - lean * 0.3, z + r * 0.45, r * 0.98), (x, y + lean * 0.5, z + high * 0.55, r * 0.55), (x, y + lean, z + high, 0.004)], mat, 10, 2, flat)
    flame(0.0, -0.18, 0.3, 0.7, 0.06, "red")
    flame(-0.2, -0.2, 0.19, 0.44, -0.09, "red", 0.02)
    flame(0.21, -0.2, 0.18, 0.5, 0.08, "red", 0.02)
    flame(0.02, -0.24, 0.26, 0.6, 0.05, "orange", 0.08)
    flame(-0.17, -0.25, 0.135, 0.3, -0.06, "orange", 0.09)
    flame(0.18, -0.25, 0.135, 0.33, 0.06, "orange", 0.09)
    flame(0.0, -0.28, 0.2, 0.42, -0.04, "yellow", 0.15)
    flame(0.01, -0.33, 0.12, 0.24, 0.03, "glow_amber", 0.24)
    for y, z, r in ((-0.24, 0.32, 0.045), (0.25, 0.4, 0.05), (0.33, 0.24, 0.03)):
        blob(p, [(0.02, y, z - r, 0.004), (0.02, y, z - r * 0.4, r * 0.75), (0.02, y + 0.01, z + r * 0.8, r * 0.5), (0.02, y + 0.025, z + r * 2.2, 0.003)], "red" if r > 0.04 else "orange", 8, 2, 0.7)


@model("sign_ground_mine", ground=False)
def ground_mine(m):
    # A land mine, old and brown.
    p = m.part("it", (0, 0, -0.1))
    p.lathe([(0, -0.18), (0.47, -0.18), (0.5, -0.15), (0.5, 0.05), (0.46, 0.09), (0, 0.09)], mat="canvas", seg=24, bevel=0.012)
    p.ring(0.495, 0.02, (0, 0, -0.13), mat="iron", seg=24, sides=5)
    p.ring(0.4, 0.026, (0, 0, 0.09), mat="iron", seg=24, sides=5)
    p.lathe([(0, 0.08), (0.31, 0.08), (0.31, 0.16), (0.28, 0.19), (0, 0.19)], mat="canvas", seg=20, bevel=0.01)
    p.ring(0.21, 0.02, (0, 0, 0.19), mat="iron", seg=18, sides=5)
    p.cyl(0.13, 0.07, (0, 0, 0.22), mat="iron", seg=16)
    p.cyl(0.07, 0.04, (0, 0, 0.27), mat="steel", seg=12)
    for (x, y, z), a in ring_of(6, 0.45, 30, 0.095):
        p.bolt(0.035, 0.035, (x, y, z), mat="steel")
    for a in (-45, 135):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.box((0.05, 0.2, 0.09), (c * 0.5, s * 0.5, -0.04), (0, 0, a), mat="iron")


@model("sign_ground_oil", ground=False)
def ground_oil(m):
    # A black slick, with colours sliding about on it.
    p = m.part("it", (0, 0, -0.03))
    puddle(p, "oil", 0.5, 0.075, 12, rough=0.32)
    for x, y, r in ((0.42, -0.36, 0.07), (-0.36, 0.42, 0.06), (0.5, 0.22, 0.05)):
        p.ball(r, (x, y, 0.015), mat="oil", seg=12, squash=(1.2, 1, 0.45))
    for r, wide, start, end, mat, x, y in ((0.27, 0.06, 150, 290, "purple", 0.0, 0.0), (0.2, 0.05, 140, 270, "blue", 0.0, 0.0), (0.24, 0.05, -40, 60, "teal", 0.02, 0.02), (0.31, 0.04, -20, 50, "purple", 0.02, 0.02), (0.13, 0.04, 200, 330, "paint_dark", 0.02, 0.0)):
        p.slab(arc(r, wide, start, end, 10, 0.4), 0.012, (x, y, 0.077), mat=mat, bevel=0)
    p.ball(0.035, (0.16, -0.26, 0.07), mat="glow_white", squash=(1.4, 0.7, 0.35), turn=(0, 0, 45), seg=10)


@model("sign_ground_smoke", ground=False)
def ground_smoke(m):
    # Dirty smoke, dark at its foot.
    p = facing(m)
    for x, y, z, r, mat in ((0.0, 0.03, 0.27, 0.21, "stone"), (0.02, -0.24, 0.17, 0.16, "stone"), (0.02, 0.28, 0.16, 0.17, "stone"), (0.05, 0.02, 0.05, 0.21, "iron"), (0.06, -0.2, -0.06, 0.16, "iron"), (0.06, 0.25, -0.06, 0.17, "stone"),
                            (0.12, 0.09, 0.15, 0.13, "stone"), (0.12, -0.06, -0.14, 0.14, "iron"), (0.1, 0.12, -0.19, 0.13, "dark"), (0.06, -0.24, -0.24, 0.12, "dark"), (0.08, -0.33, -0.34, 0.09, "dark"), (0.1, -0.06, -0.28, 0.1, "dark"), (0.04, 0.28, -0.29, 0.07, "iron"), (0.06, -0.42, -0.42, 0.05, "dark")):
        p.ball(r, (x, y, z), mat=mat, seg=12)


# ---- What a weapon does ----

def badge(m):
    """The steel plate that all four are on."""
    p = facing(m)
    line = []
    for sy, sz, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(4):
            b = math.radians(a + 30 * i)
            line.append((sy * 0.33 + math.cos(b) * 0.14, sz * 0.33 + math.sin(b) * 0.14))
    p.slab(line, 0.12, (-0.05, 0, 0), plane="yz", mat="steel", bevel=0.025)
    p.slab(scaled(line, 0.8), 0.05, (0.01, 0, 0), plane="yz", mat="gunmetal", bevel=0.008)
    p.rivets([(0.01, y, z) for y in (-0.385, 0.385) for z in (-0.385, 0.385)], 0.034, "x", "steel_dark")
    return p


@model("sign_kind_ballistic", ground=False)
def kind_ballistic(m):
    p = badge(m)
    p.lathe([(0, -0.32), (0.115, -0.32), (0.115, -0.285), (0.095, -0.265), (0.11, -0.245), (0.11, 0.08), (0.092, 0.12), (0, 0.12)], (0.09, 0, 0), mat="brass", seg=16, bevel=0.006)
    p.lathe([(0, 0.1), (0.09, 0.1), (0.09, 0.17), (0.07, 0.26), (0.035, 0.32), (0, 0.335)], (0.09, 0, 0), mat="copper", seg=16)


@model("sign_kind_chemical", ground=False)
def kind_chemical(m):
    p = badge(m)
    blob(p, [(0.06, 0, -0.29, 0.03), (0.06, 0, -0.24, 0.15), (0.06, 0, -0.1, 0.19), (0.06, 0, 0.05, 0.13), (0.06, 0, 0.2, 0.05), (0.06, 0, 0.32, 0.004)], "acid", 14, 3, 0.65)
    p.ball(0.04, (0.165, -0.07, -0.08), mat="glow_white", seg=8, squash=(0.5, 0.8, 1.5))


@model("sign_kind_energy", ground=False)
def kind_energy(m):
    p = badge(m)
    p.slab(scaled(LIGHTNING, 0.76), 0.08, (0.055, 0, 0), plane="yz", mat="blue", bevel=0.008)
    p.slab(scaled(LIGHTNING, 0.58), 0.08, (0.08, 0, 0), plane="yz", mat="glow_cyan", bevel=0.008)


@model("sign_kind_explosive", ground=False)
def kind_explosive(m):
    p = badge(m)
    luck = Random(5)
    p.slab(star(9, 0.36, 0.2, 90, luck, 0.1), 0.06, (0.05, 0, 0), plane="yz", mat="red", bevel=0)
    p.slab(star(9, 0.31, 0.19, 98, luck, 0.08), 0.06, (0.085, 0, 0), plane="yz", mat="orange", bevel=0.006)
    p.slab(star(8, 0.21, 0.12, 80), 0.05, (0.125, 0, 0), plane="yz", mat="yellow", bevel=0.006)
    p.slab(star(8, 0.12, 0.07, 90), 0.05, (0.15, 0, 0), plane="yz", mat="glow_amber", bevel=0)


@model("sign_place_any", ground=False)
def place_any(m):
    # A fastener that takes anything: a fat steel disc with a slot.
    p = m.part("it", (0, 0, -0.03), (0, 0, 0))
    p.lathe([(0, -0.13), (0.44, -0.13), (0.5, -0.09), (0.5, -0.01), (0.45, 0.02), (0.45, 0.06), (0.48, 0.09), (0.46, 0.13), (0, 0.13)], mat="steel", seg=28, bevel=0.012)
    p.ring(0.4, 0.02, (0, 0, 0.13), mat="steel_dark", seg=28, sides=6)
    p.box((0.56, 0.15, 0.03), (0, 0, 0.128), (0, 0, 62), mat="black", bevel=0.006)
    both(lambda s: p.box((0.56, 0.03, 0.03), (s * 0.09 * -math.sin(math.radians(62)), s * 0.09 * math.cos(math.radians(62)), 0.135), (0, 0, 62), mat="chrome", bevel=0.008))
    for (x, y, z), a in ring_of(16, 0.49, 0, -0.05):
        p.box((0.03, 0.05, 0.09), (x, y, z), (0, 0, a), mat="steel_dark", bevel=0.006)


# ---- What a number means ----

@model("sign_ui_armour", ground=False)
def ui_armour(m):
    # A breastplate with a slot to look through.
    p = facing(m)
    line = [(-0.36, 0.46), (0.36, 0.46), (0.46, 0.34), (0.45, 0.08), (0.27, -0.46), (0.2, -0.5), (-0.2, -0.5), (-0.27, -0.46), (-0.45, 0.08), (-0.46, 0.34)]
    p.slab(line, 0.1, (-0.03, 0, 0), plane="yz", mat="gunmetal", bevel=0.025)
    p.hull([(0.0, y * 0.83, z * 0.83) for y, z in line] + [(0.13, 0, 0.3), (0.13, 0, -0.33), (0.08, -0.22, 0.27), (0.08, 0.22, 0.27)], mat="steel", bevel=0.012)
    p.box((0.09, 0.32, 0.12), (0.08, 0, 0.27), (0, -4, 0), mat="steel_dark", bevel=0.014)
    p.box((0.04, 0.25, 0.045), (0.115, 0, 0.27), mat="glow_white", bevel=0)
    p.rivets([(0.02, s * y, z) for s in (-1, 1) for y, z in ((0.385, 0.3), (0.38, 0.06), (0.3, -0.18), (0.215, -0.42))], 0.03, "x", "chrome")


@model("sign_ui_heat", ground=False)
def ui_heat(m):
    # A thermometer that's most of the way up.
    p = facing(m)
    p.box((0.09, 0.26, 0.78), (-0.03, 0, 0.13), mat="canvas", bevel=0.035)
    p.cyl(0.215, 0.1, (-0.03, 0, -0.29), axis="x", mat="canvas", seg=22, bevel=0.03)
    p.box((0.02, 0.16, 0.66), (0.02, 0, 0.14), mat="cream", bevel=0)
    p.cyl(0.165, 0.03, (0.016, 0, -0.29), axis="x", mat="dark", seg=20, bevel=0)
    p.ball(0.135, (0.05, 0, -0.29), mat="red", seg=16)
    p.rod((0.045, 0, -0.25), (0.045, 0, 0.24), 0.042, "red", seg=10)
    p.limb((0.045, 0, 0.22), (0.045, 0, 0.42), 0.036, "white", seg=10)
    for i in range(6):
        p.box((0.014, 0.05 if i % 2 else 0.035, 0.018), (0.032, 0.06, -0.08 + i * 0.1), mat="black", bevel=0)
    p.ball(0.028, (0.165, -0.05, -0.24), mat="glow_white", seg=8)


@model("sign_ui_power", ground=False)
def ui_power(m):
    # A spark in a broken ring.
    p = facing(m)
    for start, end in ((-68, 58), (122, 248)):
        p.slab(arc(0.41, 0.11, start, end, 14), 0.1, (0, 0, -0.04), plane="yz", mat="blue", bevel=0.02)
        p.slab(arc(0.41, 0.045, start + 4, end - 4, 14), 0.04, (0.045, 0, -0.04), plane="yz", mat="glow_blue", bevel=0)
    p.slab(scaled(LIGHTNING, 1.02), 0.09, (0.02, 0, 0), plane="yz", mat="blue", bevel=0.01)
    p.slab(scaled(LIGHTNING, 0.84, (0.0, 0.0)), 0.05, (0.06, 0, 0), plane="yz", mat="glow_cyan", bevel=0.008)


@model("sign_ui_reload", ground=False)
def ui_reload(m):
    # A stopwatch.
    p = facing(m)
    at = (0, 0, -0.08)
    p.lathe([(0, -0.09), (0.36, -0.09), (0.4, -0.04), (0.4, 0.03), (0.37, 0.075), (0.315, 0.075), (0.31, 0.03), (0, 0.03)], at, axis="x", mat="steel", seg=28, bevel=0.012)
    p.cyl(0.312, 0.02, (0.03, 0, -0.08), axis="x", mat="cream", seg=26, bevel=0)
    for (y, z, _), a in ring_of(12, 0.255):
        big = round(a) % 90 == 0
        p.box((0.012, 0.075 if big else 0.045, 0.032 if big else 0.02), (0.045, y, z - 0.08), (a, 0, 0), mat="wood_dark" if big else "black", bevel=0)
    p.beam((0.055, 0.03, -0.15), (0.055, -0.0 + 0.14, 0.1), (0.035, 0.016), "red", 0)
    p.beam((0.05, 0, -0.08), (0.05, -0.12, -0.02), (0.035, 0.016), "black", 0)
    p.cyl(0.036, 0.04, (0.055, 0.0, -0.08), axis="x", mat="brass", seg=10)
    p.cyl(0.06, 0.1, (0, 0, 0.34), mat="brass", seg=12)
    p.cyl(0.075, 0.05, (0, 0, 0.385), mat="steel", seg=12)
    p.ring(0.1, 0.022, (0, 0, 0.44), axis="x", mat="steel", seg=18, sides=6)
    for s in (-1, 1):
        a = math.radians(90 - s * 38)
        c, z = math.cos(a), math.sin(a)
        p.rod((0, c * 0.38, z * 0.38 - 0.08), (0, c * 0.47, z * 0.47 - 0.08), 0.032, "brass", seg=8)
        p.rod((0, c * 0.46, z * 0.46 - 0.08), (0, c * 0.51, z * 0.51 - 0.08), 0.05, "steel", seg=10, bevel=0.008)


@model("sign_ui_speed", ground=False)
def ui_speed(m):
    # A fat green arrow, getting on with it.
    p = facing(m)
    line = [(-0.5, -0.17), (0.04, -0.17), (0.04, -0.36), (0.5, 0.0), (0.04, 0.36), (0.04, 0.17), (-0.5, 0.17)]
    p.slab(line, 0.14, (-0.02, 0, 0), plane="yz", mat="green", bevel=0.03)
    for i, y in enumerate((-0.4, -0.25, -0.1)):
        p.slab([(y - 0.05, 0.115), (y + 0.015, 0.115), (y + 0.085, 0), (y + 0.015, -0.115), (y - 0.05, -0.115), (y + 0.02, 0)], 0.03, (0.055, 0, 0), plane="yz", mat="leaf_light" if i < 2 else "acid", bevel=0.005)
    p.slab([(0.1, -0.2), (0.38, 0.0), (0.1, 0.2)], 0.03, (0.055, 0, 0), plane="yz", mat="acid", bevel=0.006)


@model("sign_ui_tag", ground=False)
def ui_tag(m):
    # A paper label on a loop of string, with something long-winded written on it.
    p = m.part("it", turn=(-14, -30, -45))
    # The sheet curls towards you at its foot.
    rows = [(0.0, 0.34), (0.0, 0.1), (0.0, -0.12), (0.015, -0.28), (0.06, -0.37), (0.13, -0.41), (0.19, -0.37), (0.2, -0.31)]
    verts, faces = [], []
    for i, (x, z) in enumerate(rows):
        wide = 0.27
        for back in (0, 1):
            nx = -0.022 * back * (1 if i < 5 else 0.2)
            nz = 0.022 * back * (0 if i < 3 else 0.6 if i < 5 else 1)
            verts += [(x + nx, -wide, z + nz), (x + nx, wide, z + nz)]
    for i in range(len(rows) - 1):
        a, b = i * 4, (i + 1) * 4
        faces += [(a + 1, a, b, b + 1), (a + 2, a + 3, b + 3, b + 2), (a, a + 2, b + 2, b), (a + 3, a + 1, b + 1, b + 3)]
    e = (len(rows) - 1) * 4
    faces += [(0, 1, 3, 2), (e + 1, e, e + 2, e + 3)]
    p._solid(verts, faces, (0, 0, 0), (0, 0, 0), "cream", 0)
    p.slab([(-0.27, 0.335), (0.27, 0.335), (0.27, 0.36), (0.15, 0.49), (-0.15, 0.49), (-0.27, 0.36)], 0.024, (-0.011, 0, 0), plane="yz", mat="cream", bevel=0.004)
    p.ring(0.05, 0.018, (0.005, 0, 0.4), axis="x", mat="brass", seg=14, sides=6)
    p.cyl(0.036, 0.034, (-0.008, 0, 0.4), axis="x", mat="black", seg=10, bevel=0)
    p.pipe([(0.0, 0, 0.4), (0.07, 0.03, 0.47), (0.04, 0.12, 0.62), (0.0, 0.2, 0.7), (-0.05, 0.12, 0.68), (-0.05, 0.02, 0.52)], 0.019, "rope", 6, 4, closed=True)
    luck = Random(2)
    for i in range(6):
        z, far = 0.26 - i * 0.082, -0.21
        while far < 0.17:
            long = min(luck.uniform(0.06, 0.16), 0.21 - far)
            p.box((0.01, long, 0.03), (0.003, far + long / 2, z), mat="wood_dark" if i else "red", bevel=0)
            far += long + 0.03


@model("sign_ui_target", ground=False)
def ui_target(m):
    # A target on three legs, with an arrow in the middle of it.
    p = facing(m, 22)
    at = 0.07
    for r, mat, x in ((0.42, "cream", 0.0), (0.335, "blue", 0.018), (0.24, "cream", 0.036), (0.16, "red", 0.054), (0.075, "yellow", 0.072)):
        p.cyl(r, 0.07, (x, 0, at), axis="x", mat=mat, seg=28 if r > 0.2 else 20, bevel=0.008)
    p.ring(0.42, 0.028, (0, 0, at), axis="x", mat="wood", seg=28, sides=6)
    both(lambda s: p.beam((-0.05, s * 0.18, -0.2), (0.02, s * 0.33, -0.52), (0.075, 0.075), "wood_dark", 0.01))
    p.beam((-0.06, 0, 0.0), (-0.32, 0, -0.5), (0.07, 0.07), "wood_dark", 0.01)
    p.beam((0.0, -0.24, -0.33), (0.0, 0.24, -0.33), (0.05, 0.05), "wood_dark", 0.008)
    a, b = Vector((0.1, 0.015, at + 0.01)), Vector((0.34, 0.3, at + 0.32))
    p.rod(a, b, 0.021, "wood", seg=8)
    way = (b - a).normalized()
    p.rod(a - way * 0.02, a + way * 0.07, 0.034, "steel", r2=0.03, seg=8)
    for i in range(3):
        turn = math.radians(120 * i + 30)
        side = way.orthogonal().normalized()
        out = side * math.cos(turn) + way.cross(side) * math.sin(turn)
        p.hull([b - way * 0.13 + out * 0.01, b - way * 0.08 + out * 0.085, b + way * 0.05 + out * 0.085, b + way * 0.01 + out * 0.01] + [q + way.cross(out) * 0.012 for q in (b - way * 0.13 + out * 0.01, b - way * 0.08 + out * 0.085, b + way * 0.05 + out * 0.085, b + way * 0.01 + out * 0.01)], mat="red" if i else "white", bevel=0)


@model("sign_ui_weight", ground=False)
def ui_weight(m):
    # A kettle weight.
    p = facing(m, 24)
    p.ball(0.36, (0, 0, -0.13), mat="gunmetal", seg=24, squash=(0.92, 1, 0.94))
    p.cyl(0.24, 0.08, (0, 0, -0.45), mat="gunmetal", seg=20)
    p.pipe([(0, -0.2, 0.1), (0, -0.25, 0.27), (0, -0.2, 0.42), (0, 0, 0.45), (0, 0.2, 0.42), (0, 0.25, 0.27), (0, 0.2, 0.1)], 0.066, "gunmetal", 12, 4)
    p.cyl(0.19, 0.05, (0.31, 0, -0.13), axis="x", mat="steel_dark", seg=22, bevel=0.012)
    p.ring(0.175, 0.024, (0.335, 0, -0.13), axis="x", mat="steel", seg=22, sides=6)
    # How heavy? Ten.
    p.box((0.03, 0.045, 0.17), (0.345, -0.075, -0.13), mat="cream", bevel=0.005)
    p.slab(arc(0.062, 0.042, 0, 359.9, 12), 0.03, (0.345, 0.05, -0.13), plane="yz", mat="cream", bevel=0)


@model("sign_ui_weld", ground=False)
def ui_weld(m):
    # A welder's mask, turned a bit, and the sparks he's looking at.
    p = m.part("it", (0, 0, 0.03), (0, -8, -28))
    # The mask: a bent plate that comes to a chin.
    p.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.24, 0.2, 0.36), (0.12, 0.31, 0.38), (-0.2, 0.34, 0.34), (0.27, 0.21, -0.1), (0.13, 0.33, -0.12), (-0.2, 0.34, -0.1), (0.22, 0.13, -0.4), (0.1, 0.22, -0.4), (-0.08, 0.24, -0.33), (0.1, 0.2, 0.46), (-0.16, 0.22, 0.45))], mat="steel_dark", bevel=0.025)
    p.box((0.08, 0.42, 0.26), (0.265, 0, 0.15), (0, -2, 0), mat="steel", bevel=0.018)
    p.box((0.06, 0.33, 0.17), (0.3, 0, 0.15), (0, -2, 0), mat="black", bevel=0.006)
    p.box((0.02, 0.29, 0.13), (0.328, 0, 0.15), (0, -2, 0), mat="glass_dark", bevel=0)
    p.box((0.012, 0.08, 0.13), (0.336, -0.07, 0.15), (0, -2, 0), mat="glass", bevel=0)
    p.rivets([(0.31, s * 0.185, z) for s in (-1, 1) for z in (0.05, 0.25)], 0.018, "x", "chrome")
    for i in range(3):
        p.box((0.03, 0.22 - i * 0.03, 0.022), (0.262 - i * 0.012, 0, -0.17 - i * 0.06), (0, 10, 0), mat="black", bevel=0)
    for s in (-1, 1):
        p.cyl(0.1, 0.09, (-0.1, s * 0.36, 0.16), axis="y", mat="steel", seg=14)
        p.cyl(0.055, 0.12, (-0.1, s * 0.37, 0.16), axis="y", mat="rust", seg=8)
    # The sparks.
    q = m.part("sparks", (0.4, 0.12, -0.3), (0, -30, -45))
    luck = Random(3)
    q.slab(star(9, 0.2, 0.07, 90, luck, 0.2), 0.03, plane="yz", mat="glow_orange", bevel=0)
    q.slab(star(8, 0.13, 0.055, 75, luck, 0.1), 0.03, (0.025, 0, 0), plane="yz", mat="glow_amber", bevel=0)
    q.ball(0.055, (0.04, 0, 0), mat="glow_white", seg=10)
    for i in range(9):
        a, far = math.radians(i * 40 + luck.uniform(-14, 14)), luck.uniform(0.21, 0.31)
        c, s = math.cos(a), math.sin(a)
        q.beam((0.02, c * far, s * far), (0.02, c * (far + 0.05), s * (far + 0.05)), (0.022, 0.022), "glow_amber", 0)
