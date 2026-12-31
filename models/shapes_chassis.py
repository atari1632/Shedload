"""What the mech goes about on. Twelve of the thirteen: legs are in shapes_first_mech.py."""
import math

from kit import both, model, ring_of, stride
from mathutils import Matrix, Vector


# ---- Shapes the kit hasn't got ----

def studs(p, points, r=0.011, axis="z", mat="steel"):
    """Rivets, at a quarter of the triangles of the kit's. A chassis has dozens."""
    for q in points:
        p.lathe([(r, 0), (r * 0.72, r * 0.5), (0, r * 0.68)], q, axis=axis, mat=mat, seg=6)


def stud_line(p, a, b, count, r=0.011, axis="z", mat="steel"):
    a, b = Vector(a), Vector(b)
    studs(p, [a + (b - a) * (i / (count - 1)) for i in range(count)], r, axis, mat)


def loft(p, rings, mat="steel", at=(0, 0, 0), turn=(0, 0, 0), ends=True, around=False, bevel=0.0):
    """A skin stretched over a row of outlines, which all have the same number of points. `around` joins the last to the
    first, for a hoop."""
    n = len(rings[0])
    points = [tuple(q) for ring in rings for q in ring]
    rows = len(rings)
    faces = []
    for i in range(rows if around else rows - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, ((i + 1) % rows) * n + (j + 1) % n, ((i + 1) % rows) * n + j))
    if ends and not around:
        faces += [tuple(reversed(range(n))), tuple(range((rows - 1) * n, rows * n))]
    inside = 0
    for f in faces:
        a = Vector(points[f[0]])
        for b, c in zip(f[1:], f[2:]):
            inside += a.dot(Vector(points[b]).cross(Vector(points[c])))
    if inside < 0:
        faces = [tuple(reversed(f)) for f in faces]
    return p._solid(points, faces, at, turn, mat, bevel)


def strut(p, a, b, size, mat="steel", taper=(1, 1), bevel=None):
    """The kit's beam, cut into lengths. Shade is worked out at corners, so a bar with both ends buried goes black
    from end to end unless there are some corners between them."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    side = way.cross(Vector((0, 0, 1)))
    side = Vector((0, 1, 0)) if side.length < 1e-4 else side.normalized()
    up = way.cross(side)
    rings = []
    for t in (0, 0.25, 0.75, 1):
        x, y = size[0] / 2 * (1 + (taper[0] - 1) * t), size[1] / 2 * (1 + (taper[1] - 1) * t)
        rings.append([a + (b - a) * t + side * i * x + up * j * y for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return loft(p, rings, mat, bevel=min(min(size) * 0.14, 0.012) if bevel is None else bevel)


def bar(p, a, b, r, mat="steel", r2=None, seg=None):
    """The kit's rod, cut into lengths for the same reason."""
    a, b = Vector(a), Vector(b)
    r2 = r if r2 is None else r2
    h = (b - a).length
    line = [(0, 0)] + [(r + (r2 - r) * t, h * t) for t in (0, 0.25, 0.75, 1)] + [(0, h)]
    return p.lathe(line, a, axis=b - a, mat=mat, seg=seg or max(6, min(16, int(6 + r * 120))))


def arc(x, z, r, start, stop, count):
    """Points along part of a circle, seen from the side. 0 is forwards, and 90 is up."""
    return [(x + math.cos(math.radians(start + (stop - start) * i / count)) * r, z + math.sin(math.radians(start + (stop - start) * i / count)) * r) for i in range(count + 1)]


def band(p, line, thick, wide, y, mat="paint", bevel=None):
    """A strip of plate bent along a line that's seen from the side, for mudguards. The line is its outside, from front
    to back."""
    rings = []
    for i, (x, z) in enumerate(line):
        (x0, z0), (x1, z1) = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        far = math.hypot(x1 - x0, z1 - z0)
        # Turned a quarter to the left of the way it runs, which is back over the top, is downwards.
        low = (x - (z1 - z0) / far * thick, z + (x1 - x0) / far * thick)
        rings.append([(x, y - wide / 2, z), (x, y + wide / 2, z), (low[0], y + wide / 2, low[1]), (low[0], y - wide / 2, low[1])])
    return loft(p, rings, mat, bevel=thick * 0.14 if bevel is None else bevel)


def disc(p, z, r=0.18, low=0.05, mat="steel", ring="steel_dark", x=0.0):
    """The turntable that every body sits on. `z` is its top."""
    p.cyl(r * 0.84, low, (x, 0, z - low / 2 - 0.02), mat="steel_dark", bevel=0)
    p.lathe([(0, 0), (r, 0), (r, 0.024), (r - 0.012, 0.036), (0, 0.036)], (x, 0, z - 0.036), mat=mat, bevel=0.005)
    p.ring(r * 0.8, 0.006, (x, 0, z - 0.001), mat=ring, sides=4, squash=0.7)
    studs(p, [(x + a, b, c) for (a, b, c), _ in ring_of(8, r * 0.89, 22.5, z - 0.001)], 0.009)


def spring(p, a, b, r, turns, wire, mat="yellow"):
    """The kit's coil, with fewer corners to each turn."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    side = way.orthogonal().normalized()
    other = way.cross(side)
    steps = round(turns * 7)
    p.pipe([a + (b - a) * (i / steps) + (side * math.cos(math.tau * turns * i / steps) + other * math.sin(math.tau * turns * i / steps)) * r for i in range(steps + 1)], wire, mat, 4, smooth=1)


def lamp(p, at, r=0.024, axis="x", glow="glow_amber", mat="steel_dark"):
    """A headlight."""
    p.lathe([(0, -r * 0.75), (r * 0.8, -r * 0.75), (r, -r * 0.4), (r, r * 0.6)], at, axis=axis, mat=mat, seg=12)
    p.lathe([(r * 1.02, r * 0.55), (r * 1.02, r * 0.85), (r * 0.8, r * 0.85), (r * 0.78, r * 0.6)], at, axis=axis, mat="steel", seg=12)
    p.lathe([(r * 0.8, r * 0.66), (r * 0.5, r * 0.9), (0, r * 0.98)], at, axis=axis, mat=glow, seg=12)


def tyred(on, name, at, r, wide, out, lugs=14, deep=0.07, hub="paint_dark", bolts=6):
    """A wheel on a part of its own. `r` is to the tips of its tread, so it stands on the ground when that's how high its
    middle is. The kit's own has bevels on every lug, and six of those are too many triangles."""
    w = on.part(name, at)
    w.rolls(r)
    core = r * (1 - deep)
    h = wide / 2
    w.lathe([(r * 0.56, -h * 0.84), (core * 0.86, -h), (core, -h * 0.72), (core, h * 0.72), (core * 0.86, h), (r * 0.56, h * 0.84)], axis="y", mat="rubber", seg=20)
    for i in range(lugs):
        for s in (-1, 1):
            a = math.tau * (i + (0.5 if s > 0 else 0)) / lugs
            low = core * 0.95
            w.box((r - low, wide * 0.5, math.tau * r / lugs * 0.5), (math.cos(a) * (r + low) / 2, s * wide * 0.265, -math.sin(a) * (r + low) / 2), (0, math.degrees(a), 0), "rubber", 0)
    w.cyl(r * 0.58, wide * 0.62, axis="y", mat="dark", seg=12, bevel=0)
    w.lathe([(r * 0.6, 0), (r * 0.6, wide * 0.1), (r * 0.52, wide * 0.13), (r * 0.44, wide * 0.02), (r * 0.24, wide * 0.05), (r * 0.2, wide * 0.14), (0, wide * 0.14)], (0, out * wide * 0.34, 0), axis="y" if out > 0 else "-y", mat=hub, seg=14)
    w.cyl(r * 0.1, wide * 0.08, (0, out * wide * 0.5, 0), axis="y", mat="steel", seg=6, bevel=0)
    for (x, z, _), _a in ring_of(bolts, r * 0.34):
        w.cyl(r * 0.05, wide * 0.1, (x, out * wide * 0.4, z), axis="y", mat="steel", seg=6, bevel=0)
    return w


# ---- Legs ----

