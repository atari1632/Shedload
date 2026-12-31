"""What stands on the tiles of three countries: the mine, in blue rock deep underground, the ash, on the side of a
volcano, and the works, inside a factory."""
import math
from random import Random

from kit import both, model, ring_of
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from shapes_arms import gauge, handwheel
from shapes_foes_b import studs
from shapes_props import UP, boulder, cog_line, curve, dot, facet, grow, leaves, placed, skin, spread, wood


# ---- Rock ----

def carve(planes):
    """The corners of the solid that's inside every plane. Each is (the way out, how far out)."""
    out, n = [], len(planes)
    for i in range(n):
        a, da = planes[i]
        for j in range(i + 1, n):
            b, db = planes[j]
            ab = a.cross(b)
            for k in range(j + 1, n):
                c, dc = planes[k]
                all_ = ab.dot(c)
                if abs(all_) < 1e-5:
                    continue
                spot = (b.cross(c) * da + c.cross(a) * db + ab * dc) / all_
                if all(w.dot(spot) <= d + 1e-6 for w, d in planes) and all((spot - o).length > 1e-4 for o in out):
                    out.append(spot)
    return out


def sides(r, luck, count=16, rough=0.16, foot=None):
    """The planes of a lump of rock of radius `r` along x, y and z. `foot` cuts it off flat underneath."""
    out = []
    for w in spread(count, luck, 1.2):
        way = Vector((w.x / r[0], w.y / r[1], w.z / r[2]))
        out.append((way.normalized(), luck.uniform(1 - rough, 1) / way.length))
    return out + ([(-UP, -foot)] if foot is not None else [])


def hewn(p, at, r, luck, mat, count=16, bevel=0.014, turn=(0, 0, 0), rough=0.16, foot=None):
    """A rock with broad faces of many corners, as if it was split off something bigger."""
    first = len(p.faces)
    p.hull(carve(sides(r, luck, count, rough, foot)), at, turn, mat, bevel)
    facet(p, first, 0.85)


def cracked(p, at, planes, seeds, gap, mat, core, deep, luck, bevel=0.012, push=0.02):
    """A rock that has cracked into pieces round some points, with something else showing in between, `deep` down."""
    for i, s in enumerate(seeds):
        cell = [(w, d + luck.uniform(-push, push)) for w, d in planes]
        for j, o in enumerate(seeds):
            if i != j:
                way = (o - s).normalized()
                cell.append((way, way.dot((s + o) / 2) - gap / 2 * luck.uniform(0.6, 1.4)))
        spots = carve(cell)
        if len(spots) > 3:
            first = len(p.faces)
            p.hull(spots, at, mat=mat, bevel=bevel)
            facet(p, first, 0.7)
    p.hull(carve([(w, d - deep) for w, d in planes]), at, mat=core, bevel=0)


def shard(p, foot, way, long, r, mat, luck, bevel=0.007, point=0.3, count=6, flat=1.0):
    """One crystal: a pillar with six sides and a point that's never quite in the middle."""
    foot, way = Vector(foot), Vector(way).normalized()
    side = way.orthogonal().normalized()
    other = way.cross(side)
    turn = luck.random() * math.tau
    rows = [[], []]
    for i in range(count):
        a = turn + math.tau * (i + luck.uniform(-0.14, 0.14)) / count
        out = (side * math.cos(a) + other * math.sin(a) * flat) * r * luck.uniform(0.86, 1.08)
        rows[0].append(foot + out * 0.74)
        rows[1].append(foot + out + way * long * (1 - point * luck.uniform(0.75, 1.2)))
    a = luck.random() * math.tau
    tip = foot + way * long + (side * math.cos(a) + other * math.sin(a)) * r * 0.22
    n = count
    faces = [tuple(reversed(range(n)))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
    first = len(p.faces)
    p._solid(rows[0] + rows[1] + [tip], faces, (0, 0, 0), (0, 0, 0), mat, bevel)
    facet(p, first, 0.92)


def leaning(a, by):
    """The way something points that leans `by` degrees from upright, towards the angle `a`."""
    a, by = math.radians(a), math.radians(by)
    return Vector((math.cos(a) * math.sin(by), math.sin(a) * math.sin(by), math.cos(by)))


def rubble(p, spots, luck, mat, count=10, bevel=0.007, squash=0.7):
    """Loose stones, half in the ground: (x, y, radius)."""
    for x, y, r in spots:
        boulder(p, (x, y, r * squash * 0.35), (r, r * 0.85, r * squash), luck, mat, count, bevel, (0, 0, luck.uniform(0, 180)))


# ---- Cracks and fire ----

def fissure(p, tree, path, wide, mat="glow_lava", step=0.03, proud=0.007, ends=(0.0, 0.0)):
    """A strip that runs over what's there already, in `tree`. `path` is points out in the open, each with the way to look from
    there: (spot, way). `ends` is how wide it is at each end, beside its middle."""
    line = []
    for (a, u), (b, v) in zip(path, path[1:]):
        count = max(1, round((Vector(b) - Vector(a)).length / step))
        for i in range(count):
            t = i / count
            line.append((Vector(a).lerp(Vector(b), t), Vector(u).lerp(Vector(v), t).normalized()))
    line.append((Vector(path[-1][0]), Vector(path[-1][1]).normalized()))
    hits = [h[:2] for h in (tree.ray_cast(a, w, 3.0) for a, w in line) if h[0] is not None]
    n = len(hits)
    if n < 3:
        return
    points, ways = [], []
    for i, (spot, out) in enumerate(hits):
        along = (hits[min(i + 1, n - 1)][0] - hits[max(i - 1, 0)][0])
        left = out.cross(along).normalized()
        t = i / (n - 1)
        end = ends[0] if t < 0.5 else ends[1]
        w = wide * (end + (1 - end) * math.sin(math.pi * t) ** 0.6) * (1 + 0.35 * noise.noise(spot * 23))
        points += [spot + left * w - out * 0.004, spot + out * proud, spot - left * w - out * 0.004]
        ways += [out] * 3
    faces = [f for i in range(n - 1) for f in ((3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3), (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4))]
    skin(p, points, faces, [[ways[k] for k in f] for f in faces], [mat] * len(faces), [0.5] * len(faces))


def solid(p):
    """What there is of a part so far, to lay cracks on."""
    return BVHTree.FromPolygons(p.verts, p.faces)


def inwards(a, z, x=0.0, y=0.0, far=0.9):
    """A place to look from at something upright: from the angle `a`, in degrees, at the height `z`."""
    a = math.radians(a)
    return Vector((x + math.cos(a) * far, y + math.sin(a) * far, z)), Vector((-math.cos(a), -math.sin(a), 0))


def hollow(p, radius, rim, deep, thin, mat, hot, seg=20, rows=8, inner=4, cool=2):
    """Something with a hole down its middle. `radius(a, t)` is how far out its side is at the angle `a`, from 0 at its foot to 1
    at its rim, and `rim(a)` how high that is. Inside it's `thin` as wide, goes down to `deep`, and glows below `cool` rows."""
    points, faces, mats = [], [], []
    for j in range(rows + inner + 2):
        for k in range(seg):
            a = math.tau * k / seg
            if j <= rows:
                t = j / rows
                r, z = radius(a, t), -0.03 + (rim(a) + 0.03) * t
            else:
                t = (j - rows - 1) / inner
                r, z = radius(a, 1) * thin * (1 - 0.2 * t), rim(a) + (deep - rim(a)) * t
            points.append((math.cos(a) * r, math.sin(a) * r, z))
    last = rows + inner + 1
    for j in range(last):
        faces += [(j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k) for k in range(seg)]
        mats += [mat if j < rows + 1 + cool else hot] * seg
    faces += [tuple(range(last * seg, last * seg + seg)), tuple(reversed(range(seg)))]
    first = len(p.faces)
    p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)
    p.mats[first:] = mats + [hot, mat]
    for i in range(rows * seg, (rows + 1) * seg):
        p.wear[first + i] = 1
    return first


def flame(p, x, y, z, r, high, lean, mat):
    """A tongue of fire."""
    a, b = lean
    wood(p, [(x, y, z, r * 0.6), (x, y, z + high * 0.22, r), (x + a * 0.2, y + b * 0.2, z + high * 0.55, r * 0.7), (x + a, y + b, z + high, 0.002)], 7, 2, mat, knots=0.2)


# ---- Factory things ----

def hazard(p, at, u, v, wide, high, stripes=3, tilt=1.0, lift=0.004):
    """A yellow plate with black stripes across it. `u` and `v` are the ways along it and up it, and it faces u x v."""
    at, u, v = Vector(at), Vector(u).normalized(), Vector(v).normalized()
    out = u.cross(v)
    base = Matrix((u, v, out)).transposed().to_4x4()
    w, h = wide / 2, high / 2
    p._solid([(a * w, b * h, c) for c in (-0.006, lift) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], at, (0, 0, 0), "yellow", 0.002, base)

    def cut(line, side):
        done = []
        for a, b in zip(line, line[1:] + line[:1]):
            da, db = side(a), side(b)
            if da >= 0:
                done.append(a)
            if da * db < 0:
                done.append((a[0] + (b[0] - a[0]) * da / (da - db), a[1] + (b[1] - a[1]) * da / (da - db)))
        return done
    step = (wide + high * tilt) / stripes
    for i in range(stripes):
        low = -w - h * tilt + step * (i + 0.25)
        line = cut([(-w, -h), (w, -h), (w, h), (-w, h)], lambda q: q[0] + q[1] * tilt - low)
        line = cut(line, lambda q: low + step * 0.5 - q[0] - q[1] * tilt) if len(line) > 2 else line
        if len(line) > 2:
            skin(p, [at + u * a + v * b + out * (lift + 0.0025) for a, b in line], [tuple(range(len(line)))], [[out] * len(line)], ["black"], [0.4])


def flange(p, at, r, axis="z", mat="works_grey", thick=0.03, bolts=8, both_sides=True, seg=16):
    """Where two lengths of pipe are bolted together."""
    at = Vector(at)
    way = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": UP}[axis[-1]] * (-1 if axis[0] == "-" else 1)
    for s in (-1, 1) if both_sides else (0,):
        p.cyl(r, thick, at + way * s * (thick / 2 + 0.002), axis=axis, mat=mat, seg=seg, bevel=0.005)
    one = way.orthogonal().normalized()
    two = way.cross(one)
    for i in range(bolts):
        a = math.tau * (i + 0.5) / bolts
        p.cyl(r * 0.09, thick * (3.1 if both_sides else 2.0), at + (one * math.cos(a) + two * math.sin(a)) * r * 0.83, axis=axis, mat="steel_dark", seg=6, bevel=0)


def spring(p, a, b, r, turns, wire, mat="steel"):
    p.coil(a, b, r, turns, wire, mat, 4)


# ---- The mine: what a machine can fell ----

@model("prop_tree_crystals")
def tree_crystals(m):
    # A spire of green crystal, with smaller ones crowding round it.
    p = m.root
    luck = Random(5)
    for a, far, r, high in ((10, 0.2, 0.17, 0.14), (75, 0.21, 0.15, 0.12), (140, 0.2, 0.17, 0.15), (205, 0.21, 0.16, 0.11), (265, 0.21, 0.16, 0.14), (320, 0.22, 0.17, 0.12)):
        hewn(p, (math.cos(math.radians(a)) * far, math.sin(math.radians(a)) * far, high * 0.4), (r, r * 0.9, high), luck, "mine_rock", 13, 0.01, (0, 0, a))
    hewn(p, (0, 0, 0.08), (0.24, 0.24, 0.18), luck, "mine_rock", 13, 0.01)
    shard(p, (0.0, 0.0, 0.05), leaning(60, 3), 1.42, 0.135, "crystal", luck, 0.01, 0.2)
    for a, far, lean, long, r in ((-50, 0.1, 9, 1.0, 0.095), (70, 0.1, 11, 1.12, 0.09), (165, 0.11, 10, 0.86, 0.1), (-120, 0.12, 14, 0.74, 0.08), (15, 0.14, 17, 0.7, 0.075), (120, 0.16, 22, 0.55, 0.065),
                              (-85, 0.18, 26, 0.5, 0.062), (-20, 0.19, 27, 0.42, 0.055), (205, 0.19, 28, 0.44, 0.058), (45, 0.21, 34, 0.36, 0.05)):
        q = math.radians(a)
        shard(p, (math.cos(q) * far, math.sin(q) * far, 0.06), leaning(a, lean), long, r, "crystal", luck, 0.008, 0.26)
    for a, far, lean, long, r in ((-62, 0.29, 24, 0.2, 0.032), (150, 0.29, 30, 0.19, 0.03), (95, 0.29, 20, 0.17, 0.03), (240, 0.3, 26, 0.18, 0.03)):
        q = math.radians(a)
        shard(p, (math.cos(q) * far, math.sin(q) * far, 0.04), leaning(a, lean), long, r, "crystal", luck, 0.004, 0.35)
    rubble(p, ((0.36, -0.14, 0.05), (-0.34, 0.16, 0.045), (0.08, 0.37, 0.05), (-0.1, -0.38, 0.04)), luck, "mine_rock")
    grow(p, 1.0)


