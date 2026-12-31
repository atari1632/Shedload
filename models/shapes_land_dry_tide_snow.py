"""The country in the dunes, on the drained coast and in the snow: what grows there, what blocks the way, and what lies about."""
import math
from random import Random

from kit import Part, both, model
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from shapes_props import bloom, boulder, curve, dot, facet, grow, leaf, leaves, placed, rampart, skin, spread, tuft, wood

UP = Vector((0, 0, 1))


# ---- What the weather leaves ----

def heap(p, x, y, rx, ry, high, mat, seed, seg=14, rows=4, foot=-0.02):
    """A low heap of sand or snow. It has no underside, and doesn't leave the tile."""
    points, faces = [(x, y, high)], []
    # Snow is round at its edges, and sand runs out flat.
    fluffy = mat == "snow"
    for j in range(1, rows + 1):
        t = (j / rows) ** (0.7 if fluffy else 1)
        level = (1 - t ** 2.6) ** 0.7 if fluffy else 0.5 + 0.5 * math.cos(math.pi * t)
        for k in range(seg):
            a = math.tau * k / seg
            far = t * (1 + (0.3 if fluffy else 0.45) * noise.noise(Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, seed * 3.7))))
            px, py = x + math.cos(a) * rx * far, y + math.sin(a) * ry * far
            lump = 1 + 0.35 * noise.noise(Vector((px * 9, py * 9, seed)))
            points.append((max(-0.485, min(0.485, px)), max(-0.485, min(0.485, py)), foot + (high - foot) * level * lump))
    for k in range(seg):
        n = (k + 1) % seg
        faces.append((0, 1 + k, 1 + n))
        for j in range(rows - 1):
            a, b = 1 + j * seg, 1 + (j + 1) * seg
            faces.append((a + k, b + k, b + n, a + n))
    p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)


def drape(p, mat, thick, seed, step=0.055, steep=0.5, bare=-1.0, low=0.06, jump=0.08, lap=0.014, reach=0.52, least=5, grain=5.0, over=None):
    """Lays snow or sand over whatever looks up, in cushions with round edges. `steep` is how level a place has to be, from
    0 to 1, `bare` how much has blown away, from -1 to 1, and `jump` the biggest step it hides. `over` is another part to lay it on.
    Gives back its rim: spots, and the way out."""
    tree = BVHTree.FromPolygons((over or p).verts, (over or p).faces)

    def drop(x, y):
        spot, way, *_ = tree.ray_cast(Vector((x, y, 9)), -UP)
        return (spot.z, abs(way.z)) if spot else (-1.0, 0.0)
    n = round(2 * reach / step)
    spots = {}
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = -reach + i * step, -reach + j * step
            z, flat = drop(x, y)
            if z > low and flat > steep and noise.noise(Vector((x * grain, y * grain, seed * 1.3))) > bare:
                spots[i, j] = Vector((x, y, z))

    def corners(c):
        return [(c[0], c[1]), (c[0] + 1, c[1]), (c[0] + 1, c[1] + 1), (c[0], c[1] + 1)]
    cells = {c for c in spots if all(k in spots for k in corners(c)) and max(spots[k].z for k in corners(c)) - min(spots[k].z for k in corners(c)) < jump}
    # Crumbs don't stay.
    left, kept = set(cells), set()
    while left:
        lot, todo = set(), [min(left)]
        while todo:
            c = todo.pop()
            if c in left:
                left.remove(c)
                lot.add(c)
                todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
        if len(lot) >= least:
            kept |= lot
    sides, near = {}, {}
    for c in kept:
        q = corners(c)
        for a, b in zip(q, q[1:] + q[:1]):
            key = (min(a, b), max(a, b))
            sides[key] = sides.get(key, 0) + 1
            near.setdefault(a, set()).add(b)
            near.setdefault(b, set()).add(a)
    rim = {}
    for (a, b), count in sides.items():
        if count == 1:
            rim.setdefault(a, set()).add(b)
            rim.setdefault(b, set()).add(a)
    at = {k: spots[k].copy() for k in near}
    for _ in range(3):
        moved = {k: at[k].lerp(sum((at[o] for o in rim[k]), Vector()) / len(rim[k]), 0.5) for k in rim}
        for k, q in moved.items():
            at[k].x, at[k].y = q.x, q.y
    deep, edge, d = {k: 0 for k in rim}, set(rim), 0
    while edge:
        d += 1
        edge = {o for k in edge for o in near[k] if o not in deep}
        deep.update({k: d for k in edge})
    for k in rim:
        z, _ = drop(at[k].x, at[k].y)
        if abs(z - at[k].z) < jump:
            at[k].z = z
    for _ in range(2):      # It fills the dips.
        level = {k: max(at[k].z, sum(at[o].z for o in near[k]) / len(near[k])) for k in near if k not in rim}
        for k, z in level.items():
            at[k].z = z
    out, order = {}, sorted(near)
    done = {}
    for k in order:
        q = at[k].copy()
        if k in rim:
            way = q - sum((at[o] for o in near[k]), Vector()) / len(near[k])
            way.z = 0
            way = way.normalized() if way.length > 1e-5 else Vector((1, 0, 0))
            out[k] = way
            q += way * lap - UP * lap * 0.8
        else:
            q.z += thick * min(1.0, 0.5 + 0.25 * deep[k]) * (1 + 0.5 * noise.noise(q * 7 + Vector((0, 0, seed))))
        done[k] = q
    index = {k: i for i, k in enumerate(order)}
    if order:
        p._solid([tuple(done[k]) for k in order], [tuple(index[k] for k in corners(c)) for c in sorted(kept)], (0, 0, 0), (0, 0, 0), mat, 0)
    return [(done[k], out[k]) for k in sorted(rim)]


def icicles(p, rim, count, luck, long=(0.05, 0.12), low=0.2, r=0.012):
    """Hangs some along the edge of the snow, wherever there's nothing under it."""
    tree = BVHTree.FromPolygons(p.verts, p.faces)
    able = []
    for spot, out in rim:
        spot = spot + out * 0.01
        under = tree.ray_cast(spot - UP * 0.004, -UP)
        room = under[3] if under[0] else spot.z
        if spot.z > low and room > long[0]:
            able.append((spot, room))
    for spot, room in luck.sample(able, min(count, len(able))):
        far = min(luck.uniform(*long), room * 0.8)
        p.cyl(r * luck.uniform(0.8, 1.3), far, spot - UP * (far / 2 - 0.016), axis="-z", mat="ice", r2=0.001, seg=5, bevel=0)


def sheet(p, points, faces, ways, mat, tone):
    """Adds faces that each look the way of their corners."""
    points = [Vector(q) for q in points]
    right = []
    for f in faces:
        flat = (points[f[1]] - points[f[0]]).cross(points[f[2]] - points[f[0]])
        right.append(f if flat.dot(sum((ways[i] for i in f), Vector())) > 0 else tuple(reversed(f)))
    skin(p, points, right, [[ways[i] for i in f] for f in right], mat if isinstance(mat, list) else [mat] * len(faces), [tone] * len(faces))


# ---- Dead wood ----

def snow_along(p, line, thick):
    """Snow that lies along the top of a branch. `line` is (x, y, z, radius)."""
    points, faces = [], []
    last = len(line) - 1
    for i, q in enumerate(line):
        way = (line[min(i + 1, last)] - line[max(i - 1, 0)]).to_3d().normalized()
        side = way.cross(UP)
        side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
        up = side.cross(way)
        w = q.w + 0.004
        full = (0.35 if i in (0, last) else 1.0) * min(1.0, 0.25 + q.w / 0.026)
        c = q.to_3d()
        points += [c + side * w * 0.86 + up * w * 0.5, c + side * w * 0.5 + up * (w + thick * 0.75 * full), c - side * w * 0.5 + up * (w + thick * 0.75 * full), c - side * w * 0.86 + up * w * 0.5]
    for i in range(last):
        for k in range(3):
            a, b = i * 4 + k, (i + 1) * 4 + k
            faces.append((a, b, b + 1, a + 1))
    for a in (0, last * 4):
        faces.append((a, a + 1, a + 2, a + 3) if a == 0 else (a + 3, a + 2, a + 1, a))
    p._solid(points, faces, (0, 0, 0), (0, 0, 0), "snow", 0)


def fork(p, at, way, long, r, depth, luck, mats=("bark",), seg=5, splits=(2, 3), wide=0.62, up=0.15, shrink=0.74, thin=0.66, bend=0.35, smooth=2, snow=0.0, tip=None, thorns=0):
    """A branch that forks, and forks again, `depth` times. `mats` are for each fork, the last first. `snow` lies on it this
    thick, `tip` is called with where each twig ends, and `thorns` is how many each piece has."""
    at, way = Vector(at), Vector(way).normalized()
    side = way.orthogonal().normalized()
    other = way.cross(side)
    a = luck.random() * math.tau
    end = at + way * long + UP * long * up
    mid = at.lerp(end, 0.5) + (side * math.cos(a) + other * math.sin(a)) * long * bend * luck.uniform(0.2, 0.6)
    points = [Vector((*at, r)), Vector((*mid, r * 0.84)), Vector((*end, r * (thin if depth else 0.3)))]
    wood(p, points, seg, smooth, mats[min(depth, len(mats) - 1)], knots=0.2)
    if snow and way.z < 0.93:
        snow_along(p, curve(points, 2 if depth else 1), snow)
    for _ in range(thorns):
        t = luck.uniform(0.15, 0.95)
        b = luck.random() * math.tau
        leaf(p, at.lerp(mid, t * 2) if t < 0.5 else mid.lerp(end, t * 2 - 1), side * math.cos(b) + other * math.sin(b) + way * 0.4, way, luck.uniform(0.022, 0.034), 0.009, "bone", 0.7, fold=0, droop=0)
    if not depth:
        if tip:
            tip(end, (end - mid).normalized())
        return
    onward = (end - mid).normalized()
    side = onward.orthogonal().normalized()
    other = onward.cross(side)
    count = luck.randint(*splits)
    turn = luck.random() * math.tau
    for i in range(count):
        b = turn + math.tau * (i + luck.uniform(-0.18, 0.18)) / count
        w = wide * luck.uniform(0.7, 1.25)
        there = onward * math.cos(w) + (side * math.cos(b) + other * math.sin(b)) * math.sin(w)
        start = end if i < 2 else mid.lerp(end, luck.uniform(0.2, 0.8))
        fork(p, start - there * r * 0.3, there, long * shrink * luck.uniform(0.8, 1.15), r * thin, depth - 1, luck, mats, seg, splits, wide, up, shrink, thin, bend, smooth, snow, tip, thorns)


def flare(p, count, r, reach, high, mat, luck):
    """Roots that run out from the foot of a trunk of radius `r`."""
    for i in range(count):
        a = math.tau * (i + luck.uniform(-0.2, 0.2)) / count
        far, bend = reach * luck.uniform(0.8, 1.1), luck.uniform(-0.3, 0.4)
        wood(p, [(math.cos(a) * r * 0.45, math.sin(a) * r * 0.45, high, r * 0.38), (math.cos(a) * r * 1.1, math.sin(a) * r * 1.1, high * 0.36, r * 0.42), (math.cos(a + bend) * far, math.sin(a + bend) * far, -0.03, r * 0.16)], 6, 2, mat, knots=0.25)


# ---- Cactuses ----

def ribbed(p, points, ribs, luck, deep=0.24, smooth=3, spines=0.05, mat="cactus"):
    """The stem of a cactus through some (x, y, z, radius), folded into ribs with spines along them, `spines` apart."""
    line = curve(points, smooth)
    seg, verts, faces, frame, gone = ribs * 2, [], [], None, 0.0
    for i, q in enumerate(line):
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).to_3d().normalized()
        frame = way.orthogonal().normalized() if frame is None else (frame - way * frame.dot(way)).normalized()
        other = way.cross(frame)
        c = q.to_3d()
        ways = [frame * math.cos(math.tau * k / seg) + other * math.sin(math.tau * k / seg) for k in range(seg)]
        wide = max(q.w, 0.003)
        verts += [c + w * wide * (1 - deep if k % 2 else 1) for k, w in enumerate(ways)]
        gone += (q - line[i - 1]).to_3d().length if i else 0
        if spines and gone > spines and wide > 0.02:
            gone = 0.0
            for k in range(0, seg, 2):
                for s in (-1, 1):
                    leaf(p, c + ways[k] * wide * 0.98, ways[k] + way * luck.uniform(-0.3, 0.6) + way.cross(ways[k]) * s * 0.7, way, luck.uniform(0.026, 0.038), 0.009, "bone", 0.8, ways[k], fold=0, droop=0)
    rows = len(line)
    for i in range(rows - 1):
        for k in range(seg):
            j = (k + 1) % seg
            faces.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
    faces += [tuple(reversed(range(seg))), tuple(range((rows - 1) * seg, rows * seg))]
    p._solid(verts, faces, (0, 0, 0), (0, 0, 0), mat, 0)


