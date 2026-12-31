"""Enemies, the first half."""
import math
import random

import bmesh
from kit import both, model, ring_of, stride
from mathutils import Euler, Matrix, Vector


@model("foe_mortar_cart")
def mortar_cart(m):
    # Four cart wheels, a plank bed, and a big pipe pointing at the sky.
    for x in (-0.24, 0.24):
        def pair(s, x=x):
            w = m.part("wheel_%s%s" % ("f" if x > 0 else "b", "l" if s > 0 else "r"), (x, s * 0.31, 0.14))
            w.rolls(0.14)
            w.wheel(0.14, 0.1, kind="cart", hub="iron", out=s)
        both(pair)
        m.cyl(0.022, 0.6, (x, 0, 0.14), axis="y", mat="iron")
    bed = m.part("bed")
    bed.box((0.72, 0.34, 0.08), (0, 0, 0.21), mat="rust")
    bed.box((0.6, 0.38, 0.03), (0, 0, 0.17), mat="rust_dark")
    both(lambda s: bed.slab([(-0.2, 0.0), (0.16, 0.0), (0.08, 0.24), (-0.02, 0.27), (-0.12, 0.2)], 0.04, (-0.02, s * 0.15, 0.24), plane="xz", mat="rust"))
    both(lambda s: bed.rivet_line((-0.3, s * 0.172, 0.21), (0.3, s * 0.172, 0.21), 7, axis="y" if s > 0 else "-y", mat="iron"))
    bed.cyl(0.035, 0.38, (0.0, 0, 0.44), axis="y", mat="steel_dark")
    # The tube leans back and points up and forwards.
    tube = bed.part("tube", (0.0, 0, 0.44), (0, 38, 0))
    tube.lathe([(0, -0.2), (0.09, -0.19), (0.125, -0.12), (0.125, 0.02), (0.112, 0.05), (0.112, 0.3)], mat="gunmetal")
    tube.tube(0.13, 0.1, 0.035, (0, 0, 0.33), mat="steel_dark")
    for z in (-0.08, 0.1, 0.2):
        tube.ring(0.12, 0.014, (0, 0, z), mat="iron")
    m.joint("muzzle", (0.24, 0, 0.75), on=None)
    # A lamp on a post, which is where it looks from.
    bed.box((0.1, 0.13, 0.13), (0.32, 0, 0.31), mat="iron")
    bed.cyl(0.042, 0.03, (0.375, 0, 0.32), axis="x", mat="glow_red")
    bed.ring(0.045, 0.01, (0.372, 0, 0.32), axis="x", mat="steel_dark")


# ---- Helpers for these ----


def _closed(part, points, faces, mat, bevel=0.0, at=(0, 0, 0), turn=(0, 0, 0)):
    """Any closed skin, whichever way round its faces were given."""
    bm = bmesh.new()
    spots = [bm.verts.new(p) for p in points]
    for f in faces:
        bm.faces.new([spots[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return part._solid(points, faces, at, turn, mat, bevel)


def _rows(spots, smooth):
    """Runs a smooth line through (x, y, z, half width, half height), and gives a frame at each step along it."""
    spots = [tuple(p) + (p[3],) * (5 - len(p)) for p in spots]
    line = []
    for i in range(len(spots) - 1):
        p0, p1, p2, p3 = spots[max(i - 1, 0)], spots[i], spots[i + 1], spots[min(i + 2, len(spots) - 1)]
        for s in range(smooth):
            t = s / smooth
            line.append([0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)])
    line.append(spots[-1])
    out, side = [], None
    for i, p in enumerate(line):
        way = (Vector(line[min(i + 1, len(line) - 1)][:3]) - Vector(line[max(i - 1, 0)][:3])).normalized()
        if side is None:
            side = Vector((0, 1, 0)) if abs(way.y) < 0.9 else Vector((-1, 0, 0))
        side = (side - way * side.dot(way)).normalized()
        out.append((Vector(p[:3]), way, side, way.cross(side), max(p[3], 0.001), max(p[4], 0.001)))
    return out


def _edge(angle, square):
    """A point on a circle, or on a rounded square if `square` is more than 2."""
    c, s = math.cos(angle), math.sin(angle)
    return math.copysign(abs(c) ** (2 / square), c), math.copysign(abs(s) ** (2 / square), s)


def sweep(part, spots, mat, seg=12, smooth=3, square=2.0, ends=(1.0, 1.0), at=(0, 0, 0), turn=(0, 0, 0)):
    """A smooth body through some points: (x, y, z, r) or (x, y, z, half width, half height). For flesh, necks, tails
    and tufts. `ends` is how far each end bulges, and 0 is flat."""
    rows = _rows(spots, smooth)
    rings = []
    c, way, side, up, w, h = rows[0]
    if ends[0] >= 0.5:
        rings += [(c - way * min(w, h) * ends[0] * math.sin(a), side, up, w * math.cos(a), h * math.cos(a)) for a in (1.05, 0.5)]
    rings += [(c, side, up, w, h) for c, way, side, up, w, h in rows]
    first = rows[0][0] - rows[0][1] * min(rows[0][4:]) * ends[0]
    c, way, side, up, w, h = rows[-1]
    if ends[1] >= 0.5:
        rings += [(c + way * min(w, h) * ends[1] * math.sin(a), side, up, w * math.cos(a), h * math.cos(a)) for a in (0.5, 1.05)]
    last = c + way * min(w, h) * ends[1]
    points, faces = [], []
    for c, side, up, w, h in rings:
        for k in range(seg):
            a, b = _edge(math.tau * k / seg, square)
            points.append(c + side * a * w + up * b * h)
    n = len(rings)
    for i in range(n - 1):
        faces += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
    if ends[0]:
        points.append(first)
        faces += [(k, (k + 1) % seg, len(points) - 1) for k in range(seg)]
    else:
        faces.append(tuple(range(seg)))
    if ends[1]:
        points.append(last)
        faces += [((n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg, len(points) - 1) for k in range(seg)]
    else:
        faces.append(tuple(range((n - 1) * seg, n * seg)))
    return _closed(part, points, faces, mat, 0, at, turn)


def shell(part, spots, begin, end, thick, mat, seg=8, smooth=2, square=2.0, bevel=0.006):
    """An armour plate that lies on a `sweep` of the same points, from one angle round it to another: 0 is the left,
    90 the top and 180 the right."""
    rows = _rows(spots, smooth)
    points, faces = [], []
    if rows[0][3].z < -0.3:      # The points run backwards, but the top is still the top.
        rows = [(c, way, side, -up, w, h) for c, way, side, up, w, h in rows]
    for c, way, side, up, w, h in rows:
        for lift in (0, thick):
            for k in range(seg + 1):
                a, b = _edge(math.radians(begin + (end - begin) * k / seg), square)
                points.append(c + side * a * (w + lift) + up * b * (h + lift))
    wide = seg + 1

    def spot(i, layer, k):
        return (i * 2 + layer) * wide + k
    n = len(rows)
    for i in range(n - 1):
        for k in range(seg):
            for layer in (0, 1):
                faces.append((spot(i, layer, k), spot(i, layer, k + 1), spot(i + 1, layer, k + 1), spot(i + 1, layer, k)))
        for k in (0, seg):
            faces.append((spot(i, 0, k), spot(i, 1, k), spot(i + 1, 1, k), spot(i + 1, 0, k)))
    for i in (0, n - 1):
        faces += [(spot(i, 0, k), spot(i, 0, k + 1), spot(i, 1, k + 1), spot(i, 1, k)) for k in range(seg)]
    return _closed(part, points, faces, mat, bevel)


def screw(part, r, long, turns, mat, at=(0, 0, 0), seg=16, deep=0.24, tip=0.012):
    """A drill bit along +X, thick end at `at`, with one thread winding round it to a point."""
    rails = ((0.0, 1.0, 0), (0.12, 1.0, 1), (0.3, 1 - deep, 0), (0.8, 1 - deep * 0.9, 0))
    steps = int(turns * seg)
    pitch = long / turns
    points, faces, worn = [], [], []

    def place(n, far, out):
        x = max(0.0, min(long, (n / seg + far - 1) * pitch))
        wide = (r + (tip - r) * (x / long) ** 1.15) * out
        a = math.tau * n / seg
        return (at[0] + x, at[1] - math.sin(a) * wide, at[2] + math.cos(a) * wide)
    count = steps + seg
    for n in range(count + seg + 1):
        points += [place(n, far, out) for far, out, _ in rails]
    k = len(rails)
    for n in range(count):
        for p in range(k):
            a, b = n * k + p, (n + 1) * k + p
            c, d = ((n + 1) * k + p + 1, n * k + p + 1) if p < k - 1 else ((n + 1 + seg) * k, (n + seg) * k)
            quad = (a, b, c, d)
            area = (Vector(points[c]) - Vector(points[a])).cross(Vector(points[d]) - Vector(points[b])).length
            if area > 1e-7:
                faces.append(quad)
                worn.append(1 if p == 0 else 0)
    first = len(part.wear)
    part._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)
    for i, w in enumerate(worn[:len(part.wear) - first]):
        part.wear[first + i] = w


def bead(part, r, at, mat, squash=(1, 1, 1), turn=(0, 0, 0), seg=8, rows=5):
    """A small ball, for toes, pupils and knuckles."""
    points = [(0, 0, -r * squash[2])]
    for i in range(1, rows):
        a = math.pi * i / rows
        points += [(math.cos(math.tau * k / seg) * math.sin(a) * r * squash[0], math.sin(math.tau * k / seg) * math.sin(a) * r * squash[1], -math.cos(a) * r * squash[2]) for k in range(seg)]
    points.append((0, 0, r * squash[2]))
    faces = [(0, 1 + k, 1 + (k + 1) % seg) for k in range(seg)]
    for i in range(rows - 2):
        faces += [(1 + i * seg + k, 1 + i * seg + (k + 1) % seg, 1 + (i + 1) * seg + (k + 1) % seg, 1 + (i + 1) * seg + k) for k in range(seg)]
    top = 1 + (rows - 2) * seg
    faces += [(len(points) - 1, top + k, top + (k + 1) % seg) for k in range(seg)]
    return _closed(part, points, faces, mat, 0, at, turn)


def studs(part, points, r=0.011, axis="z", mat="iron"):
    """Rivets, with a quarter of the triangles."""
    for p in points:
        part.cyl(r, r * 0.9, Vector(p), axis=axis, mat=mat, r2=r * 0.6, seg=6, bevel=0)


def row(a, b, count):
    a, b = Vector(a), Vector(b)
    return [a + (b - a) * (i / max(count - 1, 1)) for i in range(count)]


def grille(part, size, count, at, turn=(0, 0, 0), mat="dark", frame=None, slat=None):
    """Slats across a dark panel that faces +X, `size` wide and high. The same as `vents`, but lighter."""
    wide, high = size
    base = Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4()

    def put(p):
        p.box((0.012, wide, high), mat=mat, bevel=0)
        for i in range(count):
            p.box((0.014, wide, high / count * 0.5), (0.007, 0, -high / 2 + high * (i + 0.5) / count), (0, 28, 0), slat or mat, bevel=0)
        if frame:
            for s in (-1, 1):
                p.box((0.03, 0.016, high - 0.015), (0, s * wide / 2, 0), mat=frame, bevel=0)
                p.box((0.032, wide + 0.02, 0.016), (0, 0, s * high / 2), mat=frame, bevel=0)
    part._placed(put, base)


def crawler(part, s, y, back, front, wide, rollers=3, link=0.09, hub="rust"):
    """A caterpillar track round two wheels, (x, radius) each, standing on the ground, with rollers between them."""
    sole = 0.038
    ends = [(x, r + sole, r) for x, r in (back, front)]
    part.track(ends, wide, (0, s * y, 0), link=link, hub=hub, out=s)
    a, b = back[0] + back[1] * 0.9, front[0] - front[1] * 0.9
    r = min(back[1], front[1]) * 0.55
    for i in range(rollers):
        x = a + (b - a) * (i + 0.5) / rollers
        part.cyl(r, wide * 0.82, (x, s * y, r + sole), axis="y", mat="steel_dark", seg=12, bevel=0)
        part.cyl(r * 0.5, wide * 0.94, (x, s * y, r + sole), axis="y", mat=hub, seg=8, bevel=0)


def reach(hip, knee, foot, phase, hip_by, knee_by, hip_up, knee_up):
    """`stride`, for a leg that doesn't hang straight down. The hip and the knee turn against each other, so that the
    foot slides along the ground instead of going through it, and then both pick it up."""
    for part, by, up in ((hip, hip_by, hip_up), (knee, knee_by, knee_up), (foot, -hip_by - knee_by, -hip_up - knee_up)):
        part.swings("y", by, phase)
        part.swings("y", up, phase + 0.75, "lift")


def star(r, inner=0.45, points=5):
    """The outline of a star, standing on its feet."""
    return [(math.sin(math.pi * i / points) * (r if i % 2 == 0 else r * inner), math.cos(math.pi * i / points) * (r if i % 2 == 0 else r * inner)) for i in range(points * 2)]


@model("foe_arc_pylon")
def arc_pylon(m):
    # A little electricity pylon bolted to a slab, with a coil on top and a ball of lightning in its claws.
    m.box((0.88, 0.88, 0.1), (0, 0, 0.05), mat="concrete", bevel=0.02, taper=(0.97, 0.97))
    m.box((0.6, 0.6, 0.035), (0, 0, 0.113), mat="concrete", bevel=0.012, taper=(0.95, 0.95))
    m.box((0.48, 0.48, 0.02), (0, 0, 0.138), mat="steel_dark")
    for x in (-1, 1):
        for y in (-1, 1):
            m.bolt(0.02, 0.024, (x * 0.35, y * 0.35, 0.105), mat="iron")
            # Its feet stand on china, so that it doesn't cook the ground.
            m.lathe([(0, 0), (0.05, 0), (0.05, 0.016), (0.034, 0.022), (0.034, 0.03), (0.046, 0.036), (0.046, 0.05), (0.03, 0.058), (0, 0.058)], (x * 0.19, y * 0.19, 0.145), mat="cream", seg=14)
            m.beam((x * 0.19, y * 0.19, 0.19), (x * 0.075, y * 0.075, 0.76), (0.034, 0.034), mat="rust")
            m.box((0.07, 0.07, 0.022), (x * 0.188, y * 0.188, 0.206), mat="rust_dark")

    def out(z):
        return 0.19 + (0.075 - 0.19) * (z - 0.19) / 0.57
    levels = (0.23, 0.43, 0.6, 0.73)
    for i, z in enumerate(levels):
        a = out(z)
        for (p, q) in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))):
            if i:
                m.beam((*p, z), (*q, z), (0.018, 0.024), mat="rust_dark", bevel=0.003)
            if i < 3:
                b = out(levels[i + 1]) / a
                for start, end in ((p, q), (q, p)):
                    m.beam((*start, z), (end[0] * b, end[1] * b, levels[i + 1]), (0.012, 0.016), mat="rust", bevel=0)
    # The fat cable up its middle, and the box that feeds it.
    m.cyl(0.032, 0.6, (0, 0, 0.45), mat="dark", seg=12)
    for z in (0.3, 0.38, 0.46, 0.54):
        m.ring(0.036, 0.011, (0, 0, z), mat="copper", seg=14, sides=6)
    m.box((0.1, 0.17, 0.15), (0.33, 0.0, 0.2), mat="rust")
    m.box((0.016, 0.13, 0.11), (0.383, 0.0, 0.2), mat="rust_dark")
    m.slab([(0, 0.05), (-0.048, -0.034), (0.048, -0.034)], 0.012, (0.393, 0, 0.2), plane="yz", mat="yellow", bevel=0.002)
    m.slab([(0.006, 0.03), (-0.014, -0.002), (-0.001, 0.0), (-0.008, -0.026), (0.014, 0.008), (0.002, 0.006)], 0.008, (0.399, 0, 0.198), plane="yz", mat="black", bevel=0)
    m.cyl(0.013, 0.03, (0.33, 0.045, 0.285), mat="glow_red", seg=10)
    m.pipe([(0.3, 0.0, 0.16), (0.22, 0.0, 0.155), (0.12, 0.01, 0.16), (0.03, 0.0, 0.18), (0, 0, 0.24)], 0.018)
    m.pipe([(0.33, -0.08, 0.17), (0.31, -0.16, 0.14), (0.35, -0.27, 0.115), (0.42, -0.33, 0.105), (0.445, -0.34, 0.05), (0.45, -0.345, 0.012)], 0.016)
    # The head: a plate, a stack of copper and an anvil for the ball.
    m.lathe([(0, 0), (0.12, 0), (0.13, 0.012), (0.13, 0.034), (0, 0.034)], (0, 0, 0.745), mat="rust", bevel=0.005, seg=20)
    m.lathe([(0, 0), (0.075, 0), (0.06, 0.24), (0, 0.24)], (0, 0, 0.775), mat="dark", seg=16)
    for i in range(5):
        m.ring(0.092 - i * 0.004, 0.017, (0, 0, 0.8 + i * 0.043), mat="copper", seg=20, sides=8)
    m.lathe([(0, 0), (0.09, 0), (0.1, 0.014), (0.07, 0.034), (0, 0.034)], (0, 0, 1.0), mat="steel_dark", bevel=0.004, seg=18)
    for (x, y, _), a in ring_of(3, 1, 60):
        m.pipe([(x * 0.075, y * 0.075, 1.015), (x * 0.125, y * 0.125, 1.045), (x * 0.142, y * 0.142, 1.1), (x * 0.118, y * 0.118, 1.155)], 0.017, mat="steel", seg=6, smooth=3, r2=0.006)
    ball = m.part("ball", (0, 0, 1.135))
    ball.spins("z", 0.7)
    ball.ball(0.1, mat="glow_cyan", seg=20)
    ball.ball(0.05, (0, 0, -0.085), mat="glow_blue", squash=(1, 1, 0.8), seg=12)
    luck = random.Random(4)
    for turn in ((20, 0, 0), (75, 0, 40), (100, 0, 160)):
        way = Euler([math.radians(a) for a in turn]).to_matrix()
        begin = luck.random() * 6
        line = [way @ Vector((math.cos(begin + i * 0.42), math.sin(begin + i * 0.42), 0)) * (0.103 + (0.022 if i % 2 else 0.002)) for i in range(9)]
        ball.pipe(line, 0.007, mat="glow_blue", seg=5, smooth=1, r2=0.003)
    m.joint("muzzle", (0, 0, 1.135))


