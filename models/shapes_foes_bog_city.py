"""Enemies of Bad Water and Rush Hour."""
import math
import random

from mathutils import Euler, Matrix, Vector

from kit import both, model, ring_of, stride
from shapes_foes_a import bead, crawler, grille, sweep
from shapes_foes_b import Spine, arc, scuttle, sheet, studs, tyre


# ---- Shapes that only these need ----

def hop(part, by):
    """Turns a part one way and back in every hop. The body goes up in time with it if it `bobs` by less than nothing."""
    part.swings("y", by, 0.0, "lift")
    part.swings("y", by, 0.5, "lift")


def warts(p, skin, spots, mat, grow=0.0):
    """Lumps on a Spine, each (t, angle, radius)."""
    for t, a, r in spots:
        at = skin.spot(t, a, grow)
        x, z = skin.at(t)[:2]
        p.lathe([(r, -r * 0.3), (r * 0.78, r * 0.4), (0, r * 0.72)], at, axis=(at.x - x, at.y, at.z - z), mat=mat, seg=7)


def drip(p, at, long, r=0.012):
    """A string of acid with a drop on the end."""
    x, y, z = at
    p.pipe([(x, y, z + r), (x + r * 0.4, y, z - long * 0.5), (x, y, z - long)], r, "acid", 5, 2, r2=r * 0.55)
    bead(p, r * 1.2, (x, y, z - long), "acid", (1, 1, 1.4), seg=6, rows=5)


def tear(p, skin, t, a, long, wide, mat, rim, luck, grow=0.004):
    """A hole in the skin of a Spine, with a riveted plate showing through."""
    line = []
    for i in range(10):
        b, out = math.tau * i / 10, 0.78 + luck.random() * 0.4
        line.append((t + math.sin(b) * long * out, a + math.cos(b) * wide * out))
    points = [skin.spot(*q, grow) for q in line] + [skin.spot(t, a, grow + 0.004)]
    p._solid(points, [(i, (i + 1) % 10, 10) for i in range(10)], (0, 0, 0), (0, 0, 0), mat, 0)
    p.pipe([skin.spot(*q, grow) for q in line], 0.011, rim, 6, 1, closed=True)
    x, z = skin.at(t)[:2]
    for q, w in ((0, -0.5), (0, 0.5), (0.5, 0), (-0.5, 0)):
        at = skin.spot(t + q * long, a + w * wide, grow + 0.003)
        studs(p, [at], 0.013, (at.x - x, at.y, at.z - z), "steel")


def mouth(p, skin, t0, corner, front, r, lip, drops):
    """A wide mouth right round the front of a Spine, full of acid. `corner` and `front` are how far below its middle it
    is there, in degrees. `drops` are (side, t, length)."""
    end = len(skin.stations) - 1.25

    def path(tilt, grow, start=t0):
        left = []
        for i in range(8):
            f = i / 7
            left.append((start + (end - start) * f, corner + (front - corner) * f ** 0.6 + tilt))
        return [skin.spot(t, -a, grow) for t, a in left] + [skin.spot(t, 180 + a, grow) for t, a in reversed(left)]
    p.pipe(path(0, 0.0), r, "acid", 6, 1)
    p.pipe(path(-6.5, 0.002, t0 - 0.12), r * 1.35, lip, 7, 1)
    p.pipe(path(7, -0.004, t0 + 0.05), r * 1.2, lip, 7, 1)
    for s, t, long in drops:
        a = corner + (front - corner) * ((t - t0) / (end - t0)) ** 0.6
        at = skin.spot(t, -a if s > 0 else 180 + a, r * 1.1)
        drip(p, at, long, r * 0.95)


def webbed(foot, down, long, r, mat, web, turn=0, spread=30, at=(0, 0)):
    """Three toes and the skin between them, flat on the ground, which is `down` below."""
    x, y = at
    tips = []
    for a in (-spread, 0, spread):
        w = math.radians(a + turn)
        far = long * (1 if a else 1.12)
        tip = (x + math.cos(w) * far, y + math.sin(w) * far, r * 0.75 - down)
        tips.append(tip)
        foot.rod((x, y, r * 1.3 - down), tip, r, mat, r2=r * 0.72, seg=7)
        bead(foot, r * 1.15, tip, web, (1.15, 1, 0.65), seg=7, rows=4)

    def far(tip, f):
        return x + (tip[0] - x) * f, y + (tip[1] - y) * f
    line = [(x - r, y)]
    for i, tip in enumerate(tips):
        line.append(far(tip, 0.86))
        if i < 2:
            line.append(far([(p + q) / 2 for p, q in zip(tip, tips[i + 1])], 0.72))
    foot.slab(line, r * 0.6, (0, 0, r * 0.5 - down), mat=web, bevel=0)


def limbs(body, name, s, a, b, c):
    """The three parts of a leg: its hip at a, its knee at b and its foot at c, all as they are on the left. Gives back
    the way from each to the next as well."""
    a, b, c = (Vector((p[0], p[1] * s, p[2])) for p in (a, b, c))
    name += "_left" if s > 0 else "_right"
    hip = body.part("hip_" + name, a)
    knee = hip.part("knee_" + name, b - a)
    foot = knee.part("foot_" + name, c - b)
    return hip, knee, foot, b - a, c - b


def balloon(outline, lobes, puff):
    """The skin of a balloon made of strips: a function from the angle, in degrees, and how far up it is, from 0 to 1."""
    def at(a, f, grow=0.0):
        t = f * (len(outline) - 1)
        i = min(int(t), len(outline) - 2)
        f = t - i
        o, p, q, u = outline[max(i - 1, 0)], outline[i], outline[i + 1], outline[min(i + 2, len(outline) - 1)]
        r, z = (0.5 * (2 * k + (l - j) * f + (2 * j - 5 * k + 4 * l - n) * f * f + (3 * k - j - 3 * l + n) * f ** 3) for j, k, l, n in zip(o, p, q, u))
        r = max(r, 0.0) * (1 - puff + puff * abs(math.sin(math.radians(a * lobes / 2))) ** 0.6)
        r = r + grow if r > 0.01 else r
        return Vector((math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, z))
    return at


def wire(p, wide, high, at, turn=0, tilt=0, across=5, up=3, mat="steel_dark"):
    """Wire netting over a window that faces +X."""
    def put(q):
        for i in range(across):
            q.box((0.006, 0.006, high), (0, wide * (i / (across - 1) - 0.5), 0), mat=mat, bevel=0)
        for i in range(up):
            q.box((0.007, wide + 0.006, 0.006), (0.002, 0, high * (i / (up - 1) - 0.5)), mat=mat, bevel=0)
    spare(p, put, at, (0, tilt, turn))


def spare(p, make, at, turn=(0, 0, 0)):
    """Puts something down turned, that's made facing +X."""
    p._placed(make, Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4())


def lamp(p, at, r, axis="x", rim="iron", glow="glow_red", deep=None):
    """The same as `eye`, with half the triangles."""
    deep = deep or r * 0.8
    way = Vector({"x": (1, 0, 0), "-x": (-1, 0, 0)}[axis] if isinstance(axis, str) else axis).normalized()
    p.lathe([(0, -deep / 2), (r * 1.3, -deep / 2), (r * 1.4, deep / 2), (r * 1.2, deep / 2 + r * 0.25), (r, deep / 2)], at, axis=way, mat=rim, seg=14)
    p.lathe([(r * 1.02, 0), (r * 0.72, r * 0.36), (0, r * 0.5)], Vector(at) + way * deep * 0.5, axis=way, mat=glow, seg=14)


def tail_lamp(p, at, r):
    """A little red lamp that faces backwards."""
    p.lathe([(r * 1.3, -r), (r * 1.3, r * 0.3), (r * 0.9, r * 0.3)], at, axis="-x", mat="iron", seg=9)
    p.lathe([(r, r * 0.2), (r * 0.7, r * 0.75), (0, r)], at, axis="-x", mat="glow_red", seg=9)


def beacon(p, name, at, r, high, glow, per_second=0.9):
    """A flashing lamp: it's always lit, and a shade goes round it."""
    x, y, z = at
    p.cyl(r * 1.2, high * 0.25, (x, y, z + high * 0.1), mat="iron", seg=12, bevel=0)
    p.lathe([(r * 0.86, 0), (r * 0.8, high * 0.6), (r * 0.5, high * 0.86), (0, high * 0.9)], (x, y, z + high * 0.18), mat=glow, seg=10)
    shade = p.part(name, (x, y, z + high * 0.2))
    shade.spins("z", per_second)
    arc(shade, [(r, 0), (r * 0.94, high * 0.62), (r * 0.6, high * 0.95)], 0, 130, r * 0.12, mat="dark", steps=5, bevel=0)


# ---- Bad Water ----

@model("foe_bog_toad")
def bog_toad(m):
    # A fat toad with the works showing where its skin has worn through. It hops, with both back legs at once.
    body = m.part("body")
    body.bobs(-0.165)
    hop(body, -8)
    skin = Spine([(-0.37, 0.14, 0.03, 0.03), (-0.34, 0.16, 0.13, 0.09), (-0.22, 0.215, 0.215, 0.16), (-0.06, 0.28, 0.25, 0.2), (0.08, 0.345, 0.24, 0.185),
                  (0.2, 0.395, 0.23, 0.15), (0.3, 0.405, 0.19, 0.11), (0.365, 0.4, 0.12, 0.07), (0.39, 0.395, 0.03, 0.02)])
    skin.fill(body, "toad", 21, 3)
    luck = random.Random(11)
    # Darker down the middle of its back, and purple underneath.
    skin.plate(body, 1.0, 4.6, lambda f: 74 - 12 * math.sin(f * 9), lambda f: 106 + 12 * math.sin(f * 9), "toad_dark", 0.006, 0.02, 12, 4)
    skin.plate(body, 0.6, 4.6, 200, 340, "bog_purple", 0.006, 0.02, 7, 8)
    body.ball(0.165, (0.2, 0, 0.265), mat="bog_purple", squash=(1.02, 1.2, 0.82), seg=18)
    lumps = []
    while len(lumps) < 42:
        t, a, r = 0.9 + luck.random() * 4.6, 5 + luck.random() * 170, 0.012 + luck.random() ** 2 * 0.022
        if all(math.hypot((t - u) * 0.13, math.radians(a - b) * 0.22) > (r + q) * 1.05 for u, b, q in lumps):
            lumps.append((t, a, r))
    warts(body, skin, lumps[::2], "toad")
    warts(body, skin, lumps[1::2], "toad_dark")
    tear(body, skin, 2.1, 135, 0.6, 26, "rust", "toad_dark", luck)
    tear(body, skin, 3.3, 24, 0.5, 22, "rust", "toad_dark", luck)
    tear(body, skin, 1.4, 62, 0.4, 22, "rust", "toad_dark", luck)
    mouth(body, skin, 4.5, 2, 24, 0.0125, "toad_dark", ((1, 5.3, 0.1), (1, 6.6, 0.16), (-1, 6.4, 0.07), (-1, 5.7, 0.17), (-1, 5.0, 0.06)))

    def face(s):
        socket = Vector((0.205, s * 0.135, 0.545))
        look = Vector((0.66, s * 0.66, 0.16)).normalized()
        body.ball(0.082, socket, mat="toad", seg=11)
        body.cyl(0.064, 0.05, socket + look * 0.048, axis=look, mat="iron", seg=14, bevel=0)
        body.ball(0.056, socket + look * 0.05, mat="glow_red", seg=12)
        bead(body, 0.02, socket + look * 0.098, "black", (0.9, 1.5, 0.7), (0, 0, s * 45), seg=8)
        body.dome(0.088, socket + Vector((0, 0, 0.014)), (s * -16, 14, 0), "toad_dark", (1, 1, 0.9), 14)
        bead(body, 0.013, skin.spot(7.2, 90 - s * 38, -0.002), "black", seg=6, rows=4)
        # Behind, folded up tight.
        hip, knee, foot, thigh, shin = limbs(body, "back", s, (-0.18, 0.17, 0.2), (0.02, 0.31, 0.205), (-0.17, 0.335, 0.055))
        sweep(hip, [(-0.05, 0, 0, 0.07), tuple(thigh * 0.4) + (0.1,), tuple(thigh * 0.8) + (0.074,), tuple(thigh) + (0.05,)], "toad", seg=11, smooth=2)
        for x, y, z, r in ((0.03, 0.12, 0.06, 0.02), (0.09, 0.14, 0.055, 0.015), (-0.02, 0.095, 0.045, 0.014), (0.07, 0.15, 0.0, 0.016)):
            bead(hip, r * 1.3, (x, s * y, z), "toad_dark", seg=7, rows=4)
        knee.cyl(0.05, 0.085, axis="y", mat="iron", seg=14)
        knee.cyl(0.022, 0.1, axis="y", mat="steel", seg=6, bevel=0)
        knee.limb((0, 0, 0), shin, 0.043, "toad_dark", r2=0.03, seg=9)
        knee.rod(Vector((-0.01, s * 0.035, -0.045)), shin + Vector((0.03, s * 0.03, 0.004)), 0.0105, "chrome", seg=7)
        foot.cyl(0.036, 0.07, axis="y", mat="iron", seg=11)
        foot.limb((-0.01, 0, -0.01), (0.13, s * 0.02, -0.024), 0.031, "toad", r2=0.024, seg=9)
        webbed(foot, 0.055, 0.115, 0.018, "toad", "toad_dark", s * 10, 27, (0.12, s * 0.018))
        hop(hip, 32)
        hop(knee, 12)
        hop(foot, 16)
        # In front, elbows out.
        arm, elbow, hand, upper, fore = limbs(body, "front", s, (0.13, 0.19, 0.265), (0.075, 0.315, 0.165), (0.17, 0.33, 0.045))
        arm.limb((0, 0, 0), upper, 0.058, "toad", r2=0.042, seg=9)
        elbow.cyl(0.043, 0.075, axis="y", mat="iron", seg=12)
        elbow.cyl(0.019, 0.088, axis="y", mat="steel", seg=6, bevel=0)
        elbow.limb((0, 0, 0), fore, 0.039, "toad_dark", r2=0.028, seg=8)
        hand.ball(0.031, mat="iron", seg=9)
        webbed(hand, 0.045, 0.1, 0.0165, "toad", "toad_dark", s * 18, 36)
        hop(arm, -38)
        hop(elbow, 10)
        hop(hand, 20)
    both(face)
    m.joint("muzzle", (0.4, 0, 0.39), on=body)


@model("foe_tadpole")
def tadpole(m):
    # Mostly head. It has its first two legs, and a learner's plate.
    body = m.part("body")
    body.bobs(0.006)
    skin = Spine([(-0.13, 0.155, 0.04, 0.045), (-0.08, 0.155, 0.078, 0.08), (0.0, 0.155, 0.108, 0.108), (0.08, 0.152, 0.114, 0.108), (0.145, 0.146, 0.084, 0.082), (0.175, 0.142, 0.028, 0.028)])
    skin.fill(body, "toad_dark", 20, 3)
    skin.plate(body, 0.25, 1.95, -25, 205, "toad", 0.005, 0.02, 5, 14, 0.004)
    skin.plate(body, 2.05, 4.75, lambda f: 2 + 14 * f, lambda f: 178 - 14 * f, "toad", 0.005, 0.02, 8, 12, 0.004)
    for t in (0.55, 1.75, 2.25):
        for a in (30, 60, 90, 120, 150):
            at, x, z = skin.spot(t, a, 0.004), *skin.at(t)[:2]
            studs(body, [at], 0.0085, (at.x - x, at.y, at.z - z), "iron")
    mouth(body, skin, 3.0, 24, 34, 0.0065, "toad", ((-1, 3.6, 0.032),))

    def side(s):
        at = Vector((0.1, s * 0.094, 0.182))
        lamp(body, at, 0.032, (0.42, s * 0.9, 0.12), "steel_dark", deep=0.03)
        hip, knee, foot, thigh, shin = limbs(body, "l", s, (0.02, 0.075, 0.085), (0.035, 0.115, 0.062), (0.02, 0.122, 0.022))
        hip.limb((0, 0, 0), thigh, 0.026, "toad", r2=0.02, seg=9)
        knee.cyl(0.019, 0.034, axis="y", mat="iron", seg=9)
        knee.limb((0, 0, 0), shin, 0.0165, "toad_dark", r2=0.013, seg=8)
        webbed(foot, 0.022, 0.052, 0.0095, "toad", "toad_dark", s * 14, 32)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=26, lift=30)
    both(side)
    # The tail, in three pieces that wag one after the other, with a fin along it.
    on, at = body, Vector((-0.115, 0, 0.155))
    line = [(0.0, 0.052, 0.054, 0.0), (-0.065, 0.038, 0.044, 0.014), (-0.125, 0.024, 0.031, 0.021), (-0.185, 0.005, 0.009, 0.01)]
    for i in range(3):
        on = on.part("tail_%d" % i, at)
        on.sways("z", (13, 19, 24)[i], 0.75, -0.13 * i)
        (x0, w0, h0, f0), (x1, w1, h1, f1) = line[i], line[i + 1]
        long, rise = x1 - x0, (0.008, 0.016, 0.026)[i]
        sweep(on, [(0.012, 0, 0, w0 * 0.9, h0 * 0.9), (long * 0.5, 0, rise * 0.4, (w0 + w1) / 2, (h0 + h1) / 2), (long, 0, rise, w1 * 0.94, h1 * 0.94)], "toad", seg=10, smooth=2)
        on.slab([(0.0, h0 + f0), (long * 0.5, (h0 + h1 + f0 + f1) / 2 + 0.005 + rise * 0.4), (long, h1 + f1 + rise), (long, rise - h1 - f1 * 0.7), (long * 0.5, rise * 0.4 - (h0 + h1) / 2 - (f0 + f1) * 0.35), (0, -h0 - f0 * 0.7)], 0.01, plane="xz", mat="toad_dark", bevel=0)
        # A band round each joint.
        on._shaped([(1.0, -0.007), (1.12, -0.004), (1.12, 0.004), (1.0, 0.007)], 12, (0, 0, 0), (0, 0, 0), "toad_dark", (h0 * 0.96, w0 * 0.96, 1), "x")
        at = Vector((long, 0, rise))
    # The plate, tied on with string.
    plate = body.part("plate", skin.spot(1.2, 90, 0.0), (0, -34, 0))
    plate.sways("y", 5, 0.9)
    plate.box((0.008, 0.09, 0.09), (-0.004, 0, 0.044), mat="white", bevel=0.002)
    plate.rod((-0.004, -0.02, -0.012), (-0.004, -0.02, 0.01), 0.004, "rope", seg=5)
    plate.rod((-0.004, 0.02, -0.012), (-0.004, 0.02, 0.01), 0.004, "rope", seg=5)
    for x, s in ((0.0015, 1), (-0.0095, -1)):
        plate.slab([(s * y, z) for y, z in ((-0.024, 0.076), (-0.008, 0.076), (-0.008, 0.03), (0.024, 0.03), (0.024, 0.014), (-0.024, 0.014))], 0.003, (x, 0, 0), plane="yz", mat="red", bevel=0)
    m.joint("muzzle", (0.19, 0, 0.14), on=body)