def round_end(x, y, z, r):
    """The last points of a stem that ends like a thumb."""
    return [(x, y, z, r), (x, y, z + r * 0.5, r * 0.88), (x, y, z + r * 0.86, r * 0.55), (x, y, z + r, 0.004)]


@model("prop_tree_saguaro")
def tree_saguaro(m):
    # The cactus everybody draws, with its hands up.
    p = m.root
    luck = Random(3)
    ribbed(p, [(0, 0, -0.03, 0.096), (0, 0, 0.2, 0.108), (0.005, 0, 0.6, 0.118), (0, 0, 1.0, 0.112)] + round_end(0, 0, 1.3, 0.1), 10, luck, spines=0.062)
    ribbed(p, [(0, 0.05, 0.5, 0.05), (0, 0.17, 0.485, 0.068), (0, 0.265, 0.55, 0.074), (0, 0.285, 0.68, 0.076), (0, 0.285, 0.86, 0.074)] + round_end(0, 0.285, 1.02, 0.068), 8, luck, spines=0.065)
    ribbed(p, [(0, -0.05, 0.37, 0.05), (0, -0.17, 0.355, 0.066), (0, -0.27, 0.42, 0.072), (0, -0.29, 0.54, 0.074)] + round_end(0, -0.29, 0.72, 0.066), 8, luck, spines=0.065)
    ribbed(p, [(0.05, 0.01, 0.72, 0.04), (0.14, 0.02, 0.71, 0.052), (0.2, 0.03, 0.76, 0.056)] + round_end(0.21, 0.03, 0.87, 0.05), 7, luck, spines=0.07)
    for x, y, z, r in ((0, 0, 1.4, 0.075), (0, 0.285, 1.085, 0.05)):
        for i in range(4):
            a = 0.4 + i * math.tau / 4
            way = Vector((math.cos(a), math.sin(a), 0.9))
            bloom(p, Vector((x, y, z - 0.015)) + Vector((way.x, way.y, 0)) * r * 0.62, way, 0.042, 7, "white", luck, "yellow", 0.6, 0.35)
    # Somebody lives in it.
    way = Vector((math.cos(-0.95), math.sin(-0.95), 0.05)).normalized()
    p.cyl(0.036, 0.03, Vector((0, 0, 1.08)) + way * 0.1, axis=way, mat="bark", seg=10, bevel=0.005)
    p.cyl(0.025, 0.006, Vector((0, 0, 1.08)) + way * 0.115, axis=way, mat="black", seg=10, bevel=0)
    heap(p, 0, 0, 0.22, 0.21, 0.05, "sand", 2)
    for x, y, r in ((0.17, -0.1, 0.04), (0.12, -0.17, 0.028), (-0.16, 0.1, 0.035)):
        boulder(p, (x, y, 0.012), (r, r * 0.8, r * 0.7), luck, "sandstone", 9, 0.004)


@model("prop_tree_barrel_cactus")
def tree_barrel_cactus(m):
    # A fat one that has dressed for dinner, and its child.
    p = m.root
    luck = Random(8)
    ribbed(p, [(0, 0, -0.03, 0.16), (0, 0, 0.1, 0.205), (0, 0, 0.36, 0.232), (0, 0, 0.62, 0.222), (0, 0, 0.8, 0.178), (0, 0, 0.88, 0.11), (0, 0, 0.895, 0.02)], 13, luck, deep=0.2, spines=0.066)
    ribbed(p, [(0.2, -0.2, -0.03, 0.07), (0.2, -0.2, 0.06, 0.105), (0.2, -0.2, 0.15, 0.1), (0.2, -0.2, 0.21, 0.055), (0.2, -0.2, 0.215, 0.01)], 9, luck, deep=0.2, spines=0.05)
    for i in range(7):
        a = math.tau * i / 7
        way = Vector((math.cos(a), math.sin(a), 0.9))
        mat = ("red", "yellow", "red", "orange", "red", "yellow", "red")[i]
        for r, cup in ((0.085, 0.15), (0.062, 0.7)):
            bloom(p, (way.x * 0.115, way.y * 0.115, 0.895), way, r, 7, mat, luck, "yellow" if mat == "red" else "red", 0.62, cup)
    for r, cup in ((0.09, 0.4), (0.065, 1.0)):
        bloom(p, (0, 0, 0.925), UP, r, 8, "yellow" if cup < 0.5 else "orange", luck, "red", 0.62, cup)
    bloom(p, (0.2, -0.2, 0.225), (0.3, -0.3, 1), 0.055, 7, "red", luck, "yellow", 0.62, 0.4)
    heap(p, 0.03, -0.03, 0.33, 0.33, 0.05, "sand", 5)
    for x, y, r in ((0.27, 0.07, 0.04), (-0.17, -0.24, 0.045), (-0.1, -0.29, 0.026)):
        boulder(p, (x, y, 0.012), (r, r * 0.8, r * 0.7), luck, "sandstone", 9, 0.004)


@model("prop_tree_bleached")
def tree_bleached(m):
    # It died a long time ago, and the sun has had it since.
    p = m.root
    luck = Random(24)
    wood(p, [(0, 0, -0.03, 0.12), (0.0, 0.0, 0.08, 0.088), (0.02, 0.01, 0.26, 0.07), (-0.01, 0.0, 0.46, 0.068), (0, 0, 0.6, 0.04)], 10, 3, "bone", ridges=4, knots=0.3, twist=4)
    flare(p, 6, 0.09, 0.25, 0.17, "bone", luck)
    for i, (z, rise, long) in enumerate(((0.36, 0.5, 0.24), (0.42, 0.75, 0.26), (0.48, 0.7, 0.25), (0.5, 1.1, 0.27), (0.54, 1.6, 0.28), (0.46, 0.55, 0.22))):
        a = 0.5 + i * 2.4
        fork(p, (0, 0, z), (math.cos(a), math.sin(a), rise), long, 0.04, 2, luck, ("bone",), 5, (2, 3), 0.6, 0.12, 0.72, 0.62, 0.5)
    heap(p, 0, 0, 0.2, 0.2, 0.035, "sand", 7)
    grow(p, 0.97)


@model("prop_scrub_thorns")
def scrub_thorns(m):
    # A dead thorn bush, which is as friendly as a live one.
    p = m.root
    luck = Random(15)
    for i, w in enumerate(spread(34, luck, 0.6)):
        if w.z < 0.12:
            continue
        fork(p, (w.x * 0.05, w.y * 0.05, 0.0), (w.x * 1.25, w.y * 1.25, w.z * 0.75 + 0.1), 0.15 + 0.05 * (1 - w.z), 0.015, 2, luck, ("wood", "bark", "wood_dark"), 4, (2, 3), 0.55, 0.1, 0.7, 0.72, 0.5, 1, thorns=1)
    heap(p, 0, 0, 0.24, 0.24, 0.045, "sand", 9)


def pad(p, at, way, face, long, wide, luck):
    """One ear of a prickly pear, standing on `at`. `face` is the way its flat side looks."""
    way = Vector(way).normalized()
    side = Vector(face).cross(way).normalized()
    out = way.cross(side)
    base = Matrix((side, out, way)).transposed().to_4x4()
    base.translation = Vector(at) + way * long * 0.47
    rows = 6
    outline = [(math.sin(math.pi * i / rows) * (1 - 0.2 * math.cos(math.pi * i / rows)), -math.cos(math.pi * i / rows)) for i in range(rows + 1)]
    outline[0], outline[-1] = (0, -1), (0, 1)

    def make(q):
        q._shaped(outline, 10, (0, 0, 0), (0, 0, 0), "cactus", (wide / 2, 0.024, long / 2))
        for s in (-1, 1):
            for x, z in ((0, -0.35), (-0.42, 0.05), (0.42, 0.1), (0.0, 0.25), (0.05, 0.7)):
                n = Vector((x * 0.3, s, z * 0.3 + 0.1)).normalized()
                deep = 0.024 * math.sqrt(max(0, 1 - x * x - z * z)) * 0.98
                leaf(q, Vector((x * wide / 2, s * deep, z * long / 2)), n + Vector((luck.uniform(-0.5, 0.5), 0, luck.uniform(0, 0.6))), UP, 0.03, 0.011, "bone", 0.8, n, fold=0, droop=0)
    p._placed(make, base)
    return Vector(at), way, side, out


@model("prop_scrub_prickly_pear")
def scrub_prickly_pear(m):
    # Ears on ears on ears, and fruit that isn't worth it.
    p = m.root
    luck = Random(12)
    for i, (x, y, lean, long) in enumerate(((0.02, 0.03, 0.08, 0.21), (-0.04, -0.04, 0.1, 0.19), (0.14, 0.03, 0.42, 0.18), (0.02, 0.16, 0.42, 0.18), (-0.14, 0.08, 0.42, 0.18), (-0.11, -0.13, 0.42, 0.17), (0.07, -0.15, 0.42, 0.18))):
        a = math.atan2(y, x) if i > 1 else 0.6 + 1.4 * i
        way = Vector((math.cos(a), math.sin(a), 0)) * lean + UP
        turn = a + luck.uniform(-0.45, 0.45)
        at, way, side, front = pad(p, (x, y, -0.025), way, (math.cos(turn), math.sin(turn), 0), long, long * 0.86, luck)
        for j, s in enumerate((-1, 1)):
            turned = (way + side * s * 0.62 + front * luck.uniform(-0.3, 0.3)).normalized()
            start = at + way * long * 0.82 + side * s * long * 0.24
            size = luck.uniform(0.135, 0.155)
            at2, way2, side2, front2 = pad(p, start, turned, front + side * luck.uniform(-0.7, 0.7), size, size * 0.86, luck)
            if j == i % 2 or i < 2:
                more = (way2 + side2 * luck.uniform(-0.5, 0.5) + UP * 0.4).normalized()
                small = luck.uniform(0.09, 0.105)
                pad(p, at2 + way2 * size * 0.86, more, front2 + side2 * luck.uniform(-0.6, 0.6), small, small * 0.88, luck)
            else:
                for k in (-0.55, 0.0, 0.55):
                    q = at2 + way2 * size * (0.99 - 0.16 * abs(k)) + side2 * size * 0.55 * k
                    p.ball(0.0165, q + (way2 + side2 * k) * 0.014, mat="red", squash=(1, 1, 1.5), seg=6)
    heap(p, 0, 0, 0.25, 0.25, 0.03, "sand", 4)
    grow(p, 1.17)


def tumble(p, at, r, count, luck):
    """A ball of dry twigs, going round and round, with room between them."""
    at = Vector(at)
    p.ball(r * 0.6, at, mat="wood_dark", seg=10)
    for i in range(count):
        a, b = luck.random() * math.tau, luck.uniform(-0.8, 0.8)
        axis = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
        side = axis.orthogonal().normalized()
        other = axis.cross(side)
        outer = i % 4 == 0
        off, wide = luck.uniform(-0.6, 0.6), r * (luck.uniform(0.86, 0.98) if outer else luck.uniform(0.66, 0.93))
        start, far = luck.random() * math.tau, luck.uniform(1.5, 3.2)
        line = []
        for k in range(6):
            t = k / 5
            c = start + far * t
            around = axis * (off + 0.25 * t) + (side * math.cos(c) + other * math.sin(c))
            q = at + around.normalized() * wide * (1 + 0.05 * math.sin(i * 1.7 + t * 4) + (0.17 if k == 5 else 0))
            line.append(Vector((q.x, q.y, max(q.z, 0.004))))
        mat = ("straw", "wood", "cardboard", "straw", "leather")[i % 5] if wide > r * 0.8 else ("leather", "wood", "wood_dark")[i % 3]
        if outer:
            p.pipe(line, 0.0085, mat, 3, 1, r2=0.003)
        else:
            points, looks = [], []
            for k, q in enumerate(line):
                n = (q - at).normalized()
                along = (line[min(k + 1, 5)] - line[max(k - 1, 0)]).cross(n).normalized() * (0.0075 if k < 5 else 0.002)
                points += [q + along, q - along]
                looks += [n, n]
            sheet(p, points, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(5)], looks, mat, luck.random())