@model("foe_bulldozer")
def bulldozer(m):
    # A tractor hidden behind a striped blade as wide as it is.
    def side(s):
        crawler(m, s, 0.28, (-0.29, 0.097), (0.17, 0.077), 0.15, 3, 0.105)
        m.box((0.42, 0.17, 0.022), (-0.08, s * 0.28, 0.292), mat="rust")
        m.box((0.07, 0.17, 0.02), (0.15, s * 0.28, 0.276), (0, 28, 0), mat="rust")
        m.box((0.34, 0.03, 0.05), (-0.06, s * 0.365, 0.135), mat="rust_dark")
        # The arm that pushes the blade, and the ram that lifts it.
        m.beam((-0.06, s * 0.385, 0.14), (0.38, s * 0.385, 0.12), (0.035, 0.06), mat="rust")
        m.cyl(0.04, 0.05, (-0.06, s * 0.385, 0.14), axis="y", mat="iron", seg=14)
        m.rod((0.08, s * 0.165, 0.37), (0.2, s * 0.18, 0.385), 0.026, mat="steel_dark", seg=10, bevel=0.003)
        m.rod((0.2, s * 0.18, 0.385), (0.37, s * 0.2, 0.4), 0.014, mat="chrome", seg=8)
        m.cyl(0.032, 0.05, (0.08, s * 0.16, 0.37), axis="y", mat="iron", seg=10)
    both(side)
    m.box((0.6, 0.42, 0.15), (-0.08, 0, 0.19), mat="rust_dark")
    # The nose, with an engine in it.
    m.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.02, 0.15, 0.24), (-0.02, 0.145, 0.44), (-0.02, 0.11, 0.48), (0.26, 0.14, 0.24), (0.27, 0.125, 0.4), (0.265, 0.095, 0.435))], mat="rust", bevel=0.01)
    m.box((0.27, 0.03, 0.02), (0.12, 0, 0.462), (0, 9.5, 0), mat="rust_dark")
    grille(m, (0.18, 0.13), 5, (0.27, 0, 0.325), frame="iron", slat="iron")
    both(lambda s: grille(m, (0.16, 0.1), 4, (0.13, s * 0.138, 0.35), (0, 0, 90 * s), frame="rust_dark", slat="iron"))
    m.cyl(0.02, 0.22, (0.17, -0.06, 0.53), mat="iron", seg=8, bevel=0)
    m.tube(0.026, 0.12, 0.007, (0.17, -0.06, 0.58), mat="steel_dark", seg=12)
    m.slab([(-0.03, -0.022), (0.03, -0.022), (0.036, 0), (0.03, 0.022), (-0.03, 0.022)], 0.007, (0.148, -0.06, 0.652), (0, -28, 0), mat="iron")
    m.cyl(0.03, 0.06, (0.08, 0.06, 0.49), mat="iron", seg=12)
    m.dome(0.036, (0.08, 0.06, 0.515), mat="steel_dark", seg=12)
    # The cab.
    cab = m.part("cab", (-0.16, 0, 0.26))
    cab.box((0.27, 0.33, 0.14), (0, 0, 0.06), mat="rust")
    cab.box((0.22, 0.27, 0.2), (0, 0, 0.21), mat="glass_dark", taper=(0.94, 0.96), bevel=0.004)
    for x in (-0.115, 0.115):
        both(lambda s: cab.beam((x, s * 0.143, 0.12), (x * 0.94, s * 0.136, 0.32), (0.032, 0.032), mat="rust"))
    both(lambda s: cab.beam((0.025, s * 0.142, 0.12), (0.02, s * 0.135, 0.32), (0.018, 0.018), mat="rust"))
    cab.box((0.03, 0.28, 0.024), (0.113, 0, 0.14), mat="rust")
    cab.box((0.33, 0.35, 0.03), (0.012, 0, 0.325), mat="rust", bevel=0.01)
    cab.box((0.24, 0.26, 0.022), (0, 0, 0.35), mat="rust_dark", taper=(0.85, 0.85))
    studs(cab, [(x, s * 0.155, 0.343) for x in (-0.13, -0.045, 0.06, 0.15) for s in (-1, 1)], 0.01)
    for y in (-0.105, 0.105):
        cab.cyl(0.036, 0.045, (0.16, y, 0.365), axis="x", mat="iron", seg=14)
        cab.cyl(0.028, 0.012, (0.186, y, 0.365), axis="x", mat="glow_red", seg=12, bevel=0)
        cab.ring(0.031, 0.007, (0.184, y, 0.365), axis="x", mat="steel_dark", seg=12, sides=4)
        cab.box((0.05, 0.07, 0.01), (0.17, y, 0.403), (0, 12, 0), mat="rust_dark")
    lamp = cab.part("aerial", (-0.12, 0.13, 0.33))
    lamp.sways("x", 5, 1.3)
    lamp.rod((0, 0, 0), (-0.02, 0, 0.2), 0.006, mat="iron", r2=0.003)
    lamp.slab([(0, 0), (0, 0.055), (-0.08, 0.04), (-0.055, 0.028), (-0.085, 0.006)], 0.006, (-0.014, 0, 0.14), plane="xz", mat="red", bevel=0)
    # A weight on its tail, and two claws to rip the road up.
    m.box((0.1, 0.34, 0.16), (-0.37, 0, 0.29), mat="rust_dark", bevel=0.016)
    m.box((0.02, 0.26, 0.09), (-0.424, 0, 0.3), mat="rust")
    studs(m, [(-0.437, y, z) for y in (-0.11, 0.11) for z in (0.27, 0.33)], 0.011, "-x")
    m.cyl(0.028, 0.36, (-0.41, 0, 0.2), axis="y", mat="iron", seg=12)
    both(lambda s: m.slab([(-0.0, 0.2), (-0.05, 0.19), (-0.06, 0.08), (-0.02, 0.03), (-0.03, 0.09), (-0.01, 0.15)], 0.04, (-0.405, s * 0.1, 0.02), plane="xz", mat="steel_dark"))
    # The blade, hollow like a spoon.
    low, high, wide = 0.012, 0.485, 0.45

    def face(z):
        return 0.39 + 0.055 * ((z - 0.25) / 0.24) ** 2
    rows = [low + (high - low) * i / 8 for i in range(9)]
    m.slab([(face(z), z) for z in rows] + [(face(z) - 0.035, z) for z in reversed(rows)], wide * 2, plane="xz", mat="rust", bevel=0.007)
    for y in (-0.3, -0.1, 0.1, 0.3):
        m.slab([(0.36, 0.06), (0.32, 0.1), (0.32, 0.4), (0.37, 0.45), (0.38, 0.25)], 0.024, (0, y, 0), plane="xz", mat="rust_dark", bevel=0)
    m.box((0.05, 0.86, 0.05), (0.335, 0, 0.12), mat="rust_dark", bevel=0)
    m.box((0.05, 0.86, 0.04), (0.335, 0, 0.385), mat="rust_dark")

    def painted(strip, lift, mat):
        # A strip of paint on the hollow of it, as (z, y, y) from the bottom up.
        points = [(face(z) + d, y, z) for z, a, b in strip for d, y in ((lift, a), (lift, b), (lift - 0.012, b), (lift - 0.012, a))]
        n = len(strip)
        faces = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(n - 1) for k in range(4)]
        _closed(m.root, points, faces + [(0, 1, 2, 3), tuple(range(n * 4 - 4, n * 4))], mat)
    bottom, top, edge, lean, wide_stripe = 0.095, 0.455, 0.415, 0.75, 0.085
    inside = [bottom + (top - bottom) * i / 6 for i in range(7)]
    painted([(z, -edge, edge) for z in inside], 0.004, "yellow")
    for i in range(-3, 7):
        def left(z):
            return -0.4 + i * 0.165 - (z - bottom) * lean
        turns = [bottom + (left(bottom) + more - to) / lean for more in (0, wide_stripe) for to in (-edge, edge)]
        strip = []
        for z in sorted(inside + [t for t in turns if bottom < t < top]):
            a, b = max(-edge, min(edge, left(z))), max(-edge, min(edge, left(z) + wide_stripe))
            if b - a > 0.001 and (not strip or z - strip[-1][0] > 0.002):
                strip.append((z, a, b))
        if len(strip) > 1:
            painted(strip, 0.008, "black")
    m.box((0.045, 0.9, 0.085), (0.437, 0, 0.048), (0, 13, 0), mat="steel", bevel=0.008)
    studs(m, row((0.462, -0.4, 0.062), (0.462, 0.4, 0.062), 9), 0.014, (1, 0, 0.22), mat="steel_dark")
    m.box((0.05, 0.9, 0.03), (0.436, 0, 0.482), (0, -10, 0), mat="rust")
    both(lambda s: m.slab([(face(z) + 0.02, z) for z in rows] + [(face(z) - 0.05, z) for z in reversed(rows)], 0.022, (0, s * 0.452, 0), plane="xz", mat="rust", bevel=0.005))
    m.joint("muzzle", (0.46, 0, 0.25))


@model("foe_burrower")
def burrower(m):
    # An iron mole: a fat body in bands, a drill for a nose, and two arms with pincers that haul it along.
    both(lambda s: crawler(m, s, 0.165, (-0.31, 0.05), (-0.05, 0.05), 0.12, 2, 0.09))
    body = m.part("body", (0, 0, 0.3))
    body.bobs(0.012)
    back = [(-0.4, 0, -0.1, 0.07, 0.07), (-0.34, 0, -0.03, 0.15, 0.14), (-0.22, 0, 0.03, 0.195, 0.19), (-0.06, 0, 0.055, 0.2, 0.2), (0.07, 0, 0.05, 0.17, 0.175), (0.155, 0, 0.025, 0.14, 0.14)]
    sweep(body, back, "rust_dark", seg=16, smooth=2, ends=(0.6, 0))
    # Its bands overlap like an armadillo's.
    for i, (a, b) in enumerate(((0, 1.35), (1.1, 2.2), (2.0, 3.1), (2.95, 4.05), (3.9, 4.9))):
        def at(t):
            i = min(int(t), len(back) - 2)
            return [p + (q - p) * (t - i) for p, q in zip(back[i], back[i + 1])]
        band = [at(a + (b - a) * k / 2) for k in range(3)]
        for k, p in enumerate(band):
            p[3] += 0.004 + 0.012 * (1 - k / 2)
            p[4] += 0.004 + 0.012 * (1 - k / 2)
        shell(body, [tuple(p) for p in band], -28, 208, 0.014, "rust", seg=12, smooth=1, bevel=0.005)
        c = band[0]
        if i:
            for turn in (10, 50, 90, 130, 170):
                a = math.radians(turn)
                way = Vector((0, math.cos(a), math.sin(a)))
                spot = Vector(band[1][:3]) + Vector((0, way.y * (band[1][3] + 0.013), way.z * (band[1][4] + 0.013)))
                studs(body, [spot], 0.013, way)
    body.slab([(-0.05, -0.03), (0.04, -0.045), (0.06, 0.02), (0.0, 0.05), (-0.055, 0.03)], 0.012, (-0.1, -0.09, 0.248), (24, 0, 0), mat="iron", bevel=0.004)
    # Mud and moss that it brought up with it.
    for x, y, z, r, mat in ((-0.2, 0.06, 0.235, 0.05, "earth"), (-0.15, 0.03, 0.258, 0.035, "earth"), (-0.24, 0.1, 0.2, 0.045, "moss"), (0.03, -0.05, 0.238, 0.032, "earth")):
        bead(body, r, (x, y, z), mat, (1.2, 1, 0.4))
    for y in (0.07, 0.115):
        body.pipe([(-0.29, y, 0.1), (-0.33, y, 0.2), (-0.37, y * 1.05, 0.25), (-0.42, y * 1.1, 0.265)], 0.02, mat="iron", smooth=2, seg=6)
    # Its little red eyes, in goggles on top of its nose.
    for s in (-1, 1):
        body.cyl(0.045, 0.07, (0.125, s * 0.092, 0.165), (0, 0, s * 16), axis="x", mat="iron", seg=12, bevel=0)
        body.ring(0.04, 0.012, (0.159, s * 0.102, 0.165), (0, 0, s * 16), axis="x", mat="brass", seg=12, sides=5)
        bead(body, 0.034, (0.152, s * 0.1, 0.165), "glow_red", (0.6, 1, 1), seg=10)
        body.box((0.075, 0.1, 0.014), (0.14, s * 0.094, 0.216), (s * 14, 16, s * 16), mat="rust")
    # The drill, on a collar of cogs.
    neck = body.part("neck", (0.15, 0, 0.022), (0, 13, 0))
    neck.cyl(0.155, 0.05, (0.0, 0, 0), axis="x", mat="rust", seg=18)
    neck.cyl(0.14, 0.03, (0.035, 0, 0), axis="x", mat="iron", seg=18, bevel=0)
    for (y, z, _), a in ring_of(14, 0.15):
        neck.box((0.03, 0.036, 0.034), (0.035, y, z), (a, 0, 0), mat="iron", bevel=0)
    drill = neck.part("drill", (0.055, 0, 0))
    drill.spins("x", 0.8)
    drill.cyl(0.13, 0.03, (0.0, 0, 0), axis="x", mat="steel_dark", seg=18, bevel=0)
    drill.cyl(0.108, 0.24, (0.115, 0, 0), axis="x", mat="steel_dark", r2=0.014, seg=16, bevel=0)
    screw(drill, 0.142, 0.26, 4.5, "steel", (0.0, 0, 0), seg=16, deep=0.2)
    drill.cyl(0.02, 0.05, (0.262, 0, 0), axis="x", mat="chrome", r2=0.003, seg=8, bevel=0)
    m.joint("muzzle", (0.28, 0, 0), on=drill)

    def arm(s):
        side = "left" if s > 0 else "right"
        hip = body.part("shoulder_" + side, (0.02, s * 0.215, -0.01))
        hip.cyl(0.085, 0.07, (0, 0, 0), axis="y", mat="rust", seg=16)
        hip.cyl(0.05, 0.1, (0, 0, 0), axis="y", mat="iron", seg=12, bevel=0)
        hip.cyl(0.022, 0.12, (0, 0, 0), axis="y", mat="steel", seg=6, bevel=0)
        hip.beam((0.01, s * 0.03, 0), (0.15, s * 0.075, -0.025), (0.075, 0.085), mat="rust", taper=(0.8, 0.8))
        elbow = hip.part("elbow_" + side, (0.155, s * 0.075, -0.025))
        elbow.cyl(0.045, 0.095, axis="y", mat="iron", seg=14)
        elbow.beam((0, 0, 0), (0.05, 0, -0.17), (0.07, 0.075), mat="rust", taper=(1.2, 1.15))
        elbow.rod((0.05, 0, 0.0), (0.09, 0, -0.13), 0.013, mat="chrome")
        hand = elbow.part("hand_" + side, (0.055, 0, -0.187))
        bead(hand, 0.052, (0, 0, 0), "iron", seg=10)
        # Two pincers, like a stag beetle's.
        for side_way in (-1, 1):
            claw = [(0.02, side_way * 0.03, -0.01), (0.07, side_way * 0.075, -0.03), (0.13, side_way * 0.07, -0.052), (0.165, side_way * 0.018, -0.066)]
            sweep(hand, [(*p, r, r * 1.15) for p, r in zip(claw, (0.03, 0.032, 0.025, 0.004))], "steel", seg=6, smooth=3, ends=(0, 1), square=2.4)
        reach(hip, elbow, hand, 0.0 if s > 0 else 0.5, -7, 24, -16, -8)
    both(arm)


