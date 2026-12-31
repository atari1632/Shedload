"""Things buried in the sides of the map: bones, ruins, treasure and old jokes. 0 is the middle of each, and it faces +X.

They sit in a hollow in the cut, and are seen from the front and a bit above. Nobody sees their backs."""
import math
from random import Random

from kit import both, model
from mathutils import Matrix, Vector


# ---- Helpers ----

def put(p, make, at=(0, 0, 0), turn=(0, 0, 0), size=1.0):
    """Runs `make` on a spare part, and puts what it made here: moved, turned (X first, then Y, then Z) and scaled."""
    base = Matrix.Translation(Vector(at))
    for i, axis in ((2, "Z"), (1, "Y"), (0, "X")):
        base = base @ Matrix.Rotation(math.radians(turn[i]), 4, axis)
    p._placed(make, base @ Matrix.Scale(size, 4))


def fit(m, wide, high, deep=1.0, slim=1.0):
    """Puts the middle of the model's box at 0, and makes it as big as fits in a size along Y and Z. If it's too deep
    then, it's flattened along X, as a carving is. `slim` makes it narrower first."""
    p = m.root
    low, top = [min(v[i] for v in p.verts) for i in range(3)], [max(v[i] for v in p.verts) for i in range(3)]
    mid = Vector([(a + b) / 2 for a, b in zip(low, top)])
    by = min(wide / (top[1] - low[1]) / slim, high / (top[2] - low[2]))
    flat = min(1.0, deep / ((top[0] - low[0]) * by))
    p.verts = [Vector(((v.x - mid.x) * by * flat, (v.y - mid.y) * by * slim, (v.z - mid.z) * by)) for v in p.verts]
    p.normals = [[Vector((n.x / flat, n.y / slim, n.z)).normalized() for n in f] for f in p.normals]


def chunk(p, points, mat="bone", x=0.0, bevel=None):
    """A solid seen from its side. `points` are (y, z, half as thick as it is there), and it's as thick on both sides of `x`."""
    p.hull([(x + s * w, y, z) for y, z, w in points for s in (-1, 1)], mat=mat, bevel=bevel)


def spike(p, a, b, r, mat="bone", seg=5):
    """A tooth, a horn or a claw, with its point at b."""
    a, b = Vector(a), Vector(b)
    p.lathe([(0, 0), (r, 0), (0, (b - a).length)], a, axis=b - a, mat=mat, seg=seg)


def bone(p, points, r, mat="bone", r2=None, seg=6, smooth=1):
    """A bone, a finger or a sleeve through some points, with flat ends that are hidden in whatever is there."""
    p.pipe(points, r, mat, seg, smooth, r2=r2)


def along(points, count):
    """`count` points spread evenly along a smooth curve through some others."""
    spots = [Vector(q) for q in points]
    spots = [spots[0] * 2 - spots[1]] + spots + [spots[-1] * 2 - spots[-2]]
    line = []
    for a, b, c, d in zip(spots, spots[1:], spots[2:], spots[3:]):
        line += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (i / 12 for i in range(12))]
    line.append(spots[-2])
    far = [0.0]
    for a, b in zip(line, line[1:]):
        far.append(far[-1] + (b - a).length)
    out, i = [], 0
    for k in range(count):
        want = far[-1] * k / (count - 1)
        while i < len(far) - 2 and far[i + 1] < want:
            i += 1
        out.append(line[i].lerp(line[i + 1], (want - far[i]) / max(far[i + 1] - far[i], 1e-9)))
    return out


def lump(p, at, r, seed, mat="earth", count=14, bevel=0):
    """A clod of earth or a rock. `r` is its radius along x, y and z."""
    luck = Random(seed)
    points = []
    for i in range(count):
        z = 1 - 2 * (i + 0.5) / count
        a = i * 2.39996 + luck.uniform(-0.3, 0.3)
        q = math.sqrt(1 - z * z)
        by = luck.uniform(0.84, 1.06)
        points.append((math.cos(a) * q * r[0] * by, math.sin(a) * q * r[1] * by, z * r[2] * by))
    p.hull(points, at, mat=mat, bevel=bevel)


def skull(p, jaw=12):
    """Somebody's skull, about 0.3 tall. It faces +X, and 0 is its middle."""
    p.ball(0.135, (-0.02, 0, 0.045), mat="bone", squash=(1.08, 0.94, 0.95), seg=11)
    p.hull([(0.02, -0.1, 0.03), (0.02, 0.1, 0.03), (0.125, -0.07, 0.03), (0.125, 0.07, 0.03), (0.13, -0.055, -0.075), (0.13, 0.055, -0.075), (0.0, -0.08, -0.07), (0.0, 0.08, -0.07)], mat="bone", bevel=0.01)
    for s in (-1, 1):
        p.ball(0.04, (0.118, s * 0.05, 0.015), mat="black", squash=(0.6, 1, 1.05), seg=7)
    p.hull([(0.137, 0, -0.018), (0.137, -0.018, -0.05), (0.137, 0.018, -0.05), (0.1, 0, -0.035)], mat="black", bevel=0)

    def chin(q):
        q.box((0.13, 0.12, 0.035), (0.065, 0, -0.03), mat="bone", bevel=0.008, taper=(1, 1.1))
        for i in range(4):
            q.box((0.014, 0.021, 0.026), (0.125, -0.041 + i * 0.027, -0.004), mat="white", bevel=0)
    put(p, chin, (0, 0, -0.085), (0, jaw, 0))
    for i in range(5):
        p.box((0.014, 0.019, 0.026), (0.128, -0.046 + i * 0.023, -0.083), mat="white", bevel=0)


# ---- Bones ----

@model("prop_buried_rex", ground=False)
def rex(m):
    # He lies on his side as he fell, with his neck and his tail pulled up.
    line = along([(0, -0.98, 0.5), (0, -0.76, 0.3), (0, -0.42, 0.27), (0, 0.05, 0.36), (0, 0.45, 0.25), (0, 0.85, 0.04), (0, 1.25, 0.0), (0, 1.58, 0.24), (0, 1.7, 0.62)], 29)
    for i, (a, b) in enumerate(zip(line, line[1:])):
        t = i / 27
        wide = 0.12 + 0.05 * min(t / 0.25, 1) if t < 0.5 else 0.17 - 0.12 * (t - 0.5) / 0.5
        m.beam(a, a.lerp(b, 0.82), (wide, wide), "bone", bevel=wide * 0.2)
        way = (b - a).normalized()
        up = Vector((0, -way.z, way.y))
        long = wide * (1.25 if t < 0.62 else 0.95)
        mid = a.lerp(b, 0.4)
        m.beam(mid, mid + up * long + way * 0.03, (wide * 0.38, wide * 0.5), "bone", bevel=0, taper=(0.8, 0.75))
    m.pipe(line[::2] + [line[-1]], 0.035, "bone", 5, smooth=1, r2=0.015)
    # Ribs, all the way round.
    for i in range(7):
        q = line[6].lerp(line[14], i / 6.6)
        long = (0.5, 0.6, 0.66, 0.67, 0.62, 0.53, 0.4)[i]
        y, z = q.y, q.z
        m.pipe([(0.04, y, z), (0.27, y + 0.02, z - 0.12), (0.31, y + 0.01, z - long * 0.55), (0.14, y - 0.07, z - long)], 0.04, "bone", 6, smooth=2, r2=0.024)
        m.pipe([(-0.04, y, z), (-0.27, y + 0.02, z - 0.12), (-0.28, y + 0.01, z - long * 0.55), (-0.1, y - 0.07, z - long)], 0.036, "bone", 4, smooth=1, r2=0.024)

    def head(p):
        # 0 is where the jaws meet at the back, and the nose points along -Y.
        chunk(p, [(-0.1, 0.03, 0.12), (-0.86, 0.02, 0.09), (-0.9, 0.14, 0.08), (-0.6, 0.15, 0.12), (-0.12, 0.12, 0.14)], bevel=0.02)
        chunk(p, [(-0.72, 0.1, 0.1), (-0.9, 0.05, 0.08), (-0.98, 0.09, 0.05), (-0.98, 0.24, 0.05), (-0.88, 0.33, 0.07), (-0.72, 0.36, 0.09)], bevel=0.025)
        chunk(p, [(-0.84, 0.35, 0.07), (-0.84, 0.26, 0.09), (-0.36, 0.44, 0.09), (-0.38, 0.34, 0.12)], bevel=0.02)
        chunk(p, [(-0.52, 0.1, 0.12), (-0.41, 0.1, 0.13), (-0.44, 0.4, 0.1), (-0.34, 0.4, 0.12)], bevel=0.02)
        chunk(p, [(-0.46, 0.42, 0.14), (-0.42, 0.5, 0.11), (-0.08, 0.5, 0.13), (-0.03, 0.38, 0.17), (-0.34, 0.37, 0.18)], bevel=0.025)
        chunk(p, [(-0.2, 0.42, 0.16), (0.0, 0.44, 0.15), (0.05, 0.0, 0.13), (-0.1, 0.0, 0.14)], bevel=0.025)
        chunk(p, [(-0.1, 0.08, 0.07), (-0.8, 0.08, 0.05), (-0.8, 0.28, 0.05), (-0.1, 0.42, 0.07)], "black", bevel=0)
        for i, long in enumerate((0.1, 0.13, 0.18, 0.2, 0.18, 0.15, 0.12)):
            y = -0.93 + i * 0.105
            spike(p, (0.07 + min(i, 3) * 0.008, y, 0.05), (0.085, y + 0.035, 0.04 - long), 0.042, "white")
            if i % 2:
                spike(p, (-0.07, y, 0.05), (-0.08, y + 0.03, 0.04 - long), 0.04, "white", 4)

        def jaw(q):
            chunk(q, [(0.04, 0.04, 0.12), (0.04, -0.1, 0.1), (-0.2, 0.05, 0.12), (-0.3, -0.14, 0.09)], bevel=0.02)
            chunk(q, [(-0.12, 0.03, 0.11), (-0.12, -0.13, 0.09), (-0.8, -0.1, 0.06), (-0.88, -0.01, 0.05), (-0.86, 0.04, 0.06)], bevel=0.025)
            for i, long in enumerate((0.11, 0.14, 0.14, 0.13, 0.11, 0.09)):
                y = -0.82 + i * 0.105
                spike(q, (0.055, y, 0.0), (0.06, y + 0.02, 0.03 + long), 0.036, "white")
        put(p, jaw, (0, 0, -0.05), (25, 0, 0))
    put(m, head, (0.06, -0.86, 0.42), (-7, 0, 6))
    # Hips, and one leg in front of the other.
    chunk(m, [(0.12, 0.42, 0.08), (0.3, 0.5, 0.05), (0.62, 0.36, 0.05), (0.66, 0.2, 0.06), (0.4, 0.08, 0.13), (0.2, 0.2, 0.12)], x=0.07, bevel=0.03)
    m.limb((0.12, 0.34, 0.15), (0.14, 0.12, -0.25), 0.055, "bone", 0.075, seg=7)
    m.limb((-0.05, 0.5, 0.15), (-0.08, 0.78, -0.14), 0.05, "bone", 0.035, seg=6)
    for x, knots, thick in ((0.24, [(0.42, 0.14), (0.16, -0.24), (0.54, -0.55), (0.34, -0.8)], 1.0), (-0.2, [(0.42, 0.1), (0.52, -0.32), (0.98, -0.5), (0.9, -0.78)], 0.85)):
        (ay, az), (by, bz), (cy, cz), (dy, dz) = knots
        m.limb((x * 0.6, ay, az), (x + 0.04, by, bz), 0.08 * thick, "bone", 0.09 * thick, seg=8)
        m.limb((x + 0.04, by, bz), (x + 0.04, cy, cz), 0.075 * thick, "bone", 0.055 * thick, seg=7)
        m.limb((x + 0.04, cy, cz), (x + 0.04, dy, dz), 0.065 * thick, "bone", 0.055 * thick, seg=7)
        for k, (dx, far) in enumerate(((0.12, -0.16), (0.03, -0.25), (-0.07, -0.18))):
            q = (x + 0.04 + dx, dy + far, dz - 0.07)
            m.limb((x + 0.04, dy, dz), q, 0.045 * thick, "bone", 0.035 * thick, seg=5)
            spike(m, q, (q[0] + 0.01, q[1] - 0.12, q[2] - 0.035), 0.04 * thick, "bone", 4)
    # The arms everybody laughs at.
    m.beam((0.2, -0.36, 0.3), (0.24, -0.62, 0.0), (0.04, 0.11), "bone", bevel=0.01, taper=(1, 0.8))
    m.limb((0.26, -0.6, 0.02), (0.31, -0.55, -0.17), 0.038, "bone", 0.032, seg=6)
    m.limb((0.31, -0.55, -0.17), (0.34, -0.71, -0.23), 0.032, "bone", 0.026, seg=6)
    for z in (-0.02, -0.075):
        spike(m, (0.34, -0.7, -0.23), (0.36, -0.81, -0.24 + z), 0.03, "bone", 4)
    # What he's stuck in.
    lump(m, (-0.2, 0.2, -0.84), (0.2, 0.5, 0.12), 3)
    lump(m, (-0.22, 1.2, -0.12), (0.16, 0.4, 0.13), 4)
    fit(m, 3.6, 1.9)


