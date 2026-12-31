"""What stands on the map in three countries: the empty city, the poisoned bog and the moor."""
import math
from random import Random

from kit import both, model
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from shapes_props import (UP, Clump, bead, blade, boulder, curve, dot, facet, frond, grow, ivy, leaf, leaves, limbs, overgrow, placed, roots, skin, spread, stone,
                          strand, tuft, wood)

IVY = ("leaf", "leaf_light")


# ---- Helpers ----

def moulded(p, seg, rows, spot, mat, base=None):
    """A closed, soft shape. `spot(a, t)` is a point of it: `a` is how far round, in radians, and `t` goes from its foot, 0, to its top, 1."""
    verts = [spot(0, 0)] + [spot(math.tau * k / seg, j / rows) for j in range(1, rows) for k in range(seg)] + [spot(0, 1)]
    faces = [(0, 1 + (k + 1) % seg, 1 + k) for k in range(seg)]
    for j in range(rows - 2):
        a = 1 + j * seg
        faces += [(a + k, a + (k + 1) % seg, a + seg + (k + 1) % seg, a + seg + k) for k in range(seg)]
    a = 1 + (rows - 2) * seg
    faces += [(a + k, a + (k + 1) % seg, len(verts) - 1) for k in range(seg)]
    first = len(p.faces)
    p._solid(verts, faces, (0, 0, 0), (0, 0, 0), mat, 0, base)
    return first


def puddle(p, at, r, mat, luck, high=0.014, seg=20, wavy=0.3):
    """Something wet that has run out over the ground. `r` is how far it goes along x and y."""
    off = Vector((luck.random() * 9, luck.random() * 9, 0))

    def spot(a, t):
        way = Vector((math.cos(a), math.sin(a), 0))
        far = (0, 1, 0.88, 0)[round(t * 3)] * (0.95 + wavy * (noise.noise(way * 1.1 + off) + 0.7 * noise.noise(way * 2.6 + off)))
        return at[0] + way.x * r[0] * far, at[1] + way.y * r[1] * far, (-0.02, 0.0, high, high)[round(t * 3)]
    moulded(p, seg, 3, spot, mat)


def drip(p, at, long, wide, mat, seg=6):
    """A run of something thick, that hangs from `at` and has a drop at its foot."""
    rows = ((0, 0), (0.55, 0.0), (0.62, 0.3), (0.7, 0.62), (1.0, 0.84), (0.8, 0.95), (0, 1.0))

    def spot(a, t):
        far, down = rows[len(rows) - 1 - round(t * (len(rows) - 1))]
        return at[0] + math.cos(a) * wide * far, at[1] + math.sin(a) * wide * far, at[2] - long * down
    moulded(p, seg, len(rows) - 1, spot, mat)


def flow(p, rows, mat, cols=9, rough=0.016):
    """A tongue of something thick that creeps along x. Each of `rows` is (x, how high it is, half its width, its middle)."""
    off = Vector((p.whole.luck.random() * 20, 0, 0))
    n = len(rows)
    top, low = [], []
    for i, (x, high, half, middle) in enumerate(rows):
        for j in range(cols):
            t = -1 + 2 * j / (cols - 1)
            y = middle + t * half * (1 + 0.35 * noise.noise(Vector((x * 9, t * 0.5, 3)) + off))
            flat = 1 - t ** 4
            z = high * flat - 0.006 * (1 - flat) + rough * flat * noise.noise(Vector((x * 13, y * 13, 0)) + off) * 1.6
            ahead = x + (0.05 * noise.noise(Vector((y * 9, 7, 0)) + off) if i > n - 3 else 0)
            top.append((ahead, y, z))
            low.append((ahead, y, -0.03))
    at = lambda i, j: i * cols + j
    faces = []
    for i in range(n - 1):
        for j in range(cols - 1):
            loop = (at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1))
            faces += [loop, tuple(q + n * cols for q in reversed(loop))]
    edge = [at(i, 0) for i in range(n)] + [at(n - 1, j) for j in range(1, cols)] + [at(i, cols - 1) for i in range(n - 2, -1, -1)] + [at(0, j) for j in range(cols - 2, 0, -1)]
    faces += [(v, u, u + n * cols, v + n * cols) for u, v in zip(edge, edge[1:] + edge[:1])]
    p._solid(top + low, faces, (0, 0, 0), (0, 0, 0), mat, 0)


def blob(p, at, way, r, high, mat, sides=8, long=1.0):
    """A low round lump on something, of 24 triangles. `way` is out of it."""
    way = Vector(way).normalized()
    side = way.cross(UP)
    side = side.normalized() if side.length > 0.05 else way.orthogonal().normalized()
    up = side.cross(way)
    ring = [(side * math.cos(math.tau * i / sides) + up * math.sin(math.tau * i / sides) * long) for i in range(sides)]
    points = [Vector(at) + q * r - way * high * 0.3 for q in ring] + [Vector(at) + q * r * 0.72 + way * high * 0.65 for q in ring] + [Vector(at) + way * high]
    faces = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)] + [(sides + i, sides + (i + 1) % sides, 2 * sides) for i in range(sides)]
    if (points[1] - points[0]).cross(points[sides] - points[0]).dot(ring[0]) < 0:
        faces = [f[::-1] for f in faces]
    ways = [(q + way * 0.4).normalized() for q in ring] + [(q * 0.35 + way).normalized() for q in ring] + [way]
    skin(p, points, faces, [[ways[i] for i in f] for f in faces], [mat] * len(faces), [p.whole.luck.random()] * len(faces))


def blotch(p, at, n, r, mat, luck, sides=7, off=0.003):
    """A flat patch of rust or lichen on a face that looks along `n`."""
    n = Vector(n).normalized()
    side = n.orthogonal().normalized()
    other = n.cross(side)
    ring = [(side * math.cos(math.tau * i / sides) + other * math.sin(math.tau * i / sides)) * r * luck.uniform(0.6, 1.15) for i in range(sides)]
    points = [Vector(at) + n * off] + [Vector(at) + q + n * off for q in ring]
    tone = luck.random()
    skin(p, points, [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)], [[n] * 3] * sides, [mat] * sides, [tone] * sides)


def patches(p, first, count, r, mats, luck, steep=-0.3, last=None, on=None):
    """Puts blotches on the faces added since `first`, wherever there's room. `on` is the only colour they grow on."""
    room = []
    for i in range(first, last or len(p.faces)):
        spots = [p.verts[v] for v in p.faces[i]]
        n = sum(p.normals[i], Vector()).normalized()
        if p.wear[i] or n.z < steep or on and p.mats[i] != on:
            continue
        flat = sum(((spots[k] - spots[0]).cross(spots[k + 1] - spots[0]) for k in range(1, len(spots) - 1)), Vector())
        if flat.length > 0.002:
            room.append((flat.length, spots, flat.normalized()))
    for _ in range(count):
        area, spots, n = luck.choices(room, [q[0] for q in room])[0]
        middle = sum(spots, Vector()) / len(spots)
        corner = luck.choice(spots)
        along = luck.uniform(0, 0.5)
        mat, big = luck.choice(mats), luck.uniform(*r)
        for i in range(luck.choice((1, 2, 3))):      # They spread from each other.
            blotch(p, middle.lerp(corner, along + i * 0.14), n, big * (1 - 0.28 * i), mat, luck, off=0.003 + 0.0006 * i)


def climb(p, line, r, low, high, turns, count, luck, size=(0.045, 0.07), mats=IVY, start=0.0, stem="bark"):
    """Ivy that winds up a post. `line(z)` is the middle of the post at a height, and `r(z)` how thick it is there."""
    def spot(t, jump=0.0, off=0.0):
        a, z = start + turns * math.tau * t + jump, low + (high - low) * t
        out = Vector((math.cos(a), math.sin(a), 0))
        return Vector(line(z)) + out * (r(z) + off), out
    n = max(4, int(turns * 7))
    p.pipe([spot(i / n, off=0.003)[0] for i in range(n + 1)], 0.009, stem, 5, 1, r2=0.004)
    for i in range(count):
        t = ((i + luck.random()) / count) ** 1.25
        at, out = spot(t, luck.uniform(-0.9, 0.9), 0.008)
        at.z += luck.uniform(-0.035, 0.035)
        side = out.cross(UP)
        way = -UP * luck.uniform(0.2, 1.0) + side * luck.uniform(-1, 1) + out * luck.uniform(0.25, 0.8)
        big = luck.uniform(*size) * (1.1 - 0.35 * t)
        leaf(p, at, way, out, big, big * 0.8, mats[1] if luck.random() < 0.4 else mats[0], luck.random(), (out + UP * 0.6).normalized())


def brick(p, size, at, turn, mat):
    """A brick whose long edges are chipped, in 28 triangles. It runs along x, and its faces look along y."""
    x, y, z = (q / 2 for q in size)
    c = 0.008
    verts = [(sx * (x - d), yy, sz * (z - d)) for yy, d in ((-y, c), (-y + c, 0), (y - c, 0), (y, c)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = [(0, 1, 2, 3), (15, 14, 13, 12)] + [(4 * j + k, 4 * j + 4 + k, 4 * j + 4 + (k + 1) % 4, 4 * j + (k + 1) % 4) for j in range(3) for k in range(4)]
    first = len(p.faces)
    p._solid(verts, faces, at, turn, mat, 0)
    for i in list(range(first + 2, first + 6)) + list(range(first + 10, first + 14)):
        p.wear[i] = 1


def courses(p, base, start, end, top, luck, holes=(), odd=0, thick=0.13, long=0.155, high=0.076, foot=-0.02):
    """A brick wall along x, from `start` to `end`, as high as `top(x)`. `holes` are (first x, last x, bottom, top), for windows."""
    def make(q):
        for k in range(24):
            z = foot + (k + 0.5) * high
            far = start - (long / 2 if k % 2 != odd else 0)
            runs = []
            while far < end - 0.001:
                a, b = max(far, start), min(far + long, end)
                far += long
                for x0, x1, z0, z1 in holes:
                    if z0 < z < z1:
                        if a >= x0 and b <= x1:
                            b = a
                        elif a < x0 < b:
                            b = x0
                        elif a < x1 < b:
                            a = x1
                if b - a < 0.025 or z + high * 0.3 > top((a + b) / 2):
                    continue
                brick(q, (b - a - 0.007, thick * luck.uniform(0.97, 1.05), high - 0.008), ((a + b) / 2, luck.uniform(-0.003, 0.003), z), (0, 0, luck.uniform(-1.2, 1.2)), luck.choice(("brick",) * 7 + ("works_red", "rust_dark")))
                if runs and abs(runs[-1][1] - a) < 0.01:
                    runs[-1][1] = b
                else:
                    runs.append([a, b])
            for a, b in runs:
                q.box((b - a - 0.012, thick - 0.018, high + 0.004), ((a + b) / 2, 0, z - 0.004), mat="concrete", bevel=0)
    p._placed(make, base)


def toadstool(p, base, high, r, dome, cap, stem, under, luck, seg=18, rows=5, gills=0.0, thick=None, bell=1.0, curl=0.12, bend=(0, 0), spots=0, spot_mat="fungus_pale", spot_r=(0.1, 0.17), foot=1.35, frill=False, dents=0.12):
    """One toadstool. `high` is up to the rim of its cap, `r` how wide the cap is and `dome` how high it rises from there. A `bell`
    over 1 is more pointed. `gills` is how deep the folds under it are, and `bend` moves its head sideways."""
    thick = thick or r * 0.26
    off = Vector((luck.random() * 20, 0, 0))

    def make(q):
        # The stem is thickest at its foot.
        wood(q, [(0, 0, -0.03, thick * foot), (bend[0] * 0.05, bend[1] * 0.05, high * 0.12, thick * foot * 0.95), (bend[0] * 0.35, bend[1] * 0.35, high * 0.5, thick), (bend[0] * 0.8, bend[1] * 0.8, high * 0.85, thick * 0.9), (bend[0], bend[1], high + dome * 0.3, thick * 0.85)],
             max(7, seg // 2), 2 if high > 0.2 else 1, stem, knots=0.12)
        lean = Matrix.Translation((bend[0], bend[1], high)) @ Matrix.Rotation(math.hypot(*bend) / max(high, 0.01) * 0.9, 4, Vector((-bend[1], bend[0], 0)) if any(bend) else UP)

        def spot(a, t):
            j = round(t * (rows + 4))
            wave = 1 + 0.09 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, 0)) + off)
            fold = gills * (1 if round(a / math.tau * seg) % 2 else -1)
            if j == 0:
                return 0, 0, dome * 0.16
            if j < 4:
                far, z = ((0.24, dome * 0.16 + fold * 0.3), (0.84, -dome * curl * 0.2 + fold), (0.95, -dome * curl))[j - 1]
            else:
                b = (j - 4) / rows * math.pi / 2
                far, z = math.cos(b) ** bell, math.sin(b) * dome
            return math.cos(a) * far * r * wave, math.sin(a) * far * r * wave, z + dome * dents * noise.noise(Vector((math.cos(a) * far * 2, math.sin(a) * far * 2, z)) + off) * (1 if j > 3 else 0.3)
        first = moulded(q, seg, rows + 4, spot, cap, lean)
        for i in range(first, first + 3 * seg):
            q.mats[i] = under
        for w in spread(spots * 2, luck, 0.7):
            if w.z < 0.12:
                continue
            b = math.asin(min(w.z, 1))
            far = math.cos(b) ** bell * r * 0.985
            at = Vector((w.x / math.cos(b) * far if b < 1.55 else 0, w.y / math.cos(b) * far if b < 1.55 else 0, math.sin(b) * dome * 0.99))
            way = Vector((w.x / r, w.y / r, w.z / dome)).normalized()
            big = luck.uniform(*spot_r) * r
            blob(q, lean @ at, lean.to_3x3() @ way, big, big * 0.32, spot_mat, 8 if r > 0.15 else 5)
        if frill:      # The skirt that's left from when it was closed.
            mid = Vector((bend[0] * 0.72, bend[1] * 0.72, high * 0.76))
            n = 18
            points = []
            for far, z in ((0.92, 0.05), (1.35, 0.0), (1.75, -0.085)):
                points += [mid + Vector((math.cos(math.tau * i / n) * thick * far, math.sin(math.tau * i / n) * thick * far, z * high + (0.022 * high * (i % 2) if far > 1.5 else 0))) for i in range(n)]
            faces = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(2) for i in range(n)]
            ways = [(points[i] - mid).normalized() * 0.8 + UP * 0.6 for i in range(3 * n)]
            skin(q, points, faces, [[ways[i] for i in f] for f in faces], ["fungus"] * len(faces), [0.7] * len(faces))
    p._placed(make, base)


def menhir(p, size, luck, base, mat="moor_stone", top=0.7, sides=8, rings=4, bevel=0.012, widths=None):
    """A rough stone, set up on its end by somebody long ago. `size` is its width along x, its depth along y and its height, and
    `top` how wide it still is up there. `widths` says how wide it is at each ring instead."""
    points = []
    rings = len(widths or range(rings))
    for j in range(rings):
        t = j / (rings - 1)
        wide = widths[j] if widths else (1 + (top - 1) * t ** 1.4) * (0.86 if j == 0 else 1)
        for k in range(sides):
            a = math.tau * (k + 0.5 + luck.uniform(-0.2, 0.2)) / sides
            c, s = math.cos(a), math.sin(a)
            square = max(abs(c), abs(s)) ** 0.75
            jolt = luck.uniform(0.9, 1.05)
            points.append((c / square * size[0] / 2 * wide * jolt, s / square * size[1] / 2 * wide * jolt, size[2] * (t + luck.uniform(-0.05, 0.03) * (0 < t) - (0.09 * max(0, c) if j == rings - 1 else 0))))
    first = len(p.faces)
    p._placed(lambda q: q.hull(points, mat=mat, bevel=bevel), base)
    facet(p, first, 0.7)
    return first


