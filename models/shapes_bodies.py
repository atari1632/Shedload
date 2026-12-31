"""What sits on the chassis, with an arm on each side. All but the hauler, which is in shapes_first_mech.py."""
import math

from kit import both, model, ring_of
from mathutils import Vector
from shapes_chassis import bar, lamp, loft, stud_line, strut, studs


def hubs(m, y=0.235):
    """Where the arms go on. The same on every body, so that every weapon fits."""
    def hub(s):
        m.cyl(0.085, 0.05, (0, s * (y - 0.025), 0.19), axis="y", mat="steel_dark")
        m.ring(0.07, 0.014, (0, s * y, 0.19), axis="y", mat="steel", sides=6)
        m.cyl(0.03, 0.012, (0, s * y, 0.19), axis="y", mat="gunmetal", seg=8)
        m.joint("shoulder_left" if s > 0 else "shoulder_right", (0, s * y, 0.19))
    both(hub)


def sole(m, wide=0.3, long=0.32):
    """The flat plate underneath, which sits on the turntable."""
    m.box((long, wide, 0.04), (0, 0, 0.01), mat="steel_dark")


def oval(z, a, b, n=2.6, count=24, x=0.0):
    """An outline between an oval and a rectangle, lying flat. The bigger `n` is, the squarer."""
    out = []
    for i in range(count):
        c, s = math.cos(math.tau * i / count), math.sin(math.tau * i / count)
        out.append((x + math.copysign(abs(c) ** (2 / n), c) * a, math.copysign(abs(s) ** (2 / n), s) * b, z))
    return out


def patch(p, spot, u, v, thick, mat, across=4, along=2, out=0.0):
    """A piece of plate that follows a curved surface. `spot(u, v, out)` gives a point on it, and `u` and `v` are where
    the plate starts and stops, each a pair."""
    rings = []
    for i in range(across + 1):
        a = u[0] + (u[1] - u[0]) * i / across
        line = [v[0] + (v[1] - v[0]) * j / along for j in range(along + 1)]
        rings.append([spot(a, b, out + thick) for b in line] + [spot(a, b, out - 0.004) for b in reversed(line)])
    loft(p, rings, mat)


def stripes(p, a, b, count, high, turn, mat="black", lean=24, thick=0.012):
    """Hazard stripes along a line. `turn` is which way the face looks: 0 is forwards, and 90 is left."""
    a, b = Vector(a), Vector(b)
    for i in range(count):
        p.box((thick, (b - a).length / count * 0.5, high), a + (b - a) * ((i + 0.5) / count), (lean, 0, turn), mat, 0)


@model("body_bulwark", ground=False)
def bulwark(m):
    # A round-backed boiler of a thing, behind a shield as big as a door.
    sole(m)
    levels = [(0.02, 0.2, 0.19), (0.07, 0.245, 0.212), (0.15, 0.262, 0.216), (0.25, 0.255, 0.21), (0.32, 0.22, 0.185), (0.365, 0.16, 0.14), (0.385, 0.09, 0.08)]
    loft(m, [oval(z, a, b, x=-0.03) for z, a, b in levels], "paint")

    def shell(u, v, out):
        # Round the body by angle, and up it by height.
        for (z0, a0, b0), (z1, a1, b1) in zip(levels, levels[1:]):
            if v <= z1 or z1 == levels[-1][0]:
                t = (v - z0) / (z1 - z0)
                a, b = a0 + (a1 - a0) * t + out, b0 + (b1 - b0) * t + out
                break
        c, s = math.cos(math.radians(u)), math.sin(math.radians(u))
        n = 2.6
        return (-0.03 + math.copysign(abs(c) ** (2 / n), c) * a, math.copysign(abs(s) ** (2 / n), s) * b, v + out * 0.4)
    # A skirt with stripes, and ribs that hold the plates together.
    patch(m, shell, (40, 320), (0.022, 0.062), 0.014, "black", 22, 1)
    for i in range(18):
        u = 52 + i * 12
        if not (76 < u < 104 or 256 < u < 284):
            patch(m, lambda a, b, out: shell(a + b * 60, b, out), (u, u + 5.5), (0.026, 0.06), 0.017, "yellow", 1, 1)
    for u in (135, 180, 225):
        patch(m, shell, (u - 3, u + 3), (0.07, 0.36), 0.009, "paint_dark", 1, 6)
        studs(m, [shell(u, z, 0.009) for z in (0.1, 0.17, 0.24, 0.31)], 0.01, (math.cos(math.radians(u)), math.sin(math.radians(u)), 0.15))
    patch(m, shell, (62, 298), (0.262, 0.28), 0.007, "paint_dark", 20, 1)
    # Slats at the back, between the ribs, and a pipe.
    for u in (157.5, 202.5):
        for z in (0.12, 0.155, 0.19, 0.225):
            patch(m, shell, (u - 12, u + 12), (z, z + 0.018), 0.006, "dark", 3, 1)
    m.tube(0.026, 0.13, 0.007, (-0.2, 0.11, 0.385), (0, -8, 0), mat="steel_dark", seg=10)
    m.ring(0.026, 0.007, (-0.196, 0.11, 0.355), (0, -8, 0), mat="steel", sides=5, seg=10)
    # The hatch.
    m.lathe([(0.105, 0), (0.105, 0.02), (0.09, 0.03), (0.08, 0.03), (0.08, 0.02), (0, 0.02)], (-0.04, 0, 0.372), mat="steel_dark", seg=20)
    m.lathe([(0.072, 0), (0.072, 0.012), (0.05, 0.022), (0, 0.025)], (-0.04, 0, 0.39), mat="steel", seg=18)
    m.pipe([(-0.075, -0.02, 0.405), (-0.075, -0.018, 0.425), (-0.075, 0.018, 0.425), (-0.075, 0.02, 0.405)], 0.006, "steel_dark", 5, 1)
    studs(m, [(-0.04 + a, b, 0.4) for (a, b, _), _k in ring_of(8, 0.0925)], 0.009)

    # The shield, bent a little round the front.
    def face(y, z, out):
        return (0.325 - 0.95 * y * y - max(z - 0.25, 0) * 0.12 + out, y, z)
    patch(m, face, (-0.262, 0.262), (-0.01, 0.475), 0.02, "steel", 8, 4, -0.012)
    patch(m, face, (-0.225, 0.225), (0.045, 0.43), 0.012, "steel", 8, 4, 0.004)
    for y in (-0.255, 0.255):
        patch(m, face, (y - 0.012, y + 0.012), (-0.015, 0.485), 0.022, "steel_dark", 1, 4, -0.008)
    patch(m, face, (-0.262, 0.262), (0.468, 0.488), 0.022, "steel_dark", 8, 1, -0.008)
    # The slit, under a brow.
    patch(m, face, (-0.17, 0.17), (0.275, 0.335), 0.012, "black", 6, 1, 0.012)
    patch(m, face, (-0.15, 0.15), (0.295, 0.318), 0.007, "glow_cyan", 6, 1, 0.021)
    patch(m, face, (-0.18, 0.18), (0.335, 0.354), 0.03, "steel_dark", 6, 1, 0.01)
    patch(m, face, (-0.18, 0.18), (0.262, 0.275), 0.02, "steel_dark", 6, 1, 0.01)
    # An old hole with a plate over it, and stripes along the bottom.
    patch(m, face, (-0.12, -0.02), (0.13, 0.225), 0.012, "rust", 2, 1, 0.012)
    studs(m, [face(y, z, 0.024) for y in (-0.107, -0.033) for z in (0.143, 0.212)], 0.009, "x")
    patch(m, face, (-0.25, 0.25), (-0.005, 0.04), 0.01, "yellow", 8, 1, 0.006)
    for i in range(9):
        y = -0.235 + i * 0.054
        patch(m, lambda a, b, out: face(a + (b - 0.017) * 0.5, b, out), (y, y + 0.026), (-0.005, 0.04), 0.004, "black", 1, 1, 0.015)
    both(lambda s: studs(m, [face(s * 0.21, z, 0.015) for z in (0.08, 0.16, 0.24, 0.32, 0.4)], 0.011, (1, s * 0.35, 0)))
    studs(m, [face(y, 0.412, 0.015) for y in (-0.14, -0.05, 0.05, 0.14)], 0.011, "x")
    for z in (0.12, 0.3):
        both(lambda s: strut(m, (0.14, s * 0.13, z), (0.3, s * 0.15, z), (0.045, 0.045), "steel_dark"))
    hubs(m)