@model("chassis_backjoint")
def backjoint(m):
    # A bird: big round guards on the hips, thin shanks, and knees that point behind it.
    hips = m.part("hips", (0, 0, 0.52))
    hips.bobs(0.02)
    hips.hull([(x, y, z) for x, y, z in (
        (0.13, -0.09, 0.05), (0.13, 0.09, 0.05), (-0.13, -0.1, 0.05), (-0.13, 0.1, 0.05), (0.15, -0.075, -0.01), (0.15, 0.075, -0.01),
        (0.07, -0.06, -0.12), (0.07, 0.06, -0.12), (-0.08, -0.07, -0.1), (-0.08, 0.07, -0.1), (-0.15, -0.08, 0.0), (-0.15, 0.08, 0.0))], mat="steel_dark")
    hips.box((0.05, 0.1, 0.1), (0.135, 0, -0.01), (0, -12, 0), mat="steel")
    hips.vents((0.075, 0.07), 4, (0.163, 0, -0.013), (0, 12, 0), mat="dark")
    hips.box((0.07, 0.13, 0.08), (-0.15, 0, 0.0), mat="steel")
    hips.vents((0.09, 0.05), 3, (-0.186, 0, 0.0), (0, 0, 180), mat="dark", frame="steel_dark")
    both(lambda s: hips.pipe([(-0.13, s * 0.05, -0.03), (-0.17, s * 0.05, -0.08), (-0.13, s * 0.045, -0.12), (-0.05, s * 0.04, -0.11)], 0.013))
    disc(hips, 0.1, 0.175)
    m.joint("top", (0, 0, 0.1), on=hips)

    def leg(s):
        side, y = "left" if s > 0 else "right", "y" if s > 0 else "-y"
        hip = hips.part("hip_" + side, (0, s * 0.155, -0.025))
        hip.cyl(0.062, 0.1, (0, -s * 0.02, 0), axis="y", mat="steel_dark")
        strut(hip, (0, 0, 0), (-0.175, 0, -0.155), (0.062, 0.085), "steel_dark", (0.85, 0.7))
        bar(hip, (0.03, 0, -0.06), (-0.12, 0, -0.18), 0.013, "chrome")
        # The guard: round at the hip, and coming to a point down the front of the thigh.
        shape = arc(0.0, 0.0, 0.108, -20, 170, 8) + [(-0.14, -0.08), (-0.12, -0.16), (-0.03, -0.185), (0.06, -0.125)]
        hip.slab(shape, 0.05, (0, s * 0.058, 0), plane="xz", mat="paint", bevel=0.014)
        hip.slab([(x * 0.72 - 0.006, z * 0.72 - 0.008) for x, z in shape], 0.02, (0, s * 0.088, 0), plane="xz", mat="paint_dark", bevel=0.006)
        hip.cyl(0.047, 0.03, (0, s * 0.1, 0), axis="y", mat="steel_dark")
        hip.ring(0.038, 0.009, (0, s * 0.115, 0), axis="y", mat="steel")
        hip.bolt(0.017, 0.012, (0, s * 0.119, 0), axis="y", mat="steel")
        studs(hip, [(0.065, s * 0.083, 0.063), (-0.075, s * 0.083, 0.057), (-0.107, s * 0.083, -0.125), (-0.02, s * 0.083, -0.163)], 0.009, y)
        knee = hip.part("knee_" + side, (-0.175, 0, -0.155))
        knee.cyl(0.046, 0.085, axis="y", mat="steel_dark")
        knee.cyl(0.03, 0.1, axis="y", mat="steel")
        knee.hull([(-0.03, i * 0.03, 0.03) for i in (-1, 1)] + [(-0.055, i * 0.024, 0.0) for i in (-1, 1)] + [(-0.03, i * 0.024, -0.045) for i in (-1, 1)] + [(0, i * 0.03, 0.02) for i in (-1, 1)] + [(0, i * 0.03, -0.04) for i in (-1, 1)], mat="paint_dark", bevel=0.006)
        strut(knee, (0, 0, 0), (0.17, 0, -0.272), (0.05, 0.062), "steel", (0.85, 0.75))
        both(lambda t: bar(knee, (0.045, t * 0.022, -0.035), (0.186, t * 0.018, -0.24), 0.009, "chrome"))
        knee.box((0.02, 0.06, 0.022), (0.09, 0, -0.112), (0, -32, 0), mat="steel_dark")
        knee.pipe([(-0.02, s * 0.036, -0.02), (-0.01, s * 0.04, -0.1), (0.075, s * 0.034, -0.17), (0.155, s * 0.03, -0.255)], 0.009)
        foot = knee.part("foot_" + side, (0.17, 0, -0.272))
        foot.cyl(0.034, 0.08, axis="y", mat="steel_dark")
        foot.box((0.085, 0.085, 0.045), (0.012, 0, -0.043), mat="steel", taper=(0.7, 0.75))
        for turn in (20, -20):
            t = math.radians(turn)
            far = lambda d, z: (0.02 + math.cos(t) * d, math.sin(t) * d * 1.25, z)
            strut(foot, far(0.0, -0.035), far(0.115, -0.05), (0.042, 0.038), "steel", (0.85, 0.8))
            foot.cyl(0.021, 0.044, far(0.115, -0.048), (0, 0, turn), axis="y", mat="steel_dark")
            strut(foot, far(0.115, -0.05), far(0.19, -0.061), (0.034, 0.03), "steel_dark", (0.45, 0.4))
        strut(foot, (0, 0, -0.035), (-0.085, 0, -0.055), (0.036, 0.034), "steel", (0.7, 0.7))
        strut(foot, (-0.08, 0, -0.053), (-0.12, 0, -0.063), (0.024, 0.022), "steel_dark", (0.5, 0.5))
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=22, lift=38, fold=-1)
    both(leg)


@model("chassis_four_legs")
def four_legs(m):
    # A table that walks: a wide drum, and at each corner a leg like an elephant's.
    hips = m.part("hips", (0, 0, 0.42))
    hips.bobs(0.014)
    hips.lathe([(0, -0.1), (0.13, -0.1), (0.2, -0.05), (0.215, 0.0), (0.215, 0.05), (0.19, 0.075), (0, 0.075)], mat="steel_dark", bevel=0.006)
    disc(hips, 0.13, 0.21, 0.07)
    m.joint("top", (0, 0, 0.13), on=hips)
    for way in (0, 90, 180, 270):
        c, s = math.cos(math.radians(way)), math.sin(math.radians(way))
        hips.box((0.07, 0.17, 0.1), (c * 0.205, s * 0.205, -0.005), (0, 0, way), mat="steel", taper=(0.8, 0.92))
        hips.vents((0.11, 0.055), 3, (c * 0.24, s * 0.24, -0.008), (0, 0, way), mat="dark", frame="steel_dark") if way in (0, 180) else studs(hips, [(c * 0.24 + x, s * 0.238, z - 0.005) for x in (-0.06, 0.06) for z in (-0.03, 0.03)], 0.01, "y" if s > 0 else "-y")
    both(lambda s: lamp(hips, (0.235, s * 0.07, 0.055), 0.017))

    def leg(name, sx, sy, phase):
        out = math.degrees(math.atan2(sy, sx))
        d = math.sqrt(0.5)
        far = lambda u, z: (sx * d * u, sy * d * u, z)
        hip = hips.part("hip_" + name, (sx * 0.175, sy * 0.175, 0.0))
        hip.ball(0.078, mat="steel_dark", seg=14)
        hip.rod(far(-0.06, 0), far(0.05, 0), 0.058, "steel")
        strut(hip, far(0.03, 0.02), far(0.07, -0.13), (0.11, 0.1), "steel_dark")
        # The guard over the thigh, like a knight's.
        hip.hull([(0.0, -0.06, 0.085), (0.0, 0.06, 0.085), (0.07, -0.07, 0.1), (0.07, 0.07, 0.1), (0.135, -0.07, 0.055), (0.135, 0.07, 0.055),
                  (0.165, -0.08, -0.1), (0.165, 0.08, -0.1), (0.15, -0.075, -0.125), (0.15, 0.075, -0.125), (0.05, -0.088, 0.02), (0.05, 0.088, 0.02), (0.06, -0.088, -0.11), (0.06, 0.088, -0.11)], turn=(0, 0, out), mat="paint", bevel=0.013)
        hip.box((0.016, 0.1, 0.09), far(0.155, -0.04), (0, 9, out), mat="paint_dark", bevel=0.005)
        spin = lambda u, v, z: (sx * d * u - sy * d * v, sy * d * u + sx * d * v, z)
        studs(hip, [spin(u, v, z) for v in (-0.064, 0.064) for u, z in ((0.146, 0.02), (0.162, -0.095))], 0.01, (sx, sy, 0.1))
        knee = hip.part("knee_" + name, far(0.075, -0.155))
        knee.cyl(0.056, 0.15, turn=(0, 0, 0), axis=(-sy, sx, 0), mat="steel_dark")
        knee.box((0.13, 0.135, 0.15), far(0.008, -0.092), (180, 0, out), mat="steel", taper=(0.82, 0.86))
        knee.box((0.03, 0.1, 0.1), far(0.07, -0.09), (0, -5, out), mat="steel", bevel=0.008)
        knee.box((0.142, 0.147, 0.022), far(0.006, -0.15), (0, 0, out), mat="steel_dark")
        for v in (-0.045, 0.045):
            bar(knee, spin(-0.055, v, -0.01), spin(-0.07, v * 0.9, -0.15), 0.012, "chrome")
        foot = knee.part("foot_" + name, far(0.008, -0.185))
        foot.ball(0.05, (0, 0, 0.012), mat="steel_dark", seg=12)
        foot.lathe([(0, -0.08), (0.088, -0.08), (0.092, -0.06), (0.078, -0.015), (0.055, 0.005), (0, 0.005)], mat="steel", bevel=0.005, seg=18)
        foot.ring(0.09, 0.008, (0, 0, -0.068), mat="steel_dark", sides=4, seg=16)
        for v in (-38, 0, 38):
            a = math.radians(out + v)
            foot.ball(0.024, (math.cos(a) * 0.078, math.sin(a) * 0.078, -0.055), (0, 0, out + v), mat="bone", squash=(0.8, 1, 1.05), seg=8)
        stride(hip, knee, foot, phase, by=17, lift=26)
    leg("front_left", 1, 1, 0.0)
    leg("back_right", -1, -1, 0.0)
    leg("front_right", 1, -1, 0.5)
    leg("back_left", -1, 1, 0.5)