@model("prop_buried_horns", ground=False)
def horns(m):
    def head(p):
        # The frill, like a dish behind the face, with knobs round its rim.
        tilt = Vector((1, 0, 0.42)).normalized()
        middle = Vector((-0.1, 0, 0.12))
        side, up = Vector((0, 1, 0)), Vector((-tilt.z, 0, tilt.x))
        p.lathe([(0, -0.06), (0.4, -0.03), (0.6, 0.03), (0.62, 0.075), (0.56, 0.1), (0.42, 0.045), (0.2, 0.03), (0, 0.03)], middle, axis=tilt, mat="bone", seg=22)
        for i in range(13):
            if i == 9:
                continue      # One has come off.
            a = math.radians(-38 + i * 21.3)
            out = side * math.cos(a) + up * math.sin(a)
            spike(p, middle + out * 0.57 + tilt * 0.055, middle + out * 0.73 + tilt * 0.08, 0.085, "cream", 5)
        for s in (-1, 1):
            q = middle + side * s * 0.31 + up * 0.2 + tilt * 0.045
            p.lathe([(0, 0), (0.13, 0), (0.1, 0.02), (0, 0.02)], q, axis=tilt + side * -s * 0.18, mat="canvas", seg=9)
            p.beam(middle + side * s * 0.1 + up * 0.06 + tilt * 0.04, middle + side * s * 0.52 + up * 0.03 + tilt * 0.08, (0.05, 0.06), "bone", bevel=0.015)
        p.beam(middle + tilt * 0.03, middle + up * 0.56 + tilt * 0.085, (0.07, 0.06), "bone", bevel=0.015, taper=(0.6, 0.6))
        # The face.
        p.hull([(-0.05, s * 0.24, 0.2) for s in (-1, 1)] + [(-0.05, s * 0.23, -0.2) for s in (-1, 1)] + [(0.3, s * 0.18, 0.19) for s in (-1, 1)] + [(0.32, s * 0.15, -0.2) for s in (-1, 1)] + [(0.56, s * 0.09, 0.09) for s in (-1, 1)] + [(0.56, s * 0.08, -0.17) for s in (-1, 1)], mat="bone", bevel=0.03)
        p.hull([(0.5, -0.085, 0.09), (0.5, 0.085, 0.09), (0.5, -0.085, -0.16), (0.5, 0.085, -0.16), (0.68, -0.04, 0.02), (0.68, 0.04, 0.02), (0.76, -0.02, -0.16), (0.76, 0.02, -0.16), (0.76, 0, -0.27), (0.7, 0, -0.27)], mat="cream", bevel=0.015)
        p.hull([(x, s * w, z) for s in (-1, 1) for x, w, z in ((0.0, 0.17, -0.24), (0.0, 0.14, -0.38), (0.45, 0.08, -0.25), (0.45, 0.07, -0.35), (0.66, 0.02, -0.3))], mat="bone", bevel=0.015)

        def cheek(s):
            p.hull([(0.02, s * 0.2, 0.0), (0.22, s * 0.18, 0.0), (0.02, s * 0.2, -0.16), (0.22, s * 0.16, -0.16), (0.06, s * 0.4, -0.24), (0.1, s * 0.36, -0.28)], mat="bone", bevel=0.015)
            p.ball(0.075, (0.2, s * 0.17, 0.085), mat="black", squash=(1, 0.7, 1), seg=9)
            p.ring(0.082, 0.028, (0.2, s * 0.195, 0.085), axis=(0.15, s, 0.1), mat="bone", seg=10, sides=4)
            p.ball(0.045, (0.52, s * 0.075, -0.01), mat="black", squash=(1.2, 0.7, 0.9), seg=7)
            p.pipe([(0.1, s * 0.14, 0.16), (0.26, s * 0.22, 0.36), (0.44, s * 0.29, 0.58), (0.68, s * 0.27, 0.78)], 0.1, "white", 8, smooth=2, r2=0.012)
            p.ring(0.1, 0.03, (0.12, s * 0.15, 0.19), axis=(0.5, s * 0.2, 0.7), mat="bone", seg=10, sides=4)
        both(cheek)
        spike(p, (0.46, 0, 0.09), (0.6, 0, 0.36), 0.085, "white", 8)
    put(m, head, turn=(0, 8, -32))
    lump(m, (-0.05, 0.05, -0.42), (0.3, 0.5, 0.1), 5)
    fit(m, 1.4, 1.2)


