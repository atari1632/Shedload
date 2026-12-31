"""Components by themselves, the second half: cooling, engines, layers, plating, power, systems and treads.

Each is made facing -Y, lying or standing however it's easiest, and then `posed` turns it to face the camera, and makes
it the right size with its middle at 0."""
import math
import random

from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from kit import PALETTE, _open_to_light, _outline, _turned, both, model, ring_of

# The camera's right and its up.
RIGHT = Vector((1, 1, 0)).normalized()
UP = Vector((-0.354, 0.354, 0.866))
BOLT = [(0.08, 0.5), (-0.24, -0.06), (-0.03, -0.06), (-0.12, -0.5), (0.24, 0.1), (0.03, 0.1), (0.2, 0.5)]


# ---- Helpers ----

def put(p, make, at=(0, 0, 0), turn=(0, 0, 0)):
    """Calls make on a spare part, and adds what it made to p, moved and turned."""
    p._placed(make, Matrix.Translation(Vector(at)) @ _turned(turn))


def posed(x=0, y=0, z=0, most=2500):
    """Turns a whole model, then makes it 1 across and puts its middle at 0. `most` is how many triangles it may have."""
    def wrap(make):
        def run(m):
            put(m.root, make, turn=(x, y, z))
            spots = m.root.verts

            def reach(way):
                far = [v.dot(way) for v in spots]
                return max(far) - min(far)
            low, high = (Vector([pick(v[i] for v in spots) for i in range(3)]) for pick in (min, max))
            grow = min(1 / max(high - low), 1.2 / max(reach(RIGHT), reach(UP)))
            m.root.verts = [(v - (low + high) / 2) * grow for v in spots]
            _lighten(m.root, most)
        return run
    return wrap


def _lighten(part, most):
    """Cuts up faces that are dark at their corners but not in their middles. Shade is only worked out at corners, so a
    plate with a bolt on each corner would be dark all over."""
    tree = BVHTree.FromPolygons(part.verts, [f for f, mat in zip(part.faces, part.mats) if "clear" not in PALETTE[mat]])
    known = {}

    def light(at, normal):
        key = tuple(round(v, 3) for v in (*at, *normal))
        if key not in known:
            known[key] = _open_to_light(at, normal, tree, False)
        return known[key]

    def cut(spots, normals, deep):
        """The pieces a face ends up in, each as its corners and their normals."""
        n = len(spots)
        far = [(spots[i] - spots[(i + 1) % n]).length for i in range(n)]
        if deep == 0 or max(far) < (0.13 if n < 5 else 0.03):
            return [(spots, normals)]
        middle, up = sum(spots, Vector()) / n, sum(normals, Vector()).normalized()
        now = sum(light(a, b) for a, b in zip(spots, normals)) / n
        if light(middle, up) - now < 0.17 and (n != 4 or max(light((middle + a) / 2, up) for a in spots) - now < 0.25):
            return [(spots, normals)]

        def between(i, j):
            return (spots[i] + spots[j]) / 2, (normals[i] + normals[j]).normalized()
        corner = [(spots[i], normals[i]) for i in range(n)]
        if n > 4:
            inner = [(middle + (a - middle) * 0.78, b) for a, b in corner]
            return [tuple(zip(corner[i], corner[(i + 1) % n], inner[(i + 1) % n], inner[i])) for i in range(n)] + [tuple(zip(*inner))]
        half = [between(i, (i + 1) % n) for i in range(n)]
        if n == 3:
            some = [(corner[0], half[0], half[2]), (half[0], corner[1], half[1]), (half[2], half[1], corner[2]), (half[0], half[1], half[2])]
        elif far[0] + far[2] > 1.8 * (far[1] + far[3]):
            some = [(corner[0], half[0], half[2], corner[3]), (half[0], corner[1], corner[2], half[2])]
        elif far[1] + far[3] > 1.8 * (far[0] + far[2]):
            some = [(corner[0], corner[1], half[1], half[3]), (half[3], half[1], corner[2], corner[3])]
        else:
            heart = (middle, up)
            some = [(corner[0], half[0], heart, half[3]), (half[0], corner[1], half[1], heart), (heart, half[1], corner[2], half[2]), (half[3], heart, half[2], corner[3])]
        return [piece for one in some for piece in cut(*map(list, zip(*one)), deep - 1)]

    old = list(zip(part.faces, part.normals, part.mats, part.wear, part.tone))
    for deep in (3, 2, 1, 0):
        done = [(old_face, [(None, normals)] if deep == 0 or PALETTE[mat].get("glow", 0) > 1 or mat in ("dark", "black") else cut([part.verts[i] for i in old_face], list(normals), deep), mat, wear, tone)
                for old_face, normals, mat, wear, tone in old]
        if sum(len(turned) - 2 for one in done for _, turned in one[1]) <= most:
            break
    part.faces, part.normals, part.mats, part.wear, part.tone = [], [], [], [], []
    for face, pieces, mat, wear, tone in done:
        for spots, turned in pieces:
            if len(pieces) > 1:
                face = tuple(range(len(part.verts), len(part.verts) + len(spots)))
                part.verts.extend(spots)
            part.faces.append(face)
            part.normals.append(list(turned))
            part.mats.append(mat)
            part.wear.append(wear)
            part.tone.append(tone)


def loft(p, rows, mat, seg=16, square=1.0, at=(0, 0, 0), turn=(0, 0, 0)):
    """A bag or a cushion. `rows` is (half its width, half its depth, height) from the bottom up, and the lower `square`
    is, the squarer it is from above."""
    points, faces = [], []
    for wide, deep, z in rows:
        for i in range(seg):
            a = math.tau * (i + 0.5) / seg
            c, d = math.cos(a), math.sin(a)
            points.append((math.copysign(abs(c) ** square, c) * wide, math.copysign(abs(d) ** square, d) * deep, z))
    for j in range(len(rows) - 1):
        for i in range(seg):
            k = (i + 1) % seg
            faces.append((j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i))
    faces += [tuple(reversed(range(seg))), tuple(range(len(points) - seg, len(points)))]
    p._solid(points, faces, at, turn, mat, 0)


def spike(p, at, way, r, h, mat="steel", seg=7):
    """A cone, from its base at `at`."""
    p.lathe([(0, 0), (r, 0), (r * 0.12, h * 0.97), (0, h)], at, axis=way, mat=mat, seg=seg)


def bolts(p, spots, r=0.03, h=0.03, axis="-y", mat="steel"):
    for at in spots:
        p.bolt(r, h, at, axis, mat)


def corners(x, z, y=0.0):
    return [(sx * x, y, sz * z) for sx in (-1, 1) for sz in (-1, 1)]


def blades(p, r, count, at, mat="steel", pitch=32, wide=0.42, thick=0.03, start=0):
    """Fan blades that face -Y."""
    for i in range(count):
        put(p, lambda q: q.box((r * wide * 0.7, thick, r * 0.8), (0, 0, r * 0.56), (0, 0, pitch), mat, taper=(1.6, 1)), at, (0, start + 360 * i / count, 0))


def holed(p, half, r, thick, at=(0, 0, 0), mat="steel", bevel=0.014):
    """A square plate that faces -Y, with a round hole in it."""
    arc = [(math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r) for a in range(90, -1, -15)]
    for i in range(4):
        put(p, lambda q: q.slab([(half, 0), (half, half), (0, half)] + arc, thick, plane="xz", mat=mat, bevel=bevel), at, (0, 90 * i, 0))


def pulleys(p, wheels, y, belt="rubber", mat="steel", face="steel_dark"):
    """Belt wheels on the front of an engine, and the belt round them. `wheels` is a list of (x, z, radius)."""
    line = _outline([(x + math.cos(math.tau * i / 14) * r, z + math.sin(math.tau * i / 14) * r) for x, z, r in wheels for i in range(14)])
    p.slab(line, 0.05, (0, y, 0), plane="xz", mat=belt, bevel=0.008)
    for x, z, r in wheels:
        p.cyl(r * 0.86, 0.05, (x, y - 0.02, z), axis="y", mat=mat, seg=16)
        p.cyl(r * 0.55, 0.03, (x, y - 0.045, z), axis="y", mat=face, seg=12, bevel=0)
        p.bolt(r * 0.25, 0.05, (x, y - 0.055, z), "-y", mat)


# ---- Cooling ----

def core(p, wide, high, deep, count, fin, x=0.0, fat=0.46):
    """Upright fins in front of the dark."""
    p.box((wide, deep * 0.6, high), (x, 0, 0), mat="dark", bevel=0)
    for i in range(count):
        p.box((wide / count * fat, deep, high), (x - wide / 2 + wide * (i + 0.5) / count, 0, 0), mat=fin, bevel=0.005)


@model("piece_radiator", ground=False)
@posed(-6, 0, 20)
def radiator(p):
    core(p, 0.84, 0.56, 0.1, 11, "chrome", fat=0.62)
    p.box((0.98, 0.17, 0.13), (0, 0, 0.32), mat="iron", bevel=0.03)
    p.box((0.98, 0.15, 0.1), (0, 0, -0.32), mat="iron", bevel=0.025)
    both(lambda s: p.box((0.07, 0.13, 0.6), (s * 0.45, 0, 0), mat="rust", bevel=0.014))
    p.cyl(0.055, 0.06, (0.26, 0, 0.41), mat="brass")
    p.cyl(0.075, 0.03, (0.26, 0, 0.45), mat="brass", seg=8)
    p.pipe([(-0.4, 0, 0.33), (-0.52, -0.02, 0.33), (-0.58, -0.1, 0.33)], 0.045, "rubber")
    p.ring(0.047, 0.014, (-0.5, -0.02, 0.33), axis="x", mat="chrome", seg=12, sides=5)
    p.box((0.24, 0.02, 0.05), (-0.12, -0.09, 0.32), mat="brass")


@model("piece_big_radiator", ground=False)
@posed(-4, 0, 12)
def big_radiator(p):
    # Twice as thick, in two halves, with a lid like a lorry's.
    for x in (-0.24, 0.24):
        core(p, 0.4, 0.56, 0.3, 6, "steel_dark", x)
    p.box((1.06, 0.42, 0.16), (0, 0, 0.34), mat="steel", bevel=0.04)
    p.box((1.06, 0.4, 0.13), (0, 0, -0.33), mat="iron", bevel=0.03)
    for x in (-0.49, 0, 0.49):
        p.box((0.085, 0.37, 0.56), (x, 0, 0), mat="steel" if x else "rust", bevel=0.018)
    for x in (-0.3, 0.3):
        p.cyl(0.06, 0.08, (x, 0, 0.44), mat="brass")
        p.cyl(0.085, 0.035, (x, 0, 0.49), mat="brass", seg=8)
    p.rivet_line((-0.44, -0.21, 0.35), (0.44, -0.21, 0.35), 7, 0.018, "-y", "chrome")
    p.tube(0.075, 0.14, 0.02, (0.58, 0, -0.33), axis="x", mat="rust")


@model("piece_exhaust_stack", ground=False)
@posed(0, 0, 32)
def exhaust_stack(p):
    def stack(s):
        x = s * 0.18
        p.pipe([(x, 0, -0.5), (x, 0, -0.2), (x, 0, 0.12), (x + s * 0.03, -0.02, 0.3), (x + s * 0.12, -0.05, 0.42)], 0.105, "rust", seg=14, smooth=3)
        p.tube(0.118, 0.13, 0.025, (x + s * 0.15, -0.06, 0.46), axis=(s * 0.62, -0.22, 0.75), mat="steel", seg=16)
        p.cyl(0.128, 0.25, (x, 0, -0.1), mat="steel", seg=14)
        for z in (-0.17, -0.1, -0.03):       # The slots in its heat shield.
            p.box((0.12, 0.04, 0.045), (x, -0.118, z), mat="black", bevel=0.01)
        p.cyl(0.14, 0.07, (x, 0, -0.46), mat="iron", seg=16)
    both(stack)
    p.box((0.74, 0.09, 0.09), (0, 0, -0.33), mat="chrome", bevel=0.014)
    for x in (-0.18, 0.18):
        p.cyl(0.135, 0.1, (x, 0, -0.33), mat="chrome", seg=16)
    bolts(p, [(x, -0.06, -0.33) for x in (-0.34, 0, 0.34)], 0.032, 0.05, mat="iron")


@model("piece_fan", ground=False)
@posed(-14, 0, 24)
def fan(p):
    p.box((0.96, 0.05, 0.96), (0, 0.13, 0), mat="black", bevel=0.01)
    holed(p, 0.5, 0.41, 0.07, (0, -0.1, 0), "rust")
    for x, _, z in corners(0.43, 0.43):
        p.box((0.13, 0.24, 0.13), (x, 0.02, z), mat="rust_dark")
    p.lathe([(0.41, -0.13), (0.45, -0.14), (0.45, -0.1), (0.4, 0.12), (0.385, 0.12), (0.41, -0.13)], axis="y", mat="steel", seg=28)
    blades(p, 0.38, 6, (0, -0.02, 0), "steel", 30, 0.62)
    p.lathe([(0.105, 0), (0.105, 0.1), (0.07, 0.14), (0, 0.15)], (0, 0, 0), axis="-y", mat="paint", seg=16)
    bolts(p, corners(0.42, 0.42, -0.145), 0.035, 0.03)


@model("piece_fins", ground=False)
@posed(0, 0, 0)
def fins(p):
    # Thin bright plates on two pipes.
    p.box((0.7, 0.5, 0.5), mat="dark", bevel=0)
    for i in range(9):
        p.box((0.035, 0.78, 0.76), (-0.38 + i * 0.095, 0, 0), mat="chrome", bevel=0.01)
    for y, z in ((-0.18, 0.17), (0.18, -0.17), (-0.18, -0.17), (0.18, 0.17)):
        p.cyl(0.075, 0.92, (0, y, z), axis="x", mat="copper", seg=12)
    p.pipe([(0.45, -0.18, 0.17), (0.53, -0.18, 0.14), (0.55, -0.18, 0), (0.53, -0.18, -0.14), (0.45, -0.18, -0.17)], 0.062, "copper", smooth=2)
    p.pipe([(0.45, 0.18, 0.17), (0.53, 0.18, 0.14), (0.55, 0.18, 0), (0.53, 0.18, -0.14), (0.45, 0.18, -0.17)], 0.062, "copper", smooth=2)


@model("piece_heat_sink", ground=False)
@posed(0, 0, 0)
def heat_sink(p):
    p.box((0.9, 0.9, 0.13), (0, 0, -0.3), mat="copper", bevel=0.025)
    p.box((0.8, 0.8, 0.08), (0, 0, -0.21), mat="black", bevel=0)
    for i in range(5):
        for j in range(5):
            p.box((0.1, 0.1, 0.56), (-0.35 + i * 0.175, -0.35 + j * 0.175, 0.07), mat="gunmetal", bevel=0.012)
    bolts(p, [(x, y, -0.225) for x in (-0.4, 0.4) for y in (-0.4, 0.4)], 0.035, axis="z", mat="brass")