@model("foe_stinger")
def stinger(m):
    # A mosquito as big as a pony. Its behind is a glass tank of acid, and its nose is what puts it into you.
    body = m.part("body", (0.0, 0, 0.47))
    body.bobs(0.014)
    # The tank.
    tank = body.part("tank", (-0.05, 0, 0.03), (0, -5, 0))
    tank.sways("y", 2.2, 1.7)
    r, a, b = 0.108, -0.09, -0.305
    ring = [(b - math.sin(q) * r, math.cos(q) * r) for q in (1.3, 0.95, 0.6, 0.3, 0.0)] + [(a + math.sin(q) * r, math.cos(q) * r) for q in (0.0, 0.3, 0.6, 0.95, 1.3)]
    level = 0.05
    inside = []
    for x, wide in ring:
        for k in range(16):
            y, z = math.cos(math.tau * k / 16) * wide * 0.88, math.sin(math.tau * k / 16) * wide * 0.88
            inside.append((a + (x - a) * 0.97, y, min(z, level)))
    tank.hull(inside, mat="acid", bevel=0)
    tank.lathe([(0, ring[0][0] - 0.004)] + [(w, x) for x, w in ring] + [(0, ring[-1][0] + 0.004)], axis="x", mat="glass_clear", seg=18)
    for x, y, q in ((-0.14, 0.03, 0.018), (-0.2, -0.04, 0.024), (-0.26, 0.02, 0.016), (-0.3, -0.02, 0.02), (-0.1, -0.03, 0.014)):
        tank.dome(q, (x, y, level), mat="acid", seg=8)
    for x in (a, (a + b) / 2, b):
        tank.ring(r + 0.002, 0.0115, (x, 0, 0), axis="x", mat="toad", seg=20, sides=6)
    both(lambda s: tank.rod((a, s * r * 0.8, -r * 0.62), (b, s * r * 0.8, -r * 0.62), 0.009, "toad_dark", seg=6))
    tank.lathe([(0, 0), (0.075, 0), (0.088, 0.03), (0.06, 0.07), (0, 0.075)], (-0.035, 0, 0), axis="x", mat="toad", seg=16)
    tank.lathe([(0, 0), (0.05, 0), (0.05, 0.02), (0.03, 0.028), (0.026, 0.05), (0, 0.05)], (b - 0.088, 0, 0), axis="-x", mat="brass", seg=14)
    tank.ring(0.026, 0.006, (b - 0.146, 0, 0), axis="x", mat="rust", seg=12, sides=5)
    tank.rod((b - 0.13, 0, 0), (b - 0.15, 0, 0), 0.007, "steel", seg=6)
    tank.cyl(0.024, 0.03, ((a + b) / 2, 0, r + 0.01), mat="brass", seg=10)
    tank.box((0.05, 0.012, 0.01), ((a + b) / 2, 0, r + 0.03), mat="rust", bevel=0.002)
    # Its humped back, in three hoops of plate.
    hump = [(-0.1, 0, 0.02, 0.05, 0.05), (-0.05, 0, 0.032, 0.082, 0.085), (0.03, 0, 0.034, 0.092, 0.1), (0.1, 0, 0.012, 0.07, 0.078), (0.14, 0, -0.01, 0.035, 0.04)]
    sweep(body, hump, "toad_dark", seg=14, smooth=3)
    skin = Spine([(x, z, w, h) for x, _, z, w, h in hump])
    for i, (t0, t1) in enumerate(((0.5, 1.45), (1.3, 2.35), (2.2, 3.3))):
        skin.plate(body, t0, t1, -5, 185, "toad", 0.004 + 0.005 * i, 0.02, 3, 10, 0.004)
        for q in (35, 90, 145):
            at, x, z = skin.spot(t0 + 0.2, q, 0.006 + 0.005 * i), *skin.at(t0 + 0.2)[:2]
            studs(body, [at], 0.011, (at.x - x, at.y, at.z - z), "iron")
    body.box((0.17, 0.09, 0.05), (0.02, 0, -0.06), mat="rust", bevel=0.01)
    # Its head, which is mostly eyes, and the needle.
    head = body.part("head", (0.155, 0, -0.015))
    head.sways("y", 4, 2.3)
    head.cyl(0.03, 0.06, (-0.02, 0, 0), axis="x", mat="iron", seg=10)
    head.ball(0.062, (0.035, 0, -0.004), mat="toad", squash=(1, 1, 1.05), seg=14)

    def cheek(s):
        look = Vector((0.6, s * 0.78, 0.2)).normalized()
        head.cyl(0.043, 0.024, Vector((0.046, s * 0.036, 0.014)) + look * 0.012, axis=look, mat="iron", seg=13, bevel=0)
        head.ball(0.038, Vector((0.05, s * 0.044, 0.016)) + look * 0.006, mat="glow_red", seg=12)
        feeler = head.part("feeler_" + ("left" if s > 0 else "right"), (0.075, s * 0.024, 0.045))
        feeler.sways("z", 7, 0.8, 0.0 if s > 0 else 0.4)
        feeler.pipe([(0, 0, 0), (0.05, s * 0.04, 0.05), (0.12, s * 0.075, 0.045), (0.17, s * 0.095, 0.01)], 0.0075, "toad_dark", 5, 2, r2=0.004)
        for f, x, y, z in ((0, 0.05, 0.04, 0.05), (1, 0.09, 0.06, 0.05), (2, 0.13, 0.08, 0.038)):
            feeler.rod((x, s * y, z), (x + 0.03, s * (y + 0.022), z + 0.02), 0.0035, "toad_dark", seg=4)
            feeler.rod((x, s * y, z), (x + 0.03, s * (y - 0.022), z - 0.014), 0.0035, "toad_dark", seg=4)
    both(cheek)
    way = Vector((0.9, 0, -0.38)).normalized()
    root = Vector((0.072, 0, -0.03))
    head.cyl(0.032, 0.04, root + way * 0.012, axis=way, mat="iron", seg=12)
    head.cyl(0.024, 0.07, root + way * 0.06, axis=way, mat="brass", r2=0.017, seg=12)
    head.cyl(0.031, 0.01, root + way * 0.04, axis=way, mat="brass", seg=12, bevel=0)
    head.cyl(0.0155, 0.17, root + way * 0.17, axis=way, mat="steel", r2=0.0115, seg=9)
    head.cyl(0.0115, 0.055, root + way * 0.28, axis=way, mat="chrome", r2=0.0015, seg=8)
    bead(head, 0.0105, root + way * 0.312 + Vector((0, 0, -0.006)), "acid", (1, 1, 1.4), seg=7, rows=5)
    m.joint("muzzle", root + way * 0.315, on=head)
    # Its wings, folded back and patched. They buzz.
    for s in (-1, 1):
        wing = body.part("wing_" + ("left" if s > 0 else "right"), (0.03, s * 0.06, 0.1), (s * 10, 6, s * -24))
        wing.sways("x", 5, 0.16, 0.0 if s > 0 else 0.5)
        bead(wing, 0.024, (0, 0, 0), "iron", seg=8, rows=5)
        edge = [(0.0, -0.014), (-0.1, -0.03), (-0.24, -0.048), (-0.36, -0.045), (-0.44, -0.02), (-0.45, 0.01), (-0.38, 0.036), (-0.22, 0.045), (-0.08, 0.03), (0, 0.014)]
        wing.slab([(x, s * y) for x, y in edge], 0.007, mat="straw", bevel=0)
        wing.pipe([(x, s * y, 0) for x, y in edge], 0.007, "toad_dark", 5, 1)
        for line in ([(0, 0), (-0.2, 0.0), (-0.44, -0.004)], [(-0.08, 0.0), (-0.2, 0.022), (-0.36, 0.036)], [(-0.12, 0.0), (-0.24, -0.026), (-0.37, -0.04)]):
            wing.pipe([(x, s * y, 0.002) for x, y in line], 0.0055, "toad_dark", 5, 2)
        wing.box((0.07, 0.036, 0.012), (-0.27, s * 0.012, 0), (0, 0, s * 12), mat="bog_purple", bevel=0.002)
    # Six legs like bent wire.
    for s in (-1, 1):
        for i, (x, angle, far) in enumerate(((0.075, 38, 0.36), (0.02, 88, 0.36), (-0.035, 138, 0.38))):
            name = "%d%s" % (i, "l" if s > 0 else "r")
            hip = body.part("hip_" + name, (x, s * 0.045, -0.06), (0, 0, s * angle))
            bead(hip, 0.026, (0, 0, 0), "iron", seg=8)
            top = Vector((0.14, 0, 0.12))
            hip.rod((0, 0, 0), top, 0.0165, "toad", r2=0.013, seg=8)
            knee = hip.part("knee_" + name, top)
            bead(knee, 0.0235, (0, 0, 0), "rust", seg=8)
            ground = -(0.47 - 0.06 + 0.12)
            ankle, toe = Vector((0.075, 0, ground * 0.6)), Vector((far - 0.14, 0, ground + 0.008))
            knee.rod((0, 0, 0), ankle, 0.0145, "toad_dark", r2=0.011, seg=8)
            knee.cyl(0.021, 0.02, ankle * 0.2, axis=ankle, mat="toad", seg=8, bevel=0)
            bead(knee, 0.0165, ankle, "iron", seg=7, rows=4)
            knee.rod(ankle, toe, 0.0105, "toad", r2=0.007, seg=7)
            knee.rod(toe, toe + Vector((0.035, 0, -0.002)), 0.008, "iron", r2=0.004, seg=6)
            scuttle(hip, knee, s * angle, 0.5 * ((i + (s > 0)) % 2), 14, 9, -7)


@model("foe_gasbag")
def gasbag(m):
    # A patched balloon that can't wait to burst, with its gas bottles hung underneath.
    craft = m.part("craft", (0, 0, 0.32))
    craft.bobs(0.02)
    craft.sways("x", 3, 3.1)
    outline = [(0.05, 0.16), (0.075, 0.185), (0.135, 0.25), (0.21, 0.36), (0.262, 0.48), (0.268, 0.575), (0.235, 0.665), (0.165, 0.73), (0.08, 0.765), (0, 0.772)]
    skin = balloon(outline, 8, 0.1)
    around, up = 48, 18
    points = [skin(360 * i / around, j / up) for j in range(up) for i in range(around)] + [skin(0, 1)]
    faces = [(j * around + i, j * around + (i + 1) % around, (j + 1) * around + (i + 1) % around, (j + 1) * around + i) for j in range(up - 1) for i in range(around)]
    faces += [((up - 1) * around + i, (up - 1) * around + (i + 1) % around, up * around) for i in range(around)]
    craft._solid(points, faces, (0, 0, 0), (0, 0, 0), "bog_purple", 0)
    for i in range(8):      # Ropes in the creases, down to the gondola.
        a = 45 * i
        craft.pipe([skin(a, f, 0.004) for f in (0.97, 0.85, 0.7, 0.55, 0.4, 0.25, 0.1)], 0.0065, "leather", 5, 1)
    craft.pipe([skin(a, 0.5, 0.002) for a in range(0, 360, 9)], 0.006, "leather", 5, 1, closed=True)
    craft.lathe([(0, 0), (0.07, 0), (0.06, 0.02), (0.028, 0.026), (0.022, 0.05), (0, 0.054)], (0, 0, 0.762), mat="rust", seg=14)
    craft.ring(0.056, 0.014, (0, 0, 0.165), mat="rust", seg=16, sides=6)

    def patch(a, f, wide, high, mat, turn=0.0):
        grid = []
        for j in range(4):
            line = []
            for i in range(5):
                u, v = i / 4 - 0.5, 0.5 - j / 3
                line.append(skin(a + (u * wide) + v * turn, f + v * high + u * turn * 0.002, 0.006))
            grid.append(line)
        sheet(craft, grid, 0.012, mat, 0, True)
        stitches = [grid[0][i] for i in (0, 2, 4)] + [grid[3][i] for i in (0, 2, 4)] + [grid[j][i] for j in (1, 2) for i in (0, 4)]
        for at in stitches:
            out = Vector((at.x, at.y, 0)).normalized()
            craft.box((0.008, 0.007, 0.026), at + out * 0.002, (0, 0, math.degrees(math.atan2(out.y, out.x))), mat="cream", bevel=0)
    patch(-28, 0.52, 34, 0.17, "rust", 6)
    patch(-68, 0.66, 24, 0.12, "toad", -5)
    patch(28, 0.7, 26, 0.13, "toad", 4)
    patch(112, 0.5, 30, 0.16, "rust", -6)
    patch(160, 0.66, 28, 0.13, "toad", 5)
    patch(205, 0.46, 30, 0.13, "leaf_violet", -4)
    patch(250, 0.62, 24, 0.13, "toad", 6)

    def leak(name, at, way, size, phase):
        # Gas getting out, in smaller and smaller puffs.
        puff = craft.part(name, at)
        puff.sways("z", 11, 1.3, phase)
        way, spot = Vector(way), Vector((0, 0, 0))
        for i, r in enumerate((0.5, 0.85, 1.0, 0.72, 0.45)):
            bead(puff, r * size, spot + Vector((0, math.sin(i * 1.9) * size * 0.6, 0)), "acid", (1.1, 1, 0.9), seg=8, rows=5)
            spot += way * size * 1.15 + Vector((0, 0, size * 0.16 * i))
    leak("leak_front", skin(-6, 0.26, -0.005), (0.8, -0.5, 0.2), 0.031, 0.0)
    leak("leak_back", skin(168, 0.3, -0.005), (-0.8, 0.3, 0.2), 0.028, 0.4)
    for a, f, long in ((-48, 0.33, 0.07), (60, 0.35, 0.06), (215, 0.32, 0.08)):
        at = skin(a, f, 0.004)
        craft.pipe([at, skin(a + 3, f - long, 0.007), skin(a, f - long * 1.9, 0.006)], 0.0125, "acid", 6, 2, r2=0.006)
    # The gondola: a crate, and everything that wouldn't go in it.
    craft.box((0.2, 0.17, 0.024), (0, 0, -0.045), mat="wood_dark", bevel=0.004)
    for z in (-0.018, 0.022):
        both(lambda s: craft.box((0.2, 0.014, 0.03), (0, s * 0.08, z), mat="wood", bevel=0.003))
        for x in (-0.096, 0.096):
            craft.box((0.014, 0.17, 0.03), (x, 0, z), mat="wood", bevel=0.003)
    for x in (-1, 1):
        for y in (-1, 1):
            craft.box((0.022, 0.022, 0.11), (x * 0.092, y * 0.077, -0.006), mat="wood_dark", bevel=0.003)
            craft.pipe([(x * 0.094, y * 0.079, 0.04), (x * 0.092, y * 0.078, 0.13), skin(math.degrees(math.atan2(y, x)), 0.1, 0.002)], 0.0065, "rope", 5, 2)
    # The burner in the middle, with its pipe up into the neck.
    craft.cyl(0.044, 0.1, (0, 0, 0.012), mat="rust", seg=14)
    craft.cyl(0.03, 0.03, (0, 0, 0.072), mat="brass", seg=12)
    craft.rod((0, 0, 0.08), (0, 0, 0.18), 0.017, "copper", seg=10)
    craft.ring(0.02, 0.007, (0, 0, 0.115), mat="brass", seg=12, sides=5)

    def bottle(s):
        craft.cyl(0.046, 0.13, (-0.005, s * 0.13, -0.022), mat="toad" if s > 0 else "toad_dark", seg=14, bevel=0.014)
        for z in (-0.06, 0.012):
            craft.ring(0.0465, 0.006, (-0.005, s * 0.13, z), mat="steel_dark", seg=14, sides=5)
        craft.cyl(0.016, 0.03, (-0.005, s * 0.13, 0.054), mat="brass", seg=9)
        craft.pipe([(-0.005, s * 0.13, 0.066), (0.0, s * 0.11, 0.1), (0.0, s * 0.05, 0.1), (0, s * 0.015, 0.09)], 0.0095, "copper", 6, 3)
        craft.box((0.004, 0.034, 0.03), (0.042, s * 0.13, -0.022), mat="yellow", bevel=0)
    both(bottle)
    # In front, a valve wheel round a lamp, which is its eye.
    craft.rod((0.05, 0, -0.005), (0.125, 0, -0.005), 0.018, "iron", seg=10)
    craft.ring(0.056, 0.0115, (0.128, 0, -0.005), axis="x", mat="bog_purple", seg=18, sides=6)
    for a in (45, 135, 225, 315):
        w = math.radians(a)
        craft.rod((0.128, 0, -0.005), (0.128, math.cos(w) * 0.054, math.sin(w) * 0.054 - 0.005), 0.0065, "bog_purple", seg=6)
    lamp(craft, (0.134, 0, -0.005), 0.025, deep=0.024)
    # A tap that drips.
    craft.pipe([(0.03, -0.06, -0.03), (0.06, -0.12, -0.07), (0.085, -0.13, -0.075), (0.092, -0.132, -0.1)], 0.0115, "copper", 7, 2)
    drip(craft, (0.092, -0.132, -0.104), 0.045, 0.009)
    # Behind, a fan to push it along.
    craft.cyl(0.032, 0.07, (-0.13, 0, 0.0), axis="x", mat="iron", seg=12)
    craft.box((0.05, 0.05, 0.02), (-0.12, 0, 0.034), mat="rust", bevel=0.004)
    craft.ring(0.096, 0.0095, (-0.178, 0, 0.0), axis="x", mat="rust", seg=22, sides=6)
    for a in (30, 150, 270):
        w = math.radians(a)
        craft.rod((-0.14, 0, 0), (-0.178, math.cos(w) * 0.096, math.sin(w) * 0.096), 0.006, "iron", seg=5)
    fan = craft.part("fan", (-0.178, 0, 0.0))
    fan.spins("x", 1.7)
    fan.dome(0.02, (0.002, 0, 0), axis="-x", mat="brass", seg=10)
    for a in (0, 120, 240):
        w = math.radians(a)
        way, side = Vector((0, math.cos(w), math.sin(w))), Vector((0, -math.sin(w), math.cos(w)))
        fan.hull([way * d + side * wide * e + Vector((lean * e + t, 0, 0)) for d, wide, lean in ((0.01, 0.01, 0.006), (0.05, 0.024, 0.012), (0.085, 0.018, 0.006)) for e in (-1, 1) for t in (-0.003, 0.003)], mat="toad", bevel=0)
    # A sandbag, in case it works too well.
    bag = craft.part("sandbag", (-0.07, 0.085, -0.055))
    bag.sways("x", 9, 1.9)
    bag.rod((0, 0, 0), (0, 0, -0.04), 0.005, "rope", seg=5)
    bag.lathe([(0, -0.115), (0.024, -0.11), (0.032, -0.085), (0.026, -0.055), (0.01, -0.042), (0.014, -0.032), (0, -0.03)], mat="canvas", seg=10)
    m.joint("muzzle", (0.17, 0, -0.005), on=craft)


@model("foe_sludge_tanker")
def sludge_tanker(m):
    # A vat of acid on tracks, stirred with a wooden spoon.
    def side(s):
        crawler(m, s, 0.305, (-0.31, 0.095), (0.2, 0.095), 0.165, 2, 0.115, "rust_dark")
        m.box((0.62, 0.185, 0.024), (-0.055, s * 0.305, 0.272), mat="rust")
        for x, turn in ((0.285, 34), (-0.395, -34)):
            m.box((0.08, 0.185, 0.022), (x, s * 0.305, 0.25), (0, turn, 0), mat="rust")
        m.box((0.6, 0.02, 0.05), (-0.055, s * 0.39, 0.245), mat="bog_purple", bevel=0.005)
        studs(m, [(-0.31 + i * 0.1275, s * 0.4, 0.245) for i in range(5)], 0.0125, "y" if s > 0 else "-y", "steel")
        m.box((0.36, 0.02, 0.06), (-0.055, s * 0.225, 0.2), mat="rust_dark", bevel=0)
        # Struts that hold the vat up.
        for x in (-0.25, 0.13):
            m.beam((x, s * 0.33, 0.28), (x * 0.75, s * 0.26, 0.4), (0.034, 0.03), mat="rust_dark", bevel=0)
    both(side)
    m.box((0.66, 0.42, 0.13), (-0.05, 0, 0.2), mat="rust_dark", bevel=0)
    m.box((0.5, 0.44, 0.05), (-0.06, 0, 0.28), mat="rust")
    # The vat: staves held in with hoops, rotten where it runs down them.
    x0, z0, high = -0.07, 0.3, 0.35

    def wide(f):
        return 0.262 + 0.022 * f + 0.016 * math.sin(f * math.pi)
    count = 22
    luck = random.Random(5)
    for i in range(count):
        a, half = 360 * i / count, 360 / count * 0.47
        mat = luck.choice(["toad", "toad", "toad_dark", "wood_dark", "toad"])
        arc(m, [(wide(f), high * f) for f in (0, 0.5, 1)], a - half, a + half, 0.034, (x0, 0, z0), mat, 1, 0)
    m.lathe([(0.244, 0), (0.262, high), (0.25, high), (0.236, 0.02)], (x0, 0, z0), mat="dark", seg=22)
    for f, r, mat in ((0.1, 0.0125, "bog_purple"), (0.6, 0.0115, "bog_purple")):
        m.ring(wide(f) + 0.002, r, (x0, 0, z0 + high * f), mat=mat, seg=24, sides=4)
    m.lathe([(0.25, 0), (0.302, 0), (0.31, 0.012), (0.31, 0.03), (0.296, 0.042), (0.25, 0.042), (0.25, 0)], (x0, 0, z0 + high - 0.014), mat="bog_purple", seg=24)
    studs(m, [(x0 + x, y, z) for (x, y, z), _ in ring_of(9, 0.284, 15, z0 + high + 0.028)], 0.013, mat="steel")
    for a, long in ((-24, 0.13), (-64, 0.24), (-128, 0.2), (150, 0.23), (75, 0.18), (28, 0.22)):
        w = math.radians(a)
        way = Vector((math.cos(w), math.sin(w), 0))
        line = [(0.262, 0.024), (0.304, 0.032), (0.31, -0.012), (0.298, -long * 0.55), (0.294, -long)]
        m.pipe([Vector((x0, 0, z0 + high)) + way * r + Vector((0, 0, z)) for r, z in line], 0.0175, "acid", 5, 2, r2=0.008)
        bead(m, 0.0125, Vector((x0, 0, z0 + high - long)) + way * 0.296, "acid", (1, 1, 1.5), seg=6, rows=4)
    # What's in it, going round slowly.
    brew = m.part("brew", (x0, 0, z0 + high - 0.022))
    brew.spins("z", 0.06)
    brew.lathe([(0.252, -0.03), (0.252, 0.0), (0.16, 0.007), (0, 0.002)], mat="acid", seg=24)
    spots = []
    while len(spots) < 10:
        a, out, r = luck.random() * 6.28, luck.random() ** 0.6 * 0.215, 0.014 + luck.random() ** 1.6 * 0.034
        x, y = math.cos(a) * out, math.sin(a) * out
        if math.hypot(x + 0.09, y - 0.06) > 0.05 and all(math.hypot(x - p, y - q) > (r + o) * 0.95 for p, q, o in spots):
            spots.append((x, y, r))
    for i, (x, y, r) in enumerate(spots):
        if i % 4 == 0:      # One that has just burst.
            brew.ring(r, r * 0.26, (x, y, 0.007), mat="toad_dark", seg=9, sides=3)
        else:
            brew.lathe([(r, 0), (r * 0.86, r * 0.5), (r * 0.5, r * 0.86), (0, r)], (x, y, 0.002), mat="acid", seg=9)
            brew.lathe([(r * 1.16, 0), (r * 1.06, r * 0.14), (r * 0.9, r * 0.1)], (x, y, 0.004), mat="toad", seg=9)
    brew.rod((-0.09, 0.06, -0.02), (-0.185, 0.14, 0.23), 0.0165, "wood", r2=0.013, seg=9)
    bead(brew, 0.021, (-0.185, 0.14, 0.23), "wood", seg=9, rows=5)
    # The nozzle, fat and brass, on a mantlet with two lamps.
    m.box((0.12, 0.3, 0.23), (0.245, 0, 0.39), mat="toad", taper=(0.8, 0.86), shift=(-0.012, 0))
    m.box((0.03, 0.25, 0.18), (0.307, 0, 0.385), mat="bog_purple", bevel=0.008)
    studs(m, [(0.322, y, z) for y in (-0.105, 0.105) for z in (0.315, 0.455)], 0.014, "x", "steel")
    nose = m.part("nozzle", (0.31, 0, 0.385), (0, 6, 0))
    nose.sways("z", 4, 2.7)
    nose.lathe([(0, 0), (0.092, 0), (0.092, 0.025), (0.07, 0.04), (0, 0.04)], axis="x", mat="iron", seg=16)
    nose.lathe([(0, 0.03), (0.066, 0.03), (0.06, 0.06), (0.047, 0.075), (0.047, 0.115), (0.06, 0.125), (0.06, 0.14), (0.05, 0.146), (0.082, 0.192), (0.082, 0.21), (0.064, 0.21), (0.05, 0.17)], axis="x", mat="brass", seg=16)
    nose.cyl(0.055, 0.01, (0.176, 0, 0), axis="x", mat="acid", seg=16, bevel=0)
    for (x, y, _), _a in ring_of(6, 0.079, 30):
        nose.cyl(0.0105, 0.02, (0.03, x, y), axis="x", mat="steel", seg=6, bevel=0)
    drip(nose, (0.196, 0.0, -0.062), 0.085, 0.015)
    drip(nose, (0.196, 0.034, -0.052), 0.04, 0.01)
    m.joint("muzzle", (0.215, 0, 0), on=nose)
    both(lambda s: lamp(m, (0.318, s * 0.112, 0.52), 0.027, deep=0.05))
    both(lambda s: m.box((0.07, 0.07, 0.012), (0.325, s * 0.112, 0.56), (0, 10, 0), mat="rust", bevel=0.003))
    both(lambda s: m.box((0.05, 0.03, 0.05), (0.285, s * 0.112, 0.505), mat="rust_dark", bevel=0))
    # Behind, a hatch for whoever cleans it out, and a ladder for whoever fills it.
    m.box((0.05, 0.3, 0.27), (-0.385, 0, 0.35), (0, 9, 0), mat="rust", bevel=0.01)
    m.box((0.02, 0.2, 0.17), (-0.412, 0, 0.35), (0, 9, 0), mat="rust_dark")
    studs(m, [(-0.418 + (z - 0.35) * 0.16, y, z) for y in (-0.125, 0.125) for z in (0.25, 0.35, 0.45)], 0.013, "-x", "steel")
    m.ring(0.034, 0.008, (-0.436, 0, 0.35), axis="x", mat="brass", seg=14, sides=5)
    m.rod((-0.41, 0, 0.35), (-0.44, 0, 0.35), 0.01, "iron", seg=6)
    both(lambda s: tail_lamp(m, (-0.405, s * 0.18, 0.3), 0.018))
    both(lambda s: m.rod((-0.2 + s * 0.05, -0.33, 0.28), (-0.15 + s * 0.05, -0.29, 0.69), 0.008, "steel_dark", seg=6))
    for i in range(5):
        z = 0.34 + i * 0.075
        m.rod((-0.245 + (z - 0.28) * 0.122, -0.33 + (z - 0.28) * 0.098, z), (-0.145 + (z - 0.28) * 0.122, -0.33 + (z - 0.28) * 0.098, z), 0.007, "steel_dark", seg=5)
    # A pump on its hip, and the hose to the nozzle.
    m.cyl(0.05, 0.1, (0.09, 0.33, 0.335), axis="x", mat="toad_dark", seg=14, bevel=0)
    m.cyl(0.03, 0.13, (0.09, 0.33, 0.335), axis="x", mat="brass", seg=10, bevel=0)
    m.pipe([(0.15, 0.33, 0.335), (0.24, 0.31, 0.34), (0.28, 0.22, 0.37), (0.26, 0.13, 0.4)], 0.021, "rubber", 7, 3)
    m.pipe([(0.03, 0.33, 0.335), (-0.03, 0.34, 0.35), (-0.05, 0.3, 0.41)], 0.018, "rubber", 7, 2)