def blown(p, clumps, count, wind, luck, long=(0.09, 0.15), wide=0.24, mats=("leaf_dark", "leaf_moor"), light=0.45):
    """A crown whose leaves all stream one way."""
    wind = Vector(wind).normalized()
    leaves(p, clumps, 0, seed=5, mats=mats, core=0.86)
    crown = [Clump(c[:3], c[3:], i + 5) for i, c in enumerate(clumps)]
    area = [c.r.x * c.r.y + c.r.x * c.r.z + c.r.y * c.r.z for c in crown]
    for c, each in zip(crown, area):
        for w in spread(round(count * each / sum(area)), luck, 0.9):
            at = c.spot(w, 0.94)
            if any(o is not c and o.holds(at) for o in crown):
                continue
            n = c.normal(w)
            way = wind - n * wind.dot(n) * 0.45 + n * luck.uniform(0.15, 0.5) + Vector((luck.gauss(0, 0.22), luck.gauss(0, 0.22), luck.gauss(0, 0.22)))
            big = luck.uniform(*long)
            leaf(p, at - way.normalized() * big * 0.35, way, n, big, big * wide * luck.uniform(0.85, 1.2), mats[1] if luck.random() < light + 0.5 * n.z else mats[0], luck.random(), n)


def sprig(p, at, way, long, wide, low, high, luck):
    """A stiff little twig with a spike of flowers on it."""
    at, way = Vector(at), Vector(way).normalized()
    out = Vector((way.x, way.y, 0.4)).normalized()
    turn = way.orthogonal().normalized()
    a = luck.random() * math.tau
    side = turn * math.cos(a) + way.cross(turn) * math.sin(a)
    n = (UP + out * 0.6).normalized()
    leaf(p, at, way, side, long * 0.65, wide * 0.9, low, luck.random(), n, fold=0.2, droop=0)
    leaf(p, at + way * long * 0.36, way, side, long * 0.64, wide, high, luck.random(), n, fold=0.45, droop=0)
    leaf(p, at + way * long * 0.36, way, way.cross(side), long * 0.6, wide, high, luck.random(), n, fold=0.45, droop=0)


# ---- The city: trees ----

@model("prop_tree_lamp_post")
def lamp_post(m):
    # An old iron street lamp that nobody ever came to switch off.
    luck = Random(101)

    def post(q):
        q.lathe([(0, -0.03), (0.1, -0.03), (0.1, 0.045), (0.082, 0.065), (0.07, 0.17), (0.078, 0.19), (0.078, 0.21), (0.05, 0.25), (0.042, 0.4), (0.052, 0.415), (0.052, 0.44), (0.034, 0.46), (0.027, 1.06), (0.042, 1.075), (0.042, 1.1), (0.026, 1.115), (0.03, 1.17), (0.075, 1.2), (0.075, 1.215), (0, 1.215)], mat="iron", seg=12)
        for i in range(8):      # Flutes on the foot.
            a = math.tau * (i + 0.5) / 8
            q.beam((math.cos(a) * 0.079, math.sin(a) * 0.079, 0.066), (math.cos(a) * 0.069, math.sin(a) * 0.069, 0.168), (0.016, 0.014), "rust_dark", 0)
        q.ring(0.053, 0.009, (0, 0, 0.427), mat="rust_dark", seg=12, sides=5)
        # The bar for the ladder. One end has been hung on too often.
        q.rod((0, 0.0, 1.02), (0, 0.15, 1.035), 0.013, "iron", seg=6)
        q.rod((0, 0.0, 1.02), (0, -0.14, 0.985), 0.013, "iron", seg=6)
        q.ball(0.02, (0, 0.155, 1.036), mat="iron", seg=8)
        q.ball(0.02, (0, -0.145, 0.983), mat="iron", seg=8)
        # The lantern: four posts that lean out, a roof and a bulb.
        low, high, a, b = 1.215, 1.42, 0.062, 0.098
        corners = ((1, 1), (-1, 1), (-1, -1), (1, -1))
        for i, (x, y) in enumerate(corners):
            q.beam((x * a, y * a, low), (x * b, y * b, high), (0.017, 0.017), "iron", 0)
            x1, y1 = corners[(i + 1) % 4]
            q.beam((x * b, y * b, high), (x1 * b, y1 * b, high), (0.022, 0.026), "iron", 0)
            q.beam((x * a, y * a, low + 0.006), (x1 * a, y1 * a, low + 0.006), (0.02, 0.02), "iron", 0)
            mid = ((x + x1) * (a + b) / 4, (y + y1) * (a + b) / 4)
            q.beam((mid[0] * 0.79, mid[1] * 0.79, low), (mid[0] * 1.22, mid[1] * 1.22, high), (0.009, 0.009), "iron", 0)
            if i != 3:      # One side's glass is out.
                pane = [(x * a, y * a, low), (x1 * a, y1 * a, low), (x1 * b, y1 * b, high), (x * b, y * b, high)] if i != 1 else [(x * a, y * a, low), (x1 * a, y1 * a, low), (x1 * 0.075, y1 * 0.075, low + 0.07), (x * 0.09, y * 0.09, low + 0.16)]
                n = Vector((x + x1, y + y1, -0.3)).normalized()
                skin(q, [Vector(v) * 1 for v in pane], [(0, 1, 2, 3)], [[n] * 4], ["glass_clear"], [0.5])
        q.cyl(0.02, 0.05, (0, 0, 1.24), mat="brass", seg=8, bevel=0)
        q.ball(0.028, (0, 0, 1.3), mat="glow_amber", squash=(1, 1, 1.35), seg=10)
        q.hull([(x * 0.12, y * 0.12, high + 0.005) for x, y in corners] + [(x * 0.112, y * 0.112, high + 0.025) for x, y in corners] + [(x * 0.05, y * 0.05, high + 0.095) for x, y in corners], mat="rust_dark", bevel=0.005)
        q.lathe([(0, high + 0.08), (0.042, high + 0.085), (0.034, high + 0.115), (0.014, high + 0.125), (0.022, high + 0.14), (0.018, high + 0.16), (0.006, high + 0.175), (0, high + 0.2)], mat="iron", seg=8)
        climb(q, lambda z: (0, 0, z), lambda z: 0.075 if z < 0.2 else 0.05 if z < 0.44 else 0.034, 0.02, 0.98, 3.2, 150, luck, start=4.6)
        climb(q, lambda z: (0, 0, z), lambda z: 0.08 if z < 0.2 else 0.052 if z < 0.44 else 0.036, 0.0, 0.5, 1.4, 60, luck, start=1.0)
        # It has got out along the bar, and hangs there.
        for y, long in ((-0.13, 0.13), (-0.08, 0.2), (0.07, 0.09)):
            strand(q, (0.012, y, 1.02), long, (1, 0, 0), luck, (0.035, 0.05), IVY)
            strand(q, (-0.012, y, 1.02), long * 0.8, (-1, 0, 0), luck, (0.035, 0.05), IVY)
    p = m.root
    p._placed(post, placed((0, 0, 0), (-5, 4, 0)) @ Matrix.Diagonal((1.14, 1.14, 0.99, 1)))
    for x, y, n in ((0.12, -0.05, 7), (-0.11, 0.07, 7), (0.0, 0.13, 5), (-0.03, -0.13, 5)):
        tuft(p, (x, y, 0), n, (0.08, 0.15), luck)


@model("prop_tree_street_tree")
def street_tree(m):
    # The council planted it in a neat stone box, and it has been getting out ever since.
    p = m.root
    luck = Random(102)
    half, thick, course = 0.245, 0.1, 0.125
    for side in range(4):
        a = side * 90
        for k in range(2):
            # Each course turns the corner the other way.
            far, end = (-0.295, 0.195) if k else (-0.195, 0.295)
            cuts = [far, far + luck.uniform(0.2, 0.29), end]
            for i in range(2):
                long, mid = cuts[i + 1] - cuts[i], (cuts[i] + cuts[i + 1]) / 2
                pushed = (0.055, 9, -7) if (side, k, i) == (3, 1, 0) else (0.02, -4, 3) if (side, k, i) == (3, 0, 1) else (0, 0, 0)
                base = placed((0, 0, 0), (0, 0, a)) @ placed((half + pushed[0], mid, course * (k + 0.5) - 0.012), (pushed[1], pushed[2], 90 + pushed[1]))
                p._placed(lambda q: stone(q, (long - 0.006, thick, course - 0.004), (0, 0, 0), luck, mat=luck.choice(("concrete", "stone", "stone")), rough=0.1), base)
    p.box((0.44, 0.44, 0.21), (0, 0, 0.1), mat="earth", bevel=0)
    for side, y, z, long in ((0, 0.1, 0.2, 0.1), (0, 0.06, 0.12, 0.12), (1, -0.05, 0.19, 0.12)):      # Cracks.
        a = math.radians(side * 90)
        spots = [Vector((half + thick / 2 + 0.002, y + d, z - long * i / 3)) for i, d in enumerate((0, 0.022, -0.006, 0.014))]
        for one, two in zip(spots, spots[1:]):
            turn = Matrix.Rotation(a, 3, "Z")
            p.beam(turn @ one, turn @ two, (0.009, 0.01), "dark", 0)
    wood(p, [(0, 0, 0.16, 0.13), (0, 0, 0.24, 0.095), (0.02, 0.01, 0.42, 0.07), (0.0, -0.01, 0.62, 0.068), (0, 0, 0.72, 0.04)], 10, 2, ridges=4, knots=0.3)
    roots(p, 5, 0.1, 0.2, 0.13, seed=3, at=(0, 0), start=0.6)
    # One has found the way out, over the loose stone and down to the street.
    wood(p, [(0.02, -0.03, 0.3, 0.035), (0.03, -0.16, 0.255, 0.036), (0.05, -0.285, 0.215, 0.032), (0.07, -0.35, 0.1, 0.028), (0.05, -0.4, -0.03, 0.014)], 7, 2, knots=0.3)
    wood(p, [(0.02, 0.05, 0.3, 0.032), (-0.03, 0.17, 0.25, 0.032), (-0.06, 0.3, 0.225, 0.028), (-0.04, 0.335, 0.08, 0.022), (-0.05, 0.37, -0.03, 0.012)], 7, 2, knots=0.3)
    tips = [(math.cos(a) * 0.24, math.sin(a) * 0.24, 0.92 + 0.05 * (i % 2)) for i, a in enumerate((0.3, 1.5, 2.8, 4.0, 5.3))]
    limbs(p, tips, (0, 0, 0.6), 0.04, seg=6, low=0.5)
    clumps = [(x * 1.05, y * 1.05, z + 0.05, 0.2, 0.2, 0.16) for x, y, z in tips]
    clumps += [(math.cos(a) * 0.17, math.sin(a) * 0.17, z, 0.2, 0.2, 0.16) for a, z in ((0.9, 1.2), (3.0, 1.23), (5.0, 1.18))] + [(0.0, 0.0, 1.35, 0.19, 0.19, 0.14), (0, 0, 1.05, 0.26, 0.26, 0.2)]
    leaves(p, clumps, 1010, long=(0.06, 0.095), seed=104, mats=("leaf", "leaf_light"), light=0.3)
    for i in range(7):      # Shoots that nobody cuts back.
        a = luck.random() * math.tau
        strand(p, (math.cos(a) * 0.36, math.sin(a) * 0.36, 0.94), luck.uniform(0.1, 0.22), (math.cos(a), math.sin(a), 0), luck, (0.05, 0.07))
    for x, y in ((0.16, 0.14), (-0.17, -0.12), (0.13, -0.15)):
        tuft(p, (x, y, 0.2), 6, (0.08, 0.14), luck)
    for x, y in ((0.3, 0.2), (-0.3, 0.1), (0.2, -0.31), (-0.12, -0.31), (0.12, 0.31)):
        tuft(p, (x, y, 0), 5, (0.07, 0.13), luck)


@model("prop_tree_road_sign")
def road_sign(m):
    # Three signs on a bent post. The arrow has lost a bolt, and points at the ground.
    p = m.root
    luck = Random(103)
    points = [(0, 0, -0.03), (0.0, 0.0, 0.2), (0.0, -0.01, 0.42), (0.01, 0.07, 0.7), (0.03, 0.24, 1.33)]
    p.pipe(points, 0.027, "iron", 9, 3)
    line = [q.to_3d() for q in curve([(*q, 0) for q in points], 6)]

    def middle(z):
        for a, b in zip(line, line[1:]):
            if a.z <= z <= b.z:
                return a.lerp(b, (z - a.z) / max(b.z - a.z, 1e-6))
        return line[0] if z < 0 else line[-1]
    p.cyl(0.031, 0.02, middle(1.355), (-20, 0, 0), mat="rust", seg=9)
    p.lathe([(0, -0.03), (0.1, -0.03), (0.09, 0.03), (0.04, 0.05), (0, 0.05)], mat="concrete", seg=9, bevel=0.008)

    def clamp(q):
        for z in (-0.05, 0.05):
            q.box((0.075, 0.075, 0.016), (-0.034, 0, z), mat="steel_dark", bevel=0.003)

    def no_entry(q):
        q.cyl(0.185, 0.014, axis="x", mat="works_grey", seg=22, bevel=0.003)
        q.cyl(0.18, 0.008, (0.008, 0, 0), axis="x", mat="white", seg=22, bevel=0)
        q.cyl(0.163, 0.008, (0.011, 0, 0), axis="x", mat="red", seg=22, bevel=0)
        q.box((0.01, 0.23, 0.056), (0.0125, 0, 0), mat="white", bevel=0)
        for y, z, r in ((0.09, -0.1, 0.035), (-0.12, 0.06, 0.03), (0.05, 0.12, 0.028), (-0.06, -0.12, 0.022), (0.13, 0.05, 0.02)):
            blotch(q, (0.0155, y, z), (1, 0, 0), r, "rust_dark", luck, 9, 0.001)
        for y, z in ((0.06, 0.07), (0.1, 0.02), (-0.05, -0.06)):      # Somebody used it for practice.
            q.cyl(0.0155, 0.026, (0.004, y, z), axis="x", mat="rust", seg=8, bevel=0)
            q.cyl(0.0095, 0.03, (0.004, y, z), axis="x", mat="black", seg=7, bevel=0)
        for _ in range(4):
            blotch(q, (-0.0075, luck.uniform(-0.1, 0.1), luck.uniform(-0.1, 0.1)), (-1, 0, 0), 0.035, "rust", luck, 8, 0.001)
        clamp(q)

    def danger(q):
        def three(r, corner=0.16):
            out = []
            for i in range(3):
                a = math.radians(90 + 120 * i)
                tip = Vector((math.cos(a), math.sin(a)))
                side = Vector((-tip.y, tip.x))
                out += [tuple(tip * r - side * r * corner), tuple(tip * r * 1.04), tuple(tip * r + side * r * corner)]
            return out
        q.slab(three(0.185), 0.014, plane="yz", mat="works_grey", bevel=0.003)
        q.slab(three(0.182), 0.008, (0.008, 0, 0), plane="yz", mat="works_red", bevel=0)
        q.slab(three(0.122, 0.1), 0.008, (0.011, 0, 0), plane="yz", mat="cream", bevel=0)
        q.slab([(-0.014, 0.052), (0.014, 0.052), (0.008, -0.018), (-0.008, -0.018)], 0.008, (0.0135, 0, 0.012), plane="yz", mat="black", bevel=0)
        q.cyl(0.0125, 0.008, (0.0135, 0, -0.03), axis="x", mat="black", seg=8, bevel=0)
        for y, z, r in ((0.1, -0.075, 0.028), (-0.05, 0.06, 0.026), (-0.12, -0.07, 0.02), (0.04, -0.04, 0.018)):
            blotch(q, (0.0162, y, z), (1, 0, 0), r, "rust", luck, 9, 0.001)
        clamp(q)

    def arrow(q):
        shape = [(-0.17, -0.07), (0.12, -0.07), (0.215, 0.0), (0.12, 0.07), (-0.17, 0.07)]
        q.slab(shape, 0.014, plane="yz", mat="works_grey", bevel=0.003)
        q.slab(shape, 0.008, (0.006, 0, 0), plane="yz", mat="cream", bevel=0)
        q.slab([(y * 0.92 - 0.002, z * 0.8) for y, z in shape], 0.008, (0.0085, 0, 0), plane="yz", mat="navy", bevel=0)
        q.slab([(-0.12, -0.014), (0.06, -0.014), (0.06, -0.042), (0.15, 0.0), (0.06, 0.042), (0.06, 0.014), (-0.12, 0.014)], 0.008, (0.011, 0, 0), plane="yz", mat="cream", bevel=0)
        for y, z, r in ((-0.13, 0.036, 0.03), (0.1, -0.03, 0.024), (-0.02, 0.025, 0.024), (-0.07, -0.045, 0.02)):
            blotch(q, (0.0155, y, z), (1, 0, 0), r, "rust", luck, 8, 0.001)
        q.cyl(0.011, 0.03, (0.006, -0.135, 0.0), axis="x", mat="steel", seg=6, bevel=0)
    lean = -17
    p._placed(no_entry, placed(middle(1.17) + Vector((0.05, 0, 0)), (lean + 4, 6, 8)))
    p._placed(danger, placed(middle(0.85) + Vector((0.05, 0, -0.01)), (lean, -4, -12)))
    p._placed(arrow, placed(middle(0.6) + Vector((0.045, 0.03, -0.13)), (0, 0, 10)) @ Matrix.Rotation(math.radians(-77), 4, "X"))
    p.box((0.075, 0.07, 0.02), middle(0.6) + Vector((0.012, 0, -0.02)), mat="steel_dark", bevel=0.003)
    climb(p, middle, lambda z: 0.03, 0.0, 0.5, 2.0, 85, luck, start=0.5)
    strand(p, middle(1.03) + Vector((0.03, -0.02, 0)), 0.14, (1, 0, 0), luck, (0.035, 0.05), IVY)
    strand(p, middle(1.03) + Vector((-0.03, 0.02, 0)), 0.2, (-1, 0, 0), luck, (0.035, 0.05), IVY)
    for x, y, n in ((0.11, 0.02, 7), (-0.1, 0.05, 7), (0.0, -0.12, 7), (0.03, 0.12, 5)):
        tuft(p, (x, y, 0), n, (0.1, 0.18), luck)


