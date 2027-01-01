"""The country: trees, scrub, ruins, what lies about in the grass, and the big things far away."""
import math
from random import Random

import bmesh
from kit import both, model, ring_of
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

UP = Vector((0, 0, 1))


# ---- Growing things ----

def skin(p, points, faces, normals, mats, tones, wear=0):
    """Adds faces straight to a part, with a normal for each of their corners."""
    first = len(p.verts)
    p.verts += [Vector(v) for v in points]
    p.faces += [tuple(i + first for i in f) for f in faces]
    p.normals += [[n.normalized() for n in f] for f in normals]
    p.mats += mats
    p.tone += tones
    p.wear += [wear] * len(faces)


def leaf(p, at, way, out, long, wide, mat, tone, normal=None, fold=0.35, droop=0.12):
    """One leaf: a diamond folded down its middle, from its stalk at `at`. `out` is the side the light should see."""
    way = way.normalized()
    side = way.cross(out)
    side = side.normalized() if side.length > 1e-4 else way.orthogonal().normalized()
    up = side.cross(way)
    normal = normal or up
    low = up * wide * fold
    mid = at + way * long * 0.45
    points = [at, mid + side * wide / 2 - low, at + way * long - up * long * droop, mid - side * wide / 2 - low]
    skin(p, points, [(0, 1, 2), (0, 2, 3)], [[normal] * 3] * 2, [mat] * 2, [tone] * 2)


def spread(count, luck, jitter=0.5):
    """Directions spread evenly over a ball, and shaken up a bit."""
    out = []
    turn = luck.random() * math.tau
    for i in range(count):
        z = 1 - 2 * (i + 0.5 + (luck.random() - 0.5) * jitter) / count
        a = turn + math.pi * (3 - math.sqrt(5)) * i + (luck.random() - 0.5) * jitter * 3.5 / math.sqrt(count)
        r = math.sqrt(max(0, 1 - z * z))
        out.append(Vector((math.cos(a) * r, math.sin(a) * r, z)))
    return out


class Clump:
    """A lumpy, squashed ball that leaves grow on. Its underside is flatter than its top."""

    def __init__(self, at, r, seed, lumps=0.22, under=0.6):
        self.at, self.r = Vector(at), Vector(r if hasattr(r, "__len__") else (r, r, r * 0.8))
        self.seed, self.lumps, self.under = seed, lumps, under

    def spot(self, way, share=1.0):
        far = share * (1 + self.lumps * noise.noise(way * 1.9 + Vector((self.seed * 7.3, self.seed * 1.7, 0))))
        return self.at + Vector((way.x * self.r.x, way.y * self.r.y, way.z * self.r.z * (self.under if way.z < 0 else 1))) * far

    def normal(self, way):
        return Vector((way.x / self.r.x, way.y / self.r.y, way.z / self.r.z)).normalized()

    def holds(self, spot, share=0.9):
        d = spot - self.at
        z = d.z / (self.r.z * (self.under if d.z < 0 else 1))
        return (d.x / self.r.x) ** 2 + (d.y / self.r.y) ** 2 + z * z < share * share


BALL = []


def ball_of():
    """A ball of 80 triangles: its points and its faces."""
    if not BALL:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        bm.verts.index_update()
        BALL.append([v.co.copy().normalized() for v in bm.verts])
        BALL.append([tuple(v.index for v in f.verts) for f in bm.faces])
        bm.free()
    return BALL


def leaves(p, clumps, count, long=(0.055, 0.09), wide=0.55, mats=("leaf", "leaf_light"), light=0.35, core=0.84, hang=0.75, seed=1, lift=0.45, core_mat=None, extra=None, below=0.4):
    """Grows a crown: each clump is (x, y, z, radius) or (x, y, z, rx, ry, rz), and `count` leaves are shared out over
    whatever of them can be seen. `light` is how many are the lighter sort, `hang` how much they point down and
    `lift` how much outwards. `extra` is (material, share) for a third sort among the light ones, and
    `below` how many of the leaves underneath are kept, where hardly anybody looks."""
    luck = Random(seed)
    clumps = [Clump(c[:3], c[3] if len(c) == 4 else c[3:], i + seed) for i, c in enumerate(clumps)]
    low = min(c.at.z - c.r.z * c.under for c in clumps)
    high = max(c.at.z + c.r.z for c in clumps)
    for c in clumps:
        ways, faces = ball_of()
        tone = luck.random() * 0.4
        # What's inside another clump is never seen.
        hidden = [any(o is not c and o.holds(c.spot(w, core), 0.8) for o in clumps) for w in ways]
        faces = [f for f in faces if not all(hidden[i] for i in f)]
        skin(p, [c.spot(w, core) for w in ways], faces, [[c.normal(ways[i]) for i in f] for f in faces], [core_mat or mats[0]] * len(faces), [tone] * len(faces))
    seen = []
    for c in clumps:
        tries = [c.spot(w) for w in spread(160, luck)]
        free = sum((1 if s.z > c.at.z - c.r.z * c.under * 0.4 else below) * (not any(o is not c and o.holds(s) for o in clumps)) for s in tries) / 160
        seen.append((free, free * (c.r.x * c.r.y + c.r.x * c.r.z + c.r.y * c.r.z)))
    whole = sum(s[1] for s in seen)
    for c, (free, area) in zip(clumps, seen):
        if free < 0.02:
            continue
        for w in spread(max(4, round(count * area / whole / free)), luck, 0.9):
            spot = c.spot(w, 0.97 if luck.random() < 0.7 else 0.88)
            if any(o is not c and o.holds(spot) for o in clumps) or (w.z < -0.4 and luck.random() > below):
                continue
            n = c.normal(w)
            down = -UP - n * (-UP).dot(n)
            down = down.normalized() if down.length > 0.05 else Vector((luck.random() - 0.5, luck.random() - 0.5, 0)).normalized()
            other = n.cross(down)
            a = luck.gauss(0, 0.75)
            way = (down * math.cos(a) + other * math.sin(a)) * hang + n * (lift + luck.random() * 0.3)
            size = luck.uniform(*long)
            height = (spot.z - low) / max(high - low, 0.01)
            chance = light - 0.05 + 0.7 * n.z + 0.35 * (height - 0.5)
            mat = mats[1] if luck.random() < chance else mats[0]
            if extra and luck.random() < extra[1] * (0.5 + max(n.z, 0)):
                mat = extra[0]
            leaf(p, spot - way.normalized() * size * 0.3, way, n, size, size * wide * luck.uniform(0.85, 1.15), mat, luck.random(), n)


def curve(points, smooth):
    """A gentle line through some (x, y, z, radius)."""
    spots = [Vector(q) for q in points]
    line = []
    for i in range(len(spots) - 1):
        p0, p1, p2, p3 = spots[max(i - 1, 0)], spots[i], spots[i + 1], spots[min(i + 2, len(spots) - 1)]
        for s in range(smooth):
            t = s / smooth
            line.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return line + [spots[-1]]


def wood(p, points, seg=8, smooth=3, mat="bark", knots=0.16, ridges=0, twist=2.0, moss=None, flat=1.0):
    """A trunk, a branch or a root, through some (x, y, z, radius). `ridges` is how many folds run along it, and `knots`
    how rough it is. `moss` turns what faces up this much to moss."""
    line = curve(points, smooth)
    seed = p.whole.luck.random() * 50
    verts, faces, frame = [], [], None
    for i, q in enumerate(line):
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).to_3d().normalized()
        frame = way.orthogonal().normalized() if frame is None else (frame - way * frame.dot(way)).normalized()
        other = way.cross(frame)
        for k in range(seg):
            a = math.tau * k / seg
            out = frame * math.cos(a) + other * math.sin(a)
            rough = 1 + knots * noise.noise(Vector((out.x * 1.6, out.y * 1.6, i * 0.55 + seed)))
            if ridges:
                rough += 0.13 * math.cos(ridges * a + twist * i / len(line) * 3 + seed)
            wide = max(q.w, 0.002) * rough
            verts.append(q.to_3d() + frame * math.cos(a) * wide + other * math.sin(a) * wide * flat)
    rows = len(line)
    for i in range(rows - 1):
        for k in range(seg):
            j = (k + 1) % seg
            faces.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
    faces += [tuple(reversed(range(seg))), tuple(range((rows - 1) * seg, rows * seg))]
    first = len(p.faces)
    p._solid(verts, faces, (0, 0, 0), (0, 0, 0), mat, 0)
    if moss:
        overgrow(p, first, moss, Random(round(seed * 1000)))


def overgrow(p, first, density, luck, size=(0.024, 0.042), steep=0.25, mats=("moss", "leaf"), patchy=0.7, grain=7):
    """Lays little flat leaves of moss on the faces added since `first` that look up, `density` of them to a tile, in patches. A bigger
    `grain` makes the patches smaller, and `patchy` is how much is left bare."""
    off = Vector((luck.random() * 9, luck.random() * 9, 0))
    for i in range(first, len(p.faces)):
        spots = [p.verts[v] for v in p.faces[i]]
        n = sum(p.normals[i], Vector()).normalized()
        if n.z < steep:
            continue
        for k in range(1, len(spots) - 1):
            a, b, c = spots[0], spots[k], spots[k + 1]
            want = (b - a).cross(c - a).length / 2 * density
            for _ in range(int(want + luck.random())):
                u, v = sorted((luck.random(), luck.random()))
                spot = a * u + b * (v - u) + c * (1 - v)
                if noise.noise(spot * grain + off) < patchy - 0.75 * n.z - 0.15:
                    continue
                turn = luck.random() * math.tau
                way = n.orthogonal() * math.cos(turn) + n.cross(n.orthogonal()) * math.sin(turn)
                big = luck.uniform(*size)
                mat = mats[0] if luck.random() < 0.7 else luck.choice(mats[1:])
                leaf(p, spot + n * 0.007 - way.normalized() * big / 2, way + n * 0.12, n, big, big * 0.8, mat, luck.random(), n, fold=0.12, droop=0.1)


def roots(p, count, r, reach, high, seed=1, start=0.0, thick=0.4, moss=None, at=(0, 0), smooth=2):
    """Roots that flare out of the foot of a trunk of radius `r` and go into the ground."""
    luck = Random(seed)
    for i in range(count):
        a = start + math.tau * (i + luck.uniform(-0.25, 0.25)) / count
        far = reach * luck.uniform(0.75, 1.1)
        bend = luck.uniform(-0.5, 0.5)

        def out(d, turn, z, w):
            return at[0] + math.cos(a + turn) * d, at[1] + math.sin(a + turn) * d, z, w
        up = high * luck.uniform(0.75, 1.15)
        wood(p, [out(r * 0.35, 0, up, r * thick * 0.75), out(r * 0.95, 0, up * 0.42, r * thick), out(far * 0.62, bend * 0.4, 0.022, r * thick * 0.72), out(far, bend, -0.025, r * thick * 0.28)], 6, smooth, knots=0.25, moss=moss)


