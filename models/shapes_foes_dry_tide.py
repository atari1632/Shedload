"""Enemies of the Long Dry and of Low Tide."""
import math
import random

from kit import both, model, ring_of, stride
from mathutils import Vector
from shapes_foes_a import _closed, _rows, bead, crawler, grille, studs, sweep
from shapes_foes_b import Spine, arc, scuttle


# ---- Shapes that only these need ----

def drift(m, name, at, up=0.03, seconds=2.6):
    """A part that rises and sinks all the time without tipping. It's on the end of a long arm that isn't there."""
    long, by = 1.5, math.degrees(up / 1.5)
    arm = m.part(name + "_arm", (at[0] - long, at[1], at[2]))
    arm.sways("y", by, seconds)
    held = arm.part(name + "_level", (long, 0, 0))
    held.sways("y", -by, seconds)
    return held.part(name)


def loft(p, sections, mat, bevel=0.0):
    """A skin over some outlines, one after another, with the same number of points in each."""
    n = len(sections[0])
    points = [v for line in sections for v in line]
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(sections) - 1) for k in range(n)]
    faces += [tuple(range(n)), tuple(range(len(points) - n, len(points)))]
    return _closed(p, points, faces, mat, bevel)


def band(p, sections, mat, bevel=0.0):
    """The same, but it goes all the way round and joins up with itself."""
    n, count = len(sections[0]), len(sections)
    faces = [(i * n + k, i * n + (k + 1) % n, ((i + 1) % count) * n + (k + 1) % n, ((i + 1) % count) * n + k) for i in range(count) for k in range(n)]
    return _closed(p, [v for line in sections for v in line], faces, mat, bevel)


def knobbly(p, r, wide, out, hub="rust", lugs=10):
    """A sand tyre, with its lugs in two rows that take turns."""
    p.lathe([(r * 0.5, -wide / 2), (r * 0.8, -wide / 2), (r * 0.92, -wide * 0.36), (r * 0.92, wide * 0.36), (r * 0.8, wide / 2), (r * 0.5, wide / 2)], axis="y", mat="rubber", seg=18)
    for i in range(lugs):
        for s in (-1, 1):
            a = math.tau * (i + 0.25 * s) / lugs
            p.box((r * 0.17, wide * 0.52, r * 0.27), (math.cos(a) * r * 0.93, s * wide * 0.27, -math.sin(a) * r * 0.93), (0, math.degrees(a), 0), "rubber", 0)
    p.cyl(r * 0.53, wide * 0.8, axis="y", mat="dark", seg=14, bevel=0)
    p.lathe([(r * 0.58, 0), (r * 0.58, wide * 0.1), (r * 0.48, wide * 0.12), (r * 0.36, wide * 0.02), (0, wide * 0.02)], (0, out * wide * 0.4, 0), axis="y" if out > 0 else "-y", mat=hub, seg=16)
    p.cyl(r * 0.17, wide * 0.24, (0, out * wide * 0.46, 0), axis="y", mat="iron", seg=8, bevel=0)
    for (x, z, _), _a in ring_of(5, r * 0.3):
        p.cyl(r * 0.05, wide * 0.1, (x, out * wide * 0.44, z), axis="y", mat="steel", seg=5, bevel=0)


def barrel(p, a, b, r, mat="steel_dark", tip="iron"):
    """A gun barrel from one point to another, with a thicker end that's dark inside."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    p.rod(a, b - way * r * 2.2, r, mat, seg=8)
    p.tube(r * 1.35, r * 2.6, r * 0.5, b - way * r * 1.3, axis=way, mat=tip, seg=8, bevel=0)


def bone(p, a, b, r, mat, seg=8, ends=0.7):
    """A straight piece of a leg, fatter in the middle."""
    a, b = Vector(a), Vector(b)
    h = (b - a).length / 2
    p.lathe([(0, -h), (r * ends, -h), (r, -h * 0.35), (r, h * 0.3), (r * ends, h), (0, h)], (a + b) / 2, axis=b - a, mat=mat, seg=seg)


def links(p, points, size, mat="iron", wire=0.009):
    """A chain, lighter than the kit's."""
    n = 0
    for a, b in zip([Vector(v) for v in points], [Vector(v) for v in points[1:]]):
        way = (b - a).normalized()
        side = way.orthogonal().normalized()
        count = max(1, round((b - a).length / (size * 0.72)))
        for i in range(count):
            middle, out = a.lerp(b, (i + 0.5) / count), (side if n % 2 else way.cross(side)) * size * 0.3
            far = way * (size / 2 - wire)
            p.pipe([middle + out + far * 0.5, middle + far, middle - out + far * 0.5, middle - out - far * 0.5, middle - far, middle + out - far * 0.5], wire, mat, 4, 1, closed=True)
            n += 1


def cog(p, r, wide, teeth, at, mat="iron", deep=0.012):
    """A cog that stands up, facing sideways, without the kit's bevels."""
    line = []
    for i in range(teeth):
        for d, q in ((-0.3, r - deep), (-0.17, r), (0.17, r), (0.3, r - deep)):
            a = math.tau * (i + d) / teeth
            line.append((math.cos(a) * q, math.sin(a) * q))
    p.slab(line, wide, at, plane="xz", mat=mat, bevel=0)


def lamp(p, at, r, axis="x", rim="steel_dark"):
    """A red eye in a rim, for where there are several."""
    way = Vector((1, 0, 0) if axis == "x" else axis).normalized()
    p.lathe([(0, -r), (r * 0.9, -r * 0.8), (r * 1.35, 0), (r * 1.35, r * 0.4), (r, r * 0.4)], at, axis=way, mat=rim, seg=14)
    p.dome(r * 1.02, Vector(at) + way * r * 0.3, axis=way, mat="glow_red", squash=(1, 1, 0.55), seg=12)


def along(line, t):
    """A point part of the way along some others: 0 is the first and 1 the second."""
    i = max(0, min(int(t), len(line) - 2))
    return Vector(line[i]).lerp(Vector(line[i + 1]), t - i)


# ---- The Long Dry ----

@model("foe_dust_buggy")
def dust_buggy(m):
    # Some tubes, an engine and a gun, going much too fast.
    for x, y, r, wide, name in ((-0.285, 0.33, 0.165, 0.155, "back"), (0.315, 0.315, 0.13, 0.115, "front")):
        def pair(s, x=x, y=y, r=r, wide=wide, name=name):
            w = m.part("wheel_%s_%s" % (name, "left" if s > 0 else "right"), (x, s * y, r * 1.015))
            w.rolls(r)
            knobbly(w, r, wide, s)
        both(pair)
    body = m.part("body")
    body.sways("x", 0.7, 0.45)
    # The arms the wheels are on, and their springs.
    for x, y, r in ((-0.285, 0.33, 0.165), (0.315, 0.315, 0.13)):
        def arms(s, x=x, y=y, r=r):
            for d in (-0.05, 0.05):
                body.rod((x + d, s * 0.12, 0.15), (x, s * (y - 0.03), r), 0.013, "iron", seg=6)
            top = Vector((x - 0.02, s * 0.15, 0.34 if x < 0 else 0.3))
            low = Vector((x, s * (y - 0.085), r + 0.01))
            body.rod(top, low, 0.011, "chrome", seg=6)
            if x > 0:
                body.coil(top, low, 0.024, 4, 0.0085, "rust", 4)
            else:
                body.rod(top.lerp(low, 0.1), top.lerp(low, 0.65), 0.022, "rust", seg=8)
        both(arms)
    # The tub: a floor, and sides you climb in over.
    body.box((0.68, 0.32, 0.05), (-0.06, 0, 0.145), mat="sand_dark")
    side = [(-0.43, 0.23), (-0.38, 0.13), (0.2, 0.115), (0.27, 0.16), (0.24, 0.31), (0.17, 0.335), (0.115, 0.25), (0.06, 0.215), (-0.05, 0.215), (-0.11, 0.25), (-0.15, 0.36), (-0.4, 0.36), (-0.44, 0.33)]
    both(lambda s: body.slab(side, 0.032, (0, s * 0.18, 0), plane="xz", mat="sand_paint", bevel=0.007))
    both(lambda s: body.slab([(-0.36, 0.17), (0.17, 0.15), (0.2, 0.18), (-0.38, 0.205)], 0.012, (0, s * 0.198, 0), plane="xz", mat="rust", bevel=0.003))
    both(lambda s: studs(body, [(x, s * 0.196, z) for x, z in ((-0.38, 0.33), (-0.28, 0.33), (-0.18, 0.33), (0.19, 0.29), (0.22, 0.2))], 0.011, "y" if s > 0 else "-y"))
    body.box((0.03, 0.34, 0.2), (-0.155, 0, 0.25), mat="sand_dark")
    body.box((0.03, 0.34, 0.12), (-0.42, 0, 0.27), (0, 8, 0), mat="sand_paint")
    both(lambda s: body.cyl(0.02, 0.014, (-0.44, s * 0.125, 0.29), axis="-x", mat="glow_red", seg=10, bevel=0))
    grille(body, (0.13, 0.055), 3, (-0.438, 0, 0.27), (0, 8, 180), frame="iron", slat="iron")
    # The nose, with a bull bar to push it through things.
    body.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.2, 0.17, 0.12), (0.2, 0.17, 0.3), (0.23, 0.12, 0.335), (0.44, 0.11, 0.15), (0.45, 0.11, 0.23), (0.42, 0.08, 0.265))], mat="sand_paint", bevel=0.009)
    body.box((0.17, 0.05, 0.012), (0.33, 0, 0.308), (0, 20, 0), mat="rust", bevel=0.003)
    both(lambda s: grille(body, (0.055, 0.12), 4, (0.335, s * 0.068, 0.303), (0, -70, 0), slat="iron"))
    for z in (0.15, 0.225):
        body.pipe([(0.4, -0.14, z), (0.468, -0.1, z), (0.475, 0, z), (0.468, 0.1, z), (0.4, 0.14, z)], 0.0125, "iron", 6, 2)
    both(lambda s: body.rod((0.472, s * 0.06, 0.14), (0.472, s * 0.06, 0.235), 0.011, "iron", seg=6))
    both(lambda s: lamp(body, (0.435, s * 0.075, 0.294), 0.034))
    # The cage.
    def cage(s):
        body.pipe([(0.42, s * 0.12, 0.25), (0.22, s * 0.175, 0.345), (0.075, s * 0.155, 0.57), (-0.16, s * 0.155, 0.58), (-0.415, s * 0.17, 0.37)], 0.0155, "rust", 7, 1)
        body.rod((-0.16, s * 0.175, 0.33), (-0.16, s * 0.155, 0.58), 0.0145, "rust", seg=7)
        body.rod((-0.05, s * 0.18, 0.22), (0.075, s * 0.155, 0.57), 0.011, "rust", seg=6)
        body.rod((-0.16, s * 0.15, 0.56), (-0.16, -s * 0.16, 0.36), 0.009, "rust", seg=6)
        for at in ((0.075, s * 0.155, 0.57), (-0.16, s * 0.155, 0.58)):
            bead(body, 0.021, at, "rust", seg=6, rows=4)
    both(cage)
    for x, z in ((0.22, 0.345), (0.075, 0.57), (-0.16, 0.58)):
        body.rod((x, -0.16, z), (x, 0.16, z), 0.0135, "rust", seg=7)
    # A seat with nobody in it, and a wheel that turns by itself.
    body.box((0.13, 0.16, 0.05), (-0.055, 0, 0.19), mat="leather", bevel=0.012)
    body.box((0.045, 0.16, 0.2), (-0.125, 0, 0.3), (0, -10, 0), mat="leather", bevel=0.014)
    body.box((0.04, 0.09, 0.06), (-0.142, 0, 0.42), (0, -10, 0), mat="leather", bevel=0.012)
    body.box((0.03, 0.32, 0.07), (0.19, 0, 0.29), mat="dark")
    body.rod((0.19, 0, 0.29), (0.105, 0, 0.335), 0.01, "iron", seg=6)
    wheel = body.part("steering", (0.1, 0, 0.338), (0, -28, 0))
    wheel.sways("x", 40, 2.7)
    wheel.ring(0.05, 0.0085, axis="x", mat="black", seg=14, sides=5)
    for a in (90, 210, 330):
        wheel.rod((0, 0, 0), (0, math.cos(math.radians(a)) * 0.05, math.sin(math.radians(a)) * 0.05), 0.006, "steel", seg=5)
    # The engine sits in the back in the open, with four pipes.
    body.box((0.2, 0.13, 0.12), (-0.285, 0, 0.29), mat="iron")
    body.box((0.16, 0.09, 0.05), (-0.285, 0, 0.365), mat="steel_dark")
    body.cyl(0.052, 0.045, (-0.27, 0, 0.405), mat="steel", seg=14)
    body.cyl(0.03, 0.02, (-0.27, 0, 0.434), mat="red", seg=10)
    for s in (-1, 1):
        for x in (-0.33, -0.24):
            body.cyl(0.032, 0.07, (x, s * 0.09, 0.325), (s * -35, 0, 0), axis="y" if s > 0 else "-y", mat="steel_dark", seg=8, bevel=0)
            body.pipe([(x, s * 0.115, 0.345), (x - 0.03, s * 0.135, 0.385), (x - 0.075, s * 0.13, 0.44)], 0.0135, "copper", 5, 2)
            body.tube(0.0185, 0.05, 0.005, (x - 0.09, s * 0.128, 0.462), axis=(-0.55, 0, 0.83), mat="steel_dark", seg=8, bevel=0)
    # Mudguards, what's left of them.
    def guard(s):
        arc(body, [(0.198, -0.075), (0.202, 0), (0.198, 0.075)], -62, 42, 0.014, (-0.285, s * 0.33, 0.168), "sand_paint", 6, 0.004, "y")
        body.rod((-0.3, s * 0.18, 0.33), (-0.3, s * 0.33, 0.355), 0.0115, "iron", seg=6)
    both(guard)
    # The rack, and the gun on it.
    for y in (-0.09, 0, 0.09):
        body.box((0.25, 0.025, 0.014), (-0.0425, y, 0.592), mat="iron", bevel=0.003)
    body.lathe([(0, 0), (0.075, 0), (0.075, 0.018), (0.035, 0.03), (0.026, 0.06), (0, 0.06)], (-0.03, 0, 0.59), mat="steel_dark", seg=14)
    gun = body.part("gun", (-0.03, 0, 0.672))
    gun.sways("z", 9, 3.4)
    both(lambda s: gun.box((0.07, 0.014, 0.075), (0, s * 0.038, 0), mat="iron", bevel=0.004))
    gun.box((0.2, 0.062, 0.07), (-0.015, 0, 0.018), mat="gunmetal")
    gun.box((0.12, 0.046, 0.018), (-0.02, 0, 0.06), mat="steel_dark")
    gun.cyl(0.0285, 0.16, (0.155, 0, 0.022), axis="x", mat="steel_dark", seg=12, bevel=0.003)
    for x in (0.105, 0.155, 0.205):
        gun.ring(0.029, 0.006, (x, 0, 0.022), axis="x", mat="gunmetal", seg=10, sides=4)
    barrel(gun, (0.23, 0, 0.022), (0.37, 0, 0.022), 0.0155, "steel")
    gun.cyl(0.055, 0.05, (0.005, 0.07, 0.01), axis="y", mat="olive", seg=14)
    gun.cyl(0.02, 0.06, (0.005, 0.07, 0.01), axis="y", mat="iron", seg=8)
    both(lambda s: gun.rod((-0.11, s * 0.018, 0.02), (-0.155, s * 0.03, 0.035), 0.0085, "leather", seg=6))
    gun.rod((0.235, 0, 0.04), (0.235, 0, 0.07), 0.005, "steel", seg=5)
    gun.cyl(0.018, 0.03, (0.045, 0, 0.082), axis="x", mat="iron", seg=10)
    gun.cyl(0.013, 0.008, (0.062, 0, 0.082), axis="x", mat="glow_red", seg=8, bevel=0)
    m.joint("muzzle", (0.375, 0, 0.022), on=gun)
    # A flag, so that the others can find it when it's rolled over behind a dune.
    whip = body.part("whip", (-0.4, 0.15, 0.36))
    whip.sways("x", 6, 0.9)
    whip.pipe([(0, 0, 0), (0.0, 0, 0.2), (-0.03, 0, 0.42)], 0.0055, "iron", 5, 3, r2=0.0035)
    whip.slab([(0, 0), (0.006, 0.075), (-0.1, 0.03)], 0.007, (-0.021, 0, 0.345), plane="xz", mat="orange", bevel=0)
    body.box((0.09, 0.05, 0.12), (-0.38, -0.13, 0.43), (0, 0, 6), mat="olive")
    body.cyl(0.013, 0.02, (-0.355, -0.128, 0.495), mat="iron", seg=8, bevel=0)