# ---- The city: scrub ----

@model("prop_scrub_hedge")
def hedge(m):
    # Somebody's pride once, clipped every Sunday. Now it's only square where it remembers to be.
    p = m.root
    luck = Random(111)

    def block(x0, x1, y0, y1, high, count, seed):
        off = Vector((seed * 3.7, 0, 0))

        def bulge(v, n):
            return v + n * (0.045 * noise.noise(v * 6 + off) + 0.008)
        faces = (((x0, x1), (y0, y1), high, UP), ((x0, x1), (0, high), y0, Vector((0, -1, 0))), ((x0, x1), (0, high), y1, Vector((0, 1, 0))), ((y0, y1), (0, high), x0, Vector((-1, 0, 0))), ((y0, y1), (0, high), x1, Vector((1, 0, 0))))

        def point(which, u, v, still):
            (a0, a1), (b0, b1), at, n = faces[which]
            a, b = a0 + (a1 - a0) * u, b0 + (b1 - b0) * v
            return (Vector((a, b, at)) if n.z else Vector((a, at, b)) if n.y else Vector((at, a, b))) - n * still, n
        p.box((x1 - x0 - 0.06, y1 - y0 - 0.06, high - 0.02), ((x0 + x1) / 2, (y0 + y1) / 2, (high - 0.05) / 2), mat="leaf_dark", bevel=0.03)
        area = [(f[0][1] - f[0][0]) * (f[1][1] - f[1][0]) for f in faces]
        for which, each in enumerate(area):
            many = round(count * each / sum(area) * (1.25 if which == 0 else 1))
            for i in range(many):
                u, v = (i + 0.5) / many, (i * 0.618034 + luck.uniform(-0.03, 0.03)) % 1
                at, n = point(which, u, v, 0.006)
                at = bulge(at, n)
                side = n.orthogonal().normalized()
                a = luck.random() * math.tau
                way = (side * math.cos(a) + n.cross(side) * math.sin(a)) * 0.9 + n * luck.uniform(0.15, 0.6) - (UP * 0.35 if not n.z else Vector())
                big = luck.uniform(0.05, 0.075)
                light = 0.3 + 0.35 * n.z + 0.5 * noise.noise(at * 7 + off)
                leaf(p, at - way.normalized() * big * 0.3, way, n, big, big * 0.62, "leaf_light" if luck.random() < light - 0.1 else "leaf" if luck.random() < 0.8 else "leaf_dark", luck.random(), (n + UP * 0.25).normalized())
        for i in range(round((x1 - x0) * 30)):      # What has shot up since.
            at = Vector((luck.uniform(x0 + 0.02, x1 - 0.02), luck.uniform(y0 + 0.02, y1 - 0.02), high - 0.02))
            way = Vector((luck.uniform(-0.5, 0.5), luck.uniform(-0.5, 0.5), 1)).normalized()
            long = luck.uniform(0.05, 0.12)
            p.rod(at, at + way * long, 0.004, "bark", seg=3)
            for k in range(4):
                b = k * 2.4 + i
                spot = at + way * long * (0.4 + 0.2 * k)
                w = way * 0.6 + Vector((math.cos(b), math.sin(b), 0))
                leaf(p, spot, w, UP, 0.042, 0.022, "leaf_light", luck.random(), (UP + w * 0.3).normalized())
    block(-0.43, 0.07, -0.21, 0.22, 0.31, 850, 1)
    block(0.24, 0.43, -0.22, 0.2, 0.28, 430, 2)
    # The gap, where everybody took the short cut: bare twigs from both sides, and trodden earth.
    p._placed(lambda q: boulder(q, (0, 0, 0), (0.12, 0.2, 0.03), luck, "earth", 14, 0), placed((0.155, 0, -0.008)))
    for i in range(13):
        s = 1 if i % 3 else -1
        x = 0.05 if s > 0 else 0.26
        y, z = luck.uniform(-0.15, 0.15), luck.uniform(0.04, 0.24)
        end = Vector((x + s * luck.uniform(0.05, 0.1), y + luck.uniform(-0.05, 0.05), z + luck.uniform(-0.03, 0.05)))
        p.rod((x - s * 0.02, y, z), end, 0.006, "bark", 0.003, seg=4)
        if i % 2:
            leaf(p, end, Vector((s, luck.uniform(-0.6, 0.6), 0.2)), UP, 0.045, 0.026, "leaf", luck.random())
    for i in range(16):
        x = luck.uniform(-0.43, 0.43)
        s = 1 if i % 2 else -1
        tuft(p, (x, s * luck.uniform(0.24, 0.3), 0), 5, (0.08, 0.17), luck)
    for x in (-0.44, 0.44):
        tuft(p, (x, 0.05, 0), 7, (0.09, 0.14), luck)


def bag(p, base, r, high, luck, mat="black", seg=14, slump=0.0):
    """A full rubbish bag, tied at its neck."""
    off = Vector((luck.random() * 30, 0, 0))
    folds, turn = luck.choice((6, 7, 8)), luck.random() * 6

    def make(q):
        def spot(a, t):
            shape = ((0, 0), (0.72, 0.0), (0.98, 0.16), (1.0, 0.38), (0.84, 0.6), (0.5, 0.77), (0.2, 0.87), (0.17, 0.92), (0.33, 1.0), (0, 0.95))[round(t * 9)]
            far, z = shape
            way = Vector((math.cos(a), math.sin(a), 0))
            wide = r * far * (1 + 0.32 * noise.noise(way * 1.2 + UP * z * 1.6 + off) + (0.13 * max(z - 0.25, 0) * math.cos(folds * a + turn)))
            return way.x * wide + slump * r * z * z, way.y * wide, z * high * (1 + 0.1 * noise.noise(way * 1.5 + off))
        moulded(q, seg, 9, spot, mat)
        q.ring(r * 0.17, r * 0.05, (slump * r * 0.8, 0, high * 0.9), mat="rope", seg=8, sides=4)
    p._placed(make, base)


@model("prop_scrub_bin_bags")
def bin_bags(m):
    # Collection was on Thursday. Then there wasn't a Thursday.
    p = m.root
    luck = Random(112)
    for x, y, r, high, lean, a, mat in ((0.03, 0.05, 0.2, 0.3, 0, 0, "black"), (0.2, -0.17, 0.17, 0.25, 10, -40, "black"), (-0.09, -0.21, 0.165, 0.24, 13, -110, "coal"), (-0.26, 0.03, 0.17, 0.26, 12, 170, "black"),
                                        (0.27, 0.13, 0.15, 0.22, 15, 25, "coal"), (0.05, 0.28, 0.15, 0.22, 14, 95, "black")):
        base = placed((x, y, -0.012), (0, 0, a)) @ Matrix.Rotation(math.radians(lean), 4, "Y")
        bag(p, base, r, high, luck, mat, 14 if y < 0.2 else 12, 0.15)
    bag(p, placed((0.0, -0.03, 0.2), (0, 0, 60)) @ Matrix.Rotation(math.radians(24), 4, "Y"), 0.14, 0.2, luck, "black", 12, 0.2)

    def bin(q):      # Its mouth is at +x.
        q.lathe([(0, -0.15), (0.092, -0.15), (0.092, -0.135), (0.1, -0.05), (0.107, -0.04), (0.102, -0.03), (0.108, 0.05), (0.115, 0.06), (0.111, 0.07), (0.116, 0.135), (0.124, 0.142), (0.124, 0.152), (0.112, 0.152), (0.1, -0.02), (0, -0.03)], axis="x", mat="steel", seg=16)
        for i in range(8):
            a = math.tau * i / 8
            q.beam((-0.128, math.cos(a) * 0.094, math.sin(a) * 0.094), (0.13, math.cos(a) * 0.115, math.sin(a) * 0.115), (0.012, 0.009), "steel_dark", 0)
        for s in (-1, 1):
            q.pipe([(0.03, s * 0.105, 0.0), (0.035, s * 0.14, 0.0), (0.085, s * 0.142, 0.0), (0.09, s * 0.112, 0.0)], 0.007, "steel_dark", 5, 2)
        for x, y, z, r in ((0.09, 0.02, -0.06, 0.05), (0.06, -0.04, -0.05, 0.045), (0.05, 0.03, 0.0, 0.05)):
            q.ball(r, (x, y, z), mat="cardboard" if r < 0.05 else "white", seg=7)
    p._placed(bin, placed((-0.23, -0.3, 0.113), (15, 2, 205)))

    def lid(q):
        q.lathe([(0, 0.0), (0.12, 0.0), (0.126, 0.006), (0.12, 0.018), (0.07, 0.036), (0, 0.042)], mat="steel", seg=16)
        q.pipe([(-0.03, 0, 0.035), (-0.028, 0, 0.062), (0.028, 0, 0.062), (0.03, 0, 0.035)], 0.007, "steel_dark", 5, 2)
    p._placed(lid, placed((0.06, -0.385, 0.075), (38, 0, 16)))
    # What was in it: a can, a bone and some paper.
    p.cyl(0.021, 0.055, (-0.4, -0.31, 0.02), (90, 0, 35), mat="red", seg=8, bevel=0.003)
    p.limb((-0.42, -0.2, 0.013), (-0.37, -0.16, 0.013), 0.007, "bone", seg=5)
    for x, y in ((-0.424, -0.204), (-0.416, -0.194), (-0.374, -0.157), (-0.366, -0.166)):
        p.ball(0.011, (x, y, 0.013), mat="bone", seg=5)
    for x, y, a in ((-0.36, -0.4, 20), (0.34, -0.33, 70), (0.4, -0.06, 130)):
        p.slab([(-0.04, -0.028), (0.0, -0.034), (0.042, -0.026), (0.038, 0.03), (-0.036, 0.03)], 0.006, (x, y, 0.006), (4, -5, a), mat="cream", bevel=0)
    for x, y in ((0.36, -0.2), (-0.36, 0.17), (0.18, 0.36), (-0.14, 0.32), (0.4, 0.2), (-0.41, -0.06), (0.22, -0.34)):
        tuft(p, (x, y, 0), 7, (0.1, 0.18), luck)
    ivy(p, (0.12, 0.0, 0.2), (0.4, 0.5, 0), (0.5, -0.5, 0.6), 0.15, 0.05, 10, luck)


# ---- The city: what nothing can pass ----

@model("prop_rock_brick_ruin")
def brick_ruin(m):
    # The corner of a brick house. The picture is still on its nail.
    p = m.root
    luck = Random(121)
    out, half, thick = 0.455, 0.39, 0.13
    window = (-0.13, 0.13, 0.27, 0.64)
    # The front, along X on the near left, and the side, along Y on the near right.
    wall_a = placed((0, -half, 0))
    wall_b = placed((half, 0, 0), (0, 0, 90))

    def top_a(x):
        return 0.93 if x > 0.16 else 0.86 if x > -0.12 else 0.79 if x > -0.24 else 0.6 if x > -0.36 else 0.42

    def top_b(y):
        return 0.93 if y < -0.16 else 0.8 if y < 0.0 else 0.84 if y < 0.17 else 0.62 if y < 0.3 else 0.36
    courses(p, wall_a, -out, half - 0.09, top_a, luck, [window], 0, thick)
    courses(p, wall_b, -half + 0.09, out, top_b, luck, [window], 1, thick)
    # Big pale stones up the corner, that turn it by turns.
    for k in range(6):
        long, short = 0.25, 0.155
        a, b = (long, short) if k % 2 else (short, long)
        stone(p, (a, b, 0.153), (out + 0.012 - a / 2, -out - 0.012 + b / 2, 0.152 * (k + 0.5) - 0.02), luck, (0, 0, 0), luck.choice(("concrete", "stone")), 0.07, 0.011)
    for base in (wall_a, wall_b):
        def frame(q, near=base is wall_a):
            q.box((0.34, 0.19, 0.045), (0, -0.01 if near else 0.0, 0.25), mat="concrete", bevel=0.008)
            q.box((0.36, 0.145, 0.07), (0, 0, 0.665), mat="concrete", bevel=0.008)
            for s in (-1, 1):
                q.box((0.028, 0.05, 0.36), (s * 0.115, 0, 0.45), mat="white", bevel=0.005)
            for z in (0.285, 0.62):
                q.box((0.24, 0.05, 0.026), (0, 0, z), mat="white", bevel=0.005)
            q.box((0.016, 0.03, 0.33), (0, 0, 0.45), mat="white", bevel=0)
            if near:
                q.box((0.21, 0.03, 0.016), (0, 0, 0.455), mat="white", bevel=0)
            else:
                q.box((0.12, 0.03, 0.016), (-0.06, 0, 0.455), mat="white", bevel=0)
                q.box((0.1, 0.03, 0.016), (0.055, 0.0, 0.41), (0, 34, 0), mat="white", bevel=0)
            for spots in ([(-0.1, 0.3), (-0.008, 0.3), (-0.008, 0.34), (-0.05, 0.38), (-0.1, 0.44)], [(0.008, 0.6), (0.1, 0.6), (0.1, 0.5), (0.06, 0.56)]):      # What glass there is.
                q.slab(spots, 0.006, plane="xz", mat="glass_dark", bevel=0)
        p._placed(frame, base)
    # Inside: plaster, the picture, and a heap of what fell in.
    p.box((0.2, 0.012, 0.32), (-0.27, -half + thick / 2 + 0.004, 0.25), mat="cream", bevel=0)
    p.box((0.012, 0.15, 0.3), (half - thick / 2 - 0.004, 0.25, 0.27), mat="cream", bevel=0)
    p.box((0.014, 0.1, 0.12), (half - thick / 2 - 0.012, 0.25, 0.33), mat="wood_dark", bevel=0.003)
    p.box((0.014, 0.076, 0.094), (half - thick / 2 - 0.016, 0.25, 0.33), mat="cloth_blue", bevel=0)
    p.box((0.014, 0.076, 0.035), (half - thick / 2 - 0.0175, 0.25, 0.3), mat="green", bevel=0)
    boulder(p, (0.0, 0.0, -0.03), (0.42, 0.4, 0.2), luck, "earth", 18, 0)
    boulder(p, (-0.16, 0.2, -0.02), (0.25, 0.24, 0.17), luck, "brick", 14, 0.008)
    boulder(p, (0.13, -0.05, 0.0), (0.22, 0.2, 0.2), luck, "concrete", 12, 0.008)
    for x, y, z in ((-0.3, 0.05, 0.1), (-0.12, 0.06, 0.17), (0.02, 0.2, 0.15), (0.15, 0.14, 0.17), (-0.3, 0.32, 0.05), (-0.05, 0.38, 0.06), (0.1, 0.36, 0.07), (-0.38, 0.18, 0.04), (-0.4, -0.12, 0.05), (-0.2, 0.42, 0.03)):
        brick(p, (0.145, 0.085, 0.066), (x, y, z), (luck.uniform(-25, 25), luck.uniform(-25, 25), luck.uniform(0, 180)), "brick")
    p.beam((-0.4, 0.22, 0.08), (0.08, 0.02, 0.36), (0.05, 0.04), "wood_dark", 0.006)
    p.beam((-0.05, 0.42, 0.05), (0.14, 0.02, 0.3), (0.045, 0.04), "wood", 0.006)
    # Ivy, thickest at the corner.
    ivy(p, (0.3, -0.462, 0.0), (1, 0, 0), (0, -1, 0), 0.34, 0.78, 84, luck, shape=lambda u, v: v < 0.55 + 0.45 * u + 0.35 * noise.noise(Vector((u * 3, v * 3, 7))))
    ivy(p, (0.473, -0.36, 0.0), (0, 1, 0), (1, 0, 0), 0.22, 0.6, 50, luck, shape=lambda u, v: v < 0.6 - 0.4 * u + 0.4 * noise.noise(Vector((u * 3, v * 3, 2))))
    for x, y in ((0.18, -0.46), (-0.28, -0.46), (0.46, 0.12), (0.46, 0.34), (-0.42, 0.3), (-0.42, -0.2), (0.2, 0.36)):
        tuft(p, (x, y, 0), 5, (0.09, 0.16), luck)
    grow(p, 0.97)