@model("foe_lion")
def lion(m):
    # A round warm lion with a flying helmet on, roaring.
    body = m.part("body", (0.04, 0, 0.36))
    body.bobs(0.02)
    sweep(body, [(-0.24, 0, 0.0, 0.1, 0.1), (-0.17, 0, 0.012, 0.128, 0.128), (-0.04, 0, -0.005, 0.122, 0.12), (0.08, 0, 0.0, 0.14, 0.145), (0.15, 0, 0.05, 0.125, 0.14)], "fur", seg=14, smooth=2)
    sweep(body, [(-0.16, 0, -0.05, 0.07, 0.07), (-0.02, 0, -0.055, 0.085, 0.078), (0.1, 0, -0.05, 0.095, 0.098)], "cream", seg=10, smooth=1, ends=(0.4, 0.4))

    def tuft(part, a, b, c, r, mat="mane", flat=0.93, seg=8, tip=0.35):
        # A fat lock of hair, that starts inside something.
        a, b, c = Vector(a), Vector(b), Vector(c)
        d = b + (c - b) * 0.62
        sweep(part, [(*a, r * 0.7, r * 0.7 * flat), (*b, r, r * flat), (*d, r * 0.72, r * 0.72 * flat), (*c, r * 0.12, r * 0.12 * flat)], mat, seg=seg, smooth=1, ends=(0, tip))
    # His head, with a mane all round it.
    head = body.part("head", (0.15, 0, 0.17))
    head.sways("y", 3.5, 2.6)
    face = Vector((0.075, 0, 0.04))
    head.ball(0.185, (-0.005, 0, 0.025), mat="mane", squash=(0.72, 1.12, 1.1), seg=14)
    head.ball(0.145, face, mat="fur", squash=(0.95, 1.05, 0.98), seg=14)
    for count, begin, x, inner, out, back, r in ((11, 90, 0.05, 0.125, 0.23, -0.03, 0.058), (10, 72, 0.0, 0.13, 0.275, -0.09, 0.07), (6, 90, -0.055, 0.12, 0.26, -0.14, 0.08)):
        for (_, a, _), turn in ring_of(count, 1, begin):
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            far = out * (1.0 + (0.14 if s < -0.3 else 0) - (0.05 if s > 0.8 else 0))
            mid = inner + (far - inner) * 0.5
            tuft(head, (x, c * inner * 0.8, 0.03 + s * inner * 0.8), (x + 0.012, c * mid * 1.06, 0.03 + s * mid * 1.06), (x + back, c * far, 0.03 + s * far), r)
    # More of it down his chest.
    for x, y, z in ((0.08, 0.055, -0.12), (0.08, -0.055, -0.12), (0.1, 0, -0.14)):
        tuft(head, (x - 0.02, y * 0.8, z + 0.05), (x + 0.01, y, z - 0.03), (x - 0.02, y * 0.7, z - 0.15), 0.06)
    # Cheeks, nose and a roar.
    both(lambda s: head.ball(0.058, (0.205, s * 0.04, 0.012), mat="cream", squash=(0.95, 1, 0.8), seg=12))
    head.ball(0.05, (0.2, 0, 0.045), mat="fur", squash=(1.1, 0.95, 0.75), seg=12)
    head.hull([(0.235, 0.034, 0.066), (0.235, -0.034, 0.066), (0.27, 0.024, 0.062), (0.27, -0.024, 0.062), (0.262, 0, 0.022), (0.24, 0, 0.02), (0.245, 0.02, 0.075), (0.245, -0.02, 0.075)], mat="black", bevel=0.007)
    bead(head, 0.088, (0.128, 0, -0.045), "black", (1, 0.86, 0.8), seg=12)
    bead(head, 0.062, (0.16, 0, -0.043), "red", (0.9, 0.95, 0.7), seg=8)

    def fang(part, x, y, z, r, long):
        part.cyl(r, abs(long), (x, y, z + long / 2), axis="z" if long > 0 else "-z", mat="bone", r2=r * 0.15, seg=5, bevel=0)
    for s in (-1, 1):
        fang(head, 0.212, s * 0.046, -0.02, 0.014, -0.05)
        for y in (0.012, 0.03):
            fang(head, 0.236 - y * 0.3, s * y, -0.02, 0.009, -0.022)
    jaw = head.part("jaw", (0.09, 0, -0.055), (0, 24, 0))
    jaw.sways("y", 5, 1.1)
    sweep(jaw, [(0.0, 0, -0.03, 0.075, 0.032), (0.07, 0, -0.03, 0.066, 0.03), (0.118, 0, -0.02, 0.045, 0.03)], "fur", seg=12, smooth=2, ends=(0.4, 0.8))
    bead(jaw, 0.042, (0.118, 0, -0.036), "cream", (0.9, 1.1, 0.85), seg=10)
    sweep(jaw, [(0.0, 0, 0.0, 0.042, 0.016), (0.07, 0, 0.012, 0.042, 0.016), (0.125, 0, 0.012, 0.03, 0.012)], "pink", seg=8, smooth=2)
    for s in (-1, 1):
        fang(jaw, 0.127, s * 0.038, -0.005, 0.012, 0.04)
        fang(jaw, 0.143, s * 0.016, -0.005, 0.008, 0.02)
        fang(jaw, 0.095, s * 0.05, -0.005, 0.009, 0.022)
    tuft(jaw, (0.1, 0, -0.04), (0.1, 0, -0.08), (0.075, 0, -0.14), 0.032)
    m.joint("muzzle", (0.2, 0, -0.03), on=head)
    # The helmet: leather, with ribs, flaps over his ears and a gold star.
    head.dome(0.152, face + Vector((-0.004, 0, 0.012)), (0, -10, 0), mat="leather", squash=(1.0, 1.07, 1.02), seg=16)
    sweep(head, [(0.21, 0, 0.082, 0.02, 0.012), (0.175, 0, 0.158, 0.02, 0.012), (0.075, 0, 0.203, 0.02, 0.012), (-0.03, 0, 0.165, 0.02, 0.012), (-0.075, 0, 0.08, 0.02, 0.012)], "wood_dark", seg=6, smooth=2, ends=(0.4, 0.4))

    def side(s):
        sweep(head, [(0.08, s * 0.148, 0.075, 0.016, 0.056), (0.09, s * 0.153, 0.01, 0.016, 0.046), (0.105, s * 0.132, -0.065, 0.013, 0.026)], "leather", seg=8, smooth=2, square=2.6, ends=(0.4, 0.8))
        head.pipe([(0.105, s * 0.13, -0.06), (0.112, s * 0.128, -0.12), (0.095, s * 0.1, -0.165)], 0.009, mat="leather", seg=5, smooth=2)
        head.cyl(0.013, 0.012, (0.092, s * 0.168, 0.015), axis="y", mat="brass", seg=10)
        # Ears, poked out through the top.
        ear = head.part("ear_" + ("left" if s > 0 else "right"), (0.072, s * 0.108, 0.158), (s * -34, 0, s * 12))
        ear.sways("x", 5, 1.7, 0.0 if s > 0 else 0.3)
        bead(ear, 0.056, (0, 0, 0.036), "fur", (0.5, 1, 1.05), seg=10)
        bead(ear, 0.038, (0.017, 0, 0.037), "pink", (0.4, 1, 1.05))
        # Goggles, with his eyes in them.
        lens = Vector((0.204, s * 0.054, 0.088))
        head.cyl(0.05, 0.03, lens - Vector((0.012, 0, 0)), (0, -12, s * 14), axis="x", mat="leather", seg=14, bevel=0)
        head.ring(0.044, 0.01, lens + Vector((0.006, s * 0.002, 0)), (0, -12, s * 14), axis="x", mat="brass", seg=14, sides=4)
        bead(head, 0.04, lens, "white", (0.42, 1, 1), (0, -12, s * 14), seg=12)
        bead(head, 0.02, lens + Vector((0.013, s * -0.004, -0.004)), "black", (0.4, 1, 1.15), (0, -12, s * 14))
        bead(head, 0.042, lens, "glass_clear", (0.58, 1, 1), (0, -12, s * 14), seg=12)
        sweep(head, [(0.196, s * 0.09, 0.09, 0.008, 0.02), (0.14, s * 0.145, 0.09, 0.008, 0.02), (0.06, s * 0.164, 0.095, 0.008, 0.02)], "wood_dark", seg=6, smooth=2, ends=(0.4, 0.4), square=3)
    both(side)
    head.rod((0.212, -0.012, 0.09), (0.212, 0.012, 0.09), 0.009, mat="brass")
    head.slab(star(0.052, 0.45), 0.016, (0.183, 0, 0.165), (0, -42, 0), plane="yz", mat="gold", bevel=0.004)

    def leg(front, s):
        name = "%s_%s" % ("front" if front else "back", "left" if s > 0 else "right")
        if front:
            hip = body.part("hip_" + name, (0.1, s * 0.088, -0.04))
            sweep(hip, [(-0.005, 0, 0.03, 0.058, 0.07), (0, s * 0.008, -0.06, 0.055, 0.062), (0.0, s * 0.01, -0.13, 0.05, 0.054)], "fur", seg=12, smooth=2, ends=(0.4, 0.8))
            knee = hip.part("knee_" + name, (0, s * 0.01, -0.14))
            sweep(knee, [(0, 0, 0.02, 0.043, 0.046), (0.004, 0, -0.07, 0.041, 0.044), (0.008, 0, -0.12, 0.045, 0.047)], "fur", seg=12, smooth=1, ends=(0, 0.4))
            foot = knee.part("foot_" + name, (0.008, 0, -0.13))
        else:
            hip = body.part("hip_" + name, (-0.185, s * 0.08, -0.01))
            sweep(hip, [(-0.01, 0, 0.035, 0.06, 0.09), (0.01, s * 0.02, -0.06, 0.066, 0.088), (0.028, s * 0.018, -0.14, 0.054, 0.06)], "fur", seg=12, smooth=2, ends=(0.4, 0.8))
            knee = hip.part("knee_" + name, (0.03, s * 0.018, -0.15))
            sweep(knee, [(0.005, 0, 0.02, 0.045, 0.05), (-0.035, 0, -0.07, 0.039, 0.043), (-0.045, 0, -0.14, 0.042, 0.044)], "fur", seg=12, smooth=2, ends=(0, 0.4))
            foot = knee.part("foot_" + name, (-0.045, 0, -0.15))
        # A big soft paw.
        bead(foot, 0.056, (0.018, 0, -0.012), "fur", (1.12, 1.02, 0.68), seg=10)
        for y in (-0.034, 0, 0.034):
            bead(foot, 0.028, (0.074 - abs(y) * 0.35, y, -0.024), "fur", (1.15, 0.82, 1), seg=7, rows=4)
            foot.cyl(0.008, 0.024, (0.104 - abs(y) * 0.35, y, -0.034), axis=(1, 0, -0.35), mat="bone", r2=0.001, seg=5, bevel=0)
        stride(hip, knee, foot, 0.0 if front == (s > 0) else 0.5, by=24, lift=34, fold=-1 if front else 1)
    for front in (True, False):
        both(lambda s: leg(front, s))
    # A ruff, from when he was in the circus.
    lean = Euler((0, math.radians(-27), 0)).to_matrix()

    def frill(r, x, i):
        a = math.tau * i / 18
        return Vector((0.03 + x, 0, 0.055)) + lean @ Vector((0, math.cos(a) * r, math.sin(a) * r))
    points = [p for i in range(18) for p in (frill(0.1, 0.02, i), frill(0.205, 0.016 * (-1) ** i, i), frill(0.2, 0.016 * (-1) ** i - 0.012, i), frill(0.1, -0.02, i))]
    _closed(body, points, [(i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) % 18 * 4 + (k + 1) % 4, (i + 1) % 18 * 4 + k) for i in range(18) for k in range(4)], "red")
    body.pipe([frill(0.206, 0.016 * (-1) ** i - 0.005, i) for i in range(18)], 0.012, mat="cream", seg=4, smooth=1, closed=True)
    # His tail, in two pieces that follow each other.
    tail = body.part("tail", (-0.25, 0, 0.05))
    tail.sways("z", 14, 1.9)
    sweep(tail, [(0.02, 0, 0, 0.026), (-0.06, 0, -0.03, 0.022), (-0.13, 0, 0.0, 0.019), (-0.155, 0, 0.07, 0.018)], "fur", seg=8, smooth=2)
    tip = tail.part("tail_tip", (-0.155, 0, 0.07))
    tip.sways("x", 16, 1.9, 0.25)
    sweep(tip, [(0, 0, 0, 0.018), (-0.005, 0, 0.07, 0.016), (-0.035, 0, 0.13, 0.015)], "fur", seg=8, smooth=2)
    tuft(tip, (-0.03, 0, 0.115), (-0.05, 0, 0.17), (-0.075, 0, 0.26), 0.04, flat=0.9)
    for (x, y, _), a in ring_of(4, 1, 45):
        tuft(tip, (-0.028, y * 0.01, 0.112), (-0.046 + x * 0.035, y * 0.035, 0.165), (-0.07 + x * 0.05, y * 0.052, 0.215 + 0.02 * x), 0.03, flat=0.8)


@model("foe_carrier")
def carrier(m):
    # A cage on tracks with its doors hanging open, and the dark inside it is looking at you.
    both(lambda s: crawler(m, s, 0.3, (-0.31, 0.082), (0.31, 0.082), 0.15, 3, 0.11))
    m.box((0.74, 0.44, 0.17), (0, 0, 0.19), mat="rust_dark")
    m.box((0.84, 0.7, 0.05), (0, 0, 0.275), mat="rust", bevel=0.01)
    both(lambda s: studs(m, row((-0.36, s * 0.352, 0.275), (0.36, s * 0.352, 0.275), 7), 0.012, "y" if s > 0 else "-y"))
    # What's inside: nothing you can see but the back wall of it.
    m.box((0.52, 0.32, 0.38), (-0.03, 0, 0.48), mat="black", bevel=0)
    for x in (-0.36, 0.36):
        both(lambda s: m.beam((x, s * 0.29, 0.29), (x * 0.97, s * 0.28, 0.68), (0.055, 0.055), mat="rust"))
    both(lambda s: m.beam((0.0, s * 0.295, 0.29), (0.0, s * 0.285, 0.68), (0.05, 0.04), mat="rust"))
    # The roof, with a hatch thrown open.
    m.box((0.82, 0.66, 0.05), (0, 0, 0.69), mat="rust", bevel=0.012, taper=(0.96, 0.95))
    m.box((0.4, 0.5, 0.026), (-0.17, 0, 0.725), mat="rust", taper=(0.93, 0.95))
    m.box((0.026, 0.5, 0.034), (0.05, 0, 0.723), mat="rust_dark", bevel=0)
    m.box((0.27, 0.42, 0.016), (0.215, 0, 0.717), mat="black", bevel=0)
    for y in (-0.21, 0.21):
        m.box((0.3, 0.03, 0.03), (0.215, y, 0.72), mat="rust_dark", bevel=0)
    m.box((0.032, 0.452, 0.034), (0.356, 0, 0.72), mat="rust_dark", bevel=0)
    studs(m, [(x, y, 0.74) for x in (-0.34, -0.17, -0.01) for y in (-0.21, 0.21)], 0.012)
    m.slab([(-0.05, -0.05), (0.06, -0.035), (0.05, 0.045), (-0.03, 0.06)], 0.012, (-0.25, -0.08, 0.741), mat="iron", bevel=0.003)

    def gate(part, wide, high, bars):
        # A barred door that hangs from its own Z axis and reaches along +X.
        for z in (0.012, high - 0.012):
            part.box((wide, 0.024, 0.026), (wide / 2, 0, z), mat="steel_dark", bevel=0)
        for x in (0.012, wide - 0.012):
            part.box((0.026, 0.026, high), (x, 0, high / 2), mat="steel_dark", bevel=0)
        for i in range(bars):
            part.rod((wide * (i + 1) / (bars + 1), 0, 0.01), (wide * (i + 1) / (bars + 1), 0, high - 0.01), 0.009, mat="steel", seg=6)
        part.box((wide * 0.96, 0.012, 0.03), (wide / 2, 0, high * 0.45), mat="steel_dark", bevel=0)
    for name, at, turn, wide in (("right", (-0.35, -0.315, 0.315), -118, 0.24), ("left", (0.02, 0.315, 0.315), 128, 0.24), ("front", (0.385, 0.28, 0.315), 48, 0.24)):
        door = m.part("door_" + name, at, (0, 0, turn))
        door.sways("z", 5, 2.3 + 0.4 * len(name))
        gate(door, wide, 0.34, 4)
        for z in (0.05, 0.29):
            door.cyl(0.018, 0.05, (0, 0, z), mat="iron", seg=8, bevel=0)
    lid = m.part("lid", (0.215, 0.22, 0.735), (-134, 0, 0))
    lid.sways("x", 3, 1.9)
    lid.box((0.29, 0.42, 0.016), (0, -0.21, 0), mat="steel_dark", bevel=0.004)
    for x in (-0.09, 0, 0.09):
        lid.box((0.035, 0.36, 0.022), (x, -0.21, 0), mat="steel", bevel=0)
    # Bars across the two that are still shut.
    for x, s in ((0.18, -1), (-0.18, 1)):
        for i in range(5):
            m.rod((x - 0.12 + i * 0.06, s * 0.292, 0.3), (x - 0.12 + i * 0.06, s * 0.285, 0.67), 0.011, mat="steel", seg=6)
        m.box((0.3, 0.02, 0.035), (x, s * 0.295, 0.47), mat="steel_dark", bevel=0)
        m.box((0.06, 0.03, 0.07), (x + 0.11 * s, s * 0.305, 0.47), mat="iron")

    def mite(i, at, turn, big=1.0):
        # Two or three red eyes, and claws over the sill.
        one = m.part("mite_%d" % i, at, (0, 0, turn))
        one.sways("x", 9, 1.2 + 0.23 * i, 0.31 * i % 1)
        one.dome(0.068 * big, (0, 0, 0.0), mat="rust_dark", squash=(1, 1.1, 1.15), seg=10)
        one.box((0.1 * big, 0.12 * big, 0.07), (0, 0, -0.03), mat="iron", bevel=0)
        for y, z, r in ((0.026, 0.03, 0.017), (-0.028, 0.033, 0.017), (0.0, 0.062, 0.01)):
            bead(one, r * big, (0.064 * big - abs(z - 0.03) * 0.35, y * big, z * big), "glow_red", seg=6, rows=4)
        for s in (-1, 1):
            one.pipe([(0.02, s * 0.06, -0.01), (0.05, s * 0.1, 0.045), (0.095, s * 0.085, -0.045)], 0.011, mat="iron", seg=4, smooth=2, r2=0.004)
    mite(0, (-0.24, -0.22, 0.36), -90)
    mite(1, (-0.12, -0.2, 0.42), -80, 0.85)
    mite(2, (0.31, -0.13, 0.36), -10)
    mite(3, (0.29, 0.08, 0.41), 8, 1.1)
    mite(4, (0.17, 0.215, 0.37), 90)
    mite(5, (0.24, 0.04, 0.735), -30, 0.9)
    for x, y, z in ((0.12, -0.175, 0.5), (0.24, -0.172, 0.41), (-0.23, 0.172, 0.43), (-0.1, 0.175, 0.54)):
        for d in (-0.024, 0.024):
            bead(m, 0.014, (x + d, y, z), "glow_red", seg=6, rows=4)
    # The back: a plate with a tail light, an engine hung on it, and a pipe.
    m.box((0.035, 0.54, 0.35), (-0.372, 0, 0.485), mat="rust")
    m.box((0.02, 0.3, 0.2), (-0.392, 0.05, 0.53), mat="rust_dark")
    studs(m, [(-0.402, y, z) for y in (-0.08, 0.18) for z in (0.45, 0.61)], 0.012, "-x")
    for y in (-0.21,):
        m.box((0.03, 0.05, 0.12), (-0.39, y, 0.53), mat="iron")
        m.box((0.02, 0.026, 0.09), (-0.402, y, 0.53), mat="glow_red", bevel=0.003)
    m.box((0.1, 0.3, 0.12), (-0.42, 0, 0.29), mat="rust_dark")
    grille(m, (0.2, 0.07), 3, (-0.472, 0, 0.29), (0, 0, 180), frame="iron", slat="iron")
    m.pipe([(-0.42, 0.12, 0.33), (-0.43, 0.22, 0.36), (-0.43, 0.24, 0.48), (-0.43, 0.24, 0.64), (-0.46, 0.24, 0.7)], 0.022, mat="iron", seg=7, smooth=2)
    # Two lamps on its brow.
    both(lambda s: m.cyl(0.035, 0.05, (0.4, s * 0.22, 0.225), axis="x", mat="iron", seg=12))
    both(lambda s: m.cyl(0.027, 0.012, (0.428, s * 0.22, 0.225), axis="x", mat="glow_amber", seg=12, bevel=0))
    m.joint("muzzle", (0.42, 0, 0.36))