def strand(p, at, long, out, luck, size=(0.05, 0.08), mats=("leaf", "leaf_light"), light=0.45, wide=0.42, step=0.6):
    """A string of leaves that hangs from a spot. `out` is which way is out of the crown."""
    out = Vector(out).normalized()
    side = out.cross(UP).normalized()
    n = (out + UP * 0.45).normalized()
    far, spot, i = 0.0, Vector(at), luck.randrange(2)
    lean = luck.uniform(-0.12, 0.12)
    tone = luck.random() * 0.6
    back = [spot - out * 0.012]
    while far < long:
        t = far / long
        big = luck.uniform(*size) * (1 - 0.35 * t)
        way = -UP + side * ((0.38 if i % 2 else -0.38) + lean) + out * 0.12 * (1 - t)
        leaf(p, spot, way, out, big, big * wide, mats[1] if luck.random() < light * (1.2 - 0.5 * t) else mats[0], tone + luck.random() * 0.4, n, droop=0)
        spot = spot + (-UP + side * lean + out * 0.1 * (0.5 - t)) * big * step
        far += big * step
        i += 1
        back.append(spot - out * 0.012)
    back = [back[0], back[len(back) // 2], back[-1]]
    points = [q + side * w for q, half in zip(back, (0.024, 0.02, 0.004)) for w in (half, -half)]
    skin(p, points, [(2, 3, 1, 0), (4, 5, 3, 2)], [[n] * 4] * 2, [mats[0]] * 2, [0.0] * 2)


def limbs(p, tips, foot, r, seg=6, smooth=2, low=0.45, bow=0.5, moss=None):
    """Branches from the top of a trunk, `foot`, out to each of some tips. `low` is how flat they start, and `bow` how far along they bend."""
    x0, y0, z0 = foot
    for x, y, z in tips:
        dx, dy, dz = x - x0, y - y0, z - z0
        wood(p, [(x0 + dx * 0.06, y0 + dy * 0.06, z0 - 0.04, r), (x0 + dx * bow, y0 + dy * bow, z0 + dz * low, r * 0.74), (x0 + dx * 0.92, y0 + dy * 0.92, z0 + dz * 0.95, r * 0.36)], seg, smooth, moss=moss)


@model("prop_tree_oak")
def tree_oak(m):
    # A broad old oak, with a crown like a cauliflower.
    p = m.root
    wood(p, [(0, 0, -0.03, 0.17), (0.0, 0.0, 0.09, 0.128), (0.01, 0.01, 0.3, 0.1), (0.0, -0.01, 0.48, 0.1), (0, 0, 0.6, 0.05)], 12, 2, ridges=5, knots=0.3, moss=1100)
    roots(p, 7, 0.14, 0.34, 0.24, seed=3, moss=1100)
    tips = [(0.33, 0.05, 0.76), (0.15, 0.31, 0.82), (-0.2, 0.27, 0.74), (-0.33, -0.05, 0.83), (-0.11, -0.32, 0.75), (0.22, -0.25, 0.81)]
    limbs(p, tips, (0, 0, 0.45), 0.055, low=0.45)
    clumps = [(x, y, z + 0.06, 0.21, 0.21, 0.17) for x, y, z in tips]
    clumps += [(math.cos(a) * 0.29, math.sin(a) * 0.29, z, 0.21, 0.21, 0.17) for a, z in ((0.55, 1.05), (1.75, 1.11), (3.0, 1.03), (4.15, 1.1), (5.35, 1.04))]
    clumps += [(0.09, 0.05, 1.33, 0.2, 0.2, 0.16), (-0.12, 0.0, 1.27, 0.2, 0.2, 0.16), (0.03, -0.15, 1.23, 0.19, 0.19, 0.15), (0, 0, 0.97, 0.33, 0.33, 0.24)]
    leaves(p, clumps, 1560, seed=4)


@model("prop_tree_leaning")
def tree_leaning(m):
    # Blown over by years of wind, with its crown out to one side and a low branch holding on at the other.
    p = m.root
    wood(p, [(0.02, 0.24, -0.03, 0.15), (0.0, 0.21, 0.1, 0.11), (0.0, 0.12, 0.32, 0.088), (0, -0.03, 0.56, 0.085), (0, -0.1, 0.7, 0.05)], 12, 2, ridges=4, knots=0.3, moss=1100)
    roots(p, 6, 0.12, 0.27, 0.2, seed=8, moss=1100, at=(0.01, 0.23))
    tips = [(0.02, -0.38, 0.86), (0.24, -0.22, 0.98), (-0.24, -0.18, 0.95), (0.05, 0.02, 1.14), (-0.05, -0.2, 1.14)]
    limbs(p, tips, (0, -0.02, 0.52), 0.052)
    limbs(p, [(0.05, 0.36, 0.68), (-0.16, 0.27, 0.8)], (0, 0.1, 0.36), 0.036, low=0.35)
    clumps = [(0.02, -0.36, 0.93, 0.21, 0.2, 0.17), (0.25, -0.24, 1.0, 0.2, 0.2, 0.17), (-0.26, -0.2, 0.98, 0.21, 0.21, 0.17), (0.12, -0.02, 1.2, 0.23, 0.22, 0.18), (-0.13, -0.13, 1.25, 0.22, 0.22, 0.17),
              (0.02, -0.24, 1.18, 0.2, 0.2, 0.15), (0, -0.12, 1.02, 0.27, 0.27, 0.2), (0.06, 0.37, 0.75, 0.18, 0.16, 0.14), (-0.17, 0.28, 0.87, 0.17, 0.16, 0.13), (0.17, 0.2, 0.98, 0.18, 0.17, 0.14)]
    leaves(p, clumps, 1750, seed=11)
    grow(p, 0.97)


@model("prop_tree_pine")
def tree_pine(m):
    # An old pine that has kept only its highest branches, each holding out a flat plate of needles.
    p = m.root
    wood(p, [(0.05, 0.02, -0.03, 0.13), (0.04, 0.02, 0.1, 0.092), (-0.02, 0.0, 0.4, 0.07), (0.04, -0.03, 0.8, 0.055), (0.0, 0.0, 1.2, 0.036), (0.02, 0.02, 1.52, 0.016)], 10, 2, ridges=4, knots=0.3)
    roots(p, 6, 0.1, 0.25, 0.17, seed=5, at=(0.05, 0.02), moss=1100)
    pads = [(0.32, -0.1, 0.72, 0.23), (-0.3, 0.2, 0.84, 0.23), (-0.12, -0.33, 0.97, 0.22), (0.25, 0.27, 1.04, 0.23), (-0.3, -0.08, 1.2, 0.21), (0.21, -0.13, 1.28, 0.22), (0.0, 0.2, 1.4, 0.2), (0.0, -0.02, 1.58, 0.23)]
    for x, y, z, r in pads[:-1]:
        wood(p, [(x * 0.05, y * 0.05, z - 0.16, 0.034), (x * 0.5, y * 0.5, z - 0.1, 0.026), (x * 0.95, y * 0.95, z - 0.02, 0.012)], 6, 2)
        both(lambda s: wood(p, [(x * 0.5, y * 0.5, z - 0.1, 0.016), (x * 0.8 - s * y * 0.4, y * 0.8 + s * x * 0.4, z - 0.02, 0.008)], 5, 1))
    clumps = [(x, y, z, r, r, 0.095) for x, y, z, r in pads]
    clumps += [(x * 0.55 - y * 0.5, y * 0.55 + x * 0.5, z + 0.03, r * 0.62, r * 0.62, 0.075) for x, y, z, r in pads[:-1]]
    leaves(p, clumps, 1600, long=(0.055, 0.085), wide=0.42, seed=21, hang=0.8, lift=0.55, light=0.3)
    grow(p, 0.97)


@model("prop_tree_mossy")
def tree_mossy(m):
    # A swamp tree up on its roots, dripping with moss.
    p = m.root
    luck = Random(9)
    wood(p, [(0.0, 0.0, 0.1, 0.13), (0.0, 0.0, 0.24, 0.115), (0.02, -0.02, 0.42, 0.095), (0.0, 0.0, 0.62, 0.1), (0, 0, 0.72, 0.05)], 12, 2, ridges=5, knots=0.35, moss=1100)
    for i in range(9):
        a = math.tau * (i + luck.uniform(-0.3, 0.3)) / 9
        far, bend, high = luck.uniform(0.34, 0.5), luck.uniform(-0.5, 0.5), luck.uniform(0.1, 0.2)
        wood(p, [(math.cos(a) * 0.05, math.sin(a) * 0.05, 0.36, 0.045), (math.cos(a) * 0.14, math.sin(a) * 0.14, 0.2, 0.046), (math.cos(a + bend * 0.5) * far * 0.6, math.sin(a + bend * 0.5) * far * 0.6, high * 0.7, 0.032), (math.cos(a + bend) * far, math.sin(a + bend) * far, -0.03, 0.013)], 6, 2, knots=0.3, moss=1100)
    tips = [(0.36, 0.04, 0.95), (0.13, 0.34, 1.0), (-0.24, 0.27, 0.93), (-0.35, -0.08, 1.0), (-0.1, -0.35, 0.94), (0.24, -0.26, 1.0)]
    limbs(p, tips, (0, 0, 0.58), 0.05, low=0.6, moss=1100)
    clumps = [(x, y, z + 0.03, 0.2, 0.2, 0.14) for x, y, z in tips]
    clumps += [(math.cos(a) * 0.2, math.sin(a) * 0.2, z, 0.21, 0.21, 0.15) for a, z in ((0.4, 1.2), (2.4, 1.24), (4.4, 1.19))] + [(0, 0, 1.33, 0.2, 0.2, 0.13), (0, 0, 1.06, 0.3, 0.3, 0.16)]
    leaves(p, clumps, 1150, seed=31, light=0.25)
    for x, y, z in tips:
        a = math.atan2(y, x)
        for i in range(8):
            b = a + (i - 3.5) * 0.42
            out = Vector((math.cos(b), math.sin(b), 0))
            strand(p, Vector((x, y, z - 0.01)) + out * 0.17, luck.uniform(0.14, 0.4) * (1.15 - abs(i - 3.5) * 0.12), out, luck, (0.05, 0.075), ("moss", "leaf_light"), 0.3, 0.45)
    grow(p, 0.97)


@model("prop_tree_wide")
def tree_wide(m):
    # The oldest tree in the wood: a mossy barrel of a trunk with arms held out, and a cushion of leaves on each hand.
    p = m.root
    wood(p, [(0, 0, -0.03, 0.22), (0, 0, 0.1, 0.165), (0.0, 0.0, 0.3, 0.13), (0, 0, 0.46, 0.14), (0, 0, 0.58, 0.06)], 14, 2, ridges=6, knots=0.35, moss=1100)
    roots(p, 8, 0.18, 0.42, 0.26, seed=14, moss=1100)
    low = [(0.37, 0.08, 0.68), (0.15, 0.36, 0.76), (-0.24, 0.31, 0.66), (-0.38, -0.04, 0.78), (-0.17, -0.35, 0.67), (0.22, -0.32, 0.77)]
    high = [(0.27, 0.16, 1.08), (-0.14, 0.27, 1.12), (-0.25, -0.17, 1.1), (0.13, -0.25, 1.14), (0.0, 0.02, 1.36)]
    limbs(p, low, (0, 0, 0.42), 0.066, low=0.3, moss=1100)
    limbs(p, high, (0, 0, 0.5), 0.058, low=0.6, bow=0.55, moss=1100)
    clumps = [(x, y, z + 0.05, 0.17, 0.17, 0.12) for x, y, z in low] + [(x, y, z + 0.03, 0.19, 0.19, 0.13) for x, y, z in high]
    clumps += [(x * 0.62 - y * 0.35, y * 0.62 + x * 0.35, z + 0.12, 0.14, 0.14, 0.1) for x, y, z in low]
    leaves(p, clumps, 1010, seed=41, light=0.3)


@model("prop_tree_autumn")
def tree_autumn(m):
    # A young maple, already turning.
    p = m.root
    wood(p, [(0, 0, -0.03, 0.1), (0, 0, 0.08, 0.066), (0.01, 0, 0.3, 0.05), (0.0, 0.01, 0.7, 0.036), (0, 0, 1.1, 0.014)], 10, 2, ridges=3, knots=0.3)
    roots(p, 5, 0.075, 0.18, 0.13, seed=2)
    clumps, tips = [], []
    for ring, (count, far, z, r) in enumerate(((6, 0.3, 0.5, 0.17), (5, 0.27, 0.72, 0.17), (4, 0.19, 0.95, 0.15))):
        for i in range(count):
            a = math.tau * (i + ring * 0.5) / count + ring * 0.3
            up = 0.05 * ((i * 7) % 3 - 1)
            clumps.append((math.cos(a) * far, math.sin(a) * far, z + up, r, r, r * 0.62))
            tips.append((math.cos(a) * far, math.sin(a) * far, z + up))
    clumps += [(0, 0, 1.17, 0.15, 0.15, 0.13), (0, 0, 0.75, 0.2, 0.2, 0.26)]
    limbs(p, tips[:6], (0, 0, 0.3), 0.026, seg=5, low=0.4)
    leaves(p, clumps, 1750, long=(0.06, 0.095), wide=0.5, seed=51, light=0.3, hang=0.7, lift=0.6, mats=("leaf", "leaf_autumn"), extra=("leaf_light", 0.22))


@model("prop_tree_willow")
def tree_willow(m):
    # A weeping willow: a few round heads, and curtains hanging from every one of them.
    p = m.root
    luck = Random(61)
    wood(p, [(0, 0, -0.03, 0.15), (0, 0, 0.1, 0.105), (0.02, 0.0, 0.4, 0.082), (0, 0.0, 0.72, 0.085), (0, 0, 0.9, 0.05)], 12, 2, ridges=5, knots=0.3, moss=1100)
    roots(p, 7, 0.12, 0.32, 0.2, seed=6, moss=1100)
    heads = [(0.3, -0.06, 1.05, 0.17), (0.08, 0.31, 1.17, 0.17), (-0.27, 0.16, 1.05, 0.17), (-0.22, -0.24, 1.18, 0.17), (0.13, -0.32, 0.92, 0.15), (0.0, 0.0, 1.38, 0.2)]
    limbs(p, [(x, y, z - 0.05) for x, y, z, r in heads], (0, 0, 0.66), 0.045, low=0.65)
    leaves(p, [(x, y, z, r, r, r * 0.8) for x, y, z, r in heads], 700, long=(0.05, 0.08), wide=0.4, seed=62, hang=1.0, lift=0.25, light=0.45)
    for x, y, z, r in heads:
        for i in range(18):
            a = math.tau * (i + luck.uniform(-0.3, 0.3)) / 18
            out = Vector((math.cos(a), math.sin(a), 0))
            inward = out.dot(Vector((x, y, 0)).normalized()) if x or y else 0.4
            if inward < -0.55:
                continue
            strand(p, Vector((x, y, z - luck.uniform(-0.03, 0.05))) + out * r * 0.98, luck.uniform(0.3, 0.52) * (0.85 + 0.2 * inward) * z / 1.05, out, luck, (0.06, 0.085), light=0.5, wide=0.5, step=0.62)


@model("prop_tree_twin")
def tree_twin(m):
    # Two thin trunks that grew round each other, and keep their own heads.
    p = m.root
    wood(p, [(0.03, -0.17, -0.03, 0.095), (0.02, -0.15, 0.08, 0.064), (0.05, 0.0, 0.32, 0.05), (0.0, 0.12, 0.55, 0.046), (0.0, 0.17, 0.8, 0.04), (0.0, 0.2, 1.02, 0.022)], 9, 3, ridges=3, knots=0.35, moss=1100)
    wood(p, [(-0.03, 0.17, -0.03, 0.09), (-0.02, 0.15, 0.08, 0.06), (-0.05, 0.02, 0.32, 0.046), (0.02, -0.12, 0.55, 0.044), (0.0, -0.2, 0.82, 0.036), (0.0, -0.22, 1.04, 0.02)], 9, 3, ridges=3, knots=0.35, moss=1100)
    roots(p, 5, 0.07, 0.17, 0.12, seed=7, at=(0.03, -0.17))
    roots(p, 5, 0.066, 0.16, 0.12, seed=12, at=(-0.03, 0.17))
    for y, up in ((0.21, 0.0), (-0.23, 0.05)):
        tips = [(math.cos(a) * 0.21, y + math.sin(a) * 0.17, 0.98 + up + 0.05 * (i % 2)) for i, a in enumerate((0.3, 1.6, 2.8, 4.1, 5.2))]
        limbs(p, tips, (0, y * 0.85, 0.72 + up), 0.024, seg=5)
        clumps = [(x, yy, z, 0.155, 0.15, 0.115) for x, yy, z in tips] + [(0.02, y, 1.2 + up, 0.17, 0.17, 0.13)]
        leaves(p, clumps, 700, long=(0.065, 0.1), wide=0.4, seed=71 + round(up * 100), hang=1.1, lift=0.35, light=0.25)


# ---- Scrub ----

@model("prop_scrub_bush")
def scrub_bush(m):
    # A low, broad bush of five cushions.
    clumps = [(0.17, -0.15, 0.13, 0.2, 0.2, 0.16), (-0.17, -0.17, 0.14, 0.2, 0.19, 0.17), (0.18, 0.17, 0.14, 0.2, 0.2, 0.17), (-0.18, 0.16, 0.12, 0.2, 0.2, 0.17), (0.0, 0.03, 0.22, 0.21, 0.21, 0.18)]
    leaves(m.root, clumps, 1000, long=(0.05, 0.08), wide=0.55, seed=5, light=0.5, hang=0.6, lift=0.7, below=0.1)


@model("prop_scrub_round")
def scrub_round(m):
    # Four tight round cushions with orange berries on them.
    p = m.root
    clumps = [(0.19, -0.12, 0.12, 0.19, 0.19, 0.17), (-0.13, -0.2, 0.13, 0.18, 0.18, 0.18), (0.08, 0.2, 0.14, 0.19, 0.19, 0.18), (-0.2, 0.12, 0.12, 0.18, 0.18, 0.16), (0.0, 0.0, 0.2, 0.18, 0.18, 0.17)]
    leaves(p, clumps, 860, long=(0.042, 0.065), wide=0.65, seed=15, light=0.42, hang=0.5, lift=0.6, below=0.1)
    luck = Random(8)
    for c in clumps:
        for w in spread(26, luck):
            spot = Vector((c[0] + w.x * c[3] * 1.05, c[1] + w.y * c[4] * 1.05, c[2] + w.z * c[5] * 1.08))
            if w.z > 0 and luck.random() < 0.75 and all((spot.x - o[0]) ** 2 + (spot.y - o[1]) ** 2 + (spot.z - o[2]) ** 2 > 0.033 or o is c for o in clumps):
                bead(p, spot, 0.014, "orange")


def bead(p, at, r, mat):
    """A berry of 8 triangles."""
    ways = [Vector(w) for w in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    faces = [(i, (i + 1) % 4, 4) for i in range(4)] + [((i + 1) % 4, i, 5) for i in range(4)]
    skin(p, [Vector(at) + w * r for w in ways], faces, [[ways[i] for i in f] for f in faces], [mat] * 8, [0.5] * 8)


def dot(p, at, way, r, mat):
    """A raised spot of 6 triangles on something round. `way` is out of it."""
    way = Vector(way).normalized()
    side = way.orthogonal().normalized()
    ring = [side * math.cos(i * math.tau / 6) + way.cross(side) * math.sin(i * math.tau / 6) for i in range(6)]
    points = [Vector(at) + q * r - way * r * 0.12 for q in ring] + [Vector(at) + way * r * 0.3]
    skin(p, points, [(i, (i + 1) % 6, 6) for i in range(6)], [[(ring[i] * 0.8 + way).normalized(), (ring[(i + 1) % 6] * 0.8 + way).normalized(), way] for i in range(6)], [mat] * 6, [0.7] * 6)


def bloom(p, at, up, r, petals, mat, luck, middle="orange", wide=0.62, cup=0.3):
    """A flower that looks along `up`: a ring of petals and a bead."""
    up = Vector(up).normalized()
    side = up.orthogonal().normalized()
    turn, tone = luck.random() * 6, luck.random()
    for i in range(petals):
        a = turn + math.tau * i / petals
        out = side * math.cos(a) + up.cross(side) * math.sin(a)
        leaf(p, Vector(at) + out * r * 0.1, out + up * cup, up, r, r * wide, mat, tone, (up + out * 0.25).normalized(), fold=-0.1, droop=0.15)
    if middle:
        bead(p, Vector(at) + up * r * 0.12, r * 0.26, middle)


@model("prop_scrub_flowers")
def scrub_flowers(m):
    # Broad-leaved cushions, with yellow flowers all over them.
    p = m.root
    luck = Random(19)
    clumps = [(0.2, -0.16, 0.12, 0.18, 0.18, 0.16), (-0.18, -0.19, 0.13, 0.18, 0.18, 0.16), (0.18, 0.18, 0.14, 0.18, 0.18, 0.16), (-0.19, 0.18, 0.12, 0.18, 0.18, 0.15), (0.0, 0.0, 0.2, 0.2, 0.2, 0.18)]
    leaves(p, clumps, 640, long=(0.07, 0.115), wide=0.42, seed=16, light=0.45, hang=0.45, lift=0.8, below=0.1)
    for c in clumps:
        for w in spread(17, luck, 1.0):
            spot = Vector((c[0] + w.x * c[3] * 1.12, c[1] + w.y * c[4] * 1.12, c[2] + w.z * c[5] * 1.2))
            if w.z > 0.1 and all((spot.x - o[0]) ** 2 + (spot.y - o[1]) ** 2 + (spot.z - o[2]) ** 2 > 0.042 or o is c for o in clumps):
                bloom(p, spot, w + UP * 0.4, 0.036, 5, "yellow", luck)


@model("prop_scrub_fern")
def scrub_fern(m):
    # A fern: rings of fronds that rise and arch over.
    p = m.root
    luck = Random(23)
    for count, far, high, start, size in ((11, 0.42, 0.11, 0.2, 0.105), (10, 0.39, 0.25, 0.5, 0.105), (8, 0.29, 0.42, 0.1, 0.07)):
        for i in range(count):
            a = start + math.tau * (i + luck.uniform(-0.2, 0.2)) / count
            frond(p, (0, 0, 0.01), a, far * luck.uniform(0.9, 1.05), high * luck.uniform(0.88, 1.08), size, luck)


def frond(p, at, a, far, high, size, luck, pairs=13, mats=("leaf", "leaf_light")):
    """One arching fern leaf from `at` out towards the angle `a`."""
    out = Vector((math.cos(a), math.sin(a), 0))
    side = Vector((-out.y, out.x, 0))
    at = Vector(at)
    lean = luck.uniform(-0.08, 0.08)

    def spot(t):
        return at + out * far * (t ** 0.85) + side * lean * t * t + UP * high * (math.sin(min(t * 1.25, 1.35) * math.pi / 1.6) * 1.0 - 0.45 * max(t - 0.55, 0) ** 1.3)
    tone = luck.random() * 0.5
    stalk = [spot(i / 5) for i in range(6)]
    points = [q + side * w for q, half in zip(stalk, (0.008, 0.007, 0.006, 0.005, 0.004, 0.002)) for w in (half, -half)]
    n = (UP + out * 0.4).normalized()
    skin(p, points, [(2 * i + 1, 2 * i + 3, 2 * i + 2, 2 * i) for i in range(5)], [[n] * 4] * 5, [mats[0]] * 5, [tone] * 5)
    for i in range(pairs):
        t = 0.14 + 0.86 * i / (pairs - 1)
        q = spot(t)
        ahead = (spot(min(t + 0.05, 1.02)) - spot(t - 0.05)).normalized()
        up = side.cross(ahead)
        up = up if up.z > 0 else -up
        big = size * (math.sin(math.pi * (0.16 + 0.8 * t)) ** 0.8) * luck.uniform(0.9, 1.1)
        for s in (-1, 1):
            leaf(p, q, side * s + ahead * 0.55 - up * 0.1, up, max(big, 0.02), max(big, 0.03) * 0.42, mats[1] if luck.random() < 0.35 + 0.5 * t else mats[0], tone + luck.random() * 0.4, (up + UP * 0.6 + side * s * 0.25).normalized(), droop=0.2)


@model("prop_scrub_brambles")
def scrub_brambles(m):
    # A tangle of thorny canes that arch over and root again, with a few leaves and berries.
    p = m.root
    luck = Random(37)
    leaves(p, [(0, 0, 0.06, 0.31, 0.31, 0.13), (0.12, 0.08, 0.11, 0.2, 0.2, 0.12), (-0.12, -0.08, 0.1, 0.2, 0.2, 0.12)], 260, long=(0.045, 0.075), wide=0.5, seed=38, light=0.15, hang=0.5, lift=0.8, below=0.0)
    for i in range(24):
        # Each cane is an arch over some edge of the patch. One in five hasn't come down yet.
        a = i * 2.4 + luck.uniform(-0.3, 0.3)
        reach = luck.uniform(0.16, 0.4)
        mid = Vector((math.cos(a) * luck.uniform(0.02, 0.24), math.sin(a) * luck.uniform(0.02, 0.24), 0))
        b = luck.random() * math.tau
        along = Vector((math.cos(b), math.sin(b), 0)) * reach
        start, end = mid - along, mid + along
        for q in (start, end):
            if q.length > 0.4:
                q *= 0.4 / q.length
        high = luck.uniform(0.14, 0.3) + reach * 0.3 - mid.length * 0.4
        free = i % 5 == 0
        start.z, end.z = -0.01, luck.uniform(0.3, 0.43) if free else -0.01
        bend = Vector((luck.uniform(-0.06, 0.06), luck.uniform(-0.06, 0.06), 0))
        points = [Vector((*start, 0.0075)), Vector((*(start * 0.78 + end * 0.22 + bend + UP * (high * 0.85 - start.lerp(end, 0.22).z)), 0.0075)), Vector((*(start * 0.35 + end * 0.65 + bend + UP * (high - start.lerp(end, 0.65).z)), 0.0065)), Vector((*end, 0.003))]
        wood(p, points, 3, 3, "leaf_light" if i % 3 else "wood", knots=0)
        for q in curve(points, 4)[2:-1]:
            if luck.random() < 0.6:
                way = Vector((luck.uniform(-1, 1), luck.uniform(-1, 1), luck.uniform(0.1, 0.9)))
                leaf(p, q.to_3d(), way, UP + way * 0.1, luck.uniform(0.035, 0.055), 0.026, luck.choice(("leaf", "leaf_light", "leaf_light")), luck.random(), (UP + way * 0.4).normalized())
        if i % 4 == 0:
            q = curve(points, 4)[5].to_3d()
            for d in ((0.012, 0, 0.012), (-0.01, 0.008, 0.012), (0, -0.008, 0.022)):
                bead(p, q + Vector(d), 0.012, "purple" if i % 8 else "red")


# ---- What nothing can pass ----

def stone(p, size, at, luck, turn=(0, 0, 0), mat="stone", rough=0.1, bevel=0.012):
    """A block that somebody cut by hand, a long time ago."""
    x, y, z = (q / 2 for q in size)
    r = min(size) * rough
    p.hull([(a * x + luck.uniform(-r, r) * 0.6, b * y + luck.uniform(-r, r) * 0.6, c * z + luck.uniform(-r, r) * 0.6) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], at, turn, mat, bevel)


def boulder(p, at, r, luck, mat="stone", count=16, bevel=0.014, turn=(0, 0, 0)):
    """A rock with broad, flat faces. `r` is its radius along x, y and z."""
    points = [Vector((w.x * r[0], w.y * r[1], w.z * r[2])) * luck.uniform(0.86, 1.06) for w in spread(count, luck, 1.2)]
    first = len(p.faces)
    p.hull(points, at, turn, mat, bevel)
    facet(p, first, 0.75)


def facet(p, first, share=1.0):
    """Makes the faces added since `first` flatter and crisper than they'd be by themselves."""
    for i in range(first, len(p.faces)):
        a, b, c = (p.verts[v] for v in p.faces[i][:3])
        flat = (b - a).cross(c - a)
        if flat.length > 1e-9 and not p.wear[i]:
            p.normals[i] = [n.lerp(flat.normalized(), share).normalized() for n in p.normals[i]]


def rampart(p, tops, long, thick, base, mat="concrete", rows=5, rough=0.012, foot=-0.02, holes=(), luck=None, bumpy=9):
    """A broken wall from -long/2 to long/2 along x, standing on 0, with its top at each of `tops` along it. It's cut into
    squares, so that it shades well. `holes` are (first, last, bottom, top) in columns and heights, for windows. `base` moves it."""
    cols = len(tops) - 1
    off = Vector((p.whole.luck.random() * 20, 0, 0))
    verts, faces, worn, index = [], [], [], {}
    levels = sorted({round(h, 4) for hole in holes for h in hole[2:]})

    def height(i, j):
        t = j / rows
        z = foot + (tops[i] - foot) * t
        for h in levels:      # Rows meet the sills.
            if abs(z - h) < (tops[i] - foot) / rows * 0.5 and tops[i] > h:
                z = h
        return z

    def spot(i, j, s):
        if (i, j, s) not in index:
            z = height(i, j)
            q = Vector((-long / 2 + long * i / cols, s * thick / 2, z))
            d = noise.noise(q * bumpy + off) * rough
            q += Vector((0 if 0 < i < cols else d, s * d, 0))
            index[i, j, s] = len(verts)
            verts.append(q)
        return index[i, j, s]

    def gone(i, j):
        if not (0 <= i < cols and 0 <= j < rows):
            return True
        mid = (height(i, j) + height(i, j + 1) + height(i + 1, j) + height(i + 1, j + 1)) / 4
        return any(a <= i < b and low < mid < high for a, b, low, high in holes)
    for i in range(cols):
        for j in range(rows):
            if gone(i, j):
                continue
            for s in (-1, 1):
                f = [spot(i, j, s), spot(i + 1, j, s), spot(i + 1, j + 1, s), spot(i, j + 1, s)]
                faces.append(f if s < 0 else f[::-1])
            for di, dj, edge in ((0, 1, ((i, j + 1), (i + 1, j + 1))), (0, -1, ((i + 1, j), (i, j))), (-1, 0, ((i, j), (i, j + 1))), (1, 0, ((i + 1, j + 1), (i + 1, j)))):
                if gone(i + di, j + dj):
                    a, b = edge
                    faces.append([spot(*a, -1), spot(*b, -1), spot(*b, 1), spot(*a, 1)])
                    if dj > 0:
                        worn.append(len(faces) - 1)
    first = len(p.faces)
    p._solid(verts, faces, (0, 0, 0), (0, 0, 0), mat, 0, base)
    for i in worn:
        p.wear[first + i] = 1
    return first


def ground(p):
    """Gives back a function that says how high a part is so far, at an x and y."""
    tree = BVHTree.FromPolygons(p.verts, p.faces)

    def high(x, y):
        return (tree.ray_cast(Vector((x, y, 9)), -UP)[0] or Vector()).z
    return high


def cog_line(r, teeth, deep):
    """The outline of a cog with few enough corners to have a lot of them."""
    return [(math.cos(math.tau * (i + t) / teeth) * far, math.sin(math.tau * (i + t) / teeth) * far) for i in range(teeth) for t, far in ((-0.3, r - deep), (-0.16, r), (0.16, r), (0.3, r - deep))]


def grow(p, by, deep=0.05):
    """Makes everything on a part bigger or smaller, and lets nothing go more than `deep` under the ground, where it might
    come out of the side of a hill."""
    p.verts = [Vector((v.x * by, v.y * by, max(v.z * by, -deep))) for v in p.verts]


def placed(at, turn=(0, 0, 0)):
    """A matrix for something moved and turned."""
    return Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X")


def ivy(p, at, side, out, wide, high, count, luck, size=(0.035, 0.06), mats=("leaf", "leaf_light"), shape=None):
    """Leaves flat against a wall. `at` is the middle of its foot, `side` along it and `out` away from it. `shape` says
    whether a spot from -1 to 1 along and 0 to 1 up has ivy on it."""
    at, side, out = Vector(at), Vector(side).normalized(), Vector(out).normalized()
    done = tries = 0
    while done < count and tries < count * 12:
        tries += 1
        u, v = luck.uniform(-1, 1), luck.random()
        if shape and not shape(u, v):
            continue
        spot = at + side * u * wide / 2 + UP * v * high
        way = -UP + side * luck.uniform(-0.9, 0.9) + out * luck.uniform(0.15, 0.5)
        big = luck.uniform(*size)
        leaf(p, spot + out * luck.uniform(0.002, 0.014), way, out, big, big * 0.8, mats[1] if luck.random() < 0.35 else mats[0], luck.random(), (out + UP * 0.5).normalized())
        done += 1


@model("prop_rock_wall")
def rock_wall(m):
    # The corner of a house that isn't there any more.
    p = m.root
    luck = Random(3)
    course, thick = 0.112, 0.17

    def wall(top, along, turned):
        for k in range(8):
            # Every other course runs right through the corner.
            through = (k % 2) == turned
            far, end = (-0.455 if through else -0.285, 0.46) if turned else (-0.46, 0.455 if through else 0.285)
            while far < end - 0.01:
                long = min(luck.uniform(0.16, 0.26), end - far)
                if end - far - long < 0.09:
                    long = end - far
                mid = far + long / 2
                if (k + 0.6) * course < top(mid):
                    stone(p, (long - 0.004, thick * luck.uniform(0.94, 1.06), course - 0.003), along(mid, k * course + course / 2 - 0.01), luck, (0, 0, luck.uniform(-2, 2) + (90 if turned else 0)), luck.choice(("stone", "stone", "stone", "concrete")), 0.13)
                far += long
    # One wall runs back from the corner that's nearest, tall at its far end, and the other steps down to the ground.
    wall(lambda t: 0.84 if t < -0.3 else 0.72 if t < -0.16 else 0.61 if t < 0.12 else 0.72, lambda t, z: (t, -0.37, z), 0)
    wall(lambda t: 0.72 - max(0, t + 0.24) * 0.85, lambda t, z: (0.37, t, z), 1)
    # What fell in.
    for x, y, z, a in ((-0.02, -0.12, 0.05, 20), (0.16, 0.06, 0.05, 65), (-0.2, 0.05, 0.045, -30), (0.05, -0.08, 0.14, 50), (-0.34, -0.12, 0.05, 10), (0.12, 0.3, 0.045, 80), (-0.08, 0.26, 0.04, 35)):
        stone(p, (luck.uniform(0.16, 0.22), 0.14, 0.11), (x, y, z), luck, (luck.uniform(-14, 14), luck.uniform(-14, 14), a), "stone", 0.2)
    boulder(p, (-0.05, 0.05, -0.02), (0.4, 0.38, 0.09), luck, "earth", 20, 0.0)
    overgrow(p, 0, 800, luck, (0.028, 0.05), 0.5, patchy=0.75)
    ivy(p, (-0.24, -0.462, 0.0), (1, 0, 0), (0, -1, 0), 0.44, 0.76, 200, luck, shape=lambda u, v: v < 0.9 - 0.75 * abs(u + 0.15) + 0.25 * noise.noise(Vector((u * 3, v * 3, 1))) and noise.noise(Vector((u * 4, v * 5, 4))) > -0.18)
    ivy(p, (0.462, -0.1, 0.0), (0, 1, 0), (1, 0, 0), 0.7, 0.2, 50, luck, shape=lambda u, v: noise.noise(Vector((u * 5, v * 3, 9))) > 0.05)
    for x, y in ((-0.3, 0.2), (0.0, 0.4), (-0.42, -0.05), (0.2, 0.18)):
        tuft(p, (x, y, 0.02), 5, (0.08, 0.14), luck)
    grow(p, 0.98)


def blade(p, at, a, long, lean, wide, mat, tone, rise=1.0):
    """A curved blade of grass, 3 triangles, that leans out towards the angle `a`. It's turned to be lit from where the camera is."""
    out = Vector((math.cos(a), math.sin(a), 0))
    side = Vector((-out.y, out.x, 0)) * wide / 2
    at = Vector(at)
    mid = at + out * long * lean * 0.32 + UP * long * 0.62 * rise
    tip = at + out * long * lean + UP * long * rise * (1.0 - 0.35 * lean)
    n = (UP + out * 0.35).normalized()
    points = [at + side, at - side, mid + side * 0.8, mid - side * 0.8, tip]
    faces = []
    for a, b, c in ((0, 1, 3), (0, 3, 2), (2, 3, 4)):
        way = (points[b] - points[a]).cross(points[c] - points[a])
        faces.append((a, b, c) if way.dot(Vector((0.61, -0.61, 0.5))) > 0 else (c, b, a))
    skin(p, points, faces, [[n] * 3] * 3, [mat] * 3, [tone] * 3)


def tuft(p, at, count, long, luck, wide=0.016, lean=(0.15, 0.75), mats=("leaf", "leaf_light"), light=0.55, round_=0.02):
    """A few blades from one spot."""
    turn = luck.random() * 6
    for i in range(count):
        a = turn + math.tau * i * 0.382 + luck.uniform(-0.3, 0.3)
        r = round_ * math.sqrt((i + 0.5) / count)
        t = i / max(count - 1, 1)
        blade(p, (at[0] + math.cos(a) * r, at[1] + math.sin(a) * r, at[2] - 0.004), a, luck.uniform(*long) * (1.08 - 0.3 * t), lean[0] + (lean[1] - lean[0]) * t, wide * luck.uniform(0.85, 1.2), mats[1] if luck.random() < light else mats[0], luck.random())


@model("prop_rock_concrete")
def rock_concrete(m):
    # The corner of a bunker, snapped off, with its rods showing.
    p = m.root
    luck = Random(29)
    # The tall wall, along X on the near left, and the low one, along Y on the near right.
    rampart(p, [0.72, 0.8, 0.79, 0.77, 0.79, 0.68, 0.64, 0.6, 0.45, 0.42, 0.47, 0.38, 0.41, 0.4], 0.92, 0.17, placed((0, -0.37, 0)), rows=6)
    rampart(p, [0.4, 0.37, 0.31, 0.33, 0.29, 0.37, 0.35, 0.33, 0.41, 0.45, 0.41, 0.33], 0.76, 0.165, placed((0.37, 0.085, 0), (0, 0, 90)), rows=4)
    # Lines where the planks of the mould were, and a dark crack.
    for z in (0.17, 0.35, 0.53):
        p.box(((0.88 if z < 0.4 else 0.5), 0.012, 0.012), ((0 if z < 0.4 else -0.2), -0.452, z), mat="stone", bevel=0)
    p.box((0.012, 0.86, 0.012), (0.452, 0, 0.17), mat="stone", bevel=0)
    for a, b in (((-0.12, 0.76), (-0.16, 0.6)), ((-0.16, 0.6), (-0.09, 0.47)), ((-0.09, 0.47), (-0.14, 0.33)), ((-0.14, 0.33), (-0.11, 0.24)), ((0.27, 0.46), (0.22, 0.3)), ((0.22, 0.3), (0.26, 0.2))):
        p.beam((a[0], -0.456, a[1]), (b[0], -0.456, b[1]), (0.013, 0.012), "dark", 0)
    for a, b in (((0.02, 0.37), (0.05, 0.22)), ((0.05, 0.22), (0.0, 0.1))):
        p.beam((0.4515, a[0], a[1]), (0.4515, b[0], b[1]), (0.01, 0.013), "dark", 0)
    # The rods.
    for points in ([(0.16, -0.36, 0.4), (0.17, -0.36, 0.56), (0.22, -0.34, 0.64)], [(0.24, -0.38, 0.42), (0.25, -0.37, 0.56), (0.21, -0.33, 0.66)], [(0.36, -0.36, 0.34), (0.37, -0.35, 0.5), (0.42, -0.31, 0.56), (0.43, -0.25, 0.54)],
                   [(0.02, -0.36, 0.55), (0.12, -0.37, 0.58), (0.19, -0.35, 0.53)], [(0.365, -0.1, 0.28), (0.36, -0.09, 0.45), (0.38, -0.04, 0.53)], [(0.365, 0.05, 0.34), (0.37, 0.06, 0.5), (0.35, 0.05, 0.63)],
                   [(0.36, 0.18, 0.34), (0.35, 0.18, 0.5), (0.31, 0.22, 0.57), (0.26, 0.23, 0.55)], [(0.37, 0.3, 0.4), (0.38, 0.32, 0.56), (0.43, 0.36, 0.64)]):
        p.pipe(points, 0.0125, "rust", 6, 3)
    # Lumps of it behind, and at its foot.
    for x, y, z, r in ((-0.05, -0.05, 0.05, 0.17), (0.12, 0.14, 0.05, 0.16), (-0.24, 0.12, 0.03, 0.14), (0.05, 0.34, 0.02, 0.12), (-0.33, -0.12, 0.03, 0.12), (-0.14, 0.3, 0.0, 0.1), (0.42, -0.43, 0.0, 0.06)):
        boulder(p, (x, y, z), (r, r * 0.85, r * 0.62), luck, "concrete" if r > 0.12 else "stone", 12, 0.01, (0, 0, luck.uniform(0, 180)))
    overgrow(p, 0, 1100, luck, (0.028, 0.05), 0.45, patchy=0.8)

    def drips(u, v):
        return v > 0.45 + 0.6 * noise.noise(Vector((u * 9, 0, 3))) + 0.12
    ivy(p, (-0.27, -0.453, 0.36), (1, 0, 0), (0, -1, 0), 0.36, 0.42, 90, luck, (0.025, 0.045), ("moss", "leaf"), drips)
    ivy(p, (0.453, 0.0, 0.08), (0, 1, 0), (1, 0, 0), 0.88, 0.25, 60, luck, (0.025, 0.045), ("moss", "leaf"), drips)
    ivy(p, (-0.1, -0.453, 0.0), (1, 0, 0), (0, -1, 0), 0.7, 0.16, 60, luck, (0.03, 0.05), ("moss", "leaf"), lambda u, v: v < 0.5 + noise.noise(Vector((u * 5, 2, 0))))
    for x, y in ((-0.35, 0.05), (0.0, 0.2), (-0.1, 0.42), (0.25, 0.4), (-0.42, 0.3)):
        tuft(p, (x, y, 0.0), 6, (0.09, 0.16), luck)
    grow(p, 0.98)


@model("prop_rock_boulders")
def rock_boulders(m):
    # One big rock on the shoulders of four others.
    p = m.root
    luck = Random(43)
    boulder(p, (0.0, 0.02, 0.38), (0.32, 0.33, 0.32), luck, "stone", 20, 0.02)
    boulder(p, (-0.04, -0.04, 0.14), (0.38, 0.38, 0.3), luck, "stone", 20, 0.018)
    boulder(p, (0.22, -0.2, 0.13), (0.25, 0.26, 0.25), luck, "stone", 15, 0.018)
    boulder(p, (-0.2, -0.22, 0.17), (0.27, 0.25, 0.29), luck, "stone", 16, 0.018)
    boulder(p, (0.21, 0.21, 0.15), (0.26, 0.26, 0.29), luck, "stone", 15, 0.018)
    boulder(p, (-0.22, 0.22, 0.13), (0.25, 0.25, 0.26), luck, "stone", 15, 0.018)
    boulder(p, (0.02, -0.34, 0.06), (0.14, 0.12, 0.13), luck, "concrete", 11, 0.012)
    boulder(p, (0.38, 0.02, 0.06), (0.1, 0.13, 0.13), luck, "stone", 11, 0.01)
    boulder(p, (0.38, 0.4, 0.02), (0.07, 0.07, 0.06), luck, "concrete", 10, 0.01)
    overgrow(p, 0, 1500, luck, (0.028, 0.05), 0.4, patchy=0.8)
    for x, y in ((0.42, -0.1), (0.12, -0.44), (-0.43, 0.0), (0.0, 0.44), (0.43, 0.18), (-0.06, -0.43)):
        tuft(p, (x, y, 0.0), 6, (0.08, 0.15), luck)
    grow(p, 0.93)


@model("prop_rock_truck")
def rock_truck(m):
    # An army lorry that stopped here once, and has been sinking ever since.
    p = m.root
    luck = Random(17)

    def lorry(q):
        q.box((0.9, 0.3, 0.07), (0, 0, 0.13), mat="rust_dark")
        # The bonnet, with a grille in front, and round wings over the wheels.
        q.hull([(x, y, z) for x, y, z, in ((0.17, -0.155, 0.14), (0.17, 0.155, 0.14), (0.17, -0.155, 0.36), (0.17, 0.155, 0.36), (0.45, -0.13, 0.12), (0.45, 0.13, 0.12), (0.45, -0.13, 0.29), (0.45, 0.13, 0.29), (0.4, -0.12, 0.335), (0.4, 0.12, 0.335), (0.17, -0.11, 0.4), (0.17, 0.11, 0.4))], mat="rust", bevel=0.012)
        q.box((0.2, 0.02, 0.02), (0.29, 0, 0.373), (0, 13, 0), mat="rust_dark")
        q.box((0.02, 0.2, 0.15), (0.452, 0, 0.205), mat="dark", bevel=0.004)
        for i in range(7):
            q.box((0.022, 0.012, 0.15), (0.463, -0.084 + i * 0.028, 0.205), mat="iron", bevel=0.003)
        q.box((0.035, 0.46, 0.05), (0.485, 0, 0.1), (0, 0, 3), mat="iron")
        for side in (-1, 1):
            q.slab([(0.13, 0.12), (0.17, 0.2), (0.24, 0.245), (0.36, 0.245), (0.43, 0.2), (0.455, 0.12), (0.4, 0.12), (0.375, 0.17), (0.33, 0.2), (0.27, 0.2), (0.22, 0.17), (0.2, 0.12)], 0.115, (0, side * 0.19, 0), plane="xz", mat="rust", bevel=0.01)
            q.tube(0.032, 0.05, 0.007, (0.455, side * 0.175, 0.225), axis="x", mat="iron", inside="glass_dark" if side > 0 else "dark", seg=10)
        # The cab: a body, four posts, a roof, and nothing where the windows were.
        q.box((0.27, 0.42, 0.24), (0.045, 0, 0.24), mat="rust", bevel=0.012)
        q.box((0.21, 0.36, 0.17), (0.04, 0, 0.44), mat="black", bevel=0)
        for side in (-1, 1):
            q.beam((0.17, side * 0.195, 0.35), (0.125, side * 0.18, 0.545), (0.03, 0.032), "rust", 0.005)
            q.beam((-0.07, side * 0.195, 0.35), (-0.065, side * 0.18, 0.545), (0.035, 0.045), "rust", 0.005)
            q.box((0.2, 0.01, 0.17), (0.055, side * 0.212, 0.265), mat="rust_dark", bevel=0.004)
            q.box((0.045, 0.012, 0.014), (-0.01, side * 0.222, 0.32), mat="iron", bevel=0.003)
        q.beam((0.155, 0, 0.36), (0.115, 0, 0.54), (0.018, 0.018), "rust", 0)
        q.box((0.27, 0.41, 0.045), (0.03, 0, 0.56), (0, -2, 0), mat="rust", taper=(0.88, 0.9), bevel=0.012)
        q.box((0.02, 0.38, 0.17), (-0.078, 0, 0.43), mat="rust", bevel=0.005)
        q.box((0.022, 0.16, 0.08), (-0.082, 0, 0.45), mat="black", bevel=0)
        # The bed, with slatted sides.
        q.box((0.4, 0.44, 0.035), (-0.29, 0, 0.215), mat="rust_dark")
        for side in (-1, 1):
            for i, x in enumerate((-0.12, -0.29, -0.465)):
                q.box((0.026, 0.022, 0.2), (x, side * 0.222, 0.29), mat="rust", bevel=0.004)
            for z in (0.265, 0.325, 0.378):
                if side < 0 and z > 0.37:
                    q.box((0.2, 0.014, 0.036), (-0.21, side * 0.208, z), mat="wood_dark", bevel=0.004)
                else:
                    q.box((0.37, 0.014, 0.042), (-0.292, side * 0.208, z), (0, luck.uniform(-1.5, 1.5), 0), mat="wood_dark" if z > 0.3 else "wood", bevel=0.004)
        for z in (0.265, 0.325, 0.38):
            q.box((0.014, 0.4, 0.042), (-0.105, 0, z), mat="wood_dark", bevel=0.004)
        q.box((0.016, 0.42, 0.13), (-0.515, 0, 0.17), (0, 35, 0), mat="wood_dark", bevel=0.005)
        for x, y in ((0.3, -0.2), (0.3, 0.2), (-0.3, -0.2), (-0.3, 0.2)):
            q.lathe([(0.05, -0.04), (0.1, -0.04), (0.112, -0.025), (0.112, 0.025), (0.1, 0.04), (0.05, 0.04)], (x, y, 0.075), axis="y", mat="rubber", seg=16)
            q.cyl(0.062, 0.05, (x, y, 0.075), axis="y", mat="rust_dark", seg=12, bevel=0.006)
    first = len(p.faces)
    p._placed(lorry, placed((0.01, 0, -0.03), (3.5, 3.0, 0)) @ Matrix.Scale(0.93, 4))
    overgrow(p, first, 700, luck, (0.028, 0.05), 0.6, patchy=0.72)
    # What's growing in the bed, on the roof, and up against it.
    leaves(p, [(-0.28, 0.04, 0.17, 0.12, 0.13, 0.09), (-0.17, -0.07, 0.17, 0.09, 0.1, 0.07)], 130, long=(0.05, 0.085), seed=18, light=0.4, hang=0.4, lift=0.9, below=0.0)
    leaves(p, [(-0.01, 0.08, 0.485, 0.09, 0.11, 0.03)], 45, long=(0.03, 0.05), seed=19, light=0.2, mats=("moss", "leaf"), below=0.0)
    for x, y, r in ((0.27, -0.27, 0.12), (-0.3, -0.27, 0.12), (0.1, 0.28, 0.14), (-0.28, 0.28, 0.13), (0.38, 0.22, 0.08), (0.0, -0.26, 0.1)):
        boulder(p, (x, y, -0.02), (r * 1.3, r * 0.9, r * 0.5), luck, "earth", 12, 0)
        for _ in range(3):
            tuft(p, (x + luck.uniform(-r, r), y + luck.uniform(-0.04, 0.06) + (0.05 if y > 0 else -0.05), 0.0), 6, (0.1, 0.17), luck)
    ivy(p, (0.02, -0.2, 0.06), (1, 0, 0), (0, -1, 0), 0.3, 0.3, 50, luck, shape=lambda u, v: v < 0.7 - 0.8 * abs(u - 0.2))
    grow(p, 0.96)


@model("prop_rock_scrapheap")
def rock_scrapheap(m):
    # Bits of everything, thrown on a pile.
    p = m.root
    luck = Random(77)
    boulder(p, (0, 0, 0.0), (0.33, 0.33, 0.36), luck, "dark", 16, 0)
    boulder(p, (0.0, 0.0, -0.02), (0.45, 0.45, 0.09), luck, "earth", 18, 0)

    def on(a, up, far, make, turn=(0, 0, 0), big=1.0):
        """Puts something on the heap: `a` round it, `up` its side, looking outwards along +Z, and then turned."""
        a, up = math.radians(a), math.radians(up)
        way = Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up)))
        spot = Vector((way.x * far, way.y * far, way.z * far + 0.02))
        p._placed(make, Matrix.Translation(spot) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4() @ placed((0, 0, 0), turn) @ Matrix.Scale(big, 4))

    def tyre(q, r=0.12):
        q.lathe([(r * 0.55, -0.036), (r * 0.92, -0.036), (r, -0.016), (r, 0.016), (r * 0.92, 0.036), (r * 0.55, 0.036), (r * 0.5, 0), (r * 0.55, -0.036)], mat="rubber", seg=14)
        q.cyl(r * 0.52, 0.02, mat="black", seg=10, bevel=0)

    def wheel(q, r=0.12):
        tyre(q, r)
        q.lathe([(r * 0.56, 0.02), (r * 0.5, 0.034), (r * 0.36, 0.012), (r * 0.16, 0.012), (r * 0.12, 0.04), (0, 0.04)], mat="rust", seg=12)

    def cog(q, r=0.12, mat="rust"):
        q.slab(cog_line(r, 9, r * 0.22), 0.04, mat=mat, bevel=0)
        q.cyl(r * 0.45, 0.06, mat="rust_dark" if mat == "rust" else "iron", seg=10)
        q.cyl(r * 0.2, 0.066, mat="black", seg=8, bevel=0)

    def pipe(q, r=0.035, long=0.34, mat="iron"):
        q.tube(r, long, r * 0.3, mat=mat, seg=10, bevel=0.004)
        q.cyl(r * 1.35, r * 0.8, (0, 0, long * 0.26), mat=mat, seg=10, bevel=0.004)

    def drum(q):
        q.cyl(0.1, 0.28, axis="x", mat="rust", seg=14)
        for x in (-0.07, 0.07):
            q.cyl(0.107, 0.018, (x, 0, 0), axis="x", mat="rust_dark", seg=14, bevel=0.004)
        q.cyl(0.085, 0.284, axis="x", mat="rust_dark", seg=12, bevel=0)

    def door(q):
        q.slab([(-0.16, -0.12), (0.15, -0.12), (0.15, 0.03), (0.07, 0.13), (-0.14, 0.13), (-0.16, 0.03)], 0.034, mat="slate")
        q.slab([(-0.115, 0.03), (0.105, 0.03), (0.05, 0.1), (-0.105, 0.1)], 0.04, mat="black", bevel=0)
        q.box((0.05, 0.016, 0.016), (-0.1, 0.0, 0.024), mat="steel", bevel=0.003)

    def plate(q, mat="iron", x=0.24, y=0.18):
        q.box((x, y, 0.022), mat=mat)
        for i in (-1, 1):
            for j in (-1, 1):
                dot(q, (i * x * 0.4, j * y * 0.38, 0.012), (0, 0, 1), 0.013, "rust_dark" if mat != "rust" else "iron")

    def engine(q):
        q.box((0.17, 0.14, 0.13), mat="iron")
        for x in (-0.05, 0.0, 0.05):
            q.cyl(0.026, 0.05, (x, 0, 0.08), mat="steel_dark", seg=7)
        for z in (-0.03, 0.0, 0.03):
            q.box((0.175, 0.146, 0.012), (0, 0, z), mat="steel_dark", bevel=0)

    def girder(q, long=0.4, mat="rust"):
        q.box((long, 0.06, 0.014), (0, 0, 0.028), mat=mat, bevel=0.003)
        q.box((long, 0.06, 0.014), (0, 0, -0.028), mat=mat, bevel=0.003)
        q.box((long, 0.014, 0.05), mat=mat, bevel=0)

    def pan(q):
        q.lathe([(0, 0), (0.06, 0), (0.1, 0.05), (0.094, 0.05), (0.054, 0.01), (0, 0.01)], mat="steel_dark", seg=12)
    # What you see first, from the front right.
    on(-46, 6, 0.36, cog, (0, 0, 8), 1.1)
    on(-84, 9, 0.36, wheel, (10, 20, 0))
    on(-8, 8, 0.34, drum, (0, 0, 24))
    on(-122, 9, 0.36, lambda q: plate(q, "rust", 0.24, 0.18), (0, 14, 30))
    on(-62, 36, 0.33, lambda q: plate(q, "steel_dark"), (20, 12, 25))
    on(-26, 40, 0.34, engine, (0, 18, 30))
    on(-100, 38, 0.34, lambda q: cog(q, 0.1, "iron"), (-16, 10, 0))
    on(-45, 66, 0.33, pan, (24, 6, 0))
    on(8, 40, 0.34, door, (0, 14, 70))
    on(-140, 40, 0.33, lambda q: pipe(q, 0.042, 0.3), (0, 68, 10))
    # Long things stick out of the top.
    on(-10, 74, 0.38, lambda q: pipe(q, 0.036, 0.36, "steel_dark"), (24, 20, 0))
    on(-120, 74, 0.38, girder, (0, 58, 30))
    on(70, 74, 0.38, lambda q: pipe(q, 0.03, 0.4, "rust"), (-24, -24, 0))
    on(160, 66, 0.36, lambda q: girder(q, 0.36, "iron"), (0, -64, 70))
    # Round the back.
    on(34, 9, 0.36, tyre, (0, -14, 0), 1.05)
    on(76, 9, 0.36, lambda q: plate(q, "slate"), (12, 0, 30))
    on(114, 9, 0.35, drum, (0, 0, -24))
    on(156, 9, 0.36, cog, (0, 14, 0))
    on(-162, 9, 0.36, tyre, (16, 0, 0))
    on(60, 42, 0.33, lambda q: cog(q, 0.1, "steel_dark"), (0, 16, 0))
    on(110, 44, 0.33, lambda q: plate(q, "rust"), (14, 14, 0))
    on(165, 40, 0.33, engine, (0, 0, 15))
    p.coil((0.1, -0.42, 0.04), (0.23, -0.4, 0.045), 0.036, 3.5, 0.0095, "steel", 4)
    p.ring(0.055, 0.015, (0.36, -0.36, 0.025), (12, 20, 0), mat="steel", seg=12, sides=5)
    for x, y in ((0.45, -0.14), (-0.02, -0.46), (-0.4, -0.24), (0.3, 0.4), (-0.2, 0.42)):
        tuft(p, (x, y, 0.0), 6, (0.09, 0.15), luck)
    grow(p, 0.92)