@model("piece_nitrogen_bottle", ground=False)
@posed(0, 14, 20)
def nitrogen_bottle(p):
    p.lathe([(0, -0.5), (0.15, -0.5), (0.19, -0.46), (0.19, 0.12), (0.175, 0.2), (0.12, 0.28), (0.06, 0.31), (0, 0.31)], mat="blue", seg=24)
    p.lathe([(0.196, -0.02), (0.196, 0.1), (0.182, 0.19), (0.17, 0.2)], mat="white", seg=24)
    p.cyl(0.197, 0.05, (0, 0, -0.44), mat="steel", seg=24)
    # A snowflake.
    for a in (0, 60, 120):
        p.box((0.24, 0.02, 0.035), (0, -0.192, -0.2), (0, a, 0), "white", 0.005)
    p.cyl(0.07, 0.07, (0, 0, 0.33), mat="steel_dark", seg=12)
    p.cyl(0.045, 0.12, (0, 0, 0.4), mat="brass", seg=12)
    p.rod((0, 0, 0.4), (0.15, 0, 0.4), 0.035, "brass", seg=8)
    p.bolt(0.05, 0.05, (0.16, 0, 0.4), "x", "brass")
    p.gear(0.1, 0.04, 6, (0, 0, 0.48), mat="black")


@model("piece_water_loop", ground=False)
@posed(-8, 0, 30)
def water_loop(p):
    p.pipe([(-0.3, 0, -0.42), (-0.3, 0, 0.08), (-0.24, 0, 0.28), (-0.08, 0, 0.38), (0.08, 0, 0.38), (0.24, 0, 0.28), (0.3, 0, 0.08), (0.3, 0, -0.42)], 0.1, "blue", seg=14, smooth=3)
    p.rod((-0.3, 0, -0.25), (0.3, 0, -0.25), 0.075, "blue", seg=12)
    for x in (-0.3, 0.3):
        p.cyl(0.13, 0.09, (x, 0, -0.04 if x < 0 else -0.06), mat="copper", seg=14)
        p.cyl(0.15, 0.08, (x, 0, -0.45), mat="copper", seg=14)
        p.cyl(0.115, 0.12, (x * 0.62, 0, -0.25), axis="x", mat="copper", seg=14)
    p.cyl(0.13, 0.1, (0, 0, 0.385), axis="x", mat="copper", seg=14)
    p.cyl(0.03, 0.14, (0, -0.1, -0.25), axis="y", mat="brass", seg=8)
    p.gear(0.12, 0.04, 6, (0, -0.17, -0.25), axis="y", mat="red")


# ---- Engines ----

def vee(p, long, block, cover, head="steel_dark", ports=4, pipe="steel", hot=None, trim=None):
    """Two banks of cylinders in a V, with its front at -Y and its exhausts down both sides."""
    p.box((0.34, long * 0.96, 0.3), (0, 0, -0.18), mat=block, taper=(1.25, 1), bevel=0.02)
    p.box((0.3, long * 0.84, 0.13), (0, 0.01, -0.38), mat="dark", taper=(1.15, 1), bevel=0.02)

    def side(s):
        def bank(q):
            q.box((0.25, long, 0.3), (0, 0, 0.1), mat=block, bevel=0.016)
            q.box((0.29, long * 1.02, 0.05), (0, 0, 0.26), mat=head)
            q.box((0.24, long * 0.96, 0.13), (0, 0, 0.34), mat=cover, taper=(0.72, 0.94), bevel=0.028)
            for i in range(3):
                q.box((0.02, long * 0.8, 0.02), ((i - 1) * 0.055, 0, 0.41), mat=trim or cover, bevel=0)
        put(p, bank, (s * 0.1, 0, -0.06), (0, s * 38, 0))
        for i in range(ports):
            y = long * (-0.38 + 0.76 * i / (ports - 1))
            p.pipe([(s * 0.3, y, 0.0), (s * 0.42, y, -0.03), (s * 0.43, y + 0.02, -0.18), (s * 0.36, y + 0.05, -0.27)], 0.036, hot or pipe, 6, 2)
        p.limb((s * 0.35, -long * 0.38, -0.3), (s * 0.35, long * 0.52, -0.3), 0.052, pipe, seg=10)
    both(side)


@model("piece_petrol_v8", ground=False)
@posed(0, 0, 6, most=3500)
def petrol_v8(p):
    vee(p, 0.78, "steel", "chrome", "gunmetal", 4, "chrome", trim="orange")
    pulleys(p, [(0, -0.26, 0.13), (0.14, 0.0, 0.085), (-0.14, 0.0, 0.085)], -0.42)
    # The air filter, on top of everything.
    p.cyl(0.1, 0.16, (0, 0, 0.18), mat="steel_dark")
    p.cyl(0.24, 0.05, (0, 0, 0.27), mat="chrome", bevel=0.015, seg=24)
    p.cyl(0.215, 0.09, (0, 0, 0.32), mat="red", bevel=0, seg=24)
    p.lathe([(0, 0), (0.24, 0), (0.24, 0.03), (0.2, 0.05), (0, 0.06)], (0, 0, 0.36), mat="chrome", seg=24)
    p.bolt(0.04, 0.05, (0, 0, 0.435), "z", "red")


@model("piece_racing_v12", ground=False)
@posed(0, 0, 6, most=3500)
def racing_v12(p):
    # Red covers, a trumpet for each cylinder, and exhausts that glow.
    vee(p, 0.98, "steel_dark", "red", "chrome", 5, "steel", hot="glow_orange", trim="red")
    pulleys(p, [(0, -0.24, 0.14), (0.13, 0.02, 0.075), (-0.13, 0.02, 0.075)], -0.52, mat="red", face="chrome")
    p.box((0.26, 0.86, 0.1), (0, 0, 0.12), mat="gunmetal")
    for i in range(5):
        both(lambda s: p.tube(0.034, 0.2, 0.014, (s * 0.062, -0.36 + i * 0.18, 0.25), mat="chrome", r2=0.066, seg=9, bevel=0))


@model("piece_hybrid", ground=False)
@posed(0, 0, 6, most=3500)
def hybrid(p):
    # An engine below and a battery's worth of green boxes on top, joined by an orange cable.
    p.box((0.7, 0.84, 0.36), (0, 0, -0.2), mat="steel_dark", taper=(1.06, 1), bevel=0.025)
    both(lambda s: put(p, lambda q: (q.box((0.35, 0.94, 0.24), mat="green", bevel=0.035), q.box((0.2, 0.7, 0.03), (0, 0, 0.125), mat="leaf_light", bevel=0.01)), (s * 0.205, 0, 0.11), (0, s * 16, 0)))
    p.pipe([(0, -0.5, -0.08), (0, -0.48, 0.12), (0, -0.3, 0.2), (0, 0, 0.21), (0, 0.4, 0.2)], 0.045, "orange", smooth=3)
    pulleys(p, [(-0.18, -0.24, 0.13), (0.03, -0.08, 0.07)], -0.45)
    # The electric half, on the front.
    p.cyl(0.12, 0.14, (0.22, -0.46, -0.24), axis="y", mat="copper")
    p.cyl(0.075, 0.05, (0.22, -0.54, -0.24), axis="y", mat="steel")
    put(p, lambda q: q.slab([(x * 0.4, z * 0.42) for x, z in BOLT], 0.03, plane="xz", mat="yellow"), (0.385, 0.18, -0.2), (0, 0, 90))
    for y in (-0.28, -0.12):
        p.pipe([(0.33, y, -0.08), (0.44, y, -0.12), (0.45, y, -0.28), (0.38, y, -0.38)], 0.042, "steel", smooth=2)
    p.box((0.56, 0.7, 0.08), (0, 0, -0.41), mat="dark")


def inline(p, long, cover="steel", block="iron", fan_r=0.24, cylinders=4):
    """A tall straight engine: a block, a head, one long cover, and a fan on the front."""
    p.box((0.38, long, 0.4), (0, 0, -0.08), mat=block, bevel=0.02)
    p.box((0.3, long * 0.9, 0.14), (0, 0, -0.33), mat="dark", bevel=0.02)
    p.box((0.44, long * 1.02, 0.1), (0, 0, 0.16), mat="steel_dark")
    p.box((0.3, long * 0.94, 0.16), (0, 0, 0.27), mat=cover, taper=(0.7, 0.95), bevel=0.035)
    for i in range(cylinders):
        y = long * (-0.38 + 0.76 * i / max(cylinders - 1, 1))
        p.cyl(0.03, 0.08, (0.185, y, 0.23), mat="brass", seg=8)
        p.box((0.05, long / cylinders * 0.55, 0.26), (0.195, y, -0.06), mat="steel_dark", bevel=0.012)
    if fan_r:
        blades(p, fan_r, 5, (0, -long / 2 - 0.09, 0.0), "steel", 34, 0.6)
        p.cyl(fan_r * 0.32, 0.12, (0, -long / 2 - 0.08, 0.0), axis="y", mat="steel_dark", seg=12)


@model("piece_diesel", ground=False)
@posed(0, 0, 4, most=3500)
def diesel(p):
    inline(p, 0.92, "steel", "iron", 0.27, 5)
    # Its exhaust, along the far side and up, and the dynamo on this one.
    p.limb((-0.27, -0.36, 0.13), (-0.27, 0.36, 0.13), 0.07, "rust")
    p.tube(0.065, 0.3, 0.018, (-0.27, 0.3, 0.33), mat="rust")
    p.cyl(0.12, 0.28, (0.31, -0.2, -0.13), axis="y", mat="copper", seg=16)
    for y in (-0.35, -0.05):
        p.cyl(0.13, 0.05, (0.31, y, -0.13), axis="y", mat="steel", seg=16)
    p.cyl(0.06, 0.05, (0.31, -0.4, -0.13), axis="y", mat="steel_dark", seg=10)
    p.cyl(0.075, 0.2, (0.28, 0.27, -0.16), mat="paint", seg=14)


@model("piece_twin_diesel", ground=False)
@posed(0, 0, 0, most=3500)
def twin_diesel(p):
    # The same thing twice, back to back, and one of them has slipped.
    put(p, lambda q: inline(q, 0.56, "steel", "iron", 0.25, 3), (0, -0.36, -0.02))
    put(p, lambda q: inline(q, 0.56, "rust", "gunmetal", 0, 3), (0.03, 0.36, 0.05), (0, 5, 0))
    p.cyl(0.15, 0.2, (0, 0, -0.08), axis="y", mat="copper", seg=16)
    p.gear(0.21, 0.07, 12, (0, 0, -0.08), axis="y", mat="steel")
    for y in (-0.36, 0.42):
        p.tube(0.055, 0.34, 0.016, (-0.27, y, 0.3), mat="steel_dark", seg=12)
        p.limb((-0.26, y - 0.18, 0.14), (-0.26, y + 0.18, 0.14), 0.06, "rust")
        p.cyl(0.075, 0.14, (0.29, y, -0.12), axis="y", mat="copper", seg=12)


@model("piece_electric", ground=False)
@posed(0, 0, 4, most=3500)
def electric(p):
    p.cyl(0.28, 0.66, (0, 0.02, 0), axis="y", mat="blue", seg=24)
    for i in range(14):         # Cooling fins round it, but not under the bolt.
        a = 360 * i / 14
        if not 60 < a < 125:
            put(p, lambda q: q.box((0.035, 0.52, 0.08), (0, 0.02, 0.295), mat="blue", bevel=0.008), turn=(0, a, 0))
    for y in (-0.33, 0.36):
        p.cyl(0.325, 0.1, (0, y, 0), axis="y", mat="blue", seg=24, bevel=0.02)
    p.tube(0.25, 0.1, 0.05, (0, -0.4, 0), axis="-y", mat="steel", seg=24)
    blades(p, 0.2, 5, (0, -0.4, 0), "steel_dark", 30, 0.6)
    p.cyl(0.05, 0.22, (0, -0.44, 0), axis="y", mat="chrome", seg=12)
    p.box((0.34, 0.36, 0.16), (0, 0.04, 0.35), mat="blue", bevel=0.025)
    p.box((0.28, 0.3, 0.04), (0, 0.04, 0.44), mat="yellow")
    p.box((0.05, 0.42, 0.42), (0.27, 0.02, 0.0), mat="blue", bevel=0.014)
    put(p, lambda q: q.slab([(x * 0.62, z * 0.38) for x, z in BOLT], 0.04, plane="xz", mat="yellow"), (0.31, 0.02, 0.0), (0, 0, 90))
    for y in (-0.2, 0.24):
        p.box((0.6, 0.12, 0.1), (0, y, -0.3), mat="steel_dark")


@model("piece_lawnmower", ground=False)
@posed(0, 0, 10, most=3500)
def lawnmower(p):
    p.hull([(x, y, z) for x, y in ((-0.3, -0.12), (-0.2, -0.3), (0.2, -0.3), (0.3, -0.12), (0.3, 0.26), (-0.3, 0.26)) for z in (-0.24, -0.12)], mat="red", bevel=0.03)
    p.cyl(0.21, 0.1, (0, 0, -0.09), mat="red")
    p.box((0.32, 0.3, 0.05), (0, -0.02, -0.03), mat="steel_dark")
    for z in (0, 0.05, 0.1):
        p.cyl(0.165, 0.028, (0, -0.02, z + 0.02), mat="steel", seg=18)
    p.cyl(0.13, 0.14, (0, -0.02, 0.06), mat="dark", seg=14, bevel=0)
    p.lathe([(0, 0), (0.18, 0), (0.18, 0.05), (0.12, 0.11), (0, 0.12)], (0, -0.02, 0.14), mat="white", seg=18)
    p.cyl(0.05, 0.04, (0, -0.02, 0.27), mat="black", seg=10)
    p.box((0.14, 0.12, 0.12), (0.2, -0.02, 0.05), mat="steel_dark")
    for x in (-0.34, 0.34):
        for y in (-0.22, 0.24):
            p.cyl(0.12, 0.09, (x, y, -0.23), axis="x", mat="rubber", seg=16, bevel=0.016)
            p.cyl(0.06, 0.11, (x, y, -0.23), axis="x", mat="white", seg=10)
    p.pipe([(-0.22, 0.24, -0.12), (-0.22, 0.44, 0.2), (-0.22, 0.55, 0.42), (-0.16, 0.58, 0.48), (0.16, 0.58, 0.48), (0.22, 0.55, 0.42), (0.22, 0.44, 0.2), (0.22, 0.24, -0.12)], 0.028, "steel", smooth=2)
    p.rod((-0.12, 0.58, 0.48), (0.12, 0.58, 0.48), 0.045, "black")
    p.rod((-0.22, 0.42, 0.17), (0.22, 0.42, 0.17), 0.024, "steel")