@model("prop_tree_crystals_violet")
def tree_crystals_violet(m):
    # A crown of stout violet ones that open out like a hand.
    p = m.root
    luck = Random(21)
    for a, far, r, high in ((0, 0.23, 0.16, 0.1), (62, 0.23, 0.17, 0.12), (118, 0.24, 0.15, 0.1), (180, 0.23, 0.17, 0.12), (240, 0.24, 0.17, 0.1), (300, 0.24, 0.16, 0.12)):
        hewn(p, (math.cos(math.radians(a)) * far, math.sin(math.radians(a)) * far, high * 0.4), (r, r * 0.95, high), luck, "basalt", 13, 0.01, (0, 0, a))
    hewn(p, (0, 0, 0.06), (0.26, 0.26, 0.15), luck, "basalt", 13, 0.01)
    shard(p, (0.0, 0.0, 0.04), leaning(200, 5), 1.16, 0.17, "crystal_violet", luck, 0.012, 0.3)
    for a, far, lean, long, r in ((-40, 0.12, 24, 0.86, 0.12), (45, 0.12, 30, 0.8, 0.11), (125, 0.12, 27, 0.88, 0.115), (215, 0.13, 32, 0.78, 0.12), (-95, 0.13, 30, 0.7, 0.1)):
        q = math.radians(a)
        shard(p, (math.cos(q) * far, math.sin(q) * far, 0.05), leaning(a, lean), long, r, "crystal_violet", luck, 0.01, 0.32)
    for a, far, lean, long, r in ((-68, 0.2, 40, 0.44, 0.075), (0, 0.2, 48, 0.42, 0.075), (85, 0.2, 46, 0.42, 0.07), (165, 0.2, 48, 0.44, 0.075), (250, 0.2, 50, 0.42, 0.07), (-25, 0.27, 38, 0.24, 0.05), (105, 0.28, 34, 0.22, 0.045), (230, 0.28, 30, 0.22, 0.045)):
        q = math.radians(a)
        shard(p, (math.cos(q) * far, math.sin(q) * far, 0.05), leaning(a, lean), long, r, "crystal_violet", luck, 0.007, 0.36)
    grow(p, 1.0)


def stalagmite(p, x, y, r, high, luck, lean=(0.0, 0.0), bulges=3):
    """A spike of stone that grew a drip at a time, like a candle that's burning the wrong way up."""
    def middle(z):
        t = max(z, 0) / high
        return x + lean[0] * t, y + lean[1] * t

    def wide(z):
        t = max(z, 0) / high
        return r * ((1 - t) ** 0.72 * (1 + 0.1 * math.sin(t * bulges * math.tau + x * 20)) + 0.5 * max(0, 1 - t / 0.12) ** 2)
    heights = [-0.03 / high, 0.0, 0.05, 0.11] + [0.18 + 0.72 * i / (bulges * 2) for i in range(bulges * 2 + 1)] + [0.965]
    first = len(p.faces)
    wood(p, [(*middle(high * t), high * t, wide(high * t)) for t in heights] + [(*middle(high), high, r * 0.05)], 14 if r > 0.09 else 8, 2 if r > 0.09 else 1, "mine_rock", knots=0.4, ridges=6 if r > 0.09 else 0, twist=0.25)
    facet(p, first, 0.12)
    if r < 0.09:
        return
    # What ran down it and set.
    for i in range(round(high * 9)):
        a, top = i * 2.4 + luck.uniform(-0.3, 0.3), high * (0.24 + 0.6 * ((i * 0.618) % 1))
        long = high * luck.uniform(0.1, 0.2)
        spots = []
        for z, w in ((top, 0.05), (top - long * 0.5, 0.13), (top - long * 0.9, 0.2), (top - long, 0.07)):
            q, far = middle(z), wide(z) * 1.0
            spots.append((q[0] + math.cos(a) * far, q[1] + math.sin(a) * far, z, max(w * r, 0.006)))
        wood(p, spots, 6, 1, "mine_rock", knots=0.1)
    wet = BVHTree.FromPolygons(p.verts, p.faces[first:])
    for i in range(4):
        a, z = i * 90 + luck.uniform(-20, 20), high * luck.uniform(0.35, 0.62)
        fissure(p, wet, [inwards(a + luck.uniform(-6, 6), z + high * 0.3 * f, *middle(z), r * 2) for f in (1.0, 0.66, 0.33, 0.0)], r * 0.07, "frost_dark", 0.05, 0.004, (0.0, 0.5))


@model("prop_tree_stalagmites")
def tree_stalagmites(m):
    # Two tall ones and a third on its way, with what dripped beside them.
    p = m.root
    luck = Random(8)
    stalagmite(p, -0.06, 0.08, 0.17, 1.5, luck, (0.03, -0.01), 4)
    stalagmite(p, 0.17, -0.13, 0.13, 1.12, luck, (0.02, -0.02), 3)
    stalagmite(p, -0.21, -0.17, 0.105, 0.68, luck, (-0.02, -0.01), 2)
    for x, y, r, high in ((0.16, 0.2, 0.075, 0.38), (0.32, 0.04, 0.055, 0.24), (-0.02, -0.31, 0.055, 0.27), (-0.31, 0.12, 0.05, 0.2), (-0.12, 0.31, 0.04, 0.14)):
        stalagmite(p, x, y, r, high, luck, bulges=1)
    for x, y, r in ((0.0, 0.0, 0.32), (0.13, -0.12, 0.25), (-0.17, -0.1, 0.24), (0.02, 0.17, 0.25)):
        first = len(p.faces)
        p.lathe([(0, -0.03), (r, -0.03), (r * 0.94, 0.018), (r * 0.7, 0.045), (0, 0.06)], (x, y, 0), mat="mine_rock", seg=13)
        facet(p, first, 0.3)
    rubble(p, ((0.34, -0.2, 0.045), (-0.36, -0.06, 0.05), (0.27, 0.3, 0.04), (-0.27, 0.28, 0.035)), luck, "mine_rock")
    grow(p, 1.0)


def lantern(p, at, r, high):
    """A miner's lantern that hangs from a spot, lit."""
    x, y, z = at
    p.ring(r * 0.42, r * 0.1, (x, y, z - r * 0.4), axis="y", mat="iron", seg=10, sides=5)
    top = z - r * 0.8
    p.lathe([(0, top), (r * 0.25, top), (r * 0.4, top - r * 0.22), (r * 1.15, top - r * 0.75), (r * 1.15, top - r * 0.95), (0, top - r * 0.95)][::-1], (x, y, 0), mat="rust_dark", seg=12)
    low = top - r * 0.95 - high
    p.lathe([(0, low), (r * 0.7, low), (r * 0.88, low + high * 0.3), (r * 0.8, low + high * 0.8), (r * 0.62, low + high), (0, low + high)], (x, y, 0), mat="glow_amber", seg=12)
    p.lathe([(0, low - r * 0.42), (r, low - r * 0.42), (r * 1.08, low - r * 0.2), (r * 0.9, low + r * 0.06), (0, low + r * 0.06)], (x, y, 0), mat="rust_dark", seg=12)
    for (a, b, _), _turn in ring_of(4, r * 0.98, 45):
        p.rod((x + a, y + b, low - r * 0.1), (x + a, y + b, low + high + r * 0.05), r * 0.09, "iron", seg=5)
    p.ring(r * 0.95, r * 0.08, (x, y, low + high * 0.5), mat="iron", seg=12, sides=4)