@model("prop_cache")
def cache(m):
    # An ammunition chest, with whatever its owners stencilled on it nearly worn away.
    p = m.root
    p.box((0.36, 0.51, 0.24), (0, 0, 0.12), mat="olive", bevel=0.01)
    p.box((0.4, 0.55, 0.075), (0, 0, 0.268), mat="olive", bevel=0.014)
    p.box((0.37, 0.52, 0.02), (0, 0, 0.23), mat="dark", bevel=0)
    for y in (-0.17, 0.17):
        p.box((0.405, 0.04, 0.02), (0, y, 0.306), mat="canvas", bevel=0.006)
        both(lambda s: p.box((0.02, 0.045, 0.23), (s * 0.183, y, 0.118), mat="olive", bevel=0.006))
    both(lambda s: p.box((0.37, 0.02, 0.03), (0, s * 0.256, 0.02), mat="olive", bevel=0.005))
    for s in (-1, 1):
        # The stripe, painted through a stencil, and so in pieces.
        for y, long in ((-0.103, 0.075), (-0.03, 0.05), (0.034, 0.055), (0.103, 0.06)):
            p.box((0.006, long, 0.05), (s * 0.181, y, 0.085), mat="cream", bevel=0)
        for y, long in ((-0.222, 0.036), (0.222, 0.036)):
            p.box((0.006, long, 0.05), (s * 0.181, y, 0.085), mat="cream", bevel=0)
        for y in (-0.085, 0.085):
            p.box((0.022, 0.045, 0.075), (s * 0.198, y, 0.235), mat="steel_dark", bevel=0.005)
            p.box((0.02, 0.03, 0.03), (s * 0.208, y, 0.215), mat="steel", bevel=0.005)
        # A handle at each end.
        p.box((0.17, 0.014, 0.06), (0, s * 0.258, 0.155), mat="steel_dark", bevel=0.004)
        p.pipe([(-0.06, s * 0.262, 0.165), (-0.06, s * 0.295, 0.135), (0.06, s * 0.295, 0.135), (0.06, s * 0.262, 0.165)], 0.012, "steel", 6, 3)
    p.rivets([(x, y, 0.305) for x in (-0.17, 0.17) for y in (-0.25, 0.25)], 0.012)