@model("foe_scorpion")
def scorpion(m):
    # Six feet of armour with a chemical works at the far end of it.
    body = m.part("body")
    body.bobs(0.01)
    skin = Spine([(-0.25, 0.265, 0.045, 0.045), (-0.215, 0.262, 0.095, 0.07), (-0.12, 0.25, 0.142, 0.096), (-0.01, 0.245, 0.155, 0.104), (0.09, 0.242, 0.142, 0.096), (0.17, 0.235, 0.11, 0.075), (0.215, 0.225, 0.065, 0.045)])
    skin.fill(body, "sand_dark", 16, 2)
    for i, (a, b) in enumerate(((0.7, 1.75), (1.6, 2.65), (2.5, 3.55), (3.4, 4.45), (4.3, 5.75))):
        skin.plate(body, a, b, -14, 194, "sand_paint", 0.012 + 0.004 * (i % 2) + (0.006 if i == 4 else 0), 0.022, 2, 7, 0.004)
        both(lambda s: studs(body, [skin.spot((a + b) / 2, 90 + s * 78, 0.016 + 0.004 * (i % 2))], 0.013, (0, s, 0.2), "iron"))
    # A tank of it under glass, all the way down the back.
    for t in (1.7, 2.6, 3.5):
        at = skin.spot(t, 90, 0.012)
        body.cyl(0.036, 0.024, at, mat="iron", seg=12, bevel=0)
        bead(body, 0.031, at + Vector((0, 0, 0.008)), "acid", (1, 1, 0.7), seg=10, rows=5)
    # Its face: two big eyes, four little ones, and two things to chew with.
    for s in (-1, 1):
        at = skin.spot(5.05, 90 - s * 40, 0.02)
        body.cyl(0.036, 0.03, at, axis=(0.6, s * 0.45, 0.65), mat="iron", seg=12, bevel=0)
        bead(body, 0.029, at + Vector((0.6, s * 0.45, 0.65)) * 0.015, "glow_red", seg=10, rows=6)
        for x, y, z in ((0.2, 0.026, 0.268), (0.215, 0.055, 0.25)):
            bead(body, 0.0125, (x + 0.008, s * y, z), "glow_red", seg=7, rows=4)
        fang = body.part("fang_" + ("left" if s > 0 else "right"), (0.21, s * 0.035, 0.215))
        fang.sways("z", 10 * s, 0.8)
        fang.hull([(0, -0.02, 0.02), (0, 0.02, 0.02), (0, -0.018, -0.024), (0, 0.018, -0.024), (0.05, s * 0.012 - 0.01, 0.008), (0.05, s * 0.012 + 0.01, 0.008), (0.066, -s * 0.012, -0.03)], mat="steel_dark", bevel=0.004)

    def pincer(s):
        side = "left" if s > 0 else "right"
        arm = body.part("arm_" + side, (0.13, s * 0.105, 0.215))
        arm.sways("z", 6 * s, 2.3, 0.0 if s > 0 else 0.35)
        bead(arm, 0.04, (0, 0, 0), "iron", seg=9, rows=5)
        elbow, wrist = Vector((0.03, s * 0.135, 0.045)), Vector((0.105, s * 0.165, 0.01))
        bone(arm, (0, 0, 0), elbow, 0.039, "sand_paint", 9)
        bead(arm, 0.037, elbow, "iron", seg=8, rows=5)
        bone(arm, elbow, wrist, 0.037, "sand_paint", 9)
        bead(arm, 0.031, wrist, "iron", seg=8, rows=5)
        # The hand is as big as its head.
        hand = arm.part("hand_" + side, wrist, (0, 0, -s * 18))
        hand.sways("y", 5, 1.7, 0.2 if s > 0 else 0.7)
        sweep(hand, [(0.0, 0, 0, 0.03, 0.028), (0.045, s * 0.008, 0, 0.066, 0.05), (0.095, s * 0.012, 0, 0.07, 0.052), (0.14, s * 0.02, 0, 0.046, 0.036)], "sand_paint", 11, 2, ends=(0.6, 0.4))
        hand.hull([(x, y, z) for x, y in ((0.03, -0.03), (0.03, 0.03), (0.1, -0.034), (0.1, 0.034)) for z in (0.03, 0.058)], mat="sand_dark", bevel=0.005)
        studs(hand, [(x, y, 0.057) for x in (0.045, 0.085) for y in (-0.018, 0.018)], 0.0095)
        sweep(hand, [(0.12, s * 0.036, 0, 0.034, 0.03), (0.17, s * 0.054, 0, 0.026, 0.024), (0.215, s * 0.04, 0, 0.015, 0.015), (0.232, s * 0.026, 0, 0.008, 0.008)], "sand_dark", 7, 2, ends=(1, 0.4))
        bead(hand, 0.0135, (0.232, s * 0.026, 0), "acid", (1.6, 1, 1), seg=7, rows=5)
        finger = hand.part("finger_" + side, (0.115, -s * 0.03, 0))
        finger.sways("z", -13 * s, 1.15, 0.0 if s > 0 else 0.4)
        finger.cyl(0.026, 0.072, mat="iron", seg=10)
        sweep(finger, [(0.0, 0, 0, 0.026, 0.026), (0.05, -s * 0.014, 0, 0.022, 0.022), (0.092, s * 0.004, 0, 0.012, 0.012), (0.106, s * 0.018, 0, 0.007, 0.007)], "sand_dark", 7, 2, ends=(1, 0.4))
        bead(finger, 0.0125, (0.106, s * 0.018, 0), "acid", (1.6, 1, 1), seg=7, rows=5)
        for i in range(3):
            hand.rod((0.148 + i * 0.024, s * 0.034, 0), (0.15 + i * 0.024, s * 0.008, 0), 0.0085, "bone", r2=0.001, seg=5)
    both(pincer)
    # Eight legs that go up and out before they come down.
    for s in (-1, 1):
        for i, (x, angle, long) in enumerate(((0.09, 48, 1.0), (0.02, 80, 0.94), (-0.06, 108, 0.98), (-0.14, 138, 1.08))):
            name = "%d%s" % (i, "l" if s > 0 else "r")
            hip = body.part("hip_" + name, (x, s * 0.112, 0.19), (0, 0, s * angle))
            bead(hip, 0.03, (0, 0, 0), "iron", seg=7, rows=4)
            up = Vector((0.115 * long, 0, 0.085))
            bone(hip, (0, 0, 0), up, 0.03, "sand_paint", 7)
            knee = hip.part("knee_" + name, up)
            bead(knee, 0.027, (0, 0, 0), "iron", seg=7, rows=4)
            ankle, toe = Vector((0.085 * long, 0, -0.13)), Vector((0.125 * long, 0, -0.274))
            bone(knee, (0, 0, 0), ankle, 0.0255, "sand_paint", 7)
            bead(knee, 0.0215, ankle, "iron", seg=6, rows=4)
            knee.rod(ankle, toe, 0.0165, "sand_dark", r2=0.004, seg=6)
            scuttle(hip, knee, s * angle, 0.5 * ((i + (s > 0)) % 2), 15, 14, -6)
    # The tail, in three pieces that each have a mind of their own.
    spots = [(-0.245, 0.275), (-0.352, 0.35), (-0.408, 0.475), (-0.395, 0.615), (-0.315, 0.735), (-0.185, 0.795), (-0.045, 0.78)]
    spots = [Vector((x, 0, z)) for x, z in spots]
    part, pivot = body, Vector()
    for i, (a, b) in enumerate(zip(spots, spots[1:])):
        if i in (0, 2, 4):
            part = part.part("tail_%d" % i, a - pivot)
            part.sways("y", (2.0, 2.6, 4.0)[i // 2], 3.1, -0.12 * i)
            pivot = a
        r = 0.064 - i * 0.0036
        way, long = (b - a).normalized(), (b - a).length
        bead(part, r * 0.88, a - pivot, "acid", seg=10, rows=5)
        middle = (a + b) / 2 - pivot
        part.lathe([(0, -long * 0.4), (r * 0.78, -long * 0.4), (r * 1.06, -long * 0.24), (r * 1.1, long * 0.18), (r * 0.8, long * 0.4), (0, long * 0.4)], middle, axis=way, mat="sand_paint", seg=12)
        part.ring(r * 1.07, 0.0075, middle, axis=way, mat="sand_dark", seg=10, sides=3)
        # A ridge along the outside of it.
        out = Vector((-way.z, 0, way.x))
        part.hull([middle + way * x * long + out * z * r + Vector((0, y, 0)) for x, y, z in ((-0.26, -0.012, 0.9), (-0.26, 0.012, 0.9), (0.24, -0.012, 0.9), (0.24, 0.012, 0.9), (0.2, -0.004, 1.62), (0.2, 0.004, 1.62), (0.02, 0.0, 1.35))], mat="sand_dark", bevel=0.003)
    # The end of it, which is the end of you.
    sting = part.part("sting", spots[-1] - pivot, (0, 34, 0))
    sting.sways("y", 6, 1.6)
    bead(sting, 0.046, (0, 0, 0), "iron", seg=10, rows=6)
    bead(sting, 0.072, (0.075, 0, 0), "acid", (1.2, 1, 0.95), seg=14, rows=8)
    sting.lathe([(0.03, -0.045), (0.062, -0.035), (0.079, 0.0), (0.079, 0.012), (0.06, 0.012)], (0.055, 0, 0), axis="x", mat="sand_paint", seg=14)
    for a in (0, 90, 180, 270):
        w = math.radians(a + 45)
        sting.pipe([(0.06, math.cos(w) * 0.076, math.sin(w) * 0.073), (0.11, math.cos(w) * 0.066, math.sin(w) * 0.064), (0.158, math.cos(w) * 0.026, math.sin(w) * 0.025)], 0.0095, "sand_paint", 5, 2)
    sting.lathe([(0, 0), (0.034, 0), (0.028, 0.022), (0, 0.022)], (0.148, 0, 0), axis="x", mat="iron", seg=10)
    sweep(sting, [(0.16, 0, 0, 0.021), (0.21, 0, -0.006, 0.0145), (0.255, 0, -0.026, 0.008), (0.283, 0, -0.05, 0.003)], "chrome", 8, 2)
    bead(sting, 0.0135, (0.287, 0, -0.057), "acid", (1, 1, 1.35), seg=8, rows=5)
    m.joint("muzzle", (0.29, 0, -0.06), on=sting)


@model("foe_sand_shark")
def sand_shark(m):
    # A tin shark that somebody gave legs to. It has never forgiven them.
    body = m.part("body")
    body.bobs(0.024)
    skin = Spine([(-0.36, 0.515, 0.024, 0.034), (-0.27, 0.505, 0.062, 0.075), (-0.14, 0.485, 0.118, 0.13), (0.0, 0.48, 0.152, 0.158), (0.1, 0.5, 0.152, 0.142), (0.2, 0.533, 0.134, 0.102), (0.32, 0.55, 0.102, 0.068), (0.42, 0.545, 0.056, 0.042), (0.465, 0.54, 0.02, 0.016)])
    skin.fill(body, "sand_paint", 20, 3)
    # A pale belly, as they have.
    skin.plate(body, 1.2, 4.6, lambda f: 270 - 86 * math.sin(math.pi * (0.12 + 0.62 * f)) ** 0.6, lambda f: 270 + 86 * math.sin(math.pi * (0.12 + 0.62 * f)) ** 0.6, "cream", 0.006, 0.02, 9, 8)
    # The seams, and the rivets that hold them.
    for t in (1.05, 2.1, 3.15):
        skin.strap(body, t, 0.0075, "sand_dark", 0.0, -32, 212, 14)
        for d in (-0.09, 0.09):
            studs(body, [skin.spot(t + d, a, 0.0) for a in (0, 36, 144, 180)], 0.0095, (0, 0, 1), "iron")
    for s in (-1, 1):
        middle = 0 if s > 0 else 180
        for t in (3.75, 3.97, 4.19):      # Gills.
            skin.strap(body, t, 0.0095, "dark", -0.002, middle - 26, middle + 30, 5)
        # Small red eyes under heavy brows.
        at = skin.spot(5.35, 90 - s * 50, 0.0)
        look = Vector((0.35, s * 0.85, 0.32)).normalized()
        body.cyl(0.036, 0.024, at, axis=look, mat="iron", seg=12)
        bead(body, 0.028, at + look * 0.012, "glow_red", seg=10, rows=6)
        def lid(f, up):
            return 52 - 17 * f + up * (26 - 4 * f)
        a0, a1 = (lambda f: lid(f, 0), lambda f: lid(f, 1)) if s > 0 else (lambda f: 180 - lid(f, 1), lambda f: 180 - lid(f, 0))
        skin.plate(body, 4.8, 5.95, a0, a1, "sand_dark", 0.026, 0.032, 3, 3, 0.004)
        bead(body, 0.0085, skin.spot(7.3, 90 - s * 45, 0.0), "dark", seg=6, rows=4)
    # The roof of its mouth, and the teeth in it.
    both(lambda s: skin.plate(body, 4.55, 7.0, 236 if s < 0 else 270, 270 if s < 0 else 304, "works_red", 0.003, 0.012, 5, 3))
    for s in (-1, 1):
        for i in range(8):
            t = 4.75 + i * 0.33
            root = skin.spot(t, 270 + s * 47, -0.004)
            long = 0.05 if i % 2 else 0.036
            body.rod(root, root + Vector((0.004, -s * 0.004, -long)), 0.0145, "bone", r2=0.001, seg=5)
    # The jaw.
    jaw = body.part("jaw", (0.085, 0, 0.42), (0, 15, 0))
    jaw.sways("y", 11, 1.5)
    low = Spine([(-0.05, -0.012, 0.075, 0.03), (0.0, -0.014, 0.116, 0.046), (0.09, -0.012, 0.12, 0.05), (0.19, -0.006, 0.094, 0.04), (0.265, 0.0, 0.054, 0.027), (0.298, 0.004, 0.018, 0.012)])
    low.fill(jaw, "sand_paint", 16, 2)
    low.plate(jaw, 0.8, 4.2, 58, 122, "works_red", 0.002, 0.012, 5, 4)
    low.strap(jaw, 2.0, 0.007, "sand_dark", 0.0, 190, 350, 9)
    both(lambda s: jaw.cyl(0.034, 0.026, (0.0, s * 0.118, 0.0), axis="y", mat="iron", seg=12))
    both(lambda s: jaw.cyl(0.016, 0.034, (0.0, s * 0.12, 0.0), axis="y", mat="steel", seg=6, bevel=0))
    for s in (-1, 1):
        for i in range(7):
            t = 1.55 + i * 0.43
            root = low.spot(t, 90 - s * 46, -0.006)
            long = 0.04 if i % 2 else 0.052
            jaw.rod(root, root + Vector((0.002, -s * 0.004, long)), 0.0145, "bone", r2=0.001, seg=5)
    m.joint("muzzle", (0.47, 0, 0.47), on=body)
    # The fin everybody knows.
    body.slab([(0.12, 0.0), (0.07, 0.1), (0.0, 0.22), (-0.07, 0.31), (-0.105, 0.325), (-0.1, 0.24), (-0.115, 0.215), (-0.095, 0.19), (-0.098, 0.1), (-0.13, 0.0)], 0.034, (0.02, 0, 0.605), plane="xz", mat="sand_paint", bevel=0.011)
    body.hull([(x, y, z) for x, z in ((0.155, 0.625), (-0.13, 0.605), (0.1, 0.665), (-0.1, 0.665)) for y in (-0.034, 0.034)], mat="sand_dark", bevel=0.006)
    both(lambda s: studs(body, [(x, s * 0.032, 0.645) for x in (-0.09, -0.02, 0.05, 0.1)], 0.0105, "y" if s > 0 else "-y"))
    body.slab([(0.045, 0.0), (-0.03, 0.075), (-0.055, 0.07), (-0.035, 0.0)], 0.022, (-0.235, 0, 0.56), plane="xz", mat="sand_dark", bevel=0.005)
    # The tail goes from side to side, as if there were water.
    tail = body.part("tail", (-0.345, 0, 0.515))
    tail.sways("z", 15, 1.3)
    tail.cyl(0.034, 0.075, mat="iron", seg=10)
    tail.slab([(0.02, 0.03), (-0.05, 0.13), (-0.105, 0.29), (-0.135, 0.3), (-0.125, 0.16), (-0.085, 0.03), (-0.095, -0.06), (-0.135, -0.155), (-0.115, -0.165), (-0.045, -0.09), (0.02, -0.03)], 0.03, plane="xz", mat="sand_paint", bevel=0.009)
    both(lambda s: tail.box((0.07, 0.01, 0.045), (-0.03, s * 0.017, 0.0), mat="sand_dark", bevel=0.003))

    def flipper(s):
        fin = body.part("fin_" + ("left" if s > 0 else "right"), (0.06, s * 0.13, 0.435), (s * -24, 0, 0))
        fin.sways("x", 7 * s, 1.9, 0.0 if s > 0 else 0.25)
        fin.cyl(0.03, 0.12, axis="x", mat="iron", seg=10)
        fin.slab([(0.075, 0.0), (0.05, s * 0.07), (-0.03, s * 0.175), (-0.095, s * 0.215), (-0.105, s * 0.19), (-0.07, s * 0.09), (-0.075, 0.0)], 0.028, mat="sand_paint", bevel=0.008)
    both(flipper)

    def leg(s):
        side = "left" if s > 0 else "right"
        hip = body.part("hip_" + side, (-0.035, s * 0.112, 0.36))
        hip.cyl(0.062, 0.07, axis="y", mat="iron", seg=14)
        hip.cyl(0.024, 0.088, axis="y", mat="steel", seg=6, bevel=0)
        sweep(hip, [(0, 0, 0.01, 0.044, 0.058), (0.025, s * 0.004, -0.07, 0.04, 0.052), (0.05, s * 0.006, -0.15, 0.03, 0.034)], "sand_paint", 10, 2)
        knee = hip.part("knee_" + side, (0.05, s * 0.006, -0.15))
        knee.cyl(0.036, 0.076, axis="y", mat="iron", seg=12)
        knee.beam((0, 0, 0), (-0.055, 0, -0.155), (0.05, 0.05), "sand_dark", taper=(0.7, 0.7))
        knee.rod((0.02, 0, -0.03), (-0.025, 0, -0.14), 0.011, "chrome", seg=6)
        foot = knee.part("foot_" + side, (-0.055, 0, -0.16))
        foot.cyl(0.027, 0.06, axis="y", mat="iron", seg=10)
        foot.box((0.075, 0.075, 0.03), (0.005, 0, -0.026), mat="sand_dark", taper=(0.8, 0.8))
        for y, x, w in ((0.05, 0.095, 20), (0, 0.115, 0), (-0.05, 0.095, -20)):
            foot.hull([(0.02, y * 0.4 - 0.02, -0.05), (0.02, y * 0.4 + 0.02, -0.05), (0.02, y * 0.4 - 0.015, -0.01), (0.02, y * 0.4 + 0.015, -0.01), (x, y * 1.2 - 0.014, -0.05), (x, y * 1.2 + 0.014, -0.05), (x - 0.01, y * 1.2, -0.022)], mat="sand_paint", bevel=0.005)
            foot.rod((x - 0.006, y * 1.18, -0.038), (x + 0.028, y * 1.36, -0.046), 0.0105, "steel", r2=0.002, seg=5)
        foot.hull([(-0.02, -0.018, -0.05), (-0.02, 0.018, -0.05), (-0.02, 0, -0.012), (-0.085, -0.01, -0.05), (-0.085, 0.01, -0.05), (-0.075, 0, -0.03)], mat="sand_paint", bevel=0.004)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=24, lift=34)
    both(leg)


@model("foe_sun_mirror")
def sun_mirror(m):
    # A lighthouse for a place with no sea. The steps are bolted to the desert.
    def step(half, cut):
        return [(half, half - cut), (half - cut, half), (cut - half, half), (-half, half - cut), (-half, cut - half), (cut - half, -half), (half - cut, -half), (half, cut - half)]
    m.slab(step(0.44, 0.075), 0.085, (0, 0, 0.0425), mat="sand_dark", bevel=0.012)
    m.slab(step(0.355, 0.075), 0.08, (0, 0, 0.12), mat="sand_paint", bevel=0.012)
    for x in (-1, 1):
        for y in (-1, 1):
            m.cyl(0.04, 0.012, (x * 0.365, y * 0.365, 0.089), mat="iron", seg=12, bevel=0)
            m.bolt(0.028, 0.034, (x * 0.365, y * 0.365, 0.104), mat="steel")
    for a in (0, 90, 180, 270):
        w = math.radians(a)
        c, s = round(math.cos(w)), round(math.sin(w))
        studs(m, [(c * 0.355 - s * y, s * 0.355 + c * y, 0.12) for y in (-0.2, -0.07, 0.07, 0.2)], 0.0125, (c, s, 0))
        studs(m, [(c * 0.44 - s * y, s * 0.44 + c * y, 0.045) for y in (-0.28, -0.1, 0.1, 0.28)], 0.0125, (c, s, 0))
    m.lathe([(0, 0.15), (0.3, 0.15), (0.3, 0.175), (0.275, 0.185), (0.275, 0.235), (0, 0.235)], mat="sand_dark", seg=28, bevel=0.005)
    studs(m, [p for p, _ in ring_of(14, 0.288, 10, 0.18)], 0.012)
    # What it runs on, and somebody's breakfast.
    m.box((0.11, 0.17, 0.12), (-0.285, -0.17, 0.215), mat="iron")
    m.box((0.115, 0.03, 0.125), (-0.285, -0.2, 0.215), mat="dark", bevel=0.002)
    for y, mat in ((-0.12, "red"), (-0.155, "black")):
        m.cyl(0.013, 0.03, (-0.285, y, 0.285), mat=mat, seg=8, bevel=0)
    m.cyl(0.055, 0.014, (0.29, 0.275, 0.167), mat="black", seg=16, bevel=0.003)
    m.ring(0.055, 0.006, (0.29, 0.275, 0.175), mat="black", seg=16, sides=5)
    m.beam((0.33, 0.24, 0.175), (0.405, 0.17, 0.185), (0.018, 0.01), "wood")
    m.slab([(0.036, 0.004), (0.022, 0.03), (-0.008, 0.028), (-0.034, 0.02), (-0.03, -0.012), (-0.01, -0.033), (0.024, -0.026)], 0.008, (0.29, 0.275, 0.178), mat="white", bevel=0.002)
    bead(m, 0.0155, (0.292, 0.277, 0.182), "yellow", (1, 1, 0.75), seg=9, rows=5)
    # The fork it hangs in goes round.
    fork = m.part("fork", (0, 0, 0.235))
    fork.sways("z", 9, 9.0)
    fork.lathe([(0, 0), (0.25, 0), (0.25, 0.028), (0.2, 0.05), (0, 0.05)], mat="sand_paint", seg=26, bevel=0.005)
    for s in (-1, 1):
        fork.slab([(-0.12, 0.0), (0.12, 0.0), (0.085, 0.16), (0.075, 0.38), (0.045, 0.43), (-0.045, 0.43), (-0.075, 0.38), (-0.085, 0.16)], 0.05, (0, s * 0.305, 0.02), plane="xz", mat="sand_paint", bevel=0.01)
        fork.box((0.2, 0.08, 0.04), (0, s * 0.265, 0.03), mat="sand_dark")
        fork.slab([(-0.05, 0.05), (0.05, 0.05), (0.035, 0.25), (-0.035, 0.25)], 0.014, (0, s * 0.332, 0.02), plane="xz", mat="sand_dark", bevel=0.004)
        fork.cyl(0.062, 0.03, (0, s * 0.338, 0.375), axis="y", mat="iron", seg=16)
        for (x, z, _), _a in ring_of(6, 0.043):
            fork.cyl(0.0085, 0.02, (x, s * 0.35, 0.375 + z), axis="y", mat="steel", seg=6, bevel=0)
    # A handwheel, for when it's stuck.
    crank = fork.part("crank", (0, -0.375, 0.375))
    crank.sways("y", 26, 6.5)
    crank.cyl(0.018, 0.06, axis="y", mat="steel", seg=8, bevel=0)
    crank.ring(0.078, 0.01, (0, -0.022, 0), axis="y", mat="rust", seg=18, sides=6)
    for a in (0, 60, 120):
        w = math.radians(a)
        crank.rod((math.cos(w) * 0.078, -0.022, math.sin(w) * 0.078), (-math.cos(w) * 0.078, -0.022, -math.sin(w) * 0.078), 0.007, "rust", seg=5)
    # The drum with the mirror in it.
    head = fork.part("head", (0, 0, 0.375))
    head.sways("y", 4, 6.5)
    head.lathe([(0, -0.225), (0.09, -0.222), (0.175, -0.195), (0.235, -0.135), (0.262, -0.05), (0.266, 0.09), (0.3, 0.095), (0.3, 0.165), (0.272, 0.165), (0.268, 0.135)], axis="x", mat="sand_paint", seg=30, bevel=0)
    head.ring(0.3, 0.012, (0.13, 0, 0), axis="x", mat="sand_dark", seg=30, sides=6)
    head.ring(0.267, 0.011, (0.0, 0, 0), axis="x", mat="sand_dark", seg=30, sides=6)
    head.ring(0.24, 0.01, (-0.127, 0, 0), axis="x", mat="sand_dark", seg=26, sides=6)
    studs(head, [(0.168, y, z) for (y, z, _), _a in ring_of(12, 0.285, 15)], 0.0115, "x", "steel")
    both(lambda s: head.cyl(0.045, 0.08, (0, s * 0.27, 0), axis="y", mat="iron", seg=14))
    # The mirror is a bowl of flat pieces, with a lamp where they all look.
    r = 0.27
    rims = [(1.0, 0.0), (0.72, -0.022), (0.38, -0.036), (0.1, -0.04)]
    for (q0, x0), (q1, x1) in zip(rims, rims[1:]):
        for i in range(12):
            face = [(0.142 + x, math.cos(math.radians(a)) * r * q, math.sin(math.radians(a)) * r * q) for q, x, a in ((q0, x0, i * 30), (q0, x0, i * 30 + 30), (q1, x1, i * 30 + 30), (q1, x1, i * 30))]
            # The sky goes across it in two stripes.
            slant = sum(v[1] * 0.8 + v[2] * 0.6 for v in face) / 4
            head.hull(face + [(v[0] - 0.012, v[1], v[2]) for v in face], mat="ice" if -0.13 < slant < -0.02 or 0.06 < slant < 0.11 else "chrome", bevel=0)
    for q in (0.385, 0.72):
        head.ring(r * q, 0.0055, (0.142 - 0.034 * (1 - q * 0.42), 0, 0), axis="x", mat="steel_dark", seg=12, sides=4)
    for i in range(12):
        w = math.tau * i / 12
        c, s = math.cos(w), math.sin(w)
        head.rod((0.108, c * r * 0.3, s * r * 0.3), (0.142, c * r * 0.98, s * r * 0.98), 0.0045, "steel_dark", seg=4)
    head.lathe([(0, 0), (0.088, 0), (0.088, 0.02), (0.07, 0.034), (0, 0.034)], (0.095, 0, 0), axis="x", mat="brass", seg=18, bevel=0.003)
    head.dome(0.069, (0.126, 0, 0), axis="x", mat="glow_amber", squash=(1, 1, 0.6), seg=16)
    # On top a red lamp, and behind it the works.
    head.cyl(0.034, 0.03, (0.04, 0, 0.272), mat="iron", seg=12)
    head.dome(0.026, (0.04, 0, 0.285), mat="glow_red", squash=(1, 1, 1.25), seg=10)
    head.cyl(0.085, 0.05, (-0.225, 0, 0), axis="x", mat="iron", seg=16)
    grille(head, (0.085, 0.07), 4, (-0.252, 0, 0), (0, 0, 180), slat="steel_dark")
    for a in (45, 135, 225, 315):
        w = math.radians(a)
        c, s = math.cos(w), math.sin(w)
        head.pipe([(-0.215, c * 0.08, s * 0.08), (-0.197, c * 0.175, s * 0.175), (-0.135, c * 0.24, s * 0.24), (-0.05, c * 0.266, s * 0.266), (0.095, c * 0.27, s * 0.27)], 0.0125, "sand_dark", 6, 1)
    m.pipe([(-0.285, -0.12, 0.29), (-0.3, -0.05, 0.36), (-0.25, 0.0, 0.33), (-0.2, 0.0, 0.26)], 0.013, "rubber", 6, 3)
    m.joint("muzzle", (0.18, 0, 0), on=head)


@model("foe_landship")
def landship(m):
    # A battleship on caterpillar tracks. The nearest sea is on somebody else's map.
    def side(s):
        crawler(m, s, 0.375, (-0.44, 0.122), (0.36, 0.108), 0.165, 4, 0.13, "sand_dark")
        # A walkway over the top of each track, and the armour that hangs down from it.
        m.box((0.78, 0.17, 0.02), (-0.04, s * 0.375, 0.335), mat="sand_dark")
        m.slab([(-0.36, 0.34), (0.3, 0.34), (0.24, 0.255), (-0.3, 0.255)], 0.02, (0, s * 0.462, 0), plane="xz", mat="sand_paint", bevel=0.005)
        studs(m, [(x, s * 0.473, 0.3) for x in (-0.26, -0.13, 0.0, 0.13, 0.21)], 0.0125, "y" if s > 0 else "-y")
        for x in (-0.3, 0.2):
            m.box((0.08, 0.16, 0.1), (x, s * 0.24, 0.2), mat="iron", bevel=0)
    both(side)
    # The hull, from the stern to the stem: the deck, the waterline and the keel.
    deck = [(-0.61, 0.09, 0.525), (-0.585, 0.165, 0.525), (-0.5, 0.225, 0.52), (-0.32, 0.27, 0.515), (-0.05, 0.285, 0.515), (0.2, 0.275, 0.525), (0.37, 0.225, 0.545), (0.51, 0.14, 0.57), (0.605, 0.055, 0.595), (0.64, 0.008, 0.605)]
    line = [(-0.56, 0.07, 0.33), (-0.535, 0.13, 0.33), (-0.46, 0.185, 0.33), (-0.3, 0.235, 0.33), (-0.05, 0.25, 0.33), (0.2, 0.235, 0.33), (0.36, 0.17, 0.33), (0.49, 0.09, 0.33), (0.575, 0.035, 0.33), (0.61, 0.007, 0.33)]
    keel = [(-0.5, 0.05, 0.27), (-0.48, 0.09, 0.22), (-0.42, 0.14, 0.15), (-0.28, 0.19, 0.11), (-0.05, 0.2, 0.11), (0.2, 0.18, 0.11), (0.36, 0.115, 0.115), (0.5, 0.055, 0.125), (0.61, 0.025, 0.135), (0.67, 0.006, 0.15)]

    def across(a, b, wide=0.0):
        return [[(p[0], p[1] + wide, p[2]), (q[0], q[1] + wide, q[2]), (q[0], -q[1] - wide, q[2]), (p[0], -p[1] - wide, p[2])] for p, q in zip(a, b)]
    loft(m, across(line, deck), "sand_paint", 0.006)
    loft(m, across(keel, line), "rust", 0.006)
    m.pipe([(x, y + 0.004, z + 0.002) for x, y, z in line] + [(x, -y - 0.004, z + 0.002) for x, y, z in reversed(line)], 0.0115, "sand_dark", 5, 1, closed=True)
    # Planks, with a rail round them.
    loft(m, [[(x * 0.985, y * 0.9, z - 0.01), (x * 0.985, y * 0.9, z + 0.006), (x * 0.985, -y * 0.9, z + 0.006), (x * 0.985, -y * 0.9, z - 0.01)] for x, y, z in deck], "wood", 0)
    m.pipe([(x, y, z + 0.018) for x, y, z in deck] + [(x, -y, z + 0.018) for x, y, z in reversed(deck)], 0.0165, "sand_paint", 6, 1, closed=True)

    def flank(t, up):
        # A point on the side of the hull, and which way it faces.
        a, b = along(line, t), along(deck, t)
        ahead = along(line, t + 0.2).lerp(along(deck, t + 0.2), up) - along(line, t - 0.2).lerp(along(deck, t - 0.2), up)
        out = ahead.cross(b - a).normalized()
        return a.lerp(b, up), (out if out.y > 0 else -out)

    def dressed(s):
        def mirrored(v):
            return Vector((v.x, v.y * s, v.z))
        for t in (1.7, 2.35, 6.35, 7.0, 7.6):
            at, out = flank(t, 0.68)
            at, out = mirrored(at), mirrored(out)
            m.ring(0.024, 0.0075, at + out * 0.003, axis=out, mat="brass", seg=10, sides=3)
            m.cyl(0.022, 0.01, at, axis=out, mat="glow_amber" if t in (2.35, 7.0) else "glass_dark", seg=10, bevel=0)
        # The broadside: three guns out of each flank, over the tracks.
        for i, t in enumerate((3.05, 3.95, 4.85)):
            at, out = flank(t, 0.42)
            at = mirrored(at)
            m.lathe([(0, 0), (0.054, 0), (0.05, 0.03), (0.036, 0.052), (0, 0.058)], at - Vector((0, s * 0.01, 0)), axis=(0, s, 0), mat="sand_dark", seg=12)
            gun = m.part("gun_%d%s" % (i, "l" if s > 0 else "r"), at + Vector((0, s * 0.035, 0)))
            gun.sways("x", 4, 2.9, 0.17 * i + (0.5 if s > 0 else 0))
            barrel(gun, (0, 0, 0), (0, s * (0.47 - abs(at.y) - 0.035), 0.008), 0.0185)
        # An anchor. You never know.
        at, out = flank(7.35, 0.28)
        at, out = mirrored(at) + mirrored(out) * 0.012, mirrored(out)
        m.rod(at + Vector((0, 0, 0.055)), at - Vector((0, 0, 0.04)), 0.0085, "iron", seg=6)
        m.pipe([at + Vector((-0.045, -s * 0.02, -0.018)), at + Vector((-0.02, -s * 0.01, -0.045)), at - Vector((0, 0, 0.05)), at + Vector((0.02, -s * 0.012, -0.045)), at + Vector((0.045, -s * 0.026, -0.018))], 0.0095, "iron", 6, 2)
        m.cyl(0.018, 0.02, at + Vector((0, 0, 0.06)), axis=out, mat="dark", seg=10, bevel=0)
        # A lifeboat, under a sheet.
        boat = m.part("lifeboat_" + ("left" if s > 0 else "right"), (-0.235, s * 0.205, 0.655))
        boat.sways("x", 4, 2.6, 0.25 if s > 0 else 0)
        loft(boat, [[(x, y, 0.0), (x * 0.9, y * 0.55, -0.045), (x * 0.9, -y * 0.55, -0.045), (x, -y, 0.0)] for x, y in ((-0.105, 0.01), (-0.075, 0.032), (0, 0.044), (0.075, 0.032), (0.105, 0.01))], "white", 0.003)
        loft(boat, [[(x, y, -0.002), (x, 0, z), (x, -y, -0.002)] for x, y, z in ((-0.108, 0.012, 0.004), (-0.075, 0.036, 0.018), (0, 0.048, 0.026), (0.075, 0.036, 0.018), (0.108, 0.012, 0.004))], "tarpaulin", 0)
        for x in (-0.31, -0.16):
            m.pipe([(x, s * 0.16, 0.52), (x, s * 0.155, 0.68), (x, s * 0.175, 0.725), (x, s * 0.205, 0.72)], 0.009, "iron", 5, 1)
            m.rod((x, s * 0.205, 0.72), (x, s * 0.205, 0.655), 0.004, "rope", seg=4)
    both(dressed)

    def turret(name, at, turn, size=1.0, seconds=4.0):
        gun = m.part(name, at, (0, 0, turn))
        gun.sways("z", 11, seconds, size)
        k = size
        gun.cyl(0.088 * k, 0.03, (0, 0, -0.008), mat="iron", seg=16, bevel=0)
        gun.hull([(x * k, y * t * k, z * k) for t in (-1, 1) for x, y, z in ((-0.105, 0.06, 0.008), (-0.06, 0.095, 0.008), (0.05, 0.09, 0.008), (0.105, 0.055, 0.008), (-0.1, 0.055, 0.078), (-0.055, 0.082, 0.085), (0.03, 0.075, 0.085), (0.075, 0.045, 0.072))], mat="sand_paint", bevel=0.008)
        gun.box((0.06 * k, 0.05 * k, 0.018), (-0.035 * k, 0.02 * k, 0.09 * k), mat="sand_dark")
        studs(gun, [(x * k, y * k, 0.083 * k) for x, y in ((-0.075, -0.05), (0.02, -0.06), (0.02, 0.06))], 0.01)
        for y in (-0.036, 0.036):
            gun.cyl(0.026 * k, 0.05 * k, (0.088 * k, y * k, 0.044 * k), axis=(1, 0, 0.12), mat="sand_dark", seg=8, bevel=0)
            barrel(gun, (0.08 * k, y * k, 0.044 * k), (0.25 * k, y * k, 0.062 * k), 0.0175 * k, "steel_dark")
        # A long eye across the back of it, for judging how far away you are.
        gun.cyl(0.014 * k, 0.2 * k, (-0.06 * k, 0, 0.066 * k), axis="y", mat="steel_dark", seg=8, bevel=0)
        return gun
    m.cyl(0.1, 0.04, (0.4, 0, 0.545), mat="sand_dark", seg=18)
    fore = turret("turret_fore", (0.4, 0, 0.585), 0, 0.96, 4.3)
    m.joint("muzzle", (0.245, 0, 0.062), on=fore)
    m.cyl(0.095, 0.12, (0.205, 0, 0.575), mat="sand_dark", seg=18)
    turret("turret_high", (0.205, 0, 0.655), 0, 0.9, 5.1)
    m.cyl(0.1, 0.04, (-0.435, 0, 0.53), mat="sand_dark", seg=18)
    turret("turret_aft", (-0.435, 0, 0.565), 180, 0.86, 4.7)
    # The deckhouse, the tower and the bridge.
    m.box((0.4, 0.25, 0.11), (-0.115, 0, 0.565), mat="sand_paint")
    m.box((0.42, 0.28, 0.016), (-0.115, 0, 0.624), mat="sand_dark", bevel=0.004)
    both(lambda s: [m.ring(0.018, 0.006, (x, s * 0.126, 0.575), axis="y", mat="brass", seg=9, sides=3) for x in (-0.02, 0.045)])
    both(lambda s: [m.cyl(0.017, 0.006, (x, s * 0.126, 0.575), axis="y", mat="glass_dark", seg=8, bevel=0) for x in (-0.02, 0.045)])
    m.box((0.16, 0.18, 0.17), (0.02, 0, 0.71), mat="sand_paint", taper=(0.9, 0.9))
    m.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.07, 0.15, 0.79), (0.07, 0.15, 0.79), (0.115, 0.08, 0.79), (-0.07, 0.16, 0.87), (0.08, 0.16, 0.87), (0.135, 0.085, 0.87))], mat="sand_paint", bevel=0.007)
    # Its windows, and what's behind them.
    m.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.0, 0.157, 0.822), (0.078, 0.157, 0.822), (0.128, 0.084, 0.822), (0.0, 0.161, 0.856), (0.082, 0.161, 0.856), (0.135, 0.086, 0.856))], mat="glass_dark", bevel=0)
    for y in (-0.05, 0.05):
        m.hull([(0.12, y + d, z) for d in (-0.03, 0.03) for z in (0.824, 0.854)] + [(0.139, y - 0.028, 0.846 if y < 0 else 0.828), (0.139, y + 0.028, 0.828 if y < 0 else 0.846), (0.137, y - 0.028, 0.826), (0.137, y + 0.028, 0.826)], mat="glow_red", bevel=0)
    m.box((0.026, 0.012, 0.04), (0.13, 0, 0.838), mat="sand_paint", bevel=0.002)
    both(lambda s: m.beam((0.105, s * 0.122, 0.82), (0.11, s * 0.124, 0.858), (0.012, 0.012), "sand_paint", 0))
    m.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.085, 0.17, 0.87), (0.09, 0.17, 0.87), (0.155, 0.09, 0.87), (-0.085, 0.165, 0.888), (0.085, 0.165, 0.888), (0.145, 0.085, 0.888))], mat="sand_dark", bevel=0.004)
    both(lambda s: m.ring(0.036, 0.0125, (-0.025, s * 0.1, 0.715), axis="y", mat="white", seg=14, sides=5))
    for s in (-1, 1):
        for a in (45, 135, 225, 315):
            w = math.radians(a)
            m.box((0.018, 0.03, 0.03), (-0.025 + math.cos(w) * 0.036, s * 0.1, 0.715 + math.sin(w) * 0.036), (0, -a, 0), "red", 0)
    # The gunnery top, which looks round, and the mast.
    m.lathe([(0, 0), (0.075, 0), (0.06, 0.05), (0, 0.05)], (0.0, 0, 0.885), mat="sand_paint", seg=14)
    top = m.part("top", (0.0, 0, 0.935))
    top.sways("z", 24, 7.0)
    top.lathe([(0, 0), (0.07, 0), (0.074, 0.055), (0.05, 0.085), (0, 0.09)], mat="steel_dark", seg=16, bevel=0.004)
    top.cyl(0.019, 0.24, (0.01, 0, 0.032), axis="y", mat="iron", seg=10)
    both(lambda s: top.cyl(0.026, 0.024, (0.01, s * 0.115, 0.032), axis="y", mat="steel_dark", seg=10, bevel=0.003))
    lamp(top, (0.078, 0, 0.036), 0.024)
    m.rod((-0.075, 0, 0.88), (-0.085, 0, 1.17), 0.0115, "iron", r2=0.007, seg=7)
    m.rod((-0.082, -0.11, 1.05), (-0.082, 0.11, 1.05), 0.0065, "iron", seg=5)
    both(lambda s: m.rod((-0.082, s * 0.1, 1.05), (-0.085, 0, 1.15), 0.0035, "rope", seg=4))
    dish = m.part("dish", (-0.084, 0, 1.11))
    dish.spins("z", 0.22)
    dish.box((0.012, 0.13, 0.045), (0.02, 0, 0), mat="steel", bevel=0.003)
    dish.box((0.03, 0.02, 0.02), (0.006, 0, 0), mat="iron", bevel=0)
    # A funnel for show, and one that works.
    m.lathe([(0, 0), (0.075, 0), (0.066, 0.02), (0.062, 0.24), (0.07, 0.245), (0.07, 0.262), (0.05, 0.262), (0.05, 0.235)], (-0.175, 0, 0.63), (0, -9, 0), mat="sand_paint", seg=18)
    m.lathe([(0.052, 0.25), (0.05, 0.15), (0, 0.15)], (-0.175, 0, 0.63), (0, -9, 0), mat="dark", seg=18)
    m.lathe([(0.064, 0.165), (0.0675, 0.167), (0.0665, 0.215), (0.063, 0.217)], (-0.175, 0, 0.63), (0, -9, 0), mat="rust", seg=18)
    both(lambda s: m.pipe([(-0.255, s * 0.045, 0.62), (-0.26, s * 0.045, 0.74), (-0.285, s * 0.045, 0.9)], 0.0145, "iron", 7, 2))
    both(lambda s: m.tube(0.0185, 0.04, 0.005, (-0.287, s * 0.045, 0.905), axis=(-0.15, 0, 1), mat="steel_dark", seg=8, bevel=0))
    both(lambda s: m.pipe([(-0.055, s * 0.095, 0.625), (-0.055, s * 0.095, 0.665), (-0.035, s * 0.095, 0.69)], 0.018, "sand_dark", 8, 2))
    both(lambda s: m.cyl(0.027, 0.02, (-0.03, s * 0.095, 0.695), axis=(1, 0, 0.7), mat="works_red", seg=10, bevel=0))
    # The ensign, the rudder, and a propeller that has yet to be any use.
    m.rod((-0.59, 0, 0.525), (-0.63, 0, 0.77), 0.0075, "iron", seg=6)
    flag = m.part("ensign", (-0.624, 0, 0.735))
    flag.sways("z", 14, 1.4)
    flag.slab([(0, 0.02), (-0.04, 0.032), (-0.045, -0.045), (0.012, -0.055)], 0.007, plane="xz", mat="red", bevel=0)
    m.box((0.06, 0.02, 0.17), (-0.585, 0, 0.235), (0, 8, 0), mat="sand_dark")
    screw = m.part("screw", (-0.545, 0, 0.235))
    screw.spins("x", 0.35)
    screw.lathe([(0, -0.04), (0.022, -0.03), (0.022, 0.02), (0, 0.04)], axis="x", mat="brass", seg=10)
    for a in (90, 210, 330):
        screw.ball(0.045, (0, math.cos(math.radians(a)) * 0.058, math.sin(math.radians(a)) * 0.058), (a - 90, 0, 28), "brass", (0.16, 0.62, 1), 8)