def timber(p, a, b, size, luck, mat="wood_dark", cracks=2, roll=0.0):
    """A rough square post from one point to another, with the splits that come with age."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    side = way.cross(UP)
    side = Vector((0, 1, 0)) if side.length < 1e-4 else side.normalized()
    up = way.cross(side)
    turn = Matrix.Rotation(math.radians(roll), 3, way)
    side, up = turn @ side, turn @ up
    w, h = size[0] / 2, size[1] / 2
    points = []
    for t in (0, 0.5, 1):
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            points.append(a.lerp(b, t) + side * i * w * luck.uniform(0.92, 1.05) + up * j * h * luck.uniform(0.92, 1.05))
    faces = [(3, 2, 1, 0), (8, 9, 10, 11)] + [(r + i, r + (i + 1) % 4, r + 4 + (i + 1) % 4, r + 4 + i) for r in (0, 4) for i in range(4)]
    p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, min(size) * 0.09)
    long = (b - a).length
    for out, along, half, wide in ((side, up, w, h), (-side, up, w, h), (up, side, h, w), (-up, side, h, w)):
        for _ in range(cracks):
            t, far = luck.uniform(0.12, 0.6), luck.uniform(0.18, 0.34)
            q = a + way * long * t + out * half * 0.945 + along * wide * luck.uniform(-0.55, 0.55)
            p.beam(q, q + way * long * far + along * wide * luck.uniform(-0.12, 0.12), (min(size) * 0.055, min(size) * 0.13), "char", 0)


@model("prop_tree_pit_prop")
def tree_pit_prop(m):
    # A post that holds nothing up any more, with a lantern that somebody still fills.
    p = m.root
    luck = Random(14)
    timber(p, (-0.2, 0, -0.04), (-0.185, 0, 1.4), (0.17, 0.16), luck, cracks=3)
    timber(p, (-0.33, 0, 1.24), (0.34, 0, 1.27), (0.12, 0.12), luck, "wood", 1)
    timber(p, (-0.17, 0, 0.84), (0.1, 0, 1.23), (0.09, 0.085), luck, "wood", 1)
    # Iron at the joints.
    for z in (1.15, 0.2):
        p.box((0.186, 0.196, 0.045), (-0.187 - (0.012 if z < 1 else 0), 0, z), mat="iron", bevel=0.006)
    both(lambda s: p.box((0.13, 0.02, 0.17), (-0.187, s * 0.09, 1.25), mat="iron", bevel=0.006))
    both(lambda s: studs(p, [(x, s * 0.1, z) for x in (-0.225, -0.15) for z in (1.2, 1.3)] + [(x, s * 0.098, z) for x in (-0.24, -0.14) for z in (0.2, 1.15)], 0.015, "y" if s > 0 else "-y", "steel_dark"))
    p.box((0.05, 0.135, 0.135), (0.235, 0, 1.266), mat="iron", bevel=0.006)
    # The hook, and what hangs from it.
    p.pipe([(0.235, 0, 1.22), (0.235, 0, 1.16), (0.262, 0, 1.13), (0.235, 0, 1.105), (0.21, 0, 1.13)], 0.011, "iron", 5, 2)
    lantern(p, (0.235, 0, 1.145), 0.085, 0.16)
    # Wedges and stones that keep it upright.
    for a, far in ((0, 0.13), (95, 0.12), (185, 0.125), (275, 0.12)):
        q = math.radians(a)
        p.hull([(x, y * 0.045, z) for y in (-1, 1) for x, z in ((-0.03, -0.02), (0.1, -0.02), (-0.035, 0.2), (-0.01, 0.2))], (-0.2 + math.cos(q) * far, math.sin(q) * far, 0), (0, 0, a), "wood", 0.006)
    for x, y, r in ((-0.04, 0.14, 0.1), (-0.36, 0.13, 0.1), (-0.05, -0.14, 0.09), (-0.36, -0.13, 0.11), (0.05, 0.02, 0.07), (-0.2, 0.26, 0.065), (-0.17, -0.27, 0.055)):
        hewn(p, (x, y, r * 0.2), (r, r * 0.9, r * 0.75), luck, "mine_rock", 12, 0.008)
    grow(p, 1.0)


# ---- The mine: what a machine can crush ----

@model("prop_scrub_spoil")
def scrub_spoil(m):
    # What came out of a hole, tipped out beside it, with the end of a plank.
    p = m.root
    luck = Random(31)
    boulder(p, (0, 0, -0.05), (0.3, 0.29, 0.24), luck, "mine_rock", 18, 0)
    for i in range(48):
        far = 0.365 * math.sqrt((i + 0.5) / 48)
        a = i * 2.4 + luck.uniform(-0.12, 0.12)
        x, y = math.cos(a) * far, math.sin(a) * far
        r = luck.uniform(0.055, 0.1) * (1.0 if i % 3 else 1.25)
        z = 0.25 * (1 - (far / 0.4) ** 1.5) - r * 0.1
        boulder(p, (x, y, z), (r, r * 0.85, r * 0.72), luck, "mine_rock", 9, 0.006 if r > 0.07 else 0.0, (luck.uniform(-30, 30), luck.uniform(-30, 30), luck.uniform(0, 180)))
    rubble(p, ((0.38, 0.16, 0.035), (-0.4, 0.05, 0.03), (0.2, -0.39, 0.035), (-0.18, 0.39, 0.03), (0.41, -0.1, 0.025)), luck, "mine_rock", 9, 0)
    timber(p, (-0.3, -0.27, 0.02), (0.13, 0.11, 0.35), (0.1, 0.035), luck, "wood_dark", 1, 8)
    grow(p, 1.0)


def toadstool(p, x, y, high, r, luck, lean=0.0, seg=14):
    """One that glows: a pale stalk, gills and a round cap."""
    a = luck.random() * math.tau
    dx, dy = math.cos(a) * lean, math.sin(a) * lean
    wood(p, [(x, y, -0.02, r * 0.34), (x + dx * 0.15, y + dy * 0.15, high * 0.3, r * 0.2), (x + dx, y + dy, high, r * 0.24)], 8, 2, "fungus_pale", knots=0.15)
    turn = (-math.degrees(math.asin(max(-1, min(1, dy / high)))) * 0.9, math.degrees(math.asin(max(-1, min(1, dx / high)))) * 0.9, 0)
    at = (x + dx, y + dy, high)
    p.lathe([(0, -r * 0.05), (r * 0.9, -r * 0.2), (r * 0.94, -r * 0.1), (0, r * 0.1)], at, turn, mat="fungus_pale", seg=seg)
    p.lathe([(0, 0), (r * 0.92, -r * 0.14), (r, -r * 0.1), (r * 0.98, r * 0.12), (r * 0.82, r * 0.42), (r * 0.52, r * 0.64), (r * 0.2, r * 0.74), (0, r * 0.75)], at, turn, mat="glow_pale", seg=seg)
    top = placed(at, turn)
    p.ring(r * 0.985, r * 0.05, at, turn, mat="ice", seg=seg, sides=4)
    count = max(4, round(r * 55))
    for i in range(count):
        b, up = i * 2.4 + a, 0.2 + 0.78 * (i + 0.5) / count
        way = Vector((math.cos(b) * math.sqrt(1 - up * up), math.sin(b) * math.sqrt(1 - up * up), up))
        spot = Vector((way.x * r * 0.96, way.y * r * 0.96, way.z * r * 0.74))
        dot(p, top @ spot, top.to_3x3() @ way, r * luck.uniform(0.12, 0.24), "ice")


@model("prop_scrub_glow_mushrooms")
def scrub_glow_mushrooms(m):
    # The only light down here that nobody has to fill.
    p = m.root
    luck = Random(17)
    for x, y, high, r, lean in ((-0.03, 0.05, 0.3, 0.15, 0.02), (0.22, -0.12, 0.21, 0.11, 0.04), (-0.24, -0.12, 0.18, 0.105, 0.04), (0.2, 0.22, 0.16, 0.085, 0.03), (-0.21, 0.24, 0.13, 0.08, 0.03), (0.02, -0.25, 0.12, 0.08, 0.02),
                                (0.36, 0.06, 0.09, 0.05, 0.02), (-0.37, 0.08, 0.08, 0.048, 0.02), (-0.13, -0.33, 0.06, 0.04, 0.01), (0.02, 0.35, 0.07, 0.045, 0.01), (0.2, -0.34, 0.06, 0.036, 0.01)):
        toadstool(p, x, y, high, r, luck, lean, 14 if r > 0.07 else 9)
    rubble(p, ((0.1, 0.08, 0.1), (-0.13, -0.08, 0.11), (0.11, -0.13, 0.09), (-0.1, 0.17, 0.09), (0.31, -0.02, 0.07), (-0.32, 0.02, 0.07), (0.1, 0.31, 0.06), (0.12, -0.3, 0.05), (-0.28, -0.26, 0.06)), luck, "mine_rock", 11, 0.007, 0.6)


# ---- The mine: what nothing can pass ----

@model("prop_rock_blue_boulder")
def rock_blue_boulder(m):
    # One rock, cracked right through, that hasn't noticed yet.
    p = m.root
    luck = Random(4)
    planes = sides((0.43, 0.42, 0.45), luck, 22, 0.12, -0.31)
    seeds = [Vector((w.x * 0.27, w.y * 0.27, w.z * 0.26)) for w in spread(9, luck, 1.0)]
    cracked(p, (0, 0, 0.28), planes, seeds, 0.012, "mine_rock", "basalt", 0.035, luck, 0.016, 0.018)
    for x, y, r in ((0.35, -0.33, 0.11), (-0.38, -0.3, 0.085), (0.38, 0.28, 0.09), (-0.33, 0.36, 0.08), (0.12, -0.43, 0.06)):
        hewn(p, (x, y, r * 0.35), (r, r * 0.85, r * 0.8), luck, "mine_rock", 12, 0.009)
    grow(p, 0.97)


@model("prop_rock_coal_heap")
def rock_coal_heap(m):
    # Coal, and the shovel of somebody who went for his dinner.
    p = m.root
    luck = Random(12)
    p.lathe([(0, -0.03), (0.34, -0.03), (0.29, 0.12), (0.18, 0.3), (0.08, 0.4), (0, 0.42)], mat="black", seg=10)
    count = 62
    for i in range(count):
        far = 0.4 * math.sqrt((i + 0.4) / count)
        a = i * 2.4 + luck.uniform(-0.2, 0.2)
        r = luck.uniform(0.075, 0.112)
        z = max(0.02, 0.5 * (1 - (far / 0.43) ** 1.35))
        boulder(p, (math.cos(a) * far, math.sin(a) * far, z), (r, r * 0.9, r * 0.8), luck, "coal", 8, 0.007, [luck.uniform(0, 180) for _ in range(3)])
    rubble(p, ((0.43, -0.2, 0.04), (-0.4, -0.25, 0.045), (0.3, 0.38, 0.04), (-0.3, 0.37, 0.035), (0.05, -0.45, 0.035)), luck, "coal", 9, 0)

    def shovel(q):
        # Its blade points down, and it's seen from +X.
        q.slab([(-0.085, 0.02), (-0.095, -0.12), (-0.06, -0.2), (0, -0.235), (0.06, -0.2), (0.095, -0.12), (0.085, 0.02), (0.03, 0.035), (-0.03, 0.035)], 0.014, plane="yz", mat="steel", bevel=0.004)
        q.limb((0.006, 0, -0.08), (0.0, 0, 0.09), 0.02, "steel", 0.024, 8)
        q.rod((0, 0, 0.04), (0, 0, 0.5), 0.02, "wood", seg=8)
        q.pipe([(0, 0, 0.47), (0, 0.055, 0.53), (0, 0.055, 0.6)], 0.013, "wood_dark", 6, 2)
        q.pipe([(0, 0, 0.47), (0, -0.055, 0.53), (0, -0.055, 0.6)], 0.013, "wood_dark", 6, 2)
        q.rod((0, -0.075, 0.6), (0, 0.075, 0.6), 0.018, "wood", seg=8)
        q.cyl(0.026, 0.03, (0, 0, 0.47), mat="iron", seg=8, bevel=0.003)
    p._placed(shovel, placed((0.12, -0.15, 0.39), (10, 25, -38)))


@model("prop_rock_ore_crusher")
def rock_ore_crusher(m):
    # Rocks go in at the top, somebody turns the wheel, and smaller rocks come out.
    p = m.root
    luck = Random(6)
    both(lambda s: timber(p, (-0.44, s * 0.2, 0.05), (0.42, s * 0.2, 0.05), (0.1, 0.11), luck, "wood_dark", 1))
    for x in (-0.34, 0.12):
        timber(p, (x, -0.31, 0.12), (x, 0.31, 0.12), (0.09, 0.07), luck, "wood", 1)
    # Two cast sides, with the works between them.
    side = [(-0.36, 0.13), (0.22, 0.13), (0.2, 0.26), (0.13, 0.34), (0.2, 0.5), (0.2, 0.62), (-0.3, 0.62), (-0.32, 0.4)]
    for s in (-1, 1):
        p.slab(side, 0.05, (0, s * 0.19, 0), plane="xz", mat="rust", bevel=0.01)
        p.slab([(-0.28, 0.18), (0.13, 0.18), (0.05, 0.32), (-0.24, 0.32)], 0.012, (0, s * 0.219, 0), plane="xz", mat="rust_dark", bevel=0.004)
        for a, b in (((-0.29, 0.38), (0.12, 0.38)), ((-0.27, 0.58), (0.17, 0.58))):
            p.beam((a[0], s * 0.225, a[1]), (b[0], s * 0.225, b[1]), (0.02, 0.03), "rust_dark", 0.005)
        studs(p, [(x, s * 0.216, z) for x, z in ((-0.31, 0.16), (0.18, 0.16), (-0.27, 0.48), (0.16, 0.48), (-0.29, 0.29))], 0.016, "y" if s > 0 else "-y", "iron")
    p.box((0.42, 0.34, 0.44), (-0.1, 0, 0.38), mat="dark", bevel=0)
    p.box((0.03, 0.34, 0.42), (-0.325, 0, 0.38), (0, 3, 0), mat="rust_dark", bevel=0.006)
    for z in (0.26, 0.38, 0.5):
        p.box((0.02, 0.3, 0.03), (-0.345, 0, z), (0, 3, 0), mat="iron", bevel=0.005)
    # The teeth.
    for x, z, r, turn in ((0.12, 0.47, 0.105, 0), (0.09, 0.27, 0.085, 14)):
        p.slab(cog_line(r, 9, r * 0.25), 0.33, (x, 0, z), (0, turn, 0), plane="xz", mat="steel_dark", bevel=0)
        for y in (-0.09, 0.0, 0.09):
            p.cyl(r * 0.86, 0.02, (x, y, z), axis="y", mat="iron", seg=12, bevel=0)
    # The chute, and what has come down it.
    p.hull([(x, y, z + t) for y in (-0.15, 0.15) for x, z in ((0.04, 0.2), (0.42, 0.07)) for t in (0, 0.02)], mat="iron", bevel=0.004)
    both(lambda s: p.hull([(x, s * (0.155 + t), z) for t in (0, 0.018) for x, z in ((0.05, 0.19), (0.42, 0.06), (0.42, 0.12), (0.05, 0.27))], mat="rust_dark", bevel=0.004))
    for x, y, z, r in ((0.3, -0.05, 0.14, 0.05), (0.36, 0.06, 0.12, 0.055), (0.22, 0.05, 0.17, 0.045), (0.41, -0.06, 0.08, 0.05), (0.45, 0.02, 0.03, 0.045), (0.27, 0.1, 0.15, 0.035), (0.44, 0.14, 0.02, 0.035), (0.43, -0.16, 0.02, 0.04)):
        boulder(p, (x, y, z), (r, r * 0.9, r * 0.8), luck, "mine_rock", 9, 0.005, (0, 0, luck.uniform(0, 180)))
    for x, y, z, a, long in ((0.33, 0.0, 0.14, 40, 0.09), (0.42, -0.1, 0.04, -50, 0.08), (0.25, -0.08, 0.17, 170, 0.07)):
        shard(p, (x, y, z), leaning(a, 50), long, 0.022, "crystal", luck, 0, 0.4)
    # The hopper.
    low, top = (-0.05, 0.13, 0.62), (-0.05, 0.27, 0.86)
    for a in range(4):
        turn = Matrix.Rotation(math.pi / 2 * a, 4, "Z")

        def wall(q):
            q.hull([(low[1] + t, y * (low[1] + t), low[2]) for y in (-1, 1) for t in (0, 0.022)] + [(top[1] + t, y * (top[1] + t), top[2]) for y in (-1, 1) for t in (0, 0.022)], mat="rust", bevel=0.004)
            long = top[1] + (0.034 if a % 2 else -0.01)
            q.beam((top[1] + 0.012, -long, top[2]), (top[1] + 0.012, long, top[2]), (0.045, 0.035), "rust_dark", 0.007)
            q.beam((low[1] + 0.03, 0, low[2] + 0.02), (top[1] + 0.025, 0, top[2] - 0.01), (0.03, 0.02), "rust_dark", 0.004)
        p._placed(wall, Matrix.Translation((low[0], 0, 0)) @ turn)
    p.box((0.34, 0.34, 0.04), (low[0], 0, 0.635), mat="iron", bevel=0.007)
    for x, y, r in ((-0.11, -0.05, 0.085), (0.03, 0.065, 0.09), (-0.12, 0.085, 0.07), (0.03, -0.085, 0.075), (-0.04, 0.0, 0.08)):
        hewn(p, (x, y, 0.8), (r, r * 0.9, r * 0.6), luck, "mine_rock", 11, 0.007)
    shard(p, (-0.03, -0.02, 0.81), leaning(-70, 38), 0.16, 0.035, "crystal", luck, 0.003, 0.4)
    # The flywheel, with its handle, and the cogs on the other side.
    hub = Vector((-0.1, 0, 0.42))
    p.rod(hub + Vector((0, -0.4, 0)), hub + Vector((0, 0.32, 0)), 0.026, "steel", seg=8)
    at = hub + Vector((0, -0.33, 0))
    p.lathe([(0.2, -0.032), (0.262, -0.032), (0.262, 0.032), (0.2, 0.032), (0.2, -0.032)], at, axis="y", mat="iron", seg=22)
    p.cyl(0.055, 0.075, at, axis="y", mat="iron", seg=10, bevel=0.006)
    for i in range(5):
        a = math.tau * i / 5 + 0.3
        p.beam(at + Vector((math.cos(a) * 0.04, 0, math.sin(a) * 0.04)), at + Vector((math.cos(a) * 0.215, 0, math.sin(a) * 0.215)), (0.035, 0.028), "iron", 0.005)
    a = math.tau * 2 / 5 + 0.3 - 0.63
    grip = at + Vector((math.cos(a) * 0.225, 0, math.sin(a) * 0.225))
    p.rod(grip, grip + Vector((0, -0.12, 0)), 0.012, "steel", seg=6)
    p.limb(grip + Vector((0, -0.055, 0)), grip + Vector((0, -0.115, 0)), 0.021, "wood", seg=8)
    p.slab(cog_line(0.15, 16, 0.025), 0.04, hub + Vector((0, 0.28, 0)), plane="xz", mat="iron", bevel=0)
    p.cyl(0.06, 0.06, hub + Vector((0, 0.29, 0)), axis="y", mat="rust_dark", seg=10, bevel=0.005)
    p.slab(cog_line(0.09, 10, 0.024), 0.04, (0.12, 0.28, 0.47), (0, 12, 0), plane="xz", mat="steel_dark", bevel=0)
    p.rod((0.12, 0.2, 0.47), (0.12, 0.33, 0.47), 0.022, "steel", seg=8)
    grow(p, 0.98)


@model("prop_crystal_bits")
def crystal_bits(m):
    # Splinters of crystal, and the stones they came out of.
    p = m.root
    luck = Random(9)
    for x, y, a, lean, long, r in ((0.0, 0.0, 30, 12, 0.13, 0.026), (0.028, -0.026, -50, 38, 0.09, 0.02), (-0.034, 0.012, 170, 40, 0.085, 0.02), (0.014, 0.036, 75, 48, 0.07, 0.016), (0.08, 0.05, 20, 78, 0.06, 0.014), (-0.075, -0.055, 230, 74, 0.055, 0.014)):
        shard(p, (x, y, 0.004), leaning(a, lean), long, r, "crystal", luck, 0, 0.38)
    for x, y, r in ((0.045, 0.01, 0.034), (-0.02, -0.035, 0.036), (-0.05, 0.045, 0.026), (0.03, -0.085, 0.02), (0.092, -0.02, 0.018)):
        boulder(p, (x, y, r * 0.2), (r, r * 0.85, r * 0.7), luck, "mine_rock", 9, 0)


# ---- The ash: what a machine can fell ----

def sprig(p, at, way, long, r, luck, forks, mat="char", seg=6, bend=0.35, low=0.1):
    """A bare branch that forks, again and again, down to twigs. `forks` is how many come off each, one number for each time."""
    at, way = Vector(at), Vector(way).normalized()
    side = way.orthogonal().normalized()
    turn = luck.random() * math.tau
    crook = (side * math.cos(turn) + way.cross(side) * math.sin(turn)) * bend
    mid = at + way * long * 0.5 + crook * long * 0.3
    end = at + way * long + UP * long * low
    last = not forks
    wood(p, [(*at, r), (*mid, r * 0.72), (*end, 0.005 if last else r * 0.5)], seg, 1 if last else 2, mat, knots=0.3)
    if last:
        return
    ahead = (end - mid).normalized()
    side = ahead.orthogonal().normalized()
    turn = luck.random() * math.tau
    for i in range(forks[0]):
        a = turn + math.tau * (i + luck.uniform(-0.2, 0.2)) / forks[0]
        out = side * math.cos(a) + ahead.cross(side) * math.sin(a)
        t = 1.0 if i == 0 else luck.uniform(0.55, 0.95)
        start = mid.lerp(end, t) if t > 0.5 else at.lerp(mid, t * 2)
        open_ = 0.45 if i == 0 else 0.95
        sprig(p, start, ahead + out * open_ + UP * 0.12, long * luck.uniform(0.6, 0.75), r * (0.56 if i == 0 else 0.5), luck, forks[1:], mat, max(4, seg - 1), bend, low)


def charred_roots(p, count, r, reach, high, luck, seg=6):
    """Roots that hold on to the ash."""
    for i in range(count):
        a = math.tau * (i + luck.uniform(-0.25, 0.25)) / count
        far, bend = reach * luck.uniform(0.75, 1.1), luck.uniform(-0.45, 0.45)
        up = high * luck.uniform(0.75, 1.15)
        spots = [(r * 0.3, 0, up, r * 0.3), (r * 0.95, 0, up * 0.42, r * 0.4), (far * 0.62, bend * 0.4, 0.024, r * 0.27), (far, bend, -0.025, r * 0.1)]
        wood(p, [(math.cos(a + b) * d, math.sin(a + b) * d, z, w) for d, b, z, w in spots], seg, 2, "char", knots=0.25)


@model("prop_tree_burnt")
def tree_burnt(m):
    # It burned for a week, and it's still warm.
    p = m.root
    luck = Random(3)
    wood(p, [(0, 0, -0.03, 0.19), (0, 0, 0.08, 0.15), (0.03, 0.01, 0.28, 0.115), (-0.03, 0.01, 0.5, 0.105), (0, 0, 0.7, 0.1), (0.01, 0, 0.8, 0.055)], 14, 3, "char", ridges=5, knots=0.35, twist=1.2)
    charred_roots(p, 7, 0.16, 0.38, 0.24, luck)
    tree = solid(p)
    for a, z, long, wind, wide in ((-50, 0.2, 0.48, 20, 0.021), (-12, 0.36, 0.34, -16, 0.015), (-92, 0.3, 0.4, 12, 0.017), (48, 0.18, 0.44, -18, 0.018), (95, 0.42, 0.28, 12, 0.015), (150, 0.22, 0.46, 18, 0.02), (215, 0.34, 0.36, -14, 0.016)):
        fissure(p, tree, [inwards(a + wind * f + (7 if i % 2 else -7), z + long * f) for i, f in enumerate((0, 0.25, 0.5, 0.75, 1.0))], wide, step=0.03)
    for a, lean, long, r, z in ((-35, 48, 0.34, 0.062, 0.6), (40, 54, 0.31, 0.056, 0.66), (110, 46, 0.34, 0.06, 0.7), (180, 56, 0.33, 0.062, 0.6), (250, 50, 0.33, 0.057, 0.68), (70, 8, 0.38, 0.062, 0.72)):
        sprig(p, (math.cos(math.radians(a)) * 0.03, math.sin(math.radians(a)) * 0.03, z), leaning(a, lean), long, r, luck, (3, 2), low=0.2)
    grow(p, 0.85)


@model("prop_tree_burnt_stump")
def tree_burnt_stump(m):
    # A chimney, now.
    p = m.root
    luck = Random(11)
    off = 3.7

    def rim(a):
        near, back = (abs((a - math.radians(b) + math.pi) % math.tau - math.pi) for b in (-48, 150))
        jag = 0.12 * noise.noise(Vector((math.cos(a) * 2.6 + off, math.sin(a) * 2.6, 0))) + 0.05 * math.sin(a * 7) + (0.05 if round(a * 22 / math.tau) % 2 else -0.03)
        high = 0.94 + jag + 0.24 * max(0, math.cos(a - math.radians(75))) ** 5
        return high - 0.42 * max(0, 1 - near / 0.62) - 0.3 * max(0, 1 - back / 0.5)

    def radius(a, t):
        r = 0.27 - 0.13 * min(t / 0.3, 1) ** 0.6 + 0.035 * max(t - 0.4, 0)
        return r * (1 + 0.1 * math.cos(a * 6 + t * 0.9) + 0.12 * noise.noise(Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, t * 2.2 + off))))
    first = hollow(p, radius, rim, 0.3, 0.76, "char", "glow_lava", 24, 8, 5, 1)
    facet(p, first, 0.3)
    charred_roots(p, 8, 0.19, 0.4, 0.26, luck)
    tree = solid(p)
    for a, z, long, wind, wide in ((-52, 0.2, 0.33, 8, 0.02), (-100, 0.16, 0.34, 18, 0.014), (0, 0.22, 0.36, -16, 0.015), (60, 0.14, 0.42, 16, 0.016), (125, 0.3, 0.4, -14, 0.014), (175, 0.12, 0.34, 18, 0.016), (230, 0.3, 0.34, -16, 0.014)):
        fissure(p, tree, [inwards(a + wind * f + (6 if i % 2 else -6), z + long * f) for i, f in enumerate((0, 0.25, 0.5, 0.75, 1.0))], wide, step=0.03)
    for x, y, r, high, lean, mat in ((-0.01, 0.01, 0.09, 0.82, (0.02, 0.02), "glow_lava"), (0.045, -0.045, 0.062, 0.6, (0.04, -0.02), "glow_orange"), (-0.05, 0.035, 0.06, 0.66, (-0.04, 0.0), "glow_orange"), (0.0, -0.06, 0.05, 0.42, (0.0, -0.02), "glow_amber"), (-0.07, 0.04, 0.042, 0.46, (-0.02, 0.0), "glow_amber")):
        flame(p, x, y, 0.3, r, high, lean, mat)


@model("prop_tree_smoker")
def tree_smoker(m):
    # A volcano for beginners.
    p = m.root
    luck = Random(19)

    def rim(a):
        near = abs((a - math.radians(-42) + math.pi) % math.tau - math.pi)
        return 0.99 + 0.05 * noise.noise(Vector((math.cos(a) * 2.4, math.sin(a) * 2.4, 6.1))) - 0.1 * max(0, 1 - near / 0.5)

    def radius(a, t):
        # It was thrown up a layer at a time.
        r = 0.27 * (1 - t) ** 1.15 + 0.125 + 0.024 * (1 - (t * 5) % 1) * (1 - 0.5 * t)
        return r * (1 + 0.08 * math.cos(a * 7 + t * 2) * (1 - 0.6 * t) + 0.22 * noise.noise(Vector((math.cos(a) * 1.8, math.sin(a) * 1.8, t * 3 + 2))))
    first = hollow(p, radius, rim, 0.84, 0.7, "basalt", "glow_lava", 20, 15, 3, 1)
    facet(p, first, 0.7)
    # Slabs of old lava lean on it, two rows of them.
    for count, far, low, high, size, lean, start in ((10, 0.33, 0.12, 0.27, 0.095, 24, 26), (7, 0.235, 0.42, 0.2, 0.07, 20, 40)):
        for i in range(count):
            a = -42 + start + (360 - 2 * start) * i / (count - 1) + luck.uniform(-5, 5)
            q = math.radians(a)
            big = high * luck.uniform(0.75, 1.2)
            hewn(p, (math.cos(q) * far, math.sin(q) * far, low), (size * 0.8, size * 1.1, big), luck, "char" if i % 3 == 1 else "basalt", 11, 0.009, (luck.uniform(-6, 6), -lean, a))
    tree = solid(p)
    lip = [(far, -42 + wind) for far, wind in ((0.09, 0), (0.14, 2), (0.2, -6), (0.26, 0), (0.32, 6), (0.38, 3), (0.44, -2), (0.48, 0))]
    fissure(p, tree, [(Vector((math.cos(math.radians(a)) * far, math.sin(math.radians(a)) * far, 1.5)), -UP) for far, a in lip], 0.046, step=0.02, proud=0.022, ends=(1.0, 1.2))
    for a, z, long, wind, wide in ((25, 0.5, 0.46, 12, 0.016), (85, 0.6, 0.36, -10, 0.014), (150, 0.42, 0.54, 14, 0.017), (215, 0.56, 0.4, -12, 0.015), (-95, 0.5, 0.46, 10, 0.014)):
        fissure(p, tree, [inwards(a + wind * f + (7 if i % 2 else -7) * (1 - f), z + long * f) for i, f in enumerate((0, 0.25, 0.5, 0.75, 1.0))], wide, step=0.025, ends=(0.0, 1.4))
    a = math.radians(-42)
    for x, y, r in ((math.cos(a) * 0.45, math.sin(a) * 0.45, 0.085), (math.cos(a) * 0.45 + 0.07, math.sin(a) * 0.45 + 0.05, 0.05)):
        p.lathe([(0, -0.02), (r, -0.02), (r * 0.92, 0.014), (r * 0.5, 0.024), (0, 0.026)], (x, y, 0), mat="glow_lava", seg=11)
    rubble(p, ((0.42, 0.18, 0.06), (0.14, 0.43, 0.055), (-0.4, 0.2, 0.06), (-0.34, -0.3, 0.06), (0.1, -0.44, 0.05)), luck, "basalt", 10, 0.007)
    grow(p, 1.0)


# ---- The ash: what a machine can crush ----

@model("prop_scrub_burnt_bush")
def scrub_burnt_bush(m):
    # Ash in the shape of a bush. A sneeze would do it.
    p = m.root
    luck = Random(27)
    clumps = [(0.19, -0.15, 0.1, 0.17, 0.17, 0.14), (-0.17, -0.18, 0.1, 0.17, 0.17, 0.15), (0.17, 0.18, 0.11, 0.17, 0.17, 0.14), (-0.19, 0.17, 0.1, 0.17, 0.17, 0.13), (0.0, 0.0, 0.16, 0.19, 0.19, 0.15),
              (0.02, -0.25, 0.08, 0.14, 0.13, 0.1), (0.25, 0.02, 0.09, 0.13, 0.14, 0.1), (-0.25, 0.0, 0.09, 0.13, 0.14, 0.12), (0.0, 0.24, 0.09, 0.14, 0.13, 0.12)]
    leaves(p, clumps, 700, long=(0.05, 0.085), wide=0.45, mats=("leaf_char", "leaf_char"), seed=28, hang=0.4, lift=0.85, extra=("leaf_ember", 0.07), below=0.1)
    for i in range(9):
        a = i * 40 + luck.uniform(-14, 14)
        q = math.radians(a)
        far = luck.uniform(0.02, 0.14)
        sprig(p, (math.cos(q) * far, math.sin(q) * far, 0.06), leaning(a, luck.uniform(15, 50)), luck.uniform(0.14, 0.19), 0.019, luck, (2,), seg=5)
    grow(p, 0.98)


def sword(p, at, a, long, up, droop, wide, luck, joints=5):
    """A long stiff leaf, folded down its middle, that leaves the ground at `up` degrees and bends over by `droop`. It's burnt at
    its foot, and a vein in it glows."""
    out = Vector((math.cos(a), math.sin(a), 0))
    side = Vector((-out.y, out.x, 0))
    spot, tone = Vector(at), luck.random()
    rows, ups = [], []
    for i in range(joints + 1):
        t = i / joints
        b = math.radians(up - droop * t * t)
        way = out * math.cos(b) + UP * math.sin(b)
        over = way.cross(side) * -1 if way.cross(side).z < 0 else way.cross(side)
        w = wide * (0.32 + 0.68 * math.sin(math.pi * min(0.12 + t * 0.62, 1) ** 1.0)) * (1 - max(t - 0.55, 0) / 0.45 * 0.98) / 2
        rows.append((spot + side * w + over * w * 0.55, spot.copy(), spot - side * w + over * w * 0.55))
        ups.append((over + UP * 0.5).normalized())
        spot = spot + way * long / joints
    points = [q for row in rows for q in row]
    faces, normals, mats = [], [], []
    for i in range(joints):
        for k in (0, 1):
            f = (3 * i + k, 3 * i + 3 + k, 3 * i + 4 + k, 3 * i + 1 + k)
            faces.append(f)
            normals.append([ups[i], ups[i + 1], ups[i + 1], ups[i]])
            mats.append("leaf_char" if i == 0 else "leaf_ember")
    # Facing the right way up, whichever way it leans.
    turned = (points[faces[0][1]] - points[faces[0][0]]).cross(points[faces[0][3]] - points[faces[0][0]]).dot(ups[0]) < 0
    skin(p, points, [f[::-1] for f in faces] if turned else faces, [n[::-1] for n in normals] if turned else normals, mats, [tone] * len(faces))
    vein = [q for i in range(1, joints) for q in (rows[i][1] + ups[i] * 0.0035 + side * wide * 0.055 * (1 - i / joints * 0.7), rows[i][1] + ups[i] * 0.0035 - side * wide * 0.055 * (1 - i / joints * 0.7))]
    faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(joints - 2)]
    skin(p, vein, [f[::-1] for f in faces] if turned else faces, [[UP] * 4] * len(faces), ["glow_lava"] * len(faces), [0.5] * len(faces))


@model("prop_scrub_ember_plant")
def scrub_ember_plant(m):
    # The one thing that likes it here.
    p = m.root
    luck = Random(33)
    for count, long, up, droop, wide, start in ((11, 0.44, 34, 62, 0.075, 0.1), (10, 0.42, 56, 66, 0.07, 0.4), (7, 0.37, 76, 40, 0.06, 0.2)):
        for i in range(count):
            a = start + math.tau * (i + luck.uniform(-0.2, 0.2)) / count
            far = luck.uniform(0.02, 0.05)
            sword(p, (math.cos(a) * far, math.sin(a) * far, 0.02), a, long * luck.uniform(0.88, 1.06), up + luck.uniform(-6, 6), droop + luck.uniform(-8, 8), wide * luck.uniform(0.9, 1.1), luck)
    for x, y, r in ((0.0, 0.0, 0.1), (0.09, 0.05, 0.06), (-0.08, 0.05, 0.06), (0.02, -0.1, 0.06)):
        boulder(p, (x, y, 0.0), (r, r, r * 0.6), luck, "char", 11, 0.005)
    rubble(p, ((0.2, -0.14, 0.03), (-0.2, 0.12, 0.028), (0.13, 0.22, 0.025), (-0.17, -0.18, 0.03)), luck, "basalt", 9, 0)


# ---- The ash: what nothing can pass ----

@model("prop_rock_obsidian")
def rock_obsidian(m):
    # Black glass, as the mountain made it.
    p = m.root
    luck = Random(10)
    hewn(p, (-0.02, 0.02, 0.36), (0.4, 0.39, 0.41), luck, "obsidian", 15, 0.012, (0, 0, 20), 0.14, -0.4)
    # Some of its sides are clearer than others.
    for i, worn in enumerate(p.wear):
        if not worn and i % 3 == 1:
            p.mats[i] = "glass_dark"
    for x, y, z, r, lean in ((0.31, -0.26, 0.14, (0.13, 0.15, 0.22), (12, -14, 30)), (-0.33, -0.27, 0.12, (0.12, 0.13, 0.19), (14, 12, 10)), (0.3, 0.3, 0.1, (0.13, 0.12, 0.17), (-14, -12, 50)), (-0.33, 0.3, 0.12, (0.12, 0.13, 0.2), (-12, 14, 70)), (0.04, -0.4, 0.05, (0.09, 0.07, 0.1), (0, 0, 20))):
        hewn(p, (x, y, z), r, luck, "obsidian", 11, 0.008, lean, 0.2)
    for x, y, r in ((0.43, -0.05, 0.04), (0.18, -0.44, 0.03), (-0.2, -0.42, 0.035), (-0.43, 0.02, 0.035), (0.05, 0.44, 0.04)):
        hewn(p, (x, y, r * 0.3), (r, r * 0.7, r), luck, "obsidian", 9, 0.003, (20, 10, luck.uniform(0, 180)))
    grow(p, 0.92)


@model("prop_rock_basalt_columns")
def rock_basalt_columns(m):
    # Six-sided, all of them, and nobody made them.
    p = m.root
    luck = Random(15)
    apart = 0.205
    spots = {}
    for i in range(-5, 6):
        for j in range(-5, 6):
            spots[i, j] = Vector((apart * (i + j * 0.5) + 0.02 + luck.uniform(-0.016, 0.016), apart * j * 0.866 + luck.uniform(-0.016, 0.016), 0))
    around = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))
    for (i, j), c in sorted(spots.items()):
        if c.length > 0.385:
            continue
        line = []
        for (a, b), (d, e) in zip(around, around[1:] + around[:1]):
            q = (c + spots[i + a, j + b] + spots[i + d, j + e]) / 3
            line.append(c + (q - c) * 0.965)
        far = (c - Vector((-0.1, 0.09, 0))).length
        top = max(0.12, 0.92 - 1.25 * far + luck.uniform(-0.13, 0.13))
        z, first = -0.03, len(p.faces)
        while z < top - 0.01:
            # They break across, here and there.
            up = min(top, z + luck.uniform(0.2, 0.42))
            if top - up < 0.1:
                up = top
            shift = Vector((luck.uniform(-0.006, 0.006), luck.uniform(-0.006, 0.006), 0)) if z > 0 else Vector()
            tilt = Vector((luck.uniform(-0.16, 0.16), luck.uniform(-0.16, 0.16), 0)) if up == top else Vector()
            points = [q + shift + UP * z for q in line] + [q + shift + UP * (up + tilt.dot(q - c)) for q in line]
            p._solid(points, [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)] + [(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)], (0, 0, 0), (0, 0, 0), "basalt", 0.009)
            z = up
        facet(p, first, 0.8)

    def fallen(q):
        q.cyl(0.085, 0.22, mat="basalt", seg=6, bevel=0.009)
    p._placed(fallen, placed((0.36, -0.32, 0.06), (0, 90, 62)))
    rubble(p, ((0.42, 0.1, 0.045), (-0.3, -0.37, 0.05), (0.13, -0.43, 0.04), (0.28, 0.37, 0.045), (-0.42, 0.14, 0.035)), luck, "basalt", 10, 0.006)


@model("prop_rock_lava_boulder")
def rock_lava_boulder(m):
    # Cool on the outside.
    p = m.root
    luck = Random(24)
    planes = sides((0.44, 0.43, 0.47), luck, 26, 0.1, -0.31)
    seeds = [Vector((w.x * 0.3, w.y * 0.3, w.z * 0.29)) for w in spread(15, luck, 1.1)]
    cracked(p, (0, 0, 0.28), planes, seeds, 0.032, "char", "glow_lava", 0.03, luck, 0.016, 0.014)
    for x, y, r in ((0.36, -0.33, 0.09), (-0.37, -0.31, 0.08), (0.38, 0.3, 0.075), (-0.34, 0.36, 0.085)):
        hewn(p, (x, y, r * 0.35), (r, r * 0.85, r * 0.8), luck, "char", 12, 0.008)
    for x, y, r in ((0.06, -0.38, 0.09), (0.15, -0.41, 0.05), (0.4, 0.05, 0.075), (-0.39, 0.0, 0.08), (-0.04, 0.39, 0.085)):
        p.lathe([(0, -0.02), (r, -0.02), (r * 0.9, 0.012), (0, 0.022)], (x, y, 0), (0, 0, x * 400), mat="glow_lava", seg=9)


@model("prop_cinders")
def cinders(m):
    # A few that fell out of the sky, and haven't gone out.
    p = m.root
    luck = Random(41)
    for x, y, r in ((0.0, 0.0, 0.05), (0.075, 0.03, 0.034), (-0.06, 0.045, 0.036), (0.03, -0.075, 0.03), (-0.07, -0.045, 0.026), (0.09, -0.045, 0.018), (-0.01, 0.09, 0.02)):
        first = len(p.faces)
        boulder(p, (x, y, r * 0.4), (r, r * 0.9, r * 0.75), luck, "char", 11, 0, (0, 0, luck.uniform(0, 180)))
        # Each has a side or two where it broke, and that's still hot.
        a = luck.random() * math.tau
        hot = [Vector((math.cos(b), math.sin(b), 0.35)).normalized() for b in (a, a + 2.4)]
        for i in range(first, len(p.faces)):
            if max(p.normals[i][0].dot(h) for h in hot) > 0.8:
                p.mats[i] = "glow_lava"


# ---- The works: what a machine can fell ----

@model("prop_tree_works_lamp")
def tree_works_lamp(m):
    # The light over a door that isn't here any more.
    p = m.root
    x = -0.1
    p.box((0.4, 0.4, 0.03), (x, 0, 0.012), mat="steel_dark", bevel=0.006)
    p.box((0.29, 0.29, 0.25), (x, 0, 0.145), mat="works_grey", bevel=0.012)
    for u, at in (((0, 1, 0), (1, 0)), ((-1, 0, 0), (0, 1)), ((0, -1, 0), (-1, 0)), ((1, 0, 0), (0, -1))):
        hazard(p, (x + at[0] * 0.1465, at[1] * 0.1465, 0.15), u, UP, 0.265, 0.2, 4)
    p.box((0.29, 0.29, 0.07), (x, 0, 0.3), mat="works_grey", taper=(0.5, 0.5), bevel=0.01)
    studs(p, [(x + a * 0.17, b * 0.17, 0.027) for a in (-1, 1) for b in (-1, 1)], 0.022, "z", "steel")
    # The post, bent over at the top.
    p.cyl(0.062, 0.07, (x, 0, 0.35), mat="steel_dark", seg=12, bevel=0.007)
    p.pipe([(x, 0, 0.3), (x, 0, 0.8), (x, 0, 1.26), (x + 0.03, 0, 1.39), (x + 0.13, 0, 1.44), (x + 0.24, 0, 1.4), (x + 0.27, 0, 1.31)], 0.038, "works_grey", 10, 3)
    p.cyl(0.047, 0.16, (x, 0, 0.72), mat="works_red", seg=12, bevel=0.006)
    for z in (0.6, 0.98, 1.2):
        p.cyl(0.048, 0.035, (x, 0, z), mat="steel_dark", seg=12, bevel=0.005)
    # A switch, and its wire.
    p.box((0.05, 0.1, 0.14), (x + 0.05, 0, 0.98), mat="steel_dark", bevel=0.007)
    p.box((0.01, 0.075, 0.1), (x + 0.077, 0, 0.985), mat="yellow", bevel=0.003)
    p.box((0.035, 0.02, 0.045), (x + 0.09, 0, 0.995), (0, 30, 0), mat="works_red", bevel=0.004)
    p.pipe([(x + 0.05, 0.0, 1.04), (x + 0.075, 0.03, 1.15), (x + 0.045, 0.045, 1.28), (x + 0.1, 0.045, 1.4), (x + 0.2, 0.035, 1.42)], 0.011, "rubber", 5, 3)
    p.pipe([(x + 0.05, 0.02, 0.92), (x + 0.06, 0.055, 0.75), (x + 0.045, 0.04, 0.5), (x + 0.1, 0.05, 0.33), (x + 0.16, 0.06, 0.2), (x + 0.24, 0.12, 0.02)], 0.011, "rubber", 5, 3)
    # The lamp in its cage.
    q = x + 0.27
    p.lathe([(0, 1.33), (0.045, 1.33), (0.05, 1.27), (0.075, 1.24), (0.155, 1.15), (0.16, 1.125), (0.14, 1.125), (0.06, 1.19), (0, 1.2)][::-1], (q, 0, 0), mat="works_grey", seg=16)
    p.lathe([(0, 0.95), (0.05, 0.965), (0.085, 1.02), (0.092, 1.08), (0.075, 1.15), (0.05, 1.2), (0, 1.2)], (q, 0, 0), mat="glow_white", seg=12)
    for (a, b, _), _turn in ring_of(6, 0.112, 15):
        p.pipe([(q + a * 1.05, b * 1.05, 1.15), (q + a, b, 1.03), (q + a * 0.72, b * 0.72, 0.95), (q + a * 0.15, b * 0.15, 0.925)], 0.008, "steel_dark", 4, 2)
    p.ring(0.113, 0.009, (q, 0, 1.05), mat="steel_dark", seg=14, sides=4)
    p.cyl(0.03, 0.02, (q, 0, 0.925), mat="steel_dark", seg=8, bevel=0.003)


@model("prop_tree_robot_arm")
def tree_robot_arm(m):
    # It built mechs for eleven years. Then one day it stopped to think.
    p = m.root
    x = 0.0
    p.box((0.52, 0.52, 0.05), (x, 0, 0.02), mat="steel_dark", bevel=0.01)
    for u, at in (((0, 1, 0), (1, 0)), ((0, -1, 0), (-1, 0)), ((-1, 0, 0), (0, 1)), ((1, 0, 0), (0, -1))):
        hazard(p, (x + at[0] * 0.2, at[1] * 0.2, 0.0475), u, Vector((-at[0], -at[1], 0)), 0.36 if at[0] else 0.28, 0.07, 6)
    studs(p, [(x + a * 0.225, b * 0.225, 0.045) for a in (-1, 1) for b in (-1, 1)], 0.02, "z", "steel")
    p.lathe([(0, 0.04), (0.175, 0.04), (0.165, 0.09), (0.14, 0.12), (0.14, 0.18), (0, 0.18)], (x, 0, 0), mat="works_grey", seg=18, bevel=0.007)
    p.cyl(0.165, 0.06, (x, 0, 0.21), mat="yellow", seg=20, bevel=0.008)
    p.cyl(0.145, 0.04, (x, 0, 0.255), mat="steel_dark", seg=18, bevel=0.006)
    # The shoulder: two cheeks, and a motor through them.
    low, elbow, wrist = Vector((x, 0, 0.42)), Vector((x - 0.2, 0, 0.98)), Vector((x + 0.36, 0, 1.2))
    for s in (-1, 1):
        p.slab([(-0.12, -0.17), (0.12, -0.17), (0.1, 0.0), (0.055, 0.085), (-0.055, 0.085), (-0.1, 0.0)], 0.045, low + Vector((0, s * 0.1, 0)), plane="xz", mat="works_grey", bevel=0.009)
        p.cyl(0.08, 0.05, low + Vector((0, s * 0.14, 0)), axis="y", mat="yellow" if s < 0 else "works_red", seg=16, bevel=0.007)
        p.cyl(0.04, 0.07, low + Vector((0, s * 0.145, 0)), axis="y", mat="steel_dark", seg=10, bevel=0.005)
    p.cyl(0.07, 0.24, low, axis="y", mat="steel_dark", seg=14, bevel=0)

    def limb(a, b, wide, end, mat, band):
        """One length of the arm: a box girder that thins, with a panel on each side and a painted band."""
        way = b - a
        up = Vector((-way.z, 0, way.x)).normalized()
        both(lambda s: p.hull([a + up * i * wide + Vector((0, s * (0.012 + 0.05 * j), 0)) for i in (-1, 1) for j in (0, 1)] + [b + up * i * end + Vector((0, s * (0.012 + 0.042 * j), 0)) for i in (-1, 1) for j in (0, 1)], mat=mat, bevel=0.01))
        q, r = a.lerp(b, 0.12), a.lerp(b, 0.9)
        p.hull([q + up * i * wide * 0.7 + Vector((0, j * 0.03, 0)) for i in (-1, 1) for j in (-1, 1)] + [r + up * i * end * 0.7 + Vector((0, j * 0.03, 0)) for i in (-1, 1) for j in (-1, 1)], mat="dark", bevel=0)
        q, r = a.lerp(b, band[0]), a.lerp(b, band[1])
        w, e = wide + (end - wide) * band[0], wide + (end - wide) * band[1]
        p.hull([q + up * i * (w + 0.007) + Vector((0, j * 0.066, 0)) for i in (-1, 1) for j in (-1, 1)] + [r + up * i * (e + 0.007) + Vector((0, j * 0.063, 0)) for i in (-1, 1) for j in (-1, 1)], mat=band[2], bevel=0.008)
    limb(low, elbow, 0.075, 0.058, "works_grey", (0.36, 0.62, "works_red"))
    # The elbow, with a weight behind it.
    for s in (-1, 1):
        p.cyl(0.092, 0.05, elbow + Vector((0, s * 0.085, 0)), axis="y", mat="works_grey", seg=16, bevel=0.007)
        p.cyl(0.055, 0.06, elbow + Vector((0, s * 0.1, 0)), axis="y", mat="steel_dark", seg=10, bevel=0.006)
    p.cyl(0.08, 0.17, elbow, axis="y", mat="steel_dark", seg=14, bevel=0)
    back = (elbow - wrist).normalized()
    p.beam(elbow + back * 0.02, elbow + back * 0.17, (0.15, 0.12), "yellow", 0.012)
    p.cyl(0.05, 0.07, elbow + back * 0.19, axis=back, mat="steel_dark", seg=12, bevel=0.006)
    limb(elbow, wrist, 0.066, 0.045, "works_grey", (0.3, 0.44, "yellow"))
    # The wrist, and a claw that hangs down asleep.
    both(lambda s: p.cyl(0.056, 0.03, wrist + Vector((0, s * 0.066, 0)), axis="y", mat="yellow", seg=14, bevel=0.005))
    p.cyl(0.05, 0.13, wrist, axis="y", mat="steel_dark", seg=12, bevel=0.005)
    hand = wrist + Vector((0.035, 0, -0.2))
    p.rod(wrist, hand, 0.034, "works_grey", seg=10)
    p.cyl(0.052, 0.035, wrist.lerp(hand, 0.5), axis=hand - wrist, mat="works_red", seg=12, bevel=0.005)
    p.box((0.08, 0.15, 0.055), hand, (0, 10, 0), mat="steel_dark", bevel=0.009)
    for s in (-1, 1):
        p.slab([(s * 0.035, 0.02), (s * 0.075, 0.0), (s * 0.085, -0.07), (s * 0.05, -0.14), (s * 0.015, -0.165), (s * 0.028, -0.115), (s * 0.05, -0.065), (s * 0.04, -0.01)], 0.045, hand + Vector((0.004, 0, -0.015)), (0, 10, 0), plane="yz", mat="yellow", bevel=0.005)
    # Hoses down its back, and one small light that's still on.
    p.pipe([elbow + Vector((0.12, 0.09, 0.09)), elbow + Vector((-0.02, 0.11, 0.13)), elbow + Vector((-0.13, 0.08, 0.0)), (x - 0.29, 0.06, 0.68), (x - 0.24, 0.05, 0.42), (x - 0.13, 0.05, 0.24)], 0.017, "rubber", 6, 4)
    p.pipe([elbow + Vector((0.12, -0.09, 0.09)), elbow + Vector((-0.02, -0.12, 0.12)), elbow + Vector((-0.15, -0.08, -0.04)), (x - 0.32, -0.05, 0.62), (x - 0.25, -0.05, 0.4), (x - 0.13, -0.05, 0.24)], 0.014, "works_red", 6, 4)
    p.box((0.06, 0.12, 0.07), (x + 0.15, 0, 0.13), mat="steel_dark", bevel=0.007)
    p.dome(0.017, (x + 0.18, -0.025, 0.14), mat="glow_red", axis="x", seg=8)
    p.dome(0.012, (x + 0.18, 0.025, 0.14), mat="black", axis="x", seg=8)
    grow(p, 1.02)


@model("prop_tree_valve_stack")
def tree_valve_stack(m):
    # It goes from the floor to the ceiling, wherever the ceiling went.
    p = m.root
    r = 0.115
    p.lathe([(0, -0.02), (0.23, -0.02), (0.23, 0.03), (0, 0.03)], mat="steel_dark", seg=18, bevel=0.007)
    for (a, b, _), _turn in ring_of(8, 0.195, 10):
        p.cyl(0.02, 0.03, (a, b, 0.04), mat="steel", seg=6, bevel=0.003)
    p.lathe([(0, 0.02), (r * 1.25, 0.02), (r, 0.08), (r, 1.3), (r * 0.72, 1.3), (r * 0.72, 1.1), (0, 1.1)], mat="works_grey", seg=16)
    p.cyl(r * 0.71, 0.01, (0, 0, 1.105), mat="dark", seg=14, bevel=0)
    for z in (0.36, 0.95):
        flange(p, (0, 0, z), 0.185)
    p.lathe([(r * 0.74, 1.28), (0.18, 1.28), (0.18, 1.33), (r * 0.74, 1.33), (r * 0.74, 1.28)], mat="works_grey", seg=16)
    for (a, b, _), _turn in ring_of(8, 0.15, 22):
        p.cyl(0.013, 0.07, (a, b, 1.305), mat="steel_dark", seg=6, bevel=0)
    # The body of the valve, and the wheel.
    p.lathe([(0, 0.42), (0.125, 0.42), (0.158, 0.5), (0.165, 0.65), (0.158, 0.8), (0.125, 0.89), (0, 0.89)], mat="works_grey", seg=16)
    for z in (0.52, 0.78):
        p.cyl(0.168, 0.028, (0, 0, z), mat="steel_dark", seg=16, bevel=0.006)
    p.cyl(0.095, 0.1, (0.17, 0, 0.65), axis="x", mat="works_grey", seg=14, bevel=0.007)
    p.cyl(0.115, 0.03, (0.222, 0, 0.65), axis="x", mat="steel_dark", seg=14, bevel=0.005)
    for (a, b, _), _turn in ring_of(6, 0.095, 0):
        p.cyl(0.012, 0.03, (0.238, a, 0.65 + b), axis="x", mat="steel", seg=6, bevel=0)
    p.rod((0.2, 0, 0.65), (0.4, 0, 0.65), 0.024, "steel", seg=8)
    p.ring(0.17, 0.021, (0.36, 0, 0.65), axis="x", mat="red", seg=20, sides=7)
    for i in range(5):
        a = math.tau * i / 5 + 0.3
        p.rod((0.352, 0, 0.65), (0.36, math.cos(a) * 0.165, 0.65 + math.sin(a) * 0.165), 0.014, "red", seg=6)
    p.cyl(0.042, 0.05, (0.36, 0, 0.65), axis="x", mat="red", seg=10, bevel=0.006)
    # A branch that was never joined to anything, and a gauge.
    p.cyl(0.07, 0.2, (0, -0.2, 0.65), axis="y", mat="works_grey", seg=12, bevel=0)
    flange(p, (0, -0.3, 0.65), 0.115, "-y", "steel_dark", 0.025, 6, seg=12)
    p.dome(0.06, (0, -0.33, 0.65), mat="works_red", squash=(1, 1, 0.4), seg=12, axis="-y")
    p.pipe([(0, 0.08, 1.12), (0, 0.19, 1.12), (0, 0.22, 1.17)], 0.016, "brass", 6, 3)
    gauge(p, (0.01, 0.22, 1.24), 0.075, "x")
    p.pipe([(0, -0.09, 0.22), (0, -0.2, 0.22), (0, -0.23, 0.18), (0, -0.23, -0.02)], 0.024, "copper", 8, 3)
    p.cyl(0.036, 0.03, (0, -0.225, 0.13), mat="brass", seg=8, bevel=0.004)
    # Bands of paint, to say what's in it.
    for z, mat in ((0.17, "yellow"), (0.24, "yellow"), (1.05, "works_red"), (1.2, "yellow")):
        p.cyl(r + 0.004, 0.035, (0, 0, z), mat=mat, seg=16, bevel=0.002)


# ---- The works: what a machine can crush ----

@model("prop_scrub_cable_coil")
def scrub_cable_coil(m):
    # Forty yards of cable, and both ends of it on the outside.
    p = m.root
    luck = Random(20)

    def turns(rows, wire, mat, first=(), last=(), each=16, start=0.0):
        """Winds a cable round and round. `rows` is the radius of each turn, and how high it lies. `first` and `last` are where
        its ends go."""
        spots = []
        for i, (r, z) in enumerate(rows):
            r2, z2 = rows[min(i + 1, len(rows) - 1)]
            for k in range(each):
                t = k / each
                s = max(0, (t - 0.6) / 0.4)
                a = start + math.tau * t
                rough = noise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, i * 1.9))) * 0.035
                spots.append(Vector((math.cos(a) * (r + (r2 - r) * s + rough), math.sin(a) * (r + (r2 - r) * s + rough), z + (z2 - z) * s + abs(rough) * 0.35)))
        if first:
            spots = [q.to_3d() for q in curve([(*q, 0) for q in first] + [(*spots[0], 0)], 3)[:-1]] + spots
        spots += [q.to_3d() for q in curve([(*spots[-1], 0)] + [(*q, 0) for q in last], 3)[1:]]
        p.pipe(spots, wire, mat, 8, 1)
    rows = [(r, 0.03 + 0.045 * k) for k, line in enumerate(((0.2, 0.35), (0.335, 0.215), (0.21, 0.262, 0.315), (0.29, 0.235))) for r in line]
    turns(rows, 0.027, "rubber", last=[(0.24, 0.07, 0.22), (0.31, 0.15, 0.17), (0.37, 0.19, 0.08), (0.41, 0.14, 0.03), (0.42, 0.05, 0.028)])
    turns([(0.27, 0.215), (0.24, 0.235)], 0.02, "works_red", first=[(0.36, -0.27, 0.02), (0.38, -0.19, 0.05), (0.35, -0.1, 0.14), (0.3, -0.05, 0.2)], last=[(0.2, 0.08, 0.26), (0.1, 0.13, 0.24), (0.02, 0.1, 0.12), (-0.03, 0.02, 0.03)], start=0.1)
    turns([(0.33, 0.175)], 0.018, "yellow", first=[(-0.38, -0.2, 0.02), (-0.41, -0.1, 0.04), (-0.4, 0.0, 0.12)], last=[(-0.31, 0.02, 0.22), (-0.24, 0.12, 0.27), (-0.2, 0.2, 0.24), (-0.27, 0.27, 0.2), (-0.35, 0.28, 0.09), (-0.4, 0.23, 0.02)], start=math.pi)
    # The plug.
    p.cyl(0.046, 0.09, (0.42, -0.02, 0.045), (0, 0, 0), axis=(0.05, -1, 0), mat="black", seg=12, bevel=0.006)
    p.cyl(0.052, 0.022, (0.418, -0.06, 0.047), axis=(0.05, -1, 0), mat="works_red", seg=12, bevel=0.004)
    for a in (90, 210, 330):
        q = math.radians(a)
        p.cyl(0.009, 0.05, (0.416 + math.cos(q) * 0.024, -0.09, 0.047 + math.sin(q) * 0.024), axis="y", mat="brass", seg=6, bevel=0)
    for at, way, mat in (((0.36, -0.27, 0.02), (-0.2, -1, 0), "works_red"), ((-0.38, -0.2, 0.02), (0.3, -1, 0), "yellow"), ((-0.4, 0.23, 0.02), (-0.4, -1, 0), "yellow")):
        way = Vector(way).normalized()
        p.rod(Vector(at), Vector(at) + way * 0.045, 0.009, "copper", seg=5)
    # Two ties that somebody took the trouble to put on.
    for a in (0.75, 2.75, 4.7):
        c = Vector((math.cos(a), math.sin(a), 0))
        p.pipe([c * r + UP * z for r, z in ((0.165, 0.02), (0.162, 0.2), (0.225, 0.268), (0.31, 0.25), (0.385, 0.18), (0.4, 0.08), (0.395, 0.0))], 0.011, "canvas", 5, 2)


@model("prop_scrub_scrap_bits")
def scrub_scrap_bits(m):
    # The sweepings.
    p = m.root
    luck = Random(52)
    boulder(p, (0, 0, -0.02), (0.33, 0.33, 0.17), luck, "dark", 18, 0)

    def on(a, far, make, turn=(0, 0, 0), up=0.0, tilt=None):
        """Lays something flat on the heap, `far` from its middle at the angle `a`, tilted as the heap is."""
        q = math.radians(a)
        z = 0.17 * max(0, 1 - (far / 0.4) ** 1.7) + 0.02 + up
        steep = tilt if tilt is not None else 42 * min(1, far / 0.34)
        p._placed(make, placed((math.cos(q) * far, math.sin(q) * far, z), (0, steep, a)) @ placed((0, 0, 0), turn))

    def cog(r, mat, teeth=9):
        def make(q):
            q.slab(cog_line(r, teeth, r * 0.24), 0.035, mat=mat, bevel=0)
            q.lathe([(r * 0.62, 0.0175), (r * 0.5, 0.008), (r * 0.36, 0.008), (r * 0.36, 0.03), (0, 0.03)], mat=mat, seg=10)
            q.cyl(r * 0.17, 0.064, mat="black", seg=8, bevel=0)
        return make

    def plate(x, y, mat, spots="steel_dark"):
        def make(q):
            q.slab([(-x, -y), (x * 0.8, -y), (x, -y * 0.6), (x, y), (-x * 0.5, y), (-x, y * 0.5)], 0.016, mat=mat, bevel=0.004)
            studs(q, [(i * x * 0.72, j * y * 0.6, 0.008) for i in (-1, 1) for j in (-1, 1)], 0.013, "z", spots)
        return make

    def pipe(r, long, mat):
        def make(q):
            q.tube(r, long, r * 0.3, axis="x", mat=mat, seg=10, bevel=0.003)
            q.cyl(r * 1.35, r * 0.8, (long * 0.3, 0, 0), axis="x", mat=mat, seg=10, bevel=0.003)
        return make

    def angle(long, mat):
        def make(q):
            q.box((long, 0.07, 0.012), (0, 0.03, 0), mat=mat, bevel=0.002)
            q.box((long, 0.012, 0.07), (0, 0, 0.03), mat=mat, bevel=0.002)
        return make

    def wound(r, long, mat="steel"):
        return lambda q: spring(q, (-long / 2, 0, r * 0.6), (long / 2, 0, r * 0.6), r, 5, 0.0085, mat)

    def nut(q):
        q.lathe([(0.026, -0.016), (0.05, -0.016), (0.05, 0.016), (0.026, 0.016), (0.026, -0.016)], mat="steel", seg=6)
    on(-45, 0.27, cog(0.12, "rust"), (0, 0, 10))
    on(-92, 0.27, plate(0.12, 0.085, "works_grey"), (6, 0, 30))
    on(-8, 0.28, plate(0.1, 0.09, "iron", "steel"), (-8, 6, 65))
    on(35, 0.27, cog(0.095, "steel_dark", 8), (8, 0, 0))
    on(78, 0.27, pipe(0.04, 0.24, "rust"), (0, 0, 70), 0.02)
    on(125, 0.27, plate(0.12, 0.08, "works_red"), (0, 8, 20))
    on(170, 0.27, cog(0.115, "iron", 10), (0, -6, 0))
    on(215, 0.27, plate(0.1, 0.09, "steel_dark", "steel"), (8, 0, 80))
    on(248, 0.33, pipe(0.032, 0.2, "copper"), (0, 0, 62), 0.0, 10)
    on(-68, 0.1, cog(0.085, "brass", 8), (6, 14, 0), 0.03)
    on(20, 0.13, wound(0.036, 0.2), (0, 0, 115), 0.03)
    on(150, 0.12, angle(0.3, "rust"), (14, -14, 40), 0.02)
    on(260, 0.05, plate(0.085, 0.07, "rust"), (24, 10, 10), 0.05)
    on(70, 0.08, angle(0.24, "works_grey"), (0, -34, 100), 0.05)
    on(-28, 0.4, wound(0.03, 0.15), (0, 0, 80), -0.01, 0)
    on(105, 0.4, nut, (0, 0, 10), 0.0, 4)
    on(-120, 0.4, nut, (0, 0, 40), 0.0, 4)
    on(8, 0.41, nut, (14, 0, 0), 0.0, 4)
    on(195, 0.41, cog(0.05, "steel", 7), (0, 0, 0), 0.0, 3)
    grow(p, 1.0)


# ---- The works: what nothing can pass ----

@model("prop_rock_boiler_tank")
def rock_boiler_tank(m):
    # Nobody knows what's in it, and nobody has offered to look.
    p = m.root
    r = 0.325
    p.lathe([(0, -0.02), (0.39, -0.02), (0.39, 0.04), (0, 0.04)], mat="steel_dark", seg=20, bevel=0.008)
    for i in range(4):
        a = 45 + 90 * i
        q = math.radians(a)
        p.box((0.09, 0.1, 0.16), (math.cos(q) * 0.31, math.sin(q) * 0.31, 0.1), (0, 0, a), mat="steel_dark", taper=(0.75, 0.8), bevel=0.008)
    p.lathe([(0, 0.08), (0.2, 0.09), (0.3, 0.14), (r, 0.19), (r, 0.32), (r, 0.46), (r, 0.6), (0.31, 0.68), (0.255, 0.745), (0.17, 0.785), (0.08, 0.8), (0, 0.802)], mat="works_grey", seg=22)
    # Plates riveted over each other.
    for z in (0.2, 0.4, 0.605):
        p.lathe([(r - 0.01, z - 0.026), (r + 0.012, z - 0.026), (r + 0.012, z + 0.026), (r - 0.01, z + 0.026)], mat="steel_dark", seg=22)
        for (a, b, _), _t in ring_of(16, r + 0.012, 10):
            dot(p, (a, b, z), (a, b, 0), 0.0155, "steel")
    for a, z in ((100, 0.3), (200, 0.3), (330, 0.3), (60, 0.5), (150, 0.5), (285, 0.5)):
        q = math.radians(a)
        p.box((0.02, 0.05, 0.17), (math.cos(q) * r, math.sin(q) * r, z), (0, 0, a), mat="steel_dark", bevel=0.004)
    # A round door in front, shut with four bolts.
    p.cyl(0.125, 0.06, (r - 0.005, 0, 0.42), axis="x", mat="works_red", seg=18, bevel=0.009)
    p.cyl(0.085, 0.03, (r + 0.032, 0, 0.42), axis="x", mat="steel_dark", seg=14, bevel=0.007)
    for (a, b, _), _t in ring_of(6, 0.104, 0):
        p.cyl(0.013, 0.024, (r + 0.032, a, 0.42 + b), axis="x", mat="steel", seg=6, bevel=0)
    p.pipe([(r + 0.04, -0.045, 0.42), (r + 0.085, -0.04, 0.42), (r + 0.085, 0.04, 0.42), (r + 0.04, 0.045, 0.42)], 0.012, "steel", 6, 2)
    # Gauges, in the red.
    for a, z, big in ((-38, 0.63, 0.07), (-66, 0.52, 0.055)):
        q = math.radians(a)
        way = Vector((math.cos(q), math.sin(q), 0))

        def dial(g, big=big):
            g.rod((-0.05, 0, 0), (0.05, 0, 0), 0.016, "brass", seg=6)
            gauge(g, (0.055, 0, 0), big, "x")
        p._placed(dial, Matrix.Translation(way * r + UP * z) @ Matrix.Rotation(q, 4, "Z"))
    # The big pipe out of the top, down one side.
    p.cyl(0.095, 0.045, (0, 0.03, 0.805), mat="steel_dark", seg=14, bevel=0.006)
    p.pipe([(0, 0.03, 0.78), (0, 0.04, 0.86), (0, 0.11, 0.895), (0, 0.27, 0.89), (0, 0.37, 0.85), (0, 0.395, 0.74), (0, 0.395, 0.4), (0, 0.395, 0.02)], 0.05, "works_grey", 10, 2)
    for z in (0.62, 0.25):
        flange(p, (0, 0.395, z), 0.078, "z", "steel_dark", 0.022, 5, seg=10)
    p.box((0.05, 0.1, 0.03), (0, 0.34, 0.44), mat="steel_dark", bevel=0.005)
    # Another, with a wheel on it, down the other.
    p.pipe([(-0.08, -0.3, 0.52), (-0.08, -0.385, 0.51), (-0.08, -0.405, 0.42), (-0.08, -0.405, 0.02)], 0.036, "copper", 8, 2)
    p.cyl(0.055, 0.09, (-0.08, -0.405, 0.28), mat="brass", seg=10, bevel=0.007)
    p.rod((-0.08, -0.405, 0.28), (0.03, -0.42, 0.28), 0.014, "steel", seg=6)
    handwheel(p, (0.03, -0.42, 0.28), 0.066, "x", "red")
    # What sits on top, and a stub at the back with a lid on.
    p.cyl(0.035, 0.09, (0.13, -0.1, 0.8), mat="brass", seg=10, bevel=0.005)
    p.cyl(0.05, 0.03, (0.13, -0.1, 0.845), mat="brass", seg=10, bevel=0.005)
    p.coil((0.13, -0.1, 0.855), (0.13, -0.1, 0.92), 0.026, 2.5, 0.009, "steel", 3)
    p.cyl(0.032, 0.014, (0.13, -0.1, 0.925), mat="red", seg=10, bevel=0.003)
    p.cyl(0.075, 0.1, (-r - 0.02, 0.05, 0.34), axis="x", mat="works_grey", seg=12, bevel=0)
    flange(p, (-r - 0.075, 0.05, 0.34), 0.11, "-x", "steel_dark", 0.022, 6, seg=10)
    for z in (0.2, 0.27, 0.34, 0.41, 0.48, 0.55, 0.62):      # A ladder.
        p.rod((-r - 0.05, -0.2, z), (-r - 0.05 + 0.03, -0.09, z), 0.009, "steel", seg=5)
    for y, dx in ((-0.2, 0), (-0.09, 0.03)):
        p.rod((-r - 0.05 + dx, y, 0.02), (-r - 0.05 + dx, y, 0.67), 0.012, "steel", seg=6)
        p.rod((-r - 0.05 + dx, y, 0.66), (-r + 0.12, y * 0.8, 0.7), 0.012, "steel", seg=6)
    grow(p, 0.97)


def crate(s, mat, frame, high=None):
    """A wooden crate with planked sides."""
    h = high or s

    def make(q):
        t = s * 0.1
        q.box((s * 0.9, s * 0.9, h * 0.94), (0, 0, h / 2), mat="dark", bevel=0)
        for a in range(4):
            turn = Matrix.Rotation(math.pi / 2 * a, 4, "Z")

            def side(g):
                n = 4
                for i in range(n):
                    g.box((0.014, s * 0.9, h * 0.86 / n - 0.007), (s * 0.458, 0, h * 0.07 + h * 0.86 * (i + 0.5) / n), mat=mat, bevel=0)
                for z in (t * 0.5, h - t * 0.5):
                    g.box((t * 0.42, s - t * 0.5, t), (s * 0.5 - t * 0.21, 0, z), mat=frame, bevel=0.005)
                g.box((t * 0.42, t, h - t * 1.9), (s * 0.5 - t * 0.21, s * 0.5 - t * 0.5, h / 2), mat=frame, bevel=0)
                g.box((t * 0.42, t * 0.6, h - t * 1.9), (s * 0.5 - t * 0.21, -s * 0.5 + t * 0.72, h / 2), mat=frame, bevel=0)
                e = s * 0.5 - t * 1.15
                g.beam((s * 0.475, -e, t * 1.2), (s * 0.475, e, h - t * 1.2), (t * 0.9, t * 0.36), frame, 0.004)
            q._placed(side, turn)
        for i in range(5):
            q.box((s * 0.92, s * 0.92 / 5 - 0.007, 0.018), (0, s * 0.92 * ((i + 0.5) / 5 - 0.5), h - 0.006), mat=mat, bevel=0)
        for x in (-1, 1):
            q.box((t, s * 0.9, 0.022), (x * s * 0.33, 0, h + 0.004), mat=frame, bevel=0.004)
    return make


def steel_crate(s, mat, stripe, high=None, sharp=0.006):
    """A steel one, ribbed, with a band of paint across it."""
    h = high or s

    def make(q):
        t = s * 0.09
        q.box((s * 0.94, s * 0.94, h * 0.96), (0, 0, h / 2), mat=mat, bevel=0)
        for a in range(4):
            def side(g):
                for i in range(6):
                    if i not in (2, 3) or a % 2:
                        g.box((0.026, s * 0.055, h - t * 1.6), (s * 0.47, s * (i - 2.5) * 0.135, h / 2), mat=mat, bevel=0)
                g.beam((s * 0.5 - t / 2, s * 0.5 - t / 2, 0), (s * 0.5 - t / 2, s * 0.5 - t / 2, h), (t, t), "steel_dark", sharp)
                for z in (t / 2, h - t / 2):
                    g.box((t, s - t * 1.6, t), (s * 0.5 - t / 2, 0, z), mat="steel_dark", bevel=sharp)
                if a % 2 == 0:
                    g.box((0.02, s * 0.27, h * 0.44), (s * 0.476, 0, h * 0.52), mat="steel_dark", bevel=0.005)
                    g.box((0.01, s * 0.2, h * 0.1), (s * 0.489, 0, h * 0.62), mat=stripe, bevel=0)
                    g.pipe([(s * 0.48, -s * 0.08, h * 0.45), (s * 0.525, -s * 0.07, h * 0.4), (s * 0.525, s * 0.07, h * 0.4), (s * 0.48, s * 0.08, h * 0.45)], 0.01, "steel", 5, 1)
            q._placed(side, Matrix.Rotation(math.pi / 2 * a, 4, "Z"))
        hazard(q, (0, 0, h * 0.98 + 0.002), (1, 0, 0), (0, 1, 0), s * 0.78, s * 0.2, 6)
        for y in (-1, 1):
            q.box((s * 0.78, s * 0.05, 0.02), (0, y * s * 0.24, h * 0.985), mat=mat, bevel=0)
    return make


@model("prop_rock_crates")
def rock_crates(m):
    # Delivered to the right address, in the wrong century.
    p = m.root
    p._placed(steel_crate(0.45, "works_grey", "yellow", 0.42), placed((-0.225, 0.22, 0), (0, 0, 2)))
    p._placed(crate(0.44, "wood", "wood_dark", 0.42), placed((0.235, 0.23, 0), (0, 0, -3)))
    p._placed(crate(0.44, "wood", "wood_dark", 0.4), placed((-0.225, -0.24, 0), (0, 0, 4)))
    p._placed(steel_crate(0.4, "works_red", "cream", 0.38), placed((-0.06, 0.1, 0.43), (0, 0, 14)))
    # A small one in front, and a tin.
    p._placed(steel_crate(0.3, "slate", "yellow", 0.26, 0), placed((0.2, -0.26, 0), (0, 0, -12)))
    p.cyl(0.055, 0.13, (0.41, -0.05, 0.065), mat="works_red", seg=12, bevel=0.007)
    p.cyl(0.04, 0.02, (0.41, -0.05, 0.135), mat="steel", seg=10, bevel=0.004)


@model("prop_rock_engine_block")
def rock_engine_block(m):
    # Eight cylinders, no mech.
    p = m.root
    luck = Random(48)
    # The pallet.
    for y in (-0.33, 0, 0.33):
        p.box((0.92, 0.09, 0.055), (0, y, 0.025), mat="wood_dark", bevel=0.006)
    for i in range(7):
        p.box((0.105, 0.84, 0.028), (-0.405 + i * 0.135, luck.uniform(-0.012, 0.012), 0.066), (0, 0, luck.uniform(-1.5, 1.5)), mat="wood", bevel=0.005)
    # Sump, block and two banks of four.
    p.box((0.58, 0.26, 0.15), (0, 0, 0.17), mat="steel_dark", taper=(1.05, 1.25), bevel=0.014)
    p.hull([(x, y, z) for x in (-0.31, 0.31) for y, z in ((-0.17, 0.24), (0.17, 0.24), (-0.2, 0.36), (0.2, 0.36), (-0.1, 0.48), (0.1, 0.48))], mat="works_grey", bevel=0.012)
    p.box((0.65, 0.39, 0.03), (0, 0, 0.255), mat="steel_dark", bevel=0.006)
    both(lambda s: [dot(p, (-0.27 + 0.09 * i, s * 0.182, 0.271), UP, 0.012, "steel") for i in range(7)])

    def bank(q):
        q.box((0.6, 0.2, 0.15), (0, 0, 0.17), mat="works_grey", bevel=0.01)
        for i in range(4):
            q.box((0.022, 0.215, 0.13), (-0.15 + i * 0.15 if i < 3 else 0.29, 0, 0.17), mat="iron", bevel=0)
        q.box((0.625, 0.22, 0.05), (0, 0, 0.265), mat="steel", bevel=0.008)
        q.box((0.58, 0.17, 0.07), (0, 0, 0.32), mat="works_red", taper=(0.95, 0.72), bevel=0.014)
        for i in range(5):
            q.box((0.022, 0.13, 0.016), (-0.21 + i * 0.105, 0, 0.358), mat="works_red", bevel=0)
        for x in (-0.3, -0.1, 0.1, 0.3):
            both(lambda s: dot(q, (x, s * 0.097, 0.291), UP, 0.016, "steel_dark"))
    for s in (-1, 1):
        base = Matrix.Translation((0, 0, 0.27)) @ Matrix.Rotation(math.radians(-42 * s), 4, "X")
        p._placed(bank, base)
        # Four pipes out of each side, into one.
        for i in range(4):
            x = -0.225 + i * 0.15
            a, b = base @ Vector((x, s * 0.09, 0.262)), base @ Vector((x, s * 0.15, 0.25))
            p.pipe([a, b, (x - 0.025, s * 0.385, 0.32), (x - 0.055, s * 0.385, 0.235)], 0.026, "copper", 6, 2)
            p.cyl(0.04, 0.018, a.lerp(b, 0.35), axis=b - a, mat="steel_dark", seg=8, bevel=0)
        p.pipe([(0.21, s * 0.385, 0.215), (0.0, s * 0.385, 0.21), (-0.3, s * 0.38, 0.2), (-0.4, s * 0.36, 0.2)], 0.038, "copper", 9, 2)
        p.lathe([(0.026, -0.012), (0.056, -0.012), (0.056, 0.012), (0.026, 0.012), (0.026, -0.006)], (-0.4, s * 0.36, 0.2), axis="-x", mat="steel_dark", seg=10)
        p.cyl(0.027, 0.01, (-0.402, s * 0.36, 0.2), axis="x", mat="black", seg=8, bevel=0)
        # Leads.
        for i in range(4):
            x = -0.225 + i * 0.15
            top = base @ Vector((x + 0.05, -s * 0.09, 0.3))
            p.pipe([top, top + Vector((-0.02, -s * 0.03, 0.05)), (-0.2, s * 0.03, 0.62), (-0.265, s * 0.015, 0.6)], 0.0085, "red" if s > 0 else "rubber", 3, 2)
    # What breathes for it, between them.
    p.box((0.44, 0.13, 0.07), (0.02, 0, 0.535), mat="steel", taper=(0.95, 0.85), bevel=0.012)
    for x in (-0.09, 0.13):
        p.cyl(0.05, 0.07, (x, 0, 0.59), mat="steel_dark", seg=12, bevel=0.006)
        p.lathe([(0.045, 0.61), (0.05, 0.655), (0.082, 0.7), (0.074, 0.7), (0.04, 0.655), (0.036, 0.63), (0, 0.63)], (x, 0, 0), mat="brass", seg=11)
        p.cyl(0.036, 0.004, (x, 0, 0.636), mat="black", seg=10, bevel=0)
    p.cyl(0.04, 0.12, (-0.27, 0, 0.55), mat="black", seg=10, bevel=0.007)
    # The front: a cover, three pulleys and a belt, and a fan.
    p.slab([(-0.15, 0.17), (0.15, 0.17), (0.18, 0.34), (0.09, 0.5), (-0.09, 0.5), (-0.18, 0.34)], 0.05, (0.33, 0, 0), plane="yz", mat="steel_dark", bevel=0.01)
    for y, z, r in ((0, 0.24, 0.07), (0, 0.43, 0.045), (-0.13, 0.38, 0.034)):
        p.cyl(r, 0.045, (0.375, y, z), axis="x", mat="steel", seg=14, bevel=0.005)
        p.cyl(r * 0.4, 0.065, (0.375, y, z), axis="x", mat="steel_dark", seg=8, bevel=0)
    p.pipe([(0.375, 0.07, 0.23), (0.375, 0.045, 0.43), (0.375, 0.0, 0.476), (0.375, -0.13, 0.416), (0.375, -0.163, 0.375), (0.375, -0.07, 0.24), (0.375, 0, 0.168)], 0.013, "rubber", 4, 2, closed=True)
    for i in range(6):
        a = math.tau * i / 6
        c = Vector((0, math.cos(a), math.sin(a)))
        d = Vector((0, -math.sin(a), math.cos(a)))
        at = Vector((0.42, 0, 0.43))
        p.hull([at + c * f + d * w * s + Vector((0.016 * s + t, 0, 0)) for f, w in ((0.03, 0.014), (0.14, 0.036)) for s in (-1, 1) for t in (-0.004, 0.004)], mat="yellow", bevel=0)
    p.cyl(0.036, 0.05, (0.415, 0, 0.43), axis="x", mat="works_red", seg=10, bevel=0.006)
    # The back: a flywheel in half a housing.
    p.slab([(-0.17, 0.16), (0.17, 0.16), (0.21, 0.32), (0.15, 0.46), (-0.15, 0.46), (-0.21, 0.32)], 0.045, (-0.335, 0, 0), plane="yz", mat="steel_dark", bevel=0.01)
    p.slab(cog_line(0.155, 16, 0.017), 0.035, (-0.385, 0, 0.31), plane="yz", mat="iron", bevel=0)
    p.cyl(0.1, 0.05, (-0.39, 0, 0.31), axis="x", mat="steel", seg=16, bevel=0.007)
    for (a, b, _), _t in ring_of(6, 0.07):
        p.cyl(0.013, 0.07, (-0.39, a, 0.31 + b), axis="x", mat="steel_dark", seg=6, bevel=0)
    # Chocks, so that it stays.
    for x in (-0.24, 0.24):
        both(lambda s: p.hull([(x + i * 0.045, s * y, z) for i in (-1, 1) for y, z in ((0.12, 0.08), (0.27, 0.08), (0.18, 0.2), (0.21, 0.2))], mat="wood_dark", bevel=0))


@model("prop_nuts_bolts")
def nuts_bolts(m):
    # There are always some left over.
    p = m.root

    def nut(q, r=0.034, mat="steel"):
        q.lathe([(r * 0.52, -r * 0.42), (r, -r * 0.42), (r, r * 0.42), (r * 0.52, r * 0.42), (r * 0.52, -r * 0.42)], mat=mat, seg=6)

    def bolt(q, r=0.03, long=0.12):
        q.cyl(r, r * 0.75, (0, 0, 0), axis="x", mat="works_grey", seg=6, bevel=0)
        q.cyl(r * 0.52, long, (long / 2, 0, 0), axis="x", mat="steel", seg=6, bevel=0)
        q.cyl(r * 0.6, r * 0.3, (long * 0.62, 0, 0), axis="x", mat="steel_dark", seg=6, bevel=0)
        q.cyl(r * 0.6, r * 0.3, (long * 0.84, 0, 0), axis="x", mat="steel_dark", seg=6, bevel=0)
    p._placed(bolt, placed((-0.07, -0.03, 0.022), (0, 6, 25)))
    p._placed(lambda q: bolt(q, 0.024, 0.09), placed((0.07, 0.075, 0.018), (0, 6, 200)))
    p._placed(lambda q: nut(q, mat="brass"), placed((0.075, -0.045, 0.014)))
    p._placed(lambda q: nut(q, 0.028), placed((-0.065, 0.06, 0.02), (24, 10, 20)))
    p._placed(lambda q: nut(q, 0.022), placed((0.01, -0.09, 0.01), (0, 0, 40)))