@model("prop_scrub_tumbleweed")
def scrub_tumbleweed(m):
    # Three of them, waiting for a wind.
    p = m.root
    luck = Random(77)
    tumble(p, (-0.1, 0.07, 0.2), 0.225, 150, luck)
    tumble(p, (0.23, -0.12, 0.125), 0.14, 80, luck)
    tumble(p, (0.17, 0.27, 0.09), 0.1, 46, luck)


# ---- Rocks in the dunes ----

def strata(p, at, beds, seed, wide=1.0, long=1.0, sides=12, turn=(0, 0, 0), rough=0.3, cracks=()):
    """A rock laid down in beds, from the bottom up. Each is (thickness, radius, colour). `cracks` are the angles where one
    runs down through all of them."""
    base = placed(at, turn)
    luck = Random(seed)
    around = [math.tau * k / sides for k in range(sides)]
    around = [(a, 1.0) for a in around if all(abs((a - c + math.pi) % math.tau - math.pi) > 0.2 for c in cracks)] + [(c + d, far) for c in cracks for d, far in ((-0.13, 1.0), (0.0, 0.84), (0.13, 0.98))]
    around.sort(key=lambda q: q[0] % math.tau)

    def make(q):
        z = 0.0
        for n, (thick, r, mat) in enumerate(beds):
            line = []
            dx, dy = luck.uniform(-0.035, 0.035) * r, luck.uniform(-0.035, 0.035) * r
            for a, notch in around:
                way = Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, seed * 2.1))
                far = r * (1 + rough * noise.noise(way) + 0.3 * noise.noise(way * 1.7 + Vector((0, 0, n * 0.6))) + luck.uniform(-0.02, 0.02)) * notch
                line.append((dx + math.cos(a) * far * long, dy + math.sin(a) * far * wide))
            first = len(q.faces)
            q.slab(line, thick + 0.012, (0, 0, z + thick / 2), (luck.uniform(-1.5, 1.5), luck.uniform(-1.5, 1.5), 0), mat=mat, bevel=min(0.016, thick * 0.3))
            facet(q, first, 0.6)
            z += thick
    p._placed(make, base)


@model("prop_rock_sandstone")
def rock_sandstone(m):
    # Boulders that were a beach once, one year on top of another.
    p = m.root
    luck = Random(5)
    a, b, c = "sandstone", "earth", "cardboard"
    strata(p, (-0.07, 0.07, -0.03), [(0.16, 0.4, a), (0.016, 0.375, b), (0.09, 0.4, a), (0.03, 0.375, c), (0.11, 0.385, a), (0.016, 0.35, b), (0.06, 0.36, a), (0.09, 0.325, a), (0.05, 0.23, a)], 3, 0.92, 1.0, 12, (3, -6, 0), 0.3, (-0.6, 1.9, 3.6))
    strata(p, (0.24, -0.23, -0.03), [(0.13, 0.23, a), (0.014, 0.21, b), (0.07, 0.225, a), (0.075, 0.195, a), (0.04, 0.125, a)], 11, 1.0, 1.05, 10, (-7, 9, 30), 0.3, (0.1, 4.4))
    strata(p, (-0.24, -0.31, -0.03), [(0.09, 0.165, a), (0.014, 0.15, b), (0.06, 0.155, a), (0.035, 0.105, a)], 17, 0.95, 1.1, 10, (8, -5, 0), 0.3, (4.0,))
    for x, y, r in ((0.02, -0.41, 0.06), (0.41, 0.06, 0.055), (0.36, 0.3, 0.04)):
        boulder(p, (x, y, r * 0.3), (r, r * 0.85, r * 0.7), luck, "sandstone", 10, 0.006)
    heap(p, 0.12, 0.33, 0.25, 0.13, 0.09, "sand", 1)
    heap(p, 0.0, -0.33, 0.2, 0.12, 0.06, "sand", 6)
    drape(p, "sand", 0.022, 4, steep=0.8, bare=-0.05, low=0.3, jump=0.05, lap=0.006)
    grow(p, 0.94)


@model("prop_rock_mesa")
def rock_mesa(m):
    # A red stump, as if a mountain had been cut down for firewood.
    p = m.root
    luck = Random(31)
    a, b, c, d = "mane", "rust_dark", "sandstone", "brick"
    strata(p, (0, 0.05, -0.03), [(0.07, 0.42, d), (0.11, 0.385, a), (0.07, 0.345, d), (0.016, 0.31, b), (0.14, 0.315, a), (0.05, 0.285, d), (0.03, 0.29, c), (0.016, 0.25, b), (0.16, 0.262, a), (0.05, 0.24, d), (0.016, 0.225, b), (0.09, 0.255, a), (0.035, 0.24, c), (0.07, 0.225, a), (0.045, 0.16, a)], 7, 1.0, 1.0, 11, (0, 0, 0), 0.22, (-1.3, 0.15, 1.7, 2.9, 4.2))
    # What has come off it.
    for x, y, r in ((0.36, -0.28, 0.12), (0.23, -0.41, 0.075), (-0.34, -0.31, 0.11), (-0.32, 0.33, 0.1), (0.34, 0.31, 0.09), (0.46, -0.12, 0.05), (-0.45, 0.14, 0.055)):
        boulder(p, (x, y, r * 0.35), (r, r * 0.85, r * 0.75), luck, luck.choice(("brick", "mane")), 11, 0.007)
    heap(p, 0.05, -0.36, 0.3, 0.11, 0.06, "sand", 3)
    grow(p, 0.92)


@model("prop_rock_sand_bunker")
def rock_sand_bunker(m):
    # A pillbox that nobody has relieved, except the desert.
    p = m.root
    luck = Random(18)
    slit = [(4, 9, 0.27, 0.38)]
    rampart(p, [0.46] * 14, 0.86, 0.15, placed((0, -0.36, 0)), rows=6, holes=slit)
    rampart(p, [0.46] * 14, 0.86, 0.15, placed((0, 0.36, 0)), rows=6, holes=slit)
    rampart(p, [0.45] * 12, 0.6, 0.15, placed((-0.36, 0, 0), (0, 0, 90)), rows=6, holes=[(4, 7, 0.27, 0.38)])
    # The front, where something came in without knocking.
    rampart(p, [0.45, 0.45, 0.45, 0.37, 0.24, 0.12, 0.05, 0.06, 0.17, 0.3, 0.42, 0.45, 0.45], 0.6, 0.15, placed((0.36, 0, 0), (0, 0, 90)), rows=6)
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((0.13, 0.13, 0.52), (x * 0.372, y * 0.372, 0.222), (0, 0, 45), "concrete", 0.014)
    # The roof, with a corner gone.
    outline = [(-0.46, -0.34), (-0.34, -0.46), (0.36, -0.46), (0.47, -0.35), (0.47, -0.16), (0.36, -0.1), (0.31, 0.02), (0.36, 0.1), (0.33, 0.2), (0.24, 0.27), (0.2, 0.45), (-0.34, 0.46), (-0.46, 0.34)]
    p.slab(outline, 0.1, (0, 0, 0.5), mat="concrete", bevel=0.016)
    p.slab([(x * 0.72 - 0.05, y * 0.72 - 0.03) for x, y in outline], 0.06, (0, 0, 0.57), mat="concrete", bevel=0.016)
    for a, b, c in (((0.3, 0.0, 0.5), (0.43, 0.02, 0.51), (0.47, 0.03, 0.44)), ((0.3, 0.1, 0.49), (0.41, 0.13, 0.5), (0.45, 0.18, 0.53)), ((0.22, 0.24, 0.5), (0.31, 0.33, 0.5), (0.34, 0.4, 0.46)), ((0.17, 0.36, 0.51), (0.28, 0.42, 0.52), (0.33, 0.44, 0.57)), ((0.33, -0.08, 0.5), (0.44, -0.07, 0.47), (0.46, -0.03, 0.4))):
        p.pipe([a, b, c], 0.011, "rust", 5, 3)
    # Cracks, lines from the mould, and a vent.
    for s in (-1, 1):
        p.box((0.8, 0.01, 0.011), (0, s * 0.436, 0.16), mat="stone", bevel=0)
    p.box((0.01, 0.7, 0.011), (-0.436, 0, 0.16), mat="stone", bevel=0)
    for a, b in (((0.24, 0.45), (0.2, 0.33)), ((0.2, 0.33), (0.25, 0.22)), ((0.25, 0.22), (0.21, 0.1)), ((-0.17, 0.27), (-0.23, 0.15)), ((-0.23, 0.15), (-0.2, 0.05))):
        p.beam((a[0], -0.437, a[1]), (b[0], -0.437, b[1]), (0.012, 0.012), "dark", 0)
    p.cyl(0.035, 0.12, (-0.22, 0.14, 0.64), mat="rust_dark", seg=10)
    p.cyl(0.06, 0.02, (-0.22, 0.14, 0.71), (6, -4, 0), mat="rust", seg=10, r2=0.03)
    # A shutter that hangs by one hinge.
    p.box((0.2, 0.014, 0.1), (0.07, -0.452, 0.235), (0, 24, 0), "rust", 0.004)
    p.box((0.02, 0.02, 0.05), (-0.01, -0.445, 0.27), mat="rust_dark", bevel=0.003)
    # Sand inside, sand coming out, and sand up the walls.
    heap(p, -0.02, 0.0, 0.62, 0.6, 0.4, "sand", 2, 20, 7)
    heap(p, 0.33, 0.01, 0.2, 0.25, 0.23, "sand", 5, 14, 5)
    heap(p, -0.26, -0.4, 0.22, 0.075, 0.19, "sand", 8)
    heap(p, 0.1, 0.42, 0.32, 0.055, 0.16, "sand", 11)
    heap(p, -0.42, 0.1, 0.05, 0.28, 0.13, "sand", 13)
    heap(p, 0.2, -0.43, 0.2, 0.045, 0.08, "sand", 14)
    drape(p, "sand", 0.03, 9, steep=0.9, bare=-0.12, low=0.42, jump=0.07, lap=0.01, grain=4)
    for x, y, r in ((0.42, 0.24, 0.05), (0.43, -0.2, 0.04), (0.35, 0.4, 0.045)):
        boulder(p, (x, y, r * 0.4), (r, r * 0.9, r * 0.7), luck, "concrete", 10, 0.006)


@model("prop_cow_skull")
def cow_skull(m):
    # It was a cow, and it was thirsty.
    p = m.root

    def skull(q):
        q.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-0.055, 0.03, 0.018), (-0.045, 0.036, -0.012), (-0.008, 0.045, 0.014), (0.0, 0.036, -0.014), (0.032, 0.022, 0.014), (0.036, 0.021, -0.014), (0.1, 0.022, 0.002), (0.102, 0.02, -0.014), (-0.02, 0.02, 0.031))], mat="bone", bevel=0.005)
        bone = BVHTree.FromPolygons(q.verts, q.faces)
        for s in (-1, 1):
            for x, y, r in ((0.006, 0.033, 0.0135), (0.088, 0.0095, 0.0062)):      # Eyes, and a nose.
                spot, n, *_ = bone.ray_cast(Vector((x, s * y, 0.1)), -UP)
                dot(q, spot + n * 0.0025, n, r, "black")
            q.pipe([(-0.04, s * 0.02, 0.012), (-0.05, s * 0.068, 0.018), (-0.035, s * 0.108, 0.034), (0.0, s * 0.12, 0.064)], 0.0155, "driftwood", 5, 2, r2=0.002)
    p._placed(skull, placed((-0.01, 0, 0.03), (6, -8, -20)))
    heap(p, -0.03, 0.01, 0.075, 0.075, 0.014, "sand", 3, 8, 2, -0.006)


# ---- The coast ----

def palm_trunk(p, points, rings, seg=9):
    """A trunk in rings, through some (x, y, z, radius)."""
    line = curve(points, 8)
    far = [0.0]
    for a, b in zip(line, line[1:]):
        far.append(far[-1] + (b - a).to_3d().length)

    def spot(d):
        for i in range(len(line) - 1):
            if d <= far[i + 1]:
                return line[i].lerp(line[i + 1], (d - far[i]) / max(far[i + 1] - far[i], 1e-6))
        return line[-1].copy()
    out = []
    for i in range(rings):
        for t, wide in ((0.0, 0.88), (0.8, 1.14)):
            q = spot(far[-1] * (i + t) / rings)
            out.append((q.x, q.y, q.z, q.w * wide))
    out.append(tuple(line[-1]))
    wood(p, out, seg, 1, "bark", knots=0.12)