# ---- Wheels ----

@model("chassis_big_wheels")
def big_wheels(m):
    # A little old jeep on wheels off a quarry truck.
    r, x, z = 0.2, 0.262, 0.2
    for sx in (1, -1):
        both(lambda s: tyred(m, "wheel_%s_%s" % ("front" if sx > 0 else "back", "left" if s > 0 else "right"), (sx * x, s * 0.35, z), r, 0.16, s, 11, 0.12))
        bar(m, (sx * x, -0.29, z), (sx * x, 0.29, z), 0.026, "steel_dark")
        m.ball(0.056, (sx * x, 0, z), mat="iron", squash=(1, 0.9, 1), seg=14)
        m.cyl(0.035, 0.1, (sx * (x - 0.05), 0, z), axis="x", mat="steel_dark")

        def strut_and_spring(s):
            spring(m, (sx * x, s * 0.2, z + 0.02), (sx * (x - 0.045), s * 0.165, z + 0.16), 0.027, 3, 0.0085)
            bar(m, (sx * x, s * 0.2, z), (sx * (x - 0.05), s * 0.162, z + 0.18), 0.012, "chrome")
            strut(m, (sx * x, s * 0.13, z - 0.02), (sx * 0.06, s * 0.09, z + 0.07), (0.022, 0.03), "steel_dark")
        both(strut_and_spring)
    both(lambda s: strut(m, (-0.4, s * 0.095, 0.275), (0.42, s * 0.095, 0.275), (0.035, 0.05), "steel_dark"))
    m.box((0.2, 0.2, 0.1), (0.0, 0, 0.25), mat="iron")
    # The middle, and the turntable on it.
    m.box((0.34, 0.36, 0.13), (-0.03, 0, 0.375), mat="steel", taper=(0.94, 0.9))
    both(lambda s: m.box((0.2, 0.02, 0.06), (-0.02, s * 0.176, 0.37), (s * 7, 0, 0), mat="steel_dark"))
    both(lambda s: m.box((0.26, 0.06, 0.02), (0, s * 0.2, 0.305), mat="steel_dark"))
    disc(m, 0.49, 0.172)
    m.joint("top", (0, 0, 0.49))
    # The bonnet, with a grey panel let into it.
    m.hull([(0.13, -0.15, 0.29), (0.13, 0.15, 0.29), (0.13, -0.165, 0.42), (0.13, 0.165, 0.42), (0.14, -0.13, 0.448), (0.14, 0.13, 0.448),
            (0.425, -0.12, 0.27), (0.425, 0.12, 0.27), (0.42, -0.135, 0.375), (0.42, 0.135, 0.375), (0.405, -0.11, 0.4), (0.405, 0.11, 0.4)], mat="paint")
    m.box((0.17, 0.15, 0.02), (0.29, 0, 0.424), (0, 10.3, 0), mat="steel")
    m.box((0.022, 0.04, 0.02), (0.385, 0, 0.415), (0, 10, 0), mat="steel_dark")
    m.box((0.022, 0.2, 0.1), (0.425, 0, 0.325), (0, -3, 0), mat="black", bevel=0.004)
    for i in range(6):
        m.box((0.016, 0.014, 0.098), (0.437, -0.0675 + i * 0.027, 0.325), (0, -3, 0), mat="steel", bevel=0.003)
    both(lambda s: lamp(m, (0.432, s * 0.108, 0.335), 0.023))
    m.box((0.035, 0.32, 0.045), (0.452, 0, 0.255), mat="steel")
    both(lambda s: m.box((0.045, 0.028, 0.07), (0.45, s * 0.075, 0.262), mat="steel_dark"))
    # Mudguards.
    for sx in (1, -1):
        both(lambda s: band(m, arc(sx * x, z, 0.232, *((38, 150) if sx > 0 else (30, 142)), 8), 0.02, 0.15, s * 0.225, "paint"))
        both(lambda s: studs(m, [(sx * x + math.cos(a) * 0.233, s * 0.28, z + math.sin(a) * 0.233) for a in (0.9, 1.57, 2.25)], 0.009))
    # The back: slats over the engine, down to a tailgate.
    m.hull([(-0.18, -0.15, 0.29), (-0.18, 0.15, 0.29), (-0.18, -0.15, 0.435), (-0.18, 0.15, 0.435), (-0.43, -0.14, 0.28), (-0.43, 0.14, 0.28), (-0.42, -0.14, 0.375), (-0.42, 0.14, 0.375)], mat="paint_dark")
    for i in range(5):
        m.box((0.03, 0.21, 0.022), (-0.215 - i * 0.04, 0, 0.435 - i * 0.0095), (0, 6, 0), mat="steel")
    m.box((0.03, 0.32, 0.1), (-0.43, 0, 0.33), (0, 5, 0), mat="paint")
    m.box((0.02, 0.2, 0.05), (-0.447, 0, 0.33), (0, 5, 0), mat="paint_dark")
    both(lambda s: m.box((0.014, 0.036, 0.024), (-0.45, s * 0.13, 0.34), (0, 5, 0), mat="glow_red", bevel=0.003))
    both(lambda s: m.tube(0.02, 0.1, 0.005, (-0.42, s * 0.07, 0.25), axis="-x", mat="chrome", seg=10, bevel=0))


@model("chassis_half_track")
def half_track(m):
    # A lorry's front end with a tank's back end.
    both(lambda s: m.track([(0.04, 0.155, 0.066), (-0.075, 0.108, 0.07), (-0.225, 0.108, 0.07), (-0.345, 0.155, 0.066)], 0.15, (0, s * 0.33, 0), hub="steel", out=s, link=0.085))
    both(lambda s: tyred(m, "wheel_" + ("left" if s > 0 else "right"), (0.32, s * 0.345, 0.135), 0.135, 0.115, s, 14, 0.07, "paint_dark"))
    bar(m, (0.32, -0.3, 0.135), (0.32, 0.3, 0.135), 0.022, "steel_dark")
    both(lambda s: strut(m, (0.44, s * 0.17, 0.17), (0.2, s * 0.17, 0.17), (0.03, 0.02), "iron"))
    m.box((0.8, 0.44, 0.15), (-0.02, 0, 0.205), mat="steel_dark")
    # The deck, long at the back and sloping down to the nose.
    m.hull([(-0.43, -0.25, 0.26), (-0.43, 0.25, 0.26), (0.42, -0.2, 0.25), (0.42, 0.2, 0.25), (0.42, -0.19, 0.3), (0.42, 0.19, 0.3), (0.2, -0.21, 0.365), (0.2, 0.21, 0.365), (-0.39, -0.21, 0.365), (-0.39, 0.21, 0.365)], mat="steel")
    disc(m, 0.42, 0.175)
    m.joint("top", (0, 0, 0.42))
    m.box((0.15, 0.24, 0.02), (0.305, 0, 0.338), (0, 16.5, 0), mat="steel")
    m.vents((0.18, 0.09), 4, (0.305, 0, 0.347), (0, -73.5, 0), mat="dark")
    m.box((0.14, 0.3, 0.018), (-0.3, 0, 0.368), mat="steel_dark")
    m.vents((0.24, 0.1), 4, (-0.3, 0, 0.377), (0, -90, 0), mat="dark")
    stud_line(m, (0.17, -0.19, 0.366), (-0.36, -0.19, 0.366), 6)
    stud_line(m, (0.17, 0.19, 0.366), (-0.36, 0.19, 0.366), 6)

    def side(s):
        # A shelf over the track with an amber edge, and a mudguard over the wheel.
        m.hull([(-0.44, s * 0.24, 0.265), (0.14, s * 0.24, 0.265), (-0.44, s * 0.24, 0.32), (0.14, s * 0.24, 0.32), (-0.44, s * 0.41, 0.265), (0.14, s * 0.41, 0.265), (-0.44, s * 0.41, 0.28), (0.14, s * 0.41, 0.28)], mat="steel")
        m.box((0.6, 0.022, 0.045), (-0.15, s * 0.418, 0.268), mat="paint")
        stud_line(m, (-0.41, s * 0.43, 0.268), (0.12, s * 0.43, 0.268), 7, 0.009, "y" if s > 0 else "-y")
        band(m, [(0.468, 0.17)] + arc(0.32, 0.135, 0.165, 32, 150, 7), 0.02, 0.17, s * 0.335, "paint")
        studs(m, [(0.32 + math.cos(a) * 0.166, s * 0.4, 0.135 + math.sin(a) * 0.166) for a in (0.9, 1.57, 2.25)], 0.009)
        lamp(m, (0.42, s * 0.15, 0.33), 0.027)
        m.box((0.04, 0.02, 0.03), (0.4, s * 0.15, 0.305), mat="steel_dark")
        m.box((0.02, 0.05, 0.034), (-0.45, s * 0.36, 0.285), mat="glow_red", bevel=0.004)
        m.pipe([(0.43, s * 0.09, 0.2), (0.462, s * 0.09, 0.2), (0.468, s * 0.07, 0.17), (0.45, s * 0.05, 0.16)], 0.011, "steel", 6, 2)
    both(side)
    # The front and the back.
    m.box((0.03, 0.36, 0.075), (0.425, 0, 0.22), (0, 12, 0), mat="paint_dark")
    m.box((0.05, 0.42, 0.035), (0.44, 0, 0.17), mat="steel_dark")
    m.box((0.03, 0.8, 0.045), (-0.44, 0, 0.27), mat="paint")
    m.box((0.03, 0.4, 0.1), (-0.425, 0, 0.19), mat="steel_dark")
    both(lambda s: m.box((0.05, 0.1, 0.09), (-0.445, s * 0.11, 0.2), mat="olive", bevel=0.01))
    both(lambda s: m.box((0.054, 0.016, 0.094), (-0.445, s * 0.11, 0.2), mat="leather", bevel=0.003))