@model("foe_harpooner")
def harpooner(m):
    # A whaler that has lost the sea: a winch, a gun and a great barbed harpoon, on tracks.
    both(lambda s: crawler(m, s, 0.275, (-0.32, 0.088), (0.2, 0.078), 0.15, 3, 0.105))
    m.box((0.66, 0.4, 0.14), (-0.07, 0, 0.2), mat="rust_dark")
    m.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.4, 0.2, 0.25), (-0.4, 0.18, 0.33), (0.06, 0.2, 0.25), (0.04, 0.18, 0.33))], mat="rust", bevel=0.01)
    both(lambda s: m.box((0.5, 0.15, 0.02), (-0.08, s * 0.275, 0.273), mat="rust"))
    both(lambda s: studs(m, row((-0.35, s * 0.193, 0.29), (0.0, s * 0.193, 0.29), 5), 0.012, "y" if s > 0 else "-y"))
    # Its face is one red lamp in a box.
    m.box((0.21, 0.32, 0.24), (0.17, 0, 0.32), mat="rust", taper=(0.88, 0.88), bevel=0.014)
    m.box((0.03, 0.2, 0.17), (0.272, 0, 0.32), (0, -6, 0), mat="steel_dark")
    m.cyl(0.062, 0.03, (0.288, 0, 0.322), (0, -6, 0), axis="x", mat="iron", seg=14, bevel=0)
    m.ring(0.052, 0.01, (0.304, 0, 0.323), (0, -6, 0), axis="x", mat="steel", seg=14, sides=5)
    bead(m, 0.046, (0.298, 0, 0.323), "glow_red", (0.45, 1, 1), seg=12)
    studs(m, [(0.29, y, z) for y in (-0.08, 0.08) for z in (0.255, 0.385)], 0.01, "x")
    m.box((0.07, 0.22, 0.02), (0.29, 0, 0.42), (0, 14, 0), mat="rust")
    both(lambda s: grille(m, (0.12, 0.1), 3, (0.16, s * 0.152, 0.32), (0, 0, 90 * s), frame="rust_dark", slat="iron"))
    # The winch, wound with wire rope.
    winch = m.part("winch", (-0.28, 0, 0.49))
    for y in (-0.135, 0.135):
        winch.cyl(0.155, 0.024, (0, y, 0), axis="y", mat="steel_dark", seg=20)
        for (x, z, _), a in ring_of(5, 0.105, 15):
            winch.cyl(0.026, 0.03, (x, y, z), axis="y", mat="dark", seg=7, bevel=0)
    winch.cyl(0.085, 0.26, axis="y", mat="dark", seg=16, bevel=0)
    for i in range(6):
        winch.ring(0.108 + 0.009 * (i % 2), 0.023, (0, -0.1 + i * 0.04, 0), axis="y", mat="steel", seg=16, sides=4)
    winch.cyl(0.035, 0.38, axis="y", mat="iron", seg=10)
    both(lambda s: m.slab([(-0.36, 0.3), (-0.19, 0.3), (-0.235, 0.52), (-0.325, 0.52)], 0.035, (0, s * 0.172, 0), plane="xz", mat="rust"))
    m.pipe([(-0.28, -0.19, 0.49), (-0.28, -0.225, 0.49), (-0.25, -0.225, 0.56), (-0.22, -0.225, 0.6), (-0.22, -0.27, 0.6)], 0.012, mat="steel", seg=6, smooth=1)
    # A motor along its right side, that turns the winch.
    m.cyl(0.068, 0.2, (-0.07, -0.2, 0.355), axis="x", mat="steel_dark", seg=14)
    for i in range(3):
        m.ring(0.068, 0.01, (-0.125 + i * 0.055, -0.2, 0.355), axis="x", mat="iron", seg=12, sides=4)
    m.cyl(0.035, 0.05, (0.045, -0.2, 0.355), axis="x", mat="iron", seg=10)
    m.box((0.12, 0.09, 0.05), (-0.07, 0.17, 0.35), mat="olive")
    m.box((0.13, 0.1, 0.014), (-0.07, 0.17, 0.378), mat="olive")
    # The gun, in a yoke.
    both(lambda s: m.slab([(-0.09, 0.3), (0.08, 0.3), (0.045, 0.6), (-0.035, 0.6)], 0.03, (-0.01, s * 0.095, 0), plane="xz", mat="rust"))
    gun = m.part("gun", (-0.03, 0, 0.59), (0, 5, 0))
    gun.cyl(0.035, 0.25, axis="y", mat="steel", seg=12)
    gun.cyl(0.074, 0.22, (0.01, 0, 0), axis="x", mat="gunmetal", seg=16)
    gun.cyl(0.087, 0.06, (-0.1, 0, 0), axis="x", mat="steel_dark", seg=16)
    gun.cyl(0.03, 0.05, (-0.15, 0, 0), axis="x", mat="iron", seg=10)
    gun.tube(0.063, 0.13, 0.017, (0.17, 0, 0), axis="x", mat="steel_dark", seg=16)
    gun.ring(0.065, 0.013, (0.225, 0, 0), axis="x", mat="steel", seg=16, sides=5)
    gun.cyl(0.028, 0.2, (0.03, 0, 0.09), axis="x", mat="steel_dark", seg=10)
    both(lambda s: gun.box((0.02, 0.02, 0.04), (0.09 * s + 0.03, 0, 0.06), mat="iron", bevel=0))
    harpoon = gun.part("harpoon", (0.2, 0, 0))
    harpoon.rod((-0.05, 0, 0), (0.17, 0, 0), 0.021, mat="steel", seg=8)
    harpoon.cyl(0.032, 0.035, (0.1, 0, 0), axis="x", mat="iron", seg=8, bevel=0)
    # Its head has four edges and two barbs.
    harpoon.hull([(0.31, 0, 0), (0.195, 0.062, 0), (0.195, -0.062, 0), (0.195, 0, 0.034), (0.195, 0, -0.034), (0.15, 0, 0.018), (0.15, 0, -0.018)], mat="chrome", bevel=0.004)
    both(lambda s: harpoon.hull([(0.24, s * 0.036, 0.011), (0.24, s * 0.036, -0.011), (0.195, s * 0.024, 0.014), (0.195, s * 0.024, -0.014), (0.1, s * 0.1, 0.005), (0.1, s * 0.1, -0.005)], mat="steel", bevel=0.003))
    m.joint("muzzle", (0.3, 0, 0), on=harpoon)
    # The rope, from the winch to the harpoon, with plenty to spare.
    m.pipe([(-0.27, 0.05, 0.605), (-0.19, 0.06, 0.66), (-0.08, 0.075, 0.69), (0.06, 0.075, 0.655), (0.17, 0.06, 0.6), (0.255, 0.012, 0.56)], 0.0105, mat="steel", seg=5, smooth=3)
    m.pipe([(-0.2, -0.09, 0.42), (-0.12, -0.15, 0.44), (0.03, -0.285, 0.33), (-0.06, -0.345, 0.29), (-0.21, -0.29, 0.3), (-0.3, -0.21, 0.36)], 0.0105, mat="steel", seg=5, smooth=3)
    whip = m.part("aerial", (-0.36, 0.16, 0.33))
    whip.sways("x", 5, 1.5)
    whip.rod((0, 0, 0), (-0.03, 0.01, 0.42), 0.006, mat="iron", r2=0.003)
    whip.slab([(0, 0), (0, 0.06), (-0.09, 0.03)], 0.006, (-0.026, 0.01, 0.34), plane="xz", mat="red", bevel=0)


@model("foe_lancer")
def lancer(m):
    # A brass telescope full of red light, on tracks that can hardly carry it.
    both(lambda s: crawler(m, s, 0.25, (-0.29, 0.082), (0.19, 0.075), 0.16, 3, 0.1))
    m.box((0.6, 0.36, 0.13), (-0.06, 0, 0.19), mat="rust_dark")
    m.box((0.5, 0.3, 0.07), (-0.07, 0, 0.28), mat="rust", taper=(0.85, 0.85))
    both(lambda s: m.box((0.48, 0.17, 0.02), (-0.05, s * 0.25, 0.262), mat="rust"))
    # Its little eye, low down in front.
    m.box((0.08, 0.17, 0.09), (0.26, 0, 0.2), mat="rust")
    bead(m, 0.028, (0.3, 0.035, 0.205), "glow_red", (0.5, 1, 1), seg=10)
    bead(m, 0.018, (0.3, -0.035, 0.205), "glow_red", (0.5, 1, 1), seg=8)
    m.box((0.05, 0.18, 0.014), (0.29, 0, 0.245), (0, 14, 0), mat="rust_dark")
    # The saddle that the tube lies in.
    for x in (-0.24, 0.05):
        m.slab([(-0.17, 0.0), (0.17, 0.0), (0.15, 0.27), (0.115, 0.28), (0.08, 0.2), (0, 0.165), (-0.08, 0.2), (-0.115, 0.28), (-0.15, 0.27)], 0.05, (x, 0, 0.29), plane="yz", mat="rust")
    both(lambda s: m.beam((-0.24, s * 0.12, 0.33), (0.05, s * 0.12, 0.42), (0.024, 0.036), mat="rust_dark"))
    both(lambda s: studs(m, [(0.078, s * 0.115, z) for z in (0.34, 0.45, 0.54)], 0.012, "x"))
    tube = m.part("tube", (-0.02, 0, 0.58))
    # The brass end, like the back of a cannon.
    tube.lathe([(0, 0), (0.07, 0.0), (0.105, 0.02), (0.128, 0.035), (0.128, 0.075), (0.118, 0.085), (0.118, 0.105), (0.13, 0.115), (0.13, 0.15), (0.12, 0.16), (0, 0.16)], (-0.43, 0, 0), axis="x", mat="brass", seg=20, bevel=0.004)
    tube.cyl(0.04, 0.03, (-0.435, 0, 0), axis="x", mat="iron", seg=12)
    tube.cyl(0.02, 0.02, (-0.452, 0, 0), axis="x", mat="glow_red", seg=10, bevel=0)
    tube.cyl(0.118, 0.3, (-0.15, 0, 0), axis="x", mat="rust", seg=20)
    tube.ring(0.118, 0.014, (-0.13, 0, 0), axis="x", mat="brass", seg=20, sides=6)
    for x in (-0.23, -0.07):
        for a in (20, 65, 115, 160):
            way = Vector((0, math.cos(math.radians(a)), math.sin(math.radians(a))))
            studs(tube, [Vector((x, 0, 0)) + way * 0.119], 0.012, way)
    # A gauge, so that somebody can read how cross it is.
    for y, z in ((-0.083, 0.083),):
        way = (0, -1, 1)
        tube.cyl(0.046, 0.03, (-0.185, y, z), axis=way, mat="brass", seg=14)
        tube.cyl(0.037, 0.012, (-0.185, y - 0.012, z + 0.012), axis=way, mat="cream", seg=14, bevel=0)
        tube.beam((-0.185, y - 0.017, z + 0.017), (-0.163, y - 0.003, z + 0.031), (0.007, 0.005), mat="red", bevel=0)
    # The glass, with the light going round inside it.
    tube.cyl(0.03, 0.4, (0.2, 0, 0), axis="x", mat="glow_red", seg=12, bevel=0)
    tube.coil((0.02, 0, 0), (0.4, 0, 0), 0.062, 5, 0.011, mat="copper", seg=4)
    tube.lathe([(0.102, 0), (0.102, 0.4)], (0.01, 0, 0), axis="x", mat="glass_clear", seg=20)
    for x, r, w in ((0.01, 0.12, 0.045), (0.205, 0.114, 0.032), (0.39, 0.12, 0.05)):
        tube.lathe([(0.09, -w / 2), (r, -w / 2), (r, w / 2), (0.09, w / 2)], (x, 0, 0), axis="x", mat="brass", seg=20, bevel=0.003)
    for a in (45, 135, 225, 315):
        y, z = math.cos(math.radians(a)) * 0.112, math.sin(math.radians(a)) * 0.112
        tube.rod((0.01, y, z), (0.39, y, z), 0.009, mat="brass", seg=6)
    # The lens.
    tube.lathe([(0.085, 0), (0.122, 0), (0.132, 0.02), (0.132, 0.045), (0.112, 0.052), (0.1, 0.03), (0.085, 0.03)], (0.405, 0, 0), axis="x", mat="brass", seg=22, bevel=0.003)
    tube.dome(0.102, (0.425, 0, 0), mat="glow_red", squash=(1, 1, 0.4), seg=18, axis="x")
    m.joint("muzzle", (0.475, 0, 0), on=tube)
    # Red hoses, hanging anyhow.
    for s in (-1, 1):
        for i, (x0, x1, low) in enumerate(((-0.36, -0.3, 0.36), (-0.2, -0.12, 0.33), (-0.03, -0.17, 0.36))):
            m.pipe([(x0, s * 0.115, 0.55), (x0 - 0.02 * (1 - i), s * 0.19, 0.5), (x0 - 0.01, s * 0.225, low + 0.02), (x1, s * 0.215, low - 0.055), (x1 + 0.03, s * 0.16, 0.29)], 0.015, mat="red", seg=6, smooth=2)
    m.box((0.12, 0.26, 0.12), (-0.38, 0, 0.27), mat="iron")
    grille(m, (0.2, 0.08), 3, (-0.445, 0, 0.27), (0, 0, 180), frame="rust_dark", slat="steel_dark")