# ---- Low Tide ----

def weed(p, at, long, seed=0, wide=0.02, out=(0.0, 0.0), turn=0.0):
    """One strand of seaweed, hanging."""
    at = Vector(at)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    lines = []
    for i, w in enumerate((0.6, 1.0, 0.85, 0.2)):
        f = i / 3
        wave = math.sin(f * 7 + seed * 1.9) * 0.011
        mid = at + Vector((out[0] * f - s * wave, out[1] * f + c * wave, -long * f))
        w *= wide / 2
        lines.append([mid + Vector((-s * w, c * w, 0)), mid + Vector((c, s, 0)) * 0.0055, mid - Vector((-s * w, c * w, 0)), mid - Vector((c, s, 0)) * 0.0055])
    loft(p, lines, "seaweed")


def barnacles(p, spots, r=0.016):
    """Little volcanoes. Each spot is where it is and which way it points."""
    for i, (at, way) in enumerate(spots):
        k = r * (1, 0.72, 0.86, 0.6)[i % 4]
        p.lathe([(k, -k * 0.3), (k * 0.62, k * 0.8), (k * 0.36, k * 0.8), (0, k * 0.2)], at, axis=way, mat="bone", seg=6)


def on_ball(angle, up):
    """The way from the middle of a ball to a point on it."""
    a, b = math.radians(angle), math.radians(up)
    return Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))