def lorry(m, top, low):
    """The grey hull that the crawler and the four-wheeler share: a flat deck, a long sloping nose and two lamps."""
    deck = top - 0.045
    m.box((0.8, 0.44, deck - low - 0.06), (-0.01, 0, (deck - 0.06 + low) / 2), mat="steel_dark")
    m.hull([(-0.42, -0.235, deck - 0.11), (-0.42, 0.235, deck - 0.11), (0.43, -0.225, deck - 0.13), (0.43, 0.225, deck - 0.13), (0.425, -0.2, deck - 0.085), (0.425, 0.2, deck - 0.085),
            (0.215, -0.205, deck), (0.215, 0.205, deck), (-0.38, -0.205, deck), (-0.38, 0.205, deck)], mat="steel")
    m.joint("top", (0, 0, top))
    # A hatch on the slope, and a plate under the nose with hooks on it.
    m.box((0.13, 0.2, 0.018), (0.315, 0, deck - 0.036), (0, 22, 0), mat="steel")
    m.box((0.02, 0.07, 0.022), (0.34, 0, deck - 0.036), (0, 22, 0), mat="steel_dark")
    studs(m, [(0.268 + i * 0.096, y, deck - 0.0085 - i * 0.039) for i in (0, 1) for y in (-0.085, 0.085)], 0.009, (0.37, 0, 0.93))
    m.box((0.03, 0.42, 0.09), (0.425, 0, deck - 0.165), (0, 14, 0), mat="paint_dark")
    stud_line(m, (0.444, -0.18, deck - 0.15), (0.444, 0.18, deck - 0.15), 6, 0.009, "x")
    both(lambda s: m.box((0.05, 0.05, 0.07), (0.435, s * 0.1, deck - 0.185), mat="steel_dark"))
    both(lambda s: m.ring(0.024, 0.009, (0.444, s * 0.1, deck - 0.215), axis="y", mat="steel", sides=5, seg=10))
    for s in (1, -1):
        m.box((0.05, 0.05, 0.05), (0.385, s * 0.165, deck - 0.05), mat="steel_dark")
        lamp(m, (0.41, s * 0.165, deck - 0.03), 0.029)


@model("chassis_tracks")
def tracks(m):
    # A small tank with its turret taken off: long amber mudguards, and a grille behind.
    both(lambda s: m.track([(0.345, 0.16, 0.082), (0.118, 0.133, 0.095), (-0.118, 0.133, 0.095), (-0.345, 0.16, 0.082)], 0.165, (0, s * 0.335, 0), hub="steel", out=s, link=0.085))
    lorry(m, 0.43, 0.13)
    disc(m, 0.43, 0.18)

    def side(s):
        band(m, [(0.475, 0.205), (0.445, 0.268), (0.36, 0.314), (-0.36, 0.314), (-0.44, 0.27), (-0.472, 0.205)], 0.022, 0.205, s * 0.332, "paint")
        m.box((0.6, 0.014, 0.03), (0, s * 0.435, 0.298), mat="paint_dark")
        studs(m, [(x, s * 0.41, 0.313) for x in (-0.33, -0.11, 0.11, 0.33)], 0.01)
        studs(m, [(0.41, s * y, 0.287) for y in (0.27, 0.4)], 0.01, (0.48, 0, 0.88))
        # Two old ammunition boxes strapped on behind.
        for x in (-0.31, -0.185):
            m.box((0.11, 0.13, 0.06), (x, s * 0.33, 0.342), mat="olive", bevel=0.012)
            m.box((0.018, 0.136, 0.064), (x, s * 0.33, 0.342), mat="leather", bevel=0.003)
        m.box((0.014, 0.05, 0.036), (-0.425, s * 0.2, 0.31), mat="glow_red", bevel=0.004)
        m.tube(0.022, 0.12, 0.006, (-0.414, s * 0.19, 0.225), axis="-x", mat="iron", seg=10, bevel=0)
        m.rod((0.2, s * 0.215, 0.39), (0.05, s * 0.215, 0.39), 0.007, "steel_dark", seg=6)
    both(side)
    # The engine's grille at the back, and a box under it.
    m.box((0.14, 0.32, 0.02), (-0.295, 0, 0.388), mat="steel_dark")
    m.vents((0.27, 0.1), 4, (-0.295, 0, 0.398), (0, -90, 0), mat="dark")
    m.vents((0.3, 0.08), 3, (-0.42, 0, 0.325), (0, 0, 180), mat="dark")
    m.box((0.05, 0.26, 0.07), (-0.43, 0, 0.215), mat="olive", bevel=0.01)
    both(lambda s: m.box((0.054, 0.016, 0.074), (-0.43, s * 0.08, 0.215), mat="leather", bevel=0.003))


@model("chassis_wheels")
def wheels(m):
    # The same hull with four fat road wheels, long running boards and a rusty ring under the turntable.
    r = 0.15
    for sx in (1, -1):
        both(lambda s: tyred(m, "wheel_%s_%s" % ("front" if sx > 0 else "back", "left" if s > 0 else "right"), (sx * 0.285, s * 0.345, r), r, 0.13, s, 16, 0.06, "steel"))
        bar(m, (sx * 0.285, -0.3, r), (sx * 0.285, 0.3, r), 0.022, "steel_dark")
        m.ball(0.045, (sx * 0.285, 0, r), mat="iron", seg=10)
        for i in range(3):
            both(lambda s: m.box((0.26 - i * 0.07, 0.03, 0.012), (sx * 0.27, s * 0.245, 0.165 + i * 0.012), mat="iron", bevel=0))
    lorry(m, 0.45, 0.2)
    disc(m, 0.45, 0.18, ring="copper")
    m.ring(0.183, 0.013, (0, 0, 0.41), mat="copper", sides=6)

    def side(s):
        # The mudguard runs from the front bumper to the back in one piece, with a dip for a step.
        line = [(0.475, 0.2), (0.45, 0.275), (0.375, 0.332), (0.205, 0.332), (0.12, 0.29), (-0.12, 0.29), (-0.205, 0.332), (-0.375, 0.332), (-0.45, 0.275), (-0.472, 0.2)]
        band(m, line, 0.022, 0.2, s * 0.33, "paint")
        studs(m, [(x, s * 0.405, 0.331) for x in (-0.35, -0.23, 0.23, 0.35)], 0.01)
        m.box((0.2, 0.15, 0.012), (0, s * 0.335, 0.291), mat="steel_dark")
        for i in range(4):
            m.box((0.012, 0.13, 0.008), (-0.06 + i * 0.04, s * 0.335, 0.299), mat="steel", bevel=0)
        # A tank on one side, and an exhaust along the other.
        if s > 0:
            m.cyl(0.05, 0.2, (0, 0.34, 0.215), axis="x", mat="paint_dark", bevel=0.012)
            for x in (-0.06, 0.06):
                m.ring(0.05, 0.007, (x, 0.34, 0.215), axis="x", mat="steel", sides=4)
        else:
            m.cyl(0.04, 0.17, (0, -0.35, 0.225), axis="x", mat="steel", bevel=0.01)
            m.pipe([(0.1, -0.24, 0.24), (0.1, -0.33, 0.235), (0.05, -0.35, 0.225)], 0.016, "iron", 7, 3)
            m.pipe([(-0.06, -0.35, 0.225), (-0.11, -0.36, 0.22), (-0.125, -0.41, 0.2)], 0.016, "iron", 7, 3)
        m.box((0.014, 0.05, 0.03), (-0.422, s * 0.15, 0.36), mat="glow_red", bevel=0.004)
        m.box((0.03, 0.03, 0.05), (0.2, s * 0.22, 0.36), mat="steel_dark")
    both(side)
    m.box((0.15, 0.3, 0.018), (-0.295, 0, 0.408), mat="steel_dark")
    m.vents((0.24, 0.1), 4, (-0.295, 0, 0.417), (0, -90, 0), mat="dark", frame="steel")
    m.box((0.03, 0.42, 0.08), (-0.42, 0, 0.27), (0, -8, 0), mat="paint_dark")
    m.box((0.05, 0.62, 0.035), (-0.445, 0, 0.225), mat="steel_dark")
    # A spare wheel lying on the back would be under the body, so it's hung behind instead.
    m.lathe([(0.04, -0.02), (0.075, -0.025), (0.09, -0.012), (0.09, 0.012), (0.075, 0.025), (0.04, 0.02)], (-0.45, 0, 0.3), axis="-x", mat="rubber", seg=16)
    m.cyl(0.045, 0.03, (-0.45, 0, 0.3), axis="x", mat="steel", seg=12)