@model("body_bunker", ground=False)
def bunker(m):
    # A pillbox, poured in one go, with amber kerbs above and below.
    sole(m)

    def plan(z, more=0.0):
        a = more * 0.5
        return [(0.17 + a, 0.205 + more, z), (0.265 + more, 0.11 + a, z), (0.265 + more, -0.11 - a, z), (0.17 + a, -0.205 - more, z), (-0.25 - more, -0.205 - more, z), (-0.25 - more, 0.205 + more, z)]
    loft(m, [plan(0.02), plan(0.12), plan(0.24), plan(0.35)], "stone", bevel=0.01)
    loft(m, [plan(0.008, 0.008), plan(0.045, 0.022), plan(0.06, 0.022), plan(0.072, 0.006)], "paint", bevel=0.006)
    loft(m, [plan(0.328, 0.004), plan(0.342, 0.024), plan(0.392, 0.024), plan(0.402, 0.014)], "paint", bevel=0.006)
    loft(m, [plan(0.38, -0.008), plan(0.414, -0.012)], "concrete", bevel=0.008)

    def front(u, z, out):
        # Along the three front faces, from the right to the left.
        spots = [Vector((0.17, -0.205)), Vector((0.265, -0.11)), Vector((0.265, 0.11)), Vector((0.17, 0.205))]
        ways = [Vector((0.45, -0.9)), Vector((1, -0.42)), Vector((1, 0.42)), Vector((0.45, 0.9))]
        i = min(int(u), 2)
        at = spots[i].lerp(spots[i + 1], u - i) + ways[i].lerp(ways[i + 1], u - i) * out
        return (at.x, at.y, z)
    # The slot is what's left between two thick lips.
    whole = (0.18, 2.82)

    def along(z0, z1, out, mat, a=whole):
        for u0, u1 in ((a[0], 1), (1, 2), (2, a[1])):
            patch(m, front, (u0, u1), (z0, z1), out, mat, 2, 1)
    along(0.2, 0.275, 0.004, "black")
    along(0.075, 0.2, 0.026, "concrete")
    along(0.275, 0.33, 0.026, "concrete")
    along(0.268, 0.284, 0.034, "steel_dark")
    along(0.192, 0.206, 0.034, "steel_dark")
    m.box((0.02, 0.05, 0.03), (0.262, 0.045, 0.237), mat="glass", bevel=0.004)
    m.box((0.02, 0.05, 0.03), (0.262, -0.045, 0.237), mat="glass", bevel=0.004)
    # The marks of the boards it was poured between, and the holes of the bolts that held them.
    for z in (0.135, 0.265):
        m.box((0.004, 0.41, 0.006), (-0.2505, 0, z), mat="iron", bevel=0)
        both(lambda s: m.box((0.4, 0.004, 0.006), (-0.045, s * 0.2055, z), mat="iron", bevel=0))
    both(lambda s: studs(m, [(x, s * 0.205, z) for x in (-0.2, -0.13) for z in (0.1, 0.2, 0.3)], 0.009, (0, s, 0), "dark"))
    both(lambda s: studs(m, [front(1.5 + s * 0.3, z, 0.026) for z in (0.1, 0.17)], 0.009, "x", "dark"))
    m.box((0.01, 0.007, 0.12), (0.288, 0, 0.137), mat="iron", bevel=0)
    # The door at the back.
    m.box((0.024, 0.2, 0.25), (-0.254, 0, 0.198), mat="steel_dark")
    m.box((0.03, 0.16, 0.22), (-0.26, 0, 0.196), mat="steel")
    m.ring(0.034, 0.007, (-0.285, 0, 0.2), axis="x", mat="steel_dark", sides=6, seg=14)
    bar(m, (-0.27, 0, 0.2), (-0.292, 0, 0.2), 0.011, "steel_dark", seg=8)
    for a in (0, 60, 120):
        c, s = math.cos(math.radians(a)) * 0.034, math.sin(math.radians(a)) * 0.034
        m.rod((-0.286, -c, 0.2 - s), (-0.286, c, 0.2 + s), 0.004, "steel_dark", seg=5)
    for z in (0.125, 0.27):
        m.box((0.02, 0.05, 0.022), (-0.272, 0.085, z), mat="steel_dark")
    studs(m, [(-0.275, y, z) for y in (-0.065, 0.045) for z in (0.105, 0.29)], 0.01, "-x")
    # On the roof: the ring for a gun, a vent, and bits of the rods inside showing at a broken corner.
    m.lathe([(0.1, 0), (0.1, 0.014), (0.085, 0.022), (0.06, 0.022), (0.055, 0.012), (0, 0.012)], (0, 0, 0.41), mat="steel_dark", seg=20)
    studs(m, [(a, b, 0.4315) for (a, b, _), _k in ring_of(8, 0.074)], 0.009)
    m.joint("roof", (0, 0, 0.43))
    m.cyl(0.02, 0.05, (-0.19, 0.13, 0.43), mat="steel", seg=10)
    m.lathe([(0.034, 0), (0.034, 0.012), (0.015, 0.026), (0, 0.028)], (-0.19, 0.13, 0.448), mat="steel_dark", seg=12)
    for x, y, z, tx, ty in ((-0.2, -0.15, 0.4, -0.225, -0.165), (-0.175, -0.16, 0.4, -0.18, -0.185), (-0.21, -0.12, 0.4, -0.24, -0.12)):
        m.pipe([(x, y, z), (x, y, z + 0.035), (tx, ty, z + 0.055)], 0.0055, "rust", 5, 2)
    m.hull([(-0.232, -0.165, 0.41), (-0.21, -0.185, 0.41), (-0.165, -0.178, 0.41), (-0.155, -0.15, 0.41), (-0.185, -0.105, 0.41), (-0.225, -0.115, 0.41), (-0.2, -0.16, 0.424), (-0.18, -0.15, 0.42), (-0.21, -0.13, 0.421)], mat="iron", bevel=0)
    hubs(m)