@model("prop_rock_phone_box")
def phone_box(m):
    # A red telephone box in the corner of a garden wall. Somebody left it off the hook.
    p = m.root
    luck = Random(122)

    def booth(q):
        w = 0.19      # Half its width.
        q.box((0.42, 0.42, 0.05), (0, 0, 0.015), mat="concrete", bevel=0.008)
        q.box((0.39, 0.39, 0.05), (0, 0, 0.06), mat="works_red", bevel=0.006)
        for x in (-1, 1):
            for y in (-1, 1):
                q.box((0.05, 0.05, 0.72), (x * (w - 0.025), y * (w - 0.025), 0.42), mat="red", bevel=0.007)
        q.box((0.03, 0.3, 0.7), (-w + 0.02, 0, 0.42), mat="red", bevel=0)
        for z in (0.2, 0.42, 0.64):      # Panels on its back.
            q.box((0.012, 0.25, 0.17), (-w + 0.003, 0, z), mat="works_red", bevel=0.005)

        def side(s, bare=()):
            # A side with its small panes, looking along +x.
            for z, high in ((0.12, 0.09), (0.76, 0.03)):
                s.box((0.026, 0.29, high), (0, 0, z), mat="red", bevel=0.004)
            for y in (-0.082, 0.082):
                s.box((0.016, 0.014, 0.6), (0, y, 0.45), mat="red", bevel=0)
            for i in range(1, 6):
                s.box((0.016, 0.28, 0.014), (0, 0, 0.165 + 0.097 * i), mat="red", bevel=0)
            for i in range(6):
                for j, (y, wide) in enumerate(((-0.11, 0.05), (0, 0.15), (0.11, 0.05))):
                    if (i, j) not in bare and j != 1 or (i, j) in ((5, 1), (4, 1)) and (i, j) not in bare:
                        s.box((0.006, wide, 0.084), (0, y, 0.2135 + 0.097 * i), mat="frost_dark", bevel=0)
        q._placed(lambda s: side(s, ((1, 0), (2, 2), (4, 1), (0, 2))), placed((0, -w + 0.018, 0), (0, 0, -90)))
        q._placed(lambda s: side(s, ((3, 0), (5, 1), (1, 2))), placed((0, w - 0.018, 0), (0, 0, 90)))
        # The door, that has stood open for forty years.
        q._placed(lambda s: side(s, ((0, 0), (2, 0), (3, 2))), placed((w - 0.01, w - 0.04, 0), (0, 0, 62)) @ Matrix.Translation((0, -0.15, 0)))
        # The top: pale signs on all four sides, small arches, and a dome.
        q.box((0.41, 0.41, 0.025), (0, 0, 0.785), mat="red", bevel=0.006)
        q.box((0.37, 0.37, 0.08), (0, 0, 0.83), mat="red", bevel=0.006)
        for a in range(4):
            q._placed(lambda s: (s.box((0.012, 0.27, 0.045), (0.186, 0, 0.83), mat="cream", bevel=0.003),
                                 s.slab([(-0.185, 0.866), (0.185, 0.866), (0.185, 0.88), (0.1, 0.905), (0, 0.914), (-0.1, 0.905), (-0.185, 0.88)], 0.03, (0.18, 0, 0), plane="yz", mat="red", bevel=0)), placed((0, 0, 0), (0, 0, a * 90)))
        q.hull([(x * 0.17, y * 0.17, 0.86) for x in (-1, 1) for y in (-1, 1)] + [(x * 0.165, y * 0.165, 0.9) for x in (-1, 1) for y in (-1, 1)] + [(x * 0.1, y * 0.1, 0.945) for x in (-1, 1) for y in (-1, 1)] + [(0, 0, 0.958)], mat="red", bevel=0.006)
        # The telephone.
        q.box((0.05, 0.13, 0.2), (-w + 0.055, 0, 0.5), mat="black", bevel=0.006)
        q.cyl(0.04, 0.02, (-w + 0.085, 0, 0.53), axis="x", mat="chrome", seg=10, bevel=0.003)
        q.box((0.1, 0.24, 0.016), (-w + 0.07, 0, 0.37), mat="wood_dark", bevel=0.003)
        q.pipe([(-w + 0.08, -0.05, 0.42), (-w + 0.13, -0.08, 0.33), (-w + 0.13, -0.075, 0.27)], 0.006, "black", 5, 3)
        q.limb((-w + 0.13, -0.075, 0.18), (-w + 0.13, -0.075, 0.27), 0.012, "black", seg=6)
        for z in (0.18, 0.27):
            q.ball(0.019, (-w + 0.137, -0.075, z), mat="black", seg=6)
        q.box((0.3, 0.3, 0.012), (0, 0, 0.088), mat="dark", bevel=0)
    p._placed(booth, placed((-0.075, 0.075, 0), (1.5, -2, 0)))
    # The wall behind it, along the two far sides.
    courses(p, placed((0, 0.4, 0)), -0.46, 0.46, lambda x: 0.4 if x < -0.2 else 0.32 if x < 0.1 else 0.23 if x < 0.3 else 0.1, luck, thick=0.11)
    courses(p, placed((-0.4, 0, 0), (0, 0, 90)), -0.46, 0.34, lambda y: 0.4 if y > 0.1 else 0.32 if y > -0.15 else 0.18, luck, odd=1, thick=0.11)
    for x, y, long in ((-0.32, 0.4, 0.26), (-0.4, 0.22, 0.24)):
        stone(p, (long, 0.15, 0.045), (x, y, 0.385), luck, (0, 0, 0 if y > 0.3 else 90), "concrete", 0.1, 0.008)
    # Rubble, in front.
    for x, y, r, mat in ((0.3, -0.29, 0.13, "concrete"), (0.09, -0.35, 0.1, "brick"), (0.36, -0.08, 0.1, "brick"), (-0.15, -0.36, 0.11, "concrete"), (0.36, 0.17, 0.09, "concrete"), (-0.36, -0.36, 0.08, "brick")):
        boulder(p, (x, y, 0.01), (r * 1.15, r, r * 0.8), luck, mat, 12, 0.008, (0, 0, luck.uniform(0, 180)))
    for x, y, z in ((0.2, -0.19, 0.035), (0.4, -0.32, 0.03), (0.21, -0.37, 0.11), (0.33, -0.2, 0.12), (-0.02, -0.33, 0.04), (0.42, 0.04, 0.03), (0.0, -0.44, 0.03), (-0.27, -0.42, 0.03), (0.42, 0.28, 0.03), (0.3, 0.3, 0.04), (0.36, -0.42, 0.03)):
        brick(p, (0.14, 0.08, 0.064), (x, y, z), (luck.uniform(-18, 18), luck.uniform(-18, 18), luck.uniform(0, 180)), "brick")

    def up(u, v):
        return v < 0.75 - 0.5 * u + 0.35 * noise.noise(Vector((u * 3, v * 4, 3))) - 0.25
    ivy(p, (-0.21, -0.122, 0.02), (1, 0, 0), (0, -1, 0), 0.14, 0.95, 75, luck, (0.035, 0.055), shape=up)
    ivy(p, (-0.272, -0.05, 0.3), (0, -1, 0), (-1, 0, 0), 0.16, 0.65, 50, luck, (0.035, 0.055), shape=up)
    leaves(p, [(-0.2, -0.03, 0.915, 0.08, 0.09, 0.03)], 30, long=(0.035, 0.055), seed=5, below=0.0)
    for x, y in ((0.18, -0.45), (0.45, -0.16), (-0.2, -0.24), (0.27, 0.12), (0.45, 0.4), (-0.46, -0.1), (-0.3, -0.45), (0.15, 0.3), (-0.1, 0.46)):
        tuft(p, (x, y, 0), 5, (0.09, 0.17), luck)
    grow(p, 0.97)


@model("prop_rock_dead_car")
def dead_car(m):
    # A family saloon, parked for a moment forty years ago. One door came from another car even then.
    p = m.root
    luck = Random(123)

    def car(q):
        def arch(x):
            return [(x + math.cos(math.radians(a)) * 0.105, 0.075 + math.sin(math.radians(a)) * 0.105) for a in (0, 30, 60, 90, 120, 150, 180)]
        side = [(-0.485, 0.09), (-0.49, 0.2), (-0.475, 0.285), (-0.25, 0.315), (0.17, 0.31), (0.44, 0.275), (0.48, 0.245), (0.485, 0.09)] + arch(0.3) + arch(-0.29)
        q.slab(side, 0.44, plane="xz", mat="rust", bevel=0.014)
        q.box((0.8, 0.36, 0.07), (0, 0, 0.1), mat="dark", bevel=0)
        both(lambda s: q.box((0.9, 0.018, 0.022), (0, s * 0.222, 0.232), (0, 0.6, 0), mat="rust_dark", bevel=0))
        # The cab: black inside, four posts, a roof.
        q.hull([(x, y * 0.185, z) for y in (-1, 1) for x, z in ((-0.27, 0.3), (0.16, 0.3), (-0.17, 0.445), (0.035, 0.445))], mat="black", bevel=0)
        for s in (-1, 1):
            for a, b, wide in (((0.19, 0.205, 0.3), (0.05, 0.172, 0.452), 0.026), ((-0.045, 0.21, 0.3), (-0.055, 0.176, 0.452), 0.03), ((-0.3, 0.205, 0.3), (-0.18, 0.172, 0.452), 0.045)):
                q.beam((a[0], s * a[1], a[2]), (b[0], s * b[1], b[2]), (0.026, wide), "rust", 0.004)
        q.hull([(x, y, z) for x, y, z in ((-0.205, -0.182, 0.445), (-0.205, 0.182, 0.445), (0.07, -0.182, 0.445), (0.07, 0.182, 0.445), (-0.18, -0.15, 0.475), (-0.18, 0.15, 0.475), (0.04, -0.15, 0.475), (0.04, 0.15, 0.475))], mat="rust", bevel=0.01)
        # Doors, on both sides, and the one that doesn't match.
        for s in (-1, 1):
            q.box((0.215, 0.014, 0.18), (0.065, s * 0.218, 0.2), mat="patina" if s < 0 else "rust", bevel=0.005)
            q.slab([(-0.165, 0.11), (-0.055, 0.11), (-0.055, 0.29), (-0.235, 0.29), (-0.22, 0.2)], 0.014, (0, s * 0.218, 0), plane="xz", mat="rust", bevel=0.005)
            for x in (-0.01, -0.13):
                q.box((0.042, 0.014, 0.014), (x, s * 0.228, 0.262), mat="steel", bevel=0)
            q.pipe([(0.14, s * 0.21, 0.3), (0.13, s * 0.25, 0.325)], 0.006, "steel_dark", 5, 1)
            q.box((0.02, 0.05, 0.035), (0.13, s * 0.262, 0.33), mat="rust_dark", bevel=0)
        # The nose: a grille, two lamps a side, and a bumper that has come down at one end.
        q.box((0.02, 0.36, 0.075), (0.482, 0, 0.205), mat="black", bevel=0)
        for i in range(4):
            q.box((0.024, 0.17, 0.008), (0.486, 0, 0.18 + i * 0.017), mat="steel", bevel=0)
        for y, whole in ((-0.15, True), (-0.105, False), (0.105, True), (0.15, True)):
            q.tube(0.026, 0.03, 0.006, (0.487, y, 0.205), axis="x", mat="steel", inside="glass_dark" if whole else "black", seg=10, bevel=0)
            if whole:
                q.dome(0.019, (0.49, y, 0.205), mat="cream", squash=(1, 1, 0.5), seg=8, axis="x")
        q.box((0.03, 0.48, 0.04), (0.502, 0, 0.115), (-4, 0, 2), mat="steel", bevel=0.007)
        q.box((0.03, 0.48, 0.04), (-0.505, 0, 0.125), (1, 0, 0), mat="steel", bevel=0.007)
        # The tail, its lamps and a number plate that has faded away.
        both(lambda s: q.box((0.02, 0.075, 0.05), (-0.487, s * 0.165, 0.215), (0, -6, 0), mat="works_red", bevel=0))
        q.box((0.016, 0.13, 0.04), (-0.49, 0, 0.195), (0, -6, 0), mat="cream", bevel=0)
        # Lines round the boot and the bonnet.
        for x, long in ((-0.262, 0.36), (0.205, 0.36)):
            q.box((0.008, long, 0.008), (x, 0, 0.313), mat="dark", bevel=0)
        # Where the bonnet was, there's an engine, and then there's a bush.
        q.box((0.2, 0.3, 0.016), (0.32, 0, 0.291), (0, 7.5, 0), mat="black", bevel=0)
        for s in (-1, 1):
            q.box((0.22, 0.02, 0.026), (0.32, s * 0.158, 0.297), (0, 7.5, 0), mat="rust", bevel=0)
        for x, y in ((0.3, -0.21), (0.3, 0.21), (-0.29, -0.21), (-0.29, 0.21)):      # Flat tyres.
            q.lathe([(0.045, -0.035), (0.085, -0.035), (0.095, -0.02), (0.095, 0.02), (0.085, 0.035), (0.045, 0.035)], (x, y * 0.94, 0.07), axis="y", mat="rubber", seg=13)
            q.lathe([(0.055, -0.0), (0.05, 0.03), (0.03, 0.022), (0.02, 0.036), (0, 0.036)], (x, y * 1.03, 0.07), axis="y" if y > 0 else "-y", mat="rust_dark" if x > 0 else "steel_dark", seg=9)
    first = len(p.faces)
    p._placed(car, placed((0, 0, -0.022), (-1.5, 1.2, 0)) @ Matrix.Scale(0.95, 4))
    last = len(p.faces)
    patches(p, first, 15, (0.02, 0.048), ("rust_dark", "rust_dark", "mane"), luck, 0.1, last, "rust")
    overgrow(p, first, 520, luck, (0.028, 0.05), 0.6, patchy=0.74)
    # A bush where the engine was, a young tree through the roof, and ferns out of the back window.
    leaves(p, [(0.31, 0.0, 0.28, 0.13, 0.15, 0.08)], 115, long=(0.05, 0.085), seed=128, light=0.4, hang=0.35, lift=0.95, below=0.0)
    wood(p, [(-0.07, 0.03, 0.3, 0.02), (-0.06, 0.03, 0.46, 0.018), (-0.09, 0.0, 0.58, 0.012), (-0.05, 0.02, 0.68, 0.006)], 6, 2)
    p.ring(0.035, 0.012, (-0.062, 0.03, 0.436), mat="rust_dark", seg=9, sides=4)
    leaves(p, [(-0.12, -0.03, 0.62, 0.08, 0.075, 0.05), (-0.04, 0.03, 0.69, 0.085, 0.08, 0.055)], 95, long=(0.055, 0.085), seed=129, light=0.45, hang=0.6, lift=0.8)
    wood(p, [(-0.075, 0.02, 0.52, 0.011), (-0.0, 0.05, 0.57, 0.008), (0.03, 0.075, 0.62, 0.003)], 4, 1)
    leaves(p, [(0.03, 0.07, 0.62, 0.05, 0.05, 0.035)], 22, long=(0.045, 0.07), seed=130, light=0.5, lift=0.8)
    for i in range(5):
        frond(p, (-0.24, luck.uniform(-0.1, 0.1), 0.31), math.pi + (i - 2) * 0.5, luck.uniform(0.16, 0.24), luck.uniform(0.1, 0.16), 0.055, luck, 7)
    for x, y in ((0.12, -0.25), (-0.12, -0.26), (0.3, -0.29), (-0.3, -0.29), (0.45, -0.18), (0.46, 0.16), (0.0, 0.27), (0.28, 0.29), (-0.28, 0.29), (-0.45, 0.08), (-0.44, -0.18)):
        tuft(p, (x, y, 0), 4, (0.1, 0.17), luck)
    for x, y, r in ((0.3, -0.24, 0.11), (-0.3, 0.24, 0.12), (-0.3, -0.24, 0.1), (0.31, 0.24, 0.1)):
        boulder(p, (x, y, -0.02), (r * 1.3, r * 0.8, r * 0.45), luck, "earth", 10, 0)
    grow(p, 0.96)