@model("prop_buried_ark", ground=False)
def ark(m):
    # The chest is as the old book has it: poles through rings at its feet, and a blue cloth that has slipped off one end.
    wide, deep = 0.98, 0.5
    m.box((deep, wide, 0.4), (0, 0, -0.3), mat="gold", bevel=0.015)
    m.box((deep + 0.08, wide + 0.08, 0.07), (0, 0, -0.51), mat="brass", bevel=0.018)
    m.box((deep + 0.05, wide + 0.05, 0.05), (0, 0, -0.13), mat="brass", bevel=0.015)
    # The light that gets out.
    m.box((deep + 0.06, wide + 0.06, 0.04), (0, 0, -0.09), mat="glow_amber", bevel=0)

    def lid(p):
        p.box((deep + 0.08, wide + 0.08, 0.06), (0, 0, 0), mat="gold", bevel=0.018)
        p.box((deep - 0.04, wide - 0.04, 0.05), (0, 0, 0.04), mat="brass", bevel=0.015)
        for i in range(9):
            p.box((0.03, 0.055, 0.03), (deep / 2 + 0.04, -0.48 + i * 0.12, 0.0), mat="brass", bevel=0.007)

        def angel(s):
            # They kneel at the ends and face each other. y is s times how far out.
            p.hull([(x, s * y, z) for x, y, z in ((-0.12, 0.48, 0.05), (0.12, 0.48, 0.05), (-0.12, 0.22, 0.05), (0.12, 0.22, 0.05), (-0.11, 0.24, 0.13), (0.11, 0.24, 0.13), (-0.08, 0.46, 0.17), (0.08, 0.46, 0.17))], mat="gold", bevel=0.02)
            p.hull([(x, s * y, z) for x, y, z in ((-0.1, 0.48, 0.12), (0.1, 0.48, 0.12), (-0.09, 0.32, 0.12), (0.09, 0.32, 0.12), (-0.12, 0.46, 0.42), (0.12, 0.46, 0.42), (-0.1, 0.34, 0.42), (0.1, 0.34, 0.42), (-0.05, 0.4, 0.49), (0.05, 0.4, 0.49))], mat="gold", bevel=0.02)
            p.ball(0.1, (0, s * 0.39, 0.57), (s * 22, 0, 0), "gold", (0.9, 0.92, 1.1), seg=10)
            p.ring(0.105, 0.02, (0, s * 0.405, 0.6), (s * 24, 0, 0), mat="brass", seg=10, sides=4)
            for x in (-0.1, 0.1):
                p.beam((x, s * 0.36, 0.34), (x * 0.6, s * 0.17, 0.24), (0.055, 0.055), "gold", bevel=0.012, taper=(0.8, 0.8))
            # Wings, swept forwards from their shoulders until they meet: long feathers, and short ones over them.
            for x in (0.14, -0.14):
                long = [(0.4, 0.22), (0.45, 0.33), (0.41, 0.42), (0.3, 0.47), (0.2, 0.55), (0.012, 0.74), (0.02, 0.6), (0.07, 0.585), (0.055, 0.47), (0.13, 0.46), (0.12, 0.355), (0.2, 0.36), (0.2, 0.265), (0.29, 0.28)]
                p.slab([(s * y, z) for y, z in long], 0.045, (x, 0, 0), (0, x * -40, 0), "yz", "gold", 0.007)
                if x > 0:
                    short = [(0.4, 0.25), (0.42, 0.33), (0.38, 0.4), (0.29, 0.44), (0.2, 0.5), (0.13, 0.55), (0.15, 0.47), (0.21, 0.45), (0.2, 0.38), (0.27, 0.375), (0.265, 0.305), (0.33, 0.315)]
                    p.slab([(s * y, z) for y, z in short], 0.035, (x + 0.032, 0, 0), (0, x * -40, 0), "yz", "brass", 0.007)
        both(angel)
    put(m, lid, (0, 0, -0.035), (1.2, 0, 0))
    # Panels on the front.
    for y in (-0.32, 0, 0.32):
        m.box((0.03, 0.26, 0.25), (deep / 2, y, -0.31), mat="brass", bevel=0.01)
        m.box((0.03, 0.19, 0.18), (deep / 2 + 0.008, y, -0.31), mat="gold", bevel=0.01)
        m.box((0.02, 0.075, 0.075), (deep / 2 + 0.025, y, -0.31), (45, 0, 0), "brass", bevel=0.006)
    # The cloth that used to cover it, over the front pole.
    for i, (long, x) in enumerate(((0.2, 0.0), (0.27, 0.02), (0.23, 0.0), (0.3, 0.025), (0.22, 0.005))):
        y = -0.21 + i * 0.075
        m.hull([(deep / 2 + 0.02, y - 0.045, -0.06), (deep / 2 + 0.02, y + 0.045, -0.06), (deep / 2 + 0.07 + x, y, -0.05), (deep / 2 + 0.09 + x, y - 0.045, -0.09 - long), (deep / 2 + 0.09 + x, y + 0.045, -0.07 - long), (deep / 2 + 0.13 + x, y + 0.01, -0.1 - long)], mat="cloth_blue", bevel=0)
    m.beam((deep / 2 + 0.03, -0.27, -0.055), (deep / 2 + 0.03, 0.15, -0.045), (0.09, 0.05), "cloth_blue", bevel=0.012)
    # The poles go through rings at its feet.
    for x in (deep / 2 + 0.1, -deep / 2 - 0.1):
        m.rod((x, -0.8, -0.46), (x, 0.8, -0.46), 0.04, "gold", seg=8)
        for y in (-0.79, 0.79):
            m.ball(0.06, (x, y, -0.46), mat="brass", seg=7)
        if x > 0:
            for y in (-0.42, 0.42):
                m.ring(0.058, 0.02, (x, y, -0.46), axis="y", mat="brass", seg=10, sides=5)
                m.box((0.09, 0.05, 0.05), (x - 0.07, y, -0.46), mat="brass", bevel=0.01)
    fit(m, 1.6, 1.2)


@model("prop_buried_moai", ground=False)
def moai(m):
    def tall(p, rows, mat="stone", bevel=0.03):
        """A solid with a square section at each height: (z, half its width, back, front)."""
        p.hull([(x, s * w, z) for z, w, a, b in rows for s in (-1, 1) for x in (a, b)], mat=mat, bevel=bevel)
    # The body nobody expected.
    tall(m, [(-1.15, 0.34, -0.2, 0.16), (-0.7, 0.36, -0.22, 0.24), (-0.45, 0.35, -0.22, 0.22)])
    tall(m, [(-0.5, 0.35, -0.22, 0.22), (-0.1, 0.41, -0.22, 0.2), (0.02, 0.36, -0.2, 0.16), (0.1, 0.22, -0.16, 0.1)])
    m.ball(0.2, (0.13, 0, -0.68), mat="stone", squash=(0.75, 1.15, 1.0), seg=12)
    m.ball(0.025, (0.29, 0, -0.62), mat="iron", seg=6)
    for s in (-1, 1):
        m.ball(0.17, (0.15, s * 0.16, -0.21), mat="stone", squash=(0.5, 1, 0.72), seg=10)

    def arm(s):
        m.beam((0.02, s * 0.41, -0.02), (0.05, s * 0.415, -0.56), (0.17, 0.12), "stone", bevel=0.03, taper=(0.9, 0.9))
        m.beam((0.06, s * 0.41, -0.5), (0.2, s * 0.32, -0.83), (0.13, 0.12), "stone", bevel=0.03)
        for k in range(4):
            m.beam((0.22, s * 0.35, -0.76 - k * 0.055), (0.31 - k * 0.012, s * 0.045, -0.78 - k * 0.045), (0.045, 0.05), "concrete", bevel=0.012)
    both(arm)
    m.box((0.1, 0.72, 0.07), (0.16, 0, -1.03), mat="concrete", bevel=0.02)
    # The head.
    tall(m, [(0.05, 0.2, -0.14, 0.2), (0.2, 0.27, -0.18, 0.28), (0.55, 0.28, -0.2, 0.2), (0.62, 0.26, -0.2, 0.18)])
    tall(m, [(0.55, 0.27, -0.2, 0.18), (0.8, 0.28, -0.2, 0.17), (1.08, 0.25, -0.16, 0.12), (1.13, 0.2, -0.12, 0.07)])
    tall(m, [(0.04, 0.16, 0.05, 0.27), (0.13, 0.2, 0.05, 0.34), (0.22, 0.18, 0.05, 0.31)], bevel=0.025)
    m.box((0.2, 0.56, 0.12), (0.17, 0, 0.84), (0, 10, 0), "stone", bevel=0.03)
    for s in (-1, 1):
        m.box((0.05, 0.16, 0.1), (0.182, s * 0.145, 0.735), (0, 0, s * 6), "dark", bevel=0)
        m.hull([(0.15, s * 0.05, 0.66), (0.15, s * 0.24, 0.66), (0.24, s * 0.08, 0.6), (0.21, s * 0.23, 0.6), (0.15, s * 0.06, 0.3), (0.15, s * 0.22, 0.36)], mat="stone", bevel=0.02)
        m.box((0.14, 0.06, 0.46), (-0.02, s * 0.295, 0.6), (s * -2, 0, 0), "stone", bevel=0.02)
        m.box((0.16, 0.075, 0.12), (-0.02, s * 0.305, 0.38), mat="stone", bevel=0.025)
    m.hull([(0.18, -0.05, 0.86), (0.18, 0.05, 0.86), (0.27, -0.035, 0.84), (0.27, 0.035, 0.84), (0.2, -0.1, 0.4), (0.2, 0.1, 0.4), (0.42, -0.085, 0.42), (0.42, 0.085, 0.42), (0.38, -0.06, 0.5), (0.38, 0.06, 0.5)], mat="stone", bevel=0.02)
    for z, x in ((0.315, 0.3), (0.245, 0.31)):
        m.box((0.1, 0.27, 0.05), (x, 0, z), mat="stone", bevel=0.018)
    m.box((0.08, 0.24, 0.03), (0.3, 0, 0.28), mat="dark", bevel=0)
    # Grass on his head, which used to be all anybody saw of him.
    lump(m, (-0.03, 0, 1.13), (0.17, 0.24, 0.06), 6, "moss")
    lump(m, (0.0, 0.36, 0.03), (0.14, 0.1, 0.05), 7, "moss", 10)
    fit(m, 0.95, 2.3)