@model("foe_toad_queen")
def toad_queen(m):
    # The mother of all the others, in her good armour. She carries the next lot on her back, under glass.
    body = m.part("body")
    body.bobs(-0.012)
    body.sways("x", 0.8, 3.4)
    skin = Spine([(-0.6, 0.27, 0.05, 0.05), (-0.55, 0.29, 0.25, 0.18), (-0.41, 0.35, 0.41, 0.29), (-0.2, 0.42, 0.475, 0.355), (0.03, 0.5, 0.44, 0.345), (0.22, 0.61, 0.375, 0.265),
                  (0.38, 0.665, 0.345, 0.2), (0.52, 0.68, 0.265, 0.15), (0.605, 0.675, 0.14, 0.08), (0.632, 0.67, 0.03, 0.02)])
    skin.fill(body, "toad", 23, 3)
    luck = random.Random(23)
    # A belly to sit on, with a girdle round it.
    belly = Vector((0.235, 0, 0.325))
    body.ball(0.3, belly, mat="toad", squash=(0.98, 1.2, 0.98), seg=18)
    for low, high, grow, mat in ((-26, 8, 0.014, "bog_purple"),):
        grid = []
        for i in range(4):
            b = math.radians(high + (low - high) * i / 3)
            grid.append([belly + Vector((math.cos(b) * math.cos(a) * (0.294 + grow), math.cos(b) * math.sin(a) * (0.36 + grow), math.sin(b) * (0.294 + grow))) for a in (math.radians(-84 + 14 * j) for j in range(13))])
        sheet(body, grid, 0.03, mat, 0.006, True)
        studs(body, [(grid[1][j] + grid[2][j]) / 2 for j in (1, 3, 9, 11)], 0.018, "x", "steel")
    body.box((0.03, 0.13, 0.12), (0.545, 0, 0.285), (0, 9, 0), mat="brass", bevel=0.012)
    body.box((0.03, 0.075, 0.065), (0.556, 0, 0.286), (0, 9, 0), mat="bog_purple", bevel=0.006)
    # Armour: a bowl behind, a collar over her shoulders, and a ridge down her back.
    skin.plate(body, 0.35, 2.1, 168, 372, "bog_purple", 0.016, 0.035, 5, 16, 0.007)
    skin.plate(body, 3.55, 4.75, -4, 184, "bog_purple", 0.03, 0.04, 4, 16, 0.009)
    skin.plate(body, 3.95, 4.35, -6, 186, "patina_dark", 0.036, 0.03, 2, 16, 0.004)
    for a in range(12, 180, 26):
        for t in (3.72, 4.58):
            at, x, z = skin.spot(t, a, 0.03), *skin.at(t)[:2]
            studs(body, [at], 0.017, (at.x - x, at.y, at.z - z), "steel")
    for a in range(182, 370, 26):
        at, x, z = skin.spot(1.9, a, 0.016), *skin.at(1.9)[:2]
        studs(body, [at], 0.016, (at.x - x, at.y, at.z - z), "steel")
    lumps = []
    wells = [(1.55, 90, 0.085), (2.45, 90, 0.09), (2.05, 58, 0.08), (2.05, 122, 0.08), (2.95, 62, 0.075), (2.95, 118, 0.075)]
    while len(lumps) < 27:
        t, a, r = 0.9 + luck.random() * 2.5, 0 + luck.random() * 180, 0.016 + luck.random() ** 2 * 0.026
        if all(math.hypot((t - u) * 0.2, math.radians(a - b) * 0.38) > (r + q) * 1.04 for u, b, q in lumps + wells):
            lumps.append((t, a, r))
    for i in range(6):
        lumps.append((5.0 + luck.random() * 2.4, 90 + (luck.random() - 0.5) * 60, 0.012 + luck.random() * 0.01))
    warts(body, skin, lumps[::2], "toad")
    warts(body, skin, lumps[1::2], "toad_dark")
    # The nursery: brass portholes with somebody in each.
    for i, (t, a, r) in enumerate(wells):
        at, x, z = skin.spot(t, a, 0.0), *skin.at(t)[:2]
        way = Vector((at.x - x, at.y, at.z - z)).normalized()
        body.lathe([(r, -0.03), (r, 0.014), (r * 0.88, 0.024), (r * 0.78, 0.002)], at, axis=way, mat="brass", seg=14)
        body.lathe([(r * 0.8, 0), (0, 0.004)], at, axis=way, mat="acid", seg=14)
        across = way.cross(Vector((math.cos(i * 2.2), math.sin(i * 2.2), 0.1))).normalized()
        middle = at + way * r * 0.26
        bead(body, r * 0.27, middle + across * r * 0.26, "toad_dark", seg=7, rows=4)
        body.pipe([middle + across * r * 0.1, middle - across * r * 0.2 + way.cross(across) * r * 0.16, middle - across * r * 0.56], r * 0.14, "toad_dark", 5, 1, r2=r * 0.03)
        bead(body, r * 0.09, middle + across * r * 0.4 + way * r * 0.16, "glow_red", seg=5, rows=3)
        body.lathe([(r * 0.8, 0), (r * 0.72, r * 0.32), (r * 0.42, r * 0.52), (0, r * 0.6)], at + way * 0.008, axis=way, mat="glass_clear", seg=12)
    # Her face. One corner of her mouth is higher than the other.
    mouth(body, skin, 5.0, -4, 30, 0.018, "toad_dark", ((-1, 6.3, 0.2), (-1, 7.3, 0.1), (1, 7.0, 0.26), (1, 5.8, 0.09), (-1, 5.5, 0.07)))
    body.ball(0.25, (0.32, 0, 0.575), mat="toad", squash=(0.92, 1.2, 0.56), seg=14)

    def face(s):
        socket = Vector((0.36, s * 0.2, 0.835))
        look = Vector((0.8, s * 0.56, 0.06)).normalized()
        body.ball(0.108, socket, mat="toad", seg=10)
        body.ball(0.086, socket + look * 0.05, mat="glow_red", seg=12)
        body.box((0.02, 0.018, 0.075), socket + look * 0.13 + Vector((0, 0, -0.006)), (0, 0, s * 35), mat="black", bevel=0.005)
        # Heavy lids, painted, because one makes an effort.
        body.dome(0.117, socket + Vector((0.004, s * 0.004, 0.012 + 0.012 * s)), (s * -4, 20, s * 20), "bog_purple", (1, 1, 0.92), 14)
        body.ball(0.1, socket + look * 0.026 - Vector((0, 0, 0.066)), mat="toad_dark", squash=(1, 1, 0.55), seg=10)
        bead(body, 0.018, skin.spot(7.9, 90 - s * 40, -0.004), "black", seg=7, rows=4)
        for x, y, z, r in ((0.5, 0.2, 0.745, 0.021), (0.47, 0.25, 0.7, 0.016), (0.53, 0.16, 0.765, 0.014)):
            bead(body, r, (x, s * y, z), "toad_dark", seg=7, rows=4)
        # A back leg, as thick as a gatepost and folded up beside her.
        hip, knee, foot, thigh, shin = limbs(body, "back", s, (-0.27, 0.34, 0.25), (0.06, 0.53, 0.29), (-0.2, 0.555, 0.09))
        sweep(hip, [(-0.08, 0, 0, 0.13), tuple(thigh * 0.4) + (0.17,), tuple(thigh * 0.8) + (0.122,), tuple(thigh) + (0.085,)], "toad", seg=12, smooth=2)
        dome = thigh * 0.42 + Vector((0, s * 0.055, 0.035))
        hip.dome(0.155, dome, (0, 0, s * 28), "bog_purple", (1.12, 1.0, 0.92), 14, axis=(0.0, s * 0.8, 0.62))
        out = Vector((0, s * 0.8, 0.62)).normalized()
        hip.cyl(0.04, 0.03, dome + out * 0.142, axis=out, mat="steel", seg=6)
        knee.cyl(0.085, 0.13, axis="y", mat="iron", seg=14, bevel=0)
        knee.cyl(0.04, 0.15, axis="y", mat="steel", seg=6, bevel=0)
        knee.limb((0, 0, 0), shin, 0.074, "toad_dark", r2=0.055, seg=8)
        knee.hull([shin * f + Vector((dx, s * dy, dz)) for f, w in ((0.24, 0.062), (0.88, 0.05)) for dx, dy, dz in ((-w, 0.05, w), (w, 0.05, -w), (-w * 0.6, 0.085, w * 0.6), (w * 0.6, 0.085, -w * 0.6))], mat="bog_purple", bevel=0.007)
        foot.cyl(0.062, 0.12, axis="y", mat="iron", seg=12, bevel=0)
        foot.limb((-0.01, 0, -0.012), (0.17, s * 0.0, -0.045), 0.052, "toad", r2=0.04, seg=8)
        webbed(foot, 0.09, 0.15, 0.03, "toad", "toad_dark", s * 2, 24, (0.16, 0))
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=10, lift=14)
        # A front leg, with a gear for a shoulder.
        arm, elbow, hand, upper, fore = limbs(body, "front", s, (0.17, 0.38, 0.45), (0.13, 0.52, 0.255), (0.27, 0.53, 0.07))
        side = "y" if s > 0 else "-y"
        arm.ball(0.115, mat="toad", seg=12)
        arm.cyl(0.072, 0.036, (0, s * 0.105, 0), axis="y", mat="steel_dark", seg=14, bevel=0)
        for i in range(9):
            w = math.tau * i / 9
            arm.box((0.03, 0.03, 0.028), (math.cos(w) * 0.077, s * 0.105, math.sin(w) * 0.077), (0, -math.degrees(w), 0), mat="steel_dark", bevel=0)
        arm.cyl(0.05, 0.05, (0, s * 0.112, 0), axis=side, mat="brass", seg=14, bevel=0)
        arm.cyl(0.02, 0.066, (0, s * 0.112, 0), axis=side, mat="steel", seg=6, bevel=0)
        arm.limb((0, 0, 0), upper, 0.085, "toad", r2=0.062, seg=9)
        elbow.cyl(0.064, 0.115, axis="y", mat="iron", seg=14, bevel=0)
        elbow.cyl(0.03, 0.132, axis="y", mat="steel", seg=6, bevel=0)
        elbow.limb((0, 0, 0), fore, 0.058, "toad", r2=0.045, seg=8)
        elbow.cyl(0.074, fore.length * 0.52, fore * 0.52, axis=fore, mat="bog_purple", r2=0.062, seg=12, bevel=0.008)
        elbow.cyl(0.071, 0.02, fore * 0.8, axis=fore, mat="brass", seg=12, bevel=0)
        bead(hand, 0.05, (0, 0, 0), "toad", seg=9, rows=5)
        webbed(hand, 0.07, 0.15, 0.0275, "toad", "toad_dark", s * 12, 36)
        stride(arm, elbow, hand, 0.5 if s > 0 else 0.0, by=10, lift=-15)
    both(face)
    # The crown is a size too small.
    crown = body.part("crown", (0.32, 0.03, 0.885), (-9, 4, 0))
    crown.sways("x", 2.5, 2.2)
    crown.lathe([(0.092, 0), (0.108, 0), (0.108, 0.016), (0.1, 0.022), (0.106, 0.062), (0.094, 0.062), (0.088, 0.02), (0.092, 0)], mat="brass", seg=16)
    for i, ((x, y, _), a) in enumerate(ring_of(7, 1.0)):
        side = Vector((-y, x, 0))
        way = Vector((x, y, 0))
        crown.hull([way * r + side * w + Vector((0, 0, z)) for r, w, z in ((0.106, 0.04, 0.055), (0.106, -0.04, 0.055), (0.094, 0.04, 0.055), (0.094, -0.04, 0.055), (0.122, 0.004, 0.135), (0.122, -0.004, 0.135), (0.114, 0.0, 0.135))], mat="brass", bevel=0)
        bead(crown, 0.0165, way * 0.119 + Vector((0, 0, 0.143)), "brass", seg=6, rows=3)
        bead(crown, 0.013, way * 0.104 + Vector((0, 0, 0.042)), "glow_violet" if i % 2 == 0 else "acid", seg=6, rows=3)
    m.joint("muzzle", (0.64, 0, 0.64), on=body)


# ---- Rush Hour ----