# ---- The city: what lies about ----

@model("prop_litter")
def litter(m):
    # A trodden can, a paper cup and a small traffic cone.
    p = m.root

    def cone(q):
        q.box((0.095, 0.095, 0.012), (0, 0, 0.006), mat="orange", bevel=0)
        q.lathe([(0, 0.01), (0.034, 0.01), (0.026, 0.045)], mat="orange", seg=9)
        q.lathe([(0.0265, 0.045), (0.0175, 0.082)], mat="white", seg=9)
        q.lathe([(0.017, 0.082), (0.008, 0.12), (0, 0.12)], mat="orange", seg=9)
    p._placed(cone, placed((0.045, 0.04, 0), (4, 5, 20)))

    def can(q):
        q.lathe([(0.02, -0.037), (0.024, -0.031), (0.0235, -0.012), (0.018, -0.002), (0.022, 0.007), (0.024, 0.031), (0.02, 0.037)], mat="red", seg=9)
        q.lathe([(0.0205, -0.0085), (0.0235, 0.012), (0.0247, 0.021)], mat="white", seg=9)
        for s in (-1, 1):
            q.cyl(0.0205, 0.004, (0, 0, s * 0.036), mat="steel", seg=9, bevel=0)
    p._placed(can, placed((-0.05, -0.05, 0.0165), (90, 0, 35)) @ Matrix.Scale(0.78, 4, (0, 1, 0)))

    def cup(q):
        q.lathe([(0, 0), (0.019, 0), (0.027, 0.062), (0.0295, 0.066), (0.024, 0.066), (0.0, 0.03)], mat="white", seg=9)
        q.lathe([(0.0227, 0.018), (0.0259, 0.043)], mat="patina", seg=9)
    p._placed(cup, placed((-0.075, 0.055, 0.024), (0, 86, -50)))
    skin(p, [Vector(v) for v in ((0.03, -0.1, 0.004), (0.1, -0.085, 0.012), (0.085, -0.035, 0.003), (0.02, -0.05, 0.014))], [(0, 1, 2), (0, 2, 3)], [[UP] * 3] * 2, ["cream"] * 2, [0.6] * 2)


# ---- The bog: trees ----

@model("prop_tree_giant_toadstool")
def giant_toadstool(m):
    # As tall as a mech and about as friendly, with its children round its foot.
    p = m.root
    luck = Random(201)
    toadstool(p, placed((0, 0, 0)), 0.93, 0.46, 0.36, "fungus", "bog_purple", "bog_purple", luck, 32, 6, 0.014, 0.12, 0.85, 0.12, (0.05, -0.03), 27, frill=True, spot_r=(0.07, 0.16))
    for x, y, high, r, dome, bend, n in ((0.27, -0.17, 0.27, 0.15, 0.11, (0.05, -0.04), 11), (-0.12, -0.29, 0.17, 0.115, 0.09, (-0.02, -0.04), 9), (-0.29, 0.1, 0.3, 0.14, 0.11, (-0.07, 0.02), 11), (0.13, 0.28, 0.18, 0.12, 0.09, (0.03, 0.04), 9), (0.3, 0.09, 0.09, 0.07, 0.065, (0.02, 0.0), 6), (-0.27, -0.12, 0.08, 0.06, 0.06, (-0.01, 0), 6)):
        toadstool(p, placed((x, y, 0)), high, r, dome, "fungus", "bog_purple", "bog_purple", luck, 14, 4, 0.005, None, 0.85, 0.14, bend, n)
    # Old folds down its stem, and moss at its foot.
    for i in range(7):
        a = math.tau * (i + luck.uniform(-0.2, 0.2)) / 7
        wood(p, [(math.cos(a) * 0.12, math.sin(a) * 0.12, 0.5 + 0.08 * (i % 2), 0.008), (math.cos(a) * 0.135, math.sin(a) * 0.135, 0.3, 0.02), (math.cos(a + 0.1) * 0.158, math.sin(a + 0.1) * 0.158, 0.1, 0.028), (math.cos(a + 0.2) * 0.23, math.sin(a + 0.2) * 0.23, -0.03, 0.02)], 5, 2, "fungus", knots=0.2)
    leaves(p, [(0.12, -0.1, 0.0, 0.17, 0.15, 0.05), (-0.13, 0.08, 0.0, 0.16, 0.17, 0.05), (-0.08, -0.14, 0.0, 0.13, 0.13, 0.04)], 90, long=(0.035, 0.06), wide=0.8, mats=("moss", "leaf_dark"), seed=6, hang=0.5, lift=0.4, below=0)


@model("prop_tree_pale_toadstools")
def pale_toadstools(m):
    # A cluster of tall thin ones, all craning for a better view.
    p = m.root
    luck = Random(202)
    for i, (x, y, high, r, bend) in enumerate(((0.02, 0.02, 1.12, 0.15, (0.05, -0.03)), (-0.12, -0.08, 0.86, 0.11, (-0.13, -0.06)), (0.13, 0.07, 0.94, 0.12, (0.16, 0.04)), (0.06, -0.12, 0.72, 0.105, (0.09, -0.14)), (-0.08, 0.13, 1.0, 0.115, (-0.09, 0.14)), (0.16, -0.07, 0.48, 0.085, (0.15, -0.08)), (-0.17, 0.03, 0.56, 0.09, (-0.17, 0.05)), (0.06, 0.17, 0.62, 0.09, (0.08, 0.17)), (-0.06, -0.18, 0.4, 0.075, (-0.08, -0.13)))):
        toadstool(p, placed((x, y, 0)), high, r * 1.12, r * 1.75, "fungus_pale", "bone", "straw", luck, 14, 6, 0.006, 0.024 + r * 0.06, 1.3, -0.12, bend, 0, foot=1.6, dents=0.03)
    for x, y, r in ((0.1, -0.02, 0.1), (-0.1, 0.04, 0.11), (0.0, -0.12, 0.09), (0.03, 0.14, 0.09)):
        boulder(p, (x, y, -0.01), (r, r, 0.05), luck, "earth", 10, 0)
    leaves(p, [(0.1, -0.06, 0.0, 0.17, 0.15, 0.055), (-0.12, 0.02, 0.0, 0.17, 0.16, 0.055), (0.02, 0.14, 0.0, 0.15, 0.13, 0.05)], 130, long=(0.035, 0.06), wide=0.8, mats=("moss", "leaf_palm"), seed=7, hang=0.5, lift=0.4, below=0)
    for x, y in ((0.22, 0.1), (-0.21, -0.1), (0.05, -0.23)):
        tuft(p, (x, y, 0), 6, (0.08, 0.14), luck, mats=("leaf_dark", "leaf_palm"))


def beard(p, at, long, luck, mats=("moss", "leaf_palm", "leaf_palm")):
    """A rag of grey-green moss that hangs from a branch: a ribbon, and leaves down it."""
    a = luck.random() * math.tau
    side = Vector((math.cos(a), math.sin(a), 0))
    out = Vector((-side.y, side.x, 0))
    if out.dot(Vector((1, -1, 0))) < 0:
        out = -out
    n = (out + UP * 0.5).normalized()
    sway = luck.uniform(-0.05, 0.05)
    line = [Vector(at) + side * sway * t * t - UP * long * t for t in (0, 0.4, 0.75, 1)]
    points = [q + side * w * s for q, w in zip(line, (0.02, 0.016, 0.009, 0.002)) for s in (1, -1)]
    faces = [(2 * i + 2, 2 * i + 3, 2 * i + 1, 2 * i) for i in range(3)]
    if (points[3] - points[2]).cross(points[0] - points[2]).dot(n) < 0:
        faces = [q[::-1] for q in faces]
    skin(p, points, faces, [[n] * 4] * 3, [luck.choice(mats)] * 3, [luck.random()] * 3)
    for i in range(max(2, round(long / 0.055))):
        t = (i + luck.random() * 0.6) * 0.055 / long
        big = luck.uniform(0.035, 0.055) * (1.1 - 0.5 * t)
        leaf(p, Vector(at) + side * sway * t * t - UP * long * min(t, 0.95), -UP + side * (0.45 if i % 2 else -0.45) + out * luck.uniform(-0.2, 0.2), out, big, big * 0.45, luck.choice(mats), luck.random(), n, droop=0)


@model("prop_tree_hung_tree")
def hung_tree(m):
    # A dead tree with grey bark, that wears a beard on every branch.
    p = m.root
    luck = Random(203)
    grey = "driftwood"
    wood(p, [(0, 0, -0.03, 0.15), (0, 0, 0.09, 0.105), (0.02, 0.01, 0.3, 0.08), (-0.02, 0.0, 0.55, 0.075), (0.0, 0.0, 0.75, 0.06), (0.05, 0.03, 1.0, 0.038), (0.03, 0.05, 1.3, 0.02), (0.07, 0.06, 1.5, 0.006)], 10, 2, grey, ridges=4, knots=0.35, moss=700)
    for i in range(7):
        a = math.tau * (i + luck.uniform(-0.25, 0.25)) / 7
        far = luck.uniform(0.24, 0.34)
        wood(p, [(math.cos(a) * 0.04, math.sin(a) * 0.04, 0.22, 0.045), (math.cos(a) * 0.12, math.sin(a) * 0.12, 0.09, 0.045), (math.cos(a + 0.2) * far * 0.65, math.sin(a + 0.2) * far * 0.65, 0.02, 0.03), (math.cos(a + 0.35) * far, math.sin(a + 0.35) * far, -0.03, 0.012)], 6, 2, grey, knots=0.25, moss=700)
    # Branches: where each leaves the trunk, how far it goes, which way, and how high its tip is.
    for z, a, far, high, r in ((0.6, -0.5, 0.42, 0.98, 0.042), (0.66, 1.3, 0.4, 1.08, 0.04), (0.56, 2.7, 0.42, 0.92, 0.042), (0.72, 4.1, 0.4, 1.12, 0.038), (0.9, 0.4, 0.33, 1.32, 0.028), (0.95, 3.3, 0.33, 1.36, 0.028), (1.05, 5.2, 0.25, 1.42, 0.022)):
        c, s = math.cos(a), math.sin(a)
        rise = high - z
        points = [(c * 0.02, s * 0.02, z - 0.04, r), (c * far * 0.35, s * far * 0.35, z + rise * 0.28, r * 0.78), (c * far * 0.72 - s * 0.03, s * far * 0.72 + c * 0.03, z + rise * 0.5, r * 0.52), (c * far, s * far, high, r * 0.14)]
        wood(p, points, 6, 2, grey, knots=0.3)
        line = curve(points, 6)
        for t, turn, long in ((8, 0.9, 0.17), (11, -0.8, 0.14), (14, 0.7, 0.1)):      # Twigs.
            at = line[t].to_3d()
            b = a + turn
            tip = at + Vector((math.cos(b) * long, math.sin(b) * long, long * luck.uniform(0.3, 0.9)))
            wood(p, [(*at, r * 0.36), (*(at.lerp(tip, 0.55) + Vector((0, 0, -0.015))), r * 0.24), (*tip, 0.003)], 4, 1, grey, knots=0.1)
        for t in range(4, 18):
            at = line[t].to_3d()
            for _ in range(1 + (t % 3 > 0)):
                beard(p, at + Vector((luck.uniform(-0.012, 0.012), luck.uniform(-0.012, 0.012), -line[t].w * 0.5)), luck.uniform(0.1, 0.34) * (1.1 if t % 4 else 0.55), luck)
    for x, y in ((0.2, -0.12), (-0.18, 0.14), (0.02, 0.25)):
        tuft(p, (x, y, 0), 6, (0.08, 0.14), luck, mats=("leaf_dark", "leaf_palm"))


# ---- The bog: scrub ----

@model("prop_scrub_bulrushes")
def bulrushes(m):
    # Bulrushes, with their feet in something that isn't quite water.
    p = m.root
    luck = Random(211)
    for x, y, n, long in ((0.0, 0.03, 24, (0.27, 0.4)), (0.21, -0.12, 20, (0.24, 0.36)), (-0.17, -0.16, 20, (0.24, 0.36)), (-0.21, 0.17, 20, (0.22, 0.34)), (0.17, 0.2, 19, (0.24, 0.35)), (0.02, -0.29, 14, (0.16, 0.27)), (0.33, 0.05, 13, (0.15, 0.25)), (-0.33, 0.0, 13, (0.15, 0.25)), (0.0, 0.31, 13, (0.15, 0.25))):
        tuft(p, (x, y, 0), n, long, luck, 0.026, (0.06, 0.62), ("leaf", "leaf_palm"), 0.6, 0.06)
    for x, y, z, a in ((0.02, 0.03, 0.41, 0.4), (-0.04, 0.07, 0.37, 2.0), (0.05, -0.02, 0.35, 5.6), (0.22, -0.1, 0.39, 5.8), (0.18, -0.16, 0.33, 4.6), (-0.17, -0.14, 0.4, 3.6), (-0.13, -0.2, 0.34, 4.9), (-0.2, 0.18, 0.38, 2.4), (-0.25, 0.14, 0.32, 3.2), (0.17, 0.22, 0.39, 1.2), (0.21, 0.17, 0.33, 0.3), (0.02, -0.28, 0.32, 4.8)):
        foot, tip = Vector((x, y, -0.01)), Vector((x + math.cos(a) * 0.05, y + math.sin(a) * 0.05, z))
        p.rod(foot, tip, 0.006, "leaf_palm", seg=4)
        p.limb(foot.lerp(tip, 0.7), foot.lerp(tip, 0.91), 0.021, "leather", seg=7)


@model("prop_scrub_violet_fern")
def violet_fern(m):
    # A fern that took to the poison, and went the colour of it.
    p = m.root
    luck = Random(212)
    for count, far, high, start, size in ((12, 0.42, 0.13, 0.2, 0.11), (10, 0.38, 0.27, 0.5, 0.105), (8, 0.27, 0.39, 0.1, 0.075)):
        for i in range(count):
            a = start + math.tau * (i + luck.uniform(-0.2, 0.2)) / count
            frond(p, (0, 0, 0.01), a, far * luck.uniform(0.9, 1.05), high * luck.uniform(0.88, 1.08), size, luck, 14, ("leaf_violet", "leaf_violet" if count == 12 else "leaf_heather"))


# ---- The bog: what nothing can pass ----