@model("prop_buried_liberty", ground=False)
def liberty(m):
    def statue(p):
        # Shoulders, and the folds of what she wears.
        p.hull([(x, y, z) for x, y, z in ((-0.2, -0.5, -0.95), (0.27, -0.45, -0.95), (-0.2, 0.55, -0.95), (0.27, 0.5, -0.95), (-0.18, -0.48, -0.55), (0.2, -0.42, -0.6), (-0.18, 0.5, -0.55), (0.2, 0.44, -0.6), (-0.13, -0.2, -0.36), (0.1, -0.18, -0.38), (-0.13, 0.2, -0.36), (0.1, 0.18, -0.38))], mat="teal", bevel=0.03)
        for k in range(6):
            y = 0.44 - k * 0.1
            p.pipe([(0.02, y * 0.8 + 0.06, -0.4 - 0.03 * k), (0.25, y * 0.8 - 0.06, -0.62 - 0.02 * k), (0.3, y - 0.22, -0.97)], 0.052, "teal", 5, smooth=2)
        p.pipe([(-0.1, -0.24, -0.4), (0.17, -0.18, -0.55), (0.22, 0.1, -0.62), (0.1, 0.34, -0.5)], 0.06, "teal", 6, smooth=2)
        p.cyl(0.15, 0.32, (0, 0, -0.27), mat="teal", seg=10, r2=0.135)
        # The head.
        def head(q):
            q.ball(0.3, (-0.04, 0, 0.17), mat="teal", squash=(0.95, 0.92, 1.1), seg=14)
            q.ball(0.235, (0.04, 0, 0.04), mat="teal", squash=(0.86, 0.86, 1.22), seg=14)
            q.ball(0.085, (0.165, 0, -0.165), mat="teal", squash=(0.8, 1.15, 0.8), seg=8)
            q.hull([(0.2, -0.028, 0.2), (0.2, 0.028, 0.2), (0.19, -0.052, -0.005), (0.19, 0.052, -0.005), (0.315, -0.034, 0.005), (0.315, 0.034, 0.005), (0.262, -0.02, 0.19), (0.262, 0.02, 0.19)], mat="teal", bevel=0)
            for s in (-1, 1):
                q.ball(0.062, (0.2, s * 0.092, 0.1), (s * -14, 0, 0), "dark", (0.5, 1.15, 0.62), seg=8)
                q.ball(0.042, (0.217, s * 0.09, 0.094), (s * -14, 0, 0), "teal", (0.6, 1.15, 0.62), seg=7)
                q.pipe([(0.25, s * 0.02, 0.17), (0.235, s * 0.1, 0.18), (0.165, s * 0.18, 0.115)], 0.022, "teal", 5, smooth=2)
                q.pipe([(0.2, s * 0.02, 0.4), (0.22, s * 0.16, 0.32), (0.14, s * 0.27, 0.14), (0.04, s * 0.28, -0.08)], 0.07, "teal", 6, smooth=2, r2=0.055)
                q.pipe([(0.08, s * 0.16, 0.4), (0.04, s * 0.3, 0.24), (-0.05, s * 0.32, -0.02)], 0.07, "teal", 6, smooth=2, r2=0.055)
            q.ball(0.055, (0.212, 0, -0.068), mat="teal", squash=(0.6, 1.25, 0.36), seg=8)
            q.ball(0.055, (0.204, 0, -0.106), mat="teal", squash=(0.6, 1.0, 0.4), seg=8)
            q.box((0.03, 0.12, 0.012), (0.222, 0, -0.087), mat="dark", bevel=0)

            # The crown, with its windows, and somebody still up there.
            def crown(c):
                c.lathe([(0.2, -0.02), (0.295, -0.02), (0.325, 0.13), (0.345, 0.135), (0.345, 0.17), (0.3, 0.18), (0.2, 0.1)], mat="teal", seg=20)
                c.dome(0.26, (0, 0, 0.05), mat="teal", squash=(1, 1, 0.7), seg=12)
                for k in range(9):
                    a = math.radians(-76 + k * 19)
                    c.box((0.03, 0.055, 0.075), (math.cos(a) * 0.312, math.sin(a) * 0.312, 0.055), (0, 0, math.degrees(a)), "glow_amber" if k == 6 else "dark", bevel=0)
                for k in range(7):
                    a = math.radians(-81 + k * 27)
                    way = Vector((0.12, math.sin(a), math.cos(a)))
                    far = 0.4 if k == 5 else 0.68      # One has snapped.
                    c.rod(Vector((0.08, 0, 0.1)) + way * 0.2, Vector((0.08, 0, 0.1)) + way * far, 0.055, "teal", 0.035 if k == 5 else 0.012, 5)
            put(q, crown, (-0.03, 0, 0.36), (0, -14, 0))
        put(p, head, (0, 0.03, 0.02), size=1.25)
        # The arm that holds the torch.
        p.limb((-0.02, -0.4, -0.55), (0.04, -0.66, -0.12), 0.18, "teal", 0.14, seg=10)
        for k in range(3):
            p.pipe([(0.12 - k * 0.09, -0.56 - k * 0.03, -0.02 - k * 0.02), (0.15 - k * 0.1, -0.44 - k * 0.05, -0.32), (0.15 - k * 0.08, -0.4 - k * 0.09, -0.7)], 0.055, "teal", 5, smooth=2, r2=0.03)
        p.limb((0.04, -0.66, -0.12), (0.05, -0.68, 0.42), 0.115, "teal", 0.08, seg=9)
        p.ring(0.118, 0.035, (0.04, -0.665, -0.02), mat="teal", seg=12, sides=5)
        p.ball(0.095, (0.05, -0.68, 0.5), mat="teal", squash=(1, 0.95, 1.1), seg=8)
        for k in range(4):
            p.limb((0.13, -0.75, 0.45 + k * 0.038), (0.14, -0.62, 0.46 + k * 0.038), 0.024, "teal", seg=5)
        p.lathe([(0, 0.32), (0.035, 0.34), (0.07, 0.66), (0.17, 0.74), (0.19, 0.77), (0.19, 0.83), (0.15, 0.84), (0.15, 0.79), (0, 0.79)], (0.05, -0.68, 0), mat="teal", seg=12)
        p.lathe([(0, 0.78), (0.09, 0.8), (0.1, 0.88), (0, 0.9)], (0.05, -0.68, 0), mat="brass", seg=10)
        p.lathe([(0, 0.86), (0.085, 0.92), (0.1, 0.99), (0.06, 1.1), (0, 1.24)], (0.05, -0.68, 0), mat="glow_amber", seg=7)
        for a in (20, 140, 260):
            q = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            spike(p, Vector((0.05, -0.68, 0.88)) + q * 0.07, Vector((0.05, -0.68, 1.12)) + q * 0.12, 0.05, "gold", 5)
    put(m, statue, turn=(-17, -20, 0))
    for x, y, z, a, b, c, seed in ((0.25, -0.75, -0.9, 0.3, 0.35, 0.2, 11), (0.42, -0.2, -0.95, 0.24, 0.4, 0.17, 12), (0.4, 0.3, -0.98, 0.24, 0.36, 0.15, 13), (0.2, 0.62, -0.9, 0.3, 0.34, 0.2, 14), (0.25, 0.98, -1.0, 0.24, 0.26, 0.12, 15)):
        lump(m, (x, y, z), (a, b, c), seed, count=18)
    fit(m, 2.2, 2.2)


@model("prop_buried_worm", ground=False)
def worm(m):
    def body(p):
        # Fat rings, one behind another, and each a bit lower.
        for k, (x, r, z) in enumerate(((-0.19, 0.76, 0), (-0.35, 0.8, -0.01), (-0.51, 0.79, -0.03))):
            p.lathe([(0, -0.09), (r * 0.86, -0.09), (r, -0.03), (r, 0.03), (r * 0.86, 0.09), (0, 0.09)], (x, 0, z), axis="x", mat="leather" if k % 2 == 0 else "skin", seg=20)
        # The lips, and the way down.
        p.lathe([(0.6, -0.12), (0.7, -0.12), (0.78, 0.02), (0.76, 0.15), (0.66, 0.21), (0.55, 0.14), (0.5, -0.02)], axis="x", mat="skin", seg=22)
        p.lathe([(0.6, 0.17), (0.52, 0.12), (0.45, 0.02), (0.4, 0.01)], axis="x", mat="pink", seg=20)
        p.lathe([(0.41, 0.015), (0.34, -0.055), (0.29, -0.06)], axis="x", mat="red", seg=20)
        p.lathe([(0.3, -0.055), (0.2, -0.085), (0, -0.095)], axis="x", mat="black", seg=14)
        for count, r, x, long, thick, inwards in ((15, 0.575, 0.15, 0.27, 0.068, 0.95), (12, 0.425, 0.02, 0.17, 0.05, 0.9), (9, 0.3, -0.05, 0.12, 0.038, 0.9)):
            for i in range(count):
                a = math.tau * (i + 0.5 * (count % 2)) / count
                out = Vector((0, math.cos(a), math.sin(a)))
                way = (Vector((1, 0, 0)) * 0.75 - out * inwards).normalized()
                if (count, i) == (15, 4):
                    long_ = long * 0.35      # A broken one.
                else:
                    long_ = long * (1.15 if i % 2 else 0.9)
                spike(p, out * r + Vector((x - 0.02, 0, 0)), out * r + Vector((x, 0, 0)) + way * long_, thick, "bone", 5)
        # Plates like a crab's round the outside, and bristles between them.
        for i in range(11):
            a = math.tau * i / 11 + 0.12
            out = Vector((0, math.cos(a), math.sin(a)))
            side = Vector((0, -math.sin(a), math.cos(a)))
            q = out * 0.735 + Vector((0.02, 0, 0))
            p.hull([q + side * s * 0.13 + out * h + Vector((x, 0, 0)) for s in (-1, 1) for x, h in ((-0.12, 0.0), (-0.12, 0.06), (0.06, 0.05))] + [q + out * 0.05 + Vector((0.17, 0, 0)), q + Vector((0.12, 0, 0))], mat="earth", bevel=0.012)
    put(m, body, turn=(0, -16, 0))
    for y, z, r, seed in ((-0.6, -0.6, 0.18, 21), (0.56, -0.62, 0.2, 22), (0.0, -0.76, 0.18, 23), (0.7, 0.42, 0.12, 24)):
        lump(m, (0.0, y, z), (r, r * 1.2, r * 0.7), seed, "stone" if seed == 24 else "earth")
    fit(m, 1.7, 1.7)


@model("prop_buried_sword", ground=False)
def sword(m):
    # The rock, in three lumps, with moss on its shoulders.
    lump(m, (0, 0, -0.42), (0.36, 0.4, 0.27), 31, "stone", 18, 0.02)
    lump(m, (0.02, 0.02, -0.2), (0.25, 0.27, 0.17), 32, "stone", 16, 0.018)
    lump(m, (0.14, -0.22, -0.47), (0.24, 0.2, 0.19), 33, "stone", 14, 0.018)
    lump(m, (-0.03, 0.21, -0.17), (0.16, 0.12, 0.05), 34, "moss", 12)
    lump(m, (0.16, -0.27, -0.29), (0.14, 0.12, 0.04), 35, "moss", 12)

    def blade(p):
        # 0 is where it goes in.
        p.hull([(0.0, -0.075, -0.1), (0.0, 0.075, -0.1), (0.0, -0.085, 0.5), (0.0, 0.085, 0.5), (0.03, 0, -0.1), (0.03, 0, 0.5), (-0.03, 0, -0.1), (-0.03, 0, 0.5)], mat="chrome", bevel=0)
        p.beam((0.026, 0, -0.05), (0.026, 0, 0.42), (0.02, 0.026), "steel", bevel=0)
        # The guard, with ends that turn down.
        p.box((0.1, 0.36, 0.07), (0, 0, 0.51), mat="gold", bevel=0.018)
        for s in (-1, 1):
            p.beam((0, s * 0.16, 0.515), (0, s * 0.27, 0.465), (0.085, 0.065), "gold", bevel=0.015)
            p.ball(0.052, (0, s * 0.275, 0.46), mat="gold", seg=8)
        p.box((0.11, 0.12, 0.1), (0, 0, 0.51), mat="gold", bevel=0.02)
        p.ball(0.04, (0.055, 0, 0.51), mat="red", squash=(0.6, 1, 1), seg=8)
        # The grip and the pommel.
        p.cyl(0.036, 0.22, (0, 0, 0.65), mat="cloth_blue", seg=8)
        for z in (0.585, 0.63, 0.675, 0.72):
            p.ring(0.037, 0.011, (0, 0, z), mat="gold", seg=8, sides=4)
        p.cyl(0.075, 0.055, (0, 0, 0.815), axis="x", mat="gold", seg=12, bevel=0.012)
        p.ball(0.036, (0.03, 0, 0.815), mat="red", squash=(0.6, 1, 1), seg=7)
        # The light it stands in, and the cracks that it comes out of.
        p.lathe([(0, -0.03), (0.115, -0.03), (0.09, 0.0), (0, 0.008)], mat="glow_cyan", seg=7)
    put(m, blade, (0.05, 0, -0.045), (-6, -4, 0))
    for way, far in (((0.75, -0.55, -0.4), 0.3), ((0.8, 0.5, -0.45), 0.27), ((1, 0.05, -0.6), 0.22)):
        q = Vector((0.07, 0, -0.045))
        spike(m, q, q + Vector(way).normalized() * far, 0.036, "glow_cyan", 4)
    fit(m, 0.8, 1.3)