@model("foe_riot_van")
def riot_van(m):
    # A police van behind a shield as tall as it is. It has a parking ticket.
    for i, x in enumerate((0.225, -0.275)):
        def pair(s, x=x, i=i):
            w = m.part("wheel_%d%s" % (i, "l" if s > 0 else "r"), (x, s * 0.225, 0.122))
            w.rolls(0.122)
            tyre(w, 0.122, 0.105, s, "steel_dark", 12)
        both(pair)
        m.cyl(0.022, 0.4, (x, 0, 0.122), axis="y", mat="iron", seg=8, bevel=0)
        m.box((0.08, 0.08, 0.07), (x, 0, 0.125), mat="iron", bevel=0)
    van = m.part("van")
    van.bobs(0.006)
    van.box((0.84, 0.26, 0.07), (-0.05, 0, 0.18), mat="dark")
    # The back: a windowless box, but for two slits.
    van.box((0.5, 0.46, 0.18), (-0.22, 0, 0.29), mat="navy", bevel=0.012)
    van.box((0.5, 0.46, 0.2), (-0.22, 0, 0.475), mat="navy", taper=(0.97, 0.88), bevel=0.014)
    van.box((0.42, 0.34, 0.022), (-0.24, 0, 0.583), mat="navy", taper=(0.94, 0.92))
    for x in (-0.38, -0.24, -0.1):
        van.box((0.05, 0.36, 0.014), (x, 0, 0.59), mat="navy", bevel=0.004)
    van.box((0.09, 0.1, 0.03), (-0.31, 0.03, 0.606), mat="steel_dark", bevel=0.006)
    # The cab, and a white bonnet.
    van.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.02, 0.215, 0.2), (0.02, 0.215, 0.4), (0.02, 0.19, 0.555), (0.1, 0.19, 0.555), (0.175, 0.212, 0.4), (0.175, 0.215, 0.2))], mat="navy", bevel=0.01)
    van.box((0.13, 0.4, 0.024), (0.05, 0, 0.562), mat="white", bevel=0.006)
    van.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.16, 0.165, 0.2), (0.16, 0.165, 0.36), (0.16, 0.13, 0.395), (0.36, 0.15, 0.2), (0.36, 0.15, 0.33), (0.355, 0.115, 0.36))], mat="white", bevel=0.01)
    van.box((0.18, 0.05, 0.016), (0.26, 0, 0.382), (0, 10, 0), mat="navy", bevel=0.004)
    grille(van, (0.2, 0.1), 4, (0.364, 0, 0.27), frame="steel_dark", slat="steel_dark")
    van.box((0.05, 0.44, 0.06), (0.35, 0, 0.175), mat="iron")

    def side(s):
        out = "y" if s > 0 else "-y"
        # Mudguards, and a white stripe with writing that has mostly come off.
        for x in (0.225, -0.275):
            arc(van, [(0.146, -0.06 if s > 0 else -0.05), (0.146, 0.05 if s > 0 else 0.06)], -78, 78, 0.02, (x, s * 0.225, 0.122), "navy", 6, 0.004, "y")
        van.box((0.49, 0.012, 0.055), (-0.22, s * 0.23, 0.338), mat="white", bevel=0.003)
        van.box((0.15, 0.012, 0.055), (0.095, s * 0.214, 0.338), mat="white", bevel=0.003)
        for i, wide in enumerate((0.026, 0.026, 0.01, 0.026, 0.026, 0.026)):
            if (i, s) not in ((3, 1), (1, -1)):
                van.box((wide, 0.006, 0.034), (-0.14 - s * (i * 0.036 - 0.09), s * 0.2375, 0.338), mat="navy", bevel=0)
        # Slits with netting over them.
        for x in (-0.35, -0.21):
            van.box((0.1, 0.02, 0.06), (x, s * 0.213, 0.475), (s * 7.5, 0, 0), mat="steel_dark", bevel=0.004)
            van.box((0.08, 0.02, 0.042), (x, s * 0.217, 0.475), (s * 7.5, 0, 0), mat="glass_dark", bevel=0.002)
            wire(van, 0.09, 0.054, (x, s * 0.23, 0.475), 90 * s, -7.5, 5, 3, "steel")
        studs(van, [(-0.45 + i * 0.09, s * 0.231, 0.225) for i in range(6)], 0.0115, out, "steel")
        # The door and its window.
        van.hull([(x, s * y + s * d, z) for d in (-0.01, 0.008) for x, y, z in ((0.035, 0.212, 0.41), (0.035, 0.196, 0.53), (0.095, 0.196, 0.53), (0.15, 0.212, 0.41))], mat="glass_dark", bevel=0.002)
        wire(van, 0.09, 0.115, (0.08, s * 0.216, 0.47), 90 * s, -7.5, 5, 4, "steel")
        van.box((0.036, 0.014, 0.012), (0.05, s * 0.224, 0.29), mat="steel", bevel=0.003)
        van.rod((0.15, s * 0.2, 0.42), (0.185, s * 0.262, 0.44), 0.0065, "iron", seg=5)
        van.box((0.014, 0.042, 0.066), (0.186, s * 0.264, 0.452), mat="navy", bevel=0.004)
        beacon(van, "beacon_" + ("left" if s > 0 else "right"), (0.05, s * 0.115, 0.572), 0.04, 0.066, "glow_orange", 0.9 * s)
        van.box((0.12, 0.05, 0.018), (-0.025, s * 0.235, 0.155), mat="steel_dark", bevel=0.004)
        # The arms that push the shield.
        van.beam((0.2, s * 0.13, 0.17), (0.41, s * 0.13, 0.15), (0.04, 0.05), mat="iron")
        van.rod((0.3, s * 0.16, 0.34), (0.42, s * 0.17, 0.43), 0.016, "steel_dark", seg=8)
        van.rod((0.33, s * 0.165, 0.365), (0.42, s * 0.17, 0.43), 0.01, "chrome", seg=7)
    both(side)
    van.box((0.05, 0.14, 0.03), (0.05, 0, 0.585), mat="steel_dark", bevel=0.005)
    # The windscreen.
    van.hull([(x + d, y, z) for d in (-0.008, 0.008) for y in (-0.165, 0.165) for x, z in ((0.172, 0.415), (0.108, 0.54))], mat="glass_dark", bevel=0.002)
    wire(van, 0.33, 0.13, (0.154, 0, 0.478), 0, -27, 9, 4, "steel")
    van.box((0.004, 0.06, 0.042), (0.172, 0.1, 0.452), (12, -27, 0), mat="yellow", bevel=0)
    van.box((0.004, 0.045, 0.008), (0.1755, 0.1, 0.456), (12, -27, 0), mat="black", bevel=0)
    # Doors at the back, a bumper, lamps and a spare wheel nobody has checked.
    van.box((0.014, 0.4, 0.3), (-0.468, 0, 0.375), (0, 0, 0), mat="navy", taper=(1, 0.9), bevel=0.005)
    van.box((0.02, 0.012, 0.3), (-0.472, 0, 0.375), mat="dark", bevel=0)
    for s in (-1, 1):
        van.box((0.014, 0.13, 0.07), (-0.474, s * 0.095, 0.465), mat="glass_dark", bevel=0.003)
        wire(van, 0.13, 0.07, (-0.482, s * 0.095, 0.465), 180, 0, 5, 3, "steel")
        van.box((0.014, 0.16, 0.026), (-0.475, s * 0.1, 0.36), mat="white", bevel=0.002)
        van.box((0.02, 0.012, 0.06), (-0.478, s * 0.022, 0.41), mat="steel", bevel=0.003)
        tail_lamp(van, (-0.472, s * 0.2, 0.26), 0.019)
        for z in (0.27, 0.48):
            van.box((0.024, 0.03, 0.03), (-0.466, s * 0.208 - s * (z - 0.27) * 0.05, z), mat="steel_dark", bevel=0.004)
    van.box((0.06, 0.46, 0.05), (-0.475, 0, 0.18), mat="iron")
    van.tube(0.022, 0.09, 0.006, (-0.485, -0.15, 0.135), axis="-x", mat="steel_dark", seg=10)
    # The shield: two halves that meet in front like the bow of a boat, with a slot to see out of.
    for s in (-1, 1):
        def half(q, s=s):
            q.box((0.034, 0.36, 0.3), (0, 0, 0.245), mat="navy", bevel=0.007)
            q.box((0.034, 0.36, 0.13), (0, 0, 0.535), mat="navy", bevel=0.007)
            for y in (-0.165, -0.055, 0.055, 0.165):
                q.box((0.03, 0.03, 0.12), (-0.002, y, 0.43), mat="steel_dark", bevel=0)
                q.box((0.026, 0.024, 0.48), (-0.024, y, 0.33), mat="steel_dark", bevel=0)
            q.box((0.05, 0.36, 0.026), (0.002, 0, 0.612), mat="steel", bevel=0.006)
            q.box((0.012, 0.3, 0.1), (0.018, 0, 0.235), mat="white", bevel=0.003)
            for i in range(4):      # What's left of the word on it.
                if (i, s) not in ((2, -1),):
                    q.box((0.006, 0.042, 0.062), (0.0255, -0.108 + i * 0.072, 0.235), mat="navy", bevel=0)
                    q.box((0.004, 0.016, 0.03), (0.028, -0.108 + i * 0.072, 0.235 + 0.01 * (i % 2)), mat="white", bevel=0)
            studs(q, [(0.017, y, z) for y in (-0.155, -0.05, 0.05, 0.155) for z in (0.345, 0.57)], 0.0135, "x", "steel")
            q.hull([(x, y, z) for y in (-0.185, 0.185) for x, z in ((-0.02, 0.125), (0.022, 0.125), (0.05, 0.03), (0.03, 0.02), (-0.02, 0.03))], mat="steel", bevel=0.006)
        spare(van, half, (0.438, s * 0.168, 0), (0, 0, s * 15))
        lamp(van, (0.375, s * 0.1, 0.43), 0.026, deep=0.04)
        van.rod((0.33, s * 0.1, 0.35), (0.37, s * 0.1, 0.43), 0.01, "iron", seg=6)
    van.box((0.05, 0.045, 0.6), (0.475, 0, 0.325), (0, 0, 45), mat="steel", bevel=0.006)
    aerial = van.part("aerial", (-0.4, -0.15, 0.585))
    aerial.sways("y", 8, 1.1)
    aerial.cyl(0.012, 0.02, mat="iron", seg=8)
    aerial.rod((0, 0, 0), (-0.03, 0, 0.17), 0.005, "steel_dark", seg=5)
    m.joint("muzzle", (0.5, 0, 0.35), on=van)


@model("foe_street_sweeper")
def street_sweeper(m):
    # A road sweeper with two great brushes out in front, like a crab with a grudge against litter.
    for i, (x, r) in enumerate(((0.125, 0.112), (-0.31, 0.112))):
        def pair(s, x=x, r=r, i=i):
            w = m.part("wheel_%d%s" % (i, "l" if s > 0 else "r"), (x, s * 0.2, r))
            w.rolls(r)
            tyre(w, r, 0.095, s, "orange", 10)
        both(pair)
        m.cyl(0.02, 0.36, (x, 0, r), axis="y", mat="iron", seg=8, bevel=0)
    lorry = m.part("lorry")
    lorry.bobs(0.006)
    lorry.box((0.76, 0.24, 0.08), (-0.1, 0, 0.16), mat="dark")
    lorry.box((0.72, 0.42, 0.045), (-0.11, 0, 0.222), mat="orange", bevel=0.008)
    # The hopper, higher at the back.
    lorry.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-0.45, 0.212, 0.24), (-0.46, 0.212, 0.5), (-0.44, 0.17, 0.595), (-0.02, 0.17, 0.555), (0.0, 0.212, 0.47), (0.0, 0.212, 0.24))], mat="works_grey", bevel=0.014)
    for x in (-0.31, -0.155):
        both(lambda s: lorry.box((0.03, 0.02, 0.27), (x, s * 0.213, 0.37), mat="works_grey", bevel=0.004))
    lorry.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-0.045, 0.22, 0.24), (-0.045, 0.22, 0.475), (-0.05, 0.178, 0.567), (0.006, 0.178, 0.562), (0.008, 0.22, 0.475), (0.008, 0.22, 0.24))], mat="orange", bevel=0.008)
    lorry.box((0.2, 0.26, 0.022), (-0.29, 0, 0.592), (0, 5.4, 0), mat="steel_dark", bevel=0.004)
    for i in range(5):
        lorry.box((0.02, 0.22, 0.02), (-0.36 + i * 0.035, 0, 0.608 - i * 0.0033), (0, 35, 0), mat="works_grey", bevel=0)

    def side(s):
        out = "y" if s > 0 else "-y"
        # A dented inspection hatch, and ladders of rivets.
        lorry.box((0.1, 0.014, 0.12), (-0.232, s * 0.217, 0.4), (0, 3 * s, 0), mat="works_grey", bevel=0.005)
        lorry.box((0.03, 0.014, 0.012), (-0.2, s * 0.227, 0.4), mat="steel", bevel=0.002)
        lorry.box((0.4, 0.012, 0.026), (-0.245, s * 0.217, 0.292), mat="orange", bevel=0.003)
        studs(lorry, [(x, s * 0.223, z) for x in (-0.31, -0.155) for z in (0.26, 0.34, 0.42, 0.49)], 0.011, out, "steel")
        studs(lorry, [(-0.018, s * 0.22, z) for z in (0.28, 0.37, 0.45)], 0.011, out, "steel")
        for x, a0, a1 in ((-0.31, -74, 74), (0.125, -74, 74)):
            arc(lorry, [(0.136, -0.055 if s > 0 else -0.045), (0.136, 0.045 if s > 0 else 0.055)], a0, a1, 0.018, (x, s * 0.2, 0.112), "works_grey", 6, 0.003, "y")
        # A water tank between the wheels, and a lamp at each corner behind.
        lorry.cyl(0.052, 0.17, (-0.095, s * 0.185, 0.145), axis="x", mat="works_grey", seg=12, bevel=0.01)
        lorry.cyl(0.055, 0.02, (-0.095, s * 0.185, 0.145), axis="x", mat="orange", seg=12, bevel=0)
        tail_lamp(lorry, (-0.468, s * 0.17, 0.27), 0.02)
        # The cab's side window and door.
        lorry.hull([(x, s * (y + d), z) for d in (-0.012, 0.006) for x, y, z in ((0.06, 0.197, 0.375), (0.06, 0.182, 0.5), (0.17, 0.182, 0.5), (0.225, 0.197, 0.375))], mat="glass_dark", bevel=0.002)
        lorry.box((0.15, 0.012, 0.09), (0.125, s * 0.2, 0.3), mat="works_grey", bevel=0.004)
        lorry.box((0.03, 0.014, 0.011), (0.08, s * 0.207, 0.325), mat="steel", bevel=0.002)
        lorry.rod((0.235, s * 0.18, 0.46), (0.28, s * 0.232, 0.46), 0.006, "iron", seg=5)
        lorry.box((0.014, 0.036, 0.075), (0.28, s * 0.234, 0.45), mat="orange", bevel=0.004)
        # Lamps for eyes.
        lamp(lorry, (0.262, s * 0.135, 0.272), 0.028, deep=0.03)
        # The brush, on an arm, with a motor on top. They turn inwards.
        at = Vector((0.375, s * 0.19, 0))
        lorry.beam((0.2, s * 0.1, 0.18), at + Vector((0, 0, 0.215)), (0.04, 0.035), mat="works_grey")
        lorry.rod((0.27, s * 0.08, 0.24), at + Vector((-0.02, -s * 0.01, 0.25)), 0.012, "chrome", seg=7)
        lorry.cyl(0.036, 0.09, at + Vector((0, 0, 0.235)), mat="steel_dark", seg=12)
        lorry.cyl(0.044, 0.014, at + Vector((0, 0, 0.206)), mat="iron", seg=12, bevel=0)
        lorry.cyl(0.016, 0.03, at + Vector((0, 0, 0.29)), mat="steel", seg=6)
        lorry.pipe([at + Vector((0, 0, 0.27)), at + Vector((-0.03, -s * 0.04, 0.31)), Vector((0.29, s * 0.09, 0.27)), Vector((0.25, s * 0.07, 0.22))], 0.011, "rubber", 6, 3)
        brush = lorry.part("brush_" + ("left" if s > 0 else "right"), at + Vector((0, 0, 0.12)), (s * -4, 5, 0))
        brush.spins("z", -0.9 * s)
        brush.cyl(0.026, 0.1, (0, 0, 0.05), mat="steel", seg=10)
        brush.lathe([(0, -0.02), (0.112, -0.02), (0.118, 0.0), (0.108, 0.03), (0.06, 0.05), (0, 0.05)], mat="orange", seg=20)
        brush.lathe([(0.112, 0.014), (0.121, 0.014), (0.121, -0.012), (0.112, -0.012)], mat="works_grey", seg=20)
        for (x, y, _), _a in ring_of(5, 0.075):
            brush.cyl(0.009, 0.02, (x, y, 0.044), mat="steel", seg=6, bevel=0)
        luck = random.Random(7)
        for ring, (count, r0, r1, low) in enumerate(((22, 0.103, 0.158, -0.108), (12, 0.07, 0.1, -0.11))):
            for i in range(count):
                a = math.tau * (i + luck.random() * 0.4) / count
                far, bend = r1 + luck.random() * 0.016 - 0.008, a - 0.14 * s
                p, q = Vector((math.cos(a) * r0, math.sin(a) * r0, -0.012)), Vector((math.cos(bend) * far, math.sin(bend) * far, low))
                brush.beam(p, q, (0.03, 0.012), mat=("straw", "sand_dark", "straw")[i % 3], bevel=0, taper=(1.25, 0.6))
    both(side)
    # The cab: one great window, and a small mouth under it.
    lorry.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.02, 0.2, 0.22), (0.02, 0.198, 0.4), (0.02, 0.178, 0.53), (0.175, 0.178, 0.53), (0.25, 0.198, 0.37), (0.262, 0.2, 0.22))], mat="works_grey", bevel=0.012)
    lorry.box((0.17, 0.34, 0.02), (0.1, 0, 0.535), mat="orange", bevel=0.005)
    lorry.hull([(x + d, s * y, z) for d in (-0.012, 0.008) for s in (-1, 1) for x, y, z in ((0.247, 0.17, 0.385), (0.188, 0.155, 0.51))], mat="glass_dark", bevel=0.002)
    for s, turn in ((-1, 24), (1, 24)):
        lorry.rod((0.262, s * 0.06, 0.375), (0.232, s * 0.06 + 0.06, 0.45), 0.0045, "black", seg=5)
    lorry.box((0.016, 0.38, 0.022), (0.257, 0, 0.352), mat="orange", bevel=0.004)
    grille(lorry, (0.15, 0.07), 3, (0.262, 0, 0.29), frame="steel_dark", slat="steel")
    lorry.box((0.05, 0.4, 0.05), (0.262, 0, 0.2), mat="orange", bevel=0.008)
    for i in range(5):
        lorry.slab([(-0.02, -0.024), (0.012, -0.024), (0.03, 0.024), (-0.002, 0.024)], 0.006, (0.2885, -0.15 + i * 0.075, 0.2), plane="yz", mat="black", bevel=0)
    beacon(lorry, "beacon", (0.08, 0.0, 0.545), 0.034, 0.064, "glow_orange", 0.8)
    # The pipe that sucks it all up, a chimney, and stripes on its behind.
    lorry.pipe([(0.06, 0, 0.1), (-0.02, 0, 0.08), (-0.1, 0, 0.12)], 0.05, "rubber", 10, 3)
    lorry.box((0.1, 0.3, 0.05), (0.03, 0, 0.055), mat="steel_dark", bevel=0.008)
    lorry.cyl(0.019, 0.14, (0.034, -0.15, 0.6), mat="iron", seg=10, bevel=0)
    lorry.tube(0.026, 0.09, 0.007, (0.034, -0.15, 0.66), mat="steel", seg=11)
    lorry.box((0.02, 0.36, 0.2), (-0.462, 0, 0.42), (0, 2, 0), mat="works_grey", bevel=0.006)
    lorry.box((0.024, 0.16, 0.014), (-0.476, 0, 0.36), mat="steel", bevel=0.003)
    both(lambda s: lorry.box((0.026, 0.03, 0.05), (-0.468, s * 0.12, 0.52), mat="steel_dark", bevel=0.005))
    lorry.box((0.03, 0.42, 0.05), (-0.462, 0, 0.205), mat="orange", bevel=0.006)
    for i in range(6):
        lorry.slab([(-0.022, -0.024), (0.01, -0.024), (0.028, 0.024), (-0.004, 0.024)], 0.006, (-0.479, -0.175 + i * 0.07, 0.205), plane="yz", mat="white", bevel=0)
    # A cone it picked up somewhere, and is rather proud of.
    cone = lorry.part("cone", (-0.12, 0.07, 0.578), (6, 8, 0))
    cone.sways("x", 2.5, 1.4)
    cone.box((0.092, 0.092, 0.01), mat="orange", bevel=0.002)
    cone.lathe([(0.036, 0.004), (0.028, 0.036), (0.0, 0.036)], mat="orange", seg=12)
    cone.lathe([(0.0285, 0.034), (0.0195, 0.066), (0.0, 0.066)], mat="white", seg=12)
    cone.lathe([(0.0195, 0.065), (0.009, 0.104), (0.0, 0.106)], mat="orange", seg=12)
    m.joint("muzzle", (0.42, 0, 0.15), on=lorry)


@model("foe_traffic_light")
def traffic_light(m):
    # Somebody set a crossing in concrete and then took away the crossing. It's red whichever way you come.
    m.box((0.74, 0.74, 0.27), (0, 0, 0.135), mat="concrete", bevel=0.028, taper=(0.95, 0.95))
    m.box((0.46, 0.46, 0.03), (0, 0, 0.28), mat="concrete", bevel=0.01)
    for x, y, r, tall in ((0.36, -0.3, 0.05, 0.05), (-0.35, 0.33, 0.06, 0.04), (0.2, 0.365, 0.05, 0.03)):
        m.ball(r, (x, y, 0.03), mat="moss", squash=(1.1, 1.1, tall / r), seg=8)
    m.pipe([(0.369, 0.09, 0.02), (0.366, 0.13, 0.09), (0.362, 0.1, 0.16), (0.356, 0.15, 0.24), (0.34, 0.16, 0.268), (0.27, 0.13, 0.273)], 0.0045, "dark", 4, 1)

    def corner(x, y):
        # Black and yellow on the corners, so that nobody walks into it.
        for i in range(4):
            z = 0.045 + i * 0.06
            k = 0.371 - z * 0.066
            mat = "yellow" if i % 2 else "black"
            m.box((0.1, 0.012, 0.06), (x * (k - 0.068), y * (k - 0.0015), z), (y * 2.0, 0, 0), mat=mat, bevel=0)
            m.box((0.012, 0.1, 0.06), (x * (k - 0.0015), y * (k - 0.068), z), (0, x * -2.0, 0), mat=mat, bevel=0)
        m.pipe([(x * 0.27, y * 0.2, 0.26), (x * 0.27, y * 0.2, 0.315), (x * 0.2, y * 0.27, 0.315), (x * 0.2, y * 0.27, 0.26)], 0.0125, "iron", 6, 2)
    for x in (-1, 1):
        for y in (-1, 1):
            corner(x, y)
    # A foot of plate, bolted down by the short post.
    m.box((0.3, 0.3, 0.026), (0, 0, 0.305), mat="navy", bevel=0.006)
    for x in (-0.115, 0.115):
        for y in (-0.115, 0.115):
            m.bolt(0.02, 0.026, (x, y, 0.326), mat="steel")
    m.cyl(0.062, 0.2, (0, 0, 0.4), mat="navy", seg=16)
    m.lathe([(0, 0), (0.092, 0), (0.07, 0.04), (0, 0.04)], (0, 0, 0.316), mat="steel_dark", seg=16)
    for a in (45, 135, 225, 315):
        w = math.radians(a)
        m.slab([(0.05, 0.0), (0.13, 0.0), (0.05, 0.09)], 0.014, (0, 0, 0.316), (0, 0, a), plane="xz", mat="navy", bevel=0.002)
    # The box that thinks, with a frame that holds a set of lights on every side.
    m.box((0.17, 0.17, 0.4), (0, 0, 0.66), (0, 0, 45), mat="navy", bevel=0.012)
    m.box((0.2, 0.2, 0.03), (0, 0, 0.47), (0, 0, 45), mat="steel_dark", bevel=0.006)
    m.box((0.2, 0.2, 0.034), (0, 0, 0.868), (0, 0, 45), mat="navy", bevel=0.008, taper=(0.86, 0.86))
    for a in (45, 135, 225, 315):
        w = math.radians(a)
        way = Vector((math.cos(w), math.sin(w), 0))
        m.box((0.012, 0.1, 0.14), way * 0.088 + Vector((0, 0, 0.62)), (0, 0, a), mat="steel_dark", bevel=0.004)
        studs(m, [way * 0.094 + Vector((-way.y * y, way.x * y, z)) for y in (-0.036, 0.036) for z in (0.565, 0.675)], 0.0105, way, "steel")

    def lights(p):
        # One set, facing +X, hung from the middle of its top bracket at 0.
        p.box((0.1, 0.15, 0.4), (0.03, 0, -0.17), mat="navy", bevel=0.014)
        p.box((0.014, 0.21, 0.46), (0.045, 0, -0.17), mat="black", bevel=0.005)
        for y in (-0.101, 0.101):
            p.box((0.005, 0.009, 0.45), (0.053, y, -0.17), mat="white", bevel=0)
        for z in (0.055, -0.395):
            p.box((0.005, 0.21, 0.009), (0.053, 0, z), mat="white", bevel=0)
        p.box((0.06, 0.15, 0.39), (0.075, 0, -0.17), mat="navy", bevel=0.01)
        for i, glow in enumerate(("glow_red", "sand_dark", "patina_dark")):
            z = -0.045 - i * 0.125
            p.cyl(0.055, 0.014, (0.107, 0, z), axis="x", mat="black", seg=16, bevel=0)
            p.dome(0.046, (0.112, 0, z), axis="x", mat=glow, squash=(1, 1, 0.55), seg=13)
            # A hood over it, from one side round the top to the other.
            grid = []
            for d, r in ((0.106, 0.058), (0.166, 0.056)):
                grid.append([(d - (0.036 * (1 - math.sin(b)) if d > 0.15 else 0), math.cos(b) * r, z + math.sin(b) * r) for b in (math.radians(-15 + 210 * k / 10) for k in range(11))])
            sheet(p, grid[::-1], 0.007, "black", 0)
    for i, a in enumerate((0, 90, 180, 270)):
        w = math.radians(a)
        way = Vector((math.cos(w), math.sin(w), 0))
        m.beam(way * 0.06 + Vector((0, 0, 0.835)), way * 0.155 + Vector((0, 0, 0.835)), (0.05, 0.036), mat="steel_dark")
        if a != 90:
            m.beam(way * 0.06 + Vector((0, 0, 0.51)), way * 0.15 + Vector((0, 0, 0.51)), (0.05, 0.036), mat="steel_dark")
            spare(m, lights, way * 0.15 + Vector((0, 0, 0.845)), (0, 0, a))
        else:
            # One has lost its bottom bolt, and hangs by the other.
            loose = m.part("loose", way * 0.155 + Vector((0, 0, 0.845)), (0, 0, a))
            loose.sways("x", 5, 2.4)
            loose.cyl(0.02, 0.05, (0.02, 0, 0.0), axis="x", mat="steel", seg=8)
            spare(loose, lights, (0, 0, 0), (9, -5, 0))
            m.rod(way * 0.06 + Vector((0, 0, 0.51)), way * 0.115 + Vector((0, 0, 0.505)), 0.013, "rust", seg=7)
        # Red wires, from each to the box.
        side = Vector((-way.y, way.x, 0))
        m.pipe([way * 0.15 + side * 0.03 + Vector((0, 0, 0.5)), way * 0.17 + side * 0.05 + Vector((0, 0, 0.435)), way * 0.11 + side * 0.06 + Vector((0, 0, 0.4)), way * 0.055 + side * 0.02 + Vector((0, 0, 0.44))], 0.0085, "red", 5, 3)
    # On top, the lens that does the harm.
    m.cyl(0.05, 0.03, (0, 0, 0.895), mat="steel_dark", seg=16)
    m.ring(0.044, 0.011, (0, 0, 0.912), mat="brass", seg=16, sides=6)
    m.dome(0.04, (0, 0, 0.91), mat="glow_red", squash=(1, 1, 0.9), seg=14)
    # A button to press, for all the good that does, and the cable that feeds it.
    m.box((0.045, 0.075, 0.11), (0.27, -0.03, 0.35), mat="yellow", bevel=0.008)
    m.rod((0.27, -0.03, 0.28), (0.27, -0.03, 0.32), 0.017, "steel_dark", seg=8)
    m.cyl(0.02, 0.014, (0.294, -0.03, 0.33), axis="x", mat="steel", seg=12, bevel=0)
    m.box((0.006, 0.05, 0.026), (0.294, -0.03, 0.375), mat="black", bevel=0)
    m.pipe([(-0.05, -0.05, 0.4), (-0.11, -0.13, 0.33), (-0.15, -0.26, 0.3), (-0.15, -0.35, 0.285), (-0.15, -0.375, 0.2), (-0.16, -0.38, 0.08), (-0.2, -0.4, 0.02), (-0.3, -0.42, 0.016)], 0.018, "rubber", 7, 3)
    m.cyl(0.026, 0.04, (-0.32, -0.424, 0.027), (0, 0, 8), axis="x", mat="orange", seg=10)
    for y in (-0.01, 0.01):
        m.rod((-0.34, -0.427 + y, 0.027), (-0.365, -0.43 + y, 0.027), 0.005, "brass", seg=5)
    m.joint("muzzle", (0, 0, 0.93))