@model("body_dome", ground=False)
def dome(m):
    # Half an observatory, in riveted plates, with a slit to look out of.
    sole(m)
    base, top, long, wide = 0.12, 0.285, 0.268, 0.213

    def shell(u, v, out):
        # `u` is the angle round it. `v` is the height as far as `base`, and then degrees up from there.
        c, s = math.cos(math.radians(u)), math.sin(math.radians(u))
        if v <= base:
            k = 0.9 + 0.1 * math.sin(max(v, 0) / base * math.pi / 2)
            return (c * (long * k + out), s * (wide * k + out), v)
        a = math.radians(v)
        return (c * (long * math.cos(a) + out * math.cos(a)), s * (wide * math.cos(a) + out * math.cos(a)), base + (top + out) * math.sin(a))
    rows = [0.02, 0.07, base, 15, 30, 45, 60, 75, 86]
    loft(m, [[shell(u * 15, v, 0) for u in range(24)] for v in rows], "paint_dark")
    # The plates, with gaps between them.
    gap = 1.3
    for i in range(8):
        u = i * 45
        patch(m, shell, (u + gap, u + 45 - gap), (0.022, 0.114), 0.009, "paint", 4, 2)
        for j in (3, 42):
            studs(m, [shell(u + j, z, 0.009) for z in (0.04, 0.097)], 0.009, Vector(shell(u + j, 0.1, 1)) * Vector((1, 1, 0)))
    for i in range(8):
        u = i * 45 + 22.5
        patch(m, shell, (u + gap, u + 45 - gap), (1.5, 39), 0.009, "paint", 4, 4)
        for j in (4, 41):
            studs(m, [shell(u + j, v, 0.009) for v in (5, 35)], 0.009, Vector(shell(u + j, 20, 1)))
    for i in range(6):
        u = i * 60
        patch(m, shell, (u + gap * 1.4, u + 60 - gap * 1.4), (41, 70), 0.009, "paint", 5, 3)
        studs(m, [shell(u + j, 45, 0.009) for j in (6, 54)], 0.009, Vector(shell(u + 30, 50, 1)))
    # The slit, in a black frame between a brow and a sill.
    patch(m, shell, (-60, 60), (4, 22), 0.018, "black", 12, 2)
    patch(m, shell, (-54, 54), (9, 17), 0.007, "glass", 12, 1, 0.016)
    patch(m, shell, (-63, 63), (20, 25), 0.034, "paint", 12, 1)
    patch(m, shell, (-63, 63), (1.5, 5), 0.028, "paint", 12, 1)
    for u in (-61.5, 61.5):
        patch(m, shell, (u - 2, u + 2), (2, 24), 0.028, "paint", 1, 3)
    # The cap, where a gun goes.
    m.lathe([(0.1, -0.02), (0.1, 0.012), (0.088, 0.022), (0.062, 0.022), (0.056, 0.012), (0, 0.012)], (0, 0, base + top - 0.012), mat="steel_dark", seg=20)
    studs(m, [(a, b, base + top + 0.0095) for (a, b, _), _k in ring_of(8, 0.075)], 0.009)
    m.joint("roof", (0, 0, base + top + 0.01))
    # A door to get in by, behind.
    patch(m, shell, (164, 196), (0.03, 0.115), 0.018, "steel", 4, 1)
    patch(m, shell, (164, 196), (0.5, 22), 0.018, "steel", 4, 2)
    patch(m, shell, (170, 190), (6, 15), 0.024, "dark", 3, 1)
    studs(m, [shell(u, z, 0.018) for u in (167, 193) for z in (0.045, 0.1)], 0.009, "-x")
    patch(m, shell, (187, 190), (0.07, 0.11), 0.03, "steel_dark", 1, 1)
    hubs(m)