def hound(m, neck, ears, stocky=1.0):
    """A robot dog out of rusty plate, without what it carries. `neck` is where its head joins on, seen from its body.
    Gives back its body and its head."""
    w = stocky
    body = m.part("body", (-0.03, 0, 0.4))
    body.bobs(0.018)
    line = [(-0.27, 0, 0.025, 0.04, 0.045), (-0.2, 0, 0.02, 0.075 * w, 0.082), (-0.07, 0, 0.035, 0.052 * w, 0.052), (0.05, 0, 0.005, 0.08 * w, 0.108), (0.15, 0, 0.0, 0.085 * w, 0.122), (0.21, 0, 0.03, 0.06 * w, 0.09)]
    sweep(body, line, "rust_dark", seg=12, smooth=2)

    def plate(a, b, begin, end, flare=0.012, mat="rust", seg=8):
        def at(t):
            i = min(int(t), len(line) - 2)
            return [p + (q - p) * (t - i) for p, q in zip(line[i], line[i + 1])]
        spots = [at(a + (b - a) * k / 2) for k in range(3)]
        for k, p in enumerate(spots):
            p[3] += 0.003 + flare * k / 2
            p[4] += 0.003 + flare * k / 2
        shell(body, [tuple(p) for p in spots], begin, end, 0.012, mat, seg=seg, smooth=1, bevel=0.004)
    # Plates that overlap from its neck to its tail, and bare ribs of them round its deep chest.
    plate(2.75, 1.95, 25, 155, seg=6)
    plate(2.2, 1.4, 20, 160, seg=6)
    plate(1.7, 0.1, -12, 192)
    plate(3.45, 2.65, -65, 245, 0.01)
    plate(4.25, 3.3, -80, 260, 0.01)
    plate(4.95, 4.1, -60, 240, 0.008)
    # Its waist is cables and a ram.
    for s in (-1, 1):
        body.rod((-0.14, s * 0.052 * w, -0.0), (0.03, s * 0.07 * w, -0.045), 0.012, mat="steel", seg=6)
        body.pipe([(-0.16, s * 0.03, -0.035), (-0.08, s * 0.025, -0.03), (0.02, s * 0.04, -0.08)], 0.012, seg=5, smooth=2)
    # A spine of knobs.
    studs(body, [(x, 0, z) for x, z in ((-0.215, 0.121), (-0.14, 0.115), (-0.03, 0.115))], 0.016, mat="iron")
    nx, nz = neck
    line_up = [(0.17, 0, 0.055, 0.066 * w, 0.082), ((0.2 + nx) / 2 + 0.005, 0, (0.06 + nz) / 2 - 0.004, 0.054, 0.064), (nx, 0, nz, 0.045, 0.052)]
    sweep(body, line_up, "dark", seg=10, smooth=2)
    for a, b in ((0.0, 0.42), (0.34, 0.72), (0.64, 1.0)):
        spots = []
        for t in (b, a):
            t *= 2
            i = min(int(t), 1)
            p = [u + (v - u) * (t - i) for u, v in zip(line_up[i], line_up[i + 1])]
            grow = 0.012 if len(spots) else 0.003
            spots.append((p[0], p[1], p[2], p[3] + grow, p[4] + grow))
        shell(body, spots, 5, 175, 0.011, "rust", seg=6, smooth=1, bevel=0.004)

    head = body.part("head", (nx + 0.015, 0, nz + 0.012))
    head.sways("y", 4, 2.1)
    # A skull, a long snout and heavy brows.
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.045, 0.04, -0.045), (-0.055, 0.042, 0.03), (-0.02, 0.05, 0.052), (0.05, 0.036, 0.045), (0.06, 0.04, -0.03), (0.0, 0.056, -0.035), (0.0, 0.058, 0.02))], mat="rust", bevel=0.007)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.03, 0.04, -0.03), (0.03, 0.032, 0.03), (0.075, 0.03, 0.016), (0.18, 0.022, -0.002), (0.19, 0.018, -0.03), (0.11, 0.031, -0.032))], mat="rust", bevel=0.006)
    head.box((0.026, 0.034, 0.024), (0.186, 0, -0.002), mat="black", bevel=0.005)
    for s in (-1, 1):
        head.hull([(x, s * y, z) for x, y, z in ((0.042, 0.034, 0.026), (0.092, 0.033, 0.0), (0.05, 0.036, 0.0), (0.042, 0.053, 0.022), (0.09, 0.036, 0.0), (0.048, 0.052, 0.002))], mat="glow_red", bevel=0)
        head.hull([(x, s * y, z) for x, y, z in ((-0.01, 0.03, 0.05), (0.1, 0.012, 0.022), (0.1, 0.034, 0.013), (0.0, 0.062, 0.038), (0.0, 0.03, 0.06), (0.09, 0.016, 0.034), (0.04, 0.056, 0.033))], mat="rust_dark", bevel=0.003)
        head.cyl(0.024, 0.016, (-0.01, s * 0.056, -0.016), axis="y", mat="iron", seg=10, bevel=0)
        ear = head.part("ear_" + ("left" if s > 0 else "right"), (-0.022, s * 0.036, 0.044), (s * -13, -14, 0))
        ear.sways("x", 6, 0.9, 0.0 if s > 0 else 0.4)
        wide, tall = ears
        ear.hull([(-0.012, -wide, -0.01), (-0.012, wide, -0.01), (0.022, -wide * 0.8, -0.01), (0.022, wide * 0.8, -0.01), (-0.008, -wide * 0.72, tall * 0.5), (-0.008, wide * 0.72, tall * 0.5), (-0.014, 0, tall), (0.0, 0, tall * 0.93)], mat="rust", bevel=0.004)
        ear.hull([(0.02, -wide * 0.5, 0.012), (0.02, wide * 0.5, 0.012), (0.004, 0, tall * 0.72), (0.0, -wide * 0.5, 0.012), (0.0, wide * 0.5, 0.012)], mat="black", bevel=0)
        for x, long in ((0.172, 0.03), (0.146, 0.018), (0.124, 0.018), (0.102, 0.018)):
            head.cyl(0.007, long, (x, s * (0.018 + (0.19 - x) * 0.12), -0.028 - long / 2), axis="-z", mat="bone", r2=0.001, seg=5, bevel=0)
    jaw = head.part("jaw", (0.015, 0, -0.038), (0, 17, 0))
    jaw.sways("y", 5, 0.8)
    jaw.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.02, 0.036, 0.008), (-0.01, 0.034, -0.026), (0.06, 0.028, -0.028), (0.145, 0.016, -0.018), (0.155, 0.014, 0.0), (0.06, 0.03, 0.002))], mat="rust_dark", bevel=0.005)
    for s in (-1, 1):
        for x, long in ((0.142, 0.026), (0.118, 0.015), (0.096, 0.015)):
            jaw.cyl(0.006, long, (x, s * (0.013 + (0.155 - x) * 0.13), long / 2 - 0.003), mat="bone", r2=0.001, seg=5, bevel=0)

    def paw(foot):
        foot.cyl(0.024, 0.052, axis="y", mat="iron", seg=10, bevel=0)

    def toes(foot, x, low):
        # `low` is how far the ground is below the ankle.
        foot.box((0.085, 0.066, 0.036), (x + 0.012, 0, 0.018 - low), mat="rust", taper=(0.7, 0.75), shift=(-0.008, 0), bevel=0.005)
        for y in (-0.024, 0, 0.024):
            foot.box((0.044, 0.02, 0.026), (x + 0.066 - abs(y) * 0.3, y, 0.013 - low), mat="rust_dark", taper=(0.7, 0.8), bevel=0)
            foot.cyl(0.007, 0.022, (x + 0.095 - abs(y) * 0.3, y, 0.009 - low), axis=(1, 0, -0.25), mat="steel", r2=0.001, seg=5, bevel=0)

    def leg(front, s):
        name = ("front_" if front else "back_") + ("left" if s > 0 else "right")
        if front:
            hip = body.part("hip_" + name, (0.13, s * 0.1 * w, -0.03))
            hip.cyl(0.056, 0.05, (0, s * 0.01, 0.008), axis="y", mat="rust", seg=16)
            hip.cyl(0.03, 0.066, (0, s * 0.01, 0.008), axis="y", mat="steel_dark", seg=10, bevel=0)
            hip.hull([(x, s * y, z) for x, y, z in ((-0.04, -0.004, 0.02), (0.042, -0.004, 0.01), (-0.062, 0.004, -0.13), (-0.008, 0.004, -0.15), (-0.038, 0.034, 0.0), (0.04, 0.034, -0.005), (-0.054, 0.036, -0.12), (-0.014, 0.036, -0.135))], mat="rust", bevel=0.006)
            knee = hip.part("knee_" + name, (-0.035, s * 0.016, -0.14))
            knee.cyl(0.029, 0.056, axis="y", mat="iron", seg=10)
            knee.beam((0, 0, 0), (0.028, 0, -0.165), (0.042, 0.05), mat="rust", taper=(0.7, 0.62), bevel=0.006)
            knee.rod((0.03, 0, -0.01), (0.044, 0, -0.12), 0.009, mat="steel", seg=6)
            foot = knee.part("foot_" + name, (0.028, 0, -0.168))
            paw(foot)
            toes(foot, 0.0, 0.062)
            stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=24, lift=36, fold=-1)
        else:
            hip = body.part("hip_" + name, (-0.195, s * 0.084 * w, 0.015))
            hip.slab([(-0.055, 0.035), (-0.02, 0.066), (0.03, 0.06), (0.062, 0.015), (0.085, -0.13), (0.06, -0.18), (0.022, -0.165), (-0.05, -0.055)], 0.042, (0, s * 0.016, 0), plane="xz", mat="rust", bevel=0.008)
            hip.cyl(0.038, 0.056, (0.0, s * 0.017, 0.0), axis="y", mat="iron", seg=14)
            hip.cyl(0.018, 0.066, (0.0, s * 0.017, 0.0), axis="y", mat="steel", seg=6, bevel=0)
            studs(hip, [(0.035, s * 0.037, -0.075), (0.053, s * 0.037, -0.115)], 0.009, "y" if s > 0 else "-y")
            knee = hip.part("knee_" + name, (0.054, s * 0.016, -0.155))
            knee.cyl(0.031, 0.054, axis="y", mat="iron", seg=10)
            knee.beam((0, 0, 0), (-0.11, 0, -0.105), (0.042, 0.054), mat="rust", taper=(0.75, 0.62), bevel=0.006)
            knee.rod((-0.02, 0, 0.012), (-0.112, 0, -0.07), 0.009, mat="steel", seg=6)
            foot = knee.part("foot_" + name, (-0.115, 0, -0.11))
            foot.cyl(0.027, 0.05, axis="y", mat="iron", seg=10, bevel=0)
            foot.beam((-0.004, 0, 0.0), (0.022, 0, -0.125), (0.034, 0.036), mat="rust", taper=(0.9, 0.9), bevel=0.005)
            toes(foot, 0.024, 0.15)
            stride(hip, knee, foot, 0.5 if s > 0 else 0.0, by=24, lift=36)
    for front in (True, False):
        both(lambda s: leg(front, s))
    # A tail in links.
    tail = body.part("tail", (-0.265, 0, 0.055))
    tail.sways("z", 13, 0.9)
    tail.rod((0.03, 0, -0.01), (-0.085, 0, 0.045), 0.03, mat="rust", r2=0.022, seg=8, bevel=0.004)
    more = tail.part("tail_end", (-0.075, 0, 0.04))
    more.sways("z", 17, 0.9, 0.2)
    more.rod((0.01, 0, -0.005), (-0.055, 0, 0.012), 0.029, mat="rust", r2=0.021, seg=8, bevel=0.004)
    more.rod((-0.04, 0, 0.008), (-0.11, 0, 0.0), 0.027, mat="rust", r2=0.004, seg=8)
    return body, head, jaw


@model("foe_flame_dog")
def flame_dog(m):
    # A thin hound with sharp ears, a can of petrol on its back, and a light at its lips.
    body, head, jaw = hound(m, (0.25, 0.165), (0.026, 0.115), 0.95)
    can = body.part("can", (-0.035, 0, 0.115))
    can.sways("y", 1.5, 1.1)
    can.box((0.205, 0.125, 0.19), (0, 0, 0.09), mat="red", bevel=0.016)
    can.box((0.13, 0.1, 0.02), (-0.03, 0, 0.19), mat="red", bevel=0.006)
    # The cross pressed into both sides.
    for s in (-1, 1):
        y = s * 0.063
        for a, b in (((-0.075, 0.025), (0.075, 0.155)), ((-0.075, 0.155), (0.075, 0.025))):
            can.beam((a[0], y, a[1]), (b[0], y, b[1]), (0.018, 0.022), mat="red", bevel=0.005)
        for a, b in (((-0.082, 0.018), (0.082, 0.018)), ((-0.082, 0.162), (0.082, 0.162))):
            can.beam((a[0], y, a[1]), (b[0], y, b[1]), (0.014, 0.014), mat="red", bevel=0)
    for y in (-0.032, 0, 0.032):
        can.pipe([(-0.085, y, 0.18), (-0.08, y, 0.222), (0.01, y, 0.222), (0.018, y, 0.18)], 0.0085, mat="red", seg=5, smooth=1)
    can.cyl(0.026, 0.05, (0.066, 0, 0.195), (0, 22, 0), mat="steel_dark", seg=10)
    can.cyl(0.031, 0.018, (0.075, 0, 0.218), (0, 22, 0), mat="steel", seg=8)
    # Two straps, and a hose along its neck.
    for x in (-0.065, 0.055):
        can.box((0.022, 0.136, 0.2), (x, 0, 0.085), mat="leather", bevel=0.003)
        body.ring(0.079, 0.012, (x - 0.035, 0, 0.022), axis="x", mat="leather", seg=14, sides=4)
    body.pipe([(0.035, -0.04, 0.17), (0.09, -0.07, 0.19), (0.15, -0.085, 0.13), (0.2, -0.082, 0.1), (0.245, -0.07, 0.105), (0.29, -0.055, 0.12)], 0.013, seg=6, smooth=2)
    body.cyl(0.02, 0.03, (0.15, -0.088, 0.13), axis=(1, 0, -0.5), mat="brass", seg=8, bevel=0)
    # The burner, in its mouth like a bone it won't give back.
    head.pipe([(0.0, -0.05, -0.05), (0.05, -0.05, -0.058), (0.1, -0.034, -0.05), (0.15, 0, -0.045)], 0.01, mat="copper", seg=6, smooth=2)
    head.tube(0.021, 0.085, 0.006, (0.19, 0, -0.045), axis="x", mat="steel_dark", seg=10)
    head.ring(0.021, 0.006, (0.2, 0, -0.045), axis="x", mat="brass", seg=10, sides=4)
    flame = head.part("flame", (0.234, 0, -0.045))
    flame.sways("y", 13, 0.37)
    sweep(flame, [(-0.012, 0, 0.0, 0.013), (0.012, 0, 0.012, 0.027), (0.026, 0, 0.045, 0.021), (0.022, 0, 0.08, 0.009), (0.03, 0, 0.108, 0.002)], "glow_orange", seg=8, smooth=2, ends=(0.4, 0.4))
    sweep(flame, [(-0.008, 0, -0.004, 0.01), (0.022, 0, 0.004, 0.019), (0.036, 0, 0.024, 0.012), (0.034, 0, 0.044, 0.002)], "glow_amber", seg=8, smooth=1, ends=(0.4, 0.4))
    m.joint("muzzle", (0.24, 0, -0.045), on=head)


@model("foe_gun_hound")
def gun_hound(m):
    # A heavier hound, with its head down under a gun as long as it is.
    body, head, jaw = hound(m, (0.3, 0.115), (0.03, 0.075), 1.12)
    # Moss, where the rain collects.
    for x, y, z, r in ((0.085, 0.045, 0.118, 0.034), (0.055, 0.015, 0.132, 0.026), (-0.17, -0.04, 0.108, 0.026)):
        bead(body, r, (x, y, z), "moss", (1.25, 1, 0.4))
    # The mounting is bolted through its back.
    body.box((0.16, 0.13, 0.035), (-0.055, 0, 0.115), mat="iron", taper=(0.85, 0.85))
    body.cyl(0.05, 0.05, (-0.055, 0, 0.145), mat="steel_dark", seg=14)
    studs(body, [(x, y, 0.136) for x in (-0.115, 0.005) for y in (-0.045, 0.045)], 0.011, mat="steel")
    gun = body.part("gun", (-0.055, 0, 0.17), (0, -1.5, 0))
    both(lambda s: gun.slab([(-0.05, -0.01), (0.05, -0.01), (0.03, 0.115), (-0.03, 0.115)], 0.018, (0, s * 0.052, 0), plane="xz", mat="rust", bevel=0.004))
    gun.cyl(0.022, 0.135, (0, 0, 0.085), axis="y", mat="steel", seg=10)
    gun.box((0.25, 0.084, 0.09), (-0.075, 0, 0.09), mat="gunmetal", bevel=0.009)
    gun.box((0.17, 0.06, 0.03), (-0.085, 0, 0.143), mat="steel_dark")
    gun.cyl(0.043, 0.05, (-0.21, 0, 0.09), axis="x", mat="steel_dark", seg=14)
    gun.cyl(0.02, 0.04, (-0.24, 0, 0.09), axis="x", mat="iron", seg=8, bevel=0)
    gun.rod((-0.12, -0.04, 0.1), (-0.13, -0.09, 0.115), 0.009, mat="steel", seg=6)
    bead(gun, 0.015, (-0.13, -0.092, 0.116), "black")
    gun.cyl(0.04, 0.1, (0.09, 0, 0.09), axis="x", mat="gunmetal", seg=14)
    gun.cyl(0.027, 0.28, (0.25, 0, 0.09), axis="x", mat="steel_dark", seg=12, bevel=0)
    for x in (0.16, 0.19, 0.22):
        gun.ring(0.029, 0.007, (x, 0, 0.09), axis="x", mat="steel", seg=12, sides=4)
    gun.cyl(0.015, 0.2, (0.13, 0, 0.045), axis="x", mat="steel", seg=8, bevel=0)
    gun.box((0.02, 0.026, 0.06), (0.225, 0, 0.062), mat="iron", bevel=0)
    gun.tube(0.04, 0.085, 0.014, (0.405, 0, 0.09), axis="x", mat="gunmetal", seg=12)
    both(lambda s: gun.box((0.03, 0.012, 0.03), (0.4, s * 0.037, 0.09), mat="dark", bevel=0))
    # A sight with a red eye of its own.
    gun.cyl(0.02, 0.11, (-0.02, -0.025, 0.175), axis="x", mat="black", seg=10)
    gun.cyl(0.024, 0.02, (0.036, -0.025, 0.175), axis="x", mat="steel_dark", seg=10, bevel=0)
    gun.cyl(0.018, 0.006, (0.047, -0.025, 0.175), axis="x", mat="glow_red", seg=10, bevel=0)
    # A box of shells on the left, and the belt.
    gun.box((0.11, 0.055, 0.1), (-0.085, 0.078, 0.06), mat="olive")
    gun.box((0.118, 0.062, 0.015), (-0.085, 0.078, 0.113), mat="olive", bevel=0.003)
    for i in range(5):
        gun.cyl(0.0095, 0.05, (0.01 + i * 0.004, 0.084 - i * 0.012, 0.115 + 0.012 * math.sin(i * 0.8)), (0, 0, 0), axis="x", mat="brass", seg=6, bevel=0)
    m.joint("muzzle", (0.45, 0, 0.09), on=gun)