def hem(a, b, count, power=2.8, narrow=0.14):
    """The outline of a deck with round corners, a bit narrower at the front: points an even way apart, and which way is out."""
    fine = []
    for i in range(480):
        c, s = math.cos(math.tau * i / 480), math.sin(math.tau * i / 480)
        x = math.copysign(abs(c) ** (2 / power), c)
        fine.append(Vector((x * a, math.copysign(abs(s) ** (2 / power), s) * b * (1 - narrow * max(x, 0) ** 2), 0)))
    far = [0.0]
    for p, q in zip(fine, fine[1:] + fine[:1]):
        far.append(far[-1] + (q - p).length)
    spots, k = [], 0
    for i in range(count):
        want = far[-1] * i / count
        while far[k + 1] < want:
            k += 1
        spots.append(fine[k].lerp(fine[(k + 1) % 480], (want - far[k]) / max(far[k + 1] - far[k], 1e-9)))
    out = []
    for i, p in enumerate(spots):
        way = spots[(i + 1) % count] - spots[i - 1]
        out.append((p, Vector((way.y, -way.x, 0)).normalized()))
    return out


@model("foe_gunboat")
def gunboat(m):
    # A harbour launch on a fat rubber skirt. It hasn't noticed that the tide's out.
    lobes = 22
    edge = hem(0.385, 0.25, lobes * 4)
    skirt = []
    for i, (p, n) in enumerate(edge):
        k = math.sin(math.pi * (i % 4) / 4) ** 0.6 if i % 4 else 0.0
        skirt.append([p + n * o + Vector((0, 0, z)) for o, z in ((-0.05, 0.2), (0.024, 0.2), (0.036 + 0.024 * k, 0.165), (0.044 + 0.032 * k, 0.1), (0.034 + 0.026 * k, 0.04), (0.008, 0.006), (-0.06, 0.006))])
    band(m, skirt, "rubber")
    barnacles(m, [(edge[i][0] + edge[i][1] * 0.068 + Vector((0, 0, z)), edge[i][1]) for i, z in ((6, 0.09), (7, 0.115), (34, 0.07), (62, 0.1), (63, 0.075), (61, 0.12), (78, 0.08), (22, 0.09), (21, 0.065))], 0.0155)
    boat = m.part("boat")
    boat.bobs(0.01)
    boat.sways("x", 1.3, 3.1)
    line = edge[::2]

    def lift(x):
        return 0.05 * max(x / 0.385, 0) ** 2 + 0.012 * max(-x / 0.385, 0) ** 2
    # The side of the hull, with a strip along it, and the deck.
    band(boat, [[p + n * o + Vector((0, 0, z)) for o, z in ((-0.03, 0.185), (0.026, 0.185), (0.036, 0.215), (0.016, 0.292 + lift(p.x)), (-0.004, 0.292 + lift(p.x)), (0.008, 0.225))] for p, n in line], "patina")
    boat.pipe([p + n * 0.034 + Vector((0, 0, 0.212)) for p, n in line], 0.0105, "patina_dark", 5, 1, closed=True)
    boat.pipe([p + n * 0.006 + Vector((0, 0, 0.294 + lift(p.x))) for p, n in line], 0.0125, "patina_dark", 5, 1, closed=True)
    boat.slab([(p.x, p.y) for p, n in line], 0.024, (0, 0, 0.222), mat="rust", bevel=0)
    for x in (-0.22, 0.09, 0.17):
        boat.box((0.007, 0.44, 0.006), (x, 0, 0.2345), mat="rust_dark", bevel=0)
    for i in (4, 13, 31, 40):      # Old tyres over the side, to stop it bumping into things it's about to shoot.
        p, n = line[i]
        boat.ring(0.034, 0.0145, p + n * 0.034 + Vector((0, 0, 0.247)), axis=n, mat="rubber", seg=12, sides=6)
        boat.rod(p + n * 0.026 + Vector((0, 0, 0.275)), p + n * 0.008 + Vector((0, 0, 0.3 + lift(p.x))), 0.006, "rope", seg=5)
    for i in (2, 42):
        p, n = line[i]
        boat.cyl(0.021, 0.02, p + n * 0.026 + Vector((0, 0, 0.27)), axis=n, mat="iron", seg=10, bevel=0)
        boat.cyl(0.015, 0.02, p + n * 0.032 + Vector((0, 0, 0.27)), axis=n, mat="glow_red", seg=8, bevel=0)
    # The wheelhouse.
    boat.box((0.25, 0.24, 0.13), (-0.075, 0, 0.29), mat="patina")
    boat.box((0.262, 0.25, 0.016), (-0.075, 0, 0.35), mat="patina_dark", bevel=0.004)
    house = [(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.195, 0.115, 0.35), (0.045, 0.115, 0.35), (0.07, 0.11, 0.485), (-0.195, 0.11, 0.485))]
    boat.hull(house, mat="patina", bevel=0.008)
    for s in (-1, 1):
        boat.hull([(0.044, s * 0.012, 0.385), (0.044, s * 0.095, 0.385), (0.061, s * 0.012, 0.465), (0.061, s * 0.092, 0.465), (0.056, s * 0.012, 0.385), (0.056, s * 0.095, 0.385), (0.0735, s * 0.012, 0.465), (0.0735, s * 0.092, 0.465)], mat="glass_dark", bevel=0)
        boat.slab([(-0.075, 0.39), (0.035, 0.39), (0.045, 0.462), (-0.075, 0.462)], 0.012, (0, s * 0.113, 0), plane="xz", mat="glass_dark", bevel=0)
        boat.box((0.014, 0.014, 0.09), (-0.02, s * 0.114, 0.425), mat="patina", bevel=0)
        # A lifebelt, for whoever's idea this was.
        boat.ring(0.037, 0.0125, (-0.135, s * 0.122, 0.42), axis="y", mat="white", seg=14, sides=6)
        for a in (0, 90, 180, 270):
            w = math.radians(a)
            boat.box((0.018, 0.029, 0.029), (-0.135 + math.cos(w) * 0.037, s * 0.122, 0.42 + math.sin(w) * 0.037), (0, -a, 0), "red", 0)
    boat.box((0.012, 0.09, 0.17), (-0.2, 0.045, 0.375), mat="rust", bevel=0.004)
    boat.cyl(0.022, 0.012, (-0.208, 0.045, 0.415), axis="-x", mat="glass_dark", seg=10, bevel=0)
    bead(boat, 0.009, (-0.21, 0.015, 0.365), "brass", seg=6, rows=4)
    boat.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.21, 0.13, 0.485), (0.095, 0.13, 0.485), (-0.2, 0.12, 0.505), (0.085, 0.12, 0.505), (-0.14, 0.07, 0.516), (0.03, 0.07, 0.516))], mat="patina_dark", bevel=0.005)
    # The lamp it sees by, a horn, and two aerials.
    lamp = boat.part("lamp", (0.03, 0, 0.513))
    lamp.sways("z", 22, 4.4)
    lamp.cyl(0.026, 0.022, (0, 0, 0.008), mat="iron", seg=10)
    lamp.lathe([(0, -0.045), (0.028, -0.04), (0.047, 0.0), (0.05, 0.03), (0.04, 0.03)], (0, 0, 0.062), axis="x", mat="patina_dark", seg=16)
    lamp.dome(0.041, (0.024, 0, 0.062), axis="x", mat="glow_red", squash=(1, 1, 0.45), seg=14)
    boat.lathe([(0, 0), (0.01, 0), (0.012, 0.05), (0.03, 0.085), (0.022, 0.085), (0, 0.06)], (-0.03, 0.075, 0.532), axis="x", mat="brass", seg=10)
    boat.box((0.02, 0.016, 0.025), (-0.01, 0.075, 0.518), mat="iron", bevel=0)
    for y, long, name in ((-0.085, 0.3, "long"), (-0.045, 0.2, "short")):
        whip = boat.part("aerial_" + name, (-0.165, y, 0.51))
        whip.sways("y", 5, 1.1 if long > 0.25 else 0.8)
        whip.cyl(0.01, 0.024, (0, 0, 0.008), mat="iron", seg=6, bevel=0)
        whip.rod((0, 0, 0), (-0.02, 0, long), 0.005, "iron", r2=0.003, seg=5)
    # The deck gun, two barrels behind a shield.
    boat.lathe([(0, 0), (0.07, 0), (0.07, 0.014), (0.042, 0.026), (0.032, 0.075), (0, 0.075)], (0.215, 0, 0.234), mat="iron", seg=16)
    gun = boat.part("gun", (0.215, 0, 0.345))
    gun.sways("z", 10, 3.7)
    gun.box((0.13, 0.085, 0.06), (-0.02, 0, 0), mat="steel_dark")
    gun.box((0.08, 0.06, 0.02), (-0.03, 0, 0.036), mat="gunmetal")
    for s in (-1, 1):
        gun.hull([(x, s * y, z) for x, y, z in ((0.05, 0.0, -0.045), (0.05, 0.0, 0.085), (0.064, 0.0, -0.045), (0.064, 0.0, 0.085), (0.01, 0.105, -0.035), (0.01, 0.1, 0.07), (0.024, 0.105, -0.035), (0.024, 0.1, 0.07))], mat="patina", bevel=0.005)
        studs(gun, [(0.046, s * 0.062, z) for z in (-0.02, 0.055)], 0.0105, (1, s * 0.35, 0))
        gun.cyl(0.022, 0.06, (0.075, s * 0.031, 0.008), axis="x", mat="gunmetal", seg=10, bevel=0.003)
        barrel(gun, (0.06, s * 0.031, 0.008), (0.265, s * 0.031, 0.008), 0.0155, "steel_dark", "gunmetal")
        gun.rod((-0.08, s * 0.025, 0.0), (-0.12, s * 0.032, -0.012), 0.008, "leather", seg=6)
    gun.cyl(0.03, 0.05, (-0.02, 0.062, 0.0), axis="y", mat="brass", seg=12)
    m.joint("muzzle", (0.27, 0, 0.008), on=gun)
    # Behind, the fan that holds it all up, and a ventilator.
    boat.lathe([(0.108, 0.0), (0.108, 0.05), (0.094, 0.062), (0.08, 0.05), (0.08, 0.004)], (-0.295, 0, 0.232), mat="patina", seg=18)
    boat.cyl(0.082, 0.006, (-0.295, 0, 0.238), mat="dark", seg=16, bevel=0)
    fan = boat.part("fan", (-0.295, 0, 0.262))
    fan.spins("z", 2.2)
    fan.cyl(0.02, 0.026, mat="iron", seg=8, bevel=0)
    for a in range(0, 360, 72):
        fan.box((0.062, 0.034, 0.005), (math.cos(math.radians(a)) * 0.045, math.sin(math.radians(a)) * 0.045, 0), (24, 0, a), "steel", 0)
    for a in (0, 60, 120):
        w = math.radians(a)
        boat.rod((-0.295 + math.cos(w) * 0.094, math.sin(w) * 0.094, 0.287), (-0.295 - math.cos(w) * 0.094, -math.sin(w) * 0.094, 0.287), 0.0055, "iron", seg=5)
    boat.pipe([(-0.235, -0.15, 0.23), (-0.235, -0.15, 0.36), (-0.225, -0.15, 0.4), (-0.19, -0.15, 0.415)], 0.026, "patina", 9, 2)
    boat.lathe([(0.026, -0.02), (0.048, 0.02), (0.04, 0.02), (0.0, -0.01)], (-0.185, -0.15, 0.416), axis="x", mat="patina_dark", seg=12)
    boat.cyl(0.04, 0.004, (-0.172, -0.15, 0.416), axis="x", mat="works_red", seg=12, bevel=0)
    for i, big in enumerate((0.042, 0.038, 0.043)):
        boat.ring(big, 0.0105, (-0.25, 0.155, 0.242 + i * 0.017), mat="rope", seg=13, sides=5)