@model("body_scout", ground=False)
def scout(m):
    # A wedge that's mostly window, with an engine and a dish behind.
    sole(m, 0.28, 0.34)
    m.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-0.17, 0.195, 0.025), (-0.17, 0.2, 0.2), (-0.15, 0.17, 0.33), (0.0, 0.16, 0.335), (0.02, 0.2, 0.2), (0.02, 0.2, 0.025), (0.345, 0.12, 0.03), (0.35, 0.125, 0.09), (0.33, 0.1, 0.125))], mat="paint")
    # The sill, with stripes.
    m.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-0.17, 0.205, 0.02), (-0.17, 0.205, 0.065), (0.02, 0.208, 0.02), (0.02, 0.208, 0.065), (0.352, 0.13, 0.02), (0.355, 0.132, 0.065))], mat="paint_dark", bevel=0.006)

    def side(s):
        way = Vector((0.335, -0.077 * s))
        for i in range(8):
            t = (i + 0.5) / 8
            m.box((0.022, 0.012, 0.05), (0.02 + way.x * t, s * 0.2065 + way.y * t, 0.043), (0, 24, math.degrees(math.atan2(way.y, way.x))), "yellow", 0)
        # Two long panes, in dark frames, on either side of the ridge.
        a, b = Vector((0.015, 0, 0.334)), Vector((0.315, 0, 0.142))
        up = Vector((0.192, 0, 0.3)).normalized()

        def pane(low, high, near, far, mat, lift, thick):
            spots = []
            for t, y0, y1 in ((low, near, far[0]), (high, near, far[1])):
                p = a.lerp(b, t)
                spots += [p + Vector((0, s * y0, 0)), p + Vector((0, s * y1, -0.004))]
            m.hull([p + up * k for p in spots for k in (lift - thick, lift)], mat=mat, bevel=0.005)
        pane(0.02, 0.93, 0.013, (0.156, 0.098), "dark", 0.012, 0.05)
        pane(0.07, 0.88, 0.024, (0.142, 0.092), "glass", 0.018, 0.02)
        pane(0.46, 0.5, 0.013, (0.128, 0.128), "paint", 0.024, 0.03)
        # A side window, and a step.
        m.hull([(x, s * y, z) for x, y, z in ((-0.0, 0.197, 0.22), (-0.0, 0.17, 0.3), (0.03, 0.17, 0.295), (0.13, 0.162, 0.215), (0.0, 0.15, 0.22), (0.12, 0.14, 0.215))], mat="glass_dark", bevel=0.003)
        lamp(m, (0.347, s * 0.085, 0.085), 0.02)
        m.box((0.05, 0.03, 0.06), (-0.12, s * 0.195, 0.26), (s * 12, 0, 0), mat="paint_dark")
        stud_line(m, (-0.13, s * 0.14, 0.334), (-0.01, s * 0.14, 0.338), 3, 0.01)
        bar(m, (-0.31, s * 0.13, 0.07), (-0.36, s * 0.13, 0.06), 0.03, "steel_dark", 0.034, 10)
        m.cyl(0.026, 0.01, (-0.359, s * 0.13, 0.06), axis="x", mat="glow_orange", seg=10, bevel=0)
    both(side)
    strut(m, (0.01, 0, 0.345), (0.325, 0, 0.142), (0.026, 0.024), "paint", bevel=0.004)
    m.box((0.05, 0.17, 0.02), (0.325, 0, 0.128), (0, 28, 0), mat="paint_dark")
    m.box((0.015, 0.1, 0.03), (0.353, 0, 0.075), mat="dark", bevel=0.004)
    m.box((0.1, 0.16, 0.014), (-0.08, 0, 0.337), mat="paint_dark")
    # The engine.
    m.box((0.15, 0.34, 0.25), (-0.24, 0, 0.16), mat="steel_dark", taper=(0.9, 0.92))
    m.vents((0.2, 0.14), 4, (-0.314, 0, 0.19), (0, 3, 180), mat="dark", frame="steel")
    m.box((0.1, 0.2, 0.04), (-0.23, -0.04, 0.3), mat="steel")
    both(lambda s: m.cyl(0.036, 0.13, (-0.24, s * 0.165, 0.2), axis="x", mat="steel", seg=12))
    m.pipe([(-0.24, -0.13, 0.31), (-0.2, -0.12, 0.35), (-0.14, -0.09, 0.335)], 0.012, "rubber", 6, 3)
    # The dish, looking about on its mast.
    bar(m, (-0.235, 0.1, 0.27), (-0.235, 0.1, 0.425), 0.014, "steel", seg=8)
    m.cyl(0.028, 0.03, (-0.235, 0.1, 0.295), mat="steel_dark", seg=10)
    strut(m, (-0.17, 0.1, 0.33), (-0.23, 0.1, 0.39), (0.014, 0.014), "steel_dark", bevel=0)
    dish = m.part("dish", (-0.235, 0.1, 0.42))
    dish.sways("z", 32, 7)
    dish.cyl(0.02, 0.03, mat="steel_dark", seg=10)
    look = Vector((0.75, -0.25, 0.62)).normalized()
    at = Vector((0, 0, 0.05))
    strut(dish, (0, 0, 0), at, (0.02, 0.02), "steel_dark", bevel=0)
    dish.lathe([(0, -0.012), (0.03, -0.008), (0.065, 0.012), (0.09, 0.042), (0.094, 0.046), (0.087, 0.046), (0.06, 0.02), (0.028, 0.003), (0, 0.0)], at, axis=look, mat="white", seg=20)
    dish.rod(at, at + look * 0.075, 0.005, "steel_dark", seg=6)
    dish.ball(0.014, at + look * 0.078, mat="red", seg=8)
    hubs(m)