def palm_leaf(p, at, a, far, rise, fall, big, luck, mats, pairs=12, light=0.4):
    """One leaf of a palm: it goes up by `rise` and comes down by `fall`, and has blades all along both sides."""
    out = Vector((math.cos(a), math.sin(a), 0))
    side = Vector((-out.y, out.x, 0))
    at, lean = Vector(at), luck.uniform(-0.1, 0.1)

    def spot(t):
        return at + out * far * (t - 0.22 * t * t) / 0.78 + side * lean * t * t + UP * (rise * t - fall * t * t)
    tone = luck.random() * 0.4
    stalk = [spot(i / 6) for i in range(7)]
    points = []
    for q, w in zip(stalk, (0.013, 0.011, 0.009, 0.008, 0.007, 0.005, 0.003)):
        points += [q + side * w, q + UP * w * 0.9, q - side * w]
    ways = [n for _ in stalk for n in ((side + UP * 0.6).normalized(), UP, (UP * 0.6 - side).normalized())]
    sheet(p, points, [(3 * i + k, 3 * i + k + 3, 3 * i + k + 4, 3 * i + k + 1) for i in range(6) for k in (0, 1)], ways, mats[1], tone)
    for i in range(pairs):
        t = 0.13 + 0.87 * i / (pairs - 1)
        q = spot(t)
        ahead = (spot(min(t + 0.05, 1.03)) - spot(t - 0.05)).normalized()
        up = ahead.cross(side)
        up = up if up.z > 0 or abs(up.z) < 0.2 else -up
        size = big * (math.sin(math.pi * (0.13 + 0.77 * t)) ** 0.7)
        for s in (-1, 1):
            way = side * s * (1 - 0.35 * t) + ahead * (0.55 + 0.4 * t) - UP * (0.35 + 0.25 * luck.random())
            leaf(p, q, way, up, size * luck.uniform(0.88, 1.12), size * 0.4, mats[1] if luck.random() < light else mats[0], tone + luck.random() * 0.4, (up + UP * 0.5 + side * s * 0.35).normalized(), fold=0.3, droop=0.25)


def palm_head(p, at, r, luck, dead=6):
    """Everything on top of a palm: new leaves that stand, old ones that droop, dead ones that hang, and nuts."""
    x, y, z = at
    p.ball(0.05, (x, y, z), mat="bark", squash=(1, 1, 1.2), seg=8)
    green = ("leaf_palm", "leaf_light")
    for count, far, rise, fall, big, start in ((5, 0.74, 0.5, 0.46, 0.155, 0.2), (7, 1.05, 0.38, 0.56, 0.175, 0.5), (6, 1.0, 0.13, 0.5, 0.165, 0.0)):
        for i in range(count):
            a = start + math.tau * (i + luck.uniform(-0.16, 0.16)) / count
            old = count == 6 and i % 3 == 0
            palm_leaf(p, (x + math.cos(a) * 0.02, y + math.sin(a) * 0.02, z + 0.03), a, r * far * luck.uniform(0.94, 1.06), rise * luck.uniform(0.9, 1.1), fall * luck.uniform(0.9, 1.1), big, luck, ("leaf_autumn", "leaf_straw") if old else green, 11 if count > 5 else 9)
    for i in range(dead):
        a = 0.9 + math.tau * (i + luck.uniform(-0.25, 0.25)) / dead
        palm_leaf(p, (x + math.cos(a) * 0.03, y + math.sin(a) * 0.03, z - 0.02), a, r * 0.46, -0.04, luck.uniform(0.26, 0.36), 0.12, luck, ("leaf_dead", "leaf_autumn"), 8, 0.3)
    for i in range(4):
        a = 0.3 + i * 1.7
        p.ball(0.034, (x + math.cos(a) * 0.055, y + math.sin(a) * 0.055, z - 0.035 - 0.012 * (i % 2)), mat="wood", squash=(1, 1, 1.15), seg=7)


@model("prop_tree_palm")
def tree_palm(m):
    # What's left of a sea front.
    p = m.root
    luck = Random(6)
    palm_trunk(p, [(-0.05, 0.02, -0.03, 0.084), (-0.045, 0.02, 0.07, 0.066), (-0.02, 0.0, 0.4, 0.05), (0.01, -0.01, 0.8, 0.043), (0.05, 0.0, 1.17, 0.042)], 15)
    palm_head(p, (0.05, 0, 1.18), 0.42, luck)
    heap(p, -0.05, 0.02, 0.17, 0.17, 0.045, "sand", 3)


@model("prop_tree_palm_bent")
def tree_palm_bent(m):
    # It lay down once, thought better of it, and got up again.
    p = m.root
    luck = Random(16)
    palm_trunk(p, [(-0.36, 0.0, -0.04, 0.088), (-0.31, 0.0, 0.06, 0.07), (-0.16, 0.01, 0.27, 0.056), (0.0, 0.0, 0.52, 0.048), (0.075, -0.01, 0.8, 0.043), (0.085, 0, 1.05, 0.042)], 15)
    for i in range(7):
        a = i * math.tau / 7 + luck.uniform(-0.2, 0.2)
        far = luck.uniform(0.09, 0.13)
        wood(p, [(-0.345 + math.cos(a) * 0.05, math.sin(a) * 0.05, 0.075, 0.018), (-0.35 + math.cos(a) * far * 0.75, math.sin(a) * far * 0.75, 0.045, 0.017), (-0.35 + math.cos(a) * far, math.sin(a) * far, -0.02, 0.008)], 5, 2, "wood_dark", knots=0.2)
    palm_head(p, (0.075, 0, 1.06), 0.37, luck, 5)
    heap(p, -0.33, 0.0, 0.13, 0.16, 0.05, "sand", 5)


def cloth(p, spot, cols, rows, there, mat, thick=0.008, patch=None):
    """A ragged sheet with two sides. `spot` gives the place of its corners from 0 to 1 across and down, `there` whether a
    square of it is left, and `patch` another colour for some of them."""
    points, faces, mats, index = [], [], [], {}

    def corner(i, j, s):
        if (i, j, s) not in index:
            u, v = i / cols, j / rows
            q = spot(u, v)
            n = (spot(u + 0.02, v) - spot(u - 0.02, v)).cross(spot(u, v + 0.02) - spot(u, v - 0.02)).normalized()
            index[i, j, s] = len(points)
            points.append(q + n * thick / 2 * s)
        return index[i, j, s]

    def left(i, j):
        return 0 <= i < cols and 0 <= j < rows and there(i, j)
    for i in range(cols):
        for j in range(rows):
            if not left(i, j):
                continue
            own = patch(i, j) if patch else mat
            f = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            faces += [[corner(*c, 1) for c in f], [corner(*c, -1) for c in f[::-1]]]
            mats += [own, own]
            for (a, b), beside in zip(zip(f, f[1:] + f[:1]), ((i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j))):
                if not left(*beside):
                    faces.append([corner(*b, 1), corner(*a, 1), corner(*a, -1), corner(*b, -1)])
                    mats.append(own)
    first = len(p.faces)
    p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)
    p.mats[first:] = mats


@model("prop_tree_torn_sail")
def tree_torn_sail(m):
    # A ship's mast. The rest of the ship is a matter of digging.
    p = m.root
    luck = Random(40)
    foot, top = Vector((-0.13, 0.03, -0.05)), Vector((0.13, -0.04, 1.42))

    def mast(t):
        return foot.lerp(top, t)
    p.rod(foot, top, 0.042, "wood", 0.026, 10)
    for t in (0.2, 0.45, 0.7):
        p.cyl(0.044 - 0.014 * t, 0.026, mast(t), axis=top - foot, mat="iron", seg=10, bevel=0.003)
    # The yard hangs crooked.
    left, right = mast(0.755) + Vector((0.035, -0.45, -0.075)), mast(0.755) + Vector((0.035, 0.44, 0.08))
    p.rod(left, right, 0.024, "wood_dark", 0.018, 8)
    for t in (0.485, 0.515):
        p.ring(0.036, 0.009, left.lerp(right, t) - Vector((0.02, 0, 0)), axis="y", mat="rope", seg=8, sides=5)
    long = [0.5, 0.75, 1.0, 0.85, 0.55, 0.3, 0.25, 0.55, 0.9, 1.0, 0.95, 0.65, 0.8, 0.5]

    def sail(u, v):
        q = left.lerp(right, 0.03 + 0.94 * u)
        belly = 0.13 * math.sin(math.pi * min(v, 1) * 0.75) * math.sin(math.pi * (0.1 + 0.8 * u)) + 0.022 * math.sin(u * 21 + v * 3) * v
        ragged = 0.03 * noise.noise(Vector((u * 11, v * 9, 3)))
        return q + Vector((0.012 + belly, ragged + 0.05 * v * (0.5 - u), 0.018 - 0.56 * v + ragged * v))
    cloth(p, sail, 14, 8, lambda i, j: j < long[i] * 8 and (i, j) not in ((9, 3), (10, 3), (9, 4), (2, 5)), "canvas", 0.009, lambda i, j: "cream" if i in (2, 3) and j in (2, 3) else "canvas")
    for i in range(8):      # What laces it on.
        q = left.lerp(right, 0.06 + 0.88 * i / 7)
        p.ring(0.026, 0.0055, q, axis="y", mat="rope", seg=7, sides=4)
    # The lookout's barrel, with the top of the mast through it, and a flag nobody answers to.
    way = (top - foot).normalized()
    nest = mast(0.9)
    p.lathe([(0, -0.055), (0.062, -0.055), (0.08, 0.055), (0.066, 0.055), (0.052, -0.03), (0, -0.03)], nest, axis=way, mat="wood", seg=12, bevel=0.004)
    for z, r in ((-0.03, 0.068), (0.03, 0.077)):
        p.cyl(r, 0.014, nest + way * z, axis=way, mat="iron", seg=12, bevel=0)
    p.ball(0.024, top, mat="brass", seg=7)
    flag = top - way * 0.03
    cloth(p, lambda u, v: flag + Vector((0.02 + 0.2 * u, 0.02 * math.sin(u * 7), -0.075 * v * (1 - 0.35 * u) - 0.05 * u)), 5, 2, lambda i, j: i < (5 if j == 0 else 3), "works_red", 0.006)
    # Shrouds, with a ladder of rope between two of them, and one that's gone.
    ends = []
    for a in (150, 185, 235, 60):
        end = Vector((foot.x + 0.03 + math.cos(math.radians(a)) * 0.33, math.sin(math.radians(a)) * 0.38, 0.03))
        start = nest - way * 0.05
        p.pipe([start, start.lerp(end, 0.5) - UP * 0.015, end], 0.0075, "rope", 4, 2)
        p.box((0.026, 0.026, 0.1), (end.x, end.y, 0.02), (0, 0, a), "wood_dark", 0.004, taper=(1.3, 1.3))
        ends.append((start, end))
    for i in range(1, 9):
        t = 0.95 - i * 0.092
        a, b = (s.lerp(e, t) - UP * 0.015 * (1 - abs(2 * t - 1)) for s, e in ends[:2])
        p.rod(a, b, 0.0065, "rope", seg=4)
    p.pipe([left + Vector((0, 0.03, 0)), left + Vector((-0.01, 0.02, -0.25)), left + Vector((0.03, 0.03, -0.52)), left + Vector((0.0, 0.05, -0.7))], 0.0075, "rope", 4, 3)
    p.pipe([right - Vector((0, 0.03, 0)), right + Vector((-0.02, -0.02, -0.3)), Vector((right.x - 0.05, right.y - 0.02, 0.45))], 0.0075, "rope", 4, 3)
    heap(p, foot.x, foot.y, 0.27, 0.25, 0.13, "sand", 8, 16, 5)
    p.box((0.3, 0.075, 0.022), (0.17, -0.16, 0.03), (0, -7, 35), "driftwood", 0.005)
    p.box((0.2, 0.07, 0.022), (0.12, 0.2, 0.02), (4, 9, -50), "driftwood", 0.005)


@model("prop_scrub_dune_grass")
def scrub_dune_grass(m):
    # It holds the beach together.
    p = m.root
    luck = Random(21)
    for x, y, n, long in ((0.0, 0.02, 46, 0.4), (0.18, -0.13, 38, 0.33), (-0.17, -0.12, 38, 0.35), (-0.12, 0.19, 38, 0.33), (0.17, 0.16, 38, 0.31), (0.01, -0.24, 30, 0.25), (-0.28, 0.05, 26, 0.23), (0.3, 0.02, 26, 0.23)):
        heap(p, x, y, 0.13, 0.13, 0.045, "sand", n + x * 9, 9, 2)
        tuft(p, (x, y, 0.02), n, (long * 0.72, long), luck, 0.021, (0.08, 0.85), ("leaf_straw", "leaf_palm"), 0.25, 0.07)
        for i in range(3):
            a = luck.random() * math.tau
            foot, tip = Vector((x, y, 0.02)), Vector((x + math.cos(a) * long * 0.25, y + math.sin(a) * long * 0.25, long * 1.06))
            leaf(p, foot, tip - foot, Vector((math.cos(a), math.sin(a), 0.4)), (tip - foot).length, 0.009, "leaf_straw", 0.6, UP, 0, 0)
            for s in (0, math.pi / 2):
                leaf(p, foot.lerp(tip, 0.78), tip - foot, Vector((math.cos(a + s), math.sin(a + s), 0)), long * 0.3, 0.022, "leaf_autumn", 0.6, UP, 0, 0)