@model("foe_anchor_crab")
def anchor_crab(m):
    # A crab the size of a shed, and the anchor of whatever it had for dinner.
    body = m.part("body", (0, 0, 0.44))
    body.bobs(0.016)

    def shell(profile, mat, seg=24):
        body._shaped(profile, seg, (-0.03, 0, 0), (0, 0, 0), mat, (0.92, 1.18, 1))
    shell([(0, -0.115), (0.09, -0.112), (0.155, -0.08), (0.19, -0.03), (0.195, 0.0), (0, 0.0)], "patina_dark", 20)
    shell([(0, -0.012), (0.21, -0.012), (0.222, 0.012), (0.208, 0.055), (0.17, 0.105), (0.11, 0.138), (0.05, 0.15), (0, 0.152)], "patina", 22)
    shell([(0.2, -0.02), (0.228, -0.018), (0.234, 0.0), (0.228, 0.018), (0.2, 0.02)], "rust", 22)

    def top(x, y):
        # How high the shell is there, and which way is up from it.
        px, py = (x + 0.03) / 0.92, y / 1.18
        r = min(math.hypot(px, py), 0.215)
        z = along([(0, 0, 0.152), (0.05, 0, 0.15), (0.11, 0, 0.138), (0.17, 0, 0.105), (0.208, 0, 0.055), (0.222, 0, 0.012)], sum(max(0, min(1, (r - a) / (b - a))) for a, b in ((0, 0.05), (0.05, 0.11), (0.11, 0.17), (0.17, 0.208), (0.208, 0.222)))).z
        return Vector((x, y, z)), Vector((px * r * 14, py * r * 14, 0.55)).normalized()
    # Two seams across the shell, and lumps along the edge of it.
    for x in (-0.12, 0.05):
        body.pipe([top(x + abs(y) * 0.12, y)[0] for y in (-0.2, -0.15, -0.09, -0.03, 0.03, 0.09, 0.15, 0.2)], 0.0085, "patina_dark", 5, 1)
        for y in (-0.17, -0.07, 0.07, 0.17):
            at, way = top(x + 0.028 + abs(y) * 0.12, y)
            studs(body, [at], 0.0125, way)
    for a in (28, 152, 180, 208, 332):
        w = math.radians(a)
        at = Vector((-0.03 + math.cos(w) * 0.206, math.sin(w) * 0.262, 0.012))
        body.rod(at, at + Vector((math.cos(w) * 0.055, math.sin(w) * 0.055, 0.02)), 0.03, "patina", r2=0.006, seg=7)
    barnacles(body, [top(x, y) for x, y in ((0.09, -0.12), (0.115, -0.09), (0.075, -0.09), (0.1, -0.15), (-0.17, 0.07), (-0.185, 0.035), (-0.15, 0.1), (0.125, 0.03))], 0.022)
    # Eyes on stalks, and a mouth like a letter box.
    for s in (-1, 1):
        stalk = body.part("stalk_" + ("left" if s > 0 else "right"), (0.125, s * 0.062, 0.075))
        stalk.sways("x", 9, 2.1, 0.0 if s > 0 else 0.3)
        stalk.pipe([(-0.02, 0, -0.03), (0.02, s * 0.006, 0.03), (0.035, s * 0.012, 0.085)], 0.019, "rust", 7, 2)
        # The lids are half shut. It isn't tired, it's bored.
        bead(stalk, 0.045, (0.037, s * 0.013, 0.112), "glow_red", seg=11, rows=7)
        stalk.dome(0.052, (0.034, s * 0.013, 0.114), (s * 12, -24, 0), "patina", seg=12)
        stalk.cyl(0.045, 0.026, (0.03, s * 0.012, 0.075), axis=(0.3, 0, 1), mat="iron", r2=0.05, seg=10, bevel=0)
        bead(stalk, 0.017, (0.079, s * 0.006, 0.112), "black", (0.5, 0.7, 1.3), seg=7, rows=5)
        jaw = body.part("jaw_" + ("left" if s > 0 else "right"), (0.135, s * 0.055, -0.045))
        jaw.sways("z", 9 * s, 0.9)
        jaw.hull([(x, s * y, z) for x, y, z in ((0, 0.0, 0.03), (0, 0.0, -0.045), (0.04, 0.005, 0.026), (0.034, 0.0, -0.04), (0.052, -0.05, 0.022), (0.044, -0.046, -0.036), (0.02, -0.052, 0.022), (0.016, -0.048, -0.036))], mat="rust", bevel=0.005)
        for z in (-0.02, 0.006):
            jaw.rod((0.045, -s * 0.026, z), (0.066, -s * 0.034, z - 0.006), 0.0085, "bone", r2=0.002, seg=5)
    body.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.1, 0.13, 0.0), (0.165, 0.08, 0.0), (0.18, 0.03, 0.0), (0.1, 0.13, 0.03), (0.17, 0.082, 0.028), (0.186, 0.03, 0.028))], mat="patina_dark", bevel=0.004)
    # The winch on its back.
    winch = Vector((-0.085, 0, 0.205))
    for y in (-0.105, 0.105):
        body.slab([(-0.06, 0.1), (0.06, 0.1), (0.028, 0.225), (-0.028, 0.225)], 0.022, (winch.x, y * 1.18, 0), plane="xz", mat="rust", bevel=0.004)
        cog(body, 0.082, 0.018, 10, (winch.x, y, winch.z))
        body.cyl(0.02, 0.03, (winch.x, y * 1.28, winch.z), axis="y", mat="steel", seg=6, bevel=0)
    turns = [(q, -0.0975 + 0.039 * i + d) for i in range(5) for q, d in ((0.05, 0.0), (0.069, 0.0195))]
    body.lathe([(0, -0.0975), *turns, (0.05, 0.0975), (0, 0.0975)], winch, axis="y", mat="rust_dark", seg=12)
    body.box((0.06, 0.05, 0.06), (winch.x - 0.06, -0.06, 0.14), mat="iron", bevel=0)

    # The arm with the anchor. The chain goes from the winch, over the claw and down.
    shoulder = Vector((0.085, 0.2, 0.0))
    arm = body.part("arm_left", shoulder)
    arm.sways("x", 3, 3.3)
    elbow, wrist, hold = Vector((0.085, 0.085, 0.14)), Vector((0.175, 0.055, 0.265)), Vector((0.285, 0.02, 0.3))
    bead(arm, 0.066, (0, 0, 0), "patina", seg=12, rows=6)
    arm.ring(0.056, 0.012, (0, 0, 0), axis=elbow, mat="rust", seg=13, sides=4)
    bone(arm, (0, 0, 0), elbow, 0.045, "patina", 10, 0.75)
    bead(arm, 0.045, elbow, "rust", seg=9, rows=6)
    bone(arm, elbow, wrist, 0.05, "patina", 10, 0.75)
    bead(arm, 0.04, wrist, "rust", seg=9, rows=6)
    sweep(arm, [(*wrist, 0.036, 0.034), (*(wrist.lerp(hold, 0.35) + Vector((0, 0, 0.012))), 0.05, 0.05), (*(wrist.lerp(hold, 0.68) + Vector((0, 0, 0.012))), 0.045, 0.042)], "patina", 10, 1, ends=(0.6, 0.6))
    for s in (-1, 1):      # The two fingers it holds it with.
        arm.pipe([wrist.lerp(hold, 0.62) + Vector((0, s * 0.026, 0.014)), wrist.lerp(hold, 0.9) + Vector((0.01, s * 0.045, 0.026)), hold + Vector((0.034, s * 0.012, 0.0))], 0.0215, "rust", 7, 2, r2=0.008)
    arm.cyl(0.03, 0.05, hold, axis="y", mat="iron", seg=12)
    arm.cyl(0.012, 0.09, hold, axis="y", mat="steel", seg=6, bevel=0)
    fair = Vector((-0.0, 0.1, 0.235))      # Where the chain leaves the body.
    links(body, [winch + Vector((0.02, 0.055, 0.052)), fair + Vector((0.05, 0.02, 0.015))], 0.07)
    links(arm, [fair + Vector((0.05, 0.02, 0.015)) - shoulder, elbow.lerp(wrist, 0.6) + Vector((-0.045, -0.01, 0.055)), hold + Vector((-0.02, 0, 0.036))], 0.07)
    drop = arm.part("anchor", hold)
    drop.sways("x", 9, 2.4)
    links(drop, [(0.03, 0, 0.02), (0.034, 0, -0.27)], 0.07, wire=0.011)
    x, z = 0.034, -0.3
    drop.ring(0.026, 0.0085, (x, 0, z + 0.012), axis="x", mat="iron", seg=12, sides=5)
    drop.beam((x, 0, z), (x, 0, z - 0.235), (0.03, 0.026), "rust_dark", taper=(1.15, 1.15))
    drop.rod((x - 0.075, 0, z - 0.03), (x + 0.075, 0, z - 0.03), 0.0115, "iron", seg=7)
    both(lambda s: bead(drop, 0.0165, (x + s * 0.075, 0, z - 0.03), "iron", seg=7, rows=4))
    for s in (-1, 1):
        drop.pipe([(x, 0, z - 0.232), (x, s * 0.055, z - 0.222), (x, s * 0.1, z - 0.18), (x, s * 0.118, z - 0.125)], 0.0185, "rust_dark", 7, 2, r2=0.011)
        drop.hull([(x + a, s * y, z + b) for a, y, b in ((-0.027, 0.095, -0.155), (0.027, 0.095, -0.155), (0.0, 0.132, -0.085), (-0.022, 0.112, -0.165), (0.022, 0.112, -0.165), (0, 0.075, -0.13), (0.0, 0.125, -0.135))], mat="iron", bevel=0)
    for i, (y, long) in enumerate(((-0.1, 0.1), (-0.075, 0.13), (0.06, 0.09))):
        weed(drop, (x + 0.02, y, z - 0.19 - (0.03 if abs(y) < 0.07 else 0)), long * 0.55, i, 0.018)
    m.joint("muzzle", (0.06, 0, -0.42), on=drop)

    # The other arm is all claw.
    big = body.part("arm_right", (0.085, -0.2, 0.0))
    big.sways("z", 6, 2.7)
    bead(big, 0.066, (0, 0, 0), "patina", seg=12, rows=6)
    elbow, wrist = Vector((0.065, -0.12, -0.02)), Vector((0.145, -0.115, -0.08))
    bone(big, (0, 0, 0), elbow, 0.047, "patina", 10, 0.75)
    bead(big, 0.047, elbow, "rust", seg=9, rows=6)
    bone(big, elbow, wrist, 0.045, "patina", 9, 0.75)
    hand = big.part("hand", wrist, (0, 12, 10))
    hand.sways("y", 5, 1.9)
    bead(hand, 0.042, (0, 0, 0), "rust", seg=9, rows=6)
    sweep(hand, [(0.0, 0, 0, 0.036, 0.036), (0.05, -0.006, 0, 0.066, 0.078), (0.11, -0.006, 0.0, 0.066, 0.082), (0.155, 0, -0.008, 0.045, 0.058)], "patina", 11, 2, ends=(0.6, 0.4))
    sweep(hand, [(0.13, 0, -0.038, 0.038, 0.034), (0.19, 0.004, -0.05, 0.03, 0.026), (0.235, 0.008, -0.03, 0.018, 0.016), (0.252, 0.01, -0.012, 0.007, 0.007)], "rust", 7, 2)
    snap = hand.part("snap", (0.115, 0, 0.034))
    snap.sways("y", -14, 1.3)
    snap.cyl(0.03, 0.115, axis="y", mat="iron", seg=12)
    sweep(snap, [(0.0, 0, 0.004, 0.036, 0.034), (0.07, 0.004, 0.03, 0.029, 0.026), (0.12, 0.008, 0.012, 0.018, 0.016), (0.14, 0.01, -0.008, 0.007, 0.007)], "rust", 7, 2)
    for i in range(3):
        hand.rod((0.17 + i * 0.026, 0.004, -0.034 + i * 0.006), (0.172 + i * 0.026, 0.004, 0.0 + i * 0.004), 0.0125, "bone", r2=0.002, seg=5)
    barnacles(hand, [((0.05, -0.05, 0.05), (0, -0.7, 0.7)), ((0.085, -0.052, 0.05), (0, -0.7, 0.7)), ((0.068, -0.068, 0.022), (0, -1, 0.3))], 0.019)
    for i, (hx, y, long) in enumerate(((0.03, -0.058, 0.13), (0.06, -0.068, 0.17), (0.09, -0.068, 0.12), (0.12, -0.055, 0.15), (0.08, 0.055, 0.14))):
        weed(hand, (hx, y, -0.028), long, i, 0.022, turn=90)

    # Seaweed off the edge of the shell, all round.
    for k, (a0, a1) in enumerate(((36, 78), (105, 160), (200, 255), (285, 322))):
        w = math.radians((a0 + a1) / 2)
        hang = body.part("weed_%d" % k, (-0.03 + math.cos(w) * 0.2, math.sin(w) * 0.255, 0.0))
        hang.sways("x", 5, 1.9, k * 0.27)
        for i in range(4):
            a = math.radians(a0 + (a1 - a0) * i / 3)
            at = Vector((-0.03 + math.cos(a) * 0.216, math.sin(a) * 0.276, 0.012))
            weed(hang, at - Vector((-0.03 + math.cos(w) * 0.2, math.sin(w) * 0.255, 0)), (0.12, 0.17, 0.1, 0.19, 0.13)[(i + k) % 5], i + k, 0.024, (math.cos(a) * 0.012, math.sin(a) * 0.012), math.degrees(a))
    for s in (-1, 1):
        for i, (x, angle) in enumerate(((0.045, 66), (-0.04, 98), (-0.125, 132))):
            name = "%d%s" % (i, "l" if s > 0 else "r")
            hip = body.part("hip_" + name, (x, s * 0.17, -0.065), (0, 0, s * angle))
            bead(hip, 0.038, (0, 0, 0), "iron", seg=8, rows=4)
            up = Vector((0.13, 0, 0.055))
            bone(hip, (0, 0, 0), up, 0.037, "rust", 7, 0.75)
            knee = hip.part("knee_" + name, up)
            knee.cyl(0.036, 0.07, axis="y", mat="iron", seg=9, bevel=0)
            shin = Spine([(-0.026, 0.03, 0.014, 0.012), (0.016, 0.03, 0.034, 0.03), (0.064, -0.02, 0.038, 0.033), (0.092, -0.12, 0.031, 0.027), (0.1, -0.24, 0.021, 0.018), (0.086, -0.36, 0.009, 0.008)])
            shin.fill(knee, "rust", 6, 2)
            shin.plate(knee, 1.1, 2.9, 25, 155, "patina", 0.008, 0.016, 3, 3)
            knee.rod((0.09, 0, -0.335), (0.074, 0, -0.428), 0.0125, "steel_dark", r2=0.003, seg=6)
            scuttle(hip, knee, s * angle, 0.5 * ((i + (s > 0)) % 2), 13, 12, -6)