@model("body_gunship", ground=False)
def gunship(m):
    # A helicopter without the helicopter: a fat glass nose, a tail in the air, and a hole cut in the top.
    sole(m, 0.28, 0.3)
    m.hull([(x * k, y * k, z) for x in (-0.15, 0.15) for y in (-0.135, 0.135) for k, z in ((1, 0.016), (1, 0.03), (0.86, 0.075))], mat="paint_dark", bevel=0.008)
    # Along it: how far forwards, half its width, the height of its middle, and half its height.
    spine = [(-0.37, 0.05, 0.315, 0.045), (-0.33, 0.088, 0.292, 0.078), (-0.25, 0.125, 0.255, 0.115), (-0.15, 0.168, 0.215, 0.158), (-0.04, 0.196, 0.192, 0.184), (0.08, 0.196, 0.178, 0.172),
             (0.18, 0.176, 0.155, 0.146), (0.26, 0.142, 0.13, 0.112), (0.33, 0.092, 0.105, 0.072), (0.365, 0.045, 0.092, 0.036)]

    def skin(x, u, out):
        # `x` along it, and `u` round it: 0 is the top, and 90 is its left.
        for a, b in zip(spine, spine[1:]):
            if x <= b[0] or b is spine[-1]:
                t = (x - a[0]) / (b[0] - a[0])
                wide, mid, high = (a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
                break
        s, c = math.sin(math.radians(u)), math.cos(math.radians(u))
        n = 2.3
        return (x, math.copysign(abs(s) ** (2 / n), s) * (wide + out), max(mid + math.copysign(abs(c) ** (2 / n), c) * (high + out), 0.012))
    loft(m, [[skin(x, u * 18, 0) for u in range(20)] for x, _w, _z, _h in spine], "paint")
    # The glass: two rows of panes with an amber frame between them.
    patch(m, skin, (0.035, 0.345), (-80, 80), 0.006, "dark", 8, 8)
    for near, far in ((0.045, 0.13), (0.145, 0.225), (0.24, 0.31)):
        both(lambda s: patch(m, skin, (near, far), (s * 6, s * 74), 0.014, "glass", 3, 4))
    patch(m, skin, (0.03, 0.35), (-4.5, 4.5), 0.022, "paint", 8, 1)
    for x in (0.03, 0.1375, 0.2325, 0.32):
        patch(m, skin, (x - 0.008, x + 0.008), (-82, 82), 0.021, "paint", 1, 10)
    both(lambda s: patch(m, skin, (0.025, 0.33), (s * 76, s * 84), 0.021, "paint", 8, 1))
    # Bands and rivets where the plates join, and a dark line of vents on each side.
    for x in (-0.05, -0.19, -0.29):
        patch(m, skin, (x - 0.009, x + 0.009), (-128, 128), 0.007, "paint_dark", 1, 14)
    both(lambda s: studs(m, [skin(x, s * u, 0.0) for x in (-0.075, -0.165) for u in (50, 70)], 0.01, (0, s, 0.6)))
    both(lambda s: studs(m, [skin(x, s * 30, 0.0) for x in (-0.215, -0.265)], 0.01, (0, s * 0.5, 1)))
    for i in range(4):
        both(lambda s: patch(m, skin, (-0.178 + i * 0.018, -0.168 + i * 0.018), (s * 84, s * 100), 0.006, "dark", 1, 2))
    # The stubs that carry the arms.
    both(lambda s: m.box((0.15, 0.07, 0.13), (0, s * 0.175, 0.19), mat="paint_dark"))
    # The hole in the top, with a lid beside the gun's ring.
    m.lathe([(0.118, -0.03), (0.118, 0.0), (0.1, 0.012), (0, 0.012)], (-0.055, 0, 0.39), mat="steel_dark", seg=20)
    m.lathe([(0.104, 0), (0.104, 0.018), (0.09, 0.028), (0.066, 0.028), (0.06, 0.018), (0, 0.018)], (-0.055, 0, 0.395), mat="paint", seg=20)
    studs(m, [(-0.055 + a, b, 0.422) for (a, b, _), _k in ring_of(8, 0.078, 22.5)], 0.009)
    m.joint("roof", (-0.055, 0, 0.423))
    # The tail: a dark jet, two stub fins and a lamp. Under the nose, a searchlight.
    m.tube(0.05, 0.07, 0.011, (-0.375, 0, 0.315), axis="-x", mat="steel_dark", seg=14)
    m.ring(0.05, 0.008, (-0.4, 0, 0.315), axis="x", mat="steel", sides=5, seg=14)
    both(lambda s: m.hull([(-0.22, s * 0.1, 0.29), (-0.34, s * 0.07, 0.31), (-0.29, s * 0.195, 0.345), (-0.36, s * 0.19, 0.355), (-0.36, s * 0.07, 0.31), (-0.22, s * 0.1, 0.275), (-0.29, s * 0.195, 0.333), (-0.36, s * 0.19, 0.343)], mat="paint_dark", bevel=0.004))
    m.hull([(x, y * t, z) for t in (-1, 1) for x, y, z in ((-0.21, 0.012, 0.36), (-0.35, 0.012, 0.35), (-0.31, 0.007, 0.46), (-0.365, 0.007, 0.46))], mat="paint", bevel=0.004)
    m.ball(0.009, (-0.34, 0, 0.465), mat="glow_red", seg=8)
    m.cyl(0.035, 0.03, (0.29, 0, 0.025), mat="steel_dark", seg=12)
    lamp(m, (0.31, 0, 0.022), 0.026)
    for y in (-0.05, 0.05):
        bar(m, (0.33, y, 0.075), (0.385, y, 0.072), 0.011, "gunmetal", seg=8)
    hubs(m)


@model("body_skeleton", ground=False)
def skeleton(m):
    # A cage of amber pipe with everything on show: an engine, a seat, a tank, a radiator and a lot of air.
    r = 0.0135
    low = {(x, s): Vector((x, s * 0.195, 0.035)) for x in (-0.27, 0.0, 0.28) for s in (-1, 1)}
    waist = {(x, s): Vector((x, s * (0.205 if x < 0.2 else 0.19), 0.2)) for x in (-0.28, 0.0, 0.29) for s in (-1, 1)}
    roof = {(x, s): Vector((x, s * 0.165, 0.455)) for x in (-0.235, 0.05) for s in (-1, 1)}

    def pipe(a, b, mat="paint", size=r):
        bar(m, a, b, size, mat, seg=8)
    knots = list(low.values()) + list(waist.values()) + list(roof.values())
    for p in knots:
        m.ball(r * 1.35, p, mat="paint", seg=8)
    for s in (-1, 1):
        pipe(low[-0.27, s], low[0.28, s])
        pipe(waist[-0.28, s], waist[0.29, s])
        pipe(roof[-0.235, s], roof[0.05, s])
        pipe(low[-0.27, s], waist[-0.28, s])
        pipe(low[0.28, s], waist[0.29, s])
        pipe(waist[-0.28, s], roof[-0.235, s])
        pipe(waist[0.29, s], roof[0.05, s])
        pipe(low[0.0, s], waist[0.0, s])
        pipe(waist[0.0, s], roof[-0.235, s], "paint_dark", 0.0105)
        pipe(low[-0.27, s], waist[0.0, s], "paint_dark", 0.0105)
        pipe(low[0.28, s], waist[0.0, s], "paint_dark", 0.0105)
    for spots in (low, waist, roof):
        for x in sorted(set(k[0] for k in spots)):
            if (spots is waist and x == 0.0):
                continue
            pipe(spots[x, -1], spots[x, 1])
    top = Vector((-0.09, 0, 0.485))
    for k in roof.values():
        pipe(k, top, "paint", 0.0115)
    m.ball(0.022, top, mat="paint", seg=8)
    pipe(roof[-0.235, -1], waist[-0.28, 1], "paint_dark", 0.0105)
    # The floor.
    sole(m, 0.32, 0.36)
    m.box((0.54, 0.37, 0.016), (0, 0, 0.034), mat="steel_dark")
    for x in (-0.18, 0.18):
        m.box((0.03, 0.36, 0.012), (x, 0, 0.045), mat="steel", bevel=0)
    # The engine, in the middle at the back.
    m.box((0.15, 0.17, 0.14), (-0.13, 0.02, 0.115), mat="iron")
    m.box((0.12, 0.06, 0.05), (-0.13, 0.06, 0.205), (18, 0, 0), mat="steel")
    m.box((0.12, 0.06, 0.05), (-0.13, -0.02, 0.205), (-18, 0, 0), mat="steel")
    m.cyl(0.036, 0.03, (-0.13, 0.02, 0.255), mat="steel_dark", seg=12)
    m.cyl(0.042, 0.012, (-0.13, 0.02, 0.273), mat="chrome", seg=12)
    fan = m.part("fan", (-0.045, 0.02, 0.13))
    fan.spins("x", 1.5)
    fan.cyl(0.018, 0.022, axis="x", mat="steel", seg=8)
    for i in range(4):
        a = math.radians(90 * i)
        fan.box((0.006, 0.026, 0.05), (0, -math.sin(a) * 0.036, math.cos(a) * 0.036), (90 * i, 0, 14), mat="yellow", bevel=0)
    both(lambda s: m.pipe([(-0.13, 0.02 + s * 0.075, 0.2), (-0.17, 0.02 + s * 0.12, 0.16), (-0.24, 0.02 + s * 0.12, 0.1), (-0.33, 0.02 + s * 0.11, 0.1)], 0.015, "copper", 7, 3))
    # A tall tank behind it.
    m.box((0.075, 0.2, 0.25), (-0.235, -0.03, 0.18), mat="steel")
    m.box((0.08, 0.205, 0.03), (-0.235, -0.03, 0.27), mat="steel_dark")
    m.box((0.08, 0.205, 0.03), (-0.235, -0.03, 0.1), mat="steel_dark")
    m.cyl(0.024, 0.022, (-0.235, -0.08, 0.312), mat="red", seg=10)
    # The seat, and levers in front of it.
    m.box((0.12, 0.13, 0.04), (0.07, -0.06, 0.125), (0, -6, 0), mat="leather", bevel=0.012)
    m.box((0.035, 0.13, 0.17), (0.005, -0.06, 0.215), (0, -10, 0), mat="leather", bevel=0.012)
    m.box((0.09, 0.1, 0.07), (0.07, -0.06, 0.075), mat="steel_dark")
    for y, tilt in ((-0.09, 0.03), (-0.03, 0.045)):
        m.rod((0.17, y, 0.05), (0.17 - tilt, y, 0.2), 0.0065, "steel", seg=6)
        m.ball(0.015, (0.17 - tilt, y, 0.205), mat="red", seg=8)
    # A battery, a box of fuses, and a radiator in the nose.
    m.box((0.12, 0.09, 0.09), (0.08, 0.1, 0.09), mat="olive")
    for y in (0.08, 0.12):
        m.cyl(0.01, 0.02, (0.08, y, 0.142), mat="brass", seg=6)
    m.pipe([(0.08, 0.12, 0.15), (0.03, 0.14, 0.2), (-0.05, 0.09, 0.2)], 0.0085, "red", 5, 3)
    m.pipe([(0.08, 0.08, 0.15), (0.02, 0.07, 0.19), (-0.06, 0.05, 0.16)], 0.0085, "black", 5, 3)
    m.box((0.035, 0.27, 0.125), (0.262, 0, 0.11), mat="gunmetal")
    m.vents((0.24, 0.1), 5, (0.281, 0, 0.11), mat="steel")
    m.pipe([(0.25, -0.1, 0.17), (0.18, -0.13, 0.14), (0.02, -0.14, 0.09), (-0.08, -0.06, 0.1)], 0.012, "rubber", 6, 3)
    both(lambda s: lamp(m, (0.3, s * 0.1, 0.225), 0.026, glow="glow_white"))
    both(lambda s: m.box((0.03, 0.02, 0.03), (0.292, s * 0.1, 0.205), mat="steel_dark"))
    # What holds the hubs.
    both(lambda s: m.box((0.15, 0.022, 0.15), (0, s * 0.198, 0.185), mat="steel_dark"))
    both(lambda s: studs(m, [(x, s * 0.209, z) for x in (-0.063, 0.063) for z in (0.122, 0.248)], 0.01, (0, s, 0)))
    hubs(m)


def van_shell(m, low, high, side="black", lid="steel_dark", tuck=0.018, back=-0.32, brow=0.075, sill=0.185, middle=0.25, half=0.203):
    """The cabin of a van: straight up behind, and a windscreen that leans back from `sill` to `brow`. Gives back
    where a point on its side is."""
    m.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((back, half, low), (back, half, middle), (back + 0.012, half - tuck, high), (brow, half - tuck, high), (sill, half, middle), (sill, half, low))], mat=side, bevel=0.012)

    def flank(x, z, s, out=0.0):
        return (x, s * (half - tuck * max(z - middle, 0) / (high - middle) + out), z)
    return flank