@model("piece_steam_boiler", ground=False)
@posed(0, 0, 8, most=3500)
def steam_boiler(p):
    p.cyl(0.25, 0.78, (0, 0.04, 0), axis="y", mat="iron", seg=24)
    for y in (-0.33, -0.05, 0.22, 0.42):
        p.cyl(0.268, 0.05, (0, y, 0), axis="y", mat="steel", seg=24, bevel=0.008)
    p.cyl(0.21, 0.05, (0, -0.37, 0), axis="y", mat="steel_dark", seg=20)
    # The fire door.
    p.slab([(-0.12, -0.15), (0.12, -0.15), (0.12, 0.0), (0.07, 0.07), (-0.07, 0.07), (-0.12, 0.0)], 0.05, (0, -0.39, 0), plane="xz", mat="rust", bevel=0.01)
    p.slab([(-0.085, -0.12), (0.085, -0.12), (0.085, -0.01), (0.05, 0.035), (-0.05, 0.035), (-0.085, -0.01)], 0.03, (0, -0.415, 0), plane="xz", mat="glow_orange", bevel=0)
    for z in (-0.085, -0.03):
        p.box((0.18, 0.03, 0.022), (0, -0.43, z), mat="black", bevel=0)
    # A chimney, a brass dome, and the steam pipe.
    p.cyl(0.085, 0.4, (0, -0.22, 0.38), mat="steel_dark", seg=16)
    p.tube(0.1, 0.13, 0.025, (0, -0.22, 0.6), mat="rust", r2=0.14, seg=16)
    p.cyl(0.1, 0.12, (0, 0.06, 0.28), mat="brass", seg=16)
    p.dome(0.1, (0, 0.06, 0.34), mat="brass")
    p.pipe([(0, 0.32, 0.2), (0, 0.33, 0.4), (0.02, 0.36, 0.5), (0.14, 0.38, 0.53)], 0.05, "copper", smooth=3)
    p.cyl(0.075, 0.04, (0.27, 0.08, 0.13), axis=(0.9, 0, 0.4), mat="brass", seg=14)
    p.cyl(0.055, 0.02, (0.292, 0.08, 0.14), axis=(0.9, 0, 0.4), mat="white", seg=14, bevel=0)
    for y in (-0.24, 0.32):
        p.box((0.44, 0.1, 0.12), (0, y, -0.27), mat="steel_dark", taper=(0.8, 1))


@model("piece_tractor", ground=False)
@posed(0, 0, 6, most=3500)
def tractor(p):
    # A rusty green bonnet with a grille at the front, and the engine showing through its side.
    p.box((0.52, 0.92, 0.3), (0, 0, -0.2), mat="iron", bevel=0.02)
    p.hull([(x, y, z) for x in (-0.29, 0.29) for y, z in ((-0.47, 0.1), (-0.47, 0.22), (0.47, 0.1), (0.47, 0.27))] + [(x, y, 0.36) for x in (-0.19, 0.19) for y in (-0.4, 0.47)], mat="green", bevel=0.03)
    p.box((0.58, 0.14, 0.72), (0, -0.42, -0.06), mat="green", bevel=0.03)
    p.box((0.58, 0.12, 0.6), (0, 0.42, -0.08), mat="green", bevel=0.025)
    p.box((0.36, 0.02, 0.44), (0, -0.49, -0.05), mat="black", bevel=0)
    for i in range(5):
        p.box((0.34, 0.04, 0.035), (0, -0.5, -0.21 + i * 0.08), mat="rust")
    both(lambda s: (p.cyl(0.085, 0.09, (s * 0.2, -0.5, 0.25), axis="y", mat="steel_dark"), p.cyl(0.065, 0.02, (s * 0.2, -0.55, 0.25), axis="y", mat="glow_amber", seg=14, bevel=0)))
    for y in (-0.2, 0.0, 0.2):
        p.cyl(0.065, 0.3, (0.24, y, -0.03), mat="rust", seg=10)
        p.pipe([(0.28, y, 0.02), (0.36, y, 0), (0.36, y + 0.02, -0.12)], 0.03, "copper", 7, 2)
    p.limb((0.35, -0.24, -0.15), (0.35, 0.28, -0.15), 0.045, "copper", seg=10)
    p.cyl(0.05, 0.3, (0.08, -0.1, 0.45), mat="rust", seg=12)
    p.tube(0.062, 0.1, 0.016, (0.08, -0.1, 0.6), mat="steel_dark", seg=12)
    p.box((0.3, 0.02, 0.05), (0, -0.495, 0.17), mat="yellow")
    # Where it's rusted through.
    p.box((0.6, 0.16, 0.1), (0, -0.42, -0.4), mat="rust")
    p.box((0.6, 0.14, 0.12), (0, 0.42, -0.36), mat="rust")
    p.box((0.03, 0.15, 0.13), (0.285, -0.42, 0.06), (0, 0, 0), mat="rust", bevel=0.01)


@model("piece_turbine", ground=False)
@posed(-8, 0, 8, most=3500)
def turbine(p):
    # A jet: a bright lip, a fan with a cone in it, and a hot end.
    p.lathe([(0.22, -0.5), (0.26, -0.52), (0.29, -0.48), (0.31, -0.36), (0.31, -0.12)], axis="y", mat="chrome", seg=28)
    p.lathe([(0.22, -0.5), (0.24, -0.3), (0, -0.3)][::-1], axis="y", mat="black", seg=28)
    p.lathe([(0.31, -0.12), (0.3, 0.06), (0.25, 0.26), (0.24, 0.28)], axis="y", mat="steel", seg=28)
    for y, r in ((-0.12, 0.315), (0.08, 0.3), (0.27, 0.245)):
        p.ring(r, 0.022, (0, y, 0), axis="y", mat="steel_dark", seg=28, sides=6)
    p.lathe([(0.23, 0.26), (0.22, 0.36), (0.17, 0.5), (0.13, 0.5), (0.14, 0.4), (0, 0.4)], axis="y", mat="copper", seg=24)
    blades(p, 0.235, 9, (0, -0.4, 0), "steel", 38, 0.42, 0.018)
    p.lathe([(0.075, 0), (0.06, 0.06), (0.03, 0.11), (0, 0.13)], (0, -0.4, 0), axis="-y", mat="paint", seg=14)
    p.pipe([(0.27, -0.25, 0.14), (0.31, -0.14, 0.17), (0.3, 0.06, 0.15), (0.22, 0.3, 0.1)], 0.03, "copper", 7, 2)
    p.box((0.16, 0.24, 0.1), (0, -0.05, 0.32), mat="gunmetal")
    p.box((0.1, 0.2, 0.12), (0.3, 0.0, -0.1), (0, 20, 0), mat="gunmetal")


# ---- Layers ----

def tin(p, r, high, mat="steel"):
    """An open tin with a ridge round its base."""
    z = high / 2
    p.lathe([(0, -z), (r, -z), (r, z), (r * 0.86, z), (r * 0.86, z - 0.08)], mat=mat, seg=24)
    p.ring(r, 0.026, (0, 0, -z + 0.02), mat=mat, seg=24, sides=5)


def drips(p, r, top, runs, mat, thick=0.045):
    """Paint running down the outside of a tin. `runs` is a list of (angle, how far down)."""
    for a, far in runs:
        x, y = math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r
        p.limb((x, y, top), (x, y, top - far), thick * 0.8, mat, r2=thick, seg=7)


@model("piece_ablative_paint", ground=False)
@posed(0, 0, 0)
def ablative_paint(p):
    tin(p, 0.34, 0.72, "steel")
    p.lathe([(0.347, -0.29), (0.347, -0.19)], mat="orange", seg=24)
    p.cyl(0.3, 0.04, (0, 0, 0.34), mat="white", seg=24, bevel=0)
    p.ring(0.33, 0.04, (0, 0, 0.355), mat="white", seg=24, sides=6)
    drips(p, 0.335, 0.34, [(-105, 0.2), (-84, 0.44), (-62, 0.26), (-38, 0.5), (-14, 0.24), (8, 0.36)], "white", 0.055)
    # The brush, left standing in it.
    p.beam((0.06, 0.05, 0.3), (0.13, 0.09, 0.5), (0.19, 0.07), "white")
    p.beam((0.12, 0.085, 0.46), (0.155, 0.105, 0.57), (0.21, 0.085), "brass")
    p.limb((0.16, 0.11, 0.55), (0.27, 0.17, 0.86), 0.045, "wood", r2=0.055)
    p.pipe([(-0.35, -0.02, 0.26), (-0.42, -0.1, 0.05), (-0.34, -0.26, -0.1), (-0.2, -0.34, -0.14)], 0.018, "steel_dark", 6)


@model("piece_acid_proof_enamel", ground=False)
@posed(0, 0, 0)
def acid_proof_enamel(p):
    tin(p, 0.33, 0.8, "steel")
    p.cyl(0.29, 0.04, (0, 0, 0.385), mat="green", seg=24, bevel=0)
    p.ring(0.32, 0.05, (0, 0, 0.4), mat="green", seg=24, sides=6)
    p.box((0.24, 0.03, 0.24), (0.165, -0.3, -0.02), (0, 0, 29), "yellow", 0.01)
    p.box((0.04, 0.03, 0.12), (0.172, -0.315, 0.005), (0, 0, 29), "black", 0)
    p.box((0.04, 0.03, 0.035), (0.172, -0.315, -0.09), (0, 0, 29), "black", 0)
    drips(p, 0.33, 0.38, [(-112, 0.3), (-84, 0.68), (-22, 0.36), (0, 0.72), (24, 0.28)], "green", 0.066)
    for x, y, r in ((0.12, -0.33, 0.17), (0.34, -0.06, 0.16), (-0.24, -0.27, 0.13), (0.27, -0.24, 0.15)):
        p.ball(r, (x, y, -0.4), mat="green", squash=(1.2, 1.2, 0.24), seg=11)
    # A bubble or two.
    for x, y, r in ((-0.08, -0.05, 0.07), (0.1, 0.05, 0.05), (0.06, -0.15, 0.035)):
        p.ball(r, (x, y, 0.38), mat="leaf_light", seg=10)


@model("piece_chain_curtain", ground=False)
@posed(-4, 0, 30)
def chain_curtain(p):
    p.box((1.02, 0.1, 0.1), (0, 0, 0.42), mat="rust")
    for x in (-0.46, 0.46):
        p.box((0.09, 0.15, 0.17), (x, 0, 0.43), mat="steel_dark")
    luck = random.Random(4)
    for i in range(7):
        x, sway = -0.42 + i * 0.14, luck.uniform(-0.03, 0.03)
        for j in range(luck.choice((5, 6, 6))):
            z, x2 = 0.32 - j * 0.135, x + sway * j * 0.5
            wide, tall, way = 0.045, 0.085, Vector((1, 0, 0)) if j % 2 else Vector((0.25, 1, 0)).normalized()
            shape = [(wide, -tall * 0.5), (wide, tall * 0.5), (0, tall), (-wide, tall * 0.5), (-wide, -tall * 0.5), (0, -tall)]
            p.pipe([Vector((x2, 0, z)) + way * a + Vector((0, 0, b)) for a, b in shape], 0.024, "steel" if (i + j) % 5 else "rust", 4, 1, True)


@model("piece_fibre_mat", ground=False)
@posed(0, 0, 0)
def fibre_mat(p):
    # A woven blanket, folded in four.
    for i in range(4):
        z = -0.19 + i * 0.125
        p.box((0.86 - i * 0.015, 0.84, 0.115), (0.0, 0, z), (0, 0, (-2, 1.5, -1, 1)[i]), "canvas" if i % 2 else "rope", 0.045)
    for z in (-0.13, 0.12):
        p.cyl(0.12, 0.82, (0.41, 0, z), axis="y", mat="rope" if z < 0 else "canvas", seg=14, bevel=0.02)
    for i in range(6):          # The weave.
        for j in range(6):
            p.box((0.125, 0.085, 0.03) if (i + j) % 2 else (0.085, 0.125, 0.03), (-0.34 + i * 0.128, -0.33 + j * 0.132, 0.236), (0, 0, 1), "rope" if (i + j) % 2 else "canvas", 0)


def roll(p, mat, thick, gap, turns, inner, wide, tail, back="dark", ribs=0, straps=(), fluff=0.0, bevel=0.012):
    """Something in a roll: its end faces -Y, and its loose end lies on the ground to the right. Gives back how far out
    it is at an angle, from 0 on the right to 90 at the top."""
    steps, pitch = int(turns * 16), thick + gap
    spots = []
    for i in range(steps + 1):
        turned = math.tau * turns * i / steps
        spots.append((turned - math.pi / 2 - math.tau * turns, inner + thick + pitch * turned / math.tau))
    big = spots[-1][1]

    def line(some, more):
        return [(-math.cos(a) * (r + more), math.sin(a) * (r + more)) for a, r in some]
    outside = [(x * (1 + fluff * (i % 2)), z * (1 + fluff * (i % 2))) for i, (x, z) in enumerate(line(spots, 0))]
    p.slab(outside + [(tail * 0.5, -big), (tail, -big + 0.01), (tail, -big + thick), (tail * 0.5, -big + thick)] + line(spots, -thick)[::-1], wide, plane="xz", mat=mat, bevel=bevel)
    p.cyl(big - pitch * 1.3, wide * 0.92, axis="y", mat=back, seg=20, bevel=0)
    for i in range(ribs):
        p.box((0.03, wide * 0.97, 0.03), (big * 0.75 + (tail - big * 0.8) * i / ribs, 0, -big + thick), mat=mat, bevel=0.006)
    for y, broad, colour in straps:
        last = spots[-17:]
        p.slab(line(last, 0.022) + line(last, -0.01)[::-1], broad, (0, y, 0), plane="xz", mat=colour, bevel=0.005)
    return lambda angle: big - pitch * (angle + 90) / 360


@model("piece_glass_wool", ground=False)
@posed(0, 0, 8)
def glass_wool(p):
    out = roll(p, "yellow", 0.085, 0.045, 2.3, 0.05, 0.74, 0.72, "paint_dark", fluff=0.05, bevel=0)
    for i in range(3):         # It's quilted, more or less.
        p.box((0.06, 0.73, 0.05), (0.42 + i * 0.12, 0, -out(-90) + 0.07), mat="yellow", bevel=0)


@model("piece_lead_lining", ground=False)
@posed(0, 0, 8)
def lead_lining(p):
    out = roll(p, "steel", 0.05, 0.04, 3, 0.05, 0.86, 0.72)
    # Church roof: it still has its seams, and a nail or two.
    for a in (20, 65, 110, 155):
        put(p, lambda q: q.box((0.055, 0.88, 0.06), (0, 0, out(a) + 0.005), mat="steel_dark", bevel=0.014), turn=(0, 90 - a, 0))
    p.box((0.055, 0.88, 0.05), (0.5, 0, -out(-90) + 0.06), mat="steel_dark", bevel=0.014)
    p.rivet_line((0.64, -0.34, -out(-90) + 0.05), (0.64, 0.34, -out(-90) + 0.05), 5, 0.028, mat="brass")


@model("piece_rubber_lining", ground=False)
@posed(0, 0, 8)
def rubber_lining(p):
    # Two red straps, or it's a black thing in the dark.
    out = roll(p, "rubber", 0.07, 0.035, 2.4, 0.08, 0.8, 0.8, "steel_dark", ribs=5, straps=[(-0.22, 0.09, "red"), (0.22, 0.09, "red")])
    for y in (-0.22, 0.22):
        put(p, lambda q: q.box((0.12, 0.13, 0.05), (0, y, out(60) + 0.02), mat="chrome", bevel=0.01), turn=(0, 30, 0))