@model("prop_buried_treasure", ground=False)
def treasure(m):
    luck = Random(17)
    # 0 is on the ground while it's being made. The chest is on the left, turned a little.
    m.box((0.62, 1.36, 0.06), (0, 0.02, -0.03), mat="earth", bevel=0.02)

    def chest(p):
        wide, deep, high = 0.72, 0.38, 0.28
        p.box((deep, wide, high), (0, 0, high / 2), mat="wood", bevel=0.012)
        for z in (0.09, 0.185):
            p.box((0.012, wide - 0.02, 0.012), (deep / 2, 0, z), mat="wood_dark", bevel=0)
        for y in (-0.33, -0.12, 0.12, 0.33):
            p.box((deep + 0.03, 0.055, high + 0.015), (0, y, high / 2), mat="brass", bevel=0.008)
        p.box((deep + 0.035, wide + 0.03, 0.04), (0, 0, high - 0.015), mat="brass", bevel=0.01)
        p.box((0.04, 0.13, 0.13), (deep / 2 + 0.015, 0, high - 0.05), mat="gold", bevel=0.012)
        p.box((0.02, 0.03, 0.055), (deep / 2 + 0.033, 0, high - 0.055), mat="black", bevel=0)

        def lid(q):
            # Half a barrel. Its flat side is open, and faces +X.
            r = deep / 2 + 0.01
            arc = [(-math.sin(math.pi * i / 7) * r, r - math.cos(math.pi * i / 7) * r) for i in range(8)]
            q.slab(arc, wide, plane="xz", mat="wood", bevel=0.008)
            q.box((0.01, wide - 0.07, 2 * r - 0.07), (0.003, 0, r), mat="wood_dark", bevel=0)
            for y in (-0.335, 0.335):
                q.box((0.045, 0.05, 2 * r + 0.03), (0, y, r), mat="brass", bevel=0.008)
            for z in (0.01, 2 * r - 0.01):
                q.box((0.045, wide + 0.02, 0.045), (0, 0, z), mat="brass", bevel=0.008)
        put(p, lid, (-deep / 2 + 0.01, 0, high), (0, -12, 0))
        # What's in it.
        p.ball(0.3, (0.01, 0, high - 0.03), mat="gold", squash=(0.58, 1.1, 0.52), seg=12)
        for i in range(17):
            a, r = luck.uniform(0, math.tau), math.sqrt(luck.random()) * 0.9
            x, y = math.cos(a) * r * 0.17, math.sin(a) * r * 0.32
            z = high - 0.03 + 0.156 * math.sqrt(max(0, 1 - r * r))
            p.cyl(0.048, 0.018, (x + 0.01, y, z), (luck.uniform(-35, 35), luck.uniform(0, 50), 0), mat="gold" if i % 3 else "brass", seg=8, bevel=0)
        for x, y, z, r, mat in ((0.12, -0.18, 0.345, 0.055, "red"), (0.13, 0.1, 0.36, 0.06, "green"), (0.02, -0.04, 0.42, 0.06, "blue"), (0.03, 0.22, 0.38, 0.05, "purple"), (0.15, -0.04, 0.33, 0.042, "white")):
            gem(p, (x, y, z), r, mat)
    put(m, chest, (-0.05, -0.29, 0), (0, 0, 7))
    # What fell out.
    for i in range(13):
        x, y = luck.uniform(0.16, 0.3), luck.uniform(-0.62, 0.12)
        m.cyl(0.046, 0.018, (x, y, 0.012 + 0.012 * (i % 3)), (luck.uniform(-14, 14), luck.uniform(-10, 30), 0), mat="gold" if i % 3 else "brass", seg=8, bevel=0)
    gem(m, (0.27, -0.12, 0.04), 0.045, "red")
    gem(m, (0.25, -0.45, 0.04), 0.045, "green")

    def pirate(p):
        # 0 is what he sits on. He leans on his chest, to -Y.
        hip, neck = Vector((0, 0.02, 0.09)), Vector((0.0, -0.1, 0.47))
        p.pipe([hip, (-0.03, -0.02, 0.27), neck, (0.02, -0.13, 0.54)], 0.03, "bone", 6, smooth=2)
        p.hull([(-0.05, -0.1, 0.12), (-0.05, 0.14, 0.12), (0.06, -0.08, 0.13), (0.06, 0.12, 0.13), (0.02, -0.05, 0.03), (0.02, 0.09, 0.03)], mat="bone", bevel=0.015)
        for i, w in enumerate((0.12, 0.145, 0.15, 0.13)):
            q = hip.lerp(neck, 0.88 - i * 0.17)
            p.ring(w * 0.86, 0.02, q + Vector((0.055, 0, -0.01)), (14, 14, 0), mat="bone", seg=10, sides=4)
        # His belt outlived his trousers.
        p.box((0.16, 0.29, 0.05), (0.015, 0.02, 0.14), (3, 0, 0), "leather", bevel=0.01)
        p.box((0.025, 0.085, 0.075), (0.1, 0.015, 0.14), mat="gold", bevel=0.008)
        p.beam((0.0, -0.27, 0.45), (0.0, 0.09, 0.48), (0.05, 0.045), "bone", bevel=0.012)
        # One arm along the chest, and one up with the bottle.
        bone(p, [(0, -0.26, 0.45), (0.1, -0.42, 0.37), (0.2, -0.57, 0.33)], 0.034, r2=0.024)
        p.ball(0.04, (0.1, -0.42, 0.37), mat="bone", seg=6)
        for k in range(3):
            bone(p, [(0.19, -0.56, 0.335), (0.25, -0.62 + k * 0.04, 0.29)], 0.018, seg=5)
        bone(p, [(0, 0.1, 0.46), (0.1, 0.27, 0.32), (0.2, 0.28, 0.45)], 0.034, r2=0.024)
        p.ball(0.04, (0.1, 0.27, 0.32), mat="bone", seg=6)

        def bottle(q):
            q.lathe([(0, -0.14), (0.062, -0.14), (0.065, 0.04), (0.026, 0.1), (0.024, 0.18), (0, 0.18)], mat="green", seg=10)
            q.cyl(0.067, 0.08, (0, 0, -0.04), mat="cream", seg=10, bevel=0)
            q.cyl(0.02, 0.04, (0, 0, 0.19), mat="cardboard", seg=6, bevel=0)
        put(p, bottle, (0.23, 0.28, 0.47), (24, 0, 0))
        for k in range(3):
            bone(p, [(0.21, 0.22, 0.42 + k * 0.035), (0.3, 0.27, 0.43 + k * 0.035)], 0.018, seg=5)
        # One leg out in front, and one drawn up.
        for hip_, knee, ankle in (((0.02, -0.05, 0.08), (0.22, -0.04, 0.27), (0.27, -0.02, 0.06)), ((0.02, 0.1, 0.07), (0.17, 0.3, 0.08), (0.24, 0.44, 0.06))):
            bone(p, [hip_, knee, ankle], 0.038, r2=0.03)
            p.ball(0.046, knee, mat="bone", seg=6)
        for y, x, turn in ((-0.02, 0.29, 0), (0.46, 0.25, 40)):
            p.box((0.15, 0.08, 0.05), (x + 0.03, y, 0.025), (0, 0, turn), "leather", bevel=0.012)
            p.cyl(0.045, 0.09, (x - 0.02, y, 0.065), mat="leather", seg=8)

        def head(q):
            skull(q, 18)
            # The hat: turned up at the front, with a gold edge.
            q.dome(0.15, (-0.02, 0, 0.09), mat="black", squash=(1, 1, 0.75), seg=10)
            brim = [(-0.3, 0.05), (-0.2, 0.045), (0, 0.06), (0.2, 0.045), (0.3, 0.05), (0.22, 0.17), (0.1, 0.25), (0, 0.27), (-0.1, 0.25), (-0.22, 0.17)]
            q.slab(brim, 0.035, (0.13, 0, 0.02), (0, -12, 0), "yz", "gold", 0.006)
            q.slab([(y * 0.88, 0.075 + (z - 0.05) * 0.8) for y, z in brim], 0.035, (0.142, 0, 0.015), (0, -12, 0), "yz", "black", 0.005)
            q.slab(brim, 0.03, (-0.14, 0, 0.02), (0, 12, 0), "yz", "black", 0)
            q.ball(0.038, (0.118, 0, 0.175), mat="white", squash=(0.7, 1, 1), seg=7)
            for s in (-1, 1):
                q.beam((0.135, s * -0.06, 0.1), (0.125, s * 0.06, 0.135), (0.018, 0.018), "white", bevel=0)
            # His patch.
            q.box((0.02, 0.085, 0.085), (0.145, 0.052, 0.01), (0, 0, 12), "red", bevel=0.005)
            q.beam((0.14, 0.06, 0.05), (0.13, -0.1, 0.092), (0.016, 0.016), "red", bevel=0)
        put(p, head, (0.07, -0.14, 0.66), (14, -8, 4), 1.15)
    put(m, pirate, (0.02, 0.33, 0))
    fit(m, 1.4, 0.95)


def gem(p, at, r, mat):
    """A cut stone."""
    p.lathe([(0, -r), (r, 0), (r * 0.6, r * 0.5), (0, r * 0.5)], at, (15, 25, 0), mat=mat, seg=6)