def strap(p, points, wide, mat, tone, ways, wave=0.0):
    """A flat strap of weed along some points, a little raised down its middle. `ways` are what each looks at."""
    last = len(points) - 1
    spots, looks = [], []
    for i, (q, n) in enumerate(zip(points, ways)):
        q, n = Vector(q), Vector(n).normalized()
        way = Vector(points[min(i + 1, last)]) - Vector(points[max(i - 1, 0)])
        side = way.cross(n)
        side = side.normalized() if side.length > 1e-5 else n.orthogonal().normalized()
        w = wide / 2 * (0.5 if i == 0 else 0.3 if i == last else 1.0)
        curl = wave * (1 if i % 2 else -1)
        spots += [q + side * w + n * curl, q + n * 0.006, q - side * w - n * curl]
        looks += [(n + side * 0.4).normalized(), n, (n - side * 0.4).normalized()]
    sheet(p, spots, [(3 * i + k, 3 * i + k + 3, 3 * i + k + 4, 3 * i + k + 1) for i in range(last) for k in (0, 1)], looks, mat, tone)


@model("prop_scrub_seaweed")
def scrub_seaweed(m):
    # Kelp. It smells of Tuesday.
    p = m.root
    luck = Random(33)
    heap(p, 0, 0, 0.3, 0.29, 0.2, "leather", 4, 14, 4)
    heap(p, 0.14, -0.13, 0.2, 0.18, 0.15, "seaweed", 6, 12, 3)
    tree = BVHTree.FromPolygons(p.verts, p.faces)

    def high(x, y):
        spot = tree.ray_cast(Vector((x, y, 2)), -UP)[0]
        return max(spot.z, 0.0) if spot else 0.0
    for i in range(64):
        a, far = i * 2.4, 0.33 * math.sqrt(i / 64)
        x, y, b = math.cos(a) * far, math.sin(a) * far, a + luck.uniform(-1.3, 1.3)
        turn, step = luck.uniform(-0.4, 0.4), luck.uniform(0.045, 0.062)
        mat = ("leather", "seaweed", "wood", "seaweed", "leaf_dead")[i % 5]
        line, ways, up = [], [], luck.uniform(0.01, 0.035)
        for k in range(8):
            if math.hypot(x, y) > 0.43:
                break
            line.append((x, y, high(x, y) + 0.008 + up * abs(math.sin(k * 1.35 + i))))
            ways.append((x * 1.2 + 0.25 * math.sin(k * 1.9 + i), y * 1.2 + 0.25 * math.cos(k * 1.9 + i), 0.8))
            b += turn + luck.uniform(-0.12, 0.12)
            x, y = x + math.cos(b) * step, y + math.sin(b) * step
        if len(line) < 3:
            continue
        strap(p, line, luck.uniform(0.04, 0.062), mat, luck.random(), ways, 0.004)
        if i % 3 == 0:      # The bladders that kept it afloat.
            for q in line[2:-1:2]:
                p.ball(0.0145, Vector(q) + UP * 0.012, mat="leaf_autumn", seg=6)
    # A stalk lying across the top, with the root that let go.
    line = [(-0.24, 0.12), (-0.12, 0.06), (0.0, 0.07), (0.1, 0.0), (0.2, -0.04), (0.29, -0.13)]
    p.pipe([(x, y, high(x, y) + 0.03) for x, y in line], 0.015, "leather", 6, 3, r2=0.022)
    for i in range(7):
        b = -0.75 + (i - 3) * 0.42
        x, y = 0.29 + math.cos(b) * 0.05, -0.13 + math.sin(b) * 0.05
        p.pipe([(0.285, -0.125, high(0.285, -0.125) + 0.03), (x, y, high(x, y) + 0.035), (x + math.cos(b) * 0.04, y + math.sin(b) * 0.04, 0.02)], 0.009, "wood", 4, 1, r2=0.004)


def barnacles(p, first, count, luck, low=0.0, high=0.5, patchy=0.05, size=(0.012, 0.022)):
    """Barnacles in patches on the faces added since `first`, between two heights."""
    faces = []
    for i in range(first, len(p.faces)):
        q = [p.verts[v] for v in p.faces[i]]
        for k in range(1, len(q) - 1):
            area = (q[k] - q[0]).cross(q[k + 1] - q[0])
            if area.length > 1e-6:
                faces.append((area.length, q[0], q[k], q[k + 1], area.normalized()))
    whole, done, tries = [f[0] for f in faces], 0, 0
    while done < count and tries < count * 40:
        tries += 1
        _, a, b, c, n = luck.choices(faces, whole)[0]
        u, v = sorted((luck.random(), luck.random()))
        spot = a * u + b * (v - u) + c * (1 - v)
        if not low < spot.z < high or n.z < -0.3 or noise.noise(spot * 6) < patchy:
            continue
        done += 1
        r = luck.uniform(*size)
        side = n.orthogonal().normalized()
        ring = [side * math.cos(i * math.tau / 5) + n.cross(side) * math.sin(i * math.tau / 5) for i in range(5)]
        points = [spot + w * r - n * 0.004 for w in ring] + [spot + w * r * 0.5 + n * r * 0.85 for w in ring] + [spot + n * r * 0.45]
        skin(p, points, [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)] + [(5 + i, 5 + (i + 1) % 5, 10) for i in range(5)],
             [[(ring[i] + n * 0.6), (ring[(i + 1) % 5] + n * 0.6), (ring[(i + 1) % 5] + n * 0.6), (ring[i] + n * 0.6)] for i in range(5)] + [[n] * 3] * 5, ["bone"] * 5 + ["dark"] * 5, [luck.random()] * 10)


def weed(p, tree, a, z, long, luck, middle=(0, 0), mats=("seaweed", "leaf_palm", "leather"), wide=(0.03, 0.05)):
    """A strap of weed that hangs down the side of something from the height `z`, at the angle `a` round it."""
    line, ways = [], []
    steps = max(3, round(long / 0.06))
    lean = luck.uniform(-0.25, 0.25)
    for i in range(steps + 1):
        h = z - long * i / steps
        if h < 0.0:
            break
        b = a + lean * i / steps + 0.05 * math.sin(i * 2.0 + a * 9)
        out = Vector((math.cos(b), math.sin(b), 0))
        spot, n, *_ = tree.ray_cast(Vector((*middle, h)) + out * 2, -out)
        if spot is None:
            continue
        n = n if n.dot(out) > 0 else -n
        if line and (spot - line[-1]).length > 0.2:
            break
        line.append(spot + n * 0.007 + out * 0.004)
        ways.append(n + out * 0.3)
    if len(line) > 2:
        strap(p, line, luck.uniform(*wide), luck.choice(mats), luck.random(), ways, 0.003)


@model("prop_rock_sea_rocks")
def rock_sea_rocks(m):
    # The tide went out some years ago, and they're still waiting.
    p = m.root
    luck = Random(51)
    for x, y, z, r, mat, count in ((-0.06, 0.08, 0.36, (0.27, 0.25, 0.46), "basalt", 18), (0.17, -0.1, 0.2, (0.26, 0.25, 0.34), "rock_dark", 17), (-0.22, -0.17, 0.14, (0.23, 0.24, 0.29), "basalt", 16), (0.17, 0.24, 0.15, (0.23, 0.2, 0.31), "basalt", 15),
                                   (-0.29, 0.2, 0.11, (0.17, 0.2, 0.22), "rock_dark", 14), (0.02, -0.34, 0.06, (0.17, 0.12, 0.15), "basalt", 12), (0.39, 0.06, 0.03, (0.09, 0.12, 0.1), "rock_dark", 11), (0.36, -0.36, 0.02, (0.07, 0.08, 0.06), "basalt", 10)):
        boulder(p, (x, y, z), r, luck, mat, count, 0.018)
    whole = len(p.faces)
    tree = BVHTree.FromPolygons(p.verts, p.faces)
    for a0, z0, spreads, count in ((-0.9, 0.62, 0.55, 15), (2.0, 0.6, 0.6, 14), (-2.5, 0.42, 0.6, 13), (0.6, 0.45, 0.45, 11), (-1.6, 0.34, 0.4, 9), (3.4, 0.5, 0.4, 8)):
        for i in range(count):
            t = luck.uniform(-1, 1)
            weed(p, tree, a0 + spreads * t, z0 - 0.12 * abs(t) + luck.uniform(-0.04, 0.05), luck.uniform(0.2, 0.42) * (1.1 - 0.4 * abs(t)), luck)
    spare = p.faces[whole:], p.normals[whole:], p.mats[whole:], p.wear[whole:], p.tone[whole:]
    del p.faces[whole:], p.normals[whole:], p.mats[whole:], p.wear[whole:], p.tone[whole:]
    barnacles(p, 0, 105, luck, 0.02, 0.5, 0.02)
    for to, some in zip((p.faces, p.normals, p.mats, p.wear, p.tone), spare):
        to += some
    grow(p, 0.98)