@model("prop_rock_acid_drums")
def acid_drums(m):
    # Somebody's idea of getting rid of it.
    p = m.root
    luck = Random(221)
    r, high = 0.165, 0.42

    def drum(q, mat="rust", sign=None, open_=False):
        q.lathe([(0, 0), (r * 0.98, 0), (r * 1.03, 0.012), (r, 0.024), (r, 0.13), (r * 1.06, 0.143), (r, 0.156), (r, 0.264), (r * 1.06, 0.277), (r, 0.29), (r, 0.396), (r * 1.03, 0.408), (r * 0.98, high), (r * 0.9, high), (r * 0.88, high - 0.018), (0, high - 0.018)], mat=mat, seg=15)
        if open_:
            q.cyl(r * 0.86, 0.012, (0, 0, high - 0.012), mat="acid", seg=16, bevel=0)
        else:
            q.cyl(0.026, 0.02, (r * 0.55, 0, high - 0.01), mat="steel_dark", seg=8)
            q.cyl(0.015, 0.018, (-r * 0.6, 0.02, high - 0.01), mat="steel_dark", seg=7, bevel=0)
        if sign is not None:      # A yellow diamond, with a drop on it.
            a = math.radians(sign)
            q._placed(lambda s: (s.box((0.012, 0.105, 0.105), (r + 0.001, 0, 0), (45, 0, 0), mat="yellow", bevel=0), s.slab([(-0.022, -0.02), (0, -0.032), (0.022, -0.02), (0.02, 0.002), (0, 0.04), (-0.02, 0.002)], 0.012, (r + 0.004, 0, 0), plane="yz", mat="black", bevel=0)), Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0, 0, 0.21)))

    def runs(q, spots, top=0.42):
        # Acid down its side: where round it, how long and how wide each is.
        for a, long, wide in spots:
            a = math.radians(a)
            drip(q, (math.cos(a) * r * 1.02, math.sin(a) * r * 1.02, top), long, wide * 1.15, "acid")
    # Three stand, one has got on top of them, and one is lying down.
    p._placed(lambda q: (drum(q, "rust", -20), runs(q, ((-62, 0.2, 0.013), (-48, 0.33, 0.018), (-35, 0.12, 0.011)))), placed((0.1, 0.24, -0.01), (0, 0, -40)))
    p._placed(lambda q: (drum(q, "bog_purple", 0), runs(q, ((40, 0.25, 0.014), (-70, 0.3, 0.015), (-58, 0.14, 0.011)))), placed((-0.25, 0.02, -0.012), (1, -2, -62)))
    p._placed(lambda q: drum(q, "rust", None), placed((-0.13, 0.29, -0.02), (-3, 0, 100)) @ Matrix.Scale(0.98, 4))
    p._placed(lambda q: (drum(q, "rust", 8, True), runs(q, ((-60, 0.3, 0.02), (-42, 0.16, 0.014), (-25, 0.22, 0.016), (60, 0.2, 0.017), (150, 0.26, 0.018), (165, 0.14, 0.013), (-120, 0.2, 0.016)))), placed((-0.07, 0.15, 0.4), (-3, 4, -40)))
    fallen = placed((0.12, -0.16, 0.158), (0, 90, -52)) @ Matrix.Translation((0, 0, -0.2))
    p._placed(lambda q: (drum(q, "works_red", None), q.cyl(r * 0.8, 0.012, (0, 0, high - 0.014), mat="rust_dark", seg=14, bevel=0)), fallen)
    # What has come out of the one on its side.
    mouth = fallen @ Vector((r * 0.45, 0, high - 0.005))
    p.cyl(0.036, 0.03, fallen @ Vector((r * 0.45, 0, high - 0.012)), axis=fallen.to_3x3() @ UP, mat="black", seg=9, bevel=0)
    way = (fallen.to_3x3() @ UP).normalized()
    p.pipe([mouth - way * 0.03, mouth + way * 0.03 - UP * 0.005, mouth + way * 0.06 - UP * 0.05, mouth + way * 0.065 - UP * 0.12], 0.026, "acid", 8, 3, r2=0.034)
    end = mouth + way * 0.05
    puddle(p, (end.x - 0.0, end.y + 0.02), (0.2, 0.13), "acid", luck, 0.014, 22, 0.4)
    puddle(p, (0.31, 0.02), (0.13, 0.15), "acid", luck, 0.011)
    puddle(p, (-0.27, -0.2), (0.15, 0.13), "acid", luck, 0.012)
    puddle(p, (-0.05, -0.06), (0.4, 0.36), "bog_purple", luck, 0.007, 24)
    for x, y, z, big in ((end.x + 0.05, end.y + 0.05, 0.014, 0.022), (end.x - 0.09, end.y + 0.04, 0.014, 0.017), (0.33, 0.05, 0.012, 0.018), (-0.3, -0.22, 0.012, 0.02), (-0.24, -0.17, 0.012, 0.012)):      # Bubbles.
        p.dome(big, (x, y, z - 0.004), mat="acid", seg=8)
    for x, y, a, tall in ((-0.38, 0.28, 0, 0.1), (0.38, 0.34, 0, 0.12)):
        toadstool(p, placed((x, y, 0)), tall, 0.05, 0.045, "fungus", "fungus_pale", "bog_purple", luck, 9, 3, 0, None, 0.85, 0.16, (0.01, 0.0), 0)
    for x, y in ((0.4, 0.2), (-0.42, 0.14), (-0.02, 0.45), (-0.4, -0.05), (0.02, -0.42)):
        tuft(p, (x, y, 0), 6, (0.09, 0.16), luck, mats=("leaf_dark", "leaf_palm"))
    grow(p, 0.98)


@model("prop_rock_drain_pipe")
def drain_pipe(m):
    # The end of a great drain. Whatever came down it hasn't finished coming.
    p = m.root
    luck = Random(222)
    cols, seg, long, r, wall = 9, 22, 0.82, 0.33, 0.06
    base = placed((-0.055, 0.02, 0.29), (0, 4, 0))

    def gone(i, k):
        if not 0 <= i < cols:
            return True
        k %= seg
        up = k - seg / 4      # 0 is the very top.
        return (abs(up + 1 - (i - 4) * 0.7) < (0.4, 1.6, 2.6, 2.1, 1.2)[i - 2] if 2 <= i <= 6 else False) or (i == 0 and k in (3, 4, 5, 6, 7)) or (i == 1 and k in (5, 6)) or (i == cols - 1 and k in (0, 1, 2))
    verts, faces, inner, index = [], [], [], {}

    def spot(i, k, s):
        k %= seg
        if (i, k, s) not in index:
            a = math.tau * k / seg
            way = Vector((0, math.cos(a), math.sin(a)))
            edge = gone(i, k) + gone(i - 1, k) + gone(i, k - 1) + gone(i - 1, k - 1)
            x = -long / 2 + long * i / cols + (luck.uniform(-0.03, 0.03) if 0 < edge < 4 and 0 < i < cols else 0)
            q = Vector((x, 0, 0)) + way * (r - (0 if s else wall))
            index[i, k, s] = len(verts)
            verts.append(q + way * 0.02 * noise.noise(q * 6))
        return index[i, k, s]
    for i in range(cols):
        for k in range(seg):
            if gone(i, k):
                continue
            loop = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
            faces.append([spot(*q, 1) for q in loop])
            inner.append(len(faces))
            faces.append([spot(*q, 0) for q in reversed(loop)])
            for (u, v), (di, dk) in zip(zip(loop, loop[1:] + loop[:1]), ((-1, 0), (0, 1), (1, 0), (0, -1))):
                if gone(i + di, k + dk):
                    faces.append([spot(*v, 1), spot(*u, 1), spot(*u, 0), spot(*v, 0)])
    first = len(p.faces)
    p._solid(verts, faces, (0, 0, 0), (0, 0, 0), "concrete", 0, base)
    for i in inner:
        p.mats[first + i] = "stone"
    # The collar at its mouth, and a joint at the back.
    for x, wide, out in ((long / 2 - 0.05, 0.1, 0.032), (-long / 2 + 0.27, 0.035, 0.014)):
        turn = [(r - 0.02, -wide / 2), (r + out, -wide / 2 + 0.008), (r + out, wide / 2 - 0.008), (r - 0.02, wide / 2)]
        if wide > 0.05:
            p._placed(lambda q: q.lathe(turn + [turn[0]], (x, 0, 0), axis="x", mat="concrete", seg=22, bevel=0.006), base)
    # Rods that stick out where it broke.
    for x, a, way in ((-0.03, 131, -1), (0.06, 134, -1), (-0.12, 100, -1), (-0.03, 34, 1), (0.05, 50, 1), (0.13, 66, 1)):
        spots = [Vector((x + 0.1 * g, math.cos(math.radians(a + way * g * 100)) * (r - 0.03 + f), math.sin(math.radians(a + way * g * 100)) * (r - 0.03 + f))) for f, g in ((0, 0), (0.005, 0.12), (0.03, luck.uniform(0.18, 0.26)))]
        p.pipe([base @ q for q in spots], 0.011, "rust_dark", 5, 2)
    overgrow(p, first, 700, luck, (0.03, 0.055), 0.35, ("moss", "leaf_palm"), 0.68, 5)
    # Sludge: along the bottom of it, over the lip and out.
    p._placed(lambda q: q.hull([(x, y, z) for x in (-0.4, 0.38) for y, z in ((-0.18, -0.2), (0.18, -0.2), (-0.1, -0.255), (0.1, -0.255))], mat="toad_dark", bevel=0), base)
    flow(p, [(0.16, 0.07, 0.17, 0.02), (0.27, 0.088, 0.19, 0.02), (0.35, 0.082, 0.2, 0.015), (0.41, 0.062, 0.22, 0.0), (0.455, 0.042, 0.235, -0.015), (0.49, 0.02, 0.22, -0.02), (0.505, 0.0, 0.17, -0.02)], "toad_dark", 11, 0.026)
    flow(p, [(0.1, 0.092, 0.04, 0.06), (0.2, 0.1, 0.05, 0.03), (0.29, 0.107, 0.045, 0.0), (0.36, 0.098, 0.05, -0.03), (0.42, 0.078, 0.06, -0.035), (0.465, 0.056, 0.075, -0.05), (0.5, 0.03, 0.06, -0.06)], "acid", 5, 0.02)
    for x, y, z, big in ((0.33, 0.1, 0.085, 0.022), (0.38, 0.13, 0.066, 0.015), (0.4, -0.13, 0.055, 0.02), (0.3, -0.1, 0.085, 0.016)):      # It bubbles.
        p.dome(big, (x, y, z), mat="toad", seg=8)
    # Lumps of it, and stones that keep it from rolling.
    for x, y, z, big, mat in ((-0.2, -0.32, 0.04, 0.13, "concrete"), (0.12, -0.35, 0.03, 0.11, "stone"), (-0.36, -0.2, 0.05, 0.13, "stone"), (-0.1, 0.36, 0.04, 0.12, "concrete"), (0.2, 0.35, 0.04, 0.12, "stone"), (-0.34, 0.3, 0.03, 0.12, "stone"), (-0.02, -0.43, 0.0, 0.06, "concrete")):
        boulder(p, (x, y, z), (big, big * 0.85, big * 0.75), luck, mat, 12, 0.01, (0, 0, luck.uniform(0, 180)))
    p._placed(lambda q: q.slab([(-0.12, -0.08), (0.06, -0.1), (0.13, 0.02), (0.03, 0.1), (-0.1, 0.07)], 0.055, mat="concrete", bevel=0.01), placed((0.28, -0.38, 0.06), (32, 12, 20)))
    leaves(p, [(-0.29, 0.05, 0.58, 0.15, 0.14, 0.045), (0.235, 0.02, 0.62, 0.11, 0.13, 0.04)], 120, long=(0.035, 0.06), wide=0.8, mats=("moss", "leaf_palm"), seed=8, light=0.25, hang=0.6, lift=0.35, below=0)
    for y, long_ in ((-0.17, 0.12), (0.1, 0.16), (0.22, 0.1), (-0.05, 0.07)):
        a = math.asin(max(-1, min(1, y / r)))
        strand(p, base @ Vector((long / 2 + 0.008, y, math.cos(a) * (r + 0.02))), long_, (1, 0, 0), luck, (0.035, 0.05), ("moss", "leaf_palm"))
    for x, y in ((0.42, -0.33), (-0.44, -0.05), (0.0, 0.43), (-0.2, -0.45), (0.4, 0.34), (-0.42, 0.2)):
        tuft(p, (x, y, 0), 7, (0.1, 0.18), luck, mats=("leaf_dark", "leaf_palm"))
    grow(p, 0.97)


def bracket(p, at, way, r, luck, mat="fungus", rim="fungus_pale"):
    """A shelf of fungus. `way` is out of what it grows on."""
    way = Vector((way[0], way[1], 0)).normalized()
    side = Vector((-way.y, way.x, 0))
    base = Matrix((way, side, UP)).transposed().to_4x4()
    base.translation = Vector(at)

    def shelf(q):
        n = 9
        line = [(math.cos(math.pi * (i / (n - 1) - 0.5)) * r * 0.95 * (1 + 0.06 * (i % 2)), math.sin(math.pi * (i / (n - 1) - 0.5)) * r * 1.05) for i in range(n)]
        verts = [(-r * 0.5, 0, r * 0.12), (-r * 0.5, 0, -r * 0.5)] + [(x, y, 0.0) for x, y in line] + [(x * 0.87, y * 0.88, r * 0.13) for x, y in line] + [(x * 0.8, y * 0.8, -r * 0.1) for x, y in line]
        faces, mats = [], []
        for i in range(n - 1):
            a, b = 2 + i, 3 + i
            faces += [(0, a + n, b + n), (a, b, b + n, a + n), (b, a, a + 2 * n, b + 2 * n), (1, b + 2 * n, a + 2 * n)]
            mats += [mat, rim, "bog_purple", "bog_purple"]
        a, b = 2, 1 + n
        faces += [(0, 1, a + 2 * n, a, a + n), (0, b + n, b, b + 2 * n, 1)]
        mats += [mat, mat]
        first = len(q.faces)
        q._solid(verts, faces, (0, 0, 0), (0, 0, 0), mat, 0)
        q.mats[first:] = mats
    p._placed(shelf, base @ Matrix.Rotation(math.radians(luck.uniform(-8, 8)), 4, "X") @ Matrix.Rotation(math.radians(luck.uniform(-6, 10)), 4, "Y"))


@model("prop_rock_mossy_stone")
def mossy_stone(m):
    # A standing boulder in a coat of moss, with purple shelves down its sides.
    p = m.root
    luck = Random(223)
    menhir(p, (0.7, 0.62, 0.92), luck, placed((-0.02, 0.03, -0.03), (3, -4, 20)), "stone", sides=9, bevel=0.016, widths=(0.88, 1.0, 0.97, 0.86, 0.66, 0.36))
    for x, y, z, r, mat in ((0.26, -0.24, 0.1, 0.19, "stone"), (-0.27, -0.25, 0.08, 0.18, "rock"), (0.3, 0.2, 0.07, 0.17, "stone"), (-0.3, 0.24, 0.09, 0.18, "stone"), (0.0, -0.38, 0.03, 0.1, "rock"), (0.41, -0.02, 0.02, 0.09, "stone"), (-0.43, 0.02, 0.02, 0.08, "rock")):
        boulder(p, (x, y, z), (r, r * 0.95, r * 0.9), luck, mat, 13, 0.012, (0, 0, luck.uniform(0, 180)))
    tree = BVHTree.FromPolygons(p.verts, p.faces)

    def on(a, z, off=0.0):
        """Where the outside is, at an angle and a height."""
        way = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        hit = tree.ray_cast(Vector((-0.02, 0.03, z)) + way * 2, -way)
        return hit[0] + way * off, way
    overgrow(p, 0, 1100, luck, (0.03, 0.055), 0.2, ("moss", "leaf_palm"), 0.6, 5)
    for a, z, r in ((-28, 0.36, 0.12), (-20, 0.47, 0.1), (-34, 0.57, 0.08), (-24, 0.66, 0.055), (-112, 0.42, 0.115), (-120, 0.53, 0.09), (-106, 0.62, 0.065), (62, 0.34, 0.11), (70, 0.45, 0.09), (58, 0.54, 0.065), (152, 0.4, 0.115), (160, 0.51, 0.095), (147, 0.61, 0.07), (205, 0.3, 0.09), (212, 0.38, 0.065)):
        at, way = on(a, z, -0.012)
        bracket(p, at, way, r * 1.25, luck)
    # A cap of moss that runs down in tongues.
    leaves(p, [(-0.02, 0.03, 0.82, 0.19, 0.18, 0.085), (0.1, -0.07, 0.74, 0.14, 0.13, 0.09), (-0.15, 0.06, 0.73, 0.13, 0.14, 0.09), (0.05, 0.16, 0.72, 0.13, 0.1, 0.09)], 300, long=(0.035, 0.06), wide=0.8, mats=("moss", "leaf_palm"), seed=9, light=0.3, hang=0.7, lift=0.3, below=0.3)
    for a, z, long in ((-75, 0.74, 0.3), (-60, 0.74, 0.2), (-88, 0.76, 0.18), (15, 0.74, 0.26), (30, 0.72, 0.18), (105, 0.74, 0.3), (120, 0.74, 0.18), (185, 0.72, 0.22), (-150, 0.72, 0.26)):
        at, way = on(a, z, 0.012)
        strand(p, at, long, way + UP * 0.2, luck, (0.045, 0.065), ("moss", "leaf_palm"), 0.4, 0.6)
    for x, y in ((0.16, -0.42), (-0.4, -0.12), (0.44, 0.1), (0.1, 0.42), (-0.42, 0.36)):
        tuft(p, (x, y, 0), 6, (0.08, 0.15), luck, mats=("leaf_dark", "leaf_palm"))
    grow(p, 0.97)