@model("prop_mine")
def mine(m):
    # A flat round land mine, with a red light on top of it.
    p = m.root
    p.lathe([(0, 0), (0.185, 0), (0.2, 0.015), (0.2, 0.05), (0.18, 0.07), (0, 0.07)], mat="olive", seg=24, bevel=0.005)
    p.lathe([(0, 0.06), (0.125, 0.06), (0.125, 0.09), (0.11, 0.1), (0, 0.1)], mat="canvas", seg=20, bevel=0.004)
    p.ring(0.15, 0.01, (0, 0, 0.07), mat="steel_dark", seg=20, sides=6)
    for (x, y, z), a in ring_of(8, 0.172, 22, 0.066):
        p.bolt(0.014, 0.014, (x, y, z), mat="steel")
    for (x, y, z), a in ring_of(3, 0.085, 30, 0.1):
        p.box((0.05, 0.018, 0.014), (x, y, z), (0, 0, a), mat="steel_dark", bevel=0.004)
    p.cyl(0.045, 0.024, (0, 0, 0.106), mat="steel_dark", seg=14)
    p.dome(0.034, (0, 0, 0.116), mat="glow_red", squash=(1, 1, 0.9), seg=12)
    both(lambda s: p.pipe([(0.03, s * 0.195, 0.035), (0.03, s * 0.222, 0.045), (-0.03, s * 0.222, 0.045), (-0.03, s * 0.195, 0.035)], 0.008, "steel", 5, 2))