@model("foe_parking_warden")
def parking_warden(m):
    # All cap, moustache and boots. The clamp is for you.
    hips = m.part("hips", (0, 0, 0.42))
    hips.bobs(0.018)
    hips.cyl(0.052, 0.13, (0, 0, 0), axis="y", mat="iron", seg=12)
    hips.box((0.1, 0.11, 0.06), (0, 0, 0.02), mat="navy")
    coat = hips.part("coat", (0, 0, 0.04), (0, 2, 0))
    coat.swings("z", 5, 0.0)
    # A tunic with brass buttons, narrow at the belt.
    skirt = [(0.075, -0.075), (0.098, -0.07), (0.075, 0.03), (0.0, 0.03)]
    coat._shaped(skirt, 14, (0, 0, 0), (0, 0, 0), "navy", (0.95, 1.15, 1))
    chest = [(0.0, 0.02), (0.076, 0.02), (0.098, 0.1), (0.106, 0.17), (0.098, 0.225), (0.06, 0.262), (0.0, 0.27)]
    coat._shaped(chest, 18, (0, 0, 0), (0, 0, 0), "navy", (0.92, 1.18, 1))
    coat._shaped([(0.074, 0.008), (0.084, 0.01), (0.084, 0.04), (0.074, 0.042)], 18, (0, 0, 0), (0, 0, 0), "white", (0.95, 1.16, 1))
    coat.box((0.014, 0.05, 0.042), (0.079, 0, 0.025), mat="brass", bevel=0.005)

    def front(y, z, lift=0.0):
        """On the front of the chest."""
        for (r0, z0), (r1, z1) in zip(chest[1:], chest[2:]):
            if z0 <= z <= z1:
                r = r0 + (r1 - r0) * (z - z0) / (z1 - z0)
                return Vector((math.sqrt(max(1 - (y / (r * 1.18)) ** 2, 0)) * r * 0.92 + lift, y, z))
    coat.pipe([front(0.0, z, -0.001) for z in (0.045, 0.1, 0.17, 0.225)], 0.0035, "dark", 4, 1)
    both(lambda s: studs(coat, [front(s * 0.026, z) for z in (0.07, 0.115, 0.16, 0.205)], 0.0105, "x", "brass"))
    # A strap across him for the ticket machine, and a radio that nobody answers.
    coat.pipe([front(-0.085, 0.235, 0.001), front(-0.04, 0.17, 0.003), front(0.02, 0.1, 0.003), front(0.066, 0.045, 0.004)], 0.0085, "white", 5, 2)
    coat.pipe([(-0.075, -0.07, 0.235), (-0.1, -0.02, 0.17), (-0.09, 0.04, 0.1), (-0.05, 0.08, 0.045)], 0.0085, "white", 5, 2)
    coat.box((0.028, 0.042, 0.055), front(0.07, 0.17, 0.006), (0, 0, 35), mat="black", bevel=0.005)
    coat.rod(front(0.078, 0.19, 0.004), front(0.078, 0.19, 0.004) + Vector((0, 0, 0.06)), 0.004, "black", seg=5)
    coat.box((0.055, 0.09, 0.085), (-0.095, 0.035, 0.035), mat="black", bevel=0.007)
    coat.box((0.02, 0.06, 0.012), (-0.118, 0.035, 0.05), mat="cream", bevel=0)
    coat.pipe([(-0.123, 0.035, 0.05), (-0.138, 0.035, 0.02), (-0.13, 0.037, -0.03), (-0.14, 0.036, -0.07)], 0.004, "cream", 4, 2)
    grille(coat, (0.07, 0.05), 3, (-0.092, 0, 0.17), (0, 0, 180), "dark")
    # A white collar, and a thin neck.
    coat.cyl(0.036, 0.07, (0, 0, 0.285), mat="iron", seg=12)
    coat._shaped([(0.05, 0.25), (0.074, 0.252), (0.066, 0.3), (0.052, 0.3)], 16, (0, 0, 0), (0, 0, 0), "white", (0.95, 1.1, 1))
    both(lambda s: coat.slab([(0, 0.298), (s * 0.05, 0.285), (s * 0.04, 0.24), (s * 0.006, 0.262)], 0.01, (0.07, 0, 0), (0, -9, s * 14), plane="yz", mat="white", bevel=0.002))
    coat.hull([(0.074, -0.01, 0.268), (0.074, 0.01, 0.268), (0.092, -0.017, 0.205), (0.092, 0.017, 0.205), (0.095, 0, 0.185), (0.083, -0.01, 0.262), (0.083, 0.01, 0.262), (0.101, 0, 0.21), (0.08, 0, 0.2)], mat="black", bevel=0.001)
    # The head.
    head = coat.part("head", (0, 0, 0.312))
    head.sways("z", 13, 3.6)
    head.lathe([(0, 0), (0.05, 0), (0.077, 0.022), (0.083, 0.06), (0.081, 0.142), (0, 0.142)], mat="navy", seg=16, bevel=0.004)
    head.box((0.03, 0.128, 0.042), (0.071, 0, 0.083), mat="black", bevel=0.008)
    for s in (-1, 1):
        head.ball(0.0215, (0.083, s * 0.034, 0.082), mat="glow_red", seg=10)
        head.cyl(0.024, 0.03, (0.005, s * 0.082, 0.07), axis="y", mat="steel_dark", seg=10)
        # Half of a moustache, made of grille bars.
        for i in range(5):
            x, y, f = 0.094 - i * i * 0.0022, 0.01 + i * 0.0185, i / 4
            head.beam((x, s * y, 0.062 - f * 0.014), (x + 0.02, s * (y + 0.007), 0.006 - f * 0.012 + (i == 4) * 0.02), (0.0165, 0.017), mat="white", bevel=0.002)
        head.beam((0.092, 0, 0.056), (0.066, s * 0.082, 0.04), (0.012, 0.014), mat="white", bevel=0.002)
    head.cyl(0.015, 0.03, (0.096, 0, 0.066), axis="x", mat="steel", seg=9)
    # The cap: a chequered band, a wide white top, and a peak.
    head._shaped([(0.081, 0.0), (0.09, 0.0), (0.092, 0.034), (0.0, 0.034)], 20, (0, 0, 0.118), (0, 0, 0), "navy", (1, 1, 1))
    for i in range(20):
        w = math.radians(i * 18)
        head.box((0.004, 0.028, 0.0125), (math.cos(w) * 0.091, math.sin(w) * 0.091, 0.1285 + 0.0125 * (i % 2)), (0, 0, i * 18), mat="white", bevel=0)
    top = head.part("cap", (0, 0, 0.149), (0, -9, 0))
    top._shaped([(0.0, -0.002), (0.088, -0.002), (0.118, 0.028), (0.14, 0.036), (0.138, 0.05), (0.11, 0.06), (0.05, 0.066), (0, 0.067)], 24, (0.0, 0, 0), (0, 0, 0), "white", (1, 1.04, 1))
    top.ring(0.139, 0.0065, (0.0, 0, 0.042), mat="navy", seg=24, sides=5)
    top.slab([(-0.022, 0.024), (0.022, 0.024), (0.024, 0.0), (0, -0.026), (-0.024, 0.0)], 0.012, (0.112, 0, 0.016), (0, 48, 0), plane="yz", mat="brass", bevel=0.002)
    grid = []
    for r, z in ((0.084, 0.004), (0.112, 0.0), (0.133, -0.01)):
        grid.append([(math.cos(b) * r, math.sin(b) * r * 0.9, z + 0.121 - 0.01 * math.sin(b) ** 2) for b in (math.radians(-66 + 132 * k / 10) for k in range(11))])
    sheet(head, grid, 0.009, "black", 0.002)
    both(lambda s: studs(head, [(0.03, s * 0.088, 0.124)], 0.0125, "y" if s > 0 else "-y", "brass"))

    # The left arm holds out the clamp.
    arm = coat.part("arm_left", (0, 0.132, 0.205))
    arm.swings("y", 5, 0.5)
    arm.sways("y", 3, 2.6)
    arm.dome(0.046, (0, -0.002, 0.004), axis=(0, 0.75, 0.66), mat="navy", seg=12)
    arm.box((0.06, 0.05, 0.01), (0, -0.008, 0.045), (14, 0, 0), mat="brass", bevel=0.003)
    arm.cyl(0.032, 0.05, (0, 0.012, 0), axis="y", mat="iron", seg=10)
    elbow, wrist = Vector((0.03, 0.055, -0.135)), Vector((0.17, 0.05, -0.155))
    arm.limb((0, 0.018, 0), elbow, 0.026, "navy", r2=0.021, seg=9)
    arm.ball(0.0265, elbow, mat="iron", seg=9)
    arm.limb(elbow, wrist, 0.021, "navy", r2=0.017, seg=9)
    arm.cyl(0.026, 0.026, wrist - Vector((0.012, 0, 0)), axis=wrist - elbow, mat="white", seg=10)
    arm.ball(0.026, wrist + Vector((0.014, 0, 0)), mat="white", seg=10)
    grip = wrist + Vector((0.022, 0.004, 0.0))
    clamp = arm.part("clamp", grip, (0, 0, 12))
    clamp.sways("x", 5, 1.7)
    clamp.rod((0, 0, -0.028), (0, 0, 0.03), 0.012, "black", seg=8)
    hub = Vector((0.108, 0, 0.0))
    jaw = [hub + Vector((math.cos(b) * 0.11, 0, math.sin(b) * 0.11)) for b in (math.radians(48 + 264 * i / 12) for i in range(13))]
    clamp.pipe(jaw, 0.023, "yellow", 7, 1)
    clamp.slab([(-0.118, -0.036), (-0.045, -0.085), (0.052, -0.062), (0.062, 0.045), (-0.022, 0.085), (-0.118, 0.038)], 0.018, hub + Vector((-0.012, 0, 0)), plane="xz", mat="yellow", bevel=0.004)
    both(lambda s: clamp.cyl(0.036, 0.01, hub + Vector((0, s * 0.012, 0)), axis="y", mat="black", seg=14, bevel=0))
    both(lambda s: clamp.ring(0.024, 0.0055, hub + Vector((0, s * 0.018, 0)), axis="y", mat="red", seg=12, sides=5))
    for b in (48, 312):
        w = math.radians(b)
        clamp.beam(hub + Vector((math.cos(w) * 0.11, 0, math.sin(w) * 0.11)), hub + Vector((math.cos(w) * 0.075, 0, math.sin(w) * 0.075)), (0.044, 0.024), mat="steel", bevel=0.003)
    clamp.box((0.045, 0.05, 0.036), hub + Vector((-0.105, 0, 0.062)), (0, 30, 0), mat="steel_dark", bevel=0.005)
    m.joint("muzzle", hub + Vector((0.115, 0, 0)), (0, 0, -12), on=clamp)
    # The right one holds a pad of tickets, already filled in.
    arm2 = coat.part("arm_right", (0, -0.132, 0.205))
    arm2.swings("y", 12, 0.0)
    arm2.dome(0.046, (0, 0.002, 0.004), axis=(0, -0.75, 0.66), mat="navy", seg=12)
    arm2.box((0.06, 0.05, 0.01), (0, 0.008, 0.045), (-14, 0, 0), mat="brass", bevel=0.003)
    arm2.cyl(0.032, 0.05, (0, -0.012, 0), axis="y", mat="iron", seg=10)
    elbow, wrist = Vector((-0.025, -0.055, -0.13)), Vector((0.085, -0.03, -0.09))
    arm2.limb((0, -0.018, 0), elbow, 0.026, "navy", r2=0.021, seg=9)
    arm2.ball(0.0265, elbow, mat="iron", seg=9)
    arm2.limb(elbow, wrist, 0.021, "navy", r2=0.017, seg=9)
    arm2.cyl(0.026, 0.026, wrist - Vector((0.012, 0.003, 0.004)), axis=wrist - elbow, mat="white", seg=10)
    arm2.ball(0.025, wrist + Vector((0.014, 0.004, 0.004)), mat="white", seg=10)
    pad = arm2.part("pad", wrist + Vector((0.05, 0.012, 0.022)), (12, 34, 12))
    pad.box((0.088, 0.066, 0.014), mat="yellow", bevel=0.003)
    pad.box((0.08, 0.058, 0.006), (0.002, 0, 0.009), mat="cream", bevel=0)
    for i in range(3):
        pad.box((0.007, 0.038 - i * 0.008, 0.002), (0.022 - i * 0.02, 0.004 * i, 0.0125), mat="black", bevel=0)

    def leg(s):
        hip, knee, foot, thigh, shin = limbs(hips, "l", s, (0, 0.05, -0.005), (0.035, 0.062, -0.185), (-0.012, 0.066, -0.36))
        hip.ball(0.034, mat="iron", seg=10)
        hip.limb((0, 0, 0), thigh, 0.03, "navy", r2=0.023, seg=10)
        hip.rod(Vector((0.004, s * 0.027, -0.02)), thigh + Vector((0, s * 0.021, 0.02)), 0.0035, "white", seg=4)
        knee.cyl(0.0265, 0.052, axis="y", mat="iron", seg=11)
        knee.limb((0, 0, 0), shin, 0.0165, "steel_dark", r2=0.015, seg=8)
        knee.rod((-0.018, 0, -0.03), shin + Vector((-0.016, 0, 0.05)), 0.0065, "chrome", seg=6)
        # Boots, polished, two sizes up.
        way = shin.normalized()
        knee.cyl(0.03, 0.085, shin - way * 0.045, axis=way, mat="black", r2=0.026, seg=11, bevel=0.004)
        knee.cyl(0.0335, 0.012, shin - way * 0.085, axis=way, mat="black", seg=11, bevel=0)
        foot.ball(0.0325, (0, 0, -0.008), mat="black", seg=10)
        foot.hull([(x, y * q, z) for q in (-1, 1) for x, y, z in ((-0.04, 0.026, -0.042), (0.1, 0.036, -0.042), (0.055, 0.041, -0.042), (-0.034, 0.024, 0.004), (0.03, 0.026, 0.008), (0.086, 0.028, -0.014), (0.108, 0.02, -0.03))], mat="black", bevel=0.007)
        foot.box((0.15, 0.076, 0.012), (0.033, 0, -0.049), mat="rubber", bevel=0.003)
        foot.box((0.04, 0.062, 0.016), (-0.02, 0, -0.05), mat="rubber", bevel=0.002)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=24, lift=38)
    both(leg)