@model("chassis_six_wheeler")
def six_wheeler(m):
    # A flat grey deck high on six small wheels, each on a long arm of its own.
    r = 0.13
    for i, x in enumerate((0.33, 0.0, -0.33)):
        def corner(s):
            tyred(m, "wheel_%d_%s" % (i, "left" if s > 0 else "right"), (x, s * 0.37, r), r, 0.1, s, 10, 0.07, "steel", 4)
            strut(m, (x, s * 0.12, 0.23), (x, s * 0.33, r), (0.05, 0.03), "steel_dark", bevel=0)
            strut(m, (x + 0.06, s * 0.14, 0.2), (x, s * 0.32, r - 0.02), (0.02, 0.02), "iron", bevel=0)
            bar(m, (x, s * 0.22, 0.31), (x, s * 0.3, r + 0.02), 0.013, "chrome", seg=8)
            spring(m, (x, s * 0.225, 0.31), (x, s * 0.29, r + 0.05), 0.023, 2, 0.009)
        both(corner)
    m.box((0.78, 0.26, 0.11), (0, 0, 0.26), mat="steel_dark")
    m.box((0.5, 0.2, 0.06), (0, 0, 0.19), mat="iron", taper=(1.1, 1.2))
    m.hull([(-0.44, -0.22, 0.3), (-0.44, 0.22, 0.3), (0.42, -0.2, 0.3), (0.42, 0.2, 0.3), (-0.46, -0.25, 0.36), (-0.46, 0.25, 0.36), (0.44, -0.235, 0.35), (0.44, 0.235, 0.35),
            (-0.42, -0.23, 0.405), (-0.42, 0.23, 0.405), (0.3, -0.225, 0.405), (0.3, 0.225, 0.405)], mat="steel")
    disc(m, 0.46, 0.18, 0.06)
    m.joint("top", (0, 0, 0.46))

    def side(s):
        for x in (0.3, -0.3):
            band(m, [(x + 0.155, 0.315), (x + 0.12, 0.37), (x + 0.07, 0.392), (x - 0.07, 0.392), (x - 0.12, 0.37), (x - 0.155, 0.315)], 0.02, 0.19, s * 0.33, "paint")
            studs(m, [(x + i, s * 0.4, 0.391) for i in (-0.055, 0.055)], 0.01)
            m.box((0.05, 0.1, 0.025), (x, s * 0.25, 0.355), mat="steel_dark")
        m.box((0.2, 0.02, 0.05), (0, s * 0.246, 0.355), mat="steel_dark")
        stud_line(m, (-0.07, s * 0.256, 0.355), (0.07, s * 0.256, 0.355), 3, 0.009, "y" if s > 0 else "-y")
        lamp(m, (0.42, s * 0.16, 0.385), 0.027)
        m.box((0.05, 0.03, 0.03), (0.4, s * 0.16, 0.36), mat="steel_dark")
        m.box((0.014, 0.05, 0.028), (-0.455, s * 0.18, 0.335), mat="glow_red", bevel=0.004)
        m.box((0.03, 0.022, 0.1), (0.435, s * 0.09, 0.27), (0, -10, 0), mat="steel")
    both(side)
    # Panels on the deck, a slatted bumper, and a box behind.
    m.box((0.12, 0.3, 0.014), (0.355, 0, 0.383), (0, 21, 0), mat="steel")
    m.vents((0.2, 0.07), 3, (0.355, 0, 0.39), (0, -69, 0), mat="dark")
    m.box((0.2, 0.36, 0.012), (-0.31, 0, 0.408), mat="steel_dark")
    m.box((0.17, 0.33, 0.014), (-0.31, 0, 0.412), mat="steel")
    studs(m, [(x, y, 0.419) for x in (-0.38, -0.24) for y in (-0.145, 0.145)], 0.01)
    for i in range(2):
        m.box((0.03, 0.36, 0.022), (0.452 - i * 0.012, 0, 0.295 - i * 0.045), mat="steel")
    m.box((0.06, 0.3, 0.09), (-0.435, 0, 0.27), mat="steel_dark", taper=(0.8, 1))
    m.vents((0.22, 0.06), 3, (-0.463, 0, 0.27), (0, 0, 180), mat="dark")


@model("chassis_trike")
def trike(m):
    # A chopper with somewhere to put a gun platform where the rider was.
    front = (0.348, 0.122)
    tyred(m, "wheel_front", (front[0], 0, front[1]), 0.122, 0.075, 1, 12, 0.07, "steel", 5)
    both(lambda s: tyred(m, "wheel_" + ("left" if s > 0 else "right"), (-0.3, s * 0.3, 0.155), 0.155, 0.13, s, 14, 0.08, "steel", 5))
    m.cyl(0.03, 0.02, (front[0], -0.032, front[1]), axis="y", mat="steel", seg=10)

    def fork(s):
        bar(m, (front[0], s * 0.052, front[1]), (0.275, s * 0.05, 0.3), 0.017, "steel", seg=8)
        bar(m, (0.29, s * 0.05, 0.265), (0.232, s * 0.05, 0.405), 0.011, "chrome", seg=8)
        m.cyl(0.024, 0.02, (front[0], s * 0.055, front[1]), axis="y", mat="steel_dark", seg=8)
        m.pipe([(0.225, s * 0.02, 0.402), (0.232, s * 0.07, 0.42), (0.205, s * 0.15, 0.412), (0.18, s * 0.185, 0.402)], 0.01, "chrome", 6, 3)
        bar(m, (0.19, s * 0.17, 0.406), (0.155, s * 0.215, 0.392), 0.015, "rubber", seg=8)
        # Rear mudguards, and pipes that sweep up past them.
        band(m, arc(-0.3, 0.155, 0.185, 20, 150, 8), 0.018, 0.13, s * 0.285, "paint")
        studs(m, [(-0.3 + math.cos(a) * 0.185, s * 0.335, 0.155 + math.sin(a) * 0.185) for a in (0.9, 1.57, 2.25)], 0.009)
        for k in (0, 1):
            m.pipe([(0.08 - k * 0.06, s * 0.05, 0.21), (0.05 - k * 0.05, s * 0.12, 0.16 + k * 0.045), (-0.08, s * 0.165, 0.15 + k * 0.045), (-0.2, s * 0.175, 0.22 + k * 0.045), (-0.36, s * 0.175, 0.34 + k * 0.05)], 0.019, "chrome", 8, 3)
            m.tube(0.026, 0.11, 0.006, (-0.375, s * 0.175, 0.352 + k * 0.05), (0, 0, 0), axis=(-0.8, 0, 0.6), mat="steel", seg=10, bevel=0)
        # The frame, under the engine and up to the head.
        bar(m, (0.22, s * 0.02, 0.33), (0.13, s * 0.055, 0.105), 0.014, "steel_dark", seg=8)
        bar(m, (0.14, s * 0.055, 0.105), (-0.2, s * 0.09, 0.115), 0.014, "steel_dark", seg=8)
        m.box((0.05, 0.05, 0.014), (0.13, s * 0.09, 0.115), mat="steel")
        m.box((0.016, 0.045, 0.03), (-0.438, s * 0.15, 0.29), mat="glow_red", bevel=0.004)
    both(fork)
    bar(m, (0.245, 0, 0.41), (0.27, 0, 0.29), 0.028, "steel_dark")
    m.box((0.05, 0.13, 0.022), (0.24, 0, 0.402), (0, 23, 0), mat="steel")
    m.box((0.05, 0.13, 0.022), (0.272, 0, 0.315), (0, 23, 0), mat="steel")
    # The headlight in its cowl, and a mudguard over the wheel.
    m.ball(0.052, (0.285, 0, 0.365), (0, 10, 0), mat="paint", squash=(1.15, 1, 0.95), seg=14)
    lamp(m, (0.325, 0, 0.358), 0.034)
    band(m, arc(front[0], front[1], 0.146, 35, 145, 7), 0.013, 0.082, 0, "paint")
    bar(m, (front[0] - 0.03, 0, 0.25), (0.262, 0, 0.32), 0.012, "steel_dark")
    # The tank, the engine and its two finned pots.
    m.ball(0.1, (0.13, 0, 0.335), (0, 14, 0), mat="paint", squash=(1.15, 0.85, 0.6), seg=18)
    m.box((0.19, 0.018, 0.02), (0.13, 0, 0.389), (0, 14, 0), mat="paint_dark")
    m.cyl(0.02, 0.016, (0.155, 0, 0.392), (0, 14, 0), mat="chrome", seg=10)
    m.box((0.2, 0.13, 0.1), (0.02, 0, 0.16), mat="iron")
    both(lambda s: m.cyl(0.045, 0.03, (-0.01, s * 0.068, 0.16), axis="y", mat="steel", seg=12))
    both(lambda s: m.cyl(0.032, 0.03, (0.075, s * 0.068, 0.15), axis="y", mat="paint_dark", seg=12))
    for x, lean in ((0.085, 24), (-0.03, -24)):
        way = Vector((math.sin(math.radians(lean)), 0, math.cos(math.radians(lean))))
        at = Vector((x, 0, 0.22))
        m.cyl(0.036, 0.11, at + way * 0.01, axis=way, mat="steel_dark", seg=10)
        for i in range(4):
            m.cyl(0.052, 0.009, at + way * (-0.03 + i * 0.022), axis=way, mat="steel", seg=12, bevel=0)
    # The platform, on a post in front of the back axle.
    m.box((0.16, 0.18, 0.16), (-0.12, 0, 0.28), mat="steel_dark", taper=(1.1, 1.1))
    m.box((0.3, 0.1, 0.05), (-0.02, 0, 0.35), mat="steel_dark")
    disc(m, 0.43, 0.165, x=-0.1)
    m.joint("top", (-0.1, 0, 0.43))
    bar(m, (-0.3, -0.26, 0.155), (-0.3, 0.26, 0.155), 0.028, "steel_dark")
    m.ball(0.06, (-0.3, 0, 0.155), mat="iron", seg=12)
    # The boot, with its panel and slats.
    m.hull([(-0.17, -0.15, 0.19), (-0.17, 0.15, 0.19), (-0.17, -0.15, 0.345), (-0.17, 0.15, 0.345), (-0.43, -0.19, 0.2), (-0.43, 0.19, 0.2), (-0.44, -0.2, 0.26), (-0.44, 0.2, 0.26), (-0.39, -0.17, 0.33), (-0.39, 0.17, 0.33)], mat="paint")
    m.box((0.016, 0.2, 0.07), (-0.437, 0, 0.237), (0, 4, 0), mat="paint_dark")
    m.vents((0.24, 0.13), 4, (-0.315, 0, 0.342), (0, -86, 0), mat="dark", frame="steel")
    m.box((0.03, 0.3, 0.025), (-0.445, 0, 0.19), mat="chrome")