# ---- What lies about ----

@model("prop_tuft_a")
def tuft_a(m):
    tuft(m.root, (0, 0, 0), 11, (0.11, 0.17), Random(1), 0.018, (0.15, 0.85), round_=0.035)


@model("prop_tuft_b")
def tuft_b(m):
    tuft(m.root, (0, 0, 0), 13, (0.1, 0.14), Random(2), 0.02, (0.3, 1.0), light=0.35, round_=0.05)


@model("prop_tuft_c")
def tuft_c(m):
    # A tall one, and a shoulder of short ones.
    tuft(m.root, (0.01, 0, 0), 8, (0.16, 0.21), Random(3), 0.017, (0.08, 0.55), light=0.7, round_=0.03)
    tuft(m.root, (-0.045, 0.035, 0), 6, (0.08, 0.12), Random(4), 0.017, (0.2, 0.8), light=0.4, round_=0.025)


def little_flowers(m, spots, petals, mat, r, seed, wide):
    p = m.root
    luck = Random(seed)
    tuft(p, (0, 0, 0), 5, (0.06, 0.1), luck, 0.018, (0.3, 0.9), round_=0.04)
    for x, y, z in spots:
        a = math.atan2(y, x)
        blade(p, (x * 0.4, y * 0.4, 0), a, z * 1.02, math.hypot(x, y) * 0.6 / z, 0.01, "leaf", 0.5)
        bloom(p, (x, y, z), (x * 2.5 + 0.12, y * 2.5 - 0.12, 0.55), r, petals, mat, luck, None, wide, 0.12)
        up = Vector((x * 2.5 + 0.12, y * 2.5 - 0.12, 0.55)).normalized()
        side = up.orthogonal()
        middle = Vector((x, y, z)) + up * r * 0.18
        points = [middle + (side * math.cos(i * math.tau / 4) + up.cross(side) * math.sin(i * math.tau / 4)) * r * 0.26 for i in range(4)] + [middle + up * r * 0.14]
        skin(p, points, [(i, (i + 1) % 4, 4) for i in range(4)], [[up] * 3] * 4, ["yellow" if mat != "yellow" else "orange"] * 4, [0.5] * 4)


@model("prop_flower_white")
def flower_white(m):
    little_flowers(m, [(0.03, 0.01, 0.13), (-0.035, 0.035, 0.1), (-0.01, -0.045, 0.085)], 6, "white", 0.034, 5, 0.6)


@model("prop_flower_yellow")
def flower_yellow(m):
    little_flowers(m, [(0.0, 0.02, 0.11), (0.045, -0.02, 0.08), (-0.045, -0.02, 0.09)], 5, "yellow", 0.032, 6, 0.95)


@model("prop_pebbles")
def pebbles(m):
    luck = Random(12)
    for x, y, r, mat in ((0.0, 0.0, 0.07, "stone"), (0.11, 0.05, 0.045, "concrete"), (-0.1, 0.06, 0.05, "stone"), (0.05, -0.1, 0.04, "stone"), (-0.07, -0.08, 0.03, "concrete"), (0.02, 0.12, 0.028, "stone"), (0.15, -0.05, 0.022, "stone"), (-0.16, -0.01, 0.02, "concrete")):
        boulder(m.root, (x, y, r * 0.2), (r, r * 0.8, r * 0.6), luck, mat, 10, 0.005, (0, 0, luck.uniform(0, 180)))


@model("prop_reeds")
def reeds(m):
    # Bulrushes, for the edge of the water.
    p = m.root
    luck = Random(44)
    for x, y, n in ((0.0, 0.0, 9), (0.11, 0.06, 7), (-0.1, 0.07, 7), (0.03, -0.12, 7)):
        tuft(p, (x, y, 0), n, (0.3, 0.46), luck, 0.024, (0.05, 0.42), light=0.5, round_=0.035)
    for x, y, z, a in ((0.02, 0.01, 0.52, 0.4), (0.12, 0.07, 0.44, 0.1), (-0.09, 0.08, 0.47, 2.4), (0.05, -0.12, 0.4, 5.2), (-0.04, -0.05, 0.36, 4.0)):
        tip = Vector((x + math.cos(a) * 0.05, y + math.sin(a) * 0.05, z))
        p.rod((x, y, -0.01), tip, 0.005, "leaf_light", seg=4)
        p.limb(Vector((x, y, 0)).lerp(tip, 0.78), Vector((x, y, 0)).lerp(tip, 0.95), 0.016, "wood_dark", seg=7)


@model("prop_lily")
def lily(m):
    # Pads that float on 0, with one flower open.
    p = m.root
    luck = Random(51)
    for x, y, r, a in ((0.0, 0.0, 0.15, 200), (0.21, 0.12, 0.1, 70), (-0.17, 0.17, 0.115, 300), (0.13, -0.2, 0.12, 120), (-0.2, -0.13, 0.085, 10)):
        mat, tone = luck.choice(("leaf", "leaf_light", "leaf")), luck.random()
        n = 12
        points = [Vector((x, y, 0.006))]
        for i in range(n + 1):
            b = math.radians(a + 14 + (360 - 28) * i / n)
            points += [Vector((x + math.cos(b) * r * 0.86, y + math.sin(b) * r * 0.86, 0.009)), Vector((x + math.cos(b) * r, y + math.sin(b) * r, 0.02 + 0.006 * math.sin(i * 1.9)))]
        ways = [UP] + [w for i in range(n + 1) for w in (UP, (UP - (points[2 + 2 * i] - points[0]).normalized() * 0.45).normalized())]
        faces = []
        for i in range(n):
            faces += [(0, 1 + 2 * i, 3 + 2 * i), (1 + 2 * i, 2 + 2 * i, 4 + 2 * i, 3 + 2 * i)]
        skin(p, points, faces, [[ways[k] for k in f] for f in faces], [mat, "leaf_light" if mat == "leaf" else "leaf"] * n, [tone] * len(faces))
        for i in range(5):      # Veins.
            b = math.radians(a + 60 + 60 * i)
            way = Vector((math.cos(b), math.sin(b), 0))
            leaf(p, Vector((x, y, 0.0125)) + way * r * 0.08, way, UP, r * 0.72, 0.012, "leaf_light" if mat == "leaf" else "leaf", 0.6, UP, fold=0, droop=0)
    at = (0.03, 0.02, 0.012)
    for count, r, cup, start in ((8, 0.085, 0.45, 0.0), (7, 0.068, 1.0, 0.4), (5, 0.05, 2.0, 0.2)):
        for i in range(count):
            a = start + math.tau * i / count
            out = Vector((math.cos(a), math.sin(a), 0))
            leaf(p, Vector(at) + out * 0.012, out + UP * cup, UP - out * 0.3, r, r * 0.5, "pink" if count == 8 else "white", luck.random(), (UP - out * 0.35).normalized(), fold=-0.2, droop=-0.1)
    p.dome(0.017, (at[0], at[1], 0.02), mat="yellow", seg=8)


@model("prop_mushrooms")
def mushrooms(m):
    p = m.root
    luck = Random(3)
    for x, y, high, r, lean in ((0.0, 0.0, 0.13, 0.062, 5), (0.085, 0.035, 0.085, 0.045, -12), (-0.075, 0.03, 0.095, 0.046, 14), (0.03, -0.085, 0.06, 0.036, -8), (-0.05, -0.06, 0.045, 0.027, 10), (0.05, 0.1, 0.045, 0.026, 6)):
        def one(q):
            q.lathe([(0.0, -0.01), (r * 0.36, -0.01), (r * 0.24, high * 0.5), (r * 0.26, high), (0, high)], mat="bone", seg=8)
            q.lathe([(0, high * 0.86), (r * 0.9, high * 0.82), (r, high * 0.88), (r * 0.86, high + r * 0.32), (r * 0.5, high + r * 0.6), (0, high + r * 0.7)], mat="red", seg=12)
            for w in spread(20, luck, 0.6):
                if w.z > 0.12:
                    flat = math.sqrt(1 - w.z * w.z)
                    dot(q, (w.x * r * 0.97, w.y * r * 0.97, high + r * (0.0 + 0.7 * w.z - 0.05 * flat)), (w.x, w.y, w.z * 1.3), r * luck.uniform(0.13, 0.2), "white")
        p._placed(one, placed((x, y, 0), (lean, lean * 0.6, 0)))
    tuft(p, (-0.02, 0.06, 0), 5, (0.06, 0.09), luck, 0.014)


@model("prop_log")
def log(m):
    # A fallen trunk, with the stump of a branch and a shelf of fungus.
    p = m.root
    luck = Random(26)
    wood(p, [(-0.4, -0.04, 0.085, 0.1), (-0.15, 0.0, 0.085, 0.092), (0.15, 0.02, 0.08, 0.094), (0.4, 0.0, 0.085, 0.086)], 12, 3, ridges=5, knots=0.25, twist=1.0, moss=1700)
    for x, y, s in ((0.404, 0, 1), (-0.406, -0.042, -1)):
        p.cyl(0.074, 0.012, (x, y, 0.085), axis="x", mat="wood", seg=12, bevel=0.003)
        p.ring(0.045, 0.005, (x + s * 0.006, y, 0.085), axis="x", mat="wood_dark", seg=12, sides=4)
        p.cyl(0.018, 0.014, (x + s * 0.001, y, 0.085), axis="x", mat="wood_dark", seg=8, bevel=0)
    wood(p, [(0.1, 0.02, 0.12, 0.04), (0.13, 0.06, 0.2, 0.03), (0.18, 0.09, 0.27, 0.024)], 7, 2, knots=0.3)
    p.cyl(0.018, 0.012, (0.184, 0.093, 0.274), axis=(0.5, 0.3, 0.8), mat="wood", seg=7, bevel=0)
    wood(p, [(-0.2, -0.06, 0.1, 0.028), (-0.24, -0.14, 0.13, 0.022)], 6, 1, knots=0.3)
    for x, z, r in ((0.2, 0.12, 0.045), (0.26, 0.095, 0.035), (0.14, 0.09, 0.03)):
        p.dome(r, (x, -0.07, z), mat="fur", squash=(1, 0.9, 0.35), seg=10)
    for x, y in ((-0.3, 0.1), (0.3, -0.12), (-0.05, -0.13), (0.42, 0.1)):
        tuft(p, (x, y, 0), 6, (0.08, 0.14), luck)


@model("prop_stump")
def stump(m):
    p = m.root
    luck = Random(6)
    wood(p, [(0, 0, -0.03, 0.17), (0, 0, 0.07, 0.125), (0, 0, 0.15, 0.115), (0, 0, 0.2, 0.118)], 14, 2, ridges=6, knots=0.2, twist=0.3, moss=900)
    roots(p, 6, 0.13, 0.27, 0.14, seed=16, moss=900)
    p.cyl(0.1, 0.012, (0, 0, 0.202), (3, 2, 0), mat="wood", seg=16, bevel=0.003)
    for r in (0.035, 0.065, 0.088):
        p.ring(r, 0.0035, (0, 0, 0.209), (3, 2, 0), mat="wood_dark", seg=16, sides=4)
    # The splinter that was left when it went over.
    for x, y, high, wide in ((-0.085, 0.0, 0.27, 0.035), (-0.075, 0.045, 0.245, 0.028), (-0.07, -0.045, 0.235, 0.028), (-0.05, 0.075, 0.225, 0.022)):
        p.hull([(x - 0.018, y - wide, 0.18), (x - 0.018, y + wide, 0.18), (x + 0.02, y - wide * 0.8, 0.18), (x + 0.02, y + wide * 0.8, 0.18), (x - 0.02, y + wide * 0.3, high), (x - 0.012, y - wide * 0.3, high - 0.02)], mat="wood", bevel=0)
    for x, y in ((0.2, -0.14), (-0.2, 0.1), (0.1, 0.22)):
        tuft(p, (x, y, 0), 7, (0.08, 0.15), luck)