@model("foe_number_nine")
def number_nine(m):
    # The last tram, on somebody's tank tracks. The lights are still on, and it doesn't stop any more.
    def side(s):
        crawler(m, s, 0.285, (-0.46, 0.108), (0.4, 0.108), 0.165, 3, 0.125, "steel_dark")
        m.box((1.0, 0.18, 0.024), (-0.03, s * 0.285, 0.298), mat="tram")
        for x, turn in ((0.51, 32), (-0.57, -32)):
            m.box((0.1, 0.18, 0.022), (x, s * 0.285, 0.272), (0, turn, 0), mat="tram")
        m.box((0.8, 0.022, 0.07), (-0.03, s * 0.375, 0.262), mat="tram", bevel=0.006)
        m.box((0.8, 0.026, 0.014), (-0.03, s * 0.376, 0.232), mat="cream", bevel=0.002)
        studs(m, [(-0.38 + i * 0.1, s * 0.386, 0.268) for i in range(8)], 0.013, "y" if s > 0 else "-y", "steel")
    both(side)
    m.box((1.0, 0.4, 0.17), (-0.03, 0, 0.2), mat="dark")
    tram = m.part("tram")
    tram.sways("x", 0.7, 1.9)
    wide, back, front = 0.262, -0.635, 0.545

    def nose(z0, z1, grow, mat, bevel, stub=0.0):
        """A slice of the whole tram, seen from above: square behind and narrower in front."""
        line = [(back - grow, 0.2 + grow), (back + 0.05, wide + grow), (front, wide + grow), (front + 0.118 + grow - stub, 0.15 + grow * 0.6)]
        tram.hull([(x, s * y, z) for s in (-1, 1) for x, y in line for z in (z0, z1)], mat=mat, bevel=bevel)
    nose(0.3, 0.52, 0.0, "tram", 0.01)
    nose(0.3, 0.325, 0.012, "tram", 0.005)
    nose(0.505, 0.525, 0.012, "cream", 0.005)
    nose(0.52, 0.735, -0.022, "dark", 0.0)
    nose(0.732, 0.765, 0.014, "cream", 0.006)
    nose(0.762, 0.8, 0.03, "tram", 0.012)
    tram.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((back + 0.02, 0.2, 0.795), (front + 0.09, 0.17, 0.795), (front, 0.24, 0.795), (back + 0.06, 0.24, 0.795), (back + 0.09, 0.13, 0.842), (front + 0.0, 0.13, 0.842))], mat="tram", bevel=0.012)
    # A raised roof along the middle, with a row of little lights.
    tram.box((0.86, 0.2, 0.05), (-0.07, 0, 0.862), mat="cream", bevel=0.004)
    tram.box((0.92, 0.25, 0.022), (-0.07, 0, 0.895), mat="tram", taper=(0.97, 0.8), bevel=0.006)
    both(lambda s: [tram.box((0.07, 0.012, 0.024), (-0.42 + i * 0.1, s * 0.099, 0.864), mat="glow_amber" if i % 3 != 1 else "glass_dark", bevel=0) for i in range(8)])

    def pane(p, across, high, dead=False, someone=False):
        # A window that faces +X, with a lamp burning somewhere behind it.
        p.box((0.012, across, high), mat="glass_dark", bevel=0)
        if not dead:
            p.box((0.004, across * 0.82, 0.014), (0.0065, 0, high * 0.36), mat="glow_amber", bevel=0)
            p.lathe([(0.018, 0), (0.012, 0.006), (0, 0.008)], (0.0055, across * 0.12, high * 0.17), axis="x", mat="glow_amber", seg=8)
        p.box((0.005, across * 0.34, high * 0.42), (0.007, -across * 0.2, -high * 0.29), mat="black", bevel=0)
        if someone:      # Still waiting for their stop.
            p.cyl(0.02, 0.005, (0.0072, -across * 0.2, high * 0.02), axis="x", mat="black", seg=10, bevel=0)
            p.box((0.005, 0.056, 0.007), (0.0072, -across * 0.2, high * 0.11), mat="black", bevel=0)
            p.box((0.005, 0.034, 0.026), (0.0072, -across * 0.2, high * 0.18), mat="black", bevel=0)

    def flank(s):
        out = "y" if s > 0 else "-y"
        n, a, b = 7, back + 0.075, front - 0.01
        step = (b - a) / n
        for i in range(n):
            x = a + step * (i + 0.5)
            spare(tram, lambda p: pane(p, step - 0.034, 0.18, (i * 3 + (s > 0)) % 7 == 2, (i, s) == (4, -1)), (x, s * 0.245, 0.628), (0, 0, 90 * s))
            tram.box((step - 0.03, 0.012, 0.01), (x, s * 0.254, 0.668), mat="cream", bevel=0)
        for i in range(n + 1):
            tram.box((0.032, 0.03, 0.215), (a + step * i, s * 0.249, 0.628), mat="cream", bevel=0)
        # Panels below, and a bar of rust where the rain gets in.
        for i in range(5):
            x = a + (b - a) * (i + 0.5) / 5
            tram.box(((b - a) / 5 - 0.03, 0.014, 0.12), (x, s * 0.264, 0.42), mat="rust_dark" if (i, s) in ((1, -1), (3, 1)) else "tram", bevel=0.005)
        studs(tram, [(a + (b - a) * i / 10, s * 0.274, 0.342) for i in range(11)], 0.0105, out, "steel")
        # Round the corner in front.
        slant = math.degrees(math.atan2(wide - 0.15, 0.118))
        middle = Vector((front + 0.059, s * (wide + 0.15) / 2, 0))
        turn = s * (90 - slant)
        way = Vector((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
        spare(tram, lambda p: pane(p, 0.1, 0.18), middle - way * 0.016 + Vector((0, 0, 0.628)), (0, 0, turn))
        tram.box((0.032, 0.032, 0.215), (front + 0.108, s * 0.148, 0.628), (0, 0, turn / 2), mat="cream", bevel=0.004)
        tram.box((0.012, 0.11, 0.12), middle + way * 0.002 + Vector((0, 0, 0.42)), (0, 0, turn), mat="tram", bevel=0.004)
        # A gun under each front window.
        gun = Vector((front + 0.1, s * 0.128, 0.4))
        tram.box((0.05, 0.085, 0.085), gun + Vector((0.012, 0, 0)), mat="steel_dark", bevel=0.008)
        tram.cyl(0.034, 0.04, gun + Vector((0.05, 0, 0)), axis="x", mat="gunmetal", seg=12)
        tram.cyl(0.022, 0.07, gun + Vector((0.09, 0, 0)), axis="x", mat="steel", seg=12, bevel=0)
        tram.tube(0.033, 0.055, 0.011, gun + Vector((0.14, 0, 0)), axis="x", mat="steel", seg=12)
        tram.ring(0.024, 0.007, gun + Vector((0.088, 0, 0)), axis="x", mat="steel_dark", seg=10, sides=4)
        # Lamps behind, and a rail to swing on.
        tail_lamp(tram, (back - 0.008, s * 0.165, 0.355), 0.022)
        tram.pipe([(back - 0.0, s * 0.12, 0.38), (back - 0.03, s * 0.12, 0.4), (back - 0.03, s * 0.12, 0.66), (back - 0.0, s * 0.12, 0.68)], 0.009, "brass", 6, 2)
        tram.pipe([(front + 0.03, s * 0.255, 0.36), (front + 0.05, s * 0.268, 0.38), (front + 0.05, s * 0.268, 0.6), (front + 0.03, s * 0.255, 0.62)], 0.0075, "brass", 6, 2)
    both(flank)
    # The front: a wide window, the number, a lamp that isn't friendly, and where it says it's going.
    face = front + 0.118
    spare(tram, lambda p: pane(p, 0.25, 0.18), (face - 0.017, 0, 0.628), (0, 0, 0))
    tram.box((0.03, 0.02, 0.2), (face - 0.012, 0, 0.628), mat="cream", bevel=0.004)
    tram.cyl(0.08, 0.02, (face + 0.004, 0, 0.418), axis="x", mat="cream", seg=22, bevel=0.004)
    tram.cyl(0.07, 0.02, (face + 0.007, 0, 0.418), axis="x", mat="tram", seg=22, bevel=0)
    x = face + 0.019
    tram.ring(0.0245, 0.0108, (x, 0, 0.4375), axis="x", mat="white", seg=14, sides=6, squash=0.7)
    tram.pipe([(x, 0.0245, 0.44), (x, 0.0245, 0.41), (x, 0.0155, 0.384), (x, -0.005, 0.3725), (x, -0.024, 0.383)], 0.0105, "white", 6, 3)
    tram.box((0.05, 0.24, 0.06), (face - 0.01, 0, 0.79), mat="tram", bevel=0.008)
    tram.box((0.01, 0.2, 0.036), (face + 0.013, 0, 0.79), mat="cream", bevel=0.002)
    for y, w in ((-0.066, 0.036), (-0.018, 0.036), (0.022, 0.02), (0.06, 0.034)):
        tram.box((0.004, w, 0.02), (face + 0.019, y, 0.79), mat="black", bevel=0)
    tram.cyl(0.03, 0.05, (face - 0.05, 0, 0.845), axis="x", mat="iron", seg=12)
    lamp(tram, (face - 0.03, 0, 0.86), 0.036, deep=0.05)
    tram.box((0.03, 0.05, 0.03), (face - 0.05, 0, 0.83), mat="iron", bevel=0.004)
    bell = tram.part("bell", (face - 0.03, -0.12, 0.845))
    bell.sways("y", 14, 0.7)
    bell.lathe([(0.03, -0.036), (0.032, -0.03), (0.021, -0.008), (0.012, 0.0), (0, 0.002)], (0, 0, 0.012), mat="brass", seg=14)
    bell.ball(0.008, (0, 0, -0.03), mat="iron", seg=6)
    tram.pipe([(face - 0.07, -0.12, 0.8), (face - 0.07, -0.12, 0.862), (face - 0.03, -0.12, 0.867)], 0.007, "iron", 6, 2)
    # The cowcatcher: a comb of spikes, bent forwards.
    m.box((0.05, 0.62, 0.05), (0.6, 0, 0.27), mat="iron", bevel=0.008)
    m.box((0.034, 0.66, 0.03), (0.662, 0, 0.16), (0, -18, 0), mat="iron", bevel=0.005)
    both(lambda s: m.beam((0.5, s * 0.14, 0.2), (0.62, s * 0.16, 0.24), (0.04, 0.05), mat="iron"))
    for i in range(9):
        y = -0.3 + i * 0.075
        lean = y * 0.12
        m.beam((0.6, y, 0.285), (0.665, y + lean * 0.5, 0.155), (0.034, 0.03), mat="steel_dark", bevel=0.004)
        m.beam((0.662, y + lean * 0.5, 0.165), (0.705, y + lean, 0.07), (0.034, 0.03), mat="steel_dark", bevel=0.004, taper=(0.9, 0.9))
        m.cyl(0.0165, 0.07, (0.73, y + lean * 1.2, 0.043), axis=(0.72, lean, -0.62), mat="steel", r2=0.002, seg=6, bevel=0)
    # Behind: a door that's shut for good, and a bumper.
    spare(tram, lambda p: pane(p, 0.17, 0.18), (back + 0.018, 0, 0.628), (0, 0, 180))
    both(lambda s: tram.box((0.03, 0.03, 0.215), (back + 0.012, s * 0.1, 0.628), mat="cream", bevel=0.004))
    both(lambda s: tram.box((0.03, 0.026, 0.215), (back + 0.03, s * 0.188, 0.628), mat="cream", bevel=0.004))
    both(lambda s: spare(tram, lambda p: pane(p, 0.06, 0.18, True), (back + 0.02, s * 0.145, 0.628), (0, 0, 180)))
    tram.box((0.014, 0.17, 0.17), (back - 0.006, 0, 0.415), mat="tram", bevel=0.005)
    tram.box((0.02, 0.012, 0.04), (back - 0.014, 0.06, 0.44), mat="brass", bevel=0.003)
    for x, y in ((-0.02, 0.026), (0.02, -0.026)):      # A board nailed across it.
        tram.box((0.014, 0.23, 0.036), (back - 0.018, 0, 0.42 + y), (9 if x > 0 else -7, 0, 0), mat="wood", bevel=0.004)
    m.box((0.05, 0.44, 0.06), (back - 0.0, 0, 0.255), mat="iron", bevel=0.01)
    both(lambda s: m.cyl(0.036, 0.03, (back - 0.036, s * 0.13, 0.255), axis="-x", mat="steel_dark", seg=14))
    # On the roof: a box of works, vents, and the pole, feeling for a wire that isn't there.
    tram.box((0.17, 0.15, 0.03), (-0.1, 0, 0.918), mat="steel_dark", bevel=0.006)
    for x in (-0.38, 0.2):
        tram.box((0.08, 0.1, 0.022), (x, 0, 0.912), mat="tram", bevel=0.005)
    pole = tram.part("pole", (-0.1, 0, 0.942))
    pole.sways("z", 5, 1.5)
    pole.cyl(0.042, 0.022, (0, 0, 0.0), mat="iron", seg=14)
    for s in (-1, 1):
        for i in range(7):
            pole.cyl(0.0125, 0.008, (0.04 - i * 0.018, s * 0.027, 0.02 + i * 0.0015), axis="x", mat="steel", seg=7, bevel=0)
        pole.rod((0.05, s * 0.027, 0.02), (-0.09, s * 0.027, 0.031), 0.007, "steel_dark", seg=5)
    pole.rod((0.06, 0, 0.012), (-0.56, 0, 0.066), 0.0105, "iron", r2=0.007, seg=8)
    pole.box((0.03, 0.07, 0.03), (0.05, 0, 0.016), mat="iron", bevel=0.004)
    pole.ring(0.0185, 0.0085, (-0.572, 0, 0.078), axis="y", mat="brass", seg=12, sides=6)
    bead(pole, 0.0125, (-0.578, 0, 0.104), "glow_cyan", seg=7, rows=5)
    pole.pipe([(-0.55, 0, 0.06), (-0.57, 0.02, -0.02), (-0.56, 0.03, -0.14), (-0.545, 0.03, -0.2)], 0.004, "rope", 4, 3)
    m.joint("muzzle", (face + 0.15, 0, 0.4), on=tram)


# ---- They come apart, grow up or hold on ----

@model("foe_frogspawn")
def frogspawn(m):
    # A bathful. One of them is a lot further on than the others.
    for s in (-1, 1):
        for x in (-0.2, 0.2):
            m.pipe([(x, s * 0.15, 0.09), (x * 1.12, s * 0.2, 0.06), (x * 1.2, s * 0.21, 0.015)], 0.017, "iron", 6, 3)
            bead(m, 0.026, (x * 1.2, s * 0.212, 0.02), "iron", (1.2, 1, 0.75), seg=7, rows=4)
    tub = [(0, 0.045), (0.2, 0.045), (0.255, 0.075), (0.285, 0.15), (0.3, 0.225), (0.285, 0.225), (0.268, 0.155), (0.0, 0.15)]
    m._shaped(tub, 24, (0, 0, 0), (0, 0, 0), "rust", (1.28, 0.95, 1))
    m._shaped([(0.302, 0.205), (0.322, 0.215), (0.322, 0.236), (0.3, 0.244), (0.283, 0.236), (0.283, 0.215)], 24, (0, 0, 0), (0, 0, 0), "rust_dark", (1.28, 0.95, 1))
    m._shaped([(0.29, 0.13), (0.299, 0.135), (0.301, 0.158), (0.294, 0.163)], 24, (0, 0, 0), (0, 0, 0), "rust_dark", (1.28, 0.95, 1))
    m._shaped([(0, 0.19), (0.288, 0.19), (0.28, 0.2), (0, 0.203)], 24, (0, 0, 0), (0, 0, 0), "acid", (1.28, 0.95, 1))
    m.pipe([(0.36, 0.0, 0.2), (0.42, 0.0, 0.19), (0.425, 0.0, 0.235), (0.385, 0.0, 0.245)], 0.013, "brass", 6, 3)
    m.pipe([(-0.24, -0.2, 0.235), (-0.27, -0.25, 0.2), (-0.262, -0.255, 0.12)], 0.016, "acid", 6, 3, r2=0.01)
    luck = random.Random(6)
    spots = [(0.24, 0.06, 0.245, 0.075), (0.2, -0.13, 0.245, 0.08), (0.05, 0.19, 0.245, 0.078), (0.02, -0.2, 0.245, 0.07), (-0.16, 0.16, 0.25, 0.085),
             (-0.17, -0.15, 0.25, 0.085), (-0.29, 0.01, 0.245, 0.08), (-0.18, 0.02, 0.345, 0.08), (0.13, 0.13, 0.33, 0.068), (0.16, -0.03, 0.3, 0.062)]
    for i, (x, y, z, r) in enumerate(spots):
        egg = m.part("egg_%d" % i, (x, y, z))
        egg.sways("xy"[i % 2], 6, 1.5 + 0.13 * i, i * 0.17)
        bead(egg, r, (0, 0, 0), "glass_clear", seg=12, rows=8)
        # A tadpole, curled up, with one eye open.
        turn = luck.uniform(-50, 50) if x > -0.1 else luck.uniform(-120, 120)

        def young(p, r=r):
            sweep(p, [(r * 0.42, 0, 0, r * 0.14), (r * 0.2, 0, r * 0.1, r * 0.4, r * 0.36), (-r * 0.22, r * 0.12, r * 0.05, r * 0.26), (-r * 0.4, r * 0.34, -r * 0.1, r * 0.13), (-r * 0.16, r * 0.56, -r * 0.18, r * 0.05)], "toad_dark", 7, 2)
            for s in (-1, 1):
                bead(p, r * 0.16, (r * 0.44, s * r * 0.26, r * 0.28), "glow_red", seg=7, rows=5)
        spare(egg, young, (0, 0, 0), (0, 0, turn))
    # The big one, which is a toad with its knees up.
    big = m.part("big", (0.01, 0.0, 0.335))
    big.sways("y", 5, 2.1)
    big.ball(0.155, mat="glass_clear", squash=(1, 1, 0.97), seg=20)
    bead(big, 0.1, (-0.015, 0, -0.02), "toad", (1.05, 1.1, 0.88), seg=14, rows=8)
    for s in (-1, 1):
        bead(big, 0.034, (0.05, s * 0.05, 0.065), "toad_dark", seg=9, rows=6)
        bead(big, 0.027, (0.066, s * 0.056, 0.072), "glow_red", seg=9, rows=6)
        bead(big, 0.045, (-0.03, s * 0.09, -0.04), "toad_dark", (1.4, 0.7, 1), (0, 30, 0), 9, 6)
        bead(big, 0.022, (0.06, s * 0.07, -0.075), "toad_dark", (1.5, 1, 0.8), seg=7, rows=5)
    big.pipe([(0.06, -0.06, 0.005), (0.09, 0, -0.012), (0.06, 0.06, 0.005)], 0.0075, "acid", 5, 3)


def goo(p, r, high, seed, seg=26):
    """A heap of slime, `r` across the middle and `high` tall, whose foot runs out over the ground. There's acid running
    down it, and more round its foot."""
    luck = random.Random(seed)
    a1, a2 = luck.uniform(0, 6), luck.uniform(0, 6)
    rows = [(1.5, 0.0, 0.16), (1.48, 0.045, 0.15), (1.2, 0.11, 0.1), (1.05, 0.26, 0.05), (1.0, 0.45, 0.03), (0.9, 0.64, 0.03), (0.68, 0.84, 0.02), (0.36, 0.965, 0.0)]

    def spot(a, z, grow=0.0):
        """A point on it: which way, and how far up, from 0 to 1."""
        k = next(k for k in range(len(rows) - 1) if z <= rows[k + 1][1] or k == len(rows) - 2)
        (w0, z0, n0), (w1, z1, n1) = rows[k], rows[k + 1]
        f = (z - z0) / (z1 - z0)
        w = (w0 + (w1 - w0) * f) * (1 + (n0 + (n1 - n0) * f) * (0.6 * math.sin(3 * a + a1) + 0.5 * math.sin(5 * a + a2)))
        return Vector((math.cos(a) * (r * w + grow), math.sin(a) * (r * w + grow), z * high + grow * z))

    def skin(heights, mat, grow, top, low):
        """What's between some heights, which can change as it goes round."""
        points = [Vector((0, 0, low))]
        for z in heights:
            points += [spot(math.tau * k / seg, z(math.tau * k / seg) if callable(z) else z, grow) for k in range(seg)]
        points.append(Vector((0, 0, top)))
        faces = [(0, 1 + (k + 1) % seg, 1 + k) for k in range(seg)]
        for i in range(len(heights) - 1):
            faces += [(1 + i * seg + k, 1 + i * seg + (k + 1) % seg, 1 + (i + 1) * seg + (k + 1) % seg, 1 + (i + 1) * seg + k) for k in range(seg)]
        last = 1 + (len(heights) - 1) * seg
        faces += [(len(points) - 1, last + k, last + (k + 1) % seg) for k in range(seg)]
        p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)
    skin([0.0, 0.045, 0.1], "acid", 0.0, high * 0.1, 0.0)
    skin([0.06, 0.13, 0.26, 0.45, 0.64, 0.84, 0.965], "green", 0.0, high, high * 0.05)

    def hem(a):
        # It runs further down in some places than others, but not over its face.
        front = max(0.0, math.cos(a)) ** 2
        return 0.72 - 0.2 * (0.5 + 0.5 * math.sin(4 * a + a2)) ** 2 - 0.12 * (0.5 + 0.5 * math.sin(7 * a + a1)) + 0.12 * front
    skin([hem, lambda a: hem(a) + 0.03, lambda a: (hem(a) + 0.9) / 2, 0.9, 0.97], "acid", r * 0.06, high * 1.03, high * 0.6)


def face(p, r, high, turn=0, grin=1.0):
    """An eye with a heavy lid, and a mouth full of slime, on the front of a heap of it."""
    def put(q):
        eye = Vector((r * 0.86, 0, high * 0.64))
        lamp(q, eye, r * 0.32, (0.95, 0, 0.3), "rust_dark")
        q._shaped([(r * 0.47, -r * 0.04), (r * 0.46, r * 0.16), (r * 0.3, r * 0.33), (0, r * 0.4)], 12, eye + Vector((-r * 0.1, 0, r * 0.1)), (0, -22, 0), "toad", (0.9, 1, 1))
        bead(q, r * 0.56 * grin, (r * 0.84, 0, high * 0.31), "black", (0.5, 1.0, 0.46), seg=12, rows=7)
        for i in (-1, 0, 1):      # Teeth, or the last thing it ate.
            q.rod((r * 1.08 - abs(i) * r * 0.1, i * r * 0.22 * grin, high * 0.33 + r * 0.19 * grin), (r * 1.1 - abs(i) * r * 0.1, i * r * 0.22 * grin, high * 0.33 - r * 0.06), r * 0.075, "bone", r2=r * 0.02, seg=5)
    spare(p, put, (0, 0, 0), (0, 0, turn))


def two_halves(m, k, seed, junk):
    """Two heaps of slime that are already on their way apart. `k` is how big, beside a Slime."""
    body = m.part("body")
    body.bobs(0.008 * k)
    halves = []
    for i, (s, r, high) in enumerate(((1, 0.158, 0.44), (-1, 0.15, 0.37))):
        half = body.part("half_%d" % i, (-0.01 * k + 0.03 * k * i, s * 0.185 * k, 0))
        half.sways("x", -5 * s, 1.9)
        half.swings("y", 9, 0.5 * i)
        goo(half, r * k, high * k, seed + i)
        face(half, r * k, high * k, -s * 6, 1.1 - 0.15 * i)
        halves.append(half)
        for j in range(4):      # Drops that have come up like warts.
            a, z = math.radians(100 + 62 * j + 25 * i), (0.35, 0.62, 0.5, 0.72)[j]
            out = r * k * (1.02 - max(0, z - 0.5) * 0.9)
            bead(half, r * k * (0.2, 0.14, 0.17, 0.12)[j], (math.cos(a) * out, math.sin(a) * out, high * k * z), "acid", seg=8, rows=6)
    # What's still holding them together. It's stretching.
    for x, z, r in ((0.05, 0.05, 0.034), (-0.06, 0.1, 0.03), (0.02, 0.19, 0.022), (-0.03, 0.27, 0.014)):
        sweep(body, [(x * k, 0.13 * k, (z + 0.015) * k, r * 1.9 * k), (x * k, 0.05 * k, (z - 0.004) * k, r * 0.95 * k), (x * k, -0.05 * k, (z - 0.008) * k, r * 0.9 * k), (x * k, -0.13 * k, (z + 0.01) * k, r * 1.9 * k)], "acid", 8, 2)
    if junk:
        a, b = halves
        plate = [(-0.07, -0.055), (0.07, -0.05), (0.06, 0.055), (-0.02, 0.06), (-0.075, 0.03)]
        a.slab(plate, 0.018, (-0.11, 0.1, 0.22), (70, 0, 38), mat="rust", bevel=0.004)
        studs(a, [(-0.145, 0.115, 0.255), (-0.1, 0.145, 0.25)], 0.012, (-0.5, 0.8, 0.3), "steel")
        a.cyl(0.055, 0.03, (0.02, 0.03, 0.43), (24, 18, 0), mat="rust_dark", seg=8, bevel=0.004)
        a.cyl(0.022, 0.042, (0.02, 0.03, 0.43), (24, 18, 0), mat="dark", seg=8, bevel=0)
        a.gear(0.07, 0.024, 9, (-0.03, 0.155, 0.1), (78, 0, 10), mat="iron")
        b.cyl(0.042, 0.11, (-0.09, -0.06, 0.28), (20, -60, 20), mat="rust", seg=12, bevel=0.004)
        b.cyl(0.044, 0.016, (-0.118, -0.069, 0.297), (20, -60, 20), mat="steel", seg=12, bevel=0)
        b.limb((0.0, -0.16, 0.1), (0.05, -0.2, 0.19), 0.013, "bone", seg=7)
        for d in (-0.012, 0.012):
            bead(b, 0.018, (0.05 + d, -0.2, 0.196), "bone", seg=7, rows=5)
        b.pipe([(-0.03, 0.02, 0.35), (-0.05, 0.03, 0.42), (-0.02, 0.05, 0.46), (0.02, 0.06, 0.44)], 0.011, "rubber", 6, 3)
    m.joint("muzzle", (0.28 * k, 0, 0.15 * k), on=body)


@model("foe_slime")
def slime(m):
    # What came out of the overflow. There are bits of its dinner in it.
    two_halves(m, 1.0, 3, True)


@model("foe_slimelet")
def slimelet(m):
    two_halves(m, 0.62, 12, False)


@model("foe_drip")
def last_drip(m):
    # One heap, drawn up into a point, because it's trying to look bigger.
    body = m.part("body")
    body.bobs(0.006)
    body.swings("y", 10)
    goo(body, 0.088, 0.19, 5, 20)
    face(body, 0.092, 0.17, 0, 1.0)
    tip = body.part("tip", (0, 0, 0.15))
    tip.sways("y", 12, 1.1)
    sweep(tip, [(0, 0, 0, 0.05), (-0.006, 0, 0.05, 0.032), (-0.02, 0, 0.09, 0.016), (-0.045, 0, 0.112, 0.005)], "acid", 9, 2)
    m.joint("muzzle", (0.13, 0, 0.07), on=body)


@model("foe_leech")
def leech(m):
    # A hose with a mouth. The hooks are so that it needn't keep introducing itself.
    line = [(-0.45, 0.045, 0.022), (-0.37, 0.062, 0.046), (-0.27, 0.082, 0.068), (-0.16, 0.1, 0.086), (-0.05, 0.118, 0.098), (0.055, 0.158, 0.102), (0.135, 0.235, 0.1), (0.195, 0.325, 0.097), (0.27, 0.39, 0.096), (0.355, 0.395, 0.098)]
    spots = [Vector((x, 0, z)) for x, z, _ in line]
    piece, pivot = m, Vector((0, 0, 0))
    # It's made from the middle outwards, so that both ends can wriggle.
    middle = m.part("middle", spots[4])
    for name, order in (("back", range(3, -1, -1)), ("front", range(4, 9))):
        piece, pivot = middle, spots[4]
        for step, i in enumerate(order):
            a, b = spots[i], spots[i + 1]
            r0, r1 = line[i][2], line[i + 1][2]
            if step and step % 2 == (0 if name == "back" else 1):
                turn = b if name == "back" else a
                piece = piece.part("%s_%d" % (name, step), turn - pivot)
                piece.sways("z", 9 if name == "back" else 7, 1.5, 0.2 * step if name == "back" else -0.15 * step)
                pivot = turn
            way, long = (b - a).normalized(), (b - a).length
            for h in (0, 1):      # Two rings to each step.
                c = a.lerp(b, 0.25 + 0.5 * h) - pivot
                r = r0 + (r1 - r0) * (0.25 + 0.5 * h)
                piece.lathe([(0, -long * 0.32), (r * 0.8, -long * 0.32), (r * 1.02, -long * 0.1), (r * 1.02, long * 0.1), (r * 0.8, long * 0.32), (0, long * 0.32)], c, axis=way, mat="bog_purple" if h else "rust_dark", seg=14)
            up = Vector((-way.z, 0, way.x))
            for s in (-1, 1):      # Sores down its back.
                bead(piece, r0 * 0.16, a.lerp(b, 0.75) - pivot + up * r1 * 0.9 + Vector((0, s * r1 * 0.42, 0)), "orange", (1, 1, 0.8), seg=6, rows=4)
    bead(middle, 0.1, (0, 0, 0), "bog_purple", seg=14, rows=8)
    # Somebody else's oil, in a jar.
    middle.cyl(0.05, 0.025, (-0.02, 0, 0.095), mat="iron", seg=12, bevel=0)
    middle.lathe([(0.041, 0.105), (0.041, 0.165), (0.03, 0.19), (0, 0.192)], (-0.02, 0, 0), mat="glass_clear", seg=14)
    middle.cyl(0.032, 0.06, (-0.02, 0, 0.133), mat="red", seg=12, bevel=0)
    middle.cyl(0.026, 0.02, (-0.02, 0, 0.196), mat="iron", seg=10, bevel=0)
    # The front end.
    head = piece.part("head", spots[9] - pivot, (0, 6, 0))
    head.sways("y", 7, 1.3)
    head.lathe([(0.09, -0.03), (0.108, 0.0), (0.135, 0.045), (0.142, 0.07), (0.128, 0.085), (0.11, 0.07), (0.085, 0.03), (0, 0.01)], axis="x", mat="rust", seg=20)
    head.ring(0.133, 0.019, (0.075, 0, 0), axis="x", mat="pink", seg=20, sides=6)
    head.lathe([(0.108, 0.045), (0.07, 0.025), (0, 0.02)], axis="x", mat="dark", seg=16)
    bead(head, 0.042, (0.018, 0, 0), "glow_red", (0.6, 1, 1), seg=10, rows=6)
    for count, r, long, base in ((12, 0.108, 0.05, 0.072), (8, 0.076, 0.042, 0.04)):
        for (y, z, _), a in ring_of(count, r, 15):
            inward = Vector((0.6, -math.cos(math.radians(a)), -math.sin(math.radians(a)))).normalized()
            head.rod((base - 0.008, y, z), Vector((base, y, z)) + inward * long, 0.0125, "bone", r2=0.002, seg=5)
    for a in (35, 145, 215, 325):      # The hooks.
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        head.pipe([(x, c * r, s * r) for x, r in ((-0.02, 0.1), (0.01, 0.15), (0.075, 0.192), (0.15, 0.19), (0.195, 0.15), (0.185, 0.118))], 0.0145, "iron", 6, 3, r2=0.004)
        bead(head, 0.024, (0.005, c * 0.135, s * 0.135), "steel_dark", seg=7, rows=5)
    for s in (-1, 1):
        lamp(head, (-0.02, s * 0.052, 0.11), 0.025, (0.75, s * 0.3, 0.6), "iron")
    m.joint("muzzle", (0.17, 0, 0), on=head)


# ---- Rush Hour, off the main road ----

def commuter_head(p, at, k=1.0, hat="black", turn=0, plain=False):
    """Somebody on the way to work: a tin face, two tired eyes and a bowler hat. `at` is the bottom of the neck. A `plain`
    one is for when there's a crowd."""
    def put(q):
        q.cyl(0.02, 0.03, (0, 0, 0.01), mat="iron", seg=7, bevel=0)
        q.box((0.085, 0.082, 0.082), (0, 0, 0.06), mat="rust", taper=(0.95, 0.92), bevel=0 if plain else 0.012)
        for s in (-1, 1):
            bead(q, 0.0165, (0.042, s * 0.021, 0.072), "glow_red", (0.6, 1, 0.8), seg=6 if plain else 8, rows=4 if plain else 5)
        if plain:
            q.lathe([(0.068, 0.096), (0.071, 0.104), (0.05, 0.106), (0.044, 0.148), (0, 0.166)], mat=hat, seg=10)
            return
        for s in (-1, 1):
            q.cyl(0.016, 0.014, (0, s * 0.044, 0.065), axis="y", mat="rust_dark", seg=7, bevel=0)
        q.box((0.008, 0.04, 0.008), (0.044, 0, 0.038), mat="dark", bevel=0)
        q.lathe([(0, 0.096), (0.068, 0.096), (0.073, 0.104), (0.05, 0.106), (0.049, 0.14), (0.036, 0.16), (0, 0.166)], mat=hat, seg=14)
        q.lathe([(0.051, 0.106), (0.052, 0.12), (0.049, 0.12)], mat="rust_dark", seg=14)
    p._placed(put, Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(k, 4))


def suit(p, at, wide, high, mat="cloth_blue"):
    """A jacket, a shirt and a tie. `at` is the middle of its bottom."""
    x, y, z = at
    p.box((wide * 0.62, wide, high), (x, y, z + high / 2), mat=mat, taper=(0.9, 1.06), bevel=0.009)
    p.hull([(x + wide * 0.3, y + b * wide, z + high * c) for b, c in ((-0.16, 1.0), (0.16, 1.0), (0, 0.42))] + [(x + wide * 0.335, y + b * wide, z + high * c) for b, c in ((-0.13, 0.98), (0.13, 0.98), (0, 0.48))], mat="white", bevel=0)
    p.slab([(-0.012, 0), (0.012, 0), (0.018, -high * 0.36), (0, -high * 0.46), (-0.018, -high * 0.36)], 0.008, (x + wide * 0.325, y, z + high * 0.95), (0, -4, 0), "yz", "red", 0)


def case(p, at, long, high, thick, mat="leather", turn=(0, 0, 0)):
    """A briefcase, hanging from its handle at `at`, pointing along X."""
    def put(q):
        q.box((long, thick, high), (0, 0, -high / 2 - 0.022), mat=mat, bevel=0.008)
        q.box((long * 1.01, thick * 1.06, 0.01), (0, 0, -high * 0.36 - 0.022), mat="dark", bevel=0)
        for s in (-1, 1):
            q.box((0.018, thick * 1.12, 0.026), (s * long * 0.27, 0, -high * 0.36 - 0.022), mat="brass", bevel=0)
        q.pipe([(-0.03, 0, -0.024), (-0.024, 0, 0), (0.024, 0, 0), (0.03, 0, -0.024)], 0.006, "dark", 5, 2)
    spare(p, put, at, turn)


@model("foe_commuter")
def commuter(m):
    # It has a meeting, and you're in the way of it.
    body = m.part("body", (0, 0, 0.175))
    body.bobs(0.01)
    body.box((0.075, 0.115, 0.04), (0, 0, 0.0), mat="char", bevel=0.008)
    suit(body, (0, 0, 0.005), 0.135, 0.135)
    head = body.part("head", (0.004, 0, 0.14))
    head.sways("z", 14, 2.3)
    commuter_head(head, (0, 0, 0), 1.08)
    for s in (-1, 1):
        name = "left" if s > 0 else "right"
        hip = m.part("hip_" + name, (0, s * 0.036, 0.17))
        knee = hip.part("knee_" + name, (0.008, 0, -0.072))
        foot = knee.part("foot_" + name, (-0.006, 0, -0.07))
        hip.limb((0, 0, 0), (0.008, 0, -0.072), 0.026, "char", r2=0.021, seg=8)
        knee.limb((0, 0, 0), (-0.006, 0, -0.065), 0.021, "char", r2=0.018, seg=8)
        foot.box((0.075, 0.042, 0.026), (0.016, 0, -0.014), mat="black", taper=(0.85, 0.85), bevel=0.007)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=30, lift=42)
    # A case to hit you with, swung back.
    arm = body.part("arm_right", (0, -0.082, 0.118), (0, -52, 0))
    arm.swings("y", 20, 0.0)
    bead(arm, 0.03, (0, 0, 0), "cloth_blue", seg=9, rows=5)
    arm.limb((0, 0, 0), (0.012, -0.012, -0.066), 0.024, "cloth_blue", r2=0.02, seg=8)
    arm.limb((0.012, -0.012, -0.066), (0.05, -0.012, -0.11), 0.02, "cloth_blue", r2=0.017, seg=8)
    bead(arm, 0.021, (0.058, -0.012, -0.12), "rust", seg=8, rows=5)
    case(arm, (0.062, -0.012, -0.128), 0.15, 0.1, 0.045, turn=(0, -28, 0))
    # An umbrella under the other arm, and the time.
    other = body.part("arm_left", (0, 0.082, 0.118))
    other.swings("y", 16, 0.5)
    bead(other, 0.03, (0, 0, 0), "cloth_blue", seg=9, rows=5)
    other.limb((0, 0, 0), (-0.012, 0.014, -0.066), 0.024, "cloth_blue", r2=0.02, seg=8)
    other.limb((-0.012, 0.014, -0.066), (0.045, 0.02, -0.07), 0.02, "cloth_blue", r2=0.017, seg=8)
    bead(other, 0.021, (0.058, 0.02, -0.07), "rust", seg=8, rows=5)
    other.cyl(0.02, 0.008, (0.03, 0.034, -0.068), axis="y", mat="brass", seg=10, bevel=0)
    other.lathe([(0.003, -0.16), (0.022, -0.1), (0.026, 0.02), (0.012, 0.075), (0.006, 0.09)], (0.0, -0.004, -0.058), axis=(0.95, 0, 0.14), mat="black", seg=8)
    other.pipe([(0.08, -0.004, -0.046), (0.135, -0.004, -0.038), (0.155, -0.004, -0.058), (0.14, -0.004, -0.076)], 0.0065, "wood", 5, 3)
    m.joint("muzzle", (0.17, -0.09, 0.02), on=body)