@model("piece_grounding_net", ground=False)
@posed(-10, 0, 30)
def grounding_net(p):
    # A copper net that sags, with a lead and a spike to push in the ground.
    n, half = 6, 0.42

    def spot(i, j):
        u, v = i / (n - 1) * 2 - 1, j / (n - 1) * 2 - 1
        return (u * half, -0.12 * (1 - u * u) * (1 - v * v), v * half + 0.06 * u * u * (v + 0.3))
    for i in range(n):
        edge = i in (0, n - 1)
        for line in ([spot(i, j) for j in range(n)], [spot(j, i) for j in range(n)]):
            p.pipe(line, 0.034 if edge else 0.023, "copper", 6 if edge else 5, 2)
    for i in range(1, n - 1):
        for j in range(1, n - 1):
            p.box((0.07, 0.07, 0.07), spot(i, j), (0, 45, 0), "brass", 0)
    for i, j in ((0, 0), (0, n - 1), (n - 1, 0), (n - 1, n - 1)):
        p.ring(0.055, 0.024, spot(i, j), axis="y", mat="steel", seg=12, sides=5)
    p.pipe([spot(n - 1, 0), (0.54, -0.04, -0.44), (0.5, -0.1, -0.58), (0.34, -0.12, -0.56)], 0.03, "green", 6)
    p.rod((0.36, -0.12, -0.56), (0.02, -0.14, -0.6), 0.05, "steel", r2=0.012, seg=8)


@model("piece_heat_shield", ground=False)
@posed(-18, 0, 28)
def heat_shield(p):
    p.box((0.98, 0.1, 0.98), (0, 0.02, 0), mat="steel_dark", bevel=0.03)
    p.box((0.86, 0.16, 0.86), (0, -0.03, 0), mat="orange", bevel=0.05)
    p.box((0.68, 0.06, 0.68), (0, -0.11, 0), mat="copper", bevel=0.03)
    # Three wavy lines, for heat.
    for x in (-0.2, 0, 0.2):
        line = [(x + math.sin(i * 0.95) * 0.045, -0.24 + i * 0.06) for i in range(9)]
        p.slab([(a - 0.038, b) for a, b in line] + [(a + 0.038, b) for a, b in line[::-1]], 0.05, (0, -0.145, 0), plane="xz", mat="yellow", bevel=0.01)
    for x, _, z in corners(0.44, 0.44):
        p.box((0.17, 0.2, 0.17), (x, 0, z), mat="steel", bevel=0.025)
        p.bolt(0.045, 0.05, (x, -0.11, z), "-y", "steel_dark")


def facets(p, count, wide, high, mats, bend, seed=1, ragged=0.03):
    """A crumpled sheet that faces -Y, made of flat bits of several colours. `bend` says how far forwards each spot is."""
    luck = random.Random(seed)
    spots = {}
    for i in range(count + 1):
        for j in range(count + 1):
            edge = i in (0, count) or j in (0, count)
            slip = ragged if edge else wide / count * 0.28
            u, v = i / count - 0.5, j / count - 0.5
            spots[i, j] = Vector((u * wide + luck.uniform(-slip, slip), bend(u, v, luck), v * high + luck.uniform(-slip, slip)))
    sorts = {}
    for i in range(count):
        for j in range(count):
            a, b, c, d = spots[i, j], spots[i + 1, j], spots[i + 1, j + 1], spots[i, j + 1]
            for three in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                points, faces = sorts.setdefault(mats(three, luck), ([], []))
                for back in (0, 0.03):
                    first = len(points)
                    points += [tuple(v + Vector((0, back, 0))) for v in three]
                    faces.append((first, first + 1, first + 2) if not back else (first + 2, first + 1, first))
    for mat, (points, faces) in sorts.items():
        p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)
    return spots


@model("piece_mirror_foil", ground=False)
@posed(-18, 6, 32)
def mirror_foil(p):
    # Gold one side and silver the other, and creased from corner to corner.
    def colour(three, luck):
        mid = (three[0] + three[1] + three[2]) / 3
        a = math.degrees(math.atan2(mid.z, mid.x)) % 180
        return luck.choice(("gold", "gold", "yellow")) if 98 < a < 172 else luck.choice(("chrome", "chrome", "white", "steel"))
    facets(p, 9, 0.98, 0.98, colour, lambda u, v, luck: luck.uniform(-0.05, 0.05) + 0.07 * math.sin(math.atan2(v, u) * 8) * min(1, math.hypot(u, v) * 3), 7, 0.02)


@model("piece_reactive_tiles", ground=False)
@posed(-14, 0, 26)
def reactive_tiles(p):
    # Fat olive bricks, bolted on a tray. One has gone off already.
    p.box((0.98, 0.09, 0.9), (0, 0.06, 0), mat="iron", bevel=0.02)
    for i in range(3):
        for j in range(3):
            x, z = -0.31 + i * 0.31, -0.285 + j * 0.285
            if (i, j) == (2, 2):
                p.box((0.24, 0.02, 0.22), (x, 0.01, z), mat="black", bevel=0)
                p.hull([(x - 0.1, -0.05, z - 0.11), (x + 0.12, -0.03, z - 0.1), (x - 0.12, 0.02, z - 0.02), (x + 0.02, -0.02, z - 0.02), (x - 0.1, 0.04, z - 0.1), (x + 0.12, 0.04, z - 0.1)], mat="rust")
                continue
            p.box((0.275, 0.2, 0.25), (x, -0.06, z), mat="olive", bevel=0.03)
            p.box((0.17, 0.04, 0.05), (x, -0.16, z + 0.04), mat="yellow" if (i + j) % 2 else "moss", bevel=0.008)
            bolts(p, [(x - 0.09, -0.165, z - 0.07), (x + 0.09, -0.165, z - 0.07)], 0.022, 0.025, mat="steel")


@model("piece_water_bags", ground=False)
@posed(0, 0, 22)
def water_bags(p):
    # A fat clear bag, tied at the neck, with the water sagging in the bottom of it.
    loft(p, [(0.3, 0.2, -0.46), (0.42, 0.28, -0.42), (0.45, 0.31, -0.28), (0.42, 0.28, -0.1), (0.4, 0.26, 0.02), (0.3, 0.18, 0.035)], "glass", 20, 0.62)
    loft(p, [(0.43, 0.29, -0.14), (0.42, 0.275, 0.02), (0.39, 0.25, 0.12), (0.33, 0.2, 0.22), (0.23, 0.13, 0.32), (0.13, 0.09, 0.37)], "glass_clear", 20, 0.66)
    # Its top, gathered up and flopping out.
    for i in range(9):
        a = math.tau * i / 9
        x, y, far = math.cos(a), math.sin(a), 0.27 if i % 2 else 0.22
        p.hull([(x * 0.05, y * 0.04, 0.34), (x * 0.12 - y * 0.05, y * 0.1 + x * 0.05, 0.36), (x * 0.12 + y * 0.05, y * 0.1 - x * 0.05, 0.36),
                (x * far - y * 0.075, y * far * 0.7 + x * 0.075, 0.56), (x * far + y * 0.075, y * far * 0.7 - x * 0.075, 0.55), (x * far * 0.7, y * far * 0.5, 0.58)], mat="white", bevel=0.008)
    p.ring(0.13, 0.035, (0, 0, 0.375), mat="red", seg=16, sides=6)
    # A drop on the front, and light through the water.
    p.slab([(0, 0.17), (0.045, 0.07), (0.09, -0.01), (0.085, -0.075), (0.04, -0.115), (-0.04, -0.115), (-0.085, -0.075), (-0.09, -0.01), (-0.045, 0.07)], 0.04, (0, -0.3, -0.21), (-6, 0, 0), "xz", "blue", 0.01)
    for x, z, r in ((0.27, -0.32, 0.04), (-0.27, -0.12, 0.045), (0.2, -0.06, 0.03)):
        p.ball(r, (x, -0.26, z), mat="white", seg=8)


# ---- Plating ----

def crate(p, x, y, z, thick, mat, bevel=None):
    """The twelve edges of a box. x, y and z are half its size."""
    for a in (-1, 1):
        for b in (-1, 1):
            p.box((thick, thick, 2 * z + thick), (a * x, b * y, 0), mat=mat, bevel=bevel)
            p.box((2 * x, thick, thick), (0, a * y, b * z), mat=mat, bevel=bevel)
            p.box((thick, 2 * y, thick), (a * x, 0, b * z), mat=mat, bevel=bevel)


@model("piece_bare_frame", ground=False)
@posed(0, 0, 0)
def bare_frame(p):
    crate(p, 0.42, 0.42, 0.42, 0.075, "steel")
    for x, y, z in [(a, b, c) for a in (-0.42, 0.42) for b in (-0.42, 0.42) for c in (-0.42, 0.42)]:
        p.box((0.13, 0.13, 0.13), (x, y, z), mat="rust", bevel=0.02)
    p.beam((-0.42, 0.42, -0.42), (0.42, 0.42, 0.42), (0.05, 0.05), "iron")


@model("piece_slat_cage", ground=False)
@posed(0, 0, 0)
def slat_cage(p):
    crate(p, 0.42, 0.42, 0.42, 0.06, "rust_dark", 0.01)
    for i in range(5):
        z = -0.28 + i * 0.14
        for s in (-1, 1):
            p.box((0.9, 0.035, 0.075), (0, s * 0.45, z), (s * -22, 0, 0), "rust", 0.008 if s < 0 else 0)
            p.box((0.035, 0.9, 0.075), (s * 0.45, 0, z), (0, s * 22, 0), "rust", 0.008 if s > 0 else 0)
    for i in range(4):
        p.box((0.07, 0.84, 0.03), (-0.27 + i * 0.18, 0, 0.44), mat="iron", bevel=0)
    for x, y in ((-0.44, -0.44), (0.44, -0.44), (0.44, 0.44), (-0.44, 0.44)):
        p.ball(0.06, (x, y, 0.5), mat="brass", seg=10)


@model("piece_ceramic", ground=False)
@posed(-14, 0, 30)
def ceramic(p):
    p.box((0.96, 0.12, 0.96), (0, 0.05, 0), mat="steel_dark", bevel=0.025)
    for i in range(3):
        for j in range(3):
            x, z = -0.305 + i * 0.305, -0.305 + j * 0.305
            if (i, j) == (2, 0):       # Cracked.
                p.slab([(-0.14, -0.14), (0.02, -0.14), (-0.03, -0.02), (0.05, 0.03), (0.0, 0.14), (-0.14, 0.14)], 0.12, (x, -0.04, z), (0, 0, 0), "xz", "white", 0.018)
                p.slab([(0.05, -0.14), (0.14, -0.14), (0.14, 0.14), (0.03, 0.14), (0.08, 0.02), (0.0, -0.03)], 0.12, (x, -0.02, z), (3, 0, 4), "xz", "white", 0.018)
            else:
                p.box((0.285, 0.13, 0.285), (x, -0.04, z), mat="white", bevel=0.03)