@model("chassis_quad_tracks")
def quad_tracks(m):
    # A quad bike that lost its wheels and got four little triangular tracks.
    x, y = 0.285, 0.345
    for sx in (1, -1):
        def corner(s):
            run = m.track([(0, 0.235, 0.05), (-0.1, 0.081, 0.043), (0.1, 0.081, 0.043)], 0.13, (sx * x, s * y, 0), hub="steel", out=s, link=0.085)
            spots = [(0, 0.225), (-0.088, 0.083), (0.088, 0.083)]
            for (a, b), (c, d) in zip(spots, spots[1:] + spots[:1]):
                strut(run, (a, s * 0.072, b), (c, s * 0.072, d), (0.02, 0.026), "paint", bevel=0)
            for a, b in spots:
                run.cyl(0.021, 0.03, (a, s * 0.074, b), axis="y", mat="steel", seg=8, bevel=0)
            bar(m, (sx * x, s * 0.1, 0.235), (sx * x, s * 0.31, 0.235), 0.026, "steel_dark")
            strut(m, (sx * 0.15, s * 0.12, 0.2), (sx * x, s * 0.25, 0.215), (0.04, 0.022), "iron")
            spring(m, (sx * (x - 0.03), s * 0.225, 0.24), (sx * (x - 0.06), s * 0.17, 0.36), 0.024, 2.5, 0.0085)
            line = [(0.12, 0.318), (0.075, 0.36), (-0.075, 0.36), (-0.12, 0.318)]
            band(m, [(sx * x + a, b) for a, b in line], 0.02, 0.15, s * 0.265, "paint")
            studs(m, [(sx * x + a, s * 0.315, 0.359) for a in (-0.055, 0.055)], 0.01)
        both(corner)
    m.box((0.66, 0.24, 0.12), (0, 0, 0.25), mat="steel_dark")
    m.box((0.22, 0.28, 0.07), (0, 0, 0.2), mat="iron", taper=(1.1, 1.1))
    m.hull([(-0.24, -0.19, 0.3), (-0.24, 0.19, 0.3), (0.24, -0.19, 0.3), (0.24, 0.19, 0.3), (-0.22, -0.17, 0.405), (-0.22, 0.17, 0.405), (0.2, -0.17, 0.405), (0.2, 0.17, 0.405)], mat="steel")
    both(lambda s: m.box((0.16, 0.05, 0.05), (0, s * 0.2, 0.33), mat="steel_dark"))
    both(lambda s: m.vents((0.12, 0.05), 3, (0, s * 0.226, 0.33), (0, 0, s * 90), mat="dark"))
    disc(m, 0.46, 0.18, 0.06)
    m.joint("top", (0, 0, 0.46))
    # The nose: an amber cowl round a mesh, two lamps, and a bull bar.
    m.hull([(0.19, -0.14, 0.27), (0.19, 0.14, 0.27), (0.19, -0.15, 0.4), (0.19, 0.15, 0.4), (0.39, -0.105, 0.25), (0.39, 0.105, 0.25), (0.385, -0.125, 0.335), (0.385, 0.125, 0.335), (0.35, -0.11, 0.37), (0.35, 0.11, 0.37)], mat="paint")
    m.box((0.12, 0.15, 0.016), (0.275, 0, 0.39), (0, 10.5, 0), mat="steel")
    m.vents((0.12, 0.08), 3, (0.275, 0, 0.397), (0, -79.5, 0), mat="dark")
    m.box((0.02, 0.13, 0.065), (0.39, 0, 0.295), mat="dark", bevel=0.004)
    for i in range(4):
        m.box((0.012, 0.01, 0.065), (0.401, -0.042 + i * 0.028, 0.295), mat="steel", bevel=0)
    both(lambda s: lamp(m, (0.395, s * 0.092, 0.305), 0.026))
    both(lambda s: m.pipe([(0.3, s * 0.12, 0.215), (0.42, s * 0.13, 0.225), (0.445, s * 0.12, 0.29), (0.42, s * 0.115, 0.375), (0.36, s * 0.115, 0.36)], 0.012, "chrome", 6, 2))
    for z, a in ((0.24, 0.435), (0.35, 0.435)):
        bar(m, (a, -0.125, z), (a, 0.125, z), 0.011, "chrome", seg=6)
    # The back: an amber tray with a can and a rope in it, over a bumper.
    m.box((0.2, 0.3, 0.03), (-0.32, 0, 0.32), mat="paint_dark")
    for a, b, wide, deep in ((-0.235, 0, 0.02, 0.32), (-0.415, 0, 0.02, 0.32), (-0.325, 0.15, 0.2, 0.02), (-0.325, -0.15, 0.2, 0.02)):
        m.box((wide, deep, 0.075), (a, b, 0.352), mat="paint")
    m.box((0.1, 0.13, 0.07), (-0.325, 0.065, 0.36), mat="olive", bevel=0.01)
    m.box((0.104, 0.016, 0.074), (-0.325, 0.065, 0.36), mat="leather", bevel=0.003)
    for i in range(2):
        m.ring(0.036, 0.012, (-0.325, -0.07, 0.345 + i * 0.02), mat="rope", sides=5, seg=12)
    both(lambda s: m.box((0.014, 0.05, 0.028), (-0.428, s * 0.115, 0.35), mat="glow_red", bevel=0.004))
    both(lambda s: m.pipe([(-0.3, s * 0.1, 0.22), (-0.42, s * 0.12, 0.22), (-0.45, s * 0.1, 0.25)], 0.012, "chrome", 6, 2))
    bar(m, (-0.45, -0.17, 0.255), (-0.45, 0.17, 0.255), 0.016, "chrome", seg=8)
    m.box((0.05, 0.12, 0.05), (-0.36, 0, 0.27), mat="steel_dark")


# ---- And the rest ----