@model("foe_minibus")
def minibus(m):
    # Room for eight, so there are ten in it. It's only the rope that's holding it shut.
    for i, x in enumerate((0.27, -0.265)):
        def pair(s, x=x, i=i):
            w = m.part("wheel_%d%s" % (i, "l" if s > 0 else "r"), (x, s * 0.19, 0.105))
            w.rolls(0.105)
            tyre(w, 0.105, 0.085, s, "rust_dark", 10)
        both(pair)
        m.cyl(0.018, 0.34, (x, 0, 0.105), axis="y", mat="iron", seg=8, bevel=0)
    bus = m.part("bus", (0, 0, 0.1))
    bus.bobs(0.008)
    bus.sways("x", 1.5, 0.8)
    bus.box((0.8, 0.3, 0.06), (-0.01, 0, 0.065), mat="dark", bevel=0)
    bus.box((0.8, 0.4, 0.016), (-0.02, 0, 0.1), mat="dark", bevel=0)

    def side(s):
        out = "y" if s > 0 else "-y"
        # The lower half, in pieces round the wheels, with a cream stripe along it.
        for a, b in ((-0.44, -0.37), (-0.16, 0.165), (0.375, 0.42)):
            bus.box((b - a, 0.03, 0.15), ((a + b) / 2, s * 0.2, 0.125), mat="rust", bevel=0.005)
        bus.box((0.86, 0.03, 0.055), (-0.01, s * 0.2, 0.222), mat="rust", bevel=0.006)
        for x in (0.27, -0.265):
            arc(bus, [(0.128, -0.05), (0.128, 0.05)], -80, 80, 0.018, (x, s * 0.19, 0.005), "rust_dark", 6, 0.003, "y")
        bus.box((0.84, 0.012, 0.028), (-0.01, s * 0.2155, 0.226), mat="cream", bevel=0.002)
        bus.box((0.3, 0.012, 0.03), (0.0, s * 0.2155, 0.11), mat="rust_dark", bevel=0.002)
        # Pillars, with nothing between them but faces.
        for x in (-0.43, -0.255, -0.08, 0.095, 0.27):
            bus.beam((x, s * 0.2, 0.24), (x, s * 0.188, 0.42), (0.026, 0.024), mat="cream", bevel=0)
        bus.box((0.72, 0.026, 0.022), (-0.08, s * 0.188, 0.415), mat="cream", bevel=0.003)
        studs(bus, [(x, s * 0.2155, 0.19) for x in (-0.42, -0.12, 0.0, 0.12, 0.4)], 0.011, out, "steel")
        bus.rod((0.33, s * 0.19, 0.33), (0.355, s * 0.25, 0.35), 0.006, "iron", seg=5)
        bus.box((0.014, 0.036, 0.06), (0.358, s * 0.255, 0.35), mat="black", bevel=0.004)
    both(side)
    # The roof, with their cases on it.
    bus.box((0.82, 0.4, 0.045), (-0.045, 0, 0.445), mat="cream", taper=(0.97, 0.9), bevel=0.014)
    for x in (-0.3, 0.14):
        bus.box((0.03, 0.34, 0.012), (x, 0, 0.471), mat="cream", bevel=0.003)
    for x, y, long, wide, high, turn, mat in ((-0.33, 0.06, 0.13, 0.17, 0.07, 8, "leather"), (-0.34, -0.1, 0.12, 0.1, 0.1, -6, "works_red"), (0.17, 0.08, 0.15, 0.11, 0.06, 14, "olive")):
        bus.box((long, wide, high), (x, y, 0.468 + high / 2), (0, 0, turn), mat, 0.008)
        bus.box((0.02, wide + 0.006, high + 0.006), (x + 0.025, y, 0.468 + high / 2), (0, 0, turn), "dark", 0)
        bus.box((0.02, wide + 0.006, high + 0.006), (x - 0.025, y, 0.468 + high / 2), (0, 0, turn), "dark", 0)
    # Two turns of rope, right round.
    for x in (-0.17, 0.05):
        bus.pipe([(x, 0, 0.475), (x + 0.01, 0.17, 0.472), (x, 0.212, 0.41), (x - 0.01, 0.224, 0.23), (x, 0.222, 0.07), (x, 0.0, 0.025), (x, -0.222, 0.07), (x + 0.01, -0.224, 0.23), (x, -0.212, 0.41), (x - 0.01, -0.17, 0.472)], 0.0085, "rope", 5, 2, closed=True)
    bead(bus, 0.022, (0.05, 0.02, 0.48), "rope", (1.2, 0.9, 0.8), seg=7, rows=5)
    # Front: a cab like a loaf, a blind, lamps for eyes, and a bumper that means it.
    bus.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.4, 0.2, 0.05), (0.4, 0.2, 0.25), (0.47, 0.17, 0.05), (0.47, 0.17, 0.215), (0.44, 0.18, 0.25))], mat="rust", bevel=0.01)
    bus.hull([(x + d, s * y, z) for d in (-0.008, 0.008) for s in (-1, 1) for x, y, z in ((0.43, 0.165, 0.255), (0.375, 0.155, 0.375))], mat="glass_dark", bevel=0.002)
    for s in (-1, 1):
        bus.beam((0.432, s * 0.18, 0.245), (0.36, s * 0.172, 0.425), (0.026, 0.026), mat="cream", bevel=0)
        lamp(bus, (0.472, s * 0.118, 0.172), 0.036, deep=0.03)
        bus.box((0.012, 0.01, 0.1), (0.411, s * 0.05 + 0.03, 0.305), (0, -25, 24), mat="iron", bevel=0)
    bus.box((0.06, 0.32, 0.06), (0.372, 0, 0.402), mat="rust", bevel=0.008)
    bus.box((0.01, 0.24, 0.038), (0.402, 0, 0.402), mat="black", bevel=0.002)
    for i, wide in enumerate((0.03, 0.03, 0.014, 0.03, 0.03)):      # NOT IN SERVICE, mostly.
        bus.box((0.006, wide, 0.022), (0.4075, 0.086 - i * 0.042, 0.402), mat="glow_amber", bevel=0)
    grille(bus, (0.14, 0.06), 3, (0.472, 0, 0.165), frame="steel_dark", slat="steel_dark")
    bus.box((0.05, 0.44, 0.07), (0.49, 0, 0.065), mat="iron", bevel=0.01)
    for i in range(5):
        bus.slab([(-0.03, -0.028), (0.0, -0.028), (0.03, 0.028), (0.0, 0.028)], 0.006, (0.517, -0.16 + i * 0.08, 0.065), plane="yz", mat="yellow", bevel=0)
    for y in (-0.15, 0.15):
        bus.box((0.07, 0.05, 0.04), (0.45, y, 0.05), mat="steel_dark", bevel=0)
    # The doors at the back, which won't quite meet.
    for s in (-1, 1):
        bus.box((0.022, 0.19, 0.19), (-0.45, s * 0.105, 0.15), (0, 0, s * 7), mat="rust", bevel=0.005)
        bus.box((0.02, 0.022, 0.18), (-0.44, s * 0.185, 0.33), mat="cream", bevel=0.003)
        bus.box((0.01, 0.13, 0.02), (-0.463, s * 0.1, 0.2), (0, 0, s * 7), mat="cream", bevel=0)
        tail_lamp(bus, (-0.462, s * 0.165, 0.11), 0.019)
    bus.box((0.022, 0.38, 0.024), (-0.44, 0, 0.415), mat="cream", bevel=0.003)
    bus.tube(0.02, 0.09, 0.006, (-0.45, -0.13, 0.035), axis="-x", mat="steel_dark", seg=9, bevel=0)
    # Everybody, looking out.
    coats = ("cloth_blue", "char", "olive", "cloth_blue", "bog_purple", "char", "cloth_blue", "slate")
    for i, (x, y, turn) in enumerate(((0.185, 0.095, 50), (0.185, -0.095, -42), (0.01, 0.1, 78), (0.015, -0.1, -84), (-0.165, 0.1, 62), (-0.17, -0.1, -95), (-0.345, 0.08, 120), (-0.345, -0.085, -140))):
        one = bus.part("rider_%d" % i, (x, y, 0.1))
        one.sways("x", 5, 0.8, 0.12 * (i % 3))
        one.box((0.075, 0.1, 0.13), (0, 0, 0.065), (0, 0, turn), coats[i], 0)
        commuter_head(one, (0, 0, 0.128), 0.98, "black" if i % 3 else "leather", turn, True)
    # One got a seat on top, and is hitting the roof with an umbrella.
    bus.ring(0.075, 0.012, (-0.06, 0, 0.47), mat="steel_dark", seg=16, sides=5)
    top = bus.part("rider_top", (-0.06, 0, 0.45))
    top.sways("y", 6, 0.8)
    suit(top, (0, 0, 0), 0.12, 0.1)
    commuter_head(top, (0.004, 0, 0.1), 1.02, "black", 0)
    wave = top.part("umbrella", (0.01, -0.072, 0.085), (0, 28, 0))
    wave.sways("y", 22, 0.8)
    wave.limb((0, 0, 0), (0.02, -0.018, 0.075), 0.018, "cloth_blue", seg=8)
    bead(wave, 0.019, (0.022, -0.02, 0.088), "rust", seg=7, rows=5)
    wave.rod((0.022, -0.02, 0.05), (0.022, -0.02, 0.12), 0.007, "wood", seg=6)
    wave.lathe([(0.01, 0.0), (0.021, 0.02), (0.019, 0.11), (0.005, 0.15), (0, 0.17)], (0.022, -0.02, 0.11), mat="black", seg=8)
    m.joint("muzzle", (0.53, 0, 0.08), on=bus)