@model("piece_composite", ground=False)
@posed(0, 0, 0)
def composite(p):
    # A sandwich.
    layers = [("slate", 0.13, 0.88), ("cream", 0.06, 0.85), ("black", 0.11, 0.88), ("copper", 0.05, 0.85), ("cream", 0.07, 0.86), ("steel_dark", 0.13, 0.88)]
    z = -0.29
    for i, (mat, high, wide) in enumerate(reversed(layers)):
        p.box((wide, wide, high), (0.015 * (-1) ** i, 0.012 * (-1) ** (i // 2), z + high / 2), mat=mat, bevel=0.018)
        z += high
    for x in (-0.33, 0.33):
        for y in (-0.33, 0.33):
            p.cyl(0.075, 0.03, (x, y, z), mat="steel", seg=14)
            p.bolt(0.045, 0.06, (x, y, z + 0.02), "z", "steel_dark")
    p.box((0.4, 0.4, 0.025), (0, 0, z), mat="slate", bevel=0.01)


@model("piece_dozer_front", ground=False)
@posed(0, 0, 14)
def dozer_front(p):
    # The blade is a slice of a tube.
    front = [(-0.19 + 0.26 * math.cos(a), 0.36 * math.sin(a)) for a in (-1.2, -0.8, -0.4, 0.0, 0.4, 0.8, 1.2)]
    p.slab(front + [(y + 0.09, z) for y, z in front[::-1]], 0.98, plane="yz", mat="yellow", bevel=0.012)
    p.box((1.04, 0.07, 0.15), (0, -0.14, -0.35), (-24, 0, 0), "rust", 0.014)
    bolts(p, [(x, -0.18, -0.34) for x in (-0.4, -0.2, 0, 0.2, 0.4)], 0.03, 0.035)
    p.box((1.04, 0.14, 0.09), (0, -0.05, 0.36), mat="yellow", bevel=0.014)
    for i in range(7):
        p.slab([(-0.03, -0.047), (0.04, -0.047), (0.075, 0.047), (0.005, 0.047)], 0.144, (-0.46 + i * 0.15, -0.05, 0.36), plane="xz", mat="black", bevel=0)
    for s in (-1, 1):
        p.slab([(-0.2, -0.38), (0.14, -0.38), (0.15, 0.0), (0.08, 0.39), (-0.13, 0.39), (-0.05, 0.0)], 0.06, (s * 0.5, 0, 0), plane="yz", mat="yellow", bevel=0.012)
    for x in (-0.25, 0.25):
        p.beam((x, 0.1, 0.0), (x, 0.4, -0.12), (0.1, 0.12), "steel_dark")
    for x in (-0.24, 0.24):      # Scraped down to the metal, where it does its work.
        p.box((0.4, 0.02, 0.07), (x, -0.075, -0.24), (-28, 0, 0), "steel", 0.006)


@model("piece_heavy_plate", ground=False)
@posed(-12, 0, 24)
def heavy_plate(p):
    # As thick as a brick, with bolts like dinner plates.
    p.box((0.96, 0.32, 0.88), mat="rust", bevel=0.045)
    p.box((0.86, 0.05, 0.78), (0, -0.16, 0), mat="steel", bevel=0.02)
    for at in corners(0.3, 0.26, -0.2):
        p.cyl(0.125, 0.04, at, axis="y", mat="rust_dark", seg=16)
        p.bolt(0.088, 0.12, (at[0], -0.24, at[2]), "-y", "steel_dark")
    for x in (-0.09, 0.09):
        p.rivet_line((x, -0.185, -0.31), (x, -0.185, 0.31), 6, 0.022, "-y", "steel_dark")
    p.box((0.05, 0.03, 0.74), (0, -0.18, 0), mat="steel_dark", bevel=0.008)


@model("piece_rear_guard", ground=False)
@posed(-6, 0, 28)
def rear_guard(p):
    # The back end of a car, more or less.
    p.hull([(x, y, z) for y in (-0.04, 0.08) for x, z in ((-0.37, -0.12), (0.37, -0.12), (0.27, 0.38), (-0.27, 0.38), (-0.2, 0.43), (0.2, 0.43))], mat="steel", bevel=0.03)
    p.hull([(x, y, z) for y in (-0.08, -0.03) for x, z in ((-0.24, 0.0), (0.24, 0.0), (0.18, 0.3), (-0.18, 0.3))], mat="slate", bevel=0.015)
    bolts(p, [(-0.28, -0.05, 0.0), (0.28, -0.05, 0.0), (-0.22, -0.05, 0.33), (0.22, -0.05, 0.33)], 0.035, 0.04, mat="rust")
    p.box((0.98, 0.26, 0.26), (0, -0.02, -0.27), mat="steel_dark", bevel=0.04)
    p.box((1.02, 0.1, 0.07), (0, -0.14, -0.38), mat="chrome", bevel=0.02)
    p.box((1.0, 0.26, 0.04), (0, -0.01, -0.13), mat="rust", bevel=0.012)
    for s in (-1, 1):
        p.box((0.15, 0.05, 0.13), (s * 0.38, -0.15, -0.25), mat="glow_red", bevel=0.012)
        p.box((0.09, 0.05, 0.13), (s * 0.245, -0.15, -0.25), mat="glow_amber", bevel=0.012)
    p.box((0.3, 0.03, 0.11), (0, -0.155, -0.25), mat="yellow", bevel=0.008)


@model("piece_sandbags", ground=False)
@posed(0, 0, 0)
def sandbags(p):
    # Laid like bricks, each course across the last.
    luck = random.Random(9)
    bag = [(0.13, 0.05, -0.09), (0.2, 0.115, -0.065), (0.235, 0.145, 0.0), (0.2, 0.115, 0.07), (0.12, 0.05, 0.095)]

    def one(q):
        loft(q, bag, "canvas", 12, 0.6)
        q.box((0.035, 0.16, 0.02), (0.235, 0, 0.0), mat="rope", bevel=0)
    for course, count in ((0, 3), (1, 3), (2, 2)):
        for i in range(count):
            for s in (-1, 1):
                a, b = s * 0.225, (i - (count - 1) / 2) * 0.285
                x, y = (b, a) if course % 2 else (a, b)
                put(p, one, (x, y, -0.18 + course * 0.17), (luck.uniform(-4, 4), luck.uniform(-4, 4), (90 if course % 2 else 0) + (0 if s > 0 else 180) + luck.uniform(-6, 6)))
    put(p, one, (0.02, 0.02, 0.33), (3, -4, 24))


@model("piece_sloped_plate", ground=False)
@posed(0, 0, 12)
def sloped_plate(p):
    # It leans back, and the brackets at its sides say so.
    put(p, lambda q: (q.box((0.92, 0.11, 0.94), mat="steel", bevel=0.025), q.box((0.4, 0.03, 0.36), (-0.2, -0.065, 0.24), mat="slate", bevel=0.01),
                      q.box((0.94, 0.05, 0.06), (0, -0.05, 0.0), mat="steel_dark", bevel=0.012), bolts(q, corners(0.39, 0.4, -0.065), 0.035, 0.035),
                      bolts(q, [(x, -0.09, y) for x in (-0.36, -0.04) for y in (0.1, 0.38)], 0.02, 0.02, mat="steel_dark")), (0, 0, 0), (-42, 0, 0))
    both(lambda s: p.slab([(-0.26, -0.33), (0.36, -0.33), (0.36, 0.28), (0.26, 0.3)], 0.06, (s * 0.38, 0, 0), plane="yz", mat="rust", bevel=0.014))
    p.box((0.86, 0.72, 0.06), (0, 0.04, -0.35), mat="iron", bevel=0.014)


@model("piece_spaced_plate", ground=False)
@posed(0, 0, -14)
def spaced_plate(p):
    # Two sheets, and a lot of nothing.
    for y, mat, z in ((-0.24, "steel", 0), (0.24, "steel", 0.05)):
        p.box((0.8, 0.06, 0.84), (0, y, z), mat=mat, bevel=0.016)
        p.box((0.84, 0.09, 0.07), (0, y, z - 0.4), mat="iron", bevel=0.014)
    for x in (-0.3, 0.3):
        for z in (-0.24, 0.26):
            p.cyl(0.048, 0.52, (x, 0, z), axis="y", mat="rust", seg=10)
            p.cyl(0.085, 0.03, (x, -0.28, z), axis="y", mat="rust", seg=14)
            p.bolt(0.055, 0.05, (x, -0.3, z), "-y", "steel")
            p.cyl(0.075, 0.05, (x, 0.19, z), axis="y", mat="rust", seg=10, bevel=0)


@model("piece_tin_sheet", ground=False)
@posed(-16, 8, 30)
def tin_sheet(p):
    # Corrugated, rusting up from the bottom and down from the nails, with one corner turned back.
    n, rows, nails = 30, 9, (3, 9, 21)
    front = []
    for j in range(rows + 1):
        for i in range(n + 1):
            u, v = i / n, j / rows
            lift = max(0, u + v - 1.4) ** 1.4
            ragged = (0.03 * math.sin(i * 0.9) + 0.025 * math.sin(i * 2.3)) * (1 - v) + 0.05 * math.sin(i * 0.5) * max(0, 1 - abs(j - 3) / 3)
            y = math.sin(u * math.tau * 5) * 0.05 - 0.6 * lift + 0.05 * math.sin(v * 4 + u)
            front.append((u * 0.98 - 0.49 - 0.12 * lift, y, v * 0.86 - 0.43 - 0.2 * lift + ragged))
    back = [(x, y + 0.03, z) for x, y, z in front]
    whole = {(i, j) for i in range(n) for j in range(rows) if not (i > 25 and j == 0) and not (i > 27 and j == 1)}
    rusty = {(i, j) for i, j in whole if j < 3 or any(i in (at - 1, at) and j > 5 - at % 4 for at in nails)}
    for cells, mat in ((whole - rusty, "steel"), (rusty, "rust")):
        faces, first = [], len(front)
        for i, j in sorted(cells):
            a, b = j * (n + 1) + i, j * (n + 1) + i + 1
            c, d = b + n + 1, a + n + 1
            faces += [(a, b, c, d), (first + d, first + c, first + b, first + a)]
            for e, f, other in ((a, b, (i, j - 1)), (b, c, (i + 1, j)), (c, d, (i, j + 1)), (d, a, (i - 1, j))):
                if other not in whole:
                    faces.append((f, e, first + e, first + f))
        p._solid(front + back, faces, (0, 0, 0), (0, 0, 0), mat, 0)
    for i in nails:
        x, y, z = front[8 * (n + 1) + i]
        p.cyl(0.045, 0.03, (x, y - 0.01, z), axis="y", mat="iron", seg=10)


@model("piece_welded_plate", ground=False)
@posed(-16, 0, 32)
def welded_plate(p):
    # Two halves, and a weld like a fat caterpillar.
    for s in (1, -1):
        p.slab([(s * a, s * b) for a, b in ((-0.47, -0.45), (-0.47, 0.47), (0.45, 0.47))], 0.14, plane="xz", mat="steel", bevel=0.022)
        p.slab([(s * a, s * b) for a, b in ((-0.47, 0.2), (-0.47, 0.47), (-0.2, 0.47))], 0.16, plane="xz", mat="rust", bevel=0.012)
        p.bolt(0.05, 0.05, (s * -0.4, -0.095, s * 0.4), "-y", "steel_dark")
    p.beam((-0.47, -0.03, -0.47), (0.47, -0.03, 0.47), (0.17, 0.1), "rust", 0.01)
    for i in range(17):
        t = -0.45 + 0.9 * i / 16
        p.ball(0.062, (t, -0.085, t), (0, -45, 0), "chrome", (0.75, 0.75, 1.05), seg=8)


# ---- Power ----

@model("piece_alternator", ground=False)
@posed(-6, 0, 14)
def alternator(p):
    # A fat round case with slots in it, copper inside, and a belt wheel on the front.
    p.cyl(0.36, 0.42, (0, 0.06, 0), axis="y", mat="copper", seg=24, bevel=0)
    p.cyl(0.42, 0.16, (0, 0.08, 0), axis="y", mat="iron", seg=28)
    p.lathe([(0.4, 0.16), (0.4, 0.28), (0.3, 0.37), (0, 0.38)], axis="y", mat="steel", seg=28, bevel=0.01)
    p.lathe([(0, -0.2), (0.25, -0.2), (0.25, -0.13), (0, -0.13)], axis="y", mat="steel", seg=24, bevel=0.01)
    p.ring(0.38, 0.045, (0, -0.02, 0), axis="y", mat="steel", seg=24, sides=5)
    for i in range(9):
        put(p, lambda q: (q.box((0.07, 0.07, 0.2), (0, -0.14, 0.31), (-20, 0, 0), "steel", 0.014), q.box((0.07, 0.17, 0.05), (0, -0.07, 0.375), mat="steel", bevel=0)), turn=(0, i * 40, 0))
    p.cyl(0.07, 0.16, (0, -0.26, 0), axis="y", mat="steel_dark", seg=12)
    for y in (-0.27, -0.33, -0.39):
        p.cyl(0.18, 0.035, (0, y, 0), axis="y", mat="steel", seg=20, bevel=0.008)
    p.cyl(0.15, 0.13, (0, -0.33, 0), axis="y", mat="black", seg=16, bevel=0)
    p.bolt(0.06, 0.07, (0, -0.43, 0), "-y", "brass")
    for x, z in ((0.0, 0.46), (0.0, -0.46)):
        p.box((0.17, 0.2, 0.16), (x, 0.05, z), mat="steel", bevel=0.03)
        p.cyl(0.05, 0.22, (x, 0.05, z + math.copysign(0.03, z)), axis="y", mat="dark", seg=10, bevel=0)


@model("piece_capacitor_bank", ground=False)
@posed(0, 0, 0)
def capacitor_bank(p):
    p.box((0.96, 0.8, 0.07), (0, 0, -0.32), mat="green", bevel=0.01)
    for x, y in ((-0.28, 0.2), (0.06, 0.2), (-0.28, -0.16), (0.06, -0.16)):
        p.cyl(0.15, 0.58, (x, y, 0.0), mat="blue", seg=16, bevel=0.02)
        p.cyl(0.12, 0.05, (x, y, 0.29), mat="chrome", seg=14)
        p.lathe([(0.156, 0.19), (0.156, 0.225)], (x, y, 0), mat="gunmetal", seg=16)
        p.box((0.05, 0.03, 0.4), (x + 0.105, y - 0.105, -0.02), (0, 0, 45), "white", 0)
    p.cyl(0.08, 0.14, (0.35, 0.22, -0.21), mat="copper", seg=12)
    for z in (-0.25, -0.2, -0.15):
        p.ring(0.082, 0.018, (0.35, 0.22, z), mat="copper", seg=12, sides=4)
    for y, mat in ((-0.05, "red"), (-0.18, "black")):
        p.box((0.12, 0.1, 0.13), (0.37, y, -0.23), mat=mat, bevel=0.014)
        p.cyl(0.03, 0.06, (0.37, y, -0.15), mat="brass", seg=8)
    for x in (-0.36, -0.12, 0.12):
        p.box((0.16, 0.05, 0.03), (x, -0.35, -0.28), mat="gold", bevel=0)
    bolts(p, [(x, y, -0.28) for x in (-0.44, 0.44) for y in (-0.36, 0.36)], 0.03, 0.02, "z")


@model("piece_car_battery", ground=False)
@posed(0, 0, 10)
def car_battery(p):
    p.box((0.96, 0.52, 0.46), (0, 0, -0.1), mat="stone", bevel=0.025, taper=(1.03, 1.03))
    p.box((1.02, 0.58, 0.12), (0, 0, 0.17), mat="black", bevel=0.025)
    p.box((0.78, 0.24, 0.07), (0, 0.06, 0.25), mat="dark", bevel=0.02)
    for i in range(4):
        p.cyl(0.05, 0.05, (-0.27 + i * 0.18, 0.06, 0.3), mat="yellow", seg=10)
    for x, mat in ((-0.37, "blue"), (0.37, "red")):
        p.cyl(0.085, 0.07, (x, -0.17, 0.26), mat=mat, seg=14)
        p.cyl(0.055, 0.12, (x, -0.17, 0.33), mat="brass", seg=12, r2=0.045)
    # A plus, a minus and a bolt, so that nobody gets it wrong twice.
    p.box((0.14, 0.03, 0.045), (0.34, -0.27, -0.04), mat="red", bevel=0.005)
    p.box((0.045, 0.03, 0.14), (0.34, -0.27, -0.04), mat="red", bevel=0.005)
    p.box((0.14, 0.03, 0.045), (-0.34, -0.27, -0.04), mat="blue", bevel=0.005)
    p.box((0.38, 0.03, 0.3), (0, -0.262, -0.1), mat="yellow", bevel=0.01)
    p.slab([(x * 0.42, z * 0.25) for x, z in BOLT], 0.03, (0, -0.28, -0.1), plane="xz", mat="black", bevel=0)
    for y in (-0.14, 0.14):
        p.box((0.05, 0.14, 0.38), (0.48, y, -0.1), mat="stone", bevel=0.014)


@model("piece_fuel_cell", ground=False)
@posed(0, 12, 14)
def fuel_cell(p):
    # An olive can with a little window, and stripes to say keep off.
    p.cyl(0.25, 0.72, mat="olive", seg=26, bevel=0.01)
    for s in (-1, 1):
        p.lathe([(0, 0), (0.285, 0), (0.285, 0.1), (0.25, 0.15), (0, 0.15)], (0, 0, s * 0.33), axis="z" if s > 0 else "-z", mat="steel", seg=26, bevel=0.012)
    p.cyl(0.11, 0.07, (0, 0, 0.5), mat="steel_dark", seg=16)
    p.cyl(0.06, 0.08, (0, 0, 0.55), mat="brass", seg=12)
    p.cyl(0.257, 0.1, (0, 0, -0.24), mat="yellow", seg=26, bevel=0)
    for i in range(8):
        put(p, lambda q: q.box((0.07, 0.02, 0.115), (0, -0.252, -0.24), (0, 35, 0), "black", 0), turn=(0, 0, i * 45))
    put(p, lambda q: (q.box((0.2, 0.05, 0.36), (0, -0.245, 0.05), mat="dark", bevel=0.014), q.box((0.12, 0.03, 0.26), (0, -0.265, 0.05), mat="glow_amber", bevel=0.005)), turn=(0, 0, 20))
    put(p, lambda q: (q.box((0.1, 0.05, 0.2), (0, -0.245, 0.09), mat="steel_dark", bevel=0.01), q.cyl(0.03, 0.03, (0, -0.27, 0.13), axis="y", mat="glow_green", seg=8), q.cyl(0.03, 0.03, (0, -0.27, 0.05), axis="y", mat="red", seg=8)), turn=(0, 0, 72))


@model("piece_reactor", ground=False)
@posed(0, 0, 10)
def reactor(p):
    # A bright core behind four posts, between two heavy ends.
    p.lathe([(0, -0.5), (0.4, -0.5), (0.4, -0.4), (0.33, -0.33), (0.33, -0.27), (0, -0.27)], mat="steel", seg=28, bevel=0.014)
    p.lathe([(0, 0.24), (0.33, 0.24), (0.33, 0.33), (0.27, 0.41), (0.16, 0.44), (0, 0.44)], mat="steel", seg=28, bevel=0.014)
    p.cyl(0.13, 0.08, (0, 0, 0.47), mat="cream", seg=18)
    p.cyl(0.2, 0.52, mat="glow_amber", seg=20, bevel=0)
    for z in (-0.13, 0.0, 0.13):
        p.ring(0.215, 0.02, (0, 0, z), mat="olive", seg=18, sides=4)
    for (x, y, _), a in ring_of(6, 0.285, 15):
        p.cyl(0.042, 0.54, (x, y, -0.01), mat="olive", seg=10)
    for (x, y, _), a in ring_of(8, 0.365, 22):
        p.bolt(0.032, 0.05, (x, y, -0.385), "z", "steel_dark")
    # The sign that says what it is.
    put(p, lambda q: (q.box((0.24, 0.03, 0.12), (0, -0.335, 0.285), mat="yellow", bevel=0.01), q.slab([(0, 0.045), (0.05, -0.04), (-0.05, -0.04)], 0.03, (0, -0.345, 0.285), plane="xz", mat="black", bevel=0)), turn=(0, 0, 30))


def genset(p, long, sets):
    """Engines in a frame of black tube, each with a yellow tank over it. `long` is half its length."""
    for s in (-1, 1):
        for x in (-long, long):
            p.rod((x, s * 0.34, -0.42), (x, s * 0.34, 0.36), 0.038, "gunmetal", seg=8)
        for z in (-0.4, 0.36):
            p.rod((-long - 0.03, s * 0.34, z), (long + 0.03, s * 0.34, z), 0.038, "gunmetal", seg=8)
    for x in (-long, long):
        for z in (-0.4, 0.36):
            p.rod((x, -0.36, z), (x, 0.36, z), 0.038, "gunmetal", seg=8)
    p.box((long * 2, 0.66, 0.05), (0, 0, -0.38), mat="steel_dark", bevel=0.01)
    wide = 2 * long / sets
    for i in range(sets):
        x = -long + wide * (i + 0.5)
        p.box((wide * 0.8, 0.62, 0.2), (x, 0, 0.27), mat="yellow", taper=(0.9, 0.9), bevel=0.04)
        p.cyl(0.065, 0.06, (x - wide * 0.14, -0.12, 0.4), mat="black", seg=12)
        p.box((wide * 0.62, 0.5, 0.34), (x, 0.03, -0.12), mat="steel", bevel=0.02)
        for j in range(4):
            p.box((wide * 0.68, 0.56, 0.025), (x, 0.03, -0.05 + j * 0.055), mat="steel_dark", bevel=0)
        p.cyl(0.13, 0.08, (x - wide * 0.12, -0.27, -0.17), axis="y", mat="red", seg=16)
        p.cyl(0.05, 0.05, (x - wide * 0.12, -0.32, -0.17), axis="y", mat="black", seg=10)
    return wide


@model("piece_generator", ground=False)
@posed(0, 0, 0)
def generator(p):
    genset(p, 0.42, 1)
    p.box((0.2, 0.05, 0.22), (0.22, -0.33, -0.2), mat="black", bevel=0.012)
    for z in (-0.15, -0.25):
        p.cyl(0.035, 0.02, (0.22, -0.36, z), axis="y", mat="white", seg=10, bevel=0)
    p.cyl(0.15, 0.16, (0.31, 0.06, -0.14), axis="x", mat="copper", seg=16)
    p.cyl(0.1, 0.05, (0.41, 0.06, -0.14), axis="x", mat="steel_dark", seg=14)


@model("piece_twin_generator", ground=False)
@posed(0, 0, 0)
def twin_generator(p):
    genset(p, 0.62, 2)
    for x in (-0.02, 0.05):
        p.pipe([(x, 0.2, 0.0), (x, 0.2, 0.46), (x, 0.14, 0.54)], 0.036, "rust", smooth=3)
    p.cyl(0.17, 0.12, (0.55, 0.06, -0.14), axis="x", mat="copper", seg=16)
    p.cyl(0.11, 0.05, (0.62, 0.06, -0.14), axis="x", mat="steel_dark", seg=14)
    p.rod((0, -0.34, -0.4), (0, -0.34, 0.36), 0.038, "gunmetal", seg=8)
    for x in (0.1, 0.5):
        p.box((0.12, 0.05, 0.14), (x, -0.33, -0.28), mat="black", bevel=0.01)
        p.cyl(0.03, 0.02, (x, -0.36, -0.28), axis="y", mat="glow_green" if x < 0.3 else "white", seg=10, bevel=0)


@model("piece_solar_panel", ground=False)
@posed(0, 0, 24)
def solar_panel(p):
    def panel(q):
        q.box((1.0, 0.07, 0.78), mat="chrome", bevel=0.018)
        q.box((0.92, 0.06, 0.7), (0, -0.015, 0), mat="white", bevel=0)
        for i in range(4):
            for j in range(3):
                q.box((0.215, 0.03, 0.218), (-0.342 + i * 0.228, -0.04, -0.23 + j * 0.23), mat="blue" if (i + j) % 3 else "cloth_blue", bevel=0.01)
        q.slab([(-0.44, 0.06), (-0.44, 0.2), (-0.2, 0.33), (0.06, 0.33)], 0.012, (0, -0.056, 0), plane="xz", mat="glass", bevel=0)
    put(p, panel, (0, 0, 0.06), (-38, 0, 0))
    p.rod((0, 0.03, 0.0), (0, 0.16, -0.42), 0.045, "steel_dark", seg=8)
    p.cyl(0.17, 0.05, (0, 0.16, -0.43), mat="rust", seg=16)
    p.box((0.3, 0.1, 0.1), (0, 0.06, -0.03), (-38, 0, 0), "rust")


# ---- Systems ----

@model("piece_auto_welder", ground=False)
@posed(0, 0, 32)
def auto_welder(p):
    # An arm on a stand, with a spark at the end of it.
    p.cyl(0.2, 0.07, (0.3, 0, -0.45), mat="steel_dark", seg=18)
    p.cyl(0.14, 0.08, (0.3, 0, -0.39), mat="paint", seg=16)
    p.beam((0.3, 0, -0.38), (0.32, 0, 0.12), (0.15, 0.17), "steel", taper=(0.8, 0.8))
    p.beam((0.32, 0, 0.12), (0.04, 0, 0.44), (0.13, 0.15), "steel", taper=(0.85, 0.85))
    p.beam((0.04, 0, 0.44), (-0.22, 0, 0.02), (0.11, 0.13), "steel", taper=(0.8, 0.75))
    for x, z, r in ((0.32, 0.12, 0.115), (0.04, 0.44, 0.1), (-0.22, 0.02, 0.08)):
        p.cyl(r, 0.2, (x, 0, z), axis="y", mat="paint", seg=16)
        p.cyl(r * 0.5, 0.23, (x, 0, z), axis="y", mat="steel_dark", seg=10)
    p.rod((-0.22, 0, 0.02), (-0.31, 0, -0.18), 0.06, "steel_dark", seg=10)
    p.rod((-0.3, 0, -0.16), (-0.345, 0, -0.27), 0.042, "copper", r2=0.018, seg=10)
    p.pipe([(0.38, 0.0, -0.3), (0.52, 0, -0.05), (0.42, 0, 0.32), (0.2, 0, 0.5), (0.05, 0, 0.55)], 0.026, "rubber", 6, 3)
    for i in range(5):
        put(p, lambda q: q.hull([(0, -0.035, 0), (0, 0.035, 0), (-0.03, 0, 0), (0.03, 0, 0), (0, 0, 0.17 if i % 2 else 0.12)], mat="glow_cyan", bevel=0), (-0.36, 0, -0.32), (0, i * 72 + 20, 0))
    p.ball(0.05, (-0.36, 0, -0.32), mat="glow_white", seg=10)


@model("piece_bigger_crate", ground=False)
@posed(0, 0, 0)
def bigger_crate(p):
    p.box((0.78, 0.78, 0.78), mat="wood_dark", bevel=0)
    planks = 4
    for i in range(planks):
        at = -0.3 + 0.2 * i
        for s in (-1, 1):
            p.box((0.185, 0.05, 0.6), (at, s * 0.39, 0), mat="wood", bevel=0.012 if s < 0 else 0)
            p.box((0.05, 0.185, 0.6), (s * 0.39, at, 0), mat="wood", bevel=0.012 if s > 0 else 0)
        p.box((0.76, 0.185, 0.05), (0, at, 0.39), mat="wood", bevel=0.012)
    for s in (-1, 1):            # Boards round the edges, and one across.
        for z in (-0.34, 0.34):
            p.box((0.84, 0.05, 0.13), (0, s * 0.425, z), mat="cardboard", bevel=0.012)
            p.box((0.05, 0.84, 0.13), (s * 0.425, 0, z), mat="cardboard", bevel=0.012)
    p.beam((-0.33, -0.425, -0.28), (0.33, -0.425, 0.28), (0.045, 0.12), "cardboard", 0.01)
    p.beam((0.425, -0.33, 0.28), (0.425, 0.33, -0.28), (0.12, 0.045), "cardboard", 0.01, roll=90)
    for x in (-0.42, 0.42):
        for y in (-0.42, 0.42):
            for z in (-0.36, 0.36):
                p.box((0.13, 0.13, 0.15), (x, y, z), mat="steel_dark", bevel=0.016)


@model("piece_kill_switch", ground=False)
@posed(0, 0, 0)
def kill_switch(p):
    # The biggest red button there is.
    p.box((0.74, 0.74, 0.4), (0, 0, -0.26), mat="steel_dark", bevel=0.03)
    p.box((0.78, 0.78, 0.1), (0, 0, -0.03), mat="yellow", bevel=0.025)
    for s in (-1, 1):
        for i in range(4):
            stripe = [(-0.075, -0.05), (0.015, -0.05), (0.065, 0.05), (-0.025, 0.05)]
            p.slab(stripe, 0.02, (-0.28 + i * 0.19, s * 0.385, -0.03), plane="xz", mat="black", bevel=0)
            p.slab(stripe, 0.02, (s * 0.385, -0.28 + i * 0.19, -0.03), plane="yz", mat="black", bevel=0)
    p.cyl(0.25, 0.08, (0, 0, 0.05), mat="steel", seg=24)
    p.cyl(0.15, 0.2, (0, 0, 0.12), mat="black", seg=18, bevel=0)
    p.lathe([(0, 0.16), (0.24, 0.16), (0.31, 0.2), (0.31, 0.27), (0.24, 0.36), (0.12, 0.4), (0, 0.41)], mat="red", seg=26)
    bolts(p, [(x, y, 0.03) for x in (-0.3, 0.3) for y in (-0.3, 0.3)], 0.04, 0.04, "z")
    p.box((0.34, 0.03, 0.18), (0, -0.375, -0.27), mat="white", bevel=0.01)
    p.box((0.22, 0.03, 0.05), (0, -0.385, -0.27), mat="red", bevel=0)
    for y in (-0.12, 0.12):
        p.pipe([(0.36, y, -0.28), (0.46, y, -0.28), (0.5, y, -0.36), (0.5, y, -0.46)], 0.04, "rubber" if y > 0 else "red", smooth=2)


@model("piece_radar", ground=False)
@posed(0, 0, 0)
def radar(p):
    p.cyl(0.25, 0.06, (0, 0.05, -0.6), mat="rust", seg=20)
    p.cyl(0.16, 0.07, (0, 0.05, -0.54), mat="steel_dark", seg=16)
    p.rod((0, 0.05, -0.55), (0, 0.05, -0.04), 0.062, "rust", seg=12)
    p.box((0.2, 0.2, 0.2), (0, 0.04, -0.03), mat="steel_dark", bevel=0.02)

    def dish(q):
        q.lathe([(0, 0), (0.15, 0.02), (0.29, 0.085), (0.4, 0.18), (0.45, 0.25), (0.43, 0.265), (0.37, 0.2), (0.26, 0.115), (0.14, 0.055), (0, 0.045)], mat="steel", seg=28)
        q.ring(0.442, 0.028, (0, 0, 0.26), mat="rust", seg=28, sides=6)
        for (x, y, _), a in ring_of(3, 0.4, 90):
            q.rod((x, y, 0.21), (x * 0.08, y * 0.08, 0.5), 0.022, "steel_dark", seg=6)
        q.cyl(0.065, 0.12, (0, 0, 0.48), mat="rust", seg=12, r2=0.05)
        q.ball(0.055, (0, 0, 0.56), mat="glow_red", seg=10)
        q.cyl(0.12, 0.12, (0, 0, -0.03), mat="rust", seg=14)
    put(p, dish, (-0.02, -0.03, 0.08), (48, 0, -26))


@model("piece_roll_cage", ground=False)
@posed(0, 0, 0)
def roll_cage(p):
    # Bent tube, like a buggy's: two hoops, joined along the top, and a cross in the roof.
    def hoop(x, lean):
        p.pipe([(x + lean, -0.4, -0.4), (x + lean * 0.4, -0.39, 0.05), (x, -0.32, 0.27), (x, -0.2, 0.36), (x, 0.2, 0.36), (x, 0.32, 0.27), (x + lean * 0.4, 0.39, 0.05), (x + lean, 0.4, -0.4)], 0.043, "steel", 8, 3)
    hoop(-0.25, -0.13)
    hoop(0.25, 0.13)
    for s in (-1, 1):
        p.rod((-0.25, s * 0.24, 0.345), (0.25, s * 0.24, 0.345), 0.038, "steel", seg=8)
        p.rod((-0.31, s * 0.39, -0.06), (0.31, s * 0.39, -0.06), 0.038, "steel", seg=8)
        p.rod((-0.25, s * -0.24, 0.35), (0.25, s * 0.24, 0.35), 0.032, "steel", seg=8)
        p.rod((-0.1, s * 0.39, -0.06), (0.1, s * 0.39, -0.06), 0.066, "orange", seg=10)
        p.rod((s * 0.34, -0.39, -0.22), (s * 0.34, 0.39, -0.22), 0.034, "steel", seg=8)
        for x in (-0.38, 0.38):
            p.cyl(0.095, 0.06, (x, s * 0.4, -0.41), mat="rust", seg=12)
    p.rod((0.25, -0.1, 0.36), (0.25, 0.1, 0.36), 0.066, "orange", seg=10)


@model("piece_salvage_magnet", ground=False)
@posed(0, 0, 12)
def salvage_magnet(p):
    p.lathe([(0, -0.2), (0.4, -0.2), (0.44, -0.16), (0.44, 0.0), (0.38, 0.07), (0.16, 0.12), (0, 0.12)], mat="red", seg=30, bevel=0.012)
    p.lathe([(0, -0.27), (0.41, -0.27), (0.42, -0.19), (0, -0.19)], mat="chrome", seg=30, bevel=0.01)
    p.cyl(0.15, 0.08, (0, 0, 0.14), mat="steel_dark", seg=16)
    p.box((0.09, 0.05, 0.17), (0, 0, 0.21), mat="steel", bevel=0.014)
    for i in range(3):           # The chain it hangs from.
        way, z = Vector((1, 0, 0)) if i % 2 else Vector((0, 1, 0)), 0.33 + i * 0.16
        p.pipe([Vector((0, 0, z)) + way * a + Vector((0, 0, b)) for a, b in ((0.06, -0.05), (0.06, 0.05), (0, 0.105), (-0.06, 0.05), (-0.06, -0.05), (0, -0.105))], 0.028, "steel", 6, 2, True)
    for (x, y, _), a in ring_of(6, 0.32, 10):
        p.bolt(0.035, 0.04, (x, y, 0.09), (x * 0.4, y * 0.4, 1), "steel_dark")
    # What it's caught.
    p.gear(0.13, 0.05, 8, (0.12, -0.3, -0.33), (70, 0, 20), mat="steel_dark")
    p.cyl(0.035, 0.2, (-0.16, -0.3, -0.36), (14, 10, 0), mat="brass", seg=8)
    p.bolt(0.065, 0.06, (-0.16, -0.3, -0.29), "z", "brass")
    p.box((0.07, 0.03, 0.2), (0.33, -0.02, -0.35), (10, 12, 60), "rust")


@model("piece_shock_plate", ground=False)
@posed(-14, 0, 26)
def shock_plate(p):
    p.box((0.94, 0.12, 0.94), mat="steel_dark", bevel=0.03)
    p.box((0.82, 0.06, 0.82), (0, -0.05, 0), mat="steel", bevel=0.015)
    p.slab([(x * 1.0, z * 0.68) for x, z in BOLT], 0.1, (0.0, -0.1, 0), plane="xz", mat="yellow", bevel=0.016)
    for x, _, z in corners(0.39, 0.39):      # A stud at each corner, for it to jump from.
        p.cyl(0.085, 0.06, (x, -0.08, z), axis="y", mat="white", seg=14)
        p.cyl(0.055, 0.12, (x, -0.12, z), axis="y", mat="copper", seg=12)
    for s in (-1, 1):
        p.box((0.2, 0.05, 0.09), (s * 0.27, -0.06, s * -0.3), mat="rust", bevel=0.01)


@model("piece_spall_liner", ground=False)
@posed(0, 0, 20)
def spall_liner(p):
    # A quilt, curled round so that it stands up by itself.
    around, up, r, high = 40, 16, 0.42, 0.72
    points, faces = [], []

    def spot(i, j, out):
        a, z = math.radians(-215 + 250 * i / around), -high / 2 + high * j / up
        u, v = i / around * 10, j / up * 4
        puff = (abs(math.sin(math.pi * (u + v) / 2)) * abs(math.sin(math.pi * (u - v) / 2))) ** 0.5
        far = r + out * (0.005 + 0.075 * puff)
        return math.cos(a) * far, math.sin(a) * far * 0.86, z
    for out in (1, -1):
        first = len(points)
        points += [spot(i, j, out) for j in range(up + 1) for i in range(around + 1)] if out > 0 else [spot(i, j, -1) for j in (0, up) for i in range(around + 1)]
        for j in range(up if out > 0 else 1):
            for i in range(around):
                a = first + j * (around + 1) + i
                b, c, d = a + 1, a + around + 2, a + around + 1
                faces.append((a, b, c, d) if out > 0 else (d, c, b, a))
    p._solid(points, faces, (0, 0, 0), (0, 0, 0), "concrete", 0)
    for i in range(3, 11):       # A button wherever the stitches cross.
        for j in range(1, 4):
            if (i + j) % 2 == 0:
                x, y, z = spot(i * 4, j * 4, 1)
                p.box((0.045, 0.045, 0.045), (x, y, z), (0, 45, math.degrees(math.atan2(y, x))), "cloth_blue", 0)
    ends = [math.radians(-215 + 250 * i / 12) for i in range(13)]
    for z in (-high / 2, high / 2):
        p.pipe([(math.cos(a) * r, math.sin(a) * r * 0.86, z) for a in ends], 0.05, "cloth_blue", 6, 2)
    for a in (ends[0], ends[-1]):
        p.rod((math.cos(a) * r, math.sin(a) * r * 0.86, -high / 2), (math.cos(a) * r, math.sin(a) * r * 0.86, high / 2), 0.05, "cloth_blue", seg=8)


@model("piece_targeting_computer", ground=False)
@posed(-6, 0, 24)
def targeting_computer(p):
    # An old screen with a sight on it.
    p.box((0.96, 0.4, 0.9), (0, 0.02, 0), mat="stone", bevel=0.04)
    p.box((0.7, 0.3, 0.66), (0, 0.3, 0.02), mat="iron", taper=(0.9, 0.9), bevel=0.04)
    p.box((0.86, 0.06, 0.66), (0, -0.19, 0.08), mat="steel_dark", bevel=0.02)
    p.box((0.74, 0.05, 0.54), (0, -0.205, 0.08), mat="black", bevel=0.03)
    p.box((0.7, 0.04, 0.5), (0, -0.215, 0.08), mat="green", bevel=0.02)
    p.ring(0.155, 0.016, (0, -0.24, 0.08), axis="y", mat="glow_green", seg=20, sides=5)
    for x, z in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        p.box((0.13 if x else 0.032, 0.02, 0.13 if z else 0.032), (x * 0.155, -0.24, 0.08 + z * 0.155), mat="glow_green", bevel=0)
    p.box((0.04, 0.02, 0.04), (0, -0.24, 0.08), mat="glow_red", bevel=0)
    for x, z in ((-0.29, 0.27), (0.29, -0.11)):
        p.box((0.07, 0.02, 0.07), (x, -0.235, z), mat="yellow", bevel=0)
    for i, mat in enumerate(("red", "yellow", "steel", "steel")):
        p.cyl(0.036, 0.05, (-0.34 + i * 0.12, -0.2, -0.35), axis="y", mat=mat, seg=10)
    p.cyl(0.055, 0.07, (0.31, -0.2, -0.35), axis="y", mat="black", seg=12)
    p.box((0.3, 0.26, 0.05), (0, 0, 0.46), mat="steel_dark", bevel=0.012)
    p.vents((0.24, 0.5), 5, (0.485, 0.03, 0), mat="black")


@model("piece_toolbox", ground=False)
@posed(0, 0, 14)
def toolbox(p):
    p.box((0.96, 0.48, 0.36), (0, 0, -0.16), mat="red", bevel=0.025)
    p.hull([(x, y, z) for x in (-0.49, 0.49) for y, z in ((-0.25, 0.04), (0.25, 0.04), (-0.25, 0.12), (0.25, 0.12), (-0.1, 0.27), (0.1, 0.27))], mat="red", bevel=0.022)
    p.box((0.98, 0.5, 0.035), (0, 0, 0.03), mat="black", bevel=0)
    p.pipe([(-0.2, 0, 0.24), (-0.2, 0, 0.35), (-0.13, 0, 0.4), (0.13, 0, 0.4), (0.2, 0, 0.35), (0.2, 0, 0.24)], 0.034, "steel_dark", smooth=2)
    p.rod((-0.11, 0, 0.4), (0.11, 0, 0.4), 0.052, "black", seg=10)
    for x in (-0.29, 0.29):
        p.box((0.12, 0.05, 0.17), (x, -0.255, 0.02), mat="chrome", bevel=0.014)
        p.box((0.07, 0.05, 0.05), (x, -0.275, 0.05), mat="steel_dark", bevel=0.008)
    for x in (-0.47, 0.47):
        for y in (-0.23, 0.23):
            p.box((0.09, 0.09, 0.09), (x, y, -0.31), mat="steel", bevel=0.014)
    # The right spanner, for once, painted on the front.
    p.beam((-0.13, -0.245, -0.25), (0.13, -0.245, -0.11), (0.05, 0.03), "white", 0, roll=90)
    for s in (-1, 1):
        p.cyl(0.062, 0.03, (s * 0.145, -0.245, -0.18 + s * 0.078), axis="y", mat="white", seg=6, bevel=0)
        p.cyl(0.03, 0.035, (s * 0.165, -0.245, -0.18 + s * 0.088), axis="y", mat="red", seg=6, bevel=0)


# ---- Tyres ----

def tyre(p, r, wide, soft, rim, mat="rubber", hub="steel", seg=28, cap="steel_dark", studs=5):
    """A tyre that faces -Y, and its wheel. `soft` is how round its shoulders are, and `rim` is how big the wheel is."""
    half = wide / 2
    turn = [math.radians(a) for a in (0, 30, 60, 90)]
    edge = [(r - soft + math.sin(a) * soft, half - soft + math.cos(a) * soft) for a in turn]
    p.lathe([(rim, -half * 0.8)] + [(x, -z) for x, z in edge] + edge[::-1] + [(rim, half * 0.8)], axis="-y", mat=mat, seg=seg)
    p.cyl(rim * 1.01, wide * 0.66, axis="y", mat="dark", seg=seg, bevel=0)
    if hub:
        p.ring(rim * 0.98, rim * 0.08 + 0.008, (0, -half * 0.8, 0), axis="y", mat=hub, seg=seg, sides=6)
        p.lathe([(rim, half * 0.5), (rim, half * 0.74), (rim * 0.86, half * 0.74), (rim * 0.62, half * 0.42), (0, half * 0.42)], axis="-y", mat=hub, seg=seg)
        p.cyl(rim * 0.3, half * 0.5, (0, -half * 0.55, 0), axis="y", mat=cap, seg=12)
        for (x, z, _), a in ring_of(studs, rim * 0.52, 90):
            p.bolt(rim * 0.1, 0.05, (x, -half * 0.46, z), "-y", cap)


@model("piece_balloon_tyres", ground=False)
@posed(-6, 0, 14)
def balloon_tyres(p):
    # All tyre and hardly any wheel, blown up until it shines, with a plaster on.
    p.ring(0.325, 0.175, axis="y", mat="gunmetal", seg=30, sides=14, squash=1.75)
    p.cyl(0.21, 0.4, axis="y", mat="dark", seg=20, bevel=0)
    p.ring(0.19, 0.03, (0, -0.2, 0), axis="y", mat="yellow", seg=22, sides=6)
    p.lathe([(0.19, 0.2), (0.12, 0.15), (0, 0.15)], axis="-y", mat="yellow", seg=20)
    p.cyl(0.055, 0.1, (0, -0.16, 0), axis="y", mat="steel_dark", seg=10)
    for (x, z, _), a in ring_of(5, 0.105, 90):
        p.bolt(0.022, 0.04, (x, -0.165, z), "-y", "steel_dark")
    for turn in (35, -55):
        put(p, lambda q: q.box((0.23, 0.035, 0.08), (0, 0, 0), (0, turn, 0), "cream", 0.01), (-0.21, -0.315, 0.23), (-8, 0, -5))


@model("piece_road_slicks", ground=False)
@posed(-4, 0, 18)
def road_slicks(p):
    # Wide, square and bald, on a big bright wheel.
    tyre(p, 0.5, 0.46, 0.05, 0.33, hub=None)
    p.ring(0.425, 0.016, (0, -0.215, 0), axis="y", mat="yellow", seg=30, sides=5)
    p.lathe([(0.33, 0.1), (0.33, 0.19), (0.3, 0.2), (0.285, 0.1)], axis="-y", mat="chrome", seg=28)
    for i in range(5):
        put(p, lambda q: q.box((0.09, 0.05, 0.27), (0, -0.13, 0.17), mat="chrome", taper=(1.5, 1), bevel=0.014), turn=(0, i * 72, 0))
    p.cyl(0.085, 0.12, (0, -0.14, 0), axis="y", mat="red", seg=14)


@model("piece_solid_tyres", ground=False)
@posed(-4, 0, 18)
def solid_tyres(p):
    # One grey lump. It's been left standing, and it's gone flat after all.
    tyre(p, 0.5, 0.38, 0.09, 0.2, mat="slate", hub="steel_dark", seg=26, cap="rust", studs=4)
    p.verts = [Vector((v.x, v.y, max(v.z, -0.41 + 0.12 * v.x))) for v in p.verts]
    for x, z, turn, long in ((-0.31, 0.16, 30, 0.2), (-0.24, 0.24, -35, 0.12), (0.3, -0.17, 60, 0.19), (0.2, 0.31, 10, 0.15), (-0.27, -0.22, -50, 0.13)):
        p.box((long, 0.02, 0.028), (x, -0.187, z), (0, turn, 0), "dark", 0)


@model("piece_mud_tyres", ground=False)
@posed(-4, 0, 22)
def mud_tyres(p):
    # Lugs like a tractor's, and the field still stuck in them.
    tyre(p, 0.43, 0.44, 0.08, 0.23, hub="rust", cap="iron", seg=22)
    for i in range(12):
        for s in (-1, 1):
            a = 30 * (i + (0.5 if s > 0 else 0))
            put(p, lambda q: q.box((0.085, 0.28, 0.13), (0, s * 0.12, 0.445), (0, 0, s * 32), "bark" if (i * 5 + s) % 7 > 1 else "earth", 0.016, (0.75, 1)), turn=(0, a, 0))


@model("piece_spiked_tyres", ground=False)
@posed(-4, 0, 18)
def spiked_tyres(p):
    tyre(p, 0.4, 0.4, 0.07, 0.23, hub="steel_dark", cap="steel")
    for i in range(14):
        a = 360 / 14 * i
        put(p, lambda q: [spike(q, (0, y, 0.38), "z", 0.045, 0.14, "chrome", 6) for y in ((-0.13, 0.13) if i % 2 else (0,))], turn=(0, a, 0))
    for i in range(9):
        put(p, lambda q: spike(q, (0, -0.19, 0.325), (0, -1, 0.35), 0.036, 0.09, "chrome", 6), turn=(0, i * 40, 0))


@model("piece_paddle_tyres", ground=False)
@posed(-4, 0, 22)
def paddle_tyres(p):
    # A drum with scoops all the way round, like a river boat's.
    p.cyl(0.31, 0.4, axis="y", mat="steel_dark", seg=22)
    for y in (-0.2, 0.2):
        p.ring(0.3, 0.03, (0, y, 0), axis="y", mat="steel", seg=22, sides=6)
    scoop = [(-0.05, 0.27), (-0.045, 0.37), (-0.005, 0.45), (0.07, 0.5), (0.085, 0.465), (0.035, 0.42), (0.01, 0.36), (0.02, 0.27)]
    for i in range(9):
        put(p, lambda q: q.slab(scoop, 0.46, plane="xz", mat="steel", bevel=0.01), turn=(0, i * 40, 0))
    p.lathe([(0.22, 0.19), (0.22, 0.225), (0.18, 0.225), (0.14, 0.205), (0, 0.205)], axis="-y", mat="gunmetal", seg=20)
    p.cyl(0.07, 0.1, (0, -0.22, 0), axis="y", mat="steel", seg=12)
    for (x, z, _), a in ring_of(5, 0.13, 90):
        p.bolt(0.026, 0.04, (x, -0.215, z), "-y", "chrome")


# ---- Tracks and chains ----

def around(a, r, count):
    """Spots round a long loop that faces -Y, clockwise from the top left: where each is, and the turn that lays a link
    there with X along the loop and Z outwards. `a` is half the straight, and `r` is the bend."""
    out, whole = [], 4 * a + math.tau * r
    for i in range(count):
        s = whole * i / count
        if s < 2 * a:
            x, z, turn = -a + s, r, 0.0
        elif s < 2 * a + math.pi * r:
            turn = (s - 2 * a) / r
            x, z = a + math.sin(turn) * r, math.cos(turn) * r
        elif s < 4 * a + math.pi * r:
            x, z, turn = a - (s - 2 * a - math.pi * r), -r, math.pi
        else:
            turn = math.pi + (s - 4 * a - math.pi * r) / r
            x, z = -a + math.sin(turn) * r, math.cos(turn) * r
        out.append(((x, 0, z), (0, math.degrees(turn), 0)))
    return out


def tracks(p, link, count=16, a=0.29, r=0.2, wide=0.36, wheel="steel_dark", hub="steel"):
    """A loop of track round two wheels. `link` makes one link, with its inside at z 0."""
    for at, turn in around(a, r, count):
        put(p, link, at, turn)
    p.box((2 * a, wide * 0.5, r * 1.3), mat="dark", bevel=0)
    for x in (-a, a):
        p.cyl(r * 0.97, wide * 0.84, (x, 0, 0), axis="y", mat=wheel, seg=18)
        p.lathe([(r * 0.72, 0), (r * 0.68, 0.02), (r * 0.5, 0.02), (r * 0.44, 0), (0, 0)], (x, -wide * 0.42, 0), axis="-y", mat=hub, seg=16)
        p.cyl(r * 0.24, 0.05, (x, -wide * 0.44, 0), axis="y", mat=hub, seg=10)


@model("piece_steel_links", ground=False)
@posed(0, 0, 12)
def steel_links(p):
    def link(q):
        q.box((0.125, 0.4, 0.05), (0, 0, 0.025), mat="steel", bevel=0.01)
        q.box((0.04, 0.38, 0.05), (0, 0, 0.07), mat="steel_dark", bevel=0.01)
        q.box((0.07, 0.07, 0.06), (0.07, -0.13, 0.03), mat="steel_dark", bevel=0)
    tracks(p, link, 17, wide=0.4, hub="iron")


@model("piece_rubber_links", ground=False)
@posed(0, 0, 12)
def rubber_links(p):
    # One smooth black band with fat soft blocks on it, and bright wheels.
    def link(q):
        q.box((0.17, 0.38, 0.05), (0, 0, 0.022), mat="rubber", bevel=0)
        q.box((0.1, 0.4, 0.07), (0, 0, 0.06), mat="rubber", bevel=0.022)
    tracks(p, link, 15, wide=0.38, wheel="steel", hub="yellow")


@model("piece_sawtooth_links", ground=False)
@posed(0, 0, 12)
def sawtooth_links(p):
    def link(q):
        q.box((0.13, 0.38, 0.045), (0, 0, 0.02), mat="steel_dark", bevel=0.008)
        for y in (-0.1, 0.1):
            q.slab([(-0.07, 0.03), (0.06, 0.03), (0.075, 0.15)], 0.17, (0, y, 0), plane="xz", mat="chrome", bevel=0.007)
    tracks(p, link, 16, a=0.27, r=0.17, wide=0.38, hub="rust")


@model("piece_spiked_links", ground=False)
@posed(0, 0, 12)
def spiked_links(p):
    spots = iter(range(99))

    def link(q):
        q.box((0.13, 0.38, 0.06), (0, 0, 0.025), mat="gunmetal", bevel=0.012)
        for y in ((-0.13, 0.13) if next(spots) % 2 else (-0.02,)):
            spike(q, (0, y, 0.05), "z", 0.05, 0.19, "chrome", 6)
    tracks(p, link, 16, a=0.27, r=0.16, wide=0.38, hub="steel")


@model("piece_swamp_links", ground=False)
@posed(0, 0, 12)
def swamp_links(p):
    # Hollow boxes, with cork showing at the ends.
    def link(q):
        q.box((0.13, 0.5, 0.13), (0, 0, 0.05), mat="wood", bevel=0.02, taper=(1.12, 1))
        q.box((0.09, 0.53, 0.085), (0, 0, 0.055), mat="cardboard", bevel=0.01)
    tracks(p, link, 14, a=0.27, r=0.19, wide=0.48, hub="rust")


@model("piece_wide_links", ground=False)
@posed(0, 0, 0)
def wide_links(p):
    # Twice as wide as anybody else's.
    def link(q):
        q.box((0.145, 0.84, 0.05), (0, 0, 0.025), mat="chrome", bevel=0.012)
        q.box((0.05, 0.8, 0.035), (0, 0, 0.06), mat="steel", bevel=0.008)
    tracks(p, link, 14, a=0.24, r=0.19, wide=0.82, hub="iron")


@model("piece_carbide_chain", ground=False)
@posed(-10, -36, 34)
def carbide_chain(p):
    # A chainsaw's chain, with a gold tip to every other tooth.
    for i, (at, turn) in enumerate(around(0.35, 0.17, 18)):
        def link(q):
            plate = [(-0.09, -0.03), (-0.06, -0.058), (0.06, -0.058), (0.09, -0.03), (0.09, 0.03), (0.06, 0.058), (-0.06, 0.058), (-0.09, 0.03)]
            q.slab(plate, 0.15 if i % 2 else 0.08, plane="xz", mat="steel" if i % 2 else "steel_dark", bevel=0.01 if i % 2 else 0)
            if i % 2:
                for x in (-0.05, 0.05):
                    q.cyl(0.026, 0.18, (x, 0, -0.005), axis="y", mat="chrome", seg=6, bevel=0)
                q.slab([(-0.075, 0.04), (0.05, 0.04), (0.085, 0.14), (0.02, 0.12)], 0.12, plane="xz", mat="steel", bevel=0.01)
                q.box((0.055, 0.14, 0.055), (0.065, 0, 0.125), (0, 20, 0), "gold", 0.008)
        put(p, link, at, turn)


@model("piece_ripper_chain", ground=False)
@posed(-10, -36, 34)
def ripper_chain(p):
    # Great hooked teeth, some of them bent, and some of them gone.
    luck = random.Random(12)
    for i, (at, turn) in enumerate(around(0.33, 0.17, 14)):
        def link(q):
            lean = luck.uniform(-7, 7)
            q.box((0.17, 0.09 if i % 2 else 0.16, 0.085), (0, 0, 0), (0, lean, 0), "rust" if i % 4 == 0 else "steel_dark", 0.014)
            q.cyl(0.03, 0.19, (0.07, 0, 0), axis="y", mat="steel", seg=8, bevel=0)
            if i not in (3, 6, 7, 11):
                tall = luck.uniform(0.85, 1.25)
                q.slab([(-0.075, 0.03), (0.055, 0.03), (0.06, 0.09 * tall), (0.125, 0.19 * tall), (0.01, 0.15 * tall), (-0.055, 0.09 * tall)], 0.085, (0, luck.uniform(-0.03, 0.03), 0), (luck.uniform(-16, 16), lean, 0), "xz", "steel" if i % 3 else "rust", 0.01)
        put(p, link, at, turn)


# ---- Feet ----

def ankle(p, at, r=0.12, high=0.3, mat="steel"):
    """The end of a leg, for something to be bolted on to."""
    x, y, z = at
    p.cyl(r, high, (x, y, z + high / 2), mat=mat, seg=18)
    p.cyl(r * 1.2, 0.06, (x, y, z + high - 0.03), mat="steel_dark", seg=18)
    p.cyl(r * 0.6, 0.04, (x, y, z + high + 0.01), mat="dark", seg=12, bevel=0)


@model("piece_bog_shoes", ground=False)
@posed(-34, -14, 34)
def bog_shoes(p):
    # A snow shoe: a bent wooden hoop, string across it, and somewhere to put a foot.
    hoop = [(0.5, 0), (0.42, 0.17), (0.2, 0.25), (-0.08, 0.21), (-0.32, 0.09), (-0.5, 0.025), (-0.5, -0.025), (-0.32, -0.09), (-0.08, -0.21), (0.2, -0.25), (0.42, -0.17)]
    p.pipe([(x, 0, z) for x, z in hoop], 0.034, "wood", 8, 3, True)

    def reach(x):
        return next((za + (zb - za) * (x - xa) / (xb - xa) for (xa, za), (xb, zb) in zip(hoop, hoop[1:]) if xb <= x <= xa and za >= 0), 0)
    for i in range(9):
        x = -0.3 + i * 0.09
        p.box((0.02, 0.022, 2 * reach(x)), (x, 0, 0), mat="rope", bevel=0)
    for z in (-0.15, -0.075, 0, 0.075, 0.15):
        inside = [x / 50 for x in range(-24, 25) if reach(x / 50) > abs(z)]
        p.box((inside[-1] - inside[0], 0.026, 0.02), ((inside[0] + inside[-1]) / 2, 0, z), mat="rope", bevel=0)
    for x in (-0.13, 0.27):
        p.box((0.06, 0.06, 2 * reach(x)), (x, 0, 0), mat="wood_dark", bevel=0.012)
    p.box((0.34, 0.05, 0.16), (0.07, -0.03, 0), mat="leather", bevel=0.014)
    for x in (0.0, 0.15):
        p.pipe([(x, -0.03, -0.1), (x, -0.13, -0.06), (x, -0.13, 0.06), (x, -0.03, 0.1)], 0.03, "red", 6, 3)
    p.box((0.16, 0.05, 0.07), (-0.52, 0, 0), mat="wood", bevel=0.014)


@model("piece_claws", ground=False)
@posed(0, 0, 0)
def claws(p):
    ankle(p, (0.05, 0.08, 0.14), 0.16, 0.28)
    p.box((0.42, 0.42, 0.22), (0.04, 0.06, 0.07), mat="steel_dark", taper=(0.75, 0.75), bevel=0.035)
    for a, long in ((-86, 1.0), (-45, 1.1), (-4, 1.0), (135, 0.75)):
        def toe(q):
            q.beam((0.1, 0, 0.07), (0.32 * long, 0, 0.13), (0.19, 0.17), "steel")
            q.cyl(0.115, 0.21, (0.34 * long, 0, 0.11), axis="y", mat="paint", seg=14)
            q.pipe([(0.33 * long, 0, 0.12), (0.5 * long, 0, 0.11), (0.64 * long, 0, 0.0), (0.7 * long, 0, -0.2)], 0.105, "chrome", 9, 3, r2=0.01)
        put(p, toe, (0.04, 0.06, 0), (0, 0, a))


@model("piece_magnet_feet", ground=False)
@posed(0, 0, 0)
def magnet_feet(p):
    # A great horseshoe, lying down, with a leg on the bend of it.
    def shoe(out, inner, far, high, mat, start=None, bevel=0.03):
        arc = [math.radians(a) for a in range(0, 181, 20)]
        if start is None:
            line = [(math.cos(a) * out, math.sin(a) * out) for a in arc] + [(-out, far), (-inner, far)] + [(-math.cos(a) * inner, math.sin(a) * inner) for a in arc] + [(inner, far), (out, far)]
            p.slab(line, high, plane="xy", mat=mat, bevel=bevel)
        else:
            both(lambda s: p.box((out - inner + 0.02, far, high + 0.02), (s * (out + inner) / 2, start, 0), mat=mat, bevel=bevel))
    shoe(0.4, 0.17, -0.3, 0.24, "gunmetal")
    shoe(0.4, 0.17, 0.17, 0.24, "chrome", -0.37)
    ankle(p, (0, 0.28, 0.1), 0.115, 0.34)
    p.box((0.3, 0.26, 0.07), (0, 0.27, 0.13), mat="steel_dark", bevel=0.02)
    bolts(p, [(x, y, 0.17) for x in (-0.11, 0.11) for y in (0.18, 0.36)], 0.028, 0.03, "z")


@model("piece_pads", ground=False)
@posed(0, 0, 0)
def pads(p):
    # A fat round cushion off a sofa, with a steel plate on top to bolt it on by.
    p.lathe([(0, -0.26), (0.36, -0.26), (0.46, -0.22), (0.5, -0.13), (0.5, -0.05), (0.45, 0.04), (0.36, 0.09), (0, 0.09)], mat="cloth_blue", seg=26)
    for z in (-0.19, 0.0):
        p.ring(0.485, 0.022, (0, 0, z), mat="slate", seg=26, sides=4)
    p.lathe([(0, 0.05), (0.35, 0.05), (0.35, 0.12), (0.31, 0.15), (0, 0.15)], mat="steel", seg=24, bevel=0.01)
    p.lathe([(0, 0.14), (0.17, 0.14), (0.17, 0.25), (0.11, 0.25), (0.11, 0.17), (0, 0.17)], mat="steel_dark", seg=16, bevel=0.008)
    for (x, y, _), a in ring_of(8, 0.25, 22):
        p.bolt(0.034, 0.035, (x, y, 0.16), "z", "steel_dark")
    for (x, y, z), a in ring_of(10, 0.495, 9, -0.095):       # Buttons.
        p.cyl(0.035, 0.03, (x, y, z), axis=(x, y, 0), mat="slate", seg=8, bevel=0)


@model("piece_spikes", ground=False)
@posed(0, 0, 0)
def spikes(p):
    # A tent peg for a giant, and three little ones round it.
    way = (-0.06, -0.8, -0.56)
    ankle(p, (0.04, 0.12, 0.14), 0.15, 0.28)
    p.box((0.38, 0.4, 0.28), (0.04, 0.1, 0.05), mat="steel_dark", taper=(0.8, 0.8), bevel=0.035)
    p.lathe([(0, 0), (0.18, 0), (0.2, 0.05), (0.165, 0.16), (0.09, 0.42), (0.014, 0.68), (0, 0.69)], (0.03, 0.0, 0.04), axis=way, mat="chrome", seg=18)
    p.lathe([(0.17, 0.02), (0.215, 0.03), (0.215, 0.11), (0.17, 0.12)], (0.03, 0.0, 0.04), axis=way, mat="rust", seg=18)
    for at, aim in (((-0.08, 0.12, 0.02), (-0.8, 0.1, -0.55)), ((0.18, 0.12, 0.02), (0.8, 0.1, -0.55)), ((0.04, 0.24, 0.06), (0, 0.9, -0.3))):
        p.lathe([(0, 0), (0.105, 0), (0.105, 0.07), (0.012, 0.37), (0, 0.38)], at, axis=aim, mat="chrome", seg=12)


@model("piece_spring_heels", ground=False)
@posed(0, 0, 0)
def spring_heels(p):
    p.lathe([(0, -0.5), (0.31, -0.5), (0.34, -0.47), (0.34, -0.42), (0.28, -0.37), (0.14, -0.33), (0, -0.33)], mat="steel", seg=28)
    p.cyl(0.35, 0.06, (0, 0, -0.5), mat="rubber", seg=28)
    p.cyl(0.075, 0.6, (0, 0, -0.05), mat="steel_dark", seg=12)
    p.coil((0, 0, -0.37), (0, 0, 0.27), 0.165, 4.5, 0.042, "chrome", 7)
    p.cyl(0.23, 0.07, (0, 0, 0.29), mat="red", seg=22)
    ankle(p, (0, 0, 0.3), 0.16, 0.2)
    bolts(p, [(x, y, -0.395) for (x, y, _), a in ring_of(6, 0.27, 0)], 0.03, 0.04, "z", "steel_dark")