def cushion(corner, wide, deep):
    """Points round a rectangle with round corners, evenly spread, each with the way that's outwards from there."""
    out = []
    straight = [(wide - corner) * 2, (deep - corner) * 2]
    bend = math.pi / 2 * corner
    around = 2 * sum(straight) + 4 * bend
    count = 56
    for i in range(count):
        far = around * i / count
        for side in range(4):
            a = math.radians(side * 90)
            long = straight[1 - side % 2]
            out_x, out_y = math.cos(a), math.sin(a)
            reach = wide if side % 2 == 0 else deep
            if far < long:
                t = far - long / 2
                out.append((out_x * reach - out_y * t, out_y * reach + out_x * t, out_x, out_y))
                break
            far -= long
            if far < bend:
                b = a + far / corner
                cx, cy = (wide - corner) * (1 if side in (0, 3) else -1), (deep - corner) * (1 if side in (0, 1) else -1)
                out.append((cx + math.cos(b) * corner, cy + math.sin(b) * corner, math.cos(b), math.sin(b)))
                break
            far -= bend
    return out


@model("chassis_hover_skirt")
def hover_skirt(m):
    # A fat black cushion in lobes, a deck with an amber edge, and two fans in hoops behind.
    around = cushion(0.15, 0.37, 0.315)
    fat = [(-0.05, 0.215), (0.0, 0.22), (0.05, 0.2), (0.082, 0.155), (0.092, 0.1), (0.078, 0.045), (0.045, 0.008), (-0.01, 0.0), (-0.05, 0.02)]
    rings = []
    for i, (x, y, ox, oy) in enumerate(around):
        full = (0.72, 0.95, 1.0, 0.95)[i % 4]
        rings.append([(x + ox * (a * full if a > 0 else a), y + oy * (a * full if a > 0 else a), 0.11 + (z - 0.11) * (0.94 + 0.06 * full if z > 0.11 else 1)) for a, z in fat])
    loft(m, rings, "rubber", around=True)
    # Straps in the creases, from the deck down.
    for i in range(0, 56, 4):
        x, y, ox, oy = around[i]
        m.pipe([(x + ox * a, y + oy * a, z) for a, z in ((0.0, 0.228), (0.045, 0.2), (0.068, 0.15), (0.074, 0.09))], 0.008, "steel_dark", 5, 1)
    edge = [[(x + ox * a, y + oy * a, z) for a, z in ((-0.045, 0.2), (0.02, 0.2), (0.03, 0.225), (0.02, 0.25), (-0.045, 0.25))] for x, y, ox, oy in around]
    loft(m, edge, "paint", around=True)
    studs(m, [(x + ox * -0.012, y + oy * -0.012, 0.249) for x, y, ox, oy in around[2::4]], 0.011)
    m.slab([(x - ox * 0.03, y - oy * 0.03) for x, y, ox, oy in around], 0.05, (0, 0, 0.215), mat="steel", bevel=0)
    # The deck.
    m.box((0.44, 0.42, 0.06), (0.03, 0, 0.27), mat="steel", taper=(0.88, 0.88))
    m.lathe([(0, 0), (0.205, 0), (0.19, 0.045), (0, 0.045)], (0, 0, 0.295), mat="steel_dark", bevel=0.005)
    disc(m, 0.38, 0.18)
    m.joint("top", (0, 0, 0.38))
    m.vents((0.2, 0.06), 3, (0.292, 0, 0.243), (0, -90, 0), mat="dark", frame="steel_dark")
    both(lambda s: lamp(m, (0.345, s * 0.17, 0.27), 0.026))
    both(lambda s: m.box((0.06, 0.03, 0.03), (0.325, s * 0.17, 0.248), mat="steel_dark"))
    both(lambda s: m.box((0.2, 0.05, 0.03), (0, s * 0.25, 0.247), mat="steel_dark"))
    both(lambda s: studs(m, [(x, s * 0.25, 0.262) for x in (-0.07, 0, 0.07)], 0.01))
    m.box((0.1, 0.22, 0.09), (-0.27, 0, 0.275), mat="steel_dark", taper=(0.85, 0.9))
    m.vents((0.17, 0.05), 3, (-0.322, 0, 0.275), (0, 5, 180), mat="dark")
    both(lambda s: m.box((0.012, 0.05, 0.026), (-0.402, s * 0.09, 0.225), mat="glow_red", bevel=0.004))

    def fan(s):
        x, y, z, r = -0.405, s * 0.215, 0.425, 0.135
        hoop = [(r - 0.022, -0.04), (r - 0.006, -0.045), (r, -0.03), (r, 0.03), (r - 0.004, 0.04), (r - 0.022, 0.034)]
        turns = [math.tau * i / 22 for i in range(22)]
        loft(m, [[(x + b, y + math.cos(a) * c, z + math.sin(a) * c) for c, b in hoop] for a in turns], "steel", around=True)
        m.ring(r - 0.004, 0.012, (x + 0.038, y, z), axis="x", mat="paint", sides=5, seg=22)
        m.ring(r - 0.004, 0.01, (x - 0.042, y, z), axis="x", mat="paint", sides=5, seg=22)
        # What holds it up: a foot, and a cross behind the blades with the motor on it.
        m.box((0.07, 0.11, 0.07), (x + 0.005, y, 0.27), mat="steel_dark", taper=(0.8, 0.75))
        for a in (45, 135):
            c, d = math.cos(math.radians(a)) * (r - 0.01), math.sin(math.radians(a)) * (r - 0.01)
            bar(m, (x - 0.03, y - c, z - d), (x - 0.03, y + c, z + d), 0.0085, "steel_dark", seg=6)
        m.cyl(0.032, 0.05, (x - 0.025, y, z), axis="x", mat="iron", seg=12)
        blades = m.part("fan_" + ("left" if s > 0 else "right"), (x + 0.015, y, z))
        blades.spins("x", 2.5 * s)
        blades.lathe([(0, -0.018), (0.032, -0.018), (0.032, 0.004), (0.018, 0.026), (0, 0.032)], axis="x", mat="paint", seg=12)
        for i in range(5):
            a = 72 * i
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
            blades.box((0.009, 0.036, 0.088), (0, -d * 0.07, c * 0.07), (a, 0, 0), mat="gunmetal", bevel=0.002, taper=(1, 1.35), shift=(0, 0.01))
    both(fan)
    m.pipe([(-0.3, 0.1, 0.27), (-0.34, 0.14, 0.31), (-0.385, 0.16, 0.3)], 0.011)
    m.pipe([(-0.3, -0.1, 0.27), (-0.34, -0.14, 0.31), (-0.385, -0.16, 0.3)], 0.011)


@model("chassis_spider")
def spider(m):
    # A disc with an engine hung under it, and eight legs that take turns, four and four.
    hips = m.part("hips", (0, 0, 0.33))
    hips.bobs(0.008)
    hips.lathe([(0, -0.045), (0.12, -0.045), (0.165, -0.01), (0.175, 0.025), (0.165, 0.055), (0, 0.055)], mat="steel_dark", bevel=0.005)
    disc(hips, 0.11, 0.2, 0.05)
    m.joint("top", (0, 0, 0.11), on=hips)
    hips.ball(0.095, (-0.03, 0, -0.06), mat="iron", squash=(1.25, 1, 0.75), seg=16)
    hips.cyl(0.055, 0.05, (-0.03, 0, -0.125), mat="steel_dark")
    hips.vents((0.08, 0.05), 3, (-0.145, 0, -0.06), (0, 0, 180), mat="dark")
    both(lambda s: hips.pipe([(-0.08, s * 0.05, -0.1), (-0.14, s * 0.08, -0.07), (-0.13, s * 0.09, -0.01)], 0.011, "copper", 6, 3))
    # A face, with too many eyes.
    hips.box((0.07, 0.13, 0.075), (0.12, 0, -0.045), (0, 14, 0), mat="steel", taper=(0.85, 0.9))
    for y, z, r in ((0.024, -0.035, 0.02), (0.056, -0.03, 0.013), (0.02, -0.07, 0.011), (0.046, -0.066, 0.009)):
        both(lambda s: hips.cyl(r, 0.02, (0.155, s * y, z), axis="x", mat="dark", seg=8, bevel=0))
        both(lambda s: hips.lathe([(r * 0.8, 0), (r * 0.6, r * 0.35), (0, r * 0.5)], (0.164, s * y, z), axis="x", mat="glow_amber", seg=8))

    def leg(i, s):
        yaw = s * (27, 66, 108, 150)[i]
        phase = 0.0 if (i % 2 == 0) == (s > 0) else 0.5
        name = "%d_%s" % (i, "left" if s > 0 else "right")
        a = math.radians(yaw)
        hip = hips.part("hip_" + name, (math.cos(a) * 0.15, math.sin(a) * 0.15, -0.01), (0, 0, yaw))
        hip.ball(0.04, mat="steel_dark", seg=8)
        # Down and out, and then up to a high knee.
        strut(hip, (0, 0, 0), (0.075, 0, -0.045), (0.045, 0.045), "steel", (0.9, 0.9))
        hip.cyl(0.03, 0.056, (0.078, 0, -0.045), axis="y", mat="steel_dark", seg=10)
        strut(hip, (0.078, 0, -0.045), (0.178, 0, 0.065), (0.038, 0.045), "steel", (0.95, 0.9))
        both(lambda t: bar(hip, (0.06, t * 0.018, -0.005), (0.142, t * 0.018, 0.063), 0.007, "chrome", seg=6))
        knee = hip.part("knee_" + name, (0.182, 0, 0.07))
        knee.cyl(0.033, 0.06, axis="y", mat="steel_dark", seg=12)
        # An amber guard over the knee, and a long shin down to a point.
        knee.hull([(x, w * t, z) for t in (-1, 1) for x, w, z in ((-0.035, 0.026, 0.03), (0.012, 0.032, 0.045), (0.05, 0.034, 0.02), (0.074, 0.03, -0.1), (0.045, 0.034, -0.1), (0.0, 0.036, -0.01))], mat="paint", bevel=0.008)
        studs(knee, [(0.055, 0, 0.0), (0.072, 0, -0.078)], 0.01, (1, 0, 0.2))
        strut(knee, (0.02, 0, -0.03), (0.062, 0, -0.2), (0.036, 0.036), "steel_dark", (0.9, 0.9))
        knee.cyl(0.026, 0.05, (0.062, 0, -0.195), axis="y", mat="steel", seg=10)
        knee.hull([(x, w * t, z) for t in (-1, 1) for x, w, z in ((0.035, 0.024, -0.185), (0.095, 0.022, -0.19), (0.1, 0.022, -0.26), (0.05, 0.022, -0.255), (0.092, 0.007, -0.389), (0.076, 0.007, -0.389))], mat="steel", bevel=0.004)
        hip.swings("z", s * (13, 10, 10, 13)[i], phase)
        hip.swings("y", -15, phase + 0.75, "lift")
        knee.swings("y", 9, phase + 0.75, "lift")
    for i in range(4):
        both(lambda s: leg(i, s))