def flat(m, spots, s, flank, mat, thick=0.007, bevel=0.0):
    """A flat piece on the side of a van, given its corners seen from the side."""
    m.hull([flank(x, z, s, out) for x, z in spots for out in (-0.012, thick)], mat=mat, bevel=bevel)


@model("body_van", ground=False)
def van(m):
    # Black, with a red stripe that goes up at the back, and a roof rack. No questions.
    sole(m)
    flank = van_shell(m, 0.03, 0.445)
    # The front end: an amber bonnet over a black grille, with a grey bumper.
    m.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.16, 0.2, 0.03), (0.16, 0.2, 0.24), (0.31, 0.188, 0.04), (0.315, 0.186, 0.19))], mat="black")
    m.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.165, 0.19, 0.225), (0.17, 0.188, 0.262), (0.3, 0.182, 0.22), (0.322, 0.18, 0.198), (0.322, 0.18, 0.18), (0.3, 0.182, 0.17))], mat="paint")
    m.box((0.1, 0.11, 0.012), (0.24, 0, 0.247), (0, 18, 0), mat="paint_dark")
    m.box((0.02, 0.24, 0.075), (0.318, 0, 0.128), mat="dark", bevel=0.004)
    for i in range(4):
        m.box((0.012, 0.23, 0.007), (0.329, 0, 0.1 + i * 0.018), mat="steel", bevel=0)
    m.box((0.05, 0.42, 0.045), (0.33, 0, 0.06), mat="steel")
    m.box((0.03, 0.3, 0.03), (0.325, 0, 0.022), mat="steel_dark")
    # The windscreen leans back from the bonnet to the roof.
    a, b = Vector((0.187, 0, 0.258)), Vector((0.083, 0, 0.437))
    up = Vector((0.179, 0, 0.104)).normalized()

    def pane(t0, t1, w0, w1, mat, lift):
        m.hull([a.lerp(b, t) + Vector((0, s * w, 0)) + up * k for t, w in ((t0, w0), (t1, w1)) for s in (-1, 1) for k in (lift - 0.02, lift)], mat=mat, bevel=0.003)
    pane(0.03, 0.93, 0.187, 0.172, "dark", 0.006)
    pane(0.1, 0.86, 0.174, 0.16, "glass", 0.01)
    for y in (-0.09, 0.05):
        p, q = a.lerp(b, 0.08) + up * 0.016 + Vector((0, y, 0)), a.lerp(b, 0.5) + up * 0.014 + Vector((0, y + 0.07, 0))
        m.rod(p, q, 0.005, "black", seg=5)
    # The roof: ribs, and a rack on posts.
    m.box((0.37, 0.33, 0.014), (-0.12, 0, 0.447), mat="steel_dark")
    for i in range(5):
        m.box((0.34, 0.02, 0.012), (-0.12, -0.12 + i * 0.06, 0.456), mat="steel_dark", bevel=0.003)
    for s in (-1, 1):
        bar(m, (-0.29, s * 0.155, 0.484), (0.05, s * 0.155, 0.484), 0.009, "steel", seg=6)
        for x in (-0.27, -0.12, 0.03):
            m.box((0.018, 0.016, 0.04), (x, s * 0.157, 0.466), mat="steel_dark", bevel=0)
    for x in (-0.27, -0.12, 0.03):
        bar(m, (x, -0.155, 0.484), (x, 0.155, 0.484), 0.0075, "steel", seg=6)

    def side(s):
        # The stripe: down from the back of the roof, and along to the nose.
        flat(m, [(-0.31, 0.437), (-0.245, 0.437), (-0.02, 0.243), (-0.06, 0.225)], s, flank, "red")
        flat(m, [(-0.062, 0.224), (-0.02, 0.244), (0.185, 0.235), (0.185, 0.205)], s, flank, "red")
        strut(m, (0.17, s * 0.2, 0.212), (0.322, s * 0.187, 0.176), (0.012, 0.024), "red", bevel=0)
        # The cab window and its door, and the sliding door on its rail.
        flat(m, [(0.055, 0.262), (0.062, 0.4), (0.082, 0.4), (0.162, 0.262)], s, flank, "dark", 0.005)
        flat(m, [(0.064, 0.27), (0.07, 0.39), (0.08, 0.39), (0.148, 0.27)], s, flank, "glass", 0.008)
        flat(m, [(0.176, 0.05), (0.176, 0.2), (0.182, 0.2), (0.182, 0.05)], s, flank, "iron", 0.002)
        flat(m, [(-0.3, 0.206), (-0.3, 0.216), (-0.1, 0.216), (-0.1, 0.206)], s, flank, "steel", 0.007)
        for x in (-0.105, -0.29):
            flat(m, [(x, 0.05), (x, 0.36), (x + 0.005, 0.36), (x + 0.005, 0.05)], s, flank, "iron", 0.002)
        flat(m, [(-0.14, 0.17), (-0.14, 0.185), (-0.115, 0.185), (-0.115, 0.17)], s, flank, "steel", 0.014)
        m.box((0.62, 0.02, 0.03), (-0.005, s * 0.2, 0.04), mat="steel_dark")
        m.box((0.13, 0.03, 0.05), (-0.23, s * 0.19, 0.022), mat="dark")
        m.box((0.022, 0.045, 0.05), (0.168, s * 0.222, 0.285), mat="black", bevel=0.006)
        lamp(m, (0.32, s * 0.15, 0.13), 0.026)
        m.box((0.014, 0.05, 0.016), (0.327, s * 0.15, 0.172), mat="glow_orange", bevel=0)
        # The back doors.
        m.box((0.014, 0.17, 0.34), (-0.322, s * 0.093, 0.225), mat="black")
        m.box((0.012, 0.11, 0.09), (-0.327, s * 0.093, 0.32), mat="glass_dark")
        m.box((0.016, 0.026, 0.09), (-0.327, s * 0.19, 0.13), mat="glow_red", bevel=0.004)
        m.box((0.014, 0.012, 0.05), (-0.332, s * 0.02, 0.21), mat="steel", bevel=0.003)
        for z in (0.12, 0.35):
            m.box((0.014, 0.03, 0.016), (-0.33, s * 0.17, z), mat="steel_dark", bevel=0)
    both(side)
    m.box((0.022, 0.375, 0.024), (-0.312, 0, 0.432), mat="red", bevel=0.004)
    m.box((0.035, 0.4, 0.04), (-0.33, 0, 0.055), mat="steel")
    m.box((0.01, 0.09, 0.035), (-0.349, 0, 0.06), mat="white", bevel=0)
    hubs(m)