@model("foe_depth_charge")
def depth_charge(m):
    # It was laid a hundred years ago, and it's tired of waiting for a ship.
    r = 0.255
    hung = drift(m, "hung", (0, 0, 0.43), 0.032, 2.8)
    hung.sways("x", 5, 4.1)
    mine = hung.part("mine")
    mine.sways("y", 4, 3.3)
    mine.dome(r, mat="patina", seg=26)
    mine.dome(r, axis="-z", mat="patina_dark", seg=26)
    mine.lathe([(r * 0.92, -0.022), (r + 0.012, -0.02), (r + 0.016, 0.0), (r + 0.012, 0.02), (r * 0.92, 0.022)], mat="patina_dark", seg=28)
    studs(mine, [p for p, _ in ring_of(18, r + 0.012, 10, 0.006)], 0.0125, "z", "iron")
    for a in (62, 118, 242, 298):      # The seams in it.
        mine.pipe([on_ball(a, up) * (r + 0.001) for up in range(-75, 80, 15)], 0.0055, "patina_dark", 5, 1)

    def horn(angle, up, long=0.078):
        way = on_ball(angle, up)
        mine.cyl(0.043, 0.02, way * (r + 0.004), axis=way, mat="patina_dark", seg=8, bevel=0)
        mine.rod(way * r, way * (r + long * 0.62), 0.027, "patina", r2=0.018, seg=8)
        mine.rod(way * (r + long * 0.55), way * (r + long), 0.0155, "iron", r2=0.007, seg=7)
    for a in (36, 108, 180, 252, 324):
        horn(a, 44)
    for a in (30, 90, 150, 210, 270, 330):
        horn(a, -4)
    for a in (0, 72, 144, 216, 288):
        horn(a, -44)
    horn(0, -90, 0.07)
    # The keyhole, with something awake behind it.
    look = on_ball(0, 14)
    mine.cyl(0.074, 0.022, look * (r + 0.001), axis=look, mat="brass", seg=20, bevel=0.004)
    side, up = Vector((0, 1, 0)), Vector((-look.z, 0, look.x))
    studs(mine, [look * (r + 0.011) + side * math.cos(a) * 0.06 + up * math.sin(a) * 0.06 for a in (math.pi / 4 + i * math.pi / 2 for i in range(4))], 0.008, look)

    def hole(k, high, mat):
        at = look * (r + 0.01)
        mine.cyl(0.022 * k, high, at + up * 0.017, axis=look, mat=mat, seg=14, bevel=0)
        mine.hull([at + side * y * k + up * (0.017 + z * k) + look * d for d in (-high / 2, high / 2 - 0.0004) for y, z in ((-0.009, -0.01), (0.009, -0.01), (-0.019, -0.055), (0.019, -0.055))], mat=mat, bevel=0)
    hole(1.0, 0.01, "black")
    hole(0.62, 0.016, "glow_red")
    # A patch, and the rust that got out from under it.
    for a0, a1, e0, e1, mat in ((196, 232, 8, 34, "rust"), (118, 142, -30, -10, "rust"), (52, 74, 14, 34, "iron")):
        across = 4
        grid = [[on_ball(a0 + (a1 - a0) * j / across, e) * (r + 0.009) for j in range(across + 1)] for e in (e0, (e0 + e1) / 2, e1)]
        points = [v for line in grid for v in line] + [v * 0.94 for line in grid for v in line]
        n = 3 * (across + 1)
        w = across + 1
        faces = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(2) for j in range(across)]
        faces += [tuple(n + v for v in f) for f in faces]
        rim = [j for j in range(w)] + [w * 2 - 1, w * 3 - 1] + [w * 3 - 1 - j for j in range(1, w)] + [w]
        faces += [(a, b, n + b, n + a) for a, b in zip(rim, rim[1:] + rim[:1])]
        _closed(mine, points, faces, mat, 0.003)
        studs(mine, [grid[i][j] * 0.998 for i in (0, 2) for j in (0, across)], 0.0125, on_ball((a0 + a1) / 2, (e0 + e1) / 2), "steel")
    for a, e in ((20, -20), (302, 22), (228, -24), (128, 30)):
        barnacles(mine, [(on_ball(a + da, e + de) * r, on_ball(a + da, e + de)) for da, de in ((0, 0), (9, 3), (3, 9), (-6, 7), (11, -5), (-3, -8))], 0.022)
    # The lamp on top, in a cage.
    mine.lathe([(0, 0.22), (0.13, 0.215), (0.13, 0.236), (0.075, 0.262), (0.07, 0.285), (0, 0.285)], mat="patina_dark", seg=18, bevel=0.003)
    studs(mine, [p for p, _ in ring_of(8, 0.106, 22, 0.246)], 0.0125, "z", "steel")
    mine.cyl(0.05, 0.02, (0, 0, 0.292), mat="iron", seg=14)
    mine.lathe([(0, 0.0), (0.04, 0.0), (0.042, 0.045), (0.032, 0.075), (0.014, 0.088), (0, 0.09)], (0, 0, 0.3), mat="glow_red", seg=14)
    for a in (45, 135):
        w = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        mine.pipe([w * x + Vector((0, 0, z)) for x, z in ((0.05, 0.3), (0.052, 0.35), (0.036, 0.392), (0, 0.405), (-0.036, 0.392), (-0.052, 0.35), (-0.05, 0.3))], 0.005, "iron", 5, 2)
    # What's left of its chain, and some weed that likes it here.
    back = on_ball(180, -14)
    mine.cyl(0.045, 0.02, back * (r + 0.004), axis=back, mat="iron", seg=10, bevel=0)
    chain = mine.part("chain", back * (r + 0.02))
    chain.sways("y", 10, 1.9)
    chain.ring(0.022, 0.0075, (-0.012, 0, 0), axis="y", mat="iron", seg=12, sides=5)
    chain.chain([(-0.022, 0, -0.008), (-0.042, 0, -0.17)], 0.06, "iron", 0.0095)
    for k, (a, e) in enumerate(((62, -14), (300, -14), (238, -14), (120, -14))):
        hang = mine.part("weed_%d" % k, on_ball(a, e) * (r + 0.004))
        hang.sways("x", 7, 2.0, k * 0.3)
        for i in range(4):
            weed(hang, (math.cos(math.radians(a + 90)) * (i - 1.5) * 0.024, math.sin(math.radians(a + 90)) * (i - 1.5) * 0.024, 0.008), (0.13, 0.17, 0.1, 0.15)[(i + k) % 4], i + k, 0.024, turn=a)


@model("foe_gull")
def gull(m):
    # Tin, with a grudge, and somebody's last chip.
    bird = drift(m, "bird", (-0.02, 0, 0.6), 0.02, 0.9)
    bird.sways("x", 3, 3.7)
    skin = Spine([(-0.23, 0.02, 0.018, 0.016), (-0.17, 0.008, 0.052, 0.045), (-0.06, -0.008, 0.086, 0.08), (0.05, -0.006, 0.088, 0.082), (0.13, 0.012, 0.066, 0.064), (0.185, 0.035, 0.05, 0.05), (0.21, 0.045, 0.046, 0.046)])
    skin.fill(bird, "patina", 16, 2)
    skin.plate(bird, 1.0, 5.0, lambda f: 270 - 84 * math.sin(math.pi * (0.1 + 0.8 * f)) ** 0.6, lambda f: 270 + 84 * math.sin(math.pi * (0.1 + 0.8 * f)) ** 0.6, "white", 0.007, 0.018, 7, 8)
    for t in (1.7, 3.0, 4.2):
        skin.strap(bird, t, 0.0062, "patina_dark", 0.0, -20, 200, 10)
        studs(bird, [skin.spot(t + 0.18, a, 0.0) for a in (62, 118)], 0.0095, "z")
    head = bird.part("head", (0.205, 0, 0.045))
    head.sways("z", 13, 2.9)
    head.ball(0.073, (0.03, 0, 0.025), mat="white", squash=(1.08, 0.94, 0.95), seg=16)
    head.ring(0.049, 0.0085, (-0.012, 0, 0.004), axis=(1, 0, 0.25), mat="patina_dark", seg=14, sides=5)
    # A beak that's seen a lot of picnics. The bottom half never shuts up.
    Spine([(0.085, 0.022, 0.032, 0.026), (0.13, 0.018, 0.024, 0.02), (0.165, 0.008, 0.017, 0.016), (0.186, -0.012, 0.01, 0.01), (0.188, -0.03, 0.003, 0.003)]).fill(head, "orange", 9, 2)
    beak = head.part("beak", (0.08, 0, 0.0), (0, 10, 0))
    beak.sways("y", 8, 0.7)
    Spine([(0.0, 0.0, 0.025, 0.012), (0.05, 0.0, 0.018, 0.009), (0.082, 0.004, 0.006, 0.004)]).fill(beak, "orange", 8, 1)
    head.box((0.026, 0.135, 0.026), (0.132, 0.016, -0.007), (0, 0, 14), "yellow", 0.003)
    for s in (-1, 1):
        look = Vector((0.55, s * 0.8, 0.2)).normalized()
        at = Vector((0.03, 0, 0.025)) + look * 0.066
        head.cyl(0.027, 0.014, at, axis=look, mat="iron", seg=11, bevel=0)
        bead(head, 0.0215, at + look * 0.006, "glow_red", seg=9, rows=6)
        head.hull([at + Vector(v) for v in ((-0.028, s * -0.012, 0.026), (-0.028, s * 0.012, 0.022), (0.03, s * -0.014, 0.004), (0.034, s * 0.008, 0.0), (-0.024, s * -0.014, 0.038), (0.03, s * -0.012, 0.016), (-0.002, s * 0.012, 0.022))], mat="patina_dark", bevel=0.002)

    def wing(s):
        side = "left" if s > 0 else "right"
        inner = bird.part("wing_" + side, (0.01, s * 0.062, 0.035), (s * 20, 0, 0))
        inner.sways("x", 19 * s, 0.9)
        inner.cyl(0.023, 0.17, (-0.01, 0, 0), axis="x", mat="iron", seg=10)
        inner.slab([(x, s * y) for x, y in ((0.088, -0.005), (0.108, 0.1), (0.092, 0.205), (-0.105, 0.205), (-0.08, 0.172), (-0.122, 0.142), (-0.09, 0.108), (-0.13, 0.074), (-0.095, 0.04), (-0.11, -0.005))], 0.018, mat="white", bevel=0.004)
        inner.pipe([(0.08, 0, 0.002), (0.1, s * 0.1, 0.002), (0.085, s * 0.205, 0.002)], 0.0155, "patina", 7, 2)
        for y in (0.055, 0.125):
            inner.box((0.17, 0.0045, 0.0215), (0.005, s * y, 0), mat="patina_dark", bevel=0)
        studs(inner, [(x, s * y, 0.008) for y in (0.085, 0.16) for x in (-0.055, 0.05)], 0.0095, "z")
        outer = inner.part("tip_" + side, (0, s * 0.205, 0), (s * -16, 0, 0))
        outer.sways("x", 17 * s, 0.9, -0.16)
        outer.cyl(0.016, 0.19, (-0.007, 0, 0), axis="x", mat="iron", seg=8, bevel=0)
        outer.slab([(x, s * y) for x, y in ((0.09, 0.0), (0.075, 0.07), (0.045, 0.12), (-0.1, 0.12), (-0.125, 0.095), (-0.09, 0.07), (-0.125, 0.035), (-0.1, 0.0))], 0.017, mat="white", bevel=0.004)
        outer.slab([(x, s * y) for x, y in ((0.056, 0.105), (0.01, 0.17), (-0.07, 0.228), (-0.115, 0.225), (-0.092, 0.195), (-0.128, 0.175), (-0.092, 0.145), (-0.12, 0.112), (-0.09, 0.1))], 0.022, mat="patina", bevel=0.005)
        outer.pipe([(0.084, 0, 0.002), (0.07, s * 0.07, 0.002), (0.042, s * 0.125, 0.002)], 0.0125, "patina", 6, 2)
        studs(outer, [(0.02, s * 0.125, 0.01), (-0.06, s * 0.128, 0.01)], 0.009, "z")
        outer.box((0.165, 0.0045, 0.0205), (-0.012, s * 0.058, 0), mat="patina_dark", bevel=0)
    both(wing)
    tail = bird.part("tail", (-0.2, 0, 0.018))
    tail.sways("x", 9, 1.8)
    tail.slab([(0.03, -0.028), (-0.1, -0.078), (-0.108, -0.045), (-0.085, -0.034), (-0.128, -0.02), (-0.105, 0.0), (-0.128, 0.02), (-0.085, 0.034), (-0.108, 0.045), (-0.1, 0.078), (0.03, 0.028)], 0.016, (0, 0, 0.004), mat="white", bevel=0.004)
    tail.slab([(0.03, -0.022), (-0.04, -0.036), (-0.055, 0.0), (-0.04, 0.036), (0.03, 0.022)], 0.026, (0, 0, 0.004), mat="patina", bevel=0.004)
    # The bomb, held like a stolen sandwich.
    load = bird.part("load", (0.0, 0, -0.06))
    load.sways("y", 6, 1.8)
    for s in (-1, 1):
        for x in (-0.01,):
            load.limb((x, s * 0.036, 0.01), (x - 0.012, s * 0.04, -0.04), 0.021, "patina", r2=0.014, seg=8)
            load.rod((x - 0.012, s * 0.04, -0.035), (x + 0.004, s * 0.036, -0.125), 0.0105, "orange", seg=7)
            bead(load, 0.0145, (x + 0.004, s * 0.036, -0.125), "orange", seg=7, rows=4)
            for d in (-0.045, 0.0, 0.045):
                load.pipe([(x + 0.004, s * 0.034, -0.125), (x + 0.004 + d * 0.7, s * 0.05, -0.145), (x + 0.004 + d, s * 0.054, -0.178), (x + 0.004 + d, s * 0.036, -0.208)], 0.009, "orange", 5, 2, r2=0.004)
    bomb = Vector((0.0, 0, -0.175))
    load.lathe([(0, -0.14), (0.026, -0.135), (0.044, -0.085), (0.049, -0.03), (0.049, 0.075), (0.038, 0.115), (0.018, 0.138), (0, 0.142)], bomb, axis="x", mat="rust", seg=16)
    load.lathe([(0.049, -0.012), (0.0525, -0.01), (0.0525, 0.022), (0.049, 0.024)], bomb + Vector((0.045, 0, 0)), axis="x", mat="yellow", seg=16)
    load.cyl(0.014, 0.022, bomb + Vector((0.148, 0, 0)), axis="x", mat="steel", seg=8, bevel=0)
    for a in (45, 135, 225, 315):
        w = math.radians(a)
        load.slab([(-0.09, 0.025), (-0.13, 0.068), (-0.175, 0.068), (-0.175, 0.0), (-0.11, 0.0)], 0.009, bomb, (a - 90, 0, 0), "xz", "rust_dark", 0)
    load.ring(0.063, 0.0065, bomb + Vector((-0.158, 0, 0)), axis="x", mat="rust_dark", seg=16, sides=4)
    m.joint("muzzle", (0.0, 0, -0.235), on=load)