@model("prop_rock_rowing_boat")
def rock_rowing_boat(m):
    # Somebody rowed out for an hour, and the sea left first.
    p = m.root
    luck = Random(9)
    long, planks, cols = 0.94, 5, 12

    def spot(s, t, off, y):
        half = 0.255 * (1 - (abs(s - 0.42) / 0.58) ** 2.5 if s > 0.42 else 1 - 0.34 * ((0.42 - s) / 0.42) ** 2)
        keel = 0.11 * max(0, (s - 0.72) / 0.28) ** 2
        top = 0.32 + 0.14 * max(0, (s - 0.4) / 0.6) ** 2 + 0.035 * max(0, (0.4 - s) / 0.4) ** 2
        closed = min(1, (1 - s) * 7)
        return Vector((-long / 2 + long * s * 0.95 + 0.05 * t * s ** 5 - 0.03 * t * (1 - s) ** 5, y * max(half * t ** 0.55 + off * closed, 0), keel + (top - keel) * t ** 1.35))

    def boat(q):
        for y in (-1, 1):
            rows = [(t, o) for i in range(planks) for t, o in ((i / planks, 0.013), ((i + 1) / planks, 0.002))] + [(i / planks, -0.02) for i in range(planks, -1, -1)]
            mats = []
            for i in range(planks):
                mats += ["patina" if i == planks - 1 else ("driftwood", "wood")[i % 2], "wood_dark" if i < planks - 1 else "wood"]
            mats += ["wood", "driftwood"] * planks
            points = [spot(c / cols, t, o, y) + (Vector((0, 0, 0.014)) if o < 0 and t < 1 else Vector()) for t, o in rows for c in range(cols + 1)]
            faces, own = [], []
            hole = {(2, 4), (2, 5), (2, 6), (3, 5), (1, 6)} if y > 0 else {(3, 8)}
            for k in range(len(rows) - 1):
                plank = k // 2 if k < planks * 2 - 1 and k % 2 == 0 else planks * 3 - 1 - k if k >= planks * 2 else -1
                for c in range(cols):
                    if (plank, c) in hole:
                        continue
                    a, b = k * (cols + 1) + c, (k + 1) * (cols + 1) + c
                    faces.append((a, a + 1, b + 1, b) if y < 0 else (b, b + 1, a + 1, a))
                    own.append(mats[k])
            first = len(q.faces)
            q._solid(points, faces, (0, 0, 0), (0, 0, 0), "wood", 0)
            q.mats[first:] = own
            # The rail, the ribs, and a rowlock.
            q.pipe([spot(c / 6, 1, 0.0, y) + UP * 0.006 for c in range(7)], 0.0165, "wood", 6, 2)
            for s in (0.14, 0.28, 0.42, 0.56, 0.7, 0.83):
                q.pipe([spot(s, t, -0.026, y) + UP * 0.012 for t in (0.0, 0.12, 0.35, 0.65, 0.97)], 0.0105, "wood_dark", 4, 1)
            at = spot(0.5, 1, 0, y)
            q.ring(0.018, 0.005, at + UP * 0.038, axis="x", mat="rust", seg=8, sides=4)
            q.cyl(0.012, 0.02, at + UP * 0.018, mat="rust_dark", seg=6, bevel=0)
        # The board across the stern, the keel and the stem.
        end = [spot(0.0, t, 0.006, y) for y in (-1, 1) for t in (0.0, 0.1, 0.3, 0.6, 1.0)]
        q.hull([v + Vector((x, 0, 0)) for v in end for x in (-0.012, 0.018)], mat="driftwood", bevel=0.005)
        q.box((0.012, 0.3, 0.055), (-long / 2 - 0.022, 0, 0.27), mat="patina", bevel=0.003)
        under = [spot(s, 0, 0, 1) for s in (0, 0.3, 0.6, 0.75, 0.85, 0.93, 1.0)] + [spot(1.0, t, 0, 1) for t in (0.3, 0.6, 1.0)]
        line = [(v.x, v.z) for v in under]
        line[-1] = (line[-1][0], line[-1][1] + 0.05)
        outer = [(line[0][0], line[0][1] - 0.028)] + [(x + (0.03 if i > 5 else 0.018 if i > 3 else 0), z - (0.028 if i < 6 else 0.012 if i < 8 else 0)) for i, (x, z) in enumerate(line)][1:]
        q.slab([(x - 0.012 * (i > 5), z + 0.012 * (i < 7)) for i, (x, z) in enumerate(line)] + outer[::-1], 0.032, plane="xz", mat="wood_dark", bevel=0.005)
        # Seats, one of them broken, and boards to stand on.
        for s, t in ((0.2, 0.62), (0.76, 0.66)):
            a, b = spot(s, t, -0.02, -1), spot(s, t, -0.02, 1)
            q.box((0.1, (b - a).length, 0.022), (a + b) / 2, mat="driftwood", bevel=0.004)
        a, b = spot(0.48, 0.62, -0.02, -1), spot(0.48, 0.62, -0.02, 1)
        q.beam(a, a.lerp(b, 0.42) - UP * 0.075, (0.095, 0.022), "driftwood", 0.004)
        q.beam(b, b.lerp(a, 0.3) - UP * 0.015, (0.095, 0.022), "driftwood", 0.004)
        for y in (-0.06, 0.0, 0.06):
            q.box((0.62, 0.048, 0.014), (-0.08, y, 0.052), mat="wood", bevel=0.003)
        # One oar.
        q.rod((-0.36, 0.13, 0.12), (0.33, -0.2, 0.47), 0.0135, "wood", seg=6)
        q.slab([(-0.09, -0.022), (-0.075, -0.036), (0.075, -0.036), (0.09, -0.02), (0.09, 0.02), (0.075, 0.036), (-0.075, 0.036), (-0.09, 0.022)], 0.012, (0.39, -0.23, 0.5), (24, -24, -25), mat="patina", bevel=0.003)
    p._placed(boat, placed((-0.01, 0.0, 0.045), (19, -2, 0)))
    heap(p, -0.1, -0.02, 0.2, 0.1, 0.15, "sand", 4, 10, 3)
    heap(p, -0.05, -0.27, 0.4, 0.15, 0.13, "sand", 2, 16, 4)
    heap(p, 0.0, 0.2, 0.34, 0.14, 0.1, "sand", 7, 14, 4)
    # A lobster pot, and the anchor, which held.
    pot = Vector((0.27, 0.31, 0.02))
    p.box((0.22, 0.17, 0.02), pot, mat="driftwood", bevel=0.004)
    for x in (-0.1, -0.035, 0.035, 0.1):
        p.pipe([pot + Vector((x, math.cos(a) * 0.08, math.sin(a) * 0.12)) for a in (0, 0.55, 1.1, 1.57, 2.04, 2.6, math.pi)], 0.007, "wood", 4, 1)
    for a in (0.35, 0.8, 1.3, 1.85, 2.35, 2.8):
        p.rod(pot + Vector((-0.11, math.cos(a) * 0.081, math.sin(a) * 0.121)), pot + Vector((0.11, math.cos(a) * 0.081, math.sin(a) * 0.121)), 0.0055, "rope", seg=4)
    p.pipe([(0.42, -0.03, 0.36), (0.45, -0.12, 0.2), (0.4, -0.22, 0.09), (0.44, -0.3, 0.06), (0.47, -0.38, 0.09)], 0.009, "rope", 5, 3)

    def anchor(q):
        q.rod((0, 0, 0), (0, 0, 0.2), 0.012, "rust", seg=6)
        q.ring(0.024, 0.006, (0, 0, 0.22), axis="x", mat="rust_dark", seg=8, sides=4)
        q.rod((-0.055, 0, 0.165), (0.055, 0, 0.165), 0.008, "rust_dark", seg=5)
        q.pipe([(0, -0.1, 0.075), (0, -0.065, 0.02), (0, 0, 0.0), (0, 0.065, 0.02), (0, 0.1, 0.075)], 0.012, "rust", 6, 2)
        both(lambda s: q.hull([(0, s * 0.075, 0.05), (0, s * 0.125, 0.06), (-0.018, s * 0.1, 0.075), (0.018, s * 0.1, 0.075), (0, s * 0.11, 0.115)], mat="rust", bevel=0))
    p._placed(anchor, placed((0.3, -0.34, 0.07), (0, -80, 150)))
    grow(p, 0.93)


@model("prop_rock_tetrapod")
def rock_tetrapod(m):
    # It was put here to stop the sea. It has.
    p = m.root
    luck = Random(14)
    middle = Vector((-0.09, 0, 0.275))
    flat, down = math.cos(math.radians(19.5)), -math.sin(math.radians(19.5))
    ways = [Vector((math.cos(a) * flat, math.sin(a) * flat, down)) for a in (0, math.tau / 3, -math.tau / 3)] + [UP]
    for i, way in enumerate(ways):
        far = 0.52 if i == 3 else 0.475
        first, spots = len(p.faces), len(p.verts)
        p.lathe([(0, 0), (0.176, 0.0), (0.168, 0.12), (0.156, 0.24), (0.144, far - 0.1), (0.137, far - 0.03), (0.112, far), (0, far)], middle, axis=way, mat="concrete", seg=14, bevel=0.008)
        for v in p.verts[spots:]:      # Years of weather.
            v += (v - middle).normalized() * noise.noise(v * 9) * 0.014 - way * 0.01 * noise.noise(v * 6 + Vector((3, 0, 0))) * (1 if (v - middle).dot(way) > far * 0.8 else 0)
        facet(p, first, 0.25)
        # The ring where the mould was joined, and what's left of the rods.
        p.ring(0.1565, 0.006, middle + way * 0.25, axis=way, mat="stone", seg=14, sides=4)
        side = way.orthogonal().normalized()
        other = way.cross(side)
        p.cyl(0.09, 0.012, middle + way * (far - 0.004), axis=way, mat="stone", seg=9, bevel=0)
        for k in range(4 if i == 3 else 3):
            b = k * math.tau / 3.3 + i
            out = side * math.cos(b) + other * math.sin(b)
            start = middle + way * (far - 0.02) + out * 0.05
            top = luck.uniform(0.09, 0.14) if i == 3 else luck.uniform(0.035, 0.06)
            p.pipe([start, start + way * top * 0.6 + out * 0.005, start + way * top + out * luck.uniform(0.01, 0.045)], 0.0115, "rust", 5, 2)
            if i == 3:      # Rust that has run down from them.
                a = math.atan2(out.y, out.x)
                n = Vector((math.cos(a), math.sin(a), 0))
                wide = luck.uniform(0.016, 0.026)
                strap(p, [middle + n * r + UP * z for r, z in ((0.118, far - 0.008), (0.1445, far - 0.035), (0.1505, far - 0.12), (0.1575, far - 0.22 - luck.uniform(0, 0.05)))], wide, "rust", luck.random(), [n] * 4)
    p.ball(0.183, middle, mat="concrete", seg=14)
    whole = len(p.faces)
    tree = BVHTree.FromPolygons(p.verts, p.faces)
    barnacles(p, 0, 85, luck, 0.0, 0.24, 0.02, (0.011, 0.019))
    for i in range(3):
        a = i * math.tau / 3
        for k in range(11):
            b = luck.uniform(-0.5, 0.5)
            side = Vector((-math.sin(a), math.cos(a), 0))
            start = middle + ways[i] * (0.27 + 0.05 * i + luck.gauss(0, 0.05))
            most = luck.choice((3, 4, 6, 7))
            line, looks = [], []
            sign = -1 if k % 2 else 1
            for c in range(most):
                turn = b * 0.5 + c * 0.32
                n = (UP * math.cos(turn) + side * sign * math.sin(turn))
                hit, normal, *_ = tree.ray_cast(start + ways[i] * 0.02 * c * b + n * 0.4, -n)
                if hit is None or hit.z < 0:
                    break
                line.append(hit + n * 0.007)
                looks.append(n)
            if len(line) > 2:
                strap(p, line, luck.uniform(0.028, 0.048), luck.choice(("seaweed", "seaweed", "moss")), luck.random(), looks, 0.003)
    heap(p, 0.27, 0.0, 0.17, 0.19, 0.07, "sand", 3)
    heap(p, -0.27, 0.33, 0.17, 0.13, 0.07, "sand", 5)
    heap(p, -0.27, -0.33, 0.17, 0.13, 0.07, "sand", 8)
    for x, y, r in ((0.2, 0.3, 0.05), (0.27, 0.25, 0.03), (-0.42, 0.05, 0.045)):
        boulder(p, (x, y, r * 0.3), (r, r * 0.85, r * 0.7), luck, "concrete", 10, 0.006)
    grow(p, 0.98)