@model("prop_shell_cases")
def shell_cases(m):
    # Spent brass, some of it with the grass coming through.
    p = m.root
    luck = Random(10)

    def case(r, long):
        def make(q):
            q.lathe([(0, 0), (r * 1.12, 0), (r * 1.12, long * 0.05), (r * 0.95, long * 0.08), (r, long * 0.12), (r * 0.96, long * 0.72), (r * 0.74, long * 0.82), (r * 0.74, long), (r * 0.58, long)], mat="brass", seg=10)
            q.lathe([(r * 0.58, long), (r * 0.58, long * 0.8), (0, long * 0.8)], mat="black", seg=10)
        return make
    for x, y, r, long, a in ((0.0, 0.0, 0.034, 0.2, 20), (0.05, 0.11, 0.034, 0.2, -35), (-0.1, -0.09, 0.034, 0.2, 75), (0.13, -0.08, 0.022, 0.13, 130), (-0.14, 0.1, 0.022, 0.13, 200), (0.17, 0.06, 0.022, 0.13, 260)):
        p._placed(case(r, long), placed((x, y, r * 1.0), (0, 90 + luck.uniform(-3, 4), a)) @ Matrix.Translation((0, 0, -long / 2)))
    p._placed(case(0.034, 0.2), placed((-0.045, 0.045, 0), (6, 8, 0)))
    tuft(p, (-0.1, 0.02, 0), 6, (0.08, 0.13), luck)
    tuft(p, (0.1, 0.0, 0), 5, (0.06, 0.1), luck)


@model("prop_bones")
def bones(m):
    # Something with horns lay down here.
    p = m.root
    luck = Random(20)

    def skull(q):
        q.ball(0.075, (0, 0, 0), mat="bone", squash=(1.15, 0.95, 0.85), seg=10)
        q.hull([(0.03, -0.055, -0.03), (0.03, 0.055, -0.03), (0.03, -0.05, 0.045), (0.03, 0.05, 0.045), (0.19, -0.032, -0.045), (0.19, 0.032, -0.045), (0.18, -0.026, 0.0), (0.18, 0.026, 0.0)], mat="bone", bevel=0.01)
        for s in (-1, 1):
            q.ball(0.026, (0.052, s * 0.052, 0.018), mat="black", squash=(1.1, 0.6, 0.9), seg=8)
            q.ball(0.012, (0.182, s * 0.013, -0.01), mat="black", squash=(0.8, 0.8, 1.2), seg=6)
            q.pipe([(-0.02, s * 0.055, 0.035), (-0.03, s * 0.13, 0.055), (0.0, s * 0.175, 0.11), (0.04, s * 0.175, 0.16)], 0.021, "wood_dark", 7, 3, r2=0.004)
        for i in range(4):
            both(lambda s: q.box((0.016, 0.012, 0.02), (0.1 + i * 0.022, s * 0.031, -0.045), mat="bone", bevel=0))
    p._placed(skull, placed((0.1, -0.06, 0.06), (8, 6, -22)))
    for i, x in enumerate((-0.08, -0.14, -0.2, -0.26)):
        big = 1.0 - 0.13 * i
        both(lambda s: p.pipe([(x, 0.08, 0.022), (x - 0.01, 0.08 + s * 0.075 * big, 0.07 * big), (x + 0.005, 0.08 + s * 0.085 * big, 0.13 * big), (x + 0.015, 0.08 + s * 0.035 * big, 0.19 * big)], 0.0105, "bone", 5, 2, r2=0.005))
    for i in range(6):
        p.ball(0.02, (-0.04 - i * 0.05, 0.08, 0.018), mat="bone", squash=(0.8, 1.1, 1), seg=6)

    def long_bone(q):
        q.rod((-0.08, 0, 0), (0.08, 0, 0), 0.0135, "bone", seg=8)
        for x in (-0.085, 0.085):
            both(lambda s: q.ball(0.02, (x, s * 0.013, 0), mat="bone", seg=7))
    p._placed(long_bone, placed((-0.08, -0.13, 0.018), (0, 0, 35)))
    p._placed(long_bone, placed((-0.02, -0.17, 0.03), (0, 8, -30)))
    tuft(p, (-0.2, 0.0, 0), 7, (0.08, 0.15), luck)
    tuft(p, (0.05, 0.12, 0), 5, (0.07, 0.12), luck)


# ---- What stands far away ----

def cushions(p, spots, seed, share=0.35):
    """Fat pads of moss, each an (x, y, z, radius)."""
    leaves(p, [(x, y, z, r, r, r * share) for x, y, z, r in spots], sum(round(900 * r * r) + 8 for *_, r in spots), long=(0.045, 0.075), wide=0.8, seed=seed, light=0.2, mats=("moss", "leaf"), core=0.95, hang=0.6, lift=0.35, below=0.0)


@model("prop_far_tank")
def far_tank(m):
    # A heavy tank from the old war, down on its belly, with a tree up through its engine.
    p = m.root
    luck = Random(101)

    def hull(q):
        q.hull([(x, y, z) for y in (-0.42, 0.42) for x, z in ((-1.25, 0.3), (-1.3, 0.62), (0.95, 0.62), (1.38, 0.42), (1.1, 0.14), (-1.1, 0.14))], mat="rust", bevel=0.025)
        q.box((1.9, 1.36, 0.05), (-0.22, 0, 0.6), mat="rust_dark", bevel=0.012)
        for s in (-1, 1):
            # The tracks: a dark belt round the wheels, and the wheels showing.
            line = [(-1.22, 0.36), (-1.1, 0.17), (-0.85, 0.03), (0.8, 0.03), (1.1, 0.2), (1.2, 0.38), (1.06, 0.55), (-1.05, 0.55)]
            q.slab(line, 0.27, (0, s * 0.56, 0), plane="xz", mat="iron", bevel=0.02)
            for (x0, z0), (x1, z1) in zip(line[1:5], line[2:6]):
                count = max(1, round(math.dist((x0, z0), (x1, z1)) / 0.12))
                for i in range(count):
                    t = (i + 0.5) / count
                    q.box((0.075, 0.3, 0.03), (x0 + (x1 - x0) * t, s * 0.56, z0 + (z1 - z0) * t), (0, -math.degrees(math.atan2(z1 - z0, x1 - x0)), 0), "rust_dark", 0)
            for i, x in enumerate((-0.84, -0.5, -0.16, 0.18, 0.52, 0.84)):
                if s < 0 and i == 4:      # One has come off.
                    continue
                q.cyl(0.155, 0.05, (x, s * 0.7, 0.19), axis="y", mat="rust_dark", seg=12, bevel=0)
                q.cyl(0.055, 0.03, (x, s * 0.735, 0.19), axis="y", mat="rust", seg=6, bevel=0)
            q.slab(cog_line(0.15, 9, 0.035), 0.06, (1.02, s * 0.7, 0.37), plane="xz", mat="rust_dark", bevel=0)
            q.cyl(0.12, 0.05, (-1.05, s * 0.7, 0.37), axis="y", mat="rust_dark", seg=12)
            q.box((0.5, 0.29, 0.03), (0.98, s * 0.56, 0.58), (0, 16, 0), mat="rust" if s > 0 else "rust_dark", bevel=0.008)
            q.box((0.36, 0.17, 0.12), (-0.75, s * 0.58, 0.67), mat="olive", bevel=0.014)
        q.box((0.3, 0.02, 0.05), (1.2, 0.0, 0.5), (0, 26, 90), mat="rust_dark", bevel=0.005)
        q.tube(0.05, 0.08, 0.012, (1.13, -0.3, 0.6), axis="x", mat="iron", seg=10)
        q.box((0.44, 0.54, 0.02), (-0.98, 0, 0.63), mat="rust", bevel=0)
        for i in range(6):
            q.box((0.035, 0.5, 0.02), (-1.15 + i * 0.066, 0, 0.642), mat="black", bevel=0)
    p._placed(hull, placed((0, 0, -0.08), (4, 5, 0)))

    def turret(q):
        q.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.55, 0.26, 0), (-0.5, 0.2, 0.3), (0.2, 0.22, 0.32), (0.5, 0.16, 0.2), (0.52, 0.2, 0.02), (0.1, 0.42, 0.02), (0.0, 0.36, 0.26), (-0.3, 0.38, 0.02))], mat="rust", bevel=0.025)
        q.box((0.16, 0.3, 0.2), (0.52, 0, 0.12), mat="rust_dark", bevel=0.02)
        q.rod((0.55, 0, 0.12), (1.15, 0, 0.09), 0.055, "rust", seg=12, r2=0.048)
        q.rod((1.13, 0, 0.09), (1.62, 0.0, 0.0), 0.045, "rust", seg=12, r2=0.042)
        q.tube(0.066, 0.17, 0.02, (1.67, 0, -0.008), (0, 10.4, 0), axis="x", mat="rust_dark", seg=12)
        q.cyl(0.13, 0.06, (-0.12, 0.13, 0.33), mat="rust_dark", seg=14)
        q.cyl(0.1, 0.02, (-0.12, 0.13, 0.36), mat="black", seg=14, bevel=0)
        q.cyl(0.115, 0.025, (-0.26, 0.13, 0.45), (0, -68, 0), mat="rust", seg=14)
        q.cyl(0.09, 0.05, (-0.1, -0.16, 0.33), mat="rust_dark", seg=12)
        for i in range(4):
            dot(q, (-0.42 + i * 0.18, -0.16, 0.315), UP, 0.022, "rust_dark")
        q.rod((-0.4, 0.2, 0.28), (-0.55, 0.26, 0.75), 0.008, "iron", seg=5)
    p._placed(turret, placed((0.2, 0, 0.54), (7, 6, -17)))
    overgrow(p, 0, 120, luck, (0.06, 0.11), 0.6, patchy=0.98, grain=2.6)
    cushions(p, [(0.75, 0.35, 0.56, 0.17), (-0.15, -0.55, 0.57, 0.16), (1.0, -0.1, 0.5, 0.15)], 104)
    # The tree.
    wood(p, [(-0.9, 0.1, 0.3, 0.17), (-0.88, 0.1, 0.62, 0.15), (-0.8, 0.02, 1.05, 0.115), (-0.9, 0.0, 1.5, 0.035)], 10, 3, ridges=5, knots=0.3, moss=300)
    roots(p, 5, 0.16, 0.45, 0.3, seed=5, at=(-0.9, 0.1))
    for a, far in ((0.4, 0.62), (2.0, 0.7), (3.6, 0.6), (5.2, 0.66)):
        x, y = -0.9 + math.cos(a) * far, 0.1 + math.sin(a) * far
        wood(p, [(-0.9 + math.cos(a) * 0.1, 0.1 + math.sin(a) * 0.1, 0.62, 0.06), (-0.9 + math.cos(a) * far * 0.6, 0.1 + math.sin(a) * far * 0.6, 0.66, 0.045), (x, y, 0.5, 0.02)], 5, 2)
    tips = [(-0.45, -0.2, 1.72), (-0.65, 0.45, 1.85), (-1.3, 0.3, 1.7), (-1.25, -0.4, 1.85)]
    limbs(p, tips, (-0.86, 0.0, 1.3), 0.06)
    leaves(p, [(x, y, z, 0.36, 0.36, 0.26) for x, y, z in tips] + [(-0.9, 0.0, 2.15, 0.42, 0.42, 0.3), (-0.9, 0, 1.85, 0.45, 0.45, 0.25)], 540, long=(0.1, 0.16), seed=102)
    leaves(p, [(1.25, 0.62, 0.08, 0.28, 0.24, 0.2), (0.4, -0.95, 0.05, 0.3, 0.2, 0.2), (-0.2, -0.9, 0.03, 0.22, 0.16, 0.14), (-1.4, -0.5, 0.08, 0.28, 0.3, 0.24), (0.1, 0.95, 0.06, 0.34, 0.22, 0.2)], 210, long=(0.08, 0.13), seed=103, light=0.45, below=0.05)
    for _ in range(9):
        a = luck.random() * math.tau
        tuft(p, (math.cos(a) * 1.4, math.sin(a) * 0.95, 0), 6, (0.16, 0.3), luck, 0.03, round_=0.05)
    grow(p, 1)


@model("prop_far_tower")
def far_tower(m):
    # A watchtower of cast concrete that a shell took the corner off.
    p = m.root
    luck = Random(111)
    boulder(p, (0, 0, -0.05), (0.85, 0.85, 0.2), luck, "earth", 22, 0)
    p.box((1.05, 1.05, 0.3), (0, 0, 0.1), mat="concrete", bevel=0.03, taper=(0.94, 0.94))
    shaft, high = 0.78, 2.05
    for i, (turn, holes) in enumerate(((0, ((3, 5, 0.0, 0.8),)), (90, ((3, 5, 1.15, 1.45),)), (180, ()), (270, ((3, 5, 1.15, 1.45),)))):
        a = math.radians(turn)
        base = Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0, -shaft / 2 + 0.06, 0.2))
        rampart(p, [high + 0.05 * math.sin(k * 2.2 + i) for k in range(9)], shaft, 0.12, base, rows=9, rough=0.018, holes=[(c, d, e, f) for c, d, e, f in holes], bumpy=5)
    p.box((shaft * 0.75, shaft * 0.75, high), (0, 0, 0.2 + high / 2), mat="black", bevel=0)
    # Lines left by the mould.
    for z in (0.62, 1.05, 1.5, 1.95):
        p.box((shaft + 0.02, shaft + 0.02, 0.025), (0, 0, z), mat="stone", bevel=0)
    # The cabin, wider than its shaft, on brackets.
    wide = 1.2
    p.box((wide + 0.08, wide + 0.08, 0.12), (0, 0, 2.2), mat="concrete", bevel=0.02)
    for x, y, a in ((0, -1, 0), (1, 0, 90), (0, 1, 180), (-1, 0, 270)):
        for off in (-0.28, 0.28):
            p._placed(lambda q: q.hull([(off + w, -0.38, z) for w in (-0.05, 0.05) for z in (1.9, 2.18)] + [(off + w, -0.6, 2.18) for w in (-0.05, 0.05)] + [(off + w, -0.6, 2.13) for w in (-0.05, 0.05)], mat="concrete", bevel=0.01), placed((0, 0, 0), (0, 0, a)))
    whole = [0.72] * 11
    walls = ((0, [0.72, 0.72, 0.71, 0.72, 0.72, 0.7, 0.64, 0.5, 0.42, 0.24, 0.15], ((1, 5, 0.26, 0.48),)), (90, [0.12, 0.2, 0.32, 0.36, 0.55, 0.68, 0.72, 0.72, 0.72, 0.72, 0.72], ((5, 9, 0.26, 0.48),)), (180, whole, ((2, 8, 0.26, 0.48),)), (270, whole, ((2, 8, 0.26, 0.48),)))
    for turn, tops, holes in walls:
        rampart(p, tops, wide, 0.11, Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation((0, -wide / 2 + 0.055, 2.25)), rows=6, rough=0.014, holes=holes, bumpy=6)
    p.box((1.0, 1.0, 0.02), (0, 0, 2.27), mat="dark", bevel=0)
    # What's left of the roof.
    p.slab([(-0.7, -0.7), (0.16, -0.7), (0.2, -0.52), (0.08, -0.4), (0.24, -0.2), (0.38, -0.24), (0.42, 0.0), (0.56, 0.02), (0.7, 0.16), (0.7, 0.7), (-0.7, 0.7)], 0.11, (0, 0, 3.0), mat="concrete", bevel=0.018)
    for points in ([(0.14, -0.5, 3.0), (0.32, -0.52, 2.98), (0.42, -0.56, 2.84)], [(0.2, -0.24, 3.0), (0.42, -0.36, 3.02), (0.5, -0.42, 2.93)], [(0.4, -0.06, 3.0), (0.56, -0.2, 2.97), (0.6, -0.26, 2.8)], [(0.55, 0.1, 3.0), (0.62, -0.1, 3.04)], [(0.36, -0.545, 2.6), (0.42, -0.55, 2.8)], [(0.545, -0.3, 2.55), (0.56, -0.32, 2.74), (0.5, -0.36, 2.82)]):
        p.pipe(points, 0.014, "rust", 5, 2)
    # A dead searchlight, a ladder, a door, and a hand rail.
    p.rod((-0.42, 0.4, 3.0), (-0.42, 0.4, 3.22), 0.03, "iron")
    p.cyl(0.13, 0.17, (-0.38, 0.36, 3.3), axis=(0.8, -0.5, 0.1), mat="iron", r2=0.17, seg=14)
    p.cyl(0.145, 0.02, (-0.305, 0.313, 3.309), axis=(0.8, -0.5, 0.1), mat="glass_dark", seg=14, bevel=0)
    for x in (-0.27, -0.09):
        p.rod((x + 0.42, -0.45, 0.55), (x + 0.42, -0.45, 2.15), 0.014, "rust", seg=5)
    for i in range(11):
        if i not in (3, 7, 8):
            p.rod((0.15, -0.45, 0.62 + i * 0.14), (0.33, -0.45, 0.62 + i * 0.14 - (0.05 if i == 5 else 0)), 0.011, "rust", seg=4)
    p.box((0.2, 0.03, 0.62), (-0.16, -0.5, 0.52), (0, 5, -62), mat="rust", bevel=0.008)
    # What fell off it.
    for x, y, r in ((0.75, -0.55, 0.2), (0.5, -0.78, 0.14), (0.82, -0.2, 0.13), (0.98, -0.7, 0.1), (-0.7, -0.5, 0.12), (0.62, 0.6, 0.13)):
        boulder(p, (x, y, r * 0.3), (r, r * 0.8, r * 0.65), luck, "concrete", 13, 0, (0, 0, luck.uniform(0, 180)))
    overgrow(p, 0, 140, luck, (0.055, 0.1), 0.6, patchy=1.0, grain=2.6)
    cushions(p, [(-0.45, -0.45, 3.06, 0.16), (0.1, 0.45, 3.06, 0.2), (-0.5, 0.1, 3.06, 0.13)], 113)
    ivy(p, (-0.12, -0.395, 0.2), (1, 0, 0), (0, -1, 0), 0.78, 1.95, 280, luck, (0.065, 0.11), shape=lambda u, v: u < 0.2 - 0.95 * v + 0.6 * noise.noise(Vector((u * 2, v * 6, 1))))
    ivy(p, (0.395, 0.1, 0.2), (0, 1, 0), (1, 0, 0), 0.75, 1.6, 210, luck, (0.065, 0.11), shape=lambda u, v: u > -0.15 + 1.1 * v + 0.6 * noise.noise(Vector((u * 2, v * 6, 5))))
    ivy(p, (-0.3, -0.605, 2.2), (1, 0, 0), (0, -1, 0), 0.6, 0.7, 90, luck, (0.06, 0.1), ("moss", "leaf"), lambda u, v: v > 0.55 + 0.6 * noise.noise(Vector((u * 5, 0, 8))))
    leaves(p, [(-0.72, -0.42, 0.12, 0.3, 0.3, 0.24), (0.55, -0.62, 0.05, 0.26, 0.22, 0.17), (0.72, 0.3, 0.1, 0.3, 0.32, 0.26), (-0.65, 0.55, 0.1, 0.34, 0.3, 0.26)], 400, long=(0.08, 0.13), seed=112, light=0.4, below=0.05)
    for _ in range(12):
        a = luck.random() * math.tau
        tuft(p, (math.cos(a) * 0.95, math.sin(a) * 0.95, 0), 6, (0.16, 0.28), luck, 0.03, round_=0.05)
    grow(p, 1)