@model("prop_buried_mummy", ground=False)
def mummy(m):
    half = [(0, 1.8), (0.15, 1.77), (0.25, 1.68), (0.29, 1.5), (0.28, 1.33), (0.38, 1.22), (0.41, 1.05), (0.36, 0.7), (0.28, 0.32), (0.27, 0.14), (0.31, 0.1), (0.31, 0)]

    def shape(by=1.0, by_z=1.0):
        line = [(y * by, 0.9 + (z - 0.9) * by_z) for y, z in half]
        return line + [(-y, z) for y, z in reversed(line) if y > 0]
    # The box, open, and the dark in it.
    m.slab(shape(), 0.26, (-0.13, 0, 0), plane="yz", mat="brass", bevel=0.014)
    m.slab(shape(0.84, 0.94), 0.02, (0.0, 0, 0), plane="yz", mat="black", bevel=0)

    def lid(p):
        # 0 is the middle of its foot, at the back of it.
        p.slab(shape(0.97, 0.99), 0.12, (0.06, 0, 0), plane="yz", mat="gold", bevel=0.02)
        rows = [(0.03, 0.27, 0.05), (0.16, 0.2, 0.07), (0.4, 0.24, 0.1), (0.72, 0.31, 0.13), (1.02, 0.36, 0.14), (1.2, 0.32, 0.1)]
        for i, ((za, wa, da), (zb, wb, db)) in enumerate(zip(rows, rows[1:])):
            p.hull([(x, s * w, z) for s in (-1, 1) for z, w, d in ((za, wa, da), (zb, wb, db)) for x, w in ((0.1, w), (0.1 + d, w * 0.6))], mat="gold", bevel=0.012)
        # Bands across the legs, and a stripe down them.
        for i, z in enumerate((0.2, 0.34, 0.48, 0.62)):
            w, d = 0.2 + (z - 0.16) * 0.2, 0.075 + (z - 0.16) * 0.1
            p.hull([(x, s * y, z + h) for s in (-1, 1) for h in (-0.026, 0.026) for x, y in ((0.11, w + 0.025), (0.118 + d, w * 0.62))], mat="blue" if i % 2 == 0 else "red", bevel=0)
        p.beam((0.178, 0, 0.06), (0.248, 0, 0.7), (0.03, 0.075), "blue", bevel=0.006)
        for z in (0.27, 0.41, 0.55):
            p.box((0.03, 0.05, 0.05), (0.19 + (z - 0.06) * 0.11, 0, z), (45, -6, 0), "gold", bevel=0.005)
        # A collar in rings, and the crossed arms.
        for w, z, x, mat in ((0.33, 1.13, 0.185, "blue"), (0.27, 1.17, 0.2, "red"), (0.21, 1.21, 0.215, "gold")):
            p.dome(w, (x - 0.09, 0, z), mat=mat, squash=(0.42, 1, 1), axis="-z", seg=12)
        for s in (-1, 1):
            p.limb((0.17, s * 0.31, 0.98), (0.25, s * 0.2, 0.8), 0.062, "gold", 0.055, seg=7)
            p.limb((0.25, s * 0.2, 0.8), (0.29 + s * 0.02, s * -0.12, 0.93), 0.055, "gold", 0.05, seg=7)
            p.ball(0.06, (0.3 + s * 0.02, s * -0.14, 0.94), mat="gold", seg=7)
        # The crook and the flail.
        p.pipe([(0.34, -0.1, 0.8), (0.345, -0.17, 1.0), (0.3, -0.23, 1.17), (0.27, -0.3, 1.2), (0.26, -0.32, 1.12)], 0.022, "blue", 6, smooth=2)
        p.beam((0.31, 0.1, 0.8), (0.29, 0.22, 1.14), (0.036, 0.036), "blue", bevel=0.006)
        for k in range(3):
            p.beam((0.29, 0.22, 1.14), (0.26, 0.27 + k * 0.035, 0.98 + k * 0.03), (0.022, 0.024), "red", bevel=0)
        # The headdress: stripes round the face, and two tails of it down the front.
        for i in range(9):
            z = 1.24 + i * 0.062
            w = (0.3, 0.32, 0.325, 0.32, 0.305, 0.285, 0.255, 0.21, 0.15)[i]
            d = (0.1, 0.12, 0.14, 0.15, 0.155, 0.155, 0.145, 0.12, 0.08)[i]
            p.hull([(x, s * y, z + h) for s in (-1, 1) for h in (-0.0315, 0.0315) for x, y in ((0.08, w), (0.12 + d * 0.5, w * 0.95), (0.12 + d, w * 0.6))], mat="blue" if i % 2 == 0 else "gold", bevel=0)
        for s in (-1, 1):
            for i in range(5):
                p.box((0.1, 0.13, 0.054), (0.2 - i * 0.002, s * (0.235 - i * 0.008), 1.215 - i * 0.055), (0, 6, 0), "gold" if i % 2 == 0 else "blue", bevel=0)
        # His face.
        p.ball(0.185, (0.2, 0, 1.46), mat="gold", squash=(0.75, 0.88, 1.18), seg=14)
        p.box((0.1, 0.36, 0.05), (0.265, 0, 1.655), (0, -14, 0), "gold", bevel=0.014)
        for s in (-1, 1):
            p.box((0.03, 0.12, 0.052), (0.317, s * 0.076, 1.5), (s * -10, 0, s * 20), "black", bevel=0)
            p.box((0.03, 0.08, 0.03), (0.324, s * 0.072, 1.5), (s * -10, 0, s * 20), "white", bevel=0)
            p.box((0.03, 0.036, 0.034), (0.33, s * 0.07, 1.5), (0, 0, s * 20), "black", bevel=0)
            p.box((0.03, 0.13, 0.024), (0.318, s * 0.076, 1.566), (s * -18, 0, s * 20), "blue", bevel=0)
        p.hull([(0.32, -0.016, 1.55), (0.32, 0.016, 1.55), (0.31, -0.034, 1.42), (0.31, 0.034, 1.42), (0.375, -0.02, 1.43), (0.375, 0.02, 1.43)], mat="gold", bevel=0.006)
        p.box((0.03, 0.09, 0.028), (0.327, 0, 1.372), mat="red", bevel=0.007)
        p.hull([(0.29, -0.034, 1.28), (0.29, 0.034, 1.28), (0.36, -0.034, 1.28), (0.36, 0.034, 1.28), (0.3, -0.045, 1.04), (0.3, 0.045, 1.04), (0.38, -0.045, 1.03), (0.38, 0.045, 1.03)], mat="blue", bevel=0.01)
        # The snake on his brow.
        p.pipe([(0.31, 0, 1.64), (0.36, 0, 1.69), (0.33, 0, 1.75), (0.37, 0, 1.8)], 0.028, "gold", 6, smooth=2, r2=0.02)
    put(m, lid, (0.03, -0.1, 0.0), (3.5, 0, -7))
    # Who has it open. His wrist comes out of the dark, and his fingers hold the edge.
    bone(m, [(-0.05, 0.17, 0.6), (0.03, 0.28, 0.7), (0.1, 0.38, 0.82), (0.17, 0.375, 0.88)], 0.06, "cream", 0.066, 8, 2)
    m.ball(0.092, (0.17, 0.37, 0.885), mat="cream", squash=(0.8, 0.7, 1.25), seg=9)
    for k in range(4):
        z = 0.795 + k * 0.062
        bone(m, [(0.17, 0.385, z), (0.29, 0.36, z + 0.008), (0.318, 0.27, z + 0.012), (0.3, 0.17 + 0.014 * abs(k - 1.5), z + 0.01)], 0.036, "cream", 0.029, 6, 2)
        m.beam((0.336, 0.3, z - 0.02), (0.338, 0.3, z + 0.04), (0.03, 0.02), "canvas", bevel=0)
    for t in (0.25, 0.5, 0.75, 1.0):
        q = Vector((-0.03, 0.2, 0.62)).lerp(Vector((0.1, 0.37, 0.8)), t)
        m.ring(0.056, 0.014, q, axis=(0.15, 0.17, 0.18 + 0.1 * math.sin(t * 9)), mat="canvas", seg=8, sides=4)
    m.pipe([(0.12, 0.39, 0.77), (0.17, 0.41, 0.66), (0.14, 0.4, 0.55), (0.18, 0.41, 0.44)], 0.022, "cream", 4, smooth=2, r2=0.016)
    # And his eyes.
    for z in (1.38,):
        for y in (0.185, 0.245):
            m.ball(0.017, (0.015, y, z), mat="glow_green", seg=6)
    fit(m, 0.85, 1.8, slim=0.86)


# ---- Jokes ----

@model("prop_buried_duck", ground=False)
def duck(m):
    def bird(p):
        # It faces +X. The body is one smooth egg with a tail that turns up.
        p.ball(0.5, (0, 0, 0), mat="yellow", squash=(1.12, 0.86, 0.72), seg=22)
        p.pipe([(-0.25, 0, 0.0), (-0.48, 0, 0.12), (-0.62, 0, 0.32), (-0.64, 0, 0.42)], 0.26, "yellow", 10, smooth=3, r2=0.03)
        p.ball(0.3, (0.26, 0, 0.28), mat="yellow", squash=(1, 0.95, 0.8), seg=14)
        p.ball(0.34, (0.3, 0, 0.62), mat="yellow", squash=(1, 0.97, 0.95), seg=20)
        # The beak, a little open.
        p.hull([(0.55, s * y, z) for s in (-1, 1) for y, z in ((0.14, 0.6), (0.09, 0.68))] + [(0.76, s * 0.12, 0.605) for s in (-1, 1)] + [(0.84, s * 0.07, 0.63) for s in (-1, 1)] + [(0.74, s * 0.06, 0.665) for s in (-1, 1)], mat="orange", bevel=0.02)
        p.hull([(0.55, s * y, z) for s in (-1, 1) for y, z in ((0.12, 0.57), (0.1, 0.5))] + [(0.73, s * 0.1, 0.545) for s in (-1, 1)] + [(0.78, s * 0.05, 0.54) for s in (-1, 1)] + [(0.7, s * 0.06, 0.51) for s in (-1, 1)], mat="orange", bevel=0.018)
        p.box((0.15, 0.2, 0.05), (0.62, 0, 0.58), mat="red", bevel=0)

        def side(s):
            p.ball(0.082, (0.55, s * 0.155, 0.735), mat="black", squash=(0.7, 0.8, 1.15), seg=10)
            p.ball(0.03, (0.607, s * 0.165, 0.775), mat="white", seg=6)
            # A wing in three feathers.
            for x, z, long, r in ((-0.05, 0.1, 0.3, 0.17), (-0.08, 0.0, 0.25, 0.15), (-0.08, -0.09, 0.19, 0.12)):
                p.ball(r, (x, s * 0.385, z), (s * 10, 14, s * 4), "yellow", (long / r, 0.42, 0.62), seg=10)
        both(side)
    put(m, bird, turn=(-9, -8, -52))
    # The earth it's coming out of.
    for x, y, z, r, seed in ((0.12, -0.42, -0.28, 0.2, 41), (0.3, -0.1, -0.33, 0.2, 42), (0.25, 0.25, -0.31, 0.2, 45), (0.03, 0.46, -0.25, 0.22, 43)):
        lump(m, (x, y, z), (r, r * 1.3, r * 0.6), seed, count=16)
    fit(m, 1.3, 1.2)