@model("foe_leaper")
def leaper(m):
    # An iron grasshopper with bedsprings for shins.
    body = m.part("body", (0.05, 0, 0.35), (0, 7, 0))
    body.bobs(0.014)
    line = [(-0.4, 0, 0.055, 0.018, 0.02), (-0.3, 0, 0.045, 0.05, 0.052), (-0.17, 0, 0.025, 0.074, 0.078), (-0.03, 0, 0.01, 0.084, 0.092), (0.09, 0, 0.005, 0.082, 0.094), (0.17, 0, 0.0, 0.066, 0.08)]
    sweep(body, line, "rust_dark", seg=12, smooth=2)

    def at(t):
        i = min(int(t), len(line) - 2)
        return [p + (q - p) * (t - i) for p, q in zip(line[i], line[i + 1])]
    for i in range(6):
        a, b = 0.1 + i * 0.55, 0.85 + i * 0.55
        spots = []
        for k in range(2):
            p = at(b + (a - b) * k)
            spots.append((p[0], 0, p[2], p[3] + 0.003 + 0.01 * k, p[4] + 0.003 + 0.01 * k))
        shell(body, spots, -35, 215, 0.01, "rust", seg=8, smooth=1, bevel=0.004)
    # Wing cases, that haven't opened for years.
    for s in (-1, 1):
        body.hull([(x, s * y, z) for x, y, z in ((0.08, 0.02, 0.116), (0.08, 0.085, 0.07), (-0.12, 0.012, 0.128), (-0.12, 0.09, 0.07), (-0.4, 0.012, 0.115), (-0.37, 0.05, 0.092), (0.08, 0.02, 0.1), (0.08, 0.075, 0.06), (-0.4, 0.012, 0.103), (-0.12, 0.08, 0.06))], (0, 0, 0.02), mat="rust_dark", bevel=0.005)
        studs(body, [(-0.05 - i * 0.09, s * 0.05, 0.133 - i * 0.003) for i in range(3)], 0.011, (0, s * 0.6, 1))
    # A saddle of thick plate over its shoulders.
    body.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.03, 0.1, -0.05), (0.03, 0.098, 0.04), (0.02, 0.04, 0.125), (0.19, 0.088, -0.045), (0.195, 0.082, 0.035), (0.19, 0.035, 0.1), (0.06, 0.0, 0.142), (0.18, 0.0, 0.118))], mat="rust", bevel=0.009)
    studs(body, [(x, s * 0.094, z) for s in (-1, 1) for x, z in ((0.06, -0.02), (0.165, -0.02))], 0.012, "y")
    for x, y, r in ((-0.03, 0.03, 0.034), (0.02, 0.055, 0.026)):
        bead(body, r, (x, y, 0.136), "moss", (1.3, 1, 0.4))
    # Its long face, and the eyes on the sides of it.
    head = body.part("head", (0.2, 0, 0.03), (0, -7, 0))
    head.sways("y", 5, 1.6)
    head.cyl(0.06, 0.05, (0, 0, -0.01), axis="x", mat="dark", seg=12, bevel=0)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.0, 0.062, 0.055), (0.005, 0.066, -0.05), (0.03, 0.045, 0.088), (0.1, 0.04, 0.07), (0.115, 0.05, 0.02), (0.1, 0.034, -0.095), (0.05, 0.045, -0.105), (0.06, 0.068, 0.02))], mat="rust", bevel=0.01)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.11, 0.02, 0.05), (0.125, 0.022, 0.0), (0.116, 0.014, -0.07), (0.09, 0.02, 0.04), (0.09, 0.014, -0.06))], mat="rust_dark", bevel=0.004)
    for s in (-1, 1):
        head.cyl(0.05, 0.03, (0.058, s * 0.062, 0.03), (s * 8, 0, s * 14), axis="y", mat="iron", seg=14)
        bead(head, 0.042, (0.06, s * 0.074, 0.032), "glow_red", (1, 0.6, 1), seg=12, rows=6)
        # Jaws like bolt cutters.
        head.hull([(x, s * y, z) for x, y, z in ((0.05, 0.02, -0.09), (0.09, 0.03, -0.085), (0.06, 0.036, -0.1), (0.095, 0.004, -0.145), (0.075, 0.008, -0.14), (0.09, 0.024, -0.125))], mat="steel", bevel=0.003)
        head.pipe([(0.06, s * 0.035, -0.085), (0.075, s * 0.055, -0.12), (0.09, s * 0.045, -0.155)], 0.008, mat="iron", seg=5, smooth=2, r2=0.004)
        feeler = head.part("feeler_" + ("left" if s > 0 else "right"), (0.075, s * 0.024, 0.08))
        feeler.sways("y", 9, 1.3, 0.0 if s > 0 else 0.35)
        bead(feeler, 0.014, (0, 0, 0), "iron", seg=6, rows=4)
        feeler.pipe([(0, 0, 0), (0.045, s * 0.03, 0.12), (0.04, s * 0.075, 0.24), (-0.035, s * 0.11, 0.31)], 0.0075, mat="iron", seg=5, smooth=3, r2=0.003)
    m.joint("muzzle", (0.09, 0, -0.14), on=head)

    def spindly(name, s, x, lean, phase):
        # A thin leg that goes up and out before it comes down.
        hip = body.part("hip_" + name, (x, s * 0.07, -0.05), (0, -7, 0))
        bead(hip, 0.034, (0, 0, 0), "iron", seg=8)
        knee_at = Vector((lean * 0.45, s * 0.085, 0.02))
        hip.beam((0, 0, 0), knee_at, (0.034, 0.034), mat="rust", taper=(0.8, 0.8), bevel=0.004)
        knee = hip.part("knee_" + name, knee_at)
        bead(knee, 0.027, (0, 0, 0), "iron", seg=8)
        ground = -(0.35 - 0.05 + 0.02) + x * math.sin(math.radians(7)) + 0.03
        shin = Vector((lean, s * 0.03, ground))
        knee.beam((0, 0, 0), shin, (0.032, 0.034), mat="rust", taper=(0.6, 0.6), bevel=0.004)
        foot = knee.part("foot_" + name, shin)
        bead(foot, 0.02, (0, 0, 0.002), "iron", seg=7, rows=4)
        foot.hull([(-0.02, -0.018, 0), (-0.02, 0.018, 0), (-0.02, -0.02, -0.03), (-0.02, 0.02, -0.03), (0.06, -0.016, -0.03), (0.06, 0.016, -0.03), (0.02, -0.012, 0.004), (0.02, 0.012, 0.004)], mat="rust_dark", bevel=0.003)
        stride(hip, knee, foot, phase, by=18, lift=20, fold=-1 if lean > 0 else 1)
    for s in (-1, 1):
        side = "left" if s > 0 else "right"
        spindly("front_" + side, s, 0.16, 0.06, 0.0 if s > 0 else 0.5)
        spindly("middle_" + side, s, 0.05, -0.045, 0.5 if s > 0 else 0.0)
        # The back leg: a great thigh, a knee over its head, and a spring.
        hip = body.part("hip_back_" + side, (-0.03, s * 0.1, -0.01), (0, -7, 0))
        hip.cyl(0.048, 0.05, axis="y", mat="iron", seg=14)
        hip.cyl(0.02, 0.064, axis="y", mat="steel", seg=6, bevel=0)
        up = Vector((-0.17, s * 0.075, 0.345))
        sweep(hip, [(0.0, 0, -0.01, 0.034, 0.048), (-0.05, s * 0.022, 0.1, 0.036, 0.056), (-0.115, s * 0.05, 0.23, 0.027, 0.036), (*up, 0.022, 0.026)], "rust", seg=10, smooth=2, square=2.6)
        hip.beam((0.03, s * 0.034, 0.05), (-0.115, s * 0.078, 0.29), (0.02, 0.024), mat="rust_dark", bevel=0.004)
        studs(hip, [(-0.05, s * 0.05, 0.08), (-0.083, s * 0.061, 0.145), (-0.113, s * 0.07, 0.21)], 0.012, "y" if s > 0 else "-y", mat="steel")
        knee = hip.part("knee_back_" + side, up)
        knee.cyl(0.038, 0.06, axis="y", mat="iron", seg=12)
        knee.cyl(0.016, 0.072, axis="y", mat="steel", seg=6, bevel=0)
        shin = Vector((-0.2, s * 0.02, -(0.35 - 0.01 + 0.345) + 0.032 - 0.004))
        way = shin.normalized()
        knee.rod(way * 0.0, way * 0.2, 0.021, mat="rust", seg=8, bevel=0.003)
        knee.rod(way * 0.15, shin, 0.012, mat="chrome", seg=8)
        knee.cyl(0.036, 0.018, way * 0.15, axis=way, mat="iron", seg=12, bevel=0)
        knee.coil(way * 0.155, shin - way * 0.055, 0.029, 9, 0.0075, mat="steel", seg=5)
        knee.cyl(0.036, 0.02, shin - way * 0.05, axis=way, mat="iron", seg=12, bevel=0)
        foot = knee.part("foot_back_" + side, shin)
        bead(foot, 0.028, (0, 0, 0.004), "iron", seg=8)
        foot.hull([(-0.045, -0.024, 0.0), (-0.045, 0.024, 0.0), (-0.055, -0.026, -0.032), (-0.055, 0.026, -0.032), (0.07, -0.03, -0.032), (0.07, 0.03, -0.032), (0.03, -0.02, 0.006), (0.03, 0.02, 0.006)], mat="rust", bevel=0.005)
        for y in (-0.02, 0.02):
            foot.cyl(0.009, 0.03, (0.08, y, -0.023), axis=(1, 0, -0.2), mat="steel", r2=0.002, seg=5, bevel=0)
        reach(hip, knee, foot, 0.25 if s > 0 else 0.75, -5, 9, 3, 9)


@model("foe_husk_walker")
def husk_walker(m):
    # What's left of somebody's mech, still walking, with a garden on its roof and its empty guns for clubs.
    hips = m.part("hips", (0, 0, 0.44))
    hips.bobs(0.02)
    hips.cyl(0.085, 0.08, (0, 0, -0.01), mat="iron", seg=14)
    hips.box((0.15, 0.24, 0.07), (0, 0, -0.045), mat="gunmetal")
    husk = hips.part("husk", (0, 0, 0.03), (0, 3, 0))
    husk.sways("x", 1.6, 2.4)
    husk.box((0.26, 0.28, 0.07), (0, 0, 0.0), mat="rust_dark")
    husk.box((0.35, 0.37, 0.27), (0, 0, 0.15), mat="rust", bevel=0.032, taper=(0.97, 0.97))
    husk.box((0.34, 0.36, 0.12), (0, 0, 0.32), mat="rust", bevel=0.03, taper=(0.72, 0.74))
    # A square door in its chest, with the one eye in it.
    husk.box((0.04, 0.21, 0.23), (0.165, 0, 0.17), mat="rust_dark", bevel=0.01)
    husk.box((0.03, 0.15, 0.17), (0.183, 0, 0.175), mat="rust", bevel=0.008)
    husk.cyl(0.052, 0.03, (0.195, 0, 0.185), axis="x", mat="iron", seg=14)
    husk.ring(0.045, 0.01, (0.21, 0, 0.185), axis="x", mat="steel_dark", seg=14, sides=5)
    bead(husk, 0.04, (0.205, 0, 0.185), "glow_red", (0.5, 1, 1), seg=12)
    studs(husk, [(0.185, y, z) for y in (-0.09, 0.09) for z in (0.07, 0.27)], 0.012, "x")
    studs(husk, [(0.176, y, z) for y in (-0.145, 0.145) for z in (0.06, 0.15, 0.24)], 0.012, "x")
    husk.box((0.07, 0.2, 0.016), (0.2, 0, 0.29), (0, 16, 0), mat="rust")
    # Two teeth of a broken grille under it, and a hole that you can see its ribs through.
    grille(husk, (0.14, 0.035), 2, (0.17, 0, 0.04), frame="iron", slat="iron")
    husk.slab([(-0.09, 0.05), (-0.03, 0.03), (0.03, 0.045), (0.05, 0.1), (0.02, 0.12), (0.03, 0.155), (-0.05, 0.16), (-0.1, 0.12)], 0.02, (-0.03, -0.18, 0), plane="xz", mat="black", bevel=0)
    for x in (-0.09, -0.05, -0.01):
        husk.pipe([(x, -0.185, 0.045), (x + 0.004, -0.196, 0.1), (x, -0.187, 0.16)], 0.008, mat="iron", seg=5, smooth=2)
    # Its back, with slats, and a pipe that has snapped off.
    grille(husk, (0.2, 0.17), 5, (-0.18, 0, 0.17), (0, 0, 180), frame="iron", slat="steel_dark")
    studs(husk, [(-0.178, y, z) for y in (-0.14, 0.14) for z in (0.07, 0.26)], 0.012, "-x")
    husk.tube(0.028, 0.12, 0.007, (-0.1, -0.11, 0.4), (4, -9, 0), mat="iron", seg=10)
    husk.slab([(-0.05, -0.05), (0.05, -0.04), (0.06, 0.03), (-0.02, 0.055)], 0.012, (0.05, -0.05, 0.382), mat="iron", bevel=0.003)
    studs(husk, [(x, y, 0.387) for x, y in ((0.015, -0.085), (0.09, -0.075), (0.09, -0.035))], 0.009, mat="steel")
    # The garden.
    for x, y, z, r, flat in ((-0.06, 0.07, 0.375, 0.1, 0.36), (0.05, 0.09, 0.372, 0.075, 0.4), (-0.12, 0.0, 0.365, 0.066, 0.5), (0.0, 0.145, 0.33, 0.07, 0.6), (-0.1, 0.14, 0.33, 0.075, 0.6), (0.1, 0.13, 0.345, 0.05, 0.5)):
        bead(husk, r, (x, y, z), "moss", (1.15, 1.1, flat), seg=9)
    for x, y, long in ((0.06, 0.17, 0.09), (0.0, 0.187, 0.13), (-0.06, 0.186, 0.08), (-0.12, 0.17, 0.12)):
        sweep(husk, [(x, y, 0.33, 0.02, 0.014), (x + 0.004, y + 0.012, 0.33 - long * 0.5, 0.017, 0.01), (x, y + 0.006, 0.33 - long, 0.004, 0.003)], "moss", seg=6, smooth=2, ends=(0, 0.3))
    luck = random.Random(3)
    for i in range(9):
        a, out = luck.random() * 6.28, luck.random() * 0.03 + 0.015
        x, y = -0.05 + luck.random() * 0.09, 0.05 + luck.random() * 0.06
        husk.cyl(0.006, 0.09, (x + math.cos(a) * out * 0.5, y + math.sin(a) * out * 0.5, 0.435), axis=(math.cos(a) * out, math.sin(a) * out, 0.08), mat="leaf", r2=0.001, seg=4, bevel=0)
    bead(husk, 0.014, (0.0, 0.06, 0.475), "white", seg=6, rows=4)
    husk.cyl(0.004, 0.09, (-0.002, 0.06, 0.43), mat="leaf", seg=4, bevel=0)

    def arm(s):
        side = "left" if s > 0 else "right"
        a = husk.part("arm_" + side, (0, s * 0.2, 0.2))
        a.swings("y", 11, 0.5 if s > 0 else 0.0)
        out = "y" if s > 0 else "-y"
        a.cyl(0.07, 0.07, (0, 0, 0), axis="y", mat="iron", seg=14, bevel=0)
        a.lathe([(0, 0), (0.1, 0), (0.104, 0.03), (0.088, 0.065), (0.055, 0.085), (0, 0.09)], (0, s * 0.012, 0.01), axis=out, mat="rust", seg=16, bevel=0)
        a.ring(0.1, 0.011, (0, s * 0.018, 0.01), axis="y", mat="rust_dark", seg=16, sides=5)
        a.cyl(0.03, 0.03, (0, s * 0.105, 0.01), axis="y", mat="iron", seg=8)
        a.beam((0, s * 0.055, -0.03), (-0.035, s * 0.062, -0.17), (0.055, 0.06), mat="gunmetal")
        a.cyl(0.04, 0.075, (-0.035, s * 0.062, -0.18), axis="y", mat="iron", seg=12)
        if s > 0:
            # A long gun, bent over somebody's roof.
            a.box((0.2, 0.066, 0.075), (0.045, s * 0.064, -0.19), (0, 6, 0), mat="gunmetal")
            a.box((0.1, 0.078, 0.03), (0.02, s * 0.064, -0.15), (0, 6, 0), mat="steel_dark")
            a.cyl(0.034, 0.05, (0.155, s * 0.064, -0.202), (0, 6, 0), axis="x", mat="steel_dark", seg=12)
            a.pipe([(0.13, s * 0.064, -0.2), (0.27, s * 0.064, -0.213), (0.33, s * 0.066, -0.215), (0.41, s * 0.085, -0.185)], 0.022, mat="gunmetal", seg=9, smooth=3)
            a.tube(0.031, 0.05, 0.009, (0.42, s * 0.09, -0.179), axis=(1, 0.28, 0.4), mat="steel_dark", seg=10)
            for x in (0.2, 0.235):
                a.ring(0.025, 0.007, (x, s * 0.064, -0.208), axis="x", mat="iron", seg=10, sides=4)
        else:
            # A broken one, with a blade lashed to it.
            a.box((0.21, 0.07, 0.08), (0.055, s * 0.064, -0.19), (0, 8, 0), mat="gunmetal")
            a.tube(0.027, 0.09, 0.008, (0.19, s * 0.06, -0.197), (0, 8, 0), axis="x", mat="steel_dark", seg=10)
            a.slab([(0.02, -0.2), (0.33, -0.26), (0.37, -0.3), (0.33, -0.345), (0.24, -0.33), (0.23, -0.31), (0.19, -0.325), (0.17, -0.3), (0.05, -0.27)], 0.014, (0, s * 0.104, 0), plane="xz", mat="steel", bevel=0.005)
            for x in (0.04, 0.075, 0.14):
                a.box((0.02, 0.092, 0.094), (x, s * 0.074, -0.198 - x * 0.12), (0, 8, 0), mat="leather", bevel=0.004)
            m.joint("muzzle", (0.35, s * 0.104, -0.3), on=a)
        a.pipe([(0.0, s * 0.02, -0.05), (-0.075, s * 0.03, -0.1), (-0.09, s * 0.05, -0.18), (-0.03, s * 0.06, -0.21)], 0.01, seg=5, smooth=2)
    both(arm)

    def leg(s):
        side = "left" if s > 0 else "right"
        hip = hips.part("hip_" + side, (0, s * 0.125, -0.04))
        hip.cyl(0.05, 0.07, axis="y", mat="iron", seg=14)
        hip.cyl(0.022, 0.086, axis="y", mat="steel", seg=6, bevel=0)
        hip.beam((0, s * 0.005, 0), (0.06, s * 0.01, -0.165), (0.045, 0.055), mat="gunmetal")
        hip.hull([(x, s * y, z) for x, y, z in ((-0.05, 0.03, 0.03), (0.06, 0.03, 0.035), (0.105, 0.03, -0.11), (0.03, 0.03, -0.13), (-0.035, 0.055, 0.02), (0.05, 0.055, 0.022), (0.09, 0.055, -0.1), (0.04, 0.055, -0.115))], mat="rust", bevel=0.006)
        knee = hip.part("knee_" + side, (0.06, s * 0.01, -0.165))
        knee.cyl(0.035, 0.07, axis="y", mat="iron", seg=12)
        knee.beam((0, 0, 0), (-0.075, 0, -0.16), (0.04, 0.046), mat="gunmetal", taper=(0.8, 0.8))
        knee.rod((0.022, s * 0.018, -0.02), (-0.045, s * 0.018, -0.145), 0.01, mat="steel", seg=6)
        foot = knee.part("foot_" + side, (-0.075, 0, -0.165))
        foot.cyl(0.028, 0.062, axis="y", mat="iron", seg=10)
        foot.box((0.08, 0.075, 0.035), (0.012, 0, -0.03), mat="gunmetal", taper=(0.75, 0.8))
        for turn in (-24, 0, 24):
            c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            foot.beam((0.03 * c, 0.05 * d, -0.04), (0.13 * c, 0.15 * d, -0.055), (0.03, 0.034), mat="gunmetal", taper=(0.8, 0.8), bevel=0.004)
            foot.cyl(0.013, 0.04, (0.148 * c, 0.172 * d, -0.058), axis=(c, d * 1.1, -0.12), mat="steel", r2=0.003, seg=6, bevel=0)
        foot.beam((-0.02, 0, -0.04), (-0.08, 0, -0.054), (0.032, 0.03), mat="gunmetal", taper=(0.7, 0.7), bevel=0.004)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=24, lift=36)
    both(leg)