@model("prop_far_pylon")
def far_pylon(m):
    # It carried the wires across the valley, and now it's only waiting to fall.
    p = m.root
    luck = Random(121)

    def lattice(q):
        def half(z):
            return 0.55 - 0.42 * min(z / 2.5, 1) - 0.05 * max(z - 2.5, 0) / 1.5
        levels = [-0.1, 0.62, 1.2, 1.7, 2.12, 2.5, 2.85, 3.2, 3.55, 3.85]
        corners = ((1, 1), (-1, 1), (-1, -1), (1, -1))
        for low, high in zip(levels, levels[1:]):
            a, b = half(low), half(high)
            for x, y in corners:
                q.beam((x * a, y * a, low), (x * b, y * b, high), (0.055, 0.055) if low < 2.4 else (0.042, 0.042), "iron", 0)
            for i in range(4):
                (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 4]
                if (low, i) not in ((1.2, 3), (2.85, 1)):      # Struts that somebody has had away.
                    q.beam((x0 * a, y0 * a, low), (x1 * b, y1 * b, high), (0.026, 0.026), "rust", 0)
                q.beam((x1 * a, y1 * a, low), (x0 * b, y0 * b, high), (0.026, 0.026), "rust", 0)
                q.beam((x0 * b, y0 * b, high), (x1 * b, y1 * b, high), (0.03, 0.03), "iron", 0)
        q.hull([(x * 0.09, y * 0.09, 3.85) for x, y in corners] + [(0, 0, 4.12)], mat="iron", bevel=0.005)
        for z, far in ((2.5, 0.95), (3.02, 1.15), (3.55, 0.8)):
            for s in (-1, 1):
                w = half(z)
                drop = -0.22 if (z, s) == (3.02, 1) else 0
                tip = (0, s * far, z + 0.08 + drop)
                for x in (-1, 1):
                    q.beam((x * w, s * w * 0.8, z), tip, (0.034, 0.034), "iron", 0)
                    q.beam((x * w, s * w * 0.8, z + 0.3), tip, (0.03, 0.03), "iron", 0)
                for t in (0.35, 0.68):
                    y = s * (w * 0.8 + (far - w * 0.8) * t)
                    up = z + (0.08 + drop) * t
                    q.beam((w * (1 - t), y, up), (w * (1 - t), y, up + 0.3 * (1 - t)), (0.022, 0.022), "rust", 0)
                    q.beam((-w * (1 - t), y, up), (w * (1 - t), y, up), (0.022, 0.022), "rust", 0)
                # The glass discs the wires hung from.
                if (z, s) != (2.5, -1):
                    q.rod((0, s * far, z + 0.06 + drop), (0, s * far, z - 0.24 + drop), 0.012, "dark", seg=5)
                    for i in range(4):
                        q.cyl(0.052, 0.03, (0, s * far, z - 0.03 - i * 0.055 + drop), mat="teal", r2=0.03, seg=9, bevel=0)
    base = placed((0.1, 0.12, 0), (-9, 5, 14))
    p._placed(lattice, base)
    for (y, z), way in (((0.95, 2.32), (0.3, 0.45)), ((-1.15, 2.84), (0.5, -0.35)), ((-0.8, 3.36), (-0.6, -0.4))):
        top = base @ Vector((0, y, z))
        far = [top + Vector((way[0] * t, way[1] * t, 0)) * 0.8 - UP * (top.z * t ** 1.5) * 1.0 for t in (0, 0.25, 0.5, 0.75, 1.0)]
        far[-1].z = 0.02
        p.pipe(far, 0.013, "black", 4, 3)
    # Its feet, in lumps of concrete, one of them pulled right up.
    for x, y, z, tilt in ((0.62, 0.62, 0.02, 4), (-0.38, 0.75, 0.05, 6), (-0.55, -0.35, 0.12, -14), (0.5, -0.48, 0.09, -11)):
        p.box((0.32, 0.32, 0.3), (x, y, z), (tilt, 5, 14), mat="concrete", bevel=0.025, taper=(0.75, 0.75))
    overgrow(p, 0, 60, luck, (0.05, 0.09), 0.7, patchy=0.8)
    leaves(p, [(0.45, -0.65, 0.08, 0.32, 0.3, 0.24), (-0.7, -0.15, 0.1, 0.3, 0.34, 0.28), (0.75, 0.4, 0.05, 0.26, 0.3, 0.2), (-0.2, 0.85, 0.08, 0.34, 0.26, 0.24), (0.0, 0.1, 0.05, 0.4, 0.4, 0.2)], 620, long=(0.08, 0.13), seed=122, light=0.4, below=0.05)
    # Ivy has got a good way up one leg.
    for i in range(110):
        t = luck.random() ** 1.5
        spot = base @ Vector((0.55 - 0.42 * t * 0.75, -0.55 + 0.42 * t * 0.75, 1.9 * t))
        way = Vector((luck.uniform(-1, 1), luck.uniform(-1, 1), luck.uniform(-0.8, 0.3))).normalized()
        out = Vector((way.x + 0.5, way.y - 0.5, 0.4)).normalized()
        leaf(p, spot + way * 0.03, way, out, luck.uniform(0.07, 0.12), 0.07, luck.choice(("leaf", "leaf", "leaf_light")), luck.random(), out)
    for _ in range(12):
        a = luck.random() * math.tau
        tuft(p, (math.cos(a) * 0.9, math.sin(a) * 0.9, 0), 6, (0.16, 0.3), luck, 0.03, round_=0.05)
    grow(p, 1)


@model("prop_far_house")
def far_house(m):
    # A stone cottage whose roof fell in before anybody here was born.
    p = m.root
    luck = Random(131)
    long, deep, thick = 2.5, 1.7, 0.2

    def gable(i, n, side, peak, broken):
        t = abs(i / n * 2 - 1)
        return side + (peak - side) * (1 - t) + (0.05 * math.sin(i * 3.1) if broken else 0.02 * math.sin(i * 2.3))
    front = [1.0, 1.02, 0.98, 1.0, 1.03, 1.0, 0.86, 0.9, 0.7, 0.6, 0.74, 0.9, 0.98, 1.02, 0.97, 1.0]
    back = [1.0, 0.98, 0.8, 0.72, 0.6, 0.55, 0.62, 0.85, 1.0, 1.02, 1.0, 0.98, 1.0, 1.02, 0.95, 1.0]
    walls = [(front, long, (0, -deep / 2 + thick / 2, 0), 0, ((2, 5, 0.38, 0.75), (6, 9, -0.1, 0.72), (11, 14, 0.38, 0.75))),
             (back, long, (0, deep / 2 - thick / 2, 0), 180, ((9, 12, 0.38, 0.75),)),
             ([gable(i, 12, 1.0, 1.72, False) for i in range(13)], deep, (-long / 2 + thick / 2, 0, 0), -90, ()),
             ([gable(i, 12, 0.95, 1.6, True) * (1 if i < 7 else 1 - 0.07 * (i - 6)) for i in range(13)], deep, (long / 2 - thick / 2, 0, 0), 90, ((5, 8, 0.55, 0.95),))]
    for tops, wide, at, turn, holes in walls:
        base = placed(at, (0, 0, turn))
        rampart(p, tops, wide, thick, base, "stone", 6, 0.02, -0.05, holes, bumpy=6)
        # Stones that stand out of the plaster, and square ones round the openings.
        cols = len(tops) - 1
        for _ in range(int(wide * 14)):
            u, z = luck.uniform(-0.47, 0.47) * wide, luck.random()
            i = (u / wide + 0.5) * cols
            top = min(tops[int(i)], tops[min(int(i) + 1, cols)])
            z *= top - 0.08
            z = round(z / 0.095) * 0.095 + 0.05
            if z > top - 0.05 or any(a - 0.4 < i < b + 0.4 and low - 0.08 < z < high + 0.1 for a, b, low, high in holes):
                continue
            q = base @ Vector((u, -thick / 2, z))
            stone(p, (luck.uniform(0.12, 0.2), 0.05, 0.085), q, luck, (0, 0, turn), luck.choice(("stone", "stone", "concrete")), 0.2, 0)
        for a, b, low, high in holes:
            x0, x1 = (a / cols - 0.5) * wide, (b / cols - 0.5) * wide
            stone(p, (x1 - x0 + 0.22, thick + 0.06, 0.1), base @ Vector(((x0 + x1) / 2, 0, high + 0.04)), luck, (0, 0, turn), "concrete", 0.1)
            if low > 0:
                stone(p, (x1 - x0 + 0.16, thick + 0.1, 0.06), base @ Vector(((x0 + x1) / 2, 0, low - 0.02)), luck, (0, 0, turn), "concrete", 0.1)
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        for k in range(8):
            wide = (0.3, 0.24) if k % 2 else (0.24, 0.3)
            stone(p, (*wide, 0.115), (x * (long / 2 - wide[0] / 2 + 0.02), y * (deep / 2 - wide[1] / 2 + 0.02), 0.05 + k * 0.12), luck, (0, 0, luck.uniform(-2, 2)), luck.choice(("concrete", "stone")), 0.12, 0)
    # The chimney still stands, and so do a few rafters.
    for k in range(4):
        stone(p, (0.3, 0.38, 0.14), (-long / 2 + 0.13, 0, 1.68 + k * 0.135), luck, (0, 0, luck.uniform(-3, 3)), "stone", 0.12, 0.014)
    p.box((0.36, 0.44, 0.06), (-long / 2 + 0.13, 0, 2.22), (2, 1, 0), mat="concrete", bevel=0.014)
    p.tube(0.07, 0.16, 0.02, (-long / 2 + 0.13, 0.06, 2.31), mat="copper", seg=10)
    p.beam((-1.15, 0, 1.66), (0.25, 0.03, 1.6), (0.07, 0.09), "wood_dark")
    for x, s, end in ((-0.95, -1, 1.0), (-0.95, 1, 1.0), (-0.45, 1, 1.0), (-0.45, -1, 0.72), (0.1, -1, 1.0)):
        p.beam((x, 0, 1.66), (x + 0.02, s * (deep / 2 - 0.04) * end, 1.66 - 0.68 * end), (0.055, 0.065), "wood_dark")
    p.beam((0.2, 0.1, 0.05), (0.75, -0.55, 1.05), (0.06, 0.07), "wood_dark")
    p.beam((0.9, 0.5, 0.05), (0.15, 0.2, 0.5), (0.06, 0.07), "wood_dark")
    p.box((0.38, 0.035, 0.62), (0.1, -0.92, 0.3), (-14, 0, 24), mat="wood", bevel=0.008)
    p.box((long - 0.3, deep - 0.3, 0.06), (0, 0, 0.02), mat="earth", bevel=0)
    for x, y, r in ((0.35, -1.08, 0.13), (0.0, 1.05, 0.15), (1.42, -0.3, 0.13), (1.4, 0.35, 0.16), (-0.45, 1.05, 0.12), (0.6, 0.0, 0.2), (0.55, -1.0, 0.09)):
        boulder(p, (x, y, r * 0.3), (r, r * 0.8, r * 0.65), luck, "stone", 12, 0, (0, 0, luck.uniform(0, 180)))
    overgrow(p, 0, 90, luck, (0.06, 0.11), 0.6, patchy=0.95, grain=2.6)
    ivy(p, (-0.92, -deep / 2 - 0.03, 0), (1, 0, 0), (0, -1, 0), 0.7, 1.0, 170, luck, (0.065, 0.11), shape=lambda u, v: v < 0.95 - 0.9 * max(0, u + 0.35) + 0.5 * noise.noise(Vector((u * 3, v * 4, 2))) - 0.1)
    ivy(p, (long / 2 + 0.03, 0.45, 0), (0, 1, 0), (1, 0, 0), 0.8, 1.05, 200, luck, (0.065, 0.11), shape=lambda u, v: v < 0.35 + 0.65 * max(0, u + 0.3) + 0.6 * noise.noise(Vector((u * 3, v * 4, 7))))
    # Somebody else lives indoors now.
    wood(p, [(0.75, 0.3, 0.0, 0.08), (0.72, 0.28, 0.6, 0.06), (0.78, 0.25, 1.2, 0.045)], 7, 2, ridges=3)
    limbs(p, [(1.05, 0.35, 1.45), (0.6, 0.5, 1.5), (0.6, 0.0, 1.45)], (0.76, 0.26, 1.0), 0.035, 5)
    leaves(p, [(1.02, 0.36, 1.5, 0.27, 0.27, 0.2), (0.58, 0.5, 1.55, 0.27, 0.27, 0.2), (0.62, 0.0, 1.5, 0.25, 0.25, 0.19), (0.76, 0.28, 1.76, 0.28, 0.28, 0.2)], 290, long=(0.08, 0.13), seed=132)
    leaves(p, [(-0.75, 0.1, 0.1, 0.35, 0.35, 0.25), (1.2, -0.95, 0.08, 0.28, 0.24, 0.22), (-1.35, 0.6, 0.08, 0.24, 0.32, 0.24)], 260, long=(0.08, 0.13), seed=133, light=0.4, below=0.05)
    for _ in range(12):
        a = luck.random() * math.tau
        tuft(p, (math.cos(a) * 1.5, math.sin(a) * 1.08, 0), 6, (0.16, 0.28), luck, 0.03, round_=0.05)
    grow(p, 1)