def bricks(p, y0, y1, z0, z1, holes, luck, x=0.0, high=0.082, long=0.19, ragged=0.0):
    """A front of bricks, with pale mortar behind, that leaves out `holes`: (y, y, z, z)."""
    n = round((z1 - z0) / high)
    for i in range(n):
        low = z0 + (z1 - z0) * i / n
        mid = low + (z1 - z0) / n / 2
        spans, start = [], y0 + luck.uniform(0, ragged)
        for a, b, c, d in sorted(h for h in holes if h[2] < mid < h[3]):
            spans.append((start, a))
            start = b
        spans.append((start, y1 - luck.uniform(0, ragged)))
        for a, b in spans:
            y = a
            at = y0 - (long / 2 if i % 2 else long)
            while at < b:
                end = min(at + long, b)
                y = max(at, a)
                if end - y > 0.035:
                    mat = luck.choice(("rust", "rust", "rust", "copper", "rust_dark"))
                    if luck.random() > 0.015:
                        p.box((0.05, end - y - 0.016, (z1 - z0) / n - 0.016), (x + luck.uniform(-0.006, 0.006), (y + end) / 2, mid), mat=mat, bevel=0)
                at += long


@model("prop_buried_house", ground=False)
def house(m):
    luck = Random(23)

    def front(p):
        # y -0.62 to 0.62, and 0 is the pavement.
        w, top = 0.62, 1.12
        door = (0.2, 0.47, 0.0, 0.56)
        windows = [(-0.48, -0.08, 0.17, 0.53), (-0.45, -0.13, 0.71, 1.02), (0.17, 0.49, 0.71, 1.02)]
        p.box((0.36, 2 * w - 0.05, top), (-0.2, 0, top / 2), mat="concrete", bevel=0)
        bricks(p, -w, w, 0.0, top, [door] + windows, luck, ragged=0.07)
        p.box((0.06, 2 * w - 0.02, 0.045), (0.025, 0, 0.63), mat="cream", bevel=0.01)
        for i, (a, b, c, d) in enumerate(windows):
            y, z, wide, high = (a + b) / 2, (c + d) / 2, b - a, d - c
            lit = i == 2
            p.box((0.02, wide, high), (0.0, y, z), mat="glow_amber" if lit else "glass_dark", bevel=0)
            for s in (-1, 1):
                p.box((0.05, 0.035, high), (0.015, y + s * (wide / 2 - 0.017), z), mat="white", bevel=0.005)
                p.box((0.05, wide, 0.035), (0.015, y, z + s * (high / 2 - 0.017)), mat="white", bevel=0.005)
            p.box((0.05, wide, 0.03), (0.018, y, z), mat="white", bevel=0.005)
            p.box((0.03, 0.02, high), (0.015, y, z), mat="white", bevel=0)
            p.box((0.11, wide + 0.08, 0.04), (0.035, y, c - 0.015), mat="concrete", bevel=0.01)
            p.box((0.075, wide + 0.1, 0.075), (0.012, y, d + 0.033), mat="cream", bevel=0.01, taper=(1, 1.06))
            if lit:      # Somebody has curtains.
                for s in (-1, 1):
                    p.hull([(x, y + s * q, z + h) for x in (0.008, 0.022) for q, h in ((0.135, 0.14), (0.05, 0.14), (0.135, -0.14), (0.105, -0.14))], mat="red", bevel=0)
        # The door.
        y = (door[0] + door[1]) / 2
        p.box((0.04, 0.27, 0.56), (0.0, y, 0.28), mat="white", bevel=0)
        p.box((0.04, 0.2, 0.43), (0.016, y, 0.225), mat="green", bevel=0.006)
        for a in (-0.045, 0.045):
            for z, h in ((0.13, 0.13), (0.33, 0.15)):
                p.box((0.02, 0.062, h), (0.036, y + a, z), mat="green", bevel=0.007)
        p.box((0.02, 0.07, 0.022), (0.042, y, 0.232), mat="gold", bevel=0)
        p.ball(0.018, (0.055, y + 0.078, 0.24), mat="gold", seg=6)
        p.box((0.02, 0.2, 0.07), (0.016, y, 0.49), mat="glass_dark", bevel=0)
        p.box((0.1, 0.36, 0.05), (0.04, y, 0.59), mat="cream", bevel=0.01)
        p.box((0.16, 0.34, 0.06), (0.07, y, 0.0), mat="concrete", bevel=0.012)
        # The roof, short of a few slates.
        p.box((0.11, 2 * w + 0.02, 0.05), (0.015, 0, top + 0.01), mat="white", bevel=0.01)

        def roof(q):
            q.box((0.56, 2 * w - 0.02, 0.03), (0.28, 0, 0.02), mat="wood_dark", bevel=0)
            for i in range(4):
                for k in range(8):
                    if (i, k) in ((0, 1), (1, 1), (1, 2), (0, 6)):
                        continue
                    y = -w + 0.065 + k * 0.155 + (0.03 if i % 2 else 0)
                    q.box((0.17, 0.146, 0.022), (0.07 + i * 0.135, y, -0.012), (0, -6, luck.uniform(-2, 2)), luck.choice(("slate", "slate", "steel_dark")), bevel=0)
        put(p, roof, (0.09, 0, top + 0.03), (0, -138, 0))
        p.box((0.06, 2 * w, 0.05), (-0.34, 0, top + 0.41), mat="copper", bevel=0.012)
        # The chimney and its pots.
        def stack(q):
            q.box((0.2, 0.3, 0.52), (0, 0, 0), mat="concrete", bevel=0)
            for i in range(6):
                for k in range(2):
                    q.box((0.22, 0.142, 0.07), (0, -0.075 + k * 0.15 + (0.012 if i % 2 else -0.012), -0.21 + i * 0.084), mat=luck.choice(("rust", "rust", "copper")), bevel=0)
            q.box((0.27, 0.37, 0.05), (0, 0, 0.28), mat="concrete", bevel=0.01)
            for y, h, lean in ((-0.11, 0.17, 0), (0, 0.13, 0), (0.115, 0.17, 9)):
                q.tube(0.05, h, 0.014, (0, y, 0.3 + h / 2), (lean, 0, 0), mat="copper", r2=0.042, seg=8, bevel=0)
        put(p, stack, (-0.2, -0.4, top + 0.33))

    def box(p):
        # A telephone box, 0 at its foot.
        w, h = 0.3, 0.72
        p.box((w + 0.04, w + 0.04, 0.06), (0, 0, 0.03), mat="red", bevel=0.008)
        p.box((w - 0.05, w - 0.05, h), (0, 0, h / 2), mat="glass", bevel=0)
        for x in (-1, 1):
            for y in (-1, 1):
                p.box((0.045, 0.045, h), (x * (w / 2 - 0.02), y * (w / 2 - 0.02), h / 2), mat="red", bevel=0.008)
        for z, t in ((0.1, 0.09), (h - 0.03, 0.05)):
            p.box((w - 0.01, w - 0.01, t), (0, 0, z), mat="red", bevel=0.008)
        for i in range(4):
            p.box((w - 0.03, w - 0.03, 0.018), (0, 0, 0.235 + i * 0.1), mat="red", bevel=0)
        for y in (-0.05, 0.05):
            p.box((0.02, 0.018, h - 0.1), (w / 2 - 0.02, y, h / 2), mat="red", bevel=0)
            p.box((0.018, 0.02, h - 0.1), (y, w / 2 - 0.02, h / 2), mat="red", bevel=0)
        p.box((w + 0.05, w + 0.05, 0.1), (0, 0, h + 0.03), mat="red", bevel=0.012)
        p.box((0.02, w - 0.05, 0.05), (w / 2 + 0.02, 0, h + 0.03), mat="white", bevel=0.004)
        p.hull([(x * a, y * a, h + z) for x in (-1, 1) for y in (-1, 1) for a, z in ((w / 2 + 0.01, 0.07), (w / 2 - 0.02, 0.12), (w / 2 - 0.08, 0.15))], mat="red", bevel=0.01)
        p.ball(0.022, (w / 2, 0.065, 0.34), mat="gold", seg=6)
    put(m, front, (0, -0.28, 0), (2.5, 0, 0))
    put(m, box, (0.12, 0.62, 0.0), (-6, 0, -14))
    # The pavement went down with them.
    for y, wide, turn in ((-0.66, 0.5, 2), (-0.14, 0.5, -2), (0.36, 0.46, 3), (0.76, 0.34, -5)):
        m.box((0.46, wide, 0.07), (0.06, y, -0.045), (turn, 0, 0), "concrete", bevel=0.012)
    lump(m, (-0.05, 0.62, -0.02), (0.2, 0.26, 0.08), 51)
    lump(m, (0.2, -0.86, 0.0), (0.12, 0.14, 0.07), 52)
    fit(m, 1.9, 1.8)