@model("prop_glow_caps")
def glow_caps(m):
    # Four tiny toadstools that light their own way.
    p = m.root
    luck = Random(231)
    for x, y, high, r, bend in ((0.0, 0.0, 0.105, 0.045, (0.008, -0.004)), (0.07, 0.035, 0.065, 0.032, (0.012, 0.004)), (-0.06, 0.04, 0.075, 0.034, (-0.012, 0.004)), (0.015, -0.07, 0.045, 0.026, (0.002, -0.01))):
        def one(q):
            t = r * 0.24
            q.pipe([(0, 0, -0.01), (bend[0] * 0.3, bend[1] * 0.3, high * 0.5), (bend[0], bend[1], high + r * 0.3)], t * 1.2, "fungus_pale", 5, 1, r2=t * 0.8)
            q.lathe([(0, high + r * 0.12), (r * 0.9, high - r * 0.14), (r, high), (r * 0.8, high + r * 0.5), (r * 0.42, high + r * 0.82), (0, high + r * 0.92)], (bend[0], bend[1], 0), mat="glow_fungus", seg=8)
        p._placed(one, placed((x, y, 0)))
    tuft(p, (-0.02, 0.05, 0), 5, (0.04, 0.065), luck, 0.012, mats=("leaf_dark", "leaf_palm"))


# ---- The moor: trees ----

@model("prop_tree_pole")
def pole(m):
    # A power pole that's leaning into it. The wires let go first.
    p = m.root
    luck = Random(301)
    base = placed((-0.02, 0.12, 0), (9.5, 5, 0))

    def post(q):
        wood(q, [(0, 0, -0.05, 0.056), (0, 0, 0.1, 0.05), (0.004, 0, 0.7, 0.045), (0, 0.003, 1.2, 0.04), (0, 0, 1.52, 0.037)], 9, 2, "wood_dark", knots=0.14)
        q.cyl(0.043, 0.02, (0, 0, 1.52), (0, 14, 0), mat="iron", seg=9)
        for z, half, tilt in ((1.38, 0.33, 7), (1.13, 0.26, -5)):
            t = math.radians(tilt)
            q.box((0.05, half * 2, 0.056), (0.048, 0, z), (tilt, 0, 0), mat="wood", bevel=0.007)
            q.cyl(0.014, 0.12, (0.045, 0, z), axis="x", mat="steel_dark", seg=6, bevel=0)
            for s in (-1, 1):
                q.beam((0.05, s * half * 0.55 * math.cos(t), z + s * half * 0.55 * math.sin(t)), (0.035, 0, z - 0.14), (0.014, 0.01), "iron", 0)
                for far in ((0.88, 0.5) if half > 0.3 else (0.85,)):
                    y = s * half * far
                    if (z, s, far) == (1.38, 1, 0.5):
                        continue      # One's gone.
                    at = (0.048, y * math.cos(t), z + y * math.sin(t))
                    q.lathe([(0, 0.02), (0.012, 0.02), (0.012, 0.045), (0.03, 0.047), (0.03, 0.06), (0.017, 0.066), (0.026, 0.07), (0.026, 0.082), (0.016, 0.09), (0.02, 0.1), (0.012, 0.112), (0, 0.112)], at, (tilt, 0, 0), mat="teal" if s < 0 else "white", seg=8)
        # A box that hummed, and steps for whoever came to mend it.
        q.box((0.1, 0.12, 0.15), (-0.07, 0, 0.93), mat="works_grey", bevel=0.01)
        q.box((0.11, 0.13, 0.016), (-0.07, 0, 1.01), mat="steel_dark", bevel=0.004)
        for z in (0.88, 0.93, 0.98):
            q.box((0.012, 0.09, 0.012), (-0.122, 0, z), mat="steel_dark", bevel=0)
        for i in range(5):
            s = 1 if i % 2 else -1
            q.rod((0, s * 0.03, 0.42 + i * 0.09), (0, s * 0.095, 0.43 + i * 0.09), 0.008, "iron", seg=5)
        # A yellow plate, that says what would happen in a picture.
        q.slab([(-0.045, -0.04), (0.045, -0.04), (0, 0.045)], 0.01, (0.052, 0, 0.62), plane="yz", mat="yellow", bevel=0)
        q.slab([(0.006, 0.024), (-0.012, -0.005), (-0.001, -0.005), (-0.006, -0.028), (0.012, 0.002), (0.001, 0.002)], 0.012, (0.0535, 0, 0.612), plane="yz", mat="black", bevel=0)
        q.ring(0.05, 0.009, (0, 0, 0.3), mat="iron", seg=10, sides=5)
        q.ring(0.049, 0.009, (0, 0, 0.36), mat="iron", seg=10, sides=5)
    p._placed(post, base)
    # The wires. Two hang nearly to the ground, and two only got this far.
    for y, z, way, down in ((-0.3, 1.45, (0.1, -0.05), 1.15), (0.29, 1.51, (0.06, 0.05), 0.75), (-0.165, 1.46, (-0.13, -0.05), 0.62), (-0.22, 1.21, (0.12, -0.08), 0.55), (0.22, 1.18, (-0.1, 0.05), 0.9)):
        top = base @ Vector((0.048, y, z))
        spots = [top, top + Vector((way[0] * 0.6, way[1] * 0.6, -down * 0.12)), top + Vector((way[0] * 1.1, way[1], -down * 0.45)), top + Vector((way[0] * 0.8, way[1] * 1.2, -down * 0.8)), top + Vector((way[0] * 1.3, way[1] * 1.6, -down))]
        p.pipe(spots, 0.0085, "black", 5, 3)
        p.ball(0.015, top - UP * 0.005, mat="steel", seg=6)
    # Heather and stones wedged at its foot.
    for x, y, r in ((0.08, -0.02, 0.09), (-0.1, 0.04, 0.085), (0.0, 0.2, 0.09), (-0.04, -0.06, 0.07)):
        boulder(p, (x, y + 0.05, 0.01), (r, r * 0.9, r * 0.7), luck, "moor_stone", 11, 0.007)
    for x, y in ((0.13, 0.12), (-0.13, 0.15), (0.03, -0.09)):
        for i in range(9):
            a = i * 2.4
            sprig(p, (x + math.cos(a) * 0.02, y + math.sin(a) * 0.02, 0), (math.cos(a) * 0.5, math.sin(a) * 0.5, 1), luck.uniform(0.1, 0.16), 0.028, "leaf_dark", "leaf_heather", luck)
    tuft(p, (0.12, 0.0, 0), 7, (0.09, 0.16), luck, mats=("leaf_moor", "leaf_straw"))


@model("prop_tree_wind_tree")
def wind_tree(m):
    # It has leaned away from the wind for so long that it can't stand up straight now.
    p = m.root
    luck = Random(302)
    wood(p, [(-0.24, 0, -0.03, 0.14), (-0.25, 0, 0.09, 0.1), (-0.27, 0.01, 0.28, 0.077), (-0.2, 0.02, 0.5, 0.072), (-0.06, 0.0, 0.7, 0.064), (0.1, -0.02, 0.82, 0.045), (0.26, 0.0, 0.88, 0.022)], 10, 2, "bark", ridges=4, knots=0.35, twist=4)
    roots(p, 7, 0.12, 0.27, 0.19, seed=4, at=(-0.24, 0))
    foot = (-0.16, 0.01, 0.58)
    tips = [(0.24, 0.2, 0.92), (0.24, -0.22, 0.86), (0.05, 0.14, 1.12), (0.08, -0.14, 1.16), (0.36, 0.0, 1.02), (0.3, 0.1, 0.72)]
    limbs(p, tips, foot, 0.045, low=0.75, bow=0.4)
    clumps = [(-0.02, 0.1, 1.1, 0.17, 0.15, 0.11), (-0.0, -0.12, 1.13, 0.18, 0.16, 0.11), (0.17, 0.0, 1.17, 0.21, 0.17, 0.1), (0.18, 0.2, 0.97, 0.2, 0.15, 0.1), (0.17, -0.22, 0.95, 0.2, 0.15, 0.1), (0.3, 0.0, 1.0, 0.18, 0.17, 0.1), (0.29, 0.1, 0.8, 0.14, 0.12, 0.075), (0.1, 0.0, 1.02, 0.2, 0.2, 0.12)]
    blown(p, clumps, 1150, (1, 0, -0.12), luck)
    for i in range(22):      # Bare twigs, streaming out in front.
        x, y, z, rx, ry, rz = luck.choice(clumps[2:7])
        a = luck.uniform(-0.9, 0.9)
        at = Vector((x + rx * 0.7 * math.cos(a), y + ry * 0.85 * math.sin(a), z + luck.uniform(-0.4, 0.8) * rz))
        far = min(luck.uniform(0.1, 0.19), 0.5 - at.x)
        wood(p, [(*at, 0.009), (at.x + far * 0.5, at.y + a * 0.03, at.z + 0.025, 0.007), (at.x + far, at.y + a * 0.05, at.z + luck.uniform(-0.03, 0.03), 0.002)], 4, 2, "bark", knots=0)
    # Dead snags on the side the wind comes from.
    for z, y, high in ((0.42, 0.05, 0.6), (0.62, -0.05, 0.84), (0.72, 0.03, 0.95)):
        x = -0.24 + max(0, z - 0.4) * 0.45
        wood(p, [(x, y * 0.4, z, 0.024), (x - 0.07, y, z + 0.07, 0.017), (x - 0.055, y * 1.6, high, 0.004)], 5, 2, "bark", knots=0.2)
    for x, y, r in ((-0.36, -0.12, 0.07), (-0.1, 0.13, 0.08), (-0.08, -0.13, 0.06)):
        boulder(p, (x, y, 0.01), (r, r * 0.9, r * 0.7), luck, "moor_stone", 10, 0.006)
    for x, y in ((-0.05, 0.03), (-0.38, 0.1), (-0.2, -0.2)):
        for i in range(9):
            a = i * 2.4
            sprig(p, (x + math.cos(a) * 0.02, y + math.sin(a) * 0.02, 0), (math.cos(a) * 0.5 + 0.35, math.sin(a) * 0.5, 1), luck.uniform(0.09, 0.14), 0.026, "leaf_dark", "leaf_heather", luck)
    p.verts = [v - Vector((0.05, 0, 0)) for v in p.verts]


@model("prop_tree_small_pylon")
def small_pylon(m):
    # A slim lattice pylon, the last of its line.
    p = m.root
    luck = Random(303)
    base = placed((0, 0, 0), (-3, 3, 0))

    def lattice(q):
        def half(z):
            return 0.175 - 0.125 * min(z / 1.0, 1) - 0.02 * max(z - 1.0, 0) / 0.5
        levels = [-0.03, 0.27, 0.52, 0.74, 0.92, 1.08, 1.25, 1.42]
        corners = ((1, 1), (-1, 1), (-1, -1), (1, -1))
        for low, high in zip(levels, levels[1:]):
            a, b = half(low), half(high)
            for x, y in corners:
                q.beam((x * a, y * a, low), (x * b, y * b, high), (0.026, 0.026) if low < 0.9 else (0.021, 0.021), "works_grey", 0)
            for i in range(4):
                (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 4]
                if (low, i) not in ((0.27, 3), (0.74, 0)):      # Somebody has had these away.
                    q.beam((x0 * a, y0 * a, low), (x1 * b, y1 * b, high), (0.014, 0.014), "rust", 0)
                if low < 1.0:
                    q.beam((x1 * a, y1 * a, low), (x0 * b, y0 * b, high), (0.014, 0.014), "rust", 0)
                q.beam((x0 * b, y0 * b, high), (x1 * b, y1 * b, high), (0.016, 0.016), "works_grey", 0)
        q.hull([(x * 0.036, y * 0.036, 1.41) for x, y in corners] + [(0, 0, 1.58)], mat="works_grey", bevel=0.003)
        q.ball(0.02, (0, 0, 1.58), mat="glow_red", seg=8)
        for z, far in ((0.98, 0.33), (1.17, 0.4), (1.36, 0.27)):
            for s in (-1, 1):
                w = half(z)
                drop = -0.09 if (z, s) == (1.17, 1) else 0
                tip = (0, s * far, z + 0.02 + drop)
                for x in (-1, 1):
                    q.beam((x * w, s * w * 0.8, z), tip, (0.016, 0.016), "works_grey", 0)
                    q.beam((x * w, s * w * 0.8, z + 0.11), tip, (0.014, 0.014), "works_grey", 0)
                    q.beam((x * w * 0.55, s * (w + (far - w) * 0.45), z + 0.06 + drop * 0.45), (x * w * 0.55, s * (w + (far - w) * 0.45), z + 0.008 + drop * 0.45), (0.01, 0.01), "rust", 0)
                if (z, s) != (0.98, -1):      # The discs the wires hung from.
                    q.rod((0, s * far, z + 0.02 + drop), (0, s * far, z - 0.12 + drop), 0.006, "dark", seg=5)
                    for i in range(3):
                        q.cyl(0.026, 0.017, (0, s * far, z - 0.025 - i * 0.032 + drop), mat="teal", r2=0.013, seg=8, bevel=0)
        # A plate that warns people off, and spikes for those who can't take a hint.
        q._placed(lambda t: (t.box((0.01, 0.12, 0.09), mat="yellow", bevel=0), t.slab([(0.01, 0.034), (-0.018, -0.006), (-0.002, -0.006), (-0.01, -0.036), (0.018, 0.004), (0.002, 0.004)], 0.012, (0.002, 0, 0), plane="yz", mat="black", bevel=0)), placed((half(0.42) + 0.012, 0.0, 0.43), (6, -7, 0)))
        for i in range(12):
            a = math.tau * i / 12
            c, s = math.cos(a), math.sin(a)
            big = 1 / max(abs(c), abs(s))
            q.rod((c * big * 0.112, s * big * 0.112, 0.6), (c * big * 0.16, s * big * 0.16, 0.57), 0.006, "rust_dark", 0.002, seg=4)
    p._placed(lattice, base)
    for (y, z), way, down in (((0.4, 0.97), (0.08, 0.04), 0.8), ((-0.4, 1.05), (-0.09, -0.03), 0.55), ((-0.27, 1.24), (0.1, -0.05), 0.95)):
        top = base @ Vector((0, y, z))
        p.pipe([top, top + Vector((way[0] * 0.7, way[1] * 0.6, -down * 0.25)), top + Vector((way[0] * 0.6, way[1], -down * 0.65)), top + Vector((way[0] * 1.3, way[1] * 1.4, -down))], 0.008, "black", 5, 3)
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((0.1, 0.1, 0.09), (x * 0.176, y * 0.176, 0.015), (0, 0, luck.uniform(-6, 6)), mat="concrete", bevel=0.01, taper=(0.75, 0.75))
    for i in range(46):      # Something green has got a good way up one leg.
        t = luck.random() ** 1.5
        spot = base @ Vector((0.175 - 0.1 * t, -0.175 + 0.1 * t, 0.7 * t))
        way = Vector((luck.uniform(-1, 1), luck.uniform(-1, 1), luck.uniform(-0.8, 0.3))).normalized()
        out = Vector((way.x + 0.5, way.y - 0.5, 0.4)).normalized()
        leaf(p, spot + way * 0.01, way, out, luck.uniform(0.04, 0.06), 0.036, luck.choice(("leaf", "leaf_dark", "leaf_light")), luck.random(), out)
    for x, y in ((0.0, 0.0), (0.2, 0.05), (-0.2, 0.08), (0.02, -0.2)):
        for i in range(8):
            a = i * 2.4
            sprig(p, (x + math.cos(a) * 0.02, y + math.sin(a) * 0.02, 0), (math.cos(a) * 0.5, math.sin(a) * 0.5, 1), luck.uniform(0.1, 0.17), 0.028, "leaf_dark", "leaf_heather", luck)


# ---- The moor: scrub ----

def skirt(crown, count, luck):
    """Spots on the ground round the foot of some cushions, and which way is out of each."""
    out = []
    for c in crown:
        for i in range(count):
            a = math.tau * (i + luck.uniform(-0.3, 0.3)) / count
            way = Vector((math.cos(a), math.sin(a), 0))
            at = Vector((c.at.x + way.x * c.r.x * 0.64, c.at.y + way.y * c.r.y * 0.64, -0.005 + 0.03 * (i % 2)))
            if not any(o is not c and (at.x - o.at.x) ** 2 / o.r.x ** 2 + (at.y - o.at.y) ** 2 / o.r.y ** 2 < 0.6 for o in crown):
                out.append((at, way))
    return out