@model("prop_far_mech")
def far_mech(m):
    # It sat down when the war stopped, and nobody ever told it to get up.
    p = m.root
    luck = Random(141)
    # The legs, out in front, with the knees up a bit.
    for s in (-1, 1):
        out = 1.0 if s < 0 else 1.25
        p.ball(0.27, (0.12, s * 0.42, 0.36), mat="iron", seg=12)
        knee = Vector((0.85, s * 0.55 * out, 0.62 if s < 0 else 0.34))
        p.beam((0.15, s * 0.42, 0.36), knee, (0.36, 0.34), "olive", 0.03, (0.85, 0.85))
        p.cyl(0.21, 0.44, knee, axis="y", mat="iron", seg=14)
        p.cyl(0.11, 0.5, knee, axis="y", mat="rust_dark", seg=10)
        ankle = Vector((1.5, s * 0.6 * out, 0.16))
        p.beam(knee, ankle, (0.3, 0.32), "iron", 0.03, (0.8, 0.8))
        p.beam(knee + Vector((0.1, 0, 0.16)), ankle + Vector((-0.05, 0, 0.18)), (0.32, 0.1), "olive", 0.02, (0.8, 1))
        p.box((0.2, 0.42, 0.52), ankle + Vector((0.14, 0, 0.14)), (0, 14, s * -9), mat="rust_dark", bevel=0.03)
        for y in (-0.13, 0.0, 0.13):
            p.box((0.16, 0.11, 0.2), ankle + Vector((0.12, y, 0.48)), (0, 18, s * -9), mat="iron", bevel=0.02)
    p.box((0.55, 0.75, 0.4), (-0.05, 0, 0.3), mat="iron", bevel=0.04)

    def torso(q):
        q.box((0.6, 0.62, 0.35), (0, 0, 0.12), mat="iron", bevel=0.03)
        for i in range(3):
            q.box((0.64, 0.66, 0.035), (0, 0, 0.04 + i * 0.1), mat="rust_dark", bevel=0.01)
        q.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.42, 0.42, 0.3), (0.4, 0.38, 0.3), (0.55, 0.5, 0.62), (0.4, 0.55, 1.12), (-0.42, 0.55, 1.15), (-0.55, 0.45, 0.7))], mat="olive", bevel=0.04)
        # Its chest: a hatch hanging open over nothing, and a hole that let the war in.
        q.box((0.05, 0.44, 0.36), (0.5, -0.06, 0.8), (0, -14, 0), mat="black", bevel=0)
        for y, z, wide, high in ((-0.06, 0.985, 0.52, 0.05), (-0.06, 0.61, 0.52, 0.05), (-0.3, 0.8, 0.05, 0.42), (0.18, 0.8, 0.05, 0.42)):
            q.box((0.06, wide, high), (0.535 - (z - 0.8) * 0.25, y, z), (0, -14, 0), mat="rust", bevel=0.012)
        q.box((0.04, 0.42, 0.36), (0.72, 0.32, 0.8), (0, -10, 62), mat="olive", bevel=0.015)
        q.cyl(0.11, 0.05, (0.08, -0.55, 0.62), axis="-y", mat="black", seg=9, bevel=0)
        q.box((0.04, 0.4, 0.4), (-0.5, 0, 0.8), (0, 8, 0), mat="rust_dark", bevel=0.01)
        for i in range(4):
            q.box((0.05, 0.32, 0.05), (-0.505, 0, 0.67 + i * 0.09), (0, 8, 0), mat="black", bevel=0)
        for y in (-0.26, 0.26):
            q.cyl(0.09, 0.45, (-0.46, y, 1.2), (6, -10, 0), mat="iron", seg=12)
            q.tube(0.105, 0.1, 0.02, (-0.51, y * 1.05, 1.46), (6, -10, 0), mat="rust_dark", seg=10, bevel=0)
        for y in (-0.4, 0.4):
            dot(q, (0.43, y, 1.05), (1, 0, 0.3), 0.035, "iron")
            dot(q, (0.52, y, 0.52), (1, 0, -0.3), 0.035, "iron")
        # The shoulders.
        for s in (-1, 1):
            q.ball(0.26, (-0.02, s * 0.6, 0.92), mat="iron", seg=10)
            q.hull([(x, s * y, z) for x, y, z in ((-0.32, 0.55, 1.12), (0.3, 0.55, 1.12), (-0.36, 0.95, 0.98), (0.34, 0.95, 0.98), (-0.3, 0.98, 0.72), (0.28, 0.98, 0.72), (-0.26, 0.5, 1.24), (0.24, 0.5, 1.24))], mat="olive", bevel=0.03)
            q.box((0.4, 0.02, 0.07), (0, s * 0.985, 0.84), (s * 8, 0, 0), mat="cream", bevel=0.004)
    base = placed((-0.1, 0, 0.42), (-4, 9, 0))
    p._placed(torso, base)

    def head(q):
        q.cyl(0.16, 0.2, (0, 0, -0.02), mat="rust_dark", seg=12)
        q.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.26, 0.2, 0.04), (0.28, 0.17, 0.02), (0.36, 0.13, 0.12), (0.28, 0.18, 0.34), (0.05, 0.2, 0.44), (-0.24, 0.17, 0.36))], mat="olive", bevel=0.03)
        q.box((0.05, 0.34, 0.1), (0.315, 0, 0.22), (0, -22, 0), mat="black", bevel=0.01)
        q.tube(0.055, 0.07, 0.014, (0.33, -0.08, 0.215), (0, -22, 0), axis="x", mat="iron", seg=12, inside="glass_dark")
        q.tube(0.055, 0.07, 0.014, (0.33, 0.08, 0.215), (0, -22, 0), axis="x", mat="iron", seg=12)
        q.box((0.2, 0.38, 0.03), (0.25, 0, 0.32), (0, 18, 0), mat="rust", bevel=0.01)
        q.rod((-0.12, 0.18, 0.3), (-0.3, 0.24, 0.72), 0.012, "iron", seg=5)
        for i in range(3):
            q.box((0.03, 0.17, 0.018), (0.345, 0, 0.12 - i * 0.032), mat="dark", bevel=0)
    p._placed(head, base @ placed((0.27, -0.03, 1.2), (12, 8, -16)))
    # The arms, hanging, with their hands on the ground.
    for s in (-1, 1):
        shoulder = base @ Vector((0.0, s * 0.82, 0.85))
        elbow = Vector((0.0 if s < 0 else -0.1, s * 1.12, 0.62))
        hand = Vector((0.5, s * 1.2, 0.13)) if s < 0 else Vector((0.25, s * 1.32, 0.12))
        p.beam(shoulder, elbow, (0.2, 0.2), "iron", 0.02)
        p.cyl(0.15, 0.26, elbow, axis="y", mat="rust_dark", seg=12)
        p.beam(elbow, hand, (0.27, 0.27), "olive", 0.03, (0.85, 0.85))
        p.beam(elbow.lerp(hand, 0.55), elbow.lerp(hand, 0.72), (0.27, 0.27), "rust", 0.01)
        way = (hand - elbow).normalized()
        p.box((0.2, 0.22, 0.1), hand + way * 0.08, (0, 8, 0), mat="rust_dark", bevel=0.02)
        for i, y in enumerate((-0.08, 0.0, 0.08)):
            p.beam(hand + Vector((0.12, y, 0)), hand + Vector((0.28, y * 1.3, -0.03)), (0.066, 0.06), "iron", 0)
            p.beam(hand + Vector((0.26, y * 1.3, -0.015)), hand + Vector((0.34, y * 1.4, -0.12)), (0.06, 0.055), "iron", 0, (0.8, 0.8))
    overgrow(p, 0, 190, luck, (0.05, 0.09), 0.55, patchy=1.0, grain=3)
    cushions(p, [(0.85, -0.55, 0.8, 0.13), (-0.12, -0.78, 1.55, 0.15), (0.4, 0.5, 0.62, 0.13)], 144)
    # A garden on its shoulder, on its head and in its lap.
    top = base @ Vector((-0.15, 0.62, 1.22))
    wood(p, [(top.x, top.y, top.z - 0.1, 0.06), (top.x - 0.03, top.y + 0.06, top.z + 0.25, 0.045), (top.x + 0.03, top.y + 0.04, top.z + 0.5, 0.03)], 7, 2, ridges=3)
    for a in (0.2, 1.7, 3.3, 5.0):
        wood(p, [(top.x, top.y, top.z + 0.0, 0.035), (top.x + math.cos(a) * 0.2, top.y + math.sin(a) * 0.2, top.z - 0.03, 0.025), (top.x + math.cos(a) * 0.36, top.y + math.sin(a) * 0.36, top.z - 0.2, 0.01)], 5, 2)
    leaves(p, [(top.x + 0.02, top.y + 0.05, top.z + 0.68, 0.28, 0.28, 0.2), (top.x + 0.2, top.y - 0.08, top.z + 0.5, 0.2, 0.2, 0.15), (top.x - 0.18, top.y + 0.16, top.z + 0.5, 0.22, 0.22, 0.16)], 300, long=(0.08, 0.13), seed=142)
    lap = [(0.35, 0.0, 0.46, 0.24, 0.24, 0.18), (-0.65, -0.55, 0.12, 0.34, 0.34, 0.3), (-0.6, 0.7, 0.12, 0.34, 0.36, 0.28), (1.1, 0.0, 0.05, 0.34, 0.3, 0.2), (0.6, -1.35, 0.03, 0.3, 0.2, 0.16)]
    leaves(p, lap, 330, long=(0.08, 0.13), seed=143, light=0.4, below=0.05)
    drape = [(base @ Vector((x, -0.98, 0.98)), Vector((0, -1, 0))) for x in (-0.25, -0.12, 0.0, 0.13, 0.25)] + [(base @ Vector((0.42, y, 1.1)), Vector((1, 0, 0))) for y in (-0.42, -0.34, 0.3, 0.38, 0.45)]
    for spot, out in drape:
        strand(p, spot + out * 0.03, luck.uniform(0.25, 0.6), out, luck, (0.07, 0.1), ("moss", "leaf_light"), 0.3, 0.55)
    for _ in range(14):
        a = luck.random() * math.tau
        tuft(p, (0.35 + math.cos(a) * 1.35, math.sin(a) * 1.4, 0), 6, (0.16, 0.3), luck, 0.03, round_=0.05)
    grow(p, 1.15)


@model("prop_far_cliff")
def far_cliff(m):
    # A crag, in broken steps, with the wood on top of it.
    p = m.root
    luck = Random(151)

    def crag(x, y, wide, deep, high, turn, mat="stone"):
        # A squarish block with its corners knocked off. They all lean the same way, as the ground was tipped.
        points = []
        for w in spread(17, luck, 1.1):
            most = max(abs(w.x), abs(w.y), abs(w.z)) ** 0.72
            points.append(Vector((w.x / most * wide, w.y / most * deep, (w.z / most * 0.62 + 0.38) * high)) * luck.uniform(0.92, 1.05))
        first = len(p.faces)
        p.hull(points, (x, y, 0), (luck.uniform(5, 11), luck.uniform(-13, -6), turn + luck.uniform(-14, 14)), mat, 0.026)
        facet(p, first, 0.9)
    for x, y, wide, deep, high, turn in ((-0.35, 0.45, 0.62, 0.55, 2.0, 20), (0.4, 0.55, 0.5, 0.55, 1.62, 50), (-1.0, 0.2, 0.5, 0.5, 1.42, 10), (0.1, -0.2, 0.5, 0.42, 1.36, 35), (-0.55, -0.38, 0.45, 0.4, 1.02, 60), (0.92, 0.05, 0.42, 0.5, 1.12, 25), (0.55, -0.6, 0.42, 0.34, 0.74, 15),
                                         (-1.2, -0.42, 0.4, 0.34, 0.6, 40), (-0.12, -0.82, 0.42, 0.3, 0.5, 5), (1.28, -0.4, 0.3, 0.34, 0.44, 55), (0.9, 0.85, 0.45, 0.4, 0.85, 30), (-0.85, 0.95, 0.5, 0.36, 1.05, 15), (-1.5, 0.35, 0.26, 0.36, 0.72, 45), (0.12, 1.05, 0.5, 0.3, 1.2, 5)):
        crag(x, y, wide, deep, high, turn)
        crag(x + luck.uniform(-0.2, 0.2) + 0.12, y - deep * 0.6, wide * 0.55, deep * 0.5, high * luck.uniform(0.45, 0.72), turn + 30, luck.choice(("stone", "concrete")))
    for x, y, r in ((0.55, -1.15, 0.2), (-0.4, -1.1, 0.24), (1.2, -0.75, 0.22), (-1.05, -0.95, 0.17), (0.25, -1.4, 0.13), (1.6, -0.6, 0.15), (-1.7, -0.2, 0.2)):
        boulder(p, (x, y, r * 0.25), (r, r * 0.85, r * 0.7), luck, "stone", 12, 0, (0, 0, luck.uniform(0, 180)))
    high = ground(p)
    overgrow(p, 0, 300, luck, (0.055, 0.1), 0.5, patchy=0.95, grain=2.4)
    x, y = max(((i * 0.06 - 0.75, j * 0.06) for i in range(14) for j in range(14)), key=lambda q: min(high(q[0] + d, q[1] + e) for d in (-0.1, 0.1) for e in (-0.1, 0.1)))
    z = high(x, y)
    wood(p, [(x, y, z - 0.12, 0.15), (x + 0.05, y - 0.04, z + 0.28, 0.08), (x - 0.02, y, z + 0.66, 0.055)], 9, 2, ridges=4)
    for a, far in ((-1.5, 0.8), (-0.7, 0.75), (-2.4, 0.7), (0.5, 0.6), (2.6, 0.6)):
        # Its roots feel their way down over the rock.
        line = [(x, y, z + 0.1, 0.06)]
        for i in range(1, 5):
            c, d = x + math.cos(a + 0.12 * i) * far * i / 4, y + math.sin(a + 0.12 * i) * far * i / 4
            line.append((c, d, max(high(c, d), z - 0.9 * i / 4) + 0.012, 0.055 - 0.011 * i))
        wood(p, line, 6, 2, knots=0.3)
    tips = [(x + 0.4, y - 0.1, z + 0.85), (x - 0.4, y + 0.05, z + 0.9), (x + 0.05, y + 0.4, z + 0.85), (x - 0.05, y - 0.38, z + 0.95)]
    limbs(p, tips, (x, y, z + 0.5), 0.045)
    leaves(p, [(a, b, c, 0.32, 0.32, 0.2) for a, b, c in tips] + [(x, y, z + 1.15, 0.36, 0.36, 0.24)], 540, long=(0.09, 0.14), seed=152)
    bushes = [(c, d, high(c, d) + 0.03, r, r, r * 0.68) for c, d, r in ((0.45, 0.5, 0.28), (-1.0, 0.1, 0.26), (0.95, 0.1, 0.25), (0.1, -0.35, 0.2), (0.6, -0.65, 0.2), (-0.6, -0.5, 0.18), (-0.75, -1.05, 0.26), (1.55, 0.35, 0.28), (-1.25, -0.5, 0.16))]
    leaves(p, bushes, 440, long=(0.08, 0.13), seed=153, light=0.42, below=0.05)
    for _ in range(12):
        a = luck.uniform(-2.8, 0.3)
        tuft(p, (math.cos(a) * 1.55, math.sin(a) * 1.35, 0), 6, (0.16, 0.3), luck, 0.03, round_=0.05)
    grow(p, 1)


# ---- Marks on the ground ----

@model("prop_heading")
def heading(m):
    # The arrow that says which way the mech would face: off-cuts of it, welded, patched and riveted together. It lies
    # in front of the middle of the tile, which is 0.
    # A backing plate of bare steel, so that even the darkest coat stands out from the grass, on a black one for the
    # sake of the lightest and the snow.
    m.slab([(0.28, -0.195), (0.525, -0.19), (0.51, -0.455), (1.205, 0.0), (0.51, 0.455), (0.525, 0.19), (0.28, 0.195)], 0.022, (0, 0, 0.012), mat="black", bevel=0.005)
    m.slab([(0.31, -0.165), (0.56, -0.16), (0.55, -0.395), (1.15, 0.0), (0.55, 0.395), (0.56, 0.16), (0.31, 0.165)], 0.028, (0, 0, 0.027), mat="steel", bevel=0.01)
    # The painted plate, with a bite out of one wing and another out of its tail.
    m.slab([(0.36, -0.115), (0.62, -0.11), (0.6, -0.315), (1.065, 0.0), (0.6, 0.315), (0.608, 0.235), (0.665, 0.2), (0.606, 0.175), (0.62, 0.11), (0.36, 0.115), (0.405, 0.025)],
           0.05, (0, 0, 0.055), mat="paint", bevel=0.012)
    # A chevron near the point, and hazard stripes down the tail.
    m.slab([(0.975, 0.0), (0.735, 0.165), (0.715, 0.085), (0.845, 0.0), (0.715, -0.085), (0.735, -0.165)], 0.016, (0, 0, 0.083), mat="paint_dark", bevel=0.005)
    for i in range(3):
        x = 0.405 + i * 0.066
        m.slab([(x, -0.09), (x + 0.032, -0.09), (x + 0.07, 0.09), (x + 0.038, 0.09)], 0.012, (0, 0, 0.081), mat="black", bevel=0)
    # Where the point was welded on.
    m.pipe([(0.642, -0.112, 0.08), (0.66, -0.06, 0.084), (0.636, -0.005, 0.081), (0.662, 0.05, 0.084), (0.64, 0.112, 0.08)], 0.015, "steel_dark", seg=6, smooth=3)
    # A patch of something else, on crooked.
    patch = [(0.628, -0.262), (0.718, -0.222), (0.702, -0.14), (0.622, -0.165)]
    m.slab(patch, 0.018, (0, 0, 0.082), mat="steel", bevel=0.005)
    m.rivets([(0.641, -0.244, 0.09), (0.701, -0.217, 0.09), (0.689, -0.155, 0.09), (0.637, -0.17, 0.09)], 0.012, mat="steel_dark")
    # Big rivets round the edge.
    m.rivets([(1.095, 0.0, 0.041), (0.575, -0.352, 0.041), (0.575, 0.352, 0.041), (0.34, -0.14, 0.041), (0.34, 0.14, 0.041), (0.845, -0.186, 0.041), (0.845, 0.186, 0.041)],
             0.022, mat="steel_dark")