@model("prop_shells")
def shells(m):
    # A starfish, a scallop, a whelk and a small one.
    p = m.root
    luck = Random(4)
    at, r = Vector((-0.03, 0.02, 0)), 0.082
    points, ways, faces = [at + UP * 0.024], [UP], []
    for i in range(5):
        for turn, far, z in ((-0.5, 0.4, 0.004), (-0.17, 0.62, 0.003), (0, 0.55, 0.017), (0, 1.0, 0.006), (0.17, 0.62, 0.003)):
            a = 0.4 + math.tau * (i + turn) / 5
            points.append(at + Vector((math.cos(a) * r * far, math.sin(a) * r * far, z)))
            ways.append((UP + Vector((math.cos(a + turn * 2), math.sin(a + turn * 2), 0)) * (0.7 if z < 0.01 else 0.1)).normalized())
    for i in range(5):
        k, n = 1 + i * 5, 1 + (i + 1) % 5 * 5
        faces += [(0, k, k + 2), (0, k + 2, n), (k, k + 1, k + 2), (k + 1, k + 3, k + 2), (k + 3, k + 4, k + 2), (k + 4, n, k + 2)]
    sheet(p, points, faces, ways, "orange", 0.6)
    for i in range(5):
        a = 0.4 + math.tau * i / 5
        for t in (0.25, 0.5, 0.74):
            dot(p, at + Vector((math.cos(a) * r * t, math.sin(a) * r * t, 0.0245 - 0.0155 * t)), UP, 0.0062 - 0.002 * t, "cream")

    def scallop(q):
        points, ways, faces, mats = [Vector((0, 0, 0.008))], [UP], [], []
        for i in range(9):
            a = math.radians(-68 + 17 * i)
            for far, z in ((0.028, 0.021), (0.05, 0.003)):
                points.append(Vector((math.sin(a) * far, math.cos(a) * far, z + (0.0035 if i % 2 else 0))))
                ways.append((UP + Vector((math.sin(a), math.cos(a), 0)) * (0.2 if z > 0.01 else 0.9)).normalized())
        for i in range(8):
            k = 1 + i * 2
            faces += [(0, k, k + 2), (k, k + 1, k + 3, k + 2)]
            mats += ["pink" if i // 2 % 2 else "cream"] * 2
        sheet(q, points, faces, ways, mats, 0.6)
        q.box((0.032, 0.012, 0.008), (0, -0.002, 0.006), mat="pink", bevel=0)
    p._placed(scallop, placed((0.072, -0.052, 0), (0, 0, 200)))

    def whelk(q):
        q.lathe([(0, -0.022), (0.014, -0.012), (0.026, 0.01), (0.017, 0.022), (0.019, 0.027), (0.011, 0.038), (0.012, 0.042), (0, 0.06)], mat="canvas", seg=7)
    p._placed(whelk, placed((0.05, 0.075, 0.02), (0, 82, 35)))
    p._placed(lambda q: q.lathe([(0, -0.012), (0.014, 0.0), (0.009, 0.01), (0.01, 0.013), (0, 0.026)], mat="cream", seg=6), placed((-0.075, -0.07, 0.012), (0, 80, 160)))


# ---- The snow ----

def bough(p, at, a, long, wide, drop, luck, thick=0.034):
    """One branch of a fir, like a hand held out, with needles for fingers and snow on the back of it."""
    out = Vector((math.cos(a), math.sin(a), 0))
    side = Vector((-out.y, out.x, 0))
    at = Vector(at)
    shape = (0.25, 0.68, 1.0, 0.95, 0.35)

    def broad(t):
        i = min(int(t * 4), 3)
        return wide * (shape[i] + (shape[i + 1] - shape[i]) * (t * 4 - i))

    def spot(t, s):
        return at + out * long * t + side * s * broad(min(t, 1)) - UP * (drop * t ** 1.5 + 0.45 * broad(min(t, 1)) * s * s)
    n = (UP + out * 0.45).normalized()
    tone = luck.random() * 0.5
    points = [spot(i / 4, s) for i in range(5) for s in (1, 0, -1)]
    ways = [(n + side * s * 0.5).normalized() for i in range(5) for s in (1, 0, -1)]
    sheet(p, points, [(3 * i + k, 3 * i + k + 3, 3 * i + k + 4, 3 * i + k + 1) for i in range(4) for k in (0, 1)], ways, "leaf_dark", tone)
    for t in (0.35, 0.55, 0.75, 0.93):
        for s in (-1, 1):
            size = long * luck.uniform(0.24, 0.32)
            leaf(p, spot(t, s * 0.8), side * s * 0.75 + out * (0.6 + 0.5 * t) - UP * 0.55, n, size, size * 0.5, "leaf_dark" if luck.random() < 0.85 else "leaf", tone + luck.random() * 0.4, (n + side * s * 0.4).normalized())
    size = long * 0.34
    leaf(p, spot(0.92, 0), out - UP * 0.6, n, size, size * 0.55, "leaf_dark", tone, n)
    # The snow, with a wavy edge.
    if thick:
        points, ways = [], []
        for i, t in enumerate((0.1, 0.32, 0.54, 0.74, 0.9)):
            for s, up in ((0.74, 0.0), (0.36, 1.0), (-0.36, 1.0), (-0.74, 0.0)):
                edge = up == 0 or i in (0, 4)
                q = spot(t + (luck.uniform(-0.05, 0.05) if edge else 0), s * (luck.uniform(0.82, 1.18) if edge else 1.0) * (0.7 if i == 4 else 1))
                points.append(q + UP * (0.004 if edge else thick * luck.uniform(0.85, 1.2)))
                ways.append((n + side * s * (0.9 if edge else 0.35) + out * (0.7 if i == 4 else 0)).normalized())
        sheet(p, points, [(4 * i + k, 4 * i + k + 4, 4 * i + k + 5, 4 * i + k + 1) for i in range(4) for k in range(3)], ways, "leaf_frost", 0.4 + tone)


def fir(p, x, y, high, r, tiers, luck, r2=0.09, lowest=0.24, most=9):
    """A whole fir with its foot at x and y. `most` is how many branches the lowest ring has."""
    wood(p, [(x, y, -0.03, 0.075 * high / 1.4), (x, y, 0.08, 0.052 * high / 1.4), (x, y, high * 0.5, 0.036), (x, y, high * 0.93, 0.01)], 7, 2, knots=0.25)
    for k in range(tiers):
        t = k / (tiers - 1)
        long = r + (r2 - r) * t ** 0.9
        z = high * (lowest + (0.9 - lowest) * (1 - (1 - t) ** 1.25)) + long * 0.32
        drop = long * 0.62
        count = max(4, round(most - (most - 4.6) * t))
        # What's behind the branches, so that nobody sees through.
        ring = [Vector((x + math.cos(math.tau * i / 9) * long * 0.7, y + math.sin(math.tau * i / 9) * long * 0.7, z - drop * 0.72)) for i in range(9)]
        sheet(p, [Vector((x, y, z + 0.05))] + ring, [(0, 1 + i, 1 + (i + 1) % 9) for i in range(9)], [UP] + [(q - Vector((x, y, q.z)) + UP * long * 0.5).normalized() for q in ring], "leaf_dark", 0.0)
        for i in range(count):
            a = k * 0.9 + math.tau * (i + luck.uniform(-0.14, 0.14)) / count
            far = long * luck.uniform(0.9, 1.08)
            bough(p, (x, y, z + luck.uniform(-0.015, 0.015)), a, far, far * 0.42 * 7.5 / (count + 1), drop * luck.uniform(0.88, 1.12), luck, 0.022 + 0.04 * long if luck.random() < 0.86 else 0)
    # The very top.
    p.lathe([(0.0, high * 0.86), (r2 * 0.75, high * 0.875), (r2 * 0.42, high * 0.94), (0, high)], (x, y, 0), mat="leaf_frost", seg=7)


@model("prop_tree_fir")
def tree_fir(m):
    # Everybody's idea of one, with last night's snow on it.
    p = m.root
    luck = Random(25)
    fir(p, 0, 0, 1.5, 0.4, 8, luck, most=9)
    heap(p, 0, 0, 0.19, 0.19, 0.07, "snow", 3)


@model("prop_tree_fir_twin")
def tree_fir_twin(m):
    # A tall one, and one that's catching up.
    p = m.root
    luck = Random(28)
    fir(p, -0.1, 0.11, 1.46, 0.32, 7, luck, most=8)
    fir(p, 0.17, -0.2, 0.92, 0.25, 5, luck, 0.085, 0.2, 7)
    heap(p, 0.02, -0.03, 0.27, 0.27, 0.06, "snow", 5)


@model("prop_tree_bare_snow")
def tree_bare_snow(m):
    # An old black tree with a white line drawn along the top of it.
    p = m.root
    luck = Random(46)
    wood(p, [(0, 0, -0.03, 0.14), (0, 0, 0.08, 0.1), (-0.02, 0.01, 0.28, 0.078), (0.01, 0.0, 0.5, 0.074), (0, 0, 0.64, 0.045)], 10, 3, "char", ridges=4, knots=0.3, twist=3)
    flare(p, 7, 0.1, 0.26, 0.18, "char", luck)
    for i, (z, rise, long) in enumerate(((0.36, 0.35, 0.25), (0.42, 0.55, 0.26), (0.5, 0.6, 0.25), (0.5, 0.95, 0.27), (0.56, 1.5, 0.28), (0.46, 0.45, 0.24))):
        a = 1.1 + i * 2.4
        fork(p, (0, 0, z), (math.cos(a), math.sin(a), rise), long, 0.043, 2, luck, ("char",), 5, (2, 3), 0.6, 0.12, 0.72, 0.64, 0.5, snow=0.026)
    heap(p, 0, 0, 0.22, 0.22, 0.08, "snow", 6)
    # What the wind stuck to one side of the trunk.
    for z, high, wide in ((0.2, 0.2, 0.05), (0.42, 0.16, 0.04)):
        strap(p, [Vector((0.02, 0.0, z + high * t)) + Vector((-0.55, 0.83, 0)) * (0.093 - 0.02 * t - 0.03 * z) for t in (0, 0.3, 0.7, 1)], wide * 1.8, "snow", 0.6, [Vector((-0.55, 0.83, 0.1))] * 4)


@model("prop_scrub_snow_bush")
def scrub_snow_bush(m):
    # A bush that has pulled the covers up.
    p = m.root
    clumps = [(0.19, -0.14, 0.12, 0.2, 0.2, 0.17), (-0.16, -0.18, 0.13, 0.2, 0.19, 0.18), (0.17, 0.18, 0.13, 0.2, 0.2, 0.17), (-0.19, 0.15, 0.12, 0.2, 0.2, 0.18), (0.0, 0.02, 0.19, 0.21, 0.21, 0.19)]
    leaves(p, clumps, 560, long=(0.05, 0.08), wide=0.5, seed=7, light=0.1, hang=0.7, lift=0.6, below=0.15, mats=("leaf_dark", "leaf"))

    under = Part(p.whole, "under", (0, 0, 0), (0, 0, 0), None)
    for x, y, z, rx, ry, rz in clumps:
        under.ball(1, (x, y, z + 0.012), squash=(rx * 1.03, ry * 1.03, rz * 1.03), seg=14)
    drape(p, "leaf_frost", 0.045, 6, 0.045, steep=0.5, bare=-0.5, low=0.12, jump=0.085, lap=0.02, grain=6, over=under)


@model("prop_scrub_frozen_twigs")
def scrub_frozen_twigs(m):
    # Whatever it was in summer, it's glass now.
    p = m.root
    luck = Random(39)

    def tip(end, way):
        p.rod(end - way * 0.028, end + way * 0.014, 0.0105, "frost", 0.005, 4)
    for i, w in enumerate(spread(30, luck, 0.6)):
        if w.z < 0.2:
            continue
        fork(p, (w.x * 0.07, w.y * 0.07, 0.0), (w.x * 0.95, w.y * 0.95, w.z * 0.8 + 0.25), 0.165, 0.0145, 1 + (i % 2), luck, ("bark", "bark", "wood_dark"), 4, (2, 3), 0.5, 0.12, 0.62, 0.74, 0.35, 1, snow=0.013, tip=tip)
    heap(p, 0, 0, 0.21, 0.2, 0.07, "snow", 2, 18, 4)


@model("prop_rock_ice_block")
def rock_ice_block(m):
    # Something is in there. It has been waiting longer than you have.
    p = m.root
    luck = Random(65)

    def block(foot, top, high, chips, more=0.0):
        """The corners of a block that's narrower at its top, with bits knocked off. Its sides stay flat."""
        out = []

        def corner(a, b, z, x=0.0, y=0.0):
            t = z / high
            return Vector((a * (foot[0] - (foot[0] - top[0]) * t - x), b * (foot[1] - (foot[1] - top[1]) * t - y), z + more))
        for (a, b), (up, cut) in chips.items():
            out += [Vector((a * foot[0], b * foot[1], -0.03)), corner(a, b, up, cut), corner(a, b, up, 0, cut), corner(a, b, up + 0.02, cut * 0.8, cut * 0.8), corner(a, b, up - cut * 1.2)]
        return out
    # How high each corner is, and how much of it has gone.
    chips = {(-1, -1): (0.68, 0.06), (-1, 1): (0.82, 0.12), (1, -1): (0.7, 0.17), (1, 1): (0.77, 0.07)}
    foot, top, high, skin_deep = (0.4, 0.385), (0.32, 0.3), 0.74, 0.034
    first = len(p.faces)
    p.hull(block(foot, top, high, chips), mat="ice", bevel=0.012)
    facet(p, first, 0.8)

    def face(way):
        """The place where one side of the block meets the ground: along it, up it and out of it."""
        k = 0 if way.x else 1
        lean = Vector((0, 0, high)) - way * (foot[k] - top[k])
        up = lean.normalized()
        side = UP.cross(way)
        base = Matrix((side, up, side.cross(up))).transposed().to_4x4()
        base.translation = way * foot[k]
        return base

    def shadow(q, line):
        """A dark shape that fades out at its edge."""
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(line, line[1:] + line[:1]))
        line = [Vector(v) for v in (line if area > 0 else line[::-1])]

        def inside(far):
            out = []
            for k, v in enumerate(line):
                a, b = (v - line[k - 1]).normalized(), (line[(k + 1) % len(line)] - v).normalized()
                n = Vector((-a.y - b.y, a.x + b.x))
                out.append(tuple(v + n / max(n.length_squared / 2, 0.7) * far))
            return out
        for far, thick, mat in ((-0.016, 0.02, "frost_dark"), (0.0, 0.03, "slate"), (0.02, 0.038, "storm")):
            q.slab(inside(far), thick, mat=mat, bevel=0)

    # An old machine, seen a little from each side.
    def front(q):
        shadow(q, [(-0.17, 0.04), (-0.05, 0.04), (-0.05, 0.16), (0.05, 0.16), (0.05, 0.04), (0.17, 0.04), (0.15, 0.24), (0.2, 0.27), (0.23, 0.14), (0.3, 0.15), (0.28, 0.4), (0.17, 0.47), (0.1, 0.48), (0.1, 0.6), (0.06, 0.645), (-0.06, 0.645), (-0.1, 0.6), (-0.1, 0.48), (-0.17, 0.47), (-0.24, 0.52), (-0.29, 0.47), (-0.2, 0.36), (-0.14, 0.25)])
        for x in (-0.045, 0.045):
            q.cyl(0.024, 0.044, (x, 0.57, 0.0), mat="frost_dark", seg=9, bevel=0)
        # Its hand is flat against the ice.
        q.cyl(0.05, 0.034, (-0.255, 0.5, 0), mat="slate", seg=8, bevel=0)
        for i in range(4):
            a = math.radians(48 + 29 * i)
            q.rod((-0.255, 0.5, 0.008), (-0.255 + math.cos(a) * 0.115, 0.5 + math.sin(a) * 0.115, 0.01), 0.0135, "slate", seg=5)

    def profile(s):
        def make(q):
            line = [(-0.12, 0.04), (0.08, 0.04), (0.08, 0.09), (0.02, 0.11), (0.05, 0.26), (0.13, 0.3), (0.28, 0.27), (0.29, 0.34), (0.14, 0.4), (0.12, 0.47), (0.2, 0.52), (0.19, 0.63), (0.07, 0.65), (0.0, 0.57), (-0.17, 0.55), (-0.26, 0.44), (-0.25, 0.28), (-0.12, 0.22), (-0.06, 0.13)]
            shadow(q, [(x * s, y) for x, y in line])
            q.cyl(0.022, 0.044, (0.14 * s, 0.58, 0), mat="frost_dark", seg=9, bevel=0)
        return make

    def behind(q):
        shadow(q, [(-0.17, 0.04), (-0.05, 0.04), (-0.05, 0.16), (0.05, 0.16), (0.05, 0.04), (0.17, 0.04), (0.16, 0.2), (0.26, 0.24), (0.27, 0.42), (0.2, 0.49), (0.12, 0.5), (0.12, 0.62), (0.07, 0.62), (0.06, 0.5), (-0.06, 0.5), (-0.07, 0.66), (-0.12, 0.66), (-0.13, 0.5), (-0.22, 0.47), (-0.28, 0.36), (-0.25, 0.22), (-0.16, 0.2)])
    x, y = Vector((1, 0, 0)), Vector((0, 1, 0))
    for way, make in ((x, front), (-x, behind), (y, profile(-1)), (-y, profile(1))):
        p._placed(make, face(way))
    first = len(p.faces)
    p.hull(block([q + skin_deep for q in foot], [q + skin_deep for q in top], high, chips, 0.03), mat="glass_clear", bevel=0.02)
    facet(p, first, 0.7)
    # Cracks.
    for way, line in ((x, ((0.33, 0.1), (0.24, 0.2), (0.27, 0.3), (0.2, 0.38))), (-y, ((-0.32, 0.6), (-0.24, 0.5), (-0.27, 0.38))), (-x, ((0.3, 0.14), (0.24, 0.27), (0.28, 0.36))), (y, ((0.3, 0.55), (0.22, 0.44), (0.25, 0.34), (0.2, 0.28)))):
        p._placed(lambda q: q.pipe([(u, v, skin_deep) for u, v in line], 0.005, "snow", 4, 1, r2=0.002), face(way))
    rim = drape(p, "snow", 0.05, 5, steep=0.6, bare=-0.35, low=0.45, jump=0.09, lap=0.022, grain=3.5)
    icicles(p, rim, 18, luck, (0.06, 0.16), 0.5, 0.014)
    for a, b, r in ((0.37, -0.38, 0.12), (0.22, -0.44, 0.055), (0.45, -0.22, 0.045), (-0.42, -0.37, 0.08), (0.42, 0.4, 0.06), (-0.42, 0.3, 0.06)):
        boulder(p, (a, b, r * 0.5), (r, r * 0.85, r), luck, "ice", 9, 0.007)
    for a, b, rx, ry, z in ((-0.05, -0.38, 0.3, 0.1, 0.07), (0.05, 0.38, 0.32, 0.1, 0.08), (-0.38, 0.0, 0.1, 0.27, 0.08), (0.39, 0.08, 0.09, 0.2, 0.06)):
        heap(p, a, b, rx, ry, z, "snow", a * 9 + b, 14, 4)