@model("prop_buried_church", ground=False)
def church(m):
    luck = Random(29)

    def course(p, z, high, wide, deep, count, mats=("concrete", "stone", "concrete"), gap=None):
        """One row of stones across the front and round the corners."""
        for i in range(count):
            y = -wide / 2 + wide * (i + 0.5) / count
            if gap and abs(y) < gap:
                continue
            p.box((deep + luck.uniform(-0.012, 0.012), wide / count - 0.012, high - 0.012), (0, y, z + high / 2), mat=luck.choice(mats), bevel=0)

    def tower(p):
        w = 0.74
        p.box((0.6, w - 0.03, 1.0), (-0.02, 0, 0.5), mat="stone", bevel=0)
        for i in range(8):
            course(p, 0.02 + i * 0.125, 0.125, w, 0.62, 5 if i % 2 else 4)
        # Buttresses up the corners.
        for s in (-1, 1):
            for z, h, d in ((0.24, 0.5, 0.12), (0.64, 0.42, 0.07)):
                p.box((d * 2, 0.14, h), (0.3, s * 0.34, z), mat="concrete", bevel=0.012, taper=(0.75, 1))
        # The clock, which stopped.
        p.cyl(0.31, 0.07, (0.325, 0, 0.62), axis="x", mat="concrete", seg=20, bevel=0.014)
        p.cyl(0.265, 0.05, (0.35, 0, 0.62), axis="x", mat="white", seg=20, bevel=0)
        p.ring(0.27, 0.026, (0.372, 0, 0.62), axis="x", mat="gold", seg=20, sides=5)
        for i in range(12):
            a = math.tau * i / 12
            long = 0.07 if i % 3 == 0 else 0.04
            r = 0.232 - long / 2
            p.box((0.014, 0.034 if i % 3 == 0 else 0.022, long), (0.378, math.sin(a) * r, 0.62 + math.cos(a) * r), (-math.degrees(a), 0, 0), "black", bevel=0)
        for a, long, wide in ((-55, 0.12, 0.042), (62, 0.19, 0.03)):
            a = math.radians(a)
            p.beam((0.385, -math.sin(a) * 0.04, 0.62 - math.cos(a) * 0.04), (0.385, math.sin(a) * long, 0.62 + math.cos(a) * long), (0.016, wide), "black", bevel=0, taper=(1, 0.5))
        p.ball(0.03, (0.39, 0, 0.62), mat="gold", seg=6)
        p.box((0.72, w + 0.12, 0.06), (0, 0, 1.03), mat="concrete", bevel=0.016)
        # The belfry: an arch with a bell in it.
        p.box((0.04, w - 0.06, 0.52), (-0.26, 0, 1.3), mat="black", bevel=0)
        arch = [(-0.24, 0.0), (-0.24, 0.26)] + [(-math.cos(math.pi * i / 8) * 0.24, 0.26 + math.sin(math.pi * i / 8) * 0.2) for i in range(1, 8)] + [(0.24, 0.26), (0.24, 0.0), (0.35, 0.0), (0.35, 0.54), (-0.35, 0.54), (-0.35, 0.0)]
        p.slab(arch, 0.12, (0.23, 0, 1.05), plane="yz", mat="concrete", bevel=0.01)
        for s in (-1, 1):
            p.box((0.5, 0.08, 0.54), (-0.02, s * 0.31, 1.32), mat="stone", bevel=0)
            p.box((0.16, 0.12, 0.54), (0.24, s * 0.33, 1.32), mat="concrete", bevel=0.012)
        p.box((0.1, 0.12, 0.13), (0.27, 0, 1.52), mat="stone", bevel=0.012)
        p.rod((0.08, -0.3, 1.47), (0.08, 0.3, 1.47), 0.03, "wood_dark", seg=6)

        def bell(q):
            q.lathe([(0, -0.27), (0.17, -0.3), (0.185, -0.27), (0.135, -0.18), (0.11, -0.06), (0.06, 0.0), (0, 0.01)], mat="brass", seg=14)
            q.ring(0.135, 0.012, (0, 0, -0.185), mat="gold", seg=14, sides=4)
            q.ball(0.045, (0, 0, -0.31), mat="iron", seg=7)
        put(p, bell, (0.16, 0, 1.47), (13, 0, 0), 1.12)
        p.box((0.74, w + 0.14, 0.07), (0, 0, 1.62), mat="concrete", bevel=0.016)
        for s in (-1, 1):
            p.box((0.1, 0.1, 0.1), (0.28, s * 0.35, 1.69), mat="concrete", bevel=0.01)
            spike(p, (0.28, s * 0.35, 1.72), (0.28, s * 0.35, 1.93), 0.065, "concrete", 4)
        # The spire, in rows of slates.
        rows = 6
        for i in range(rows):
            a, b = 1.65 + i * 0.21, 1.65 + (i + 1) * 0.21 + 0.012
            r0, r1 = 0.36 * (1 - i / (rows + 0.35)), 0.36 * (1 - (i + 1) / (rows + 0.35))
            p.cyl(r0 + 0.012, b - a, (0, 0, (a + b) / 2), (0, 0, 22.5), mat="slate" if i % 2 else "steel_dark", r2=r1, seg=8, bevel=0)
        # A gold cockerel for the wind.
        p.rod((0, 0, 2.8), (0, 0, 3.11), 0.018, "gold", seg=6)
        p.ball(0.05, (0, 0, 2.88), mat="gold", seg=7)
        p.slab([(-0.15, 0.09), (-0.1, 0.0), (0.02, -0.03), (0.09, 0.03), (0.11, 0.1), (0.17, 0.11), (0.12, 0.14), (0.12, 0.18), (0.07, 0.17), (0.04, 0.08), (-0.04, 0.06), (-0.1, 0.16), (-0.16, 0.17)], 0.035, (0, 0, 3.08), plane="yz", mat="gold", bevel=0.005)
    put(m, tower, turn=(-7, 0, 0))
    for x, y, z, r, seed in ((0.2, -0.3, 0.02, 0.24, 61), (0.28, 0.12, 0.03, 0.22, 62), (0.15, 0.42, 0.0, 0.2, 63)):
        lump(m, (x, y, z), (r, r * 1.2, r * 0.6), seed)
    fit(m, 1.1, 2.6)


@model("prop_buried_astronaut", ground=False)
def astronaut(m):
    # Somebody's explorer, who sat down to wait. The lamp on the helmet is still on, and one hand still waves.
    # 0 is the ground.
    m.hull([(-0.1, -0.13, 0.05), (-0.1, 0.13, 0.05), (0.1, -0.12, 0.05), (0.1, 0.12, 0.05), (-0.11, -0.16, 0.34), (-0.11, 0.16, 0.34), (0.08, -0.14, 0.34), (0.08, 0.14, 0.34)], mat="white", bevel=0.03)
    m.box((0.05, 0.17, 0.13), (0.095, 0, 0.24), (0, -4, 0), "steel_dark", bevel=0.01)
    for y, mat in ((-0.05, "red"), (0, "yellow"), (0.05, "teal")):
        m.cyl(0.018, 0.02, (0.125, y, 0.265), axis="x", mat=mat, seg=6, bevel=0)
    m.box((0.02, 0.12, 0.03), (0.12, 0, 0.21), mat="black", bevel=0)
    m.box((0.23, 0.29, 0.045), (0, 0, 0.09), mat="orange", bevel=0)
    # The pack, with its hoses and an aerial that's bent.
    m.box((0.13, 0.3, 0.36), (-0.15, 0, 0.26), mat="steel", bevel=0.02)
    for s in (-1, 1):
        m.cyl(0.05, 0.32, (-0.14, s * 0.18, 0.25), mat="orange", seg=7, bevel=0)
        m.pipe([(-0.08, s * 0.15, 0.4), (0.06, s * 0.19, 0.4), (0.1, s * 0.09, 0.3)], 0.02, "steel_dark", 5, smooth=2)
    m.pipe([(-0.15, 0.12, 0.42), (-0.15, 0.15, 0.62), (-0.14, 0.21, 0.68), (-0.13, 0.28, 0.67)], 0.012, "steel_dark", 5, smooth=2)

    def head(p):
        # A helmet like a fishbowl in a frame, without its glass, and what's left inside.
        p.ring(0.13, 0.032, (0, 0, -0.17), mat="steel", seg=10, sides=4)
        p.ball(0.215, (-0.07, 0, 0.0), mat="white", squash=(0.8, 1, 0.98), seg=14)
        p.cyl(0.175, 0.06, (0.07, 0, 0), axis="x", mat="black", seg=14, bevel=0)
        p.ring(0.18, 0.032, (0.1, 0, 0), axis="x", mat="orange", seg=15, sides=4)
        put(p, lambda q: skull(q, 16), (0.08, 0.0, 0.0), (8, 0, 0), 0.92)
        for a, b in ((40, 0.09), (75, 0.07), (200, 0.08), (235, 0.06)):      # Bits of the glass.
            a = math.radians(a)
            out, side = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
            q = Vector((0.115, 0, 0)) + out * 0.17
            p.hull([q + side * 0.04, q - side * 0.04, q - out * b, q + side * 0.03 + Vector((0.012, 0, 0)), q - side * 0.03 + Vector((0.012, 0, 0))], mat="glass", bevel=0)
        p.box((0.09, 0.075, 0.07), (0.06, -0.12, 0.2), (30, 0, 0), "steel_dark", bevel=0.01)
        p.cyl(0.028, 0.02, (0.11, -0.12, 0.2), axis="x", mat="glow_white", seg=8, bevel=0)
    put(m, head, (0.03, 0.01, 0.53), (9, -6, -6))

    def limb(points, r):
        """An arm or a leg of a suit, with a ring at its joints."""
        a, b, c = (Vector(q) for q in points)
        bone(m, [a, b, c], r, "white", r * 0.88, 7, 3)
        m.ring(r * 0.95, r * 0.28, b.lerp(c, 0.25), axis=c - b, mat="orange", seg=8, sides=3)
    limb([(-0.01, 0.17, 0.31), (0.05, 0.27, 0.36), (0.09, 0.29, 0.5)], 0.06)
    limb([(-0.01, -0.17, 0.31), (0.05, -0.24, 0.16), (0.17, -0.16, 0.11)], 0.06)
    # A glove that waves, and one in the lap.
    m.ball(0.058, (0.1, 0.295, 0.55), mat="orange", squash=(0.7, 1, 1), seg=8)
    for k, (y, z) in enumerate(((0.235, 0.625), (0.28, 0.655), (0.325, 0.645), (0.36, 0.59))):
        bone(m, [(0.1, 0.29 + (y - 0.29) * 0.4, 0.57), (0.105, y, z)], 0.024, "orange", 0.02, 5)
    m.ball(0.056, (0.2, -0.14, 0.11), mat="orange", squash=(1, 1, 0.75), seg=8)
    limb([(0.05, 0.08, 0.07), (0.22, 0.13, 0.21), (0.29, 0.14, 0.05)], 0.075)
    limb([(0.05, -0.08, 0.07), (0.2, -0.18, 0.06), (0.33, -0.23, 0.06)], 0.075)
    for y, turn in ((0.14, 6), (-0.25, -24)):
        m.box((0.15, 0.11, 0.075), (0.35, y, 0.03), (0, 0, turn), "steel_dark", bevel=0.018)
    lump(m, (0.05, 0.02, -0.02), (0.3, 0.36, 0.06), 71)
    lump(m, (-0.08, -0.26, 0.05), (0.14, 0.12, 0.1), 72)
    fit(m, 0.7, 0.8)