@model("foe_tow_truck")
def tow_truck(m):
    # It doesn't need you to have broken down.
    for i, x in enumerate((0.235, -0.255)):
        def pair(s, x=x, i=i):
            w = m.part("wheel_%d%s" % (i, "l" if s > 0 else "r"), (x, s * 0.205, 0.12))
            w.rolls(0.12)
            tyre(w, 0.12, 0.1, s, "rust_dark", 11)
        both(pair)
        m.cyl(0.02, 0.36, (x, 0, 0.12), axis="y", mat="iron", seg=8, bevel=0)
    lorry = m.part("lorry")
    lorry.bobs(0.007)
    lorry.box((0.86, 0.2, 0.06), (-0.02, 0, 0.17), mat="dark", bevel=0)
    # The cab, and a bonnet with a grin.
    lorry.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-0.06, 0.185, 0.19), (-0.06, 0.185, 0.37), (-0.045, 0.16, 0.515), (0.075, 0.16, 0.515), (0.15, 0.185, 0.37), (0.15, 0.185, 0.19))], mat="rust", bevel=0.012)
    lorry.box((0.15, 0.35, 0.02), (0.015, 0, 0.522), mat="rust_dark", bevel=0.006)
    lorry.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.14, 0.14, 0.19), (0.14, 0.14, 0.33), (0.14, 0.1, 0.365), (0.4, 0.125, 0.19), (0.4, 0.125, 0.29), (0.385, 0.09, 0.325))], mat="rust", bevel=0.012)
    lorry.box((0.2, 0.05, 0.012), (0.27, 0, 0.35), (0, 9, 0), "yellow", 0.003)
    lorry.hull([(x + d, s * y, z) for d in (-0.008, 0.008) for s in (-1, 1) for x, y, z in ((0.146, 0.15, 0.385), (0.082, 0.135, 0.495))], mat="glass_dark", bevel=0.002)
    lorry.box((0.012, 0.02, 0.13), (0.118, 0, 0.44), (0, -30, 0), "rust_dark", 0)
    grille(lorry, (0.16, 0.09), 4, (0.405, 0, 0.245), frame="steel_dark", slat="steel")
    for s in (-1, 1):
        lamp(lorry, (0.39, s * 0.16, 0.265), 0.037, deep=0.05)
        lorry.rod((0.35, s * 0.1, 0.245), (0.385, s * 0.16, 0.262), 0.014, "iron", seg=6)
        # Mudguards, a door, a step and a striped skirt.
        for x in (0.235, -0.255):
            arc(lorry, [(0.145, -0.055), (0.145, 0.055)], -82, 82, 0.02, (x, s * 0.205, 0.12), "rust_dark", 6, 0.004, "y")
        lorry.hull([(x, s * (y + d), z) for d in (-0.008, 0.007) for x, y, z in ((-0.03, 0.183, 0.385), (-0.022, 0.1665, 0.485), (0.062, 0.1665, 0.485), (0.112, 0.183, 0.385))], mat="glass_dark", bevel=0.002)
        lorry.box((0.13, 0.008, 0.11), (0.02, s * 0.187, 0.3), mat="rust_dark", bevel=0.002)
        lorry.box((0.03, 0.014, 0.01), (-0.02, s * 0.194, 0.335), mat="steel", bevel=0.002)
        lorry.box((0.17, 0.05, 0.022), (-0.01, s * 0.2, 0.15), mat="steel_dark", bevel=0.004)
        lorry.box((0.4, 0.016, 0.06), (-0.275, s * 0.187, 0.295), mat="yellow", bevel=0.003)
        for i in range(6):
            lorry.slab([(-0.032, -0.029), (-0.004, -0.029), (0.028, 0.029), (0.0, 0.029)], 0.005, (-0.44 + i * 0.066, s * 0.1965, 0.295), plane="xz", mat="black", bevel=0)
        lorry.rod((0.1, s * 0.18, 0.38), (0.13, s * 0.245, 0.4), 0.0065, "iron", seg=5)
        lorry.box((0.014, 0.042, 0.07), (0.133, s * 0.25, 0.405), mat="rust_dark", bevel=0.004)
        tail_lamp(lorry, (-0.478, s * 0.16, 0.225), 0.021)
        beacon(lorry, "beacon_" + ("left" if s > 0 else "right"), (0.0, s * 0.115, 0.53), 0.038, 0.066, "glow_orange", 0.9 * s)
    lorry.box((0.055, 0.44, 0.065), (0.43, 0, 0.16), mat="iron", bevel=0.01)
    for y in (-0.12, 0.12):
        lorry.box((0.03, 0.03, 0.12), (0.452, y, 0.19), mat="rubber", bevel=0.005)
    # The deck, and the drum the chain comes off.
    lorry.box((0.42, 0.37, 0.05), (-0.275, 0, 0.245), mat="rust_dark", bevel=0.006)
    lorry.box((0.03, 0.37, 0.06), (-0.478, 0, 0.215), mat="iron", bevel=0.005)
    for s in (-1, 1):
        lorry.slab([(-0.06, 0), (0.06, 0), (0.03, 0.11), (-0.03, 0.11)], 0.018, (-0.14, s * 0.088, 0.265), plane="xz", mat="iron", bevel=0.003)
    drum = lorry.part("drum", (-0.14, 0, 0.345))
    drum.spins("y", 0.12)
    drum.cyl(0.03, 0.2, axis="y", mat="steel_dark", seg=10, bevel=0)
    for s in (-1, 1):
        drum.cyl(0.062, 0.014, (0, s * 0.072, 0), axis="y", mat="iron", seg=14, bevel=0)
    for i in range(5):
        drum.ring(0.042, 0.0135, (0, -0.052 + i * 0.026, 0), axis="y", mat="steel", seg=12, sides=5)
    # The boom goes up from the back, over the cab, and out in front.
    boom = lorry.part("boom", (-0.37, 0, 0.27))
    boom.sways("z", 3, 2.6)
    boom.cyl(0.085, 0.04, (0, 0, 0.01), mat="iron", seg=14)
    boom.box((0.09, 0.11, 0.12), (0, 0, 0.08), mat="yellow", bevel=0.01)
    low, high = Vector((0, 0, 0.11)), Vector((0.775, 0, 0.49))
    way = (high - low).normalized()
    boom.beam(low, high, (0.064, 0.072), mat="yellow", taper=(0.72, 0.62))
    up = Vector((-way.z, 0, way.x))
    for i in range(6):      # Black stripes, so that low bridges can see it coming.
        c = low + (high - low) * (0.16 + i * 0.145)
        thin = 1 - 0.3 * (0.16 + i * 0.145)
        boom.beam(c - way * 0.022, c + way * 0.022, (0.066 * thin + 0.001, 0.074 * thin), mat="black", bevel=0)
    boom.rod((-0.02, 0, 0.13), low.lerp(high, 0.36) + up * 0.055, 0.017, "iron", seg=8)
    boom.rod((0.1, 0, 0.06), low.lerp(high, 0.42) - up * 0.03, 0.021, "steel_dark", seg=9)
    boom.rod((0.17, 0, 0.13), low.lerp(high, 0.42) - up * 0.03, 0.012, "chrome", seg=8)
    for s in (-1, 1):
        boom.slab([(-0.05, -0.03), (0.02, -0.04), (0.055, -0.005), (0.04, 0.035), (-0.03, 0.035)], 0.012, high + Vector((0, s * 0.026, 0)), plane="xz", mat="iron", bevel=0.002)
    boom.cyl(0.042, 0.03, high + Vector((0.01, 0, 0)), axis="y", mat="steel", seg=14, bevel=0)
    # The chain, and a hook as big as the driver.
    boom.chain([(0.24, 0, 0.115), high + up * 0.045 - way * 0.02], 0.05, "steel", 0.0085)
    hang = boom.part("hang", high + Vector((0.052, 0, 0)))
    hang.sways("y", 8, 1.7)
    hang.chain([(0, 0, 0.01), (0, 0, -0.13)], 0.05, "steel", 0.0085)
    hang.box((0.05, 0.05, 0.05), (0, 0, -0.15), mat="red", bevel=0.008)
    hang.pipe([(0, 0, -0.165), (-0.005, 0, -0.205), (-0.05, 0, -0.245), (-0.05, 0, -0.3), (0.0, 0, -0.335), (0.056, 0, -0.31), (0.075, 0, -0.255)], 0.0215, "steel", 8, 4, r2=0.009)
    m.joint("muzzle", (0.06, 0, -0.26), on=hang)


@model("foe_courier")
def courier(m):
    # A motorbike, most of a shop, and somebody in between who is paid by the parcel.
    for i, x in enumerate((0.3, -0.265)):
        w = m.part("wheel_%d" % i, (x, 0, 0.12))
        w.rolls(0.12)
        tyre(w, 0.12, 0.066, 1, "steel", 12)
        w.lathe([(0.07, 0), (0.07, 0.008), (0.03, 0.01), (0, 0.01)], (0, -0.022, 0), axis="-y", mat="steel", seg=12)
    bike = m.part("bike")
    bike.bobs(0.008)
    bike.sways("x", 3, 1.1)
    for s in (-1, 1):
        bike.rod((0.3, s * 0.048, 0.12), (0.215, s * 0.048, 0.4), 0.0125, "chrome", seg=7)
        bike.rod((0.3, s * 0.048, 0.12), (0.262, s * 0.048, 0.245), 0.018, "steel_dark", seg=7)
        bike.beam((-0.265, s * 0.046, 0.12), (-0.02, s * 0.046, 0.17), (0.02, 0.032), mat="iron", bevel=0)
        bike.rod((-0.23, s * 0.052, 0.15), (-0.17, s * 0.05, 0.32), 0.0135, "chrome", seg=7)
        bike.cyl(0.012, 0.03, (0.3, s * 0.045, 0.12), axis="y", mat="steel", seg=6, bevel=0)
    arc(bike, [(0.138, -0.036), (0.138, 0.036)], -62, 50, 0.014, (0.3, 0, 0.12), "rust", 6, 0.003, "y")
    arc(bike, [(0.138, -0.04), (0.138, 0.04)], -74, 40, 0.014, (-0.265, 0, 0.12), "rust", 6, 0.003, "y")
    bike.pipe([(0.225, 0, 0.375), (0.16, 0, 0.19), (0.05, 0, 0.125), (-0.08, 0, 0.135), (-0.15, 0, 0.3)], 0.018, "iron", 7, 3)
    # Engine, pipes, tank, seat.
    bike.box((0.14, 0.09, 0.08), (0.02, 0, 0.17), mat="steel_dark", bevel=0.01)
    for i in range(5):
        bike.box((0.085, 0.1, 0.01), (0.055 + i * 0.006, 0, 0.212 + i * 0.019), (0, 16, 0), mat="steel", bevel=0)
    bike.box((0.06, 0.07, 0.1), (0.066, 0, 0.25), (0, 16, 0), mat="steel_dark", bevel=0)
    for s in (-1, 1):
        bike.pipe([(0.1, s * 0.03, 0.26), (0.14, s * 0.062, 0.2), (0.07, s * 0.074, 0.115), (-0.12, s * 0.078, 0.11), (-0.3, s * 0.082, 0.175)], 0.0155, "chrome", 7, 3)
        bike.tube(0.024, 0.13, 0.007, (-0.335, s * 0.083, 0.19), axis=(-1, 0, 0.38), mat="chrome", seg=9, bevel=0)
    sweep(bike, [(0.21, 0, 0.36, 0.03, 0.026), (0.15, 0, 0.365, 0.062, 0.052), (0.06, 0, 0.35, 0.066, 0.05), (-0.01, 0, 0.325, 0.04, 0.03)], "rust", 12, 2, 2.4)
    both(lambda s: bike.box((0.09, 0.008, 0.035), (0.11, s * 0.064, 0.365), (0, 4, 0), "cream", 0.002))
    sweep(bike, [(0.0, 0, 0.33, 0.04, 0.02), (-0.08, 0, 0.325, 0.06, 0.024), (-0.2, 0, 0.345, 0.055, 0.022)], "black", 10, 2, 2.6)
    # The front: a red lamp, and the two guns that stand in for a bell.
    bike.cyl(0.018, 0.1, (0.212, 0, 0.395), (0, -17, 0), mat="iron", seg=8)
    lamp(bike, (0.262, 0, 0.385), 0.046, deep=0.05)
    bike.pipe([(0.16, -0.165, 0.435), (0.2, -0.13, 0.452), (0.212, -0.05, 0.442), (0.212, 0.05, 0.442), (0.2, 0.13, 0.452), (0.16, 0.165, 0.435)], 0.0095, "chrome", 6, 2)
    for s in (-1, 1):
        bike.cyl(0.0145, 0.06, (0.172, s * 0.15, 0.443), axis=(0.5, -s, 0.1), mat="rubber", seg=7, bevel=0)
        bike.box((0.13, 0.036, 0.046), (0.245, s * 0.078, 0.4), mat="gunmetal", bevel=0.006)
        bike.rod((0.3, s * 0.078, 0.405), (0.4, s * 0.078, 0.405), 0.0115, "steel_dark", seg=7)
        bike.tube(0.0165, 0.045, 0.006, (0.405, s * 0.078, 0.405), axis="x", mat="iron", seg=8, bevel=0)
        bike.box((0.03, 0.028, 0.055), (0.235, s * 0.078, 0.36), (0, -10, 0), mat="brass", bevel=0.003)
        bike.box((0.03, 0.06, 0.02), (0.215, s * 0.045, 0.4), mat="iron", bevel=0)
    # The rider, flat out.
    rider = bike.part("rider", (-0.075, 0, 0.345))
    rider.sways("z", 3, 1.1)
    sweep(rider, [(-0.01, 0, 0.0, 0.07, 0.055), (0.015, 0, 0.065, 0.066, 0.05), (0.07, 0, 0.13, 0.076, 0.052), (0.105, 0, 0.165, 0.05, 0.036)], "storm", 11, 2, 2.4)
    rider.box((0.012, 0.13, 0.02), (0.08, 0, 0.103), (0, -40, 0), "glow_amber", 0.002)
    for s in (-1, 1):
        rider.limb((0.0, s * 0.05, 0.0), (0.15, s * 0.098, 0.0), 0.034, "storm", r2=0.028, seg=8)
        rider.limb((0.15, s * 0.098, 0.0), (0.06, s * 0.1, -0.155), 0.027, "storm", r2=0.022, seg=8)
        bead(rider, 0.031, (0.158, s * 0.099, 0.004), "rust", (0.9, 1, 1.1), seg=8, rows=5)
        rider.box((0.1, 0.045, 0.035), (0.08, s * 0.102, -0.18), (0, 6, 0), "black", 0.008)
        rider.rod((0.08, s * 0.05, -0.19), (0.08, s * 0.12, -0.2), 0.009, "steel", seg=6)
        bead(rider, 0.034, (0.085, s * 0.082, 0.142), "rust", seg=9, rows=5)
        rider.limb((0.085, s * 0.082, 0.142), (0.15, s * 0.135, 0.085), 0.025, "storm", r2=0.021, seg=8)
        rider.limb((0.15, s * 0.135, 0.085), (0.235, s * 0.145, 0.1), 0.021, "storm", r2=0.018, seg=8)
        bead(rider, 0.023, (0.244, s * 0.146, 0.1), "black", seg=8, rows=5)
    head = rider.part("head", (0.118, 0, 0.18))
    head.sways("z", 9, 1.7)
    head.cyl(0.028, 0.04, (0.0, 0, 0.0), mat="iron", seg=8, bevel=0)
    head.ball(0.07, (0.018, 0, 0.048), mat="rust", squash=(1.12, 0.98, 1), seg=16)
    head.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.03, 0.052, 0.0), (0.095, 0.036, -0.004), (0.1, 0.034, 0.022), (0.04, 0.06, 0.022))], mat="rust_dark", bevel=0.005)
    arc(head, [(0.077, 0.034), (0.077, 0.066)], -64, 64, 0.012, (0.02, 0, 0), "glow_red", 8, 0)
    head.box((0.13, 0.022, 0.012), (0.01, 0, 0.116), mat="cream", bevel=0.003)
    # The bag it has on its back, which is bigger than it is.
    bag = rider.part("bag", (-0.01, 0, 0.11))
    bag.sways("y", 2.5, 0.55)
    bag.box((0.2, 0.27, 0.25), (-0.115, 0, 0.1), mat="teal", bevel=0.014)
    bag.box((0.212, 0.282, 0.03), (-0.115, 0, 0.215), mat="teal", bevel=0.006)
    for z in (0.02, 0.17):
        bag.box((0.205, 0.275, 0.014), (-0.115, 0, z), mat="white", bevel=0.002)
    bag.box((0.006, 0.12, 0.08), (-0.217, 0, 0.095), mat="white", bevel=0)
    bag.slab([(-0.045, 0.01), (0.0, 0.01), (0.0, 0.03), (0.045, 0), (0.0, -0.03), (0.0, -0.01), (-0.045, -0.01)], 0.006, (-0.221, 0, 0.095), plane="yz", mat="teal", bevel=0)
    for s in (-1, 1):
        bag.slab([(-0.045, 0.01), (0.0, 0.01), (0.0, 0.03), (0.045, 0), (0.0, -0.03), (0.0, -0.01), (-0.045, -0.01)], 0.006, (-0.115, s * 0.1365, 0.095), plane="xz", mat="white", bevel=0)
        bag.pipe([(-0.02, s * 0.06, 0.18), (0.06, s * 0.062, 0.13), (0.1, s * 0.064, 0.06), (0.03, s * 0.07, -0.02), (-0.02, s * 0.07, 0.0)], 0.01, "dark", 5, 3)
    # What wouldn't go in it.
    for x, y, z, size, turn, mat in ((-0.12, 0.03, 0.262, (0.15, 0.17, 0.065), 9, "cardboard"), (-0.105, -0.02, 0.32, (0.11, 0.1, 0.055), -16, "cardboard")):
        bag.box(size, (x, y, z), (0, 0, turn), mat, 0.005)
        bag.box((size[0] * 1.01, 0.022, size[2] * 1.02), (x, y, z), (0, 0, turn), "cream", 0)
    bag.pipe([(-0.118, 0.145, 0.2), (-0.12, 0.1, 0.298), (-0.11, 0.0, 0.354), (-0.11, -0.07, 0.34), (-0.118, -0.145, 0.2)], 0.006, "rope", 5, 3)
    bike.box((0.15, 0.13, 0.016), (-0.27, 0, 0.335), (0, 6, 0), "iron", 0)
    bike.box((0.1, 0.12, 0.055), (-0.335, 0, 0.368), (0, 6, 10), "cardboard", 0.005)
    bike.box((0.101, 0.022, 0.056), (-0.335, 0, 0.368), (0, 6, 10), "red", 0)
    tail_lamp(bike, (-0.345, 0, 0.3), 0.018)
    m.joint("muzzle", (0.43, 0, 0.405), on=bike)