@model("prop_rock_snow_rocks")
def rock_snow_rocks(m):
    # Rocks, with the washing on top.
    p = m.root
    luck = Random(71)
    for x, y, z, r, mat, count in ((-0.03, 0.06, 0.27, (0.33, 0.31, 0.36), "rock", 19), (0.2, -0.19, 0.16, (0.25, 0.25, 0.29), "rock_dark", 16), (-0.24, -0.17, 0.14, (0.24, 0.25, 0.25), "rock", 16), (0.24, 0.22, 0.12, (0.22, 0.22, 0.24), "rock", 14),
                                   (-0.25, 0.25, 0.1, (0.21, 0.2, 0.2), "rock_dark", 14), (0.0, -0.37, 0.05, (0.13, 0.1, 0.12), "rock", 11), (0.42, 0.0, 0.03, (0.07, 0.09, 0.08), "rock_dark", 10)):
        boulder(p, (x, y, z), r, luck, mat, count, 0.018)
    rim = drape(p, "snow", 0.06, 3, 0.05, steep=0.45, bare=-0.45, low=0.08, jump=0.1, lap=0.028, grain=4)
    icicles(p, rim, 14, luck, (0.05, 0.13), 0.2, 0.013)
    for x, y, rx, ry, z in ((0.05, -0.36, 0.34, 0.12, 0.07), (0.37, 0.1, 0.12, 0.28, 0.08), (-0.1, 0.37, 0.3, 0.12, 0.08), (-0.38, 0.0, 0.11, 0.3, 0.08)):
        heap(p, x, y, rx, ry, z, "snow", x * 9 + y, 14, 4)
    grow(p, 0.98)


@model("prop_rock_snow_tank")
def rock_snow_tank(m):
    # It would not start one morning, and that was that.
    p = m.root
    luck = Random(83)

    def tank(q):
        q.hull([(x, y, z) for y in (-0.19, 0.19) for x, z in ((-0.43, 0.13), (-0.45, 0.24), (0.28, 0.25), (0.42, 0.17), (0.34, 0.07), (-0.38, 0.07))], mat="olive", bevel=0.012)
        q.box((0.62, 0.56, 0.03), (-0.1, 0, 0.25), mat="rust_dark", bevel=0.007)
        for s in (-1, 1):
            line = [(-0.44, 0.15), (-0.4, 0.06), (-0.31, 0.0), (0.27, 0.0), (0.38, 0.07), (0.41, 0.15), (0.36, 0.215), (-0.37, 0.225)]
            q.slab(line, 0.125, (0, s * 0.225, 0), plane="xz", mat="iron", bevel=0.01)
            around = line + line[:1]
            for (x0, z0), (x1, z1) in zip(around, around[1:]):
                count = max(1, round(math.dist((x0, z0), (x1, z1)) / 0.058))
                for i in range(count):
                    t = (i + 0.5) / count
                    q.box((0.034, 0.138, 0.016), (x0 + (x1 - x0) * t, s * 0.225, z0 + (z1 - z0) * t), (0, -math.degrees(math.atan2(z1 - z0, x1 - x0)), 0), "steel_dark", 0)
            for i, x in enumerate((-0.27, -0.145, -0.02, 0.105, 0.23)):
                if s < 0 and i == 3:      # One has gone to be a table.
                    q.cyl(0.018, 0.03, (x, s * 0.29, 0.07), axis="y", mat="rust_dark", seg=6, bevel=0)
                    continue
                q.cyl(0.056, 0.022, (x, s * 0.292, 0.066), axis="y", mat="rust", seg=11, bevel=0.004)
                q.cyl(0.02, 0.016, (x, s * 0.306, 0.066), axis="y", mat="rust_dark", seg=6, bevel=0)
            q.cyl(0.05, 0.022, (0.33, s * 0.292, 0.142), axis="y", mat="rust_dark", seg=8, bevel=0.004)
            q.cyl(0.045, 0.022, (-0.37, s * 0.292, 0.145), axis="y", mat="rust_dark", seg=8, bevel=0.004)
            q.box((0.17, 0.13, 0.014), (0.31, s * 0.222, 0.235), (0, 18, 0), "rust" if s > 0 else "olive", 0.004)
            q.box((0.15, 0.075, 0.05), (-0.26, s * 0.235, 0.285), mat="rust_dark" if s > 0 else "wood", bevel=0.007)
        for i in range(5):
            q.box((0.018, 0.28, 0.012), (-0.42 + i * 0.032, 0, 0.268), mat="black", bevel=0)
        q.tube(0.024, 0.09, 0.006, (-0.45, 0.13, 0.2), (0, 0, 180), axis="x", mat="rust_dark", seg=8)
        q.cyl(0.028, 0.03, (0.36, -0.12, 0.23), axis=(1, 0, 0.3), mat="glass_dark", seg=8)
        q.box((0.02, 0.1, 0.035), (0.33, 0.07, 0.235), (0, 28, 0), "black", 0)

    def turret(q):
        q.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.23, 0.1, 0), (-0.21, 0.08, 0.13), (0.07, 0.09, 0.14), (0.19, 0.07, 0.09), (0.2, 0.08, 0.01), (0.04, 0.175, 0.01), (0.0, 0.15, 0.11), (-0.13, 0.16, 0.01))], mat="olive", bevel=0.012)
        q.box((0.06, 0.12, 0.085), (0.2, 0, 0.055), mat="rust_dark", bevel=0.01)
        q.rod((0.2, 0, 0.055), (0.42, 0, 0.0), 0.026, "olive", 0.022, 10)
        q.tube(0.032, 0.07, 0.009, (0.445, 0, -0.006), (0, 14, 0), axis="x", mat="rust_dark", seg=10)
        q.cyl(0.062, 0.035, (-0.07, 0.05, 0.15), mat="rust_dark", seg=12)
        q.cyl(0.046, 0.012, (-0.07, 0.05, 0.166), mat="black", seg=12, bevel=0)
        q.cyl(0.056, 0.014, (-0.154, 0.05, 0.218), (0, 68, 0), mat="olive", seg=12)
        q.box((0.03, 0.05, 0.03), (-0.13, 0.05, 0.162), mat="rust_dark", bevel=0.004)
        q.cyl(0.04, 0.025, (-0.05, -0.08, 0.145), mat="rust_dark", seg=10)
        q.rod((-0.17, -0.08, 0.12), (-0.215, -0.1, 0.36), 0.0055, "iron", seg=4)
    p._placed(tank, placed((-0.01, 0, -0.012), (3, 3.5, 0)) @ Matrix.Scale(1.02, 4))
    p._placed(turret, placed((-0.02, 0, 0.27), (4, 3, -14)) @ Matrix.Scale(1.02, 4))
    rim = drape(p, "snow", 0.05, 12, 0.045, steep=0.45, bare=-0.6, low=0.17, jump=0.09, lap=0.018, grain=4.5)
    icicles(p, rim, 18, luck, (0.04, 0.09), 0.2, 0.01)
    for x, y, rx, ry, z in ((-0.14, -0.35, 0.28, 0.11, 0.1), (-0.02, 0.34, 0.35, 0.12, 0.13), (0.38, 0.06, 0.1, 0.26, 0.09), (-0.4, 0.02, 0.1, 0.3, 0.12), (0.28, -0.37, 0.16, 0.1, 0.05)):
        heap(p, x, y, rx, ry, z, "snow", x * 9 + y, 14, 4)
    # The missing wheel.
    p.cyl(0.058, 0.024, (0.3, -0.38, 0.062), (24, -10, 0), mat="rust", seg=11, bevel=0.004)
    p.cyl(0.022, 0.03, (0.3, -0.38, 0.066), (24, -10, 0), mat="rust_dark", seg=6, bevel=0)


@model("prop_ice_shards")
def ice_shards(m):
    # Mind your feet.
    p = m.root
    luck = Random(2)
    for x, y, long, r, lean, a in ((0.0, 0.0, 0.17, 0.026, 6, 40), (0.045, 0.02, 0.13, 0.021, 24, 20), (-0.045, 0.015, 0.115, 0.02, 28, 165), (0.005, -0.05, 0.1, 0.019, 26, 275), (-0.02, 0.055, 0.085, 0.017, 30, 110), (0.06, -0.045, 0.06, 0.014, 34, 320), (-0.06, -0.04, 0.055, 0.014, 36, 215)):
        way = Vector((math.sin(math.radians(lean)) * math.cos(math.radians(a)), math.sin(math.radians(lean)) * math.sin(math.radians(a)), math.cos(math.radians(lean))))
        first = len(p.faces)
        p.lathe([(0, 0), (r * 0.8, 0), (r, long * 0.45), (0, long)], (x, y, -0.012), axis=way, mat="frost_dark" if lean in (24, 30) else "ice", seg=5)
        facet(p, first, 1.0)
    heap(p, 0, 0, 0.095, 0.095, 0.03, "snow", 4, 10, 3, -0.01)