@model("foe_jammer")
def jammer(m):
    # A wireless set that got up and walked: a great dish, a rat's nest of wire, and four short legs.
    body = m.part("body", (0, 0, 0.29))
    body.bobs(0.012)
    body.lathe([(0, -0.075), (0.09, -0.075), (0.15, -0.03), (0.155, 0.05), (0.13, 0.085), (0, 0.085)], mat="rust", seg=18, bevel=0.006)
    body.ring(0.153, 0.013, (0, 0, 0.012), mat="iron", seg=20, sides=5)
    for p, a in ring_of(8, 0.14, 22, 0.082):
        studs(body, [p], 0.012)
    body.cyl(0.05, 0.05, (0.145, 0, 0.0), axis="x", mat="iron", seg=14)
    bead(body, 0.037, (0.168, 0, 0.0), "glow_red", (0.5, 1, 1), seg=12)
    body.box((0.05, 0.12, 0.014), (0.165, 0, 0.05), (0, 16, 0), mat="rust_dark")
    grille(body, (0.12, 0.06), 3, (-0.15, 0, 0.01), (0, 0, 180), frame="iron", slat="iron")

    def leg(x, y):
        name = ("front_" if x > 0 else "back_") + ("left" if y > 0 else "right")
        hip = body.part("hip_" + name, (x * 0.1, y * 0.105, -0.02))
        way = Vector((x * 0.095, y * 0.1, 0.03))
        hip.beam((0, 0, 0), way, (0.06, 0.06), mat="rust", bevel=0.007)
        hip.rod(-way * 0.1 + Vector((0, 0, -0.04)), way * 0.9 + Vector((0, 0, -0.035)), 0.012, mat="steel", seg=6)
        knee = hip.part("knee_" + name, way)
        knee.cyl(0.04, 0.075, axis="y", mat="iron", seg=12)
        knee.cyl(0.018, 0.088, axis="y", mat="steel", seg=6, bevel=0)
        drop = Vector((x * 0.022, y * 0.022, -0.235))
        knee.beam((0, 0, 0.012), drop, (0.056, 0.06), mat="rust", taper=(0.8, 0.8), bevel=0.007)
        knee.box((0.05, 0.05, 0.02), drop * 0.55, mat="iron")
        foot = knee.part("foot_" + name, drop)
        foot.cyl(0.028, 0.062, axis="y", mat="iron", seg=10, bevel=0)
        foot.box((0.12, 0.095, 0.05), (0.014, 0, -0.04), mat="rust", taper=(0.62, 0.7), shift=(-0.012, 0), bevel=0.007)
        foot.box((0.13, 0.102, 0.016), (0.014, 0, -0.057), mat="rust_dark", bevel=0.003)
        phase = 0.0 if x == y else 0.5
        # They reach out sideways, so they step like a spider's: round, and up.
        for part, way in ((hip, 1), (foot, -1)):
            part.swings("z", 27 * y * way, phase)
            part.swings("x", 17 * y * way, phase + 0.75, "lift")
    for x in (1, -1):
        for y in (1, -1):
            leg(x, y)
    # Everything above here goes slowly round and round, listening.
    top = body.part("top", (0, 0, 0.085))
    top.spins("z", 0.1)
    top.cyl(0.1, 0.03, (0, 0, 0.012), mat="steel_dark", seg=18)
    top.cyl(0.045, 0.2, (0.01, 0, 0.1), mat="iron", seg=12)
    top.box((0.13, 0.2, 0.2), (-0.1, 0, 0.13), mat="rust", bevel=0.012)
    top.box((0.1, 0.15, 0.03), (-0.1, 0, 0.24), mat="rust_dark")
    grille(top, (0.1, 0.07), 3, (-0.1, -0.1, 0.17), (0, 0, -90), frame="iron", slat="iron")
    for i, mat in enumerate(("glow_red", "glow_amber")):
        top.cyl(0.012, 0.012, (-0.13 + i * 0.045, -0.105, 0.085), axis="-y", mat=mat, seg=8, bevel=0)
    # The nest of wire, hung on a hook.
    luck = random.Random(11)
    for i in range(9):
        r = 0.062 + luck.random() * 0.045
        top.ring(r, 0.0085, (-0.185 - i * 0.004 + luck.random() * 0.012, (luck.random() - 0.5) * 0.11, 0.13 + (luck.random() - 0.5) * 0.12), ((luck.random() - 0.5) * 40, (luck.random() - 0.5) * 34, (luck.random() - 0.5) * 36), axis="x", mat="brass" if i % 3 else "copper", seg=16, sides=5)
    top.pipe([(-0.16, 0, 0.21), (-0.24, 0, 0.2), (-0.245, 0, 0.17), (-0.22, 0, 0.155)], 0.011, mat="iron", seg=5, smooth=2)
    top.pipe([(-0.19, 0.05, 0.06), (-0.14, 0.13, 0.05), (-0.03, 0.13, 0.12), (0.03, 0.06, 0.22), (0.06, 0.0, 0.28)], 0.01, mat="brass", seg=5, smooth=3)
    for s, tall, lean in ((1, 0.36, -0.05), (-1, 0.27, -0.09)):
        whip = top.part("aerial_" + ("left" if s > 0 else "right"), (-0.125, s * 0.065, 0.25))
        whip.sways("y", 6, 1.2 if s > 0 else 0.9)
        whip.cyl(0.014, 0.035, (0, 0, 0.012), mat="iron", seg=8, bevel=0)
        whip.rod((0, 0, 0), (lean, s * 0.015, tall), 0.006, mat="steel_dark", r2=0.0035, seg=6)
        bead(whip, 0.013, (lean, s * 0.015, tall), "brass", seg=6, rows=4)
    # The dish, mended with whatever there was.
    both(lambda s: top.beam((0.0, s * 0.045, 0.17), (0.045, s * 0.05, 0.32), (0.022, 0.05), mat="rust"))
    dish = top.part("dish", (0.05, 0, 0.32), (0, -14, 0))
    dish.sways("y", 5, 3.7)
    dish.cyl(0.024, 0.13, axis="y", mat="steel", seg=10)
    dish.cyl(0.07, 0.06, (0.012, 0, 0), axis="x", mat="iron", seg=14)
    bowl = [(0.0, 0.03), (0.09, 0.037), (0.16, 0.06), (0.215, 0.097), (0.25, 0.145)]
    dish.lathe(bowl + [(0.256, 0.15), (0.25, 0.158), (0.243, 0.152)], axis="x", mat="rust", seg=28)
    dish.lathe([(0.244, 0.153), (0.208, 0.108), (0.155, 0.072), (0.087, 0.05), (0.0, 0.043)], axis="x", mat="steel_dark", seg=28)
    dish.ring(0.25, 0.011, (0.15, 0, 0), axis="x", mat="rust_dark", seg=28, sides=5)
    for (y, z, _), a in ring_of(8, 1, 22.5):
        inner = [Vector((x + 0.014, y * r, z * r)) for r, x in ((0.045, 0.036), (0.155, 0.062), (0.24, 0.142))]
        dish.pipe(inner, 0.0065, mat="rust", seg=4, smooth=2)
        outer = [Vector((x - 0.004, y * r, z * r)) for r, x in ((0.06, 0.03), (0.16, 0.055), (0.245, 0.138))]
        dish.pipe(outer, 0.011, mat="rust_dark", seg=4, smooth=2)
    dish.slab([(-0.05, -0.04), (0.045, -0.05), (0.055, 0.035), (-0.035, 0.05)], 0.01, (0.089, -0.115, -0.105), (0, 27, -30), plane="yz", mat="iron", bevel=0.003)
    for a in (90, 210, 330):
        y, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        dish.rod((0.125, y * 0.215, z * 0.215), (0.27, y * 0.018, z * 0.018), 0.007, mat="steel", seg=5)
    dish.cyl(0.032, 0.05, (0.275, 0, 0), axis="x", mat="iron", r2=0.024, seg=12)
    bead(dish, 0.023, (0.302, 0, 0), "glow_red", seg=10)
    m.joint("muzzle", (0.32, 0, 0), on=dish)


def inset(line, by):
    """An outline drawn a bit further in."""
    n = len(line)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(line, line[1:] + line[:1]))
    way = 1 if area > 0 else -1
    out = []
    for i in range(n):
        (ax, ay), (bx, by_), (cx, cy) = line[i - 1], line[i], line[(i + 1) % n]
        p, q = Vector((bx - ax, by_ - ay)).normalized(), Vector((cx - bx, cy - by_)).normalized()
        inward = Vector((-p.y - q.y, p.x + q.x)) * way
        inward = inward.normalized() if inward.length > 1e-4 else Vector((-p.y, p.x)) * way
        half = max(0.45, inward.dot(Vector((-p.y, p.x)) * way))
        out.append((bx + inward.x * by / half, by_ + inward.y * by / half))
    return out


def daub(luck, wide, high, rough=0.02, strokes=5):
    """The outline of a patch of paint put on with a wide, bad brush: strokes from side to side that stop anywhere."""
    w, h = wide / 2, high / 2
    ends = []
    for side in (1, -1):
        for i in range(strokes):
            x = side * (w - luck.uniform(0.05, 1.0) * rough)
            z = -h + high * i / strokes
            ends.append([(x, z + (0.006 * h if i else luck.uniform(0.0, 0.3) * rough)), (x - side * luck.uniform(0, 0.3) * rough, z + high / strokes * 0.94)])
    right = [p for pair in ends[:strokes] for p in pair]
    left = [p for pair in ends[strokes:] for p in pair]
    return right + [(0, h - luck.uniform(0.1, 0.5) * rough)] + left[::-1] + [(0, -h + luck.uniform(0.1, 0.5) * rough)]