def tentacle(p, name, angle, line, r0, r1, seconds, phase, by=(5, 7, 12), count=14):
    """An arm made like the neck of a desk lamp, in three pieces that sway one after another. `line` goes out from the
    middle: how far out, how far to the left, and how high."""
    fine = [c for c, *_ in _rows([(*v, 0.05) for v in line], 8)]
    far = [0.0]
    for a, b in zip(fine, fine[1:]):
        far.append(far[-1] + (b - a).length)
    spots = []
    for i in range(count + 1):
        want, k = far[-1] * (1 - (1 - i / count) ** 1.3), 0      # Shorter pieces where it curls.
        while k < len(fine) - 2 and far[k + 1] < want:
            k += 1
        spots.append(fine[k].lerp(fine[k + 1], (want - far[k]) / max(far[k + 1] - far[k], 1e-9)))
    ways, ups, side = [], [], Vector((0, 1, 0))
    for i in range(count + 1):
        way = (spots[min(i + 1, count)] - spots[max(i - 1, 0)]).normalized()
        side = (side - way * side.dot(way)).normalized()
        ways.append(way)
        ups.append((side.copy(), way.cross(side)))

    def around(c, i, r, n):
        s, u = ups[i]
        return [c + s * math.cos(math.tau * k / n) * r + u * math.sin(math.tau * k / n) * r for k in range(n)]

    def wide(f):
        return r0 + (r1 - r0) * f ** 0.8
    w = math.radians(angle)
    first = Vector((spots[0].x * math.cos(w) - spots[0].y * math.sin(w), spots[0].x * math.sin(w) + spots[0].y * math.cos(w), spots[0].z))
    piece, pivot, turn = p, None, 0
    for i in range(count):
        if i in (0, count // 3, count * 2 // 3):
            step = min(i // (count // 3), 2)
            piece = p.part(name + "_0", first, (0, 0, angle)) if i == 0 else piece.part("%s_%d" % (name, step), spots[i] - pivot)
            piece.sways("zyy"[step], by[step], seconds, phase - 0.13 * step)
            pivot = spots[i]
        a, b, r = spots[i] - pivot, spots[i + 1] - pivot, wide(i / count)
        long, n = (b - a).length, 8 if i < count // 2 else 7
        loft(piece, [around(a - ways[i] * long * 0.18, i, r * 0.78, n), around(a.lerp(b, 0.24), i, r * 1.05, n), around(b, i + 1, wide((i + 1) / count) * 0.97, n)], "patina_dark" if i % 5 == 4 else "patina")
        if i > 2:      # A sucker, underneath.
            middle, under = a.lerp(b, 0.55), -(ups[i][1] + ups[i + 1][1]).normalized()
            piece.lathe([(r * 0.66, 0), (r * 0.58, r * 0.28), (0, r * 0.14)], middle + under * r * 0.88, axis=under, mat="bone", seg=n)
    bead(piece, r1 * 1.05, spots[-1] - pivot, "patina", seg=7, rows=4)


@model("foe_kraken")
def kraken(m):
    # Either a diver who stayed down too long, or an octopus that had a diver for lunch.
    body = m.part("body")
    body._shaped([(0, -0.13), (0.1, -0.125), (0.19, -0.07), (0.215, 0.0), (0.2, 0.06), (0, 0.07)], 20, (0, 0, 0.415), (0, 0, 0), "patina_dark", (1, 1, 1))
    low = [(0.12, 0, 0.4), (0.21, 0, 0.37), (0.31, 0, 0.23), (0.4, 0.02, 0.095), (0.5, 0.05, 0.062), (0.595, 0.07, 0.1), (0.635, 0.06, 0.19), (0.585, 0.045, 0.26), (0.52, 0.035, 0.225), (0.535, 0.03, 0.165)]
    high = [(0.12, 0, 0.4), (0.22, 0, 0.375), (0.35, 0, 0.36), (0.455, 0, 0.44), (0.475, 0, 0.6), (0.435, 0, 0.74), (0.455, 0, 0.87), (0.545, 0, 0.93), (0.625, 0, 0.87), (0.6, 0, 0.785), (0.54, 0, 0.8)]
    middle = [(0.12, 0, 0.4), (0.22, 0, 0.36), (0.34, -0.02, 0.21), (0.44, -0.02, 0.13), (0.56, 0.0, 0.18), (0.61, 0.02, 0.32), (0.55, 0.03, 0.45), (0.45, 0.03, 0.45), (0.435, 0.02, 0.36), (0.49, 0.01, 0.325)]

    def bent(line, left=1, out=1.0, up=1.0):
        out *= 1.1
        return [(0.12 + (x - 0.12) * out, y * left, 0.4 + (z - 0.4) * (up if z > 0.4 else 1)) for x, y, z in line]
    arms = [(20, bent(low, 1.6), 3.4), (-24, bent(middle, -1), 2.9), (64, bent(high, 1), 3.8), (-66, bent(high, 1, 1.0, 0.72), 3.3),
            (110, bent(middle, 1), 3.1), (-112, bent(low, -1), 3.6), (156, bent(low, -1.4, 0.97), 3.2), (-154, bent(high, 1, 0.95, 0.5), 4.0)]
    for i, (angle, line, seconds) in enumerate(arms):
        tentacle(body, "arm_%d" % i, angle, line, 0.082, 0.013, seconds, i * 0.37, (6, 4, 10) if line[-1][2] < 0.35 else (5, 5, 13))
    # The collar that the helmet is bolted to.
    body.lathe([(0.24, 0.425), (0.305, 0.44), (0.3, 0.465), (0.255, 0.5), (0.225, 0.52), (0.18, 0.52)], mat="brass", seg=28)
    for p, a in ring_of(10, 0.282, 18, 0.468):
        body.cyl(0.0185, 0.024, p, axis=(math.cos(math.radians(a)) * 0.55, math.sin(math.radians(a)) * 0.55, 0.85), mat="copper", seg=6, bevel=0)
    # The helmet turns to look at you.
    neck = m.part("neck", (0, 0, 0.5))
    neck.sways("z", 9, 6.1)
    head = neck.part("head")
    head.sways("y", 2.5, 4.3)
    r, c = 0.265, Vector((0, 0, 0.235))
    head.ball(r, c, mat="patina", squash=(1, 1, 1.04), seg=24)
    head.lathe([(0.2, 0.0), (0.248, 0.004), (0.252, 0.04), (0.232, 0.055), (0.2, 0.055)], mat="brass", seg=26)
    head.pipe([c + Vector((math.cos(math.radians(a)) * r, 0, math.sin(math.radians(a)) * r * 1.04)) * 1.003 for a in range(24, 205, 15)], 0.0095, "brass", 6, 1)
    head.pipe([c + Vector((0, math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r * 1.04)) * 1.003 for a in range(34, 150, 14)], 0.0075, "patina_dark", 5, 1)
    studs(head, [c + Vector((math.cos(math.radians(a)) * r, s * 0.028, math.sin(math.radians(a)) * r * 1.03)) for a in (40, 62, 84, 106, 128, 150, 172) for s in (-1, 1)], 0.0115, "z", "brass")

    def window(angle, up, wide, awake=None, bars=2):
        way = on_ball(angle, up)
        side = Vector((0, 0, 1)).cross(way).normalized()
        high = way.cross(side)
        at = c + way * r
        head.cyl(wide * 1.28, 0.055, at - way * 0.004, axis=way, mat="brass", seg=18, bevel=0.004 if awake else 0)
        head.ring(wide * 1.08, wide * 0.17, at + way * 0.026, axis=way, mat="copper", seg=15, sides=4)
        head.cyl(wide, 0.01, at + way * 0.025, axis=way, mat="glass_dark", seg=16, bevel=0)
        if awake:
            bead(head, wide * 0.46, at + way * 0.026 + side * awake[0] * wide + high * awake[1] * wide, "glow_red", seg=12, rows=7)
        for i in range(bars):
            d = (i - (bars - 1) / 2) * wide * 0.72
            half = math.sqrt(max((wide * 1.05) ** 2 - d * d, 0))
            for a, b in ((side, high), (high, side)):
                head.rod(at + way * 0.047 + a * d - b * half, at + way * 0.047 + a * d + b * half, 0.0078, "brass", seg=5)
        for i in range(6 if awake else 0):
            a = math.tau * (i + 0.5) / 6
            head.cyl(0.0115, 0.012, at + way * 0.026 + side * math.cos(a) * wide * 1.24 + high * math.sin(a) * wide * 1.24, axis=way, mat="steel", seg=5, bevel=0)
    window(36, 6, 0.082, (-0.12, -0.05))
    window(-36, 6, 0.082, (0.12, -0.05))
    window(104, 4, 0.062)
    window(-104, 4, 0.062)
    window(0, 52, 0.046, (0, -0.1), 1)
    # A valve for a nose, and a ring to lift it by.
    way = on_ball(0, -20)
    at = c + way * r
    head.cyl(0.042, 0.05, at, axis=way, mat="brass", seg=14, bevel=0.004)
    head.ring(0.034, 0.0085, at + way * 0.04, axis=way, mat="works_red", seg=12, sides=5)
    head.cyl(0.03, 0.01, at + way * 0.036, axis=way, mat="works_red", seg=5, bevel=0)
    head.cyl(0.013, 0.03, at + way * 0.04, axis=way, mat="brass", seg=6, bevel=0)
    top = c + Vector((0, 0, r * 1.04))
    head.lathe([(0, -0.012), (0.05, -0.012), (0.044, 0.012), (0.022, 0.022), (0, 0.022)], top, mat="brass", seg=14)
    head.ring(0.032, 0.0105, top + Vector((0, 0, 0.044)), axis="y", mat="copper", seg=14, sides=6)
    # Its air hose, which goes nowhere now.
    way = on_ball(172, 14)
    at = c + way * r
    head.cyl(0.04, 0.05, at, axis=way, mat="brass", seg=12, bevel=0.004)
    hose = head.part("hose", at + way * 0.02)
    hose.sways("x", 9, 2.7)
    hose.pipe([(0, 0, 0), (-0.05, 0.005, 0.012), (-0.095, 0.02, -0.035), (-0.09, 0.04, -0.12), (-0.05, 0.05, -0.175), (-0.075, 0.05, -0.235)], 0.0215, "rubber", 8, 3)
    for t in ((-0.05, 0.005, 0.012), (-0.099, 0.03, -0.08)):
        hose.ring(0.0225, 0.005, t, axis=(1, 0, 0) if t[2] > 0 else (0, 0.2, 1), mat="copper", seg=10, sides=4)
    hose.tube(0.026, 0.024, 0.006, (-0.078, 0.05, -0.243), axis=(-0.35, 0, -0.93), mat="copper", seg=9, bevel=0)
    for a, e in ((62, 40), (205, 28), (300, -22), (150, -20)):
        barnacles(head, [(c + on_ball(a + da, e + de) * r * 1.01, on_ball(a + da, e + de)) for da, de in ((0, 0), (8, 3), (2, 8))], 0.021)
    for k, (a0, a1) in enumerate(((46, 90), (-88, -46), (176, 222))):
        w = math.radians((a0 + a1) / 2)
        pin = Vector((math.cos(w) * 0.27, math.sin(w) * 0.27, 0.46))
        hang = body.part("weed_%d" % k, pin)
        hang.sways("x", 6, 2.1, k * 0.3)
        for i in range(3):
            a = math.radians(a0 + (a1 - a0) * i / 2)
            weed(hang, Vector((math.cos(a) * 0.298, math.sin(a) * 0.298, 0.452)) - pin, (0.13, 0.18, 0.11, 0.16)[(i + k) % 4], i + k, 0.024, (math.cos(a) * 0.02, math.sin(a) * 0.02), math.degrees(a))
    m.joint("muzzle", (0.4, 0, 0.12), on=head)


# ---- They come apart, hold on or get out of the way ----

@model("foe_jellyfish")
def jellyfish(m):
    # A diving bell with its works on show, and a lot of cable hanging out of the bottom.
    bell = drift(m, "bell", (0, 0, 0.57), 0.035, 2.4)
    r = 0.262
    bell.lathe([(r, 0.0), (r * 0.99, 0.07), (r * 0.9, 0.145), (r * 0.72, 0.208), (r * 0.42, 0.25), (0, 0.262)], mat="glass_clear", seg=24)
    bell.lathe([(0, -0.05), (0.12, -0.05), (r * 0.86, -0.012), (r * 0.9, 0.012), (0, 0.03)], mat="patina_dark", seg=20)
    bell.ring(r, 0.022, (0, 0, 0.0), mat="rust", seg=24, sides=6)
    studs(bell, [(math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, 0.018) for a in range(15, 375, 45)], 0.011, mat="brass")
    for a in (45, 135, 225, 315):      # Ribs, that hold the glass on.
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        bell.pipe([(c * r * f, s * r * f, z) for f, z in ((1.01, 0.0), (1.0, 0.075), (0.91, 0.15), (0.73, 0.213), (0.42, 0.256), (0.0, 0.268))], 0.009, "patina", 5, 2)
    bell.lathe([(0, 0.25), (0.05, 0.25), (0.045, 0.275), (0.02, 0.288), (0, 0.288)], mat="brass", seg=12)
    bell.ring(0.03, 0.007, (0, 0, 0.31), axis="y", mat="iron", seg=12, sides=5)
    # What's inside: a rusty pump, four coils that do the stinging, and an eye.
    bell.lathe([(0.085, 0.02), (0.09, 0.06), (0.07, 0.12), (0.035, 0.145), (0, 0.15)], mat="rust", seg=14)
    bell.ring(0.088, 0.01, (0, 0, 0.06), mat="rust_dark", seg=16, sides=5)
    for a in (55, 125, 235, 305):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        bell.ring(0.042, 0.015, (c * 0.15, s * 0.15, 0.06), (0, 0, 0), axis=(c * 0.5, s * 0.5, 0.8), mat="glow_violet", seg=12, sides=6)
    lamp(bell, (0.1, 0, 0.085), 0.052, axis=(1, 0, 0.12))
    # A frill round its hem.
    for i in range(16):
        a = math.tau * (i + 0.5) / 16
        bead(bell, 0.036, (math.cos(a) * r * 0.95, math.sin(a) * r * 0.95, -0.028), "pink" if i % 2 else "bog_purple", (0.72, 1.25, 1.1), (0, 0, math.degrees(a)), 7, 5)
    # Four soft arms in the middle, which are for eating with.
    for i in range(4):
        a = 45 + 90 * i
        arm = bell.part("frill_%d" % i, (math.cos(math.radians(a)) * 0.055, math.sin(math.radians(a)) * 0.055, -0.045), (0, 0, a))
        arm.sways("y", 7, 2.4, i * 0.2)
        sweep(arm, [(0, 0, 0.01, 0.03, 0.022), (0.02, 0.016, -0.07, 0.034, 0.016), (0.008, -0.016, -0.15, 0.03, 0.013), (0.028, 0.012, -0.23, 0.02, 0.01), (0.02, 0, -0.29, 0.006, 0.005)], "pink", 7, 2)
    # Eight cables. The two in front are held out, and they're live.
    for i in range(8):
        a = 22.5 + 45 * i
        front = i in (0, 7)
        hang = bell.part("cable_%d" % i, (math.cos(math.radians(a)) * 0.215, math.sin(math.radians(a)) * 0.215, -0.02), (0, 0, a if not front else (9 if i == 0 else -9)))
        hang.sways("y", 9 if not front else 6, 2.4, 0.13 * i)
        if front:
            top, end = [(0, 0, 0), (0.035, 0, -0.07), (0.075, 0, -0.12)], [(0, 0, 0), (0.055, 0, -0.045), (0.12, 0, -0.045), (0.165, 0, -0.015)]
        else:
            long = (0.13, 0.17, 0.15)[i % 3]
            top, end = [(0, 0, 0), (0.03, 0, -0.07), (0.012, 0, -0.13)], [(0, 0, 0), (-0.02, 0, -0.06), (0.012, 0, -long * 0.8), (0.0, 0, -long - 0.03)]
        hang.pipe(top, 0.0155, "rubber", 6, 3)
        low = hang.part("end_%d" % i, top[-1])
        low.sways("y", 14 if not front else 8, 2.4, 0.13 * i - 0.2)
        bead(low, 0.022, (0, 0, 0), "brass", seg=8, rows=5)
        low.pipe(end, 0.0135, "rubber", 6, 3, r2=0.009)
        bead(low, 0.021 if front else 0.016, end[-1], "glow_cyan", (1, 1, 1.25), seg=8, rows=6)
        if front:
            for s in (-1, 1):
                low.rod(end[-1], Vector(end[-1]) + Vector((0.045, s * 0.014, 0.012)), 0.006, "copper", r2=0.002, seg=5)
    m.joint("muzzle", (0.43, 0, -0.12), on=bell)


def sea_star(m, k, arms, seams):
    """A starfish, `k` times the size of a big one. Each arm is (angle, length, whether it's held up, what colour). The
    seams are the angles of the cracks where it comes apart, with staples across them."""
    body = m.part("body", (0, 0, 0.195 * k))
    body.bobs(0.012 * k)
    body._shaped([(0, -0.062), (0.1, -0.058), (0.135, -0.03), (0.15, 0.01), (0.135, 0.045), (0.09, 0.078), (0, 0.095)], 20, (0, 0, 0), (0, 0, 0), "rust", (k, k, k))

    def top(a, f):
        """A point on its back: 0 is the middle and 1 the edge."""
        z = 0.096 - 0.02 * f - 0.066 * f ** 3
        return Vector((math.cos(math.radians(a)) * 0.146 * f * k, math.sin(math.radians(a)) * 0.146 * f * k, z * k))
    for a in seams:
        body.pipe([top(a, f) + Vector((0, 0, 0.001)) for f in (0.2, 0.45, 0.62, 0.8, 0.95, 1.06)], 0.019 * k, "black", 5, 1)
        across = Vector((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
        for f in (0.6, 0.95):
            middle = top(a, f)
            up = Vector((0, 0, 0.024 * k))
            body.pipe([middle - across * 0.05 * k - up, middle - across * 0.045 * k + up * 0.8, middle + across * 0.045 * k + up * 0.8, middle + across * 0.05 * k - up], 0.0095 * k, "chrome", 5, 1)
    # One eye in the middle, which goes with whichever bit gets away first.
    body.lathe([(0.062 * k, 0.06 * k), (0.066 * k, 0.1 * k), (0.05 * k, 0.118 * k), (0, 0.118 * k)], mat="rust_dark", seg=14)
    lamp(body, (0.022 * k, 0, 0.122 * k), 0.044 * k, axis=(0.72, 0, 0.7))
    count = 0
    for angle, long, held, mat in arms:
        hip = body.part("arm_%d" % count, (math.cos(math.radians(angle)) * 0.085 * k, math.sin(math.radians(angle)) * 0.085 * k, 0), (0, 0, angle))
        if held:
            line = [(0.0, 0.01, 0.084, 0.06), (0.11, 0.045, 0.078, 0.052), (0.2, 0.075, 0.064, 0.044), (0.28, 0.135, 0.052, 0.036), (0.325, 0.215, 0.038, 0.028), (0.33, 0.29, 0.016, 0.014)]
            hip.sways("y", 9, 1.3)
        else:
            line = [(0.0, 0.005, 0.084, 0.058), (0.1, 0.03, 0.078, 0.05), (0.2, -0.018, 0.064, 0.042), (0.285, -0.105, 0.048, 0.032), (0.345, -0.16, 0.034, 0.024), (0.405, -0.158, 0.013, 0.012)]
            scuttle(hip, None, angle, 0.5 * (count % 2), 17, 13)
        spots = [(x * k * long, 0, z * k, w * k * (0.6 + 0.4 * long), h * k * (0.6 + 0.4 * long)) for x, z, w, h in line]
        sweep(hip, spots, mat, 10, 2, ends=(0, 0.6))
        # Knobs along the top of it, and suckers underneath.
        rows = _rows(spots, 2)
        for i in range(1, len(rows) - 1, 1 if long > 0.8 else 3):
            c, way, side, up, w, h = rows[i]
            if up.z < 0 and not held:
                up = -up
            size = 0.021 * k * (1.1 - 0.07 * i)
            hip.lathe([(size, -size * 0.5), (size * 0.75, size * 0.55), (0, size * 0.85)], c + up * h, axis=up, mat="orange", seg=6)
            if i % 2:
                for s in (-1, 1):
                    at = c + side * s * w * 0.76 + up * h * 0.64
                    hip.lathe([(size * 0.8, -size * 0.5), (size * 0.6, size * 0.4), (0, size * 0.65)], at, axis=up + side * s, mat="bone", seg=5)
            if i % 2 or held:
                hip.lathe([(size * 1.5, -size * 0.6), (size * 1.25, size * 0.5), (0, size * 0.1)], c - up * h * 0.94, axis=-up, mat="bone", seg=7)
        # A cuff where it's bolted on.
        c, way, side, up, w, h = rows[1]
        hip._shaped([(1.0, -0.016 * k), (1.1, -0.01 * k), (1.1, 0.01 * k), (1.0, 0.016 * k)], 12, c, (0, 0, 0), "rust_dark", (h * 1.02, w * 1.02, 1), way)
        count += 1
    return body


@model("foe_starfish")
def starfish(m):
    # Three pieces of starfish, held together with staples.
    body = sea_star(m, 1.0, [(0, 1, True, "rust"), (72, 1, False, "rust"), (144, 1, False, "rust"), (-144, 1, False, "rust"), (-72, 1, False, "rust")], (36, 180, -36))
    m.joint("muzzle", (0.42, 0, 0.2), on=body)


@model("foe_little_starfish")
def little_starfish(m):
    # Two arms it was left with, and three that it's growing.
    body = sea_star(m, 0.6, [(0, 1, True, "rust"), (74, 1, False, "rust"), (146, 0.55, False, "pink"), (-144, 0.55, False, "pink"), (-72, 0.55, False, "pink")], (110,))
    m.joint("muzzle", (0.25, 0, 0.12), on=body)


@model("foe_tumbleweed")
def tumbleweed(m):
    # Thorns and fence wire, blown along the road for years round something with one eye.
    middle, r = (0, 0, 0.325), 0.3
    core = m.part("core", middle)
    core.ball(0.135, mat="rust", seg=16)
    core.ring(0.137, 0.013, axis="y", mat="rust_dark", seg=18, sides=5)
    core.ring(0.137, 0.013, axis="z", mat="rust_dark", seg=18, sides=5)
    studs(core, [(math.cos(math.radians(a)) * 0.148, 0, math.sin(math.radians(a)) * 0.148) for a in range(60, 320, 40)], 0.012, "y", "steel")
    lamp(core, (0.15, 0, 0.0), 0.086)
    core.rod((0, -0.25, 0), (0, 0.25, 0), 0.013, "iron", seg=7)
    ball = m.part("ball", middle)
    ball.rolls(r)
    luck = random.Random(21)
    for i in range(21):
        # A crooked hoop, tipped any way at all.
        tip = Vector((luck.uniform(-1, 1), luck.uniform(-1, 1), luck.uniform(-1, 1))).normalized()
        a = tip.orthogonal().normalized()
        b = tip.cross(a)
        size = r * luck.uniform(0.84, 0.99)
        mat = ("straw", "wood", "straw", "bark", "leaf_straw", "iron")[i % 6]
        points = []
        for j in range(9):
            w = math.tau * j / 9
            points.append((a * math.cos(w) + b * math.sin(w)) * size * luck.uniform(0.9, 1.04) + tip * luck.uniform(-0.07, 0.07))
        ball.pipe(points, 0.0075 if mat == "iron" else luck.uniform(0.008, 0.0125), mat, 4, 2, closed=True)
        # Thorns, or barbs.
        for j in range(0, 9, 2 if mat != "iron" else 3):
            out = points[j].normalized()
            side = Vector((luck.uniform(-1, 1), luck.uniform(-1, 1), luck.uniform(-1, 1))) * 0.6
            ball.rod(points[j] * 0.99, points[j] + (out + side).normalized() * luck.uniform(0.03, 0.055), 0.0062, "steel" if mat == "iron" else "wood_dark", r2=0.001, seg=4)
    for i in range(14):      # Dry leaves that it's caught.
        way = on_ball(luck.uniform(0, 360), luck.uniform(-80, 80))
        side = way.orthogonal().normalized() * 0.03
        up = way.cross(side)
        at = way * r * luck.uniform(0.88, 1.0)
        ball.hull([at - side * 1.5, at + side * 1.5, at + up * 0.5 + way * 0.006, at - up * 0.5 + way * 0.006, at - way * 0.006], mat="leaf_straw" if i % 3 else "leaf_autumn", bevel=0)
    # And a tin.
    ball.cyl(0.035, 0.075, on_ball(112, 40) * 0.265, axis=(0.5, 0.2, 0.8), mat="works_red", seg=12, bevel=0)
    ball.cyl(0.0365, 0.014, on_ball(112, 40) * 0.265, axis=(0.5, 0.2, 0.8), mat="chrome", seg=12, bevel=0)
    m.joint("muzzle", (0.34, 0, 0), on=core)


@model("foe_trapdoor_spider")
def trapdoor_spider(m):
    # It brought the trapdoor with it.
    body = m.part("body")
    body.bobs(0.01)
    skin = Spine([(-0.315, 0.245, 0.03, 0.03), (-0.28, 0.245, 0.09, 0.075), (-0.19, 0.25, 0.145, 0.11), (-0.08, 0.245, 0.14, 0.105), (0.0, 0.225, 0.085, 0.07), (0.07, 0.225, 0.1, 0.075), (0.16, 0.22, 0.092, 0.068), (0.215, 0.212, 0.05, 0.04)])
    skin.fill(body, "rust_dark", 16, 2)
    skin.plate(body, 1.1, 2.0, -6, 186, "rust", 0.012, 0.02, 2, 8, 0.004)
    skin.plate(body, 2.1, 3.2, -6, 186, "rust", 0.014, 0.02, 2, 8, 0.004)
    skin.plate(body, 4.55, 6.2, 8, 172, "rust", 0.012, 0.02, 3, 7, 0.004)
    # Two big eyes, four little ones, and fangs.
    for s in (-1, 1):
        lamp(body, (0.2, s * 0.036, 0.25), 0.026, axis=(0.9, s * 0.25, 0.35))
        bead(body, 0.0135, (0.196, s * 0.076, 0.25), "glow_red", seg=7, rows=5)
        bead(body, 0.0125, (0.165, s * 0.07, 0.277), "glow_red", seg=7, rows=5)
        fang = body.part("fang_" + ("left" if s > 0 else "right"), (0.215, s * 0.032, 0.195))
        fang.sways("x", 9 * s, 0.9)
        sweep(fang, [(0, 0, 0, 0.022), (0.035, s * 0.006, -0.02, 0.019), (0.05, 0, -0.06, 0.011), (0.04, -s * 0.006, -0.088, 0.003)], "black", 7, 2)
    # The spinneret: a fat tube with the next web already stuffed in it.
    low, high = Vector((0.06, 0, 0.285)), Vector((0.205, 0, 0.385))
    way = (high - low).normalized()
    body.lathe([(0.075, -0.03), (0.07, 0.03), (0.055, 0.045), (0, 0.045)], (0.055, 0, 0.28), axis=way, mat="iron", seg=14)
    body.tube(0.05, 0.16, 0.012, low.lerp(high, 0.52), axis=way, mat="steel_dark", r2=0.064, seg=14, bevel=0)
    body.ring(0.064, 0.0095, high - way * 0.008, axis=way, mat="steel", seg=14, sides=5)
    bead(body, 0.056, high - way * 0.006, "white", (1, 1, 0.9), seg=10, rows=6)
    for i in range(3):
        a = math.radians(60 * i)
        side = Vector((0, 1, 0)) * math.cos(a) + way.cross(Vector((0, 1, 0))) * math.sin(a)
        body.pipe([high - way * 0.006 + side * 0.058 * c + way * 0.055 * s for c, s in ((-1, 0), (-0.7, 0.72), (0, 1.0), (0.7, 0.72), (1, 0))], 0.0065, "snow", 5, 2)
    for s in (-1, 1):      # Thread goes in from a reel on each side.
        body.cyl(0.036, 0.05, (-0.015, s * 0.118, 0.31), axis="y", mat="white", seg=12, bevel=0)
        for y in (0.09, 0.146):
            body.cyl(0.048, 0.009, (-0.015, s * y, 0.31), axis="y", mat="iron", seg=12, bevel=0)
        body.rod((-0.015, s * 0.05, 0.25), (-0.015, s * 0.118, 0.31), 0.014, "iron", seg=6)
        body.pipe([(-0.015, s * 0.118, 0.346), (0.03, s * 0.09, 0.352), (0.075, s * 0.05, 0.31)], 0.005, "white", 4, 3)
    # Its door: planks in a hoop, with the desert still on top.
    pivot = Vector((-0.3, 0, 0.315))
    body.box((0.05, 0.14, 0.09), (-0.285, 0, 0.285), (0, -20, 0), "iron", 0.006)
    door = body.part("door", pivot, (0, -27, 0))
    door.sways("y", 4, 2.2)
    door.cyl(0.021, 0.19, axis="y", mat="steel_dark", seg=10, bevel=0)
    wide = 0.245
    door.box((0.13, 0.05, 0.014), (0.05, 0.05, -0.012), mat="iron", bevel=0.003)
    door.box((0.13, 0.05, 0.014), (0.05, -0.05, -0.012), mat="iron", bevel=0.003)
    for i in range(6):
        y = (i - 2.5) * 0.078
        long = 2 * math.sqrt(wide ** 2 - y ** 2) * 0.99
        door.box((long, 0.072, 0.026), (wide + 0.01, y, 0), mat="wood" if i % 2 else "wood_dark", bevel=0.004)
    door.ring(wide, 0.019, (wide + 0.01, 0, 0), mat="rust", seg=26, sides=6)
    line = []
    luck = random.Random(4)
    for i in range(22):
        a, out = math.tau * i / 22, wide * luck.uniform(0.84, 1.0)
        line.append((wide + 0.01 + math.cos(a) * out, math.sin(a) * out))
    door.slab(line, 0.022, (0, 0, 0.022), mat="sand", bevel=0.008)
    door._shaped([(0.16, 0.0), (0.12, 0.022), (0.05, 0.034), (0, 0.036)], 14, (wide - 0.01, 0.03, 0.03), (0, 0, 0), "sand", (1, 0.8, 1))
    for x, y, q in ((0.33, -0.12, 0.034), (0.37, -0.07, 0.021), (0.12, 0.13, 0.027)):
        bead(door, q, (x, y, 0.036), "sandstone", (1.15, 0.9, 0.7), (0, 0, x * 900), 7, 4)
    for i in range(9):      # A tuft, which fooled everybody.
        a = math.tau * i / 9
        door.rod((0.3, 0.12, 0.03), (0.3 + math.cos(a) * 0.045, 0.12 + math.sin(a) * 0.045, 0.1 + 0.02 * (i % 3)), 0.007, "leaf_straw", r2=0.001, seg=4)
    # Old web, from the door down to its back.
    for y0, x0, y1 in ((0.2, 0.3, 0.1), (0.23, 0.2, 0.13), (-0.2, 0.3, -0.1), (-0.23, 0.2, -0.13)):
        a = Vector((x0, y0, -0.01))
        b = Vector((x0 * 0.62, y1, -0.11))
        door.pipe([a, a.lerp(b, 0.5) + Vector((0, 0, -0.012)), b], 0.0045, "white", 4, 3)
    # Eight legs that go up and out before they come down.
    for s in (-1, 1):
        for i, (x, angle, long) in enumerate(((0.15, 38, 1.02), (0.09, 74, 0.95), (0.02, 106, 0.95), (-0.04, 142, 1.1))):
            name = "%d%s" % (i, "l" if s > 0 else "r")
            hip = body.part("hip_" + name, (x, s * 0.085, 0.205), (0, 0, s * angle))
            bead(hip, 0.033, (0, 0, 0), "iron", seg=7, rows=4)
            up = Vector((0.13 * long, 0, 0.105))
            bone(hip, (0, 0, 0), up, 0.034, "rust", 7)
            knee = hip.part("knee_" + name, up)
            bead(knee, 0.031, (0, 0, 0), "iron", seg=7, rows=4)
            ankle, toe = Vector((0.09 * long, 0, -0.14)), Vector((0.135 * long, 0, -0.309))
            bone(knee, (0, 0, 0), ankle, 0.029, "sand_paint", 7)
            bead(knee, 0.024, ankle, "iron", seg=6, rows=4)
            knee.rod(ankle, toe, 0.019, "rust_dark", r2=0.004, seg=6)
            scuttle(hip, knee, s * angle, 0.5 * ((i + (s > 0)) % 2), 15, 14, -6)
    m.joint("muzzle", tuple(high + way * 0.05), on=body)