@model("chassis_lads")
def lads(m):
    # Five men in dungarees and flat caps, under a steel plate. None of them is in step.
    load = m.part("load", (0, 0, 0.56))
    load.bobs(0.006)
    load.lathe([(0, 0), (0.33, 0), (0.352, 0.012), (0.352, 0.03), (0.335, 0.042), (0.19, 0.048), (0, 0.048)], mat="steel", seg=32)
    load.ring(0.3, 0.007, (0, 0, 0.0435), mat="steel_dark", sides=4, seg=32, squash=0.7)
    load.ring(0.24, 0.014, (0, 0, 0.0), mat="steel_dark", sides=4, seg=20)
    studs(load, [q for q, _ in ring_of(14, 0.322, 11.25, 0.0425)], 0.011)
    disc(load, 0.075, 0.18, 0.03)
    m.joint("top", (0, 0, 0.075), on=load)

    def lad(i, x, y, cap, hair, belly, droop, boots, turn):
        phase = i * 0.2 + (0.1 if i % 2 else 0)
        man = m.part("man_%d" % i, (x, y, 0.2), (0, 0, turn))
        man.bobs(0.007, phase)
        # Dungarees up to the chest, with a bib, and braces that cross at the back.
        egg = lambda z, x, deep, wide: [(x + math.cos(math.tau * k / 10) * deep, math.sin(math.tau * k / 10) * wide, z) for k in range(10)]
        out = belly * 0.012
        loft(man, [egg(-0.034, 0, 0.035, 0.045), egg(-0.012, 0, 0.052, 0.062), egg(0.03, out, 0.054 + out * 0.5, 0.062), egg(0.066, out * 1.3, 0.055 + out * 0.6, 0.064), egg(0.094, out * 0.5, 0.052, 0.064)], "cloth_blue")
        loft(man, [egg(0.08, 0, 0.049, 0.06), egg(0.115, 0, 0.052, 0.067), egg(0.148, -0.002, 0.045, 0.068), egg(0.17, -0.002, 0.026, 0.034), egg(0.19, 0, 0.024, 0.026)], "skin")
        man.hull([(0.04, t * 0.038, 0.07) for t in (-1, 1)] + [(0.06 + out, t * 0.036, 0.075) for t in (-1, 1)] + [(0.036, t * 0.03, 0.14) for t in (-1, 1)] + [(0.055, t * 0.028, 0.138) for t in (-1, 1)], mat="cloth_blue", bevel=0)
        for t in (-1, 1):
            man.pipe([(0.05, t * 0.024, 0.134), (0.026, t * 0.036, 0.164), (-0.02, t * 0.034, 0.168), (-0.052, 0, 0.115), (-0.056, -t * 0.026, 0.07)], 0.009, "cloth_blue", 4, 1)
            man.lathe([(0.009, 0), (0.008, 0.005), (0, 0.006)], (0.054, t * 0.022, 0.127), axis="x", mat="brass", seg=6)
        # A round head, a nose, ears, a moustache and a cap.
        head = man.part("head_%d" % i, (0, 0, 0.17))
        head.sways("z", 5, 3.1 + i * 0.53, i * 0.23)
        def face(p):
            p.ball(0.056, (0.006, 0, 0.05), mat="skin", squash=(1, 0.98, 1), seg=12)
            p.ball(0.0165, (0.066, 0, 0.046), mat="skin", squash=(1, 1.05, 0.95), seg=6)
            for t in (-1, 1):
                p.lathe([(0.0085, 0), (0.007, 0.004), (0, 0.006)], (0.0545, t * 0.021, 0.064), axis=(1, t * 0.35, 0.1), mat="black", seg=6)
                p.box((0.012, 0.024, 0.008), (0.055, t * 0.022, 0.0775), (t * 16, 0, t * 20), mat=hair, bevel=0)
                p.lathe([(0.012, -0.004), (0.015, 0.004), (0, 0.009)], (0.0, t * 0.055, 0.046), axis=(-0.4, t, 0), mat="skin", seg=7)
                p.pipe([(0.063, -t * 0.002, 0.03), (0.062, t * 0.024, 0.028), (0.043, t * 0.051, 0.024 - droop)], 0.0165, hair, 6, 2, r2=0.005)
            p.ball(0.0535, (-0.01, 0, 0.056), mat=hair, squash=(0.98, 1.02, 0.92), seg=10)
            p.lathe([(0.05, 0), (0.063, 0.006), (0.064, 0.016), (0.045, 0.031), (0, 0.036)], (-0.003, 0, 0.081), (0, 5, 0), mat=cap, seg=12)
            p.hull([(0.02, t * 0.05, 0.081) for t in (-1, 1)] + [(0.07, t * 0.036, 0.081) for t in (-1, 1)] + [(0.09, t * 0.014, 0.079) for t in (-1, 1)] + [(0.03, t * 0.045, 0.094) for t in (-1, 1)] + [(0.07, t * 0.03, 0.09) for t in (-1, 1)], mat=cap, bevel=0)
        head._placed(face, Matrix.Scale(1.17, 4))

        def side(t):
            # Arms straight up, with the plate on the palms.
            man.pipe([(-0.003, t * 0.045, 0.135), (-0.004, t * 0.078, 0.15), (-0.006, t * 0.097, 0.21), (0.002, t * 0.094, 0.27), (0.0, t * 0.074, 0.342)], 0.027, "skin", 6, 2, r2=0.015)
            man.box((0.052, 0.036, 0.02), (0.006, t * 0.074, 0.351), mat="skin", bevel=0)
            who = "%d_%s" % (i, "left" if t > 0 else "right")
            hip = man.part("hip_" + who, (0, t * 0.03, 0.0))
            bar(hip, (0, 0, 0.005), (0.0065, 0, -0.095), 0.034, "cloth_blue", 0.027, 8)
            knee = hip.part("knee_" + who, (0.006, 0, -0.082))
            bar(knee, (0, 0, 0.012), (-0.008, 0, -0.085), 0.0265, "cloth_blue", 0.029, 8)
            foot = knee.part("foot_" + who, (-0.006, 0, -0.085))
            foot.hull([(a, b * k, c) for k in (-1, 1) for a, b, c in ((-0.03, 0.02, -0.033), (0.055, 0.021, -0.033), (0.062, 0.016, -0.02), (0.045, 0.018, -0.006), (0.015, 0.02, 0.012), (-0.028, 0.02, 0.012))], mat=boots, bevel=0)
            foot.box((0.098, 0.046, 0.009), (0.014, 0, -0.0285), mat="black", bevel=0)
            stride(hip, knee, foot, phase + (0.0 if t > 0 else 0.5), by=25, lift=42)
        both(side)
    lad(0, 0.29, 0.0, "leather", "wood_dark", 1.0, 0.012, "leather", 0)
    lad(1, 0.09, 0.27, "iron", "mane", 0.0, -0.012, "wood_dark", 4)
    lad(2, 0.09, -0.27, "canvas", "black", 0.4, 0.02, "leather", -4)
    lad(3, -0.235, 0.17, "wood_dark", "stone", 0.8, 0.016, "wood_dark", 3)
    lad(4, -0.235, -0.17, "slate", "wood_dark", 0.2, 0.0, "leather", -3)