@model("foe_decoy")
def decoy(m):
    # The yellow mech, by somebody with four boxes, a lamp and a bad brush.
    luck = random.Random(8)
    front = m.part("front", (0, 0, 0))
    front.sways("y", 0.8, 3.1)

    def cut(part, line, at, turn=(0, 0, 0), thick=0.026, border=0.012):
        # Something cut out of cardboard and painted on its good side.
        part.slab(line, thick, at, turn, plane="yz", mat="cardboard", bevel=0.003)
        lift = Euler([math.radians(a) for a in turn]).to_matrix() @ Vector((thick / 2 + 0.001, 0, 0))
        part.slab(inset(line, border), 0.007, Vector(at) + lift, turn, plane="yz", mat="yellow", bevel=0)

    def carton(part, size, at, turn=(0, 0, 0), faces="+x-x+y-y+z", tape=True):
        # A box, painted on some of its sides, and none of them up to the edges.
        x, y, z = size
        base = Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4()

        def made(p):
            p.box(size, mat="cardboard", bevel=0.004)
            for i in range(0, len(faces), 2):
                side, axis = (1 if faces[i] == "+" else -1), faces[i + 1]
                if axis == "x":
                    p.slab(daub(luck, y * 0.97, z * 0.97), 0.006, (side * (x / 2 + 0.001), 0, 0), plane="yz", mat="yellow", bevel=0)
                elif axis == "y":
                    p.slab(daub(luck, x * 0.97, z * 0.97), 0.006, (0, side * (y / 2 + 0.001), 0), plane="xz", mat="yellow", bevel=0)
                else:
                    p.slab(daub(luck, x * 0.97, y * 0.97), 0.006, (0, 0, side * (z / 2 + 0.001)), plane="xy", mat="yellow", bevel=0)
            if tape:
                p.box((x * 0.36, y + 0.012, 0.004), (0, 0, z / 2 + 0.005), mat="cream", bevel=0)
                for s in (-1, 1):
                    p.box((x * 0.36, 0.004, z * 0.24), (0, s * (y / 2 + 0.006), z * 0.39), mat="cream", bevel=0)
        part._placed(made, base)

    def ink(part, size, at, turn=(0, 0, 0)):
        part.box(size, at, turn, mat="black", bevel=0)
    # The legs are flat, with a shoe box for each foot.
    leg = [(-0.055, 0.45), (0.05, 0.45), (0.066, 0.3), (0.05, 0.25), (0.036, 0.235), (0.05, 0.12), (0.06, 0.03), (-0.055, 0.03), (-0.05, 0.12), (-0.035, 0.235), (-0.055, 0.25), (-0.064, 0.3)]
    for s, x, turn in ((1, -0.035, 10), (-1, 0.055, -8)):
        cut(front, leg if s > 0 else [(-y, z) for y, z in leg], (x, s * 0.095, 0), (0, 0, turn))
        carton(front, (0.17, 0.115, 0.06), (x + 0.045, s * 0.1, 0.031), (0, 0, turn), "+x+y-y+z", tape=False)
        for i in (-1, 0, 1):
            ink(front, (0.006, 0.006, 0.04), (x + 0.134, s * 0.1 + i * 0.026 + turn * 0.0015, 0.031), (0, 0, turn))
        # The knee is a jam-jar lid.
        front.cyl(0.034, 0.018, (x + 0.02, s * 0.095, 0.272), (0, 0, turn), axis="x", mat="steel", seg=14, bevel=0.003)
        front.cyl(0.011, 0.024, (x + 0.021, s * 0.095, 0.272), (0, 0, turn), axis="x", mat="black", seg=6, bevel=0)
        for y, long in ((0.02, 0.045), (-0.018, 0.03)):
            sweep(front, [(x + 0.017, s * 0.095 + y, 0.21, 0.006, 0.004), (x + 0.017, s * 0.095 + y, 0.21 - long, 0.008, 0.005)], "yellow", seg=6, smooth=1, ends=(0.4, 0.4))
    # The body is a big box, a bit squashed, with its flaps up.
    carton(front, (0.15, 0.24, 0.07), (0.0, 0, 0.455), (0, 0, 0), "+x-x+y-y", tape=False)
    carton(front, (0.215, 0.31, 0.25), (0.005, 0, 0.6), (0, 2, 0), "+x-x+y-y", tape=False)
    front.box((0.19, 0.285, 0.008), (0.005, 0, 0.7265), mat="black", bevel=0)
    for size, at, turn in (((0.2, 0.1, 0.007), (0.005, 0.192, 0.75), (34, 0, 0)), ((0.2, 0.1, 0.007), (0.005, -0.188, 0.755), (-42, 0, 0)), ((0.09, 0.28, 0.007), (-0.14, 0.0, 0.748), (0, 38, 0)), ((0.07, 0.28, 0.007), (0.137, 0.0, 0.712), (0, 30, 0))):
        front.box(size, at, turn, mat="cardboard", bevel=0.002)
    for x, y, z, size, turn in ((0.02, 0.158, 0.63, (0.05, 0.005, 0.15), 14), (0.114, -0.118, 0.565, (0.005, 0.1, 0.032), 0), (-0.02, -0.158, 0.655, (0.12, 0.005, 0.034), -9), (-0.106, 0.03, 0.56, (0.005, 0.16, 0.036), 0)):
        front.box(size, (x, y, z), (0 if turn else 12, turn, 0), mat="cream", bevel=0)
    # What somebody remembered was on the front: a window, vents, stripes and a green squiggle.
    face = 0.119
    front.slab(daub(luck, 0.17, 0.062, 0.01, 3), 0.006, (face, 0.02, 0.665), (0, 2, 0), plane="yz", mat="cloth_blue", bevel=0)
    for y in (-0.068, 0.108):
        ink(front, (0.008, 0.008, 0.07), (face, y, 0.665), (3, 2, 0))
    for z in (0.632, 0.698):
        ink(front, (0.008, 0.184, 0.008), (face, 0.02, z), (-1.5, 2, 0))
    front.slab([(-0.055, -0.012), (-0.03, 0.018), (-0.008, -0.004), (0.018, 0.024), (0.056, 0.006), (0.05, -0.008), (0.02, 0.006), (-0.006, -0.022), (-0.03, 0.0), (-0.046, -0.022)], 0.007, (face, 0.02, 0.585), (0, 2, 0), plane="yz", mat="green", bevel=0)
    for i in range(6):
        ink(front, (0.007, 0.02, 0.05), (face - 0.003, -0.12 + i * 0.048, 0.512), (24 + luck.random() * 14, 2, 0))
    for s in (-1, 1):
        for x, z in ((-0.08, 0.7), (0.09, 0.7), (-0.08, 0.5), (0.09, 0.5)):
            front.cyl(0.0085, 0.006, (x, s * 0.16, z), axis="y", mat="black", seg=7, bevel=0)
        for i in range(3):
            ink(front, (0.1, 0.006, 0.01), (0.0, s * 0.16, 0.56 + i * 0.024), (0, luck.random() * 8 - 4, 0))
    # Its head, with the lamp in it.
    carton(front, (0.15, 0.18, 0.14), (0.02, 0.005, 0.81), (0, 0, -5), "+x-x+y-y+z")
    front.box((0.014, 0.135, 0.062), (0.096, 0.0, 0.818), (0, 0, -5), mat="black", bevel=0)
    front.box((0.014, 0.112, 0.04), (0.1, 0.0, 0.818), (0, 0, -5), mat="glow_amber", bevel=0)
    front.cyl(0.017, 0.012, (-0.058, 0.03, 0.82), (0, 0, -5), axis="x", mat="glow_amber", seg=9, bevel=0)
    ink(front, (0.012, 0.07, 0.012), (0.098, -0.034, 0.862), (14, 0, -5))
    ink(front, (0.012, 0.07, 0.012), (0.098, 0.04, 0.864), (-10, 0, -5))
    whip = front.part("aerial", (-0.02, 0.055, 0.88))
    whip.sways("x", 5, 1.4)
    whip.rod((0, 0, -0.01), (-0.012, 0.012, 0.11), 0.007, mat="wood", seg=6)
    whip.cyl(0.022, 0.012, (-0.012, 0.012, 0.115), mat="red", seg=10)
    # Shoulders, one arm of cardboard tubes for a gun, and one that hangs on string.
    for s in (-1, 1):
        carton(front, (0.13, 0.11, 0.12), (0.0, s * 0.212, 0.668), (0, s * 7, s * 6), "+x-x+y+z" if s > 0 else "+x-x-y+z", tape=s > 0)
    cut(front, [(-0.036, 0.66), (0.036, 0.66), (0.032, 0.47), (-0.032, 0.47)], (0.0, -0.225, 0))
    front.tube(0.05, 0.25, 0.007, (0.07, -0.228, 0.51), (0, 3, 0), axis="x", mat="cardboard", seg=16, bevel=0)
    front.cyl(0.0525, 0.09, (0.05, -0.228, 0.511), (0, 3, 0), axis="x", mat="yellow", seg=16, bevel=0)
    front.cyl(0.0525, 0.026, (0.165, -0.228, 0.505), (0, 3, 0), axis="x", mat="cream", seg=16, bevel=0)
    front.tube(0.033, 0.22, 0.006, (0.28, -0.228, 0.499), (0, 3, 0), axis="x", mat="cardboard", seg=14, bevel=0)
    front.cyl(0.0345, 0.018, (0.36, -0.228, 0.495), (0, 3, 0), axis="x", mat="black", seg=14, bevel=0)
    front.box((0.07, 0.112, 0.028), (-0.02, -0.228, 0.555), (0, 3, 6), mat="cream", bevel=0)
    arm = front.part("arm", (0.0, 0.225, 0.625))
    arm.sways("x", 7, 1.8)
    cut(arm, [(-0.035, 0.02), (0.035, 0.02), (0.045, -0.13), (0.032, -0.155), (0.045, -0.24), (0.07, -0.275), (0.06, -0.325), (0.034, -0.285), (0.004, -0.282), (-0.02, -0.325), (-0.042, -0.29), (-0.03, -0.24), (-0.04, -0.155), (-0.045, -0.13)], (0.01, 0.012, 0), (0, -10, 12))
    arm.cyl(0.02, 0.012, (0.042, 0.012, -0.142), (0, -10, 12), axis="x", mat="steel", seg=10, bevel=0)
    # What holds it all up: a stay, a batten, a peg and a stone.
    m.beam((-0.075, 0.1, 0.93), (-0.4, 0.03, 0.012), (0.034, 0.026), mat="wood")
    m.beam((-0.098, -0.09, 0.52), (-0.13, 0.13, 0.76), (0.03, 0.016), mat="wood")
    m.beam((-0.31, 0.05, 0.22), (-0.03, 0.105, 0.17), (0.026, 0.018), mat="wood_dark")
    m.beam((-0.3, 0.04, 0.24), (0.04, -0.1, 0.36), (0.024, 0.016), mat="wood_dark")
    for z in (0.7, 0.715, 0.73):
        m.pipe([(-0.17 + z * 0.04, 0.035, z - 0.01), (-0.12, 0.075, z + 0.012), (-0.112, 0.12, z), (-0.165 + z * 0.02, 0.105, z - 0.02)], 0.009, mat="rope", seg=5, smooth=2, closed=True)
    m.rod((-0.43, 0.07, 0.0), (-0.45, 0.075, 0.13), 0.016, mat="wood_dark", seg=7, bevel=0.003)
    m.pipe([(-0.36, 0.038, 0.1), (-0.4, 0.07, 0.1), (-0.445, 0.095, 0.085), (-0.46, 0.065, 0.085), (-0.41, 0.02, 0.095)], 0.008, mat="rope", seg=5, smooth=2, closed=True)
    m.hull([(-0.46, -0.05, 0.0), (-0.34, -0.07, 0.0), (-0.32, 0.01, 0.0), (-0.44, 0.02, 0.0), (-0.44, -0.04, 0.07), (-0.36, -0.05, 0.085), (-0.34, 0.0, 0.06), (-0.42, 0.012, 0.06), (-0.475, -0.015, 0.02)], mat="stone", bevel=0.01)


@model("foe_dummy")
def dummy(m):
    # Straw in a dead soldier's overalls, on a post, with a target where its heart was.
    luck = random.Random(21)

    def wisps(part, at, way, count, spread, long, r=0.008, mats=("fur", "rope", "leaf_autumn")):
        # Straw sticking out.
        at, way = Vector(at), Vector(way).normalized()
        for i in range(count):
            go = (way + Vector([luck.uniform(-spread, spread) for _ in range(3)])).normalized()
            far = long * luck.uniform(0.65, 1.15)
            part.cyl(r, far, at + go * far * 0.42 + Vector([luck.uniform(-0.012, 0.012) for _ in range(3)]), axis=go, mat=mats[i % len(mats)], r2=r * 0.25, seg=4, bevel=0)
    # The ground it's stuck in.
    m.lathe([(0, 0), (0.15, 0), (0.12, 0.022), (0.05, 0.045), (0, 0.045)], mat="earth", seg=11)
    for x, y, r in ((0.1, -0.06, 0.03), (-0.08, 0.09, 0.036), (0.06, 0.1, 0.022), (-0.1, -0.07, 0.024)):
        bead(m, r, (x, y, r * 0.76), "stone", (1.2, 1, 0.75), (0, 0, x * 900), seg=6, rows=4)
    for x, y in ((0.12, 0.04), (-0.12, 0.02), (0.02, -0.13)):
        wisps(m, (x, y, 0.018), (0, 0, 1), 5, 0.4, 0.08, 0.006, ("leaf", "leaf_light"))
    man = m.part("man", (0, 0, 0.02))
    man.sways("x", 2.2, 2.7)
    man.beam((0, 0, 0), (0.0, 0, 0.72), (0.05, 0.05), mat="wood", roll=12)
    man.beam((-0.01, -0.33, 0.585), (-0.01, 0.33, 0.6), (0.036, 0.036), mat="wood_dark")
    both(lambda s: studs(man, [(0.028, s * 0.012, 0.57 + s * 0.02)], 0.01, "x", mat="steel"))
    # The overalls, stuffed till they bulge.
    trunk = [(0, 0, 0.2, 0.118, 0.1), (0.004, 0, 0.27, 0.138, 0.118), (0.008, 0, 0.36, 0.126, 0.106), (0.004, 0, 0.48, 0.142, 0.112), (0, 0, 0.57, 0.12, 0.09), (0, 0, 0.625, 0.062, 0.056)]
    # A sweep that goes straight up has its width along y, and its height along -x.
    sweep(man, trunk, "olive", seg=16, smooth=2, square=2.3, ends=(0, 0.4))
    man.cyl(0.095, 0.02, (0, 0, 0.197), mat="black", seg=12, bevel=0)
    for i in range(13):
        a = math.tau * i / 13 + luck.uniform(-0.1, 0.1)
        long, wide = luck.uniform(0.06, 0.14), luck.uniform(0.026, 0.036)
        c, s = math.cos(a), math.sin(a)
        at = Vector((c * 0.1, s * 0.12, 0.225))
        side = Vector((-s * 0.1, c * 0.12, 0)).normalized()
        end = at + Vector((c * 0.014, s * 0.014, -long)) + side * luck.uniform(-0.012, 0.012)
        out = Vector((c, s, 0)) * 0.005
        points = [at - side * wide, at + side * wide, end + side * wide * 0.25, end - side * wide * 0.25]
        _closed(man, [p + out for p in points] + [p - out for p in points], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "olive")
    wisps(man, (0, 0, 0.21), (0, 0, -1), 18, 0.75, 0.17, 0.01)
    # A rope for a belt, a row of buttons and some patches.
    man.pipe([(0.008 + math.cos(math.tau * i / 14) * 0.118, math.sin(math.tau * i / 14) * 0.139, 0.332 + 0.004 * (-1) ** i) for i in range(14)], 0.012, mat="rope", seg=6, smooth=1, closed=True)
    for y in (-0.05, -0.036):
        man.pipe([(0.122, -0.043, 0.332), (0.136, y, 0.3), (0.13, y * 1.15, 0.24)], 0.009, mat="rope", seg=5, smooth=2, r2=0.006)
    man.slab([(-0.035, -0.03), (0.03, -0.034), (0.036, 0.03), (-0.028, 0.034)], 0.012, (0.119, 0.062, 0.272), (0, 0, 18), plane="yz", mat="cloth_blue", bevel=0.002)
    man.slab([(-0.03, -0.035), (0.034, -0.03), (0.028, 0.03), (-0.034, 0.036)], 0.012, (-0.02, -0.137, 0.45), (3, 0, 4), plane="xz", mat="canvas", bevel=0.002)
    man.slab([(-0.04, -0.03), (0.04, -0.036), (0.034, 0.034), (-0.036, 0.03)], 0.012, (-0.112, 0.03, 0.46), plane="yz", mat="cloth_blue", bevel=0.002)
    # The target, painted right on the cloth, a bit off the middle.
    lines = _rows(trunk, 2)

    def cloth(y, z):
        # How far forward the front of the overalls is.
        for low, high in zip(lines, lines[1:]):
            if low[0].z <= z <= high[0].z:
                t = (z - low[0].z) / (high[0].z - low[0].z)
                mid, w, h = (a + (b - a) * t for a, b in ((low[0].x, high[0].x), (low[4], high[4]), (low[5], high[5])))
                return mid + h * max(0.0, 1 - abs(y / w) ** 2.3) ** (1 / 2.3)
        return 0
    for i, (r, mat) in enumerate(((0.1, "white"), (0.078, "red"), (0.054, "white"), (0.029, "red"))):
        n = 18 - i * 2
        spots = [(0.0, 0.0)] + [(math.cos(math.tau * k / n) * r * f * (1 + 0.035 * math.sin(k * 2.3 + i)), math.sin(math.tau * k / n) * r * f) for f in (0.55, 1) for k in range(n)]
        points = [(cloth(y, z + 0.455) + lift, y, z + 0.455) for lift in (0.004 + i * 0.0025, -0.012) for y, z in spots]
        faces, back = [], len(spots)
        for k in range(n):
            q = (k + 1) % n
            for f in (0, back):
                faces += [(f, f + 1 + k, f + 1 + q), (f + 1 + k, f + 1 + n + k, f + 1 + n + q, f + 1 + q)]
            faces.append((1 + n + k, 1 + n + q, back + 1 + n + q, back + 1 + n + k))
        _closed(man, points, faces, mat)
    for y, z in ((0.05, 0.5), (-0.03, 0.42), (0.04, 0.395), (-0.082, 0.385), (0.075, 0.43)):
        man.cyl(0.011, 0.02, (cloth(y, z) + 0.004, y, z), (0, 0, y * 500), axis="x", mat="black", seg=8, bevel=0)
    # Somebody got quite close.
    bolt = man.part("bolt", (0.12, -0.012, 0.48), (0, -14, -20))
    bolt.rod((-0.03, 0, 0), (0.17, 0, 0), 0.0075, mat="wood", seg=6)
    for a in (0, 120, 240):
        bolt.slab([(0.1, 0.0), (0.165, 0.0), (0.18, 0.03), (0.125, 0.026)], 0.005, (0, 0, 0), (a, 0, 0), plane="xz", mat="red", bevel=0)

    def arm(s):
        # Sleeves, tied at the wrist, with straw for hands.
        sweep(man, [(0, s * 0.07, 0.565, 0.064, 0.066), (0, s * 0.15, 0.59, 0.056, 0.058), (0, s * 0.225, 0.59, 0.054, 0.056)], "olive", seg=12, smooth=2, ends=(0.4, 0.4))
        man.ring(0.045, 0.011, (0, s * 0.243, 0.592), axis="y", mat="rope", seg=12, sides=5)
        hand = man.part("hand_" + ("left" if s > 0 else "right"), (0, s * 0.245, 0.592))
        hand.sways("x", 7, 1.5, 0.0 if s > 0 else 0.4)
        bead(hand, 0.04, (0, s * 0.03, 0), "rope", (0.95, 1.1, 0.95), seg=8)
        wisps(hand, (0, s * 0.015, 0), (0, s, -0.08), 30, 0.5, 0.135, 0.0115)
        wisps(hand, (0, s * 0.02, 0), (0, -s, 0), 8, 0.9, 0.07, 0.009)
    both(arm)
    man.slab([(-0.03, -0.028), (0.03, -0.032), (0.034, 0.028), (-0.026, 0.03)], 0.012, (0.053, -0.165, 0.592), (0, 0, -4), plane="yz", mat="canvas", bevel=0.002)
    # Its head: a flour sack, two odd eyes and a mouth that somebody sewed up.
    head = man.part("head", (0, 0, 0.625), (4, 4, 0))
    head.sways("x", 5, 2.7, 0.2)
    sweep(head, [(0, 0, 0.0, 0.05, 0.046), (0, 0, 0.045, 0.092, 0.084), (0.004, 0, 0.11, 0.104, 0.097), (0, 0, 0.17, 0.082, 0.076), (0, 0, 0.205, 0.04, 0.036)], "rope", seg=16, smooth=2, ends=(0, 0.5))
    head.ring(0.052, 0.013, (0, 0, 0.012), mat="wood_dark", seg=14, sides=5)
    wisps(head, (0, 0, 0.012), (0, 0, -0.6), 22, 1.4, 0.125, 0.009)
    wisps(head, (-0.005, 0, 0.185), (-0.15, 0, 1), 28, 0.7, 0.145, 0.0115)
    head.cyl(0.03, 0.014, (0.092, -0.04, 0.125), (0, -6, -20), axis="x", mat="cloth_blue", seg=14, bevel=0.003)
    for y, z in ((-0.047, 0.125), (-0.033, 0.125)):
        head.cyl(0.005, 0.008, (0.0995, y - 0.002, z), (0, 0, -20), axis="x", mat="black", seg=6, bevel=0)
    for roll in (45, -45):
        head.box((0.01, 0.058, 0.011), (0.094, 0.04, 0.125), (roll, -4, 20), mat="black", bevel=0)
    mouth = [(0.0965 - abs(y) * 0.3, y, 0.058 + abs(y) * 0.18) for y in (-0.055, -0.03, 0, 0.03, 0.055)]
    head.pipe(mouth, 0.0065, mat="black", seg=5, smooth=2)
    for x, y, z in mouth:
        head.box((0.014, 0.0085, 0.032), (x + 0.002, y, z), (8, 0, y * 260), mat="black", bevel=0)
    head.slab([(-0.022, -0.02), (0.024, -0.024), (0.02, 0.022), (-0.024, 0.018)], 0.01, (0.055, 0.084, 0.062), (0, 0, 56), plane="yz", mat="canvas", bevel=0.002)