def sprigs(p, clumps, count, long, wide, lows, highs, luck, up=0.9, core="leaf_dark", spill=0.35):
    """Covers low cushions with stiff twigs that point up and out."""
    leaves(p, clumps, 0, seed=3, mats=(core, core), core=0.7)
    crown = [Clump(c[:3], c[3:], i + 3) for i, c in enumerate(clumps)]
    area = [c.r.x * c.r.y for c in crown]
    for at, way in skirt(crown, 26, luck):
        sprig(p, at, way * 0.75 + UP * luck.uniform(0.5, 1.1), luck.uniform(*long) * 0.95, wide, luck.choice(lows), luck.choice(highs), luck)
    for c, each in zip(crown, area):
        for w in spread(round(2 * count * each / sum(area)), luck, 0.9):
            if w.z < -spill * 0.4:
                continue
            at = c.spot(w, 0.8)
            if any(o is not c and o.holds(at, 0.85) for o in crown):
                continue
            n = c.normal(w)
            way = n * 0.9 + UP * up + Vector((luck.gauss(0, 0.2), luck.gauss(0, 0.2), 0))
            sprig(p, at, way, luck.uniform(*long), wide * luck.uniform(0.85, 1.2), luck.choice(lows), luck.choice(highs), luck)


@model("prop_scrub_heather")
def heather(m):
    # A springy cushion of heather in flower.
    p = m.root
    luck = Random(311)
    clumps = [(0.19, -0.17, 0.07, 0.19, 0.18, 0.15), (-0.18, -0.19, 0.08, 0.19, 0.18, 0.15), (0.2, 0.17, 0.08, 0.18, 0.19, 0.15), (-0.2, 0.17, 0.07, 0.19, 0.19, 0.15), (0.0, 0.01, 0.13, 0.21, 0.2, 0.17)]
    sprigs(p, clumps, 500, (0.105, 0.17), 0.031, ("leaf_dark", "leaf_moor", "leaf"), ("leaf_heather", "leaf_heather", "leaf_heather", "leaf_violet"), luck)
    for x, y in ((0.36, 0.0), (-0.1, -0.38), (-0.37, -0.02), (0.05, 0.37)):
        tuft(p, (x, y, 0), 6, (0.1, 0.17), luck, mats=("leaf_moor", "leaf_straw"))


@model("prop_scrub_gorse")
def gorse(m):
    # Gorse: all spikes, and very pleased with its flowers.
    p = m.root
    luck = Random(312)
    clumps = [(0.17, -0.18, 0.1, 0.17, 0.16, 0.16), (-0.19, -0.14, 0.12, 0.17, 0.17, 0.18), (0.19, 0.17, 0.11, 0.16, 0.17, 0.17), (-0.14, 0.2, 0.09, 0.18, 0.16, 0.14), (0.02, 0.0, 0.17, 0.16, 0.16, 0.17)]
    leaves(p, clumps, 0, seed=3, mats=("leaf_dark", "leaf_dark"), core=0.62)
    crown = [Clump(c[:3], c[3:], i + 3) for i, c in enumerate(clumps)]

    def spike(at, n, way, flowers):
        way = way.normalized()
        long = luck.uniform(0.085, 0.15)
        side = way.orthogonal().normalized()
        light = (n + UP * 0.4).normalized()
        for s in (side, way.cross(side)):
            leaf(p, at, way, s, long, 0.03, "leaf_dark" if luck.random() < 0.6 else "leaf", luck.random(), light, fold=0.1, droop=0)
        for t in (0.6, 0.86)[:flowers]:      # Flowers sit along it.
            a = luck.random() * math.tau
            spot = at + way * long * t + (side * math.cos(a) + way.cross(side) * math.sin(a)) * 0.009
            bead(p, spot, luck.uniform(0.013, 0.019), "yellow")
    for c in crown:
        for w in spread(160, luck, 0.9):
            at = c.spot(w, 0.72)
            if w.z < -0.25 or any(o is not c and o.holds(at, 0.8) for o in crown):
                continue
            n = c.normal(w)
            spike(at, n, n + UP * 0.45 + Vector((luck.gauss(0, 0.3), luck.gauss(0, 0.3), luck.gauss(0, 0.2))), luck.choice((0, 0, 0, 1, 2)) if w.z > 0.05 else 0)
    for at, way in skirt(crown, 15, luck):
        spike(at, way, way * 0.8 + UP * luck.uniform(0.4, 1.0), luck.choice((0, 0, 0, 1)))
    for x, y in ((0.35, 0.02), (-0.36, 0.05), (0.02, -0.36), (0.0, 0.36)):
        tuft(p, (x, y, 0), 6, (0.1, 0.17), luck, mats=("leaf_moor", "leaf_straw"))


# ---- The moor: what nothing can pass ----

LICHEN = ("straw", "concrete", "concrete", "fungus_pale", "driftwood")


def moor_foot(p, spots, luck, high=(0.09, 0.15)):
    """Heather and dry grass against the foot of something."""
    for i, (x, y) in enumerate(spots):
        if i % 2:
            tuft(p, (x, y, 0), 7, (high[0], high[1] + 0.02), luck, mats=("leaf_moor", "leaf_straw"))
        else:
            for k in range(8):
                a = k * 2.4
                sprig(p, (x + math.cos(a) * 0.02, y + math.sin(a) * 0.02, 0), (math.cos(a) * 0.55, math.sin(a) * 0.55, 1), luck.uniform(*high), 0.027, "leaf_dark", "leaf_heather", luck)


@model("prop_rock_standing_stone")
def standing_stone(m):
    # One great stone with a spiral cut in it, leaning over a small one as if it had asked something.
    p = m.root
    luck = Random(321)
    big = menhir(p, (0.4, 0.66, 1.0), luck, placed((-0.14, 0.06, -0.05), (0, 12, -14)), top=0.64, sides=8, rings=5, bevel=0.015)
    tree = BVHTree.FromPolygons(p.verts, p.faces)
    # Spirals, on both broad sides.
    for s, y0, z0, r, turns in ((1, 0.05, 0.56, 0.13, 2.6), (-1, 0.07, 0.6, 0.1, 2.2)):
        spots = []
        for i in range(int(turns * 10) + 1):
            a = i / 10 * math.tau
            far = r * (0.12 + 0.88 * i / (turns * 10))
            hit = tree.ray_cast(Vector((s * 2, y0 + math.cos(a) * far, z0 + math.sin(a) * far)), Vector((-s, 0, 0)))
            if hit[0]:
                spots.append(hit[0] - Vector((s * 0.001, 0, 0)))
        p.pipe(spots, 0.0085, "rock_dark", 5, 1)
    menhir(p, (0.24, 0.27, 0.45), luck, placed((0.3, -0.2, -0.04), (-4, -8, 25)), top=0.6, rings=4)
    # What was packed round their feet.
    for x, y, z, r in ((0.13, 0.27, 0.05, 0.15), (-0.32, -0.27, 0.05, 0.15), (0.05, -0.28, 0.03, 0.13), (-0.36, 0.23, 0.04, 0.12), (0.36, 0.1, 0.03, 0.12), (-0.08, 0.39, 0.0, 0.09), (0.4, -0.38, 0.0, 0.07), (-0.43, -0.02, 0.0, 0.08), (0.34, 0.36, 0.01, 0.1)):
        boulder(p, (x, y, z), (r, r * 0.85, r * 0.75), luck, "moor_stone" if r > 0.1 else "stone", 12, 0.01, (0, 0, luck.uniform(0, 180)))
    patches(p, big, 30, (0.018, 0.045), LICHEN, luck)
    overgrow(p, 0, 1100, luck, (0.028, 0.05), 0.45, ("moss", "leaf_palm"), 0.74, 4)
    moor_foot(p, ((0.18, 0.06), (0.16, -0.38), (-0.2, -0.4), (0.44, 0.24), (-0.42, 0.38), (0.16, 0.42), (-0.44, -0.17), (0.44, -0.12)), luck)
    grow(p, 0.97)


@model("prop_rock_dolmen")
def dolmen(m):
    # Somebody's front door, five thousand years ago.
    p = m.root
    luck = Random(322)
    menhir(p, (0.3, 0.24, 0.62), luck, placed((0.02, -0.31, -0.05), (-4, 0, 0)), top=0.82, bevel=0.014)
    menhir(p, (0.34, 0.25, 0.6), luck, placed((0.0, 0.31, -0.05), (4, 0, 6)), top=0.8, bevel=0.014)
    menhir(p, (0.2, 0.5, 0.52), luck, placed((-0.27, 0.0, -0.04), (0, 7, 0)), "stone", 0.85, bevel=0.014)
    # The capstone, a little thicker at one end.
    points = []
    for x, y, low, high in ((0.33, -0.44, 0.56, 0.7), (0.33, -0.15, 0.57, 0.77), (0.35, 0.18, 0.56, 0.78), (0.29, 0.45, 0.58, 0.74), (0.0, 0.485, 0.57, 0.77), (-0.29, 0.42, 0.58, 0.76), (-0.36, 0.1, 0.56, 0.8), (-0.34, -0.24, 0.57, 0.75), (-0.2, -0.46, 0.57, 0.69), (0.08, -0.49, 0.56, 0.7)):
        points += [(x * luck.uniform(0.92, 1), y * luck.uniform(0.95, 1), low + luck.uniform(-0.01, 0.01)), (x * 1.0, y, (low + high) / 2 + 0.01), (x * 0.86, y * 0.9, high + luck.uniform(-0.01, 0.015))]
    points += [(0.05, 0.1, 0.835), (-0.12, 0.05, 0.84), (0.02, -0.15, 0.81)]
    first = len(p.faces)
    p.hull(points, (0, 0, 0), (-4, -2, 0), "moor_stone", 0.016)
    facet(p, first, 0.7)
    for x, y, z, r in ((0.1, -0.14, 0.02, 0.09), (0.13, 0.13, 0.01, 0.08), (-0.4, -0.27, 0.04, 0.13), (-0.38, 0.3, 0.04, 0.13), (0.3, -0.38, 0.02, 0.11), (0.32, 0.36, 0.02, 0.1), (0.36, -0.16, 0.0, 0.07), (0.0, 0.44, 0.02, 0.09), (-0.05, -0.44, 0.02, 0.09), (-0.44, 0.04, 0.02, 0.08)):
        boulder(p, (x, y, z), (r, r * 0.85, r * 0.75), luck, luck.choice(("moor_stone", "stone")), 12, 0.009, (0, 0, luck.uniform(0, 180)))
    boulder(p, (-0.02, 0.0, -0.02), (0.36, 0.3, 0.07), luck, "earth", 14, 0)
    patches(p, 0, 34, (0.02, 0.05), LICHEN, luck)
    overgrow(p, 0, 1300, luck, (0.03, 0.052), 0.5, ("moss", "leaf_palm"), 0.77, 4)
    moor_foot(p, ((0.22, -0.18), (-0.42, 0.16), (0.42, 0.24), (0.22, 0.17), (0.18, -0.46), (-0.2, 0.44), (-0.2, -0.43), (0.42, -0.3)), luck)
    grow(p, 0.97)


@model("prop_rock_moor_wall")
def moor_wall(m):
    # A dry-stone wall that kept sheep in, and then kept nothing in.
    p = m.root
    luck = Random(323)
    course, thick = 0.098, 0.18

    def wall(top, along, turned):
        for k in range(7):
            through = (k % 2) == turned
            far, end = (-0.46 if through else -0.28, 0.46) if turned else (-0.46, 0.46 if through else 0.28)
            while far < end - 0.01:
                long = min(luck.uniform(0.13, 0.25), end - far)
                if end - far - long < 0.08:
                    long = end - far
                mid = far + long / 2
                if (k + 0.6) * course < top(mid):
                    stone(p, (long - 0.002, thick * luck.uniform(0.9, 1.1), course * luck.uniform(0.94, 1.04)), along(mid, (k + 0.5) * course - 0.012), luck, (luck.uniform(-2, 2), luck.uniform(-3, 3), luck.uniform(-4, 4) + (90 if turned else 0)), luck.choice(("moor_stone", "moor_stone", "moor_stone", "stone")), 0.22, 0.014)
                far += long
    wall(lambda t: 0.58 if t < 0.0 else 0.5 if t < 0.14 else 0.58, lambda t, z: (t, -0.37, z), 0)
    wall(lambda t: 0.6 if t < 0.0 else 0.42 if t < 0.14 else 0.22 if t < 0.32 else 0.12, lambda t, z: (0.37, t, z), 1)
    # The top row is stood on its edge, like books. A few have been lent.
    for x in (-0.42, -0.345, -0.27, -0.19, -0.115):
        stone(p, (0.06, thick * luck.uniform(0.95, 1.15), luck.uniform(0.12, 0.16)), (x, -0.37, 0.635), luck, (0, luck.uniform(4, 13), luck.uniform(-5, 5)), "moor_stone", 0.25, 0.012)
    for y in (-0.42, -0.34, -0.26):
        stone(p, (0.06, thick * luck.uniform(0.95, 1.15), luck.uniform(0.12, 0.16)), (0.37, y, 0.635), luck, (0, luck.uniform(4, 13), 90 + luck.uniform(-5, 5)), "moor_stone", 0.25, 0.012)
    stone(p, (0.07, 0.19, 0.14), (0.24, -0.37, 0.58), luck, (0, 52, 4), "moor_stone", 0.25, 0.012)
    # What has come down.
    for x, y, z, big in ((0.12, 0.05, 0.04, 1.0), (-0.12, -0.12, 0.04, 1.1), (0.2, 0.3, 0.04, 1.1), (-0.3, -0.1, 0.04, 0.9), (0.0, 0.24, 0.035, 0.9), (0.13, 0.17, 0.12, 1.0), (0.05, -0.1, 0.11, 0.95), (-0.2, 0.12, 0.03, 0.85), (0.3, 0.42, 0.03, 0.9), (-0.05, 0.4, 0.03, 0.8), (-0.38, 0.14, 0.025, 0.7), (0.46, 0.33, 0.03, 0.6)):
        stone(p, (0.19 * big, 0.14 * big, 0.085 * big), (x, y, z), luck, (luck.uniform(-14, 14), luck.uniform(-14, 14), luck.uniform(0, 180)), luck.choice(("moor_stone", "stone")), 0.28, 0.013)
    boulder(p, (0.04, -0.02, -0.03), (0.42, 0.4, 0.1), luck, "earth", 16, 0)
    patches(p, 0, 22, (0.012, 0.028), LICHEN, luck)
    overgrow(p, 0, 500, luck, (0.026, 0.045), 0.6, ("moss", "leaf_palm"), 0.78)
    moor_foot(p, ((-0.22, 0.28), (0.1, 0.42), (-0.4, -0.04), (-0.32, 0.4), (-0.3, -0.47), (0.46, 0.12)), luck, (0.09, 0.15))
    grow(p, 0.97)


# ---- The moor: what lies about ----

@model("prop_cotton_grass")
def cotton_grass(m):
    # A few stems with white tufts, all blown the same way.
    p = m.root
    luck = Random(331)
    tuft(p, (0, 0, 0), 7, (0.07, 0.12), luck, 0.013, (0.2, 0.8), ("leaf_moor", "leaf_straw"), round_=0.035)
    for x, y, high in ((0.0, 0.0, 0.2), (0.045, 0.03, 0.16), (-0.045, 0.025, 0.175), (0.01, -0.05, 0.14), (-0.035, -0.035, 0.12)):
        foot = Vector((x * 0.35, y * 0.35, 0))
        head = Vector((x * 1.2 + 0.014, y * 1.2, high))
        p.rod(foot, head, 0.0032, "leaf_straw", seg=3)
        bead(p, head + Vector((0.004, 0, 0)), 0.017, "leaf_frost")
        turn = luck.random() * 6
        for i in range(12):      # A soft ball of it, and the wind has combed it.
            b = turn + i * 2.4
            drop = 0.75 - 1.6 * i / 11
            out = Vector((math.cos(b) * math.cos(drop), math.sin(b) * math.cos(drop), math.sin(drop)))
            way = out + Vector((0.45, 0, -0.35))
            leaf(p, head + out * 0.006, way, out + UP * 0.6, luck.uniform(0.022, 0.032), 0.018, "leaf_frost", luck.random(), (UP * 0.6 + out).normalized(), fold=0.15, droop=0.1)