@model("body_ice_cream_van", ground=False)
def ice_cream_van(m):
    # Cream above and pink below, with a cornet on the roof that's bigger than you are.
    sole(m)
    flank = van_shell(m, 0.15, 0.4, "cream", tuck=0.012, back=-0.27, brow=0.13, sill=0.2, middle=0.24, half=0.2)
    m.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-0.272, 0.204, 0.028), (-0.272, 0.204, 0.165), (0.19, 0.204, 0.165), (0.29, 0.19, 0.16), (0.305, 0.188, 0.14), (0.305, 0.19, 0.035))], mat="pink", bevel=0.012)
    m.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.17, 0.19, 0.16), (0.17, 0.186, 0.228), (0.27, 0.176, 0.195), (0.298, 0.172, 0.16))], mat="pink", bevel=0.01)
    m.box((0.48, 0.408, 0.012), (-0.035, 0, 0.168), mat="white", bevel=0.003)
    # The roof, round at its edges, with a pink board over the windscreen.
    loft(m, [oval(z, a, b, 5, 28, -0.07) for z, a, b in ((0.392, 0.212, 0.2), (0.408, 0.217, 0.205), (0.424, 0.208, 0.196), (0.432, 0.185, 0.17))], "cream")
    m.box((0.02, 0.3, 0.05), (0.14, 0, 0.398), (0, -14, 0), mat="white", bevel=0.005)
    m.box((0.02, 0.27, 0.028), (0.145, 0, 0.4), (0, -14, 0), mat="pink", bevel=0.003)
    a, b = Vector((0.203, 0, 0.225)), Vector((0.142, 0, 0.375))
    up = Vector((0.15, 0, 0.061)).normalized()

    def pane(t0, t1, w0, w1, mat, lift):
        m.hull([a.lerp(b, t) + Vector((0, s * w, 0)) + up * k for t, w in ((t0, w0), (t1, w1)) for s in (-1, 1) for k in (lift - 0.02, lift)], mat=mat, bevel=0.003)
    pane(0.02, 0.98, 0.18, 0.172, "white", 0.006)
    pane(0.1, 0.9, 0.166, 0.16, "glass", 0.01)
    m.box((0.012, 0.01, 0.15), (0.181, 0, 0.302), (0, -22, 0), mat="white", bevel=0)
    # The front: a chrome grille with a grin, two round eyes and a bumper.
    m.box((0.02, 0.17, 0.055), (0.305, 0, 0.105), mat="dark", bevel=0.004)
    for i in range(6):
        m.box((0.012, 0.012, 0.055), (0.316, -0.065 + i * 0.026, 0.105), mat="chrome", bevel=0)
    both(lambda s: lamp(m, (0.306, s * 0.135, 0.11), 0.033, mat="chrome"))
    m.box((0.045, 0.41, 0.036), (0.317, 0, 0.05), mat="chrome")
    both(lambda s: m.box((0.03, 0.03, 0.06), (0.333, s * 0.08, 0.052), mat="chrome"))
    # The cornet, with a cherry, and what has run down it.
    x = -0.05
    m.lathe([(0.056, -0.012), (0.082, 0.045), (0.088, 0.052), (0.084, 0.062), (0, 0.062)], (x, 0, 0.436), mat="paint", seg=16)
    for (p, q, _), turn in ring_of(8, 0.0745):
        m.box((0.008, 0.01, 0.062), (x + p * 0.96, q * 0.96, 0.454), (0, 24, turn), mat="paint_dark", bevel=0)
    m.ball(0.092, (x, 0, 0.545), mat="pink", squash=(1, 1, 0.92), seg=18)
    m.ring(0.082, 0.02, (x, 0, 0.508), mat="pink", sides=6, seg=16)
    for k, (turn, far) in enumerate(((15, 0.03), (75, 0.014), (140, 0.036), (200, 0.012), (255, 0.034), (310, 0.018))):
        c, s = math.cos(math.radians(turn)) * 0.088, math.sin(math.radians(turn)) * 0.088
        m.limb((x + c, s, 0.509), (x + c * 0.97, s * 0.97, 0.509 - far), 0.015, "pink", 0.013, 7)
    for i in range(16):
        turn, lean = i * 137.5, 24 + (i * 29) % 52
        way = Vector((math.cos(math.radians(turn)) * math.sin(math.radians(lean)), math.sin(math.radians(turn)) * math.sin(math.radians(lean)), math.cos(math.radians(lean))))
        across = way.orthogonal() + way.cross(way.orthogonal()) * ((i % 5) - 2)
        at = Vector((x, 0, 0.545)) + Vector((way.x, way.y, way.z * 0.92)) * 0.092
        across.normalize()
        m.rod(at - across * 0.011, at + across * 0.011, 0.005, ("white", "yellow", "glass", "red")[i % 4], seg=5)
    m.ball(0.034, (x + 0.005, 0, 0.647), mat="red", seg=12)
    m.pipe([(x + 0.005, 0, 0.675), (x - 0.002, 0.008, 0.703), (x - 0.022, 0.018, 0.723)], 0.0055, "wood_dark", 5, 2)

    def side(s):
        # The hatch, under a striped awning, and the cab window.
        flat(m, [(-0.245, 0.215), (-0.245, 0.335), (-0.1, 0.335), (-0.1, 0.215)], s, flank, "white", 0.005)
        flat(m, [(-0.235, 0.225), (-0.235, 0.328), (-0.11, 0.328), (-0.11, 0.225)], s, flank, "glass_dark", 0.007)
        m.box((0.16, 0.03, 0.012), (-0.172, s * 0.21, 0.214), mat="white", bevel=0.003)
        for i in range(7):
            m.hull([(-0.262 + (i + k) * 0.0262, s * y, z) for k in (0, 1) for y, z in ((0.185, 0.388), (0.185, 0.372), (0.232, 0.345), (0.234, 0.322), (0.226, 0.322))], mat="red" if i % 2 == 0 else "white", bevel=0)
        flat(m, [(0.078, 0.215), (0.078, 0.35), (0.137, 0.35), (0.184, 0.24), (0.184, 0.215)], s, flank, "white", 0.005)
        flat(m, [(0.088, 0.226), (0.088, 0.34), (0.131, 0.34), (0.173, 0.24), (0.173, 0.226)], s, flank, "glass", 0.008)
        flat(m, [(0.092, 0.182), (0.092, 0.194), (0.122, 0.194), (0.122, 0.182)], s, flank, "chrome", 0.012)
        # A picture of what's for sale, on the pink.
        m.hull([(-0.205 + p, s * (0.204 + k), z) for k in (0, 0.006) for p, z in ((-0.018, 0.105), (0.018, 0.105), (0.0, 0.05))], mat="yellow", bevel=0)
        m.ball(0.022, (-0.205, s * 0.205, 0.117), mat="white", squash=(1, 0.35, 1), seg=10)
        m.box((0.03, 0.012, 0.045), (-0.135, s * 0.207, 0.112), (0, 12, 0), mat="red", bevel=0.004)
        m.box((0.008, 0.01, 0.03), (-0.142, s * 0.206, 0.077), (0, 12, 0), mat="wood", bevel=0)
        m.box((0.12, 0.03, 0.045), (0.2, s * 0.187, 0.028), mat="dark")
        m.box((0.12, 0.03, 0.045), (-0.19, s * 0.187, 0.022), mat="dark")
        m.box((0.014, 0.03, 0.05), (-0.276, s * 0.178, 0.1), mat="glow_red", bevel=0.004)
    both(side)
    # The freezer on the back, with its fan and its pipes, and a ladder up to the roof.
    m.box((0.075, 0.23, 0.2), (-0.3, 0.05, 0.17), mat="white")
    m.box((0.08, 0.235, 0.02), (-0.3, 0.05, 0.27), mat="steel")
    m.lathe([(0.062, 0), (0.062, 0.012), (0.05, 0.014), (0.048, 0.004)], (-0.336, 0.08, 0.185), axis="-x", mat="steel", seg=16)
    m.cyl(0.052, 0.004, (-0.338, 0.08, 0.185), axis="x", mat="dark", seg=14, bevel=0)
    fan = m.part("fan", (-0.342, 0.08, 0.185))
    fan.spins("x", 1.2)
    fan.cyl(0.013, 0.014, axis="x", mat="steel", seg=8)
    for i in range(4):
        t = math.radians(90 * i)
        fan.box((0.005, 0.022, 0.034), (0, -math.sin(t) * 0.027, math.cos(t) * 0.027), (90 * i, 0, 16), mat="chrome", bevel=0)
    m.pipe([(-0.335, -0.035, 0.25), (-0.345, -0.035, 0.13), (-0.345, -0.018, 0.12), (-0.345, -0.005, 0.13), (-0.345, -0.005, 0.24), (-0.335, 0.005, 0.25)], 0.007, "copper", 6, 2)
    for y in (-0.165, -0.09):
        m.pipe([(-0.29, y, 0.04), (-0.3, y, 0.06), (-0.3, y, 0.43), (-0.265, y, 0.445), (-0.23, y, 0.428)], 0.0075, "steel", 6, 2)
    for i in range(6):
        m.rod((-0.3, -0.165, 0.09 + i * 0.062), (-0.3, -0.09, 0.09 + i * 0.062), 0.006, "steel", seg=6)
    m.box((0.035, 0.4, 0.036), (-0.29, 0, 0.045), mat="chrome")
    # The horn that plays the tune.
    m.lathe([(0.008, -0.03), (0.012, 0.0), (0.024, 0.025), (0.034, 0.034), (0.03, 0.035), (0.019, 0.022), (0, 0.004)], (0.075, 0.1, 0.452), axis="x", mat="white", seg=12)
    m.box((0.02, 0.02, 0.03), (0.06, 0.1, 0.438), mat="steel_dark", bevel=0)
    hubs(m)
