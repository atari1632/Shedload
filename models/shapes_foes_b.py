"""Enemies, the second half."""
import math
import random

from mathutils import Vector

from kit import both, model, ring_of, stride


# ---- Shapes that only these need ----

def sheet(p, grid, thick, mat, bevel=0.0, open_back=False):
    """A bent plate. `grid` is rows of points on its outside, and `thick` goes inwards from them. Facing it from outside,
    each row runs to the right if the next row is below it. `open_back` leaves out its inside, where nobody can see it."""
    rows, columns = len(grid), len(grid[0])
    grid = [[Vector(v) for v in row] for row in grid]
    inside = []
    for i in range(rows):
        for j in range(columns):
            along = grid[i][min(j + 1, columns - 1)] - grid[i][max(j - 1, 0)]
            across = grid[min(i + 1, rows - 1)][j] - grid[max(i - 1, 0)][j]
            inside.append(grid[i][j] - along.cross(across).normalized() * thick)
    n = rows * columns
    points = [v for row in grid for v in row] + inside
    faces, rim = [], []
    for i in range(rows - 1):
        for j in range(columns - 1):
            a = i * columns + j
            faces.append((a, a + 1, a + 1 + columns, a + columns))
            if not open_back:
                faces.append((n + a + columns, n + a + 1 + columns, n + a + 1, n + a))
    for i in range(rows - 1):
        rim += [((i + 1) * columns, i * columns), ((i + 1) * columns - 1, (i + 2) * columns - 1)]
    for j in range(columns - 1):
        rim += [(j, j + 1), ((rows - 1) * columns + j + 1, (rows - 1) * columns + j)]
    faces += [(v, u, n + u, n + v) for u, v in rim]
    return p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, bevel)


def arc(p, profile, a0, a1, thick, at=(0, 0, 0), mat="steel", steps=8, bevel=0.006, axis="z"):
    """Part of the wall of a drum, from angle a0 to a1. `profile` is (radius, height), from the bottom up."""
    x0, y0, z0 = at
    grid = []
    for r, z in profile:
        row = []
        for j in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * j / steps)
            c, s = math.cos(a) * r, math.sin(a) * r
            row.append((x0 + c, y0 + s, z0 + z) if axis == "z" else (x0 + s, y0 + z, z0 + c))
        grid.append(row)
    return sheet(p, grid, thick, mat, bevel)


class Spine:
    """A body that runs along a curve, for things that are alive. Each station on it is (x, z, half its width, half its
    height). `t` counts along the stations, and angle 0 is its left side, 90 its back and 270 its belly."""

    def __init__(self, stations):
        self.stations = stations

    def at(self, t):
        s = self.stations
        i = max(0, min(int(t), len(s) - 2))
        f = t - i
        a, b, c, d = s[max(i - 1, 0)], s[i], s[i + 1], s[min(i + 2, len(s) - 1)]
        return [0.5 * (2 * q + (r - o) * f + (2 * o - 5 * q + 4 * r - u) * f * f + (3 * q - o - 3 * r + u) * f ** 3) for o, q, r, u in zip(a, b, c, d)]

    def spot(self, t, angle, grow=0.0):
        x, z, wide, high = self.at(t)
        end = len(self.stations) - 1
        a, b = self.at(max(t - 0.05, 0)), self.at(min(t + 0.05, end))
        way = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized()
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        return Vector((x - way.z * s * (high + grow), c * (wide + grow), z + way.x * s * (high + grow)))

    def fill(self, p, mat, seg=22, steps=3):
        end = len(self.stations) - 1
        count = end * steps
        first, last = self.at(0), self.at(end)
        points = [self.spot(i / steps, 360 * j / seg) for i in range(count + 1) for j in range(seg)]
        points += [Vector((first[0], 0, first[1])), Vector((last[0], 0, last[1]))]
        faces = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(count) for j in range(seg)]
        faces += [(len(points) - 2, (j + 1) % seg, j) for j in range(seg)]
        faces += [(len(points) - 1, count * seg + j, count * seg + (j + 1) % seg) for j in range(seg)]
        return p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)

    def plate(self, p, t0, t1, a0, a1, mat, grow=0.012, thick=0.03, steps=6, across=8, bevel=0.0):
        """A plate that lies on it. The angles can be functions of how far along the plate it is, from 0 to 1."""
        def angle(a, f):
            return a(f) if callable(a) else a
        grid = []
        for i in range(steps + 1):
            f = i / steps
            low, high = angle(a0, f), angle(a1, f)
            grid.append([self.spot(t0 + (t1 - t0) * f, low + (high - low) * j / across, grow) for j in range(across + 1)])
        return sheet(p, grid, thick, mat, bevel, True)

    def strap(self, p, t, r, mat, grow=0.0, a0=0, a1=360, count=20):
        """A band round it."""
        whole = a1 - a0 >= 360
        spots = [self.spot(t, a0 + (a1 - a0) * i / count, grow) for i in range(count if whole else count + 1)]
        return p.pipe(spots, r, mat, 6, smooth=1, closed=whole)


def oval(p, profile, at, squash, mat, seg=20, turn=(0, 0, 0)):
    """Like a lathe, but longer one way than the other."""
    return p._shaped(profile, seg, at, turn, mat, squash)


def painted_ring(p, r, wide, at, axis="x", mat="white", seg=22):
    """A ring that lies flat on whatever it's painted on."""
    return p.lathe([(r, 0), (r, 0.005), (r - wide, 0.005), (r - wide, 0)], at, axis=axis, mat=mat, seg=seg)


def studs(p, points, r=0.011, axis="z", mat="steel"):
    """Rivets with fewer corners than the kit's, for where there are a lot of them."""
    for at in points:
        p.lathe([(r, 0), (r * 0.74, r * 0.5), (0, r * 0.68)], at, axis=axis, mat=mat, seg=6)


def eye(p, at, r, axis="x", rim="steel_dark", glow="glow_red", deep=None):
    """A lamp that looks at you, in a rim."""
    deep = deep or r * 0.8
    way = Vector({"x": (1, 0, 0), "-y": (0, -1, 0), "y": (0, 1, 0)}[axis] if isinstance(axis, str) else axis).normalized()
    at = Vector(at)
    p.cyl(r * 1.35, deep, at, axis=way, mat=rim, seg=16)
    p.ring(r * 1.15, r * 0.24, at + way * deep * 0.5, axis=way, mat="steel", seg=16, sides=6)
    p.dome(r, at + way * deep * 0.42, axis=way, mat=glow, squash=(1, 1, 0.55), seg=14)


def tyre(p, r, wide, out, hub="rust", lugs=10):
    """A lorry's wheel, lighter than the kit's."""
    p.lathe([(r * 0.55, -wide / 2), (r * 0.84, -wide / 2), (r * 0.95, -wide * 0.34), (r * 0.95, wide * 0.34), (r * 0.84, wide / 2), (r * 0.55, wide / 2)], axis="y", mat="rubber", seg=16)
    for i in range(lugs):
        a = math.tau * i / lugs
        p.box((r * 0.12, wide * 0.9, r * 0.24), (math.cos(a) * r * 0.94, 0, -math.sin(a) * r * 0.94), (0, math.degrees(a), 0), "rubber", 0)
    p.cyl(r * 0.57, wide * 0.7, axis="y", mat="dark", seg=14, bevel=0)
    p.lathe([(r * 0.6, 0), (r * 0.6, wide * 0.1), (r * 0.5, wide * 0.12), (r * 0.42, wide * 0.02), (0, wide * 0.02)], (0, out * wide * 0.37, 0), axis="y" if out > 0 else "-y", mat=hub, seg=14)
    p.cyl(r * 0.2, wide * 0.22, (0, out * wide * 0.44, 0), axis="y", mat="iron", seg=6)
    for (x, z, _), _a in ring_of(5, r * 0.33):
        p.cyl(r * 0.055, wide * 0.1, (x, out * wide * 0.42, z), axis="y", mat="steel", seg=5, bevel=0)


def scuttle(hip, knee, angle, phase, by=16, lift=16, fold=0):
    """Makes a leg that sticks out sideways walk. Its hip is turned to `angle`, so that it goes out along its own X. It
    swings round to the front with its foot up, and back with its foot down."""
    side = math.sin(math.radians(angle))
    hip.swings("z", by if side > 0 else -by, phase)
    hip.swings("y", -lift, phase + 0.75, "lift")
    if fold:
        knee.swings("y", fold, phase + 0.75, "lift")


# ---- Small and quick ----

@model("foe_mite")
def mite(m):
    # A wind-up beetle: two wing cases, big jaws, and a key in its back.
    body = m.part("body", (0, 0, 0.105))
    body.bobs(0.008)
    oval(body, [(0, -0.055), (0.07, -0.045), (0.105, -0.012), (0.112, 0.006), (0, 0.006)], (-0.045, 0, 0), (1.18, 0.86, 1), "rust_dark", 14)
    oval(body, [(0.1, -0.012), (0.118, -0.01), (0.123, 0.0), (0.118, 0.01), (0.1, 0.012)], (-0.045, 0, 0), (1.18, 0.86, 1), "iron", 18)
    both(lambda s: body.dome(0.108, (-0.045, s * 0.013, 0.002), (s * 12, 0, 0), "rust", (1.2, 0.82, 0.9), 15))
    body.pipe([(-0.045 + math.cos(a) * 0.128, 0, 0.006 + math.sin(a) * 0.0935) for a in (0.35, 0.8, 1.2, 1.57, 1.95, 2.35, 2.8, 3.1)], 0.007, "rust_dark", 4, 1)
    for a in (28, 58):      # Ridges along the wing cases.
        both(lambda s: body.pipe([(-0.045 + math.cos(b) * 0.128, s * (0.013 + math.sin(b) * 0.0885 * math.cos(math.radians(a))), 0.004 + math.sin(b) * 0.098 * math.sin(math.radians(a))) for b in (0.45, 0.85, 1.25, 1.65, 2.05, 2.45, 2.8)], 0.0062, "rust_dark", 4, 1))
    # The neck, and a head that's mostly eyes and jaws.
    body.ball(0.078, (0.068, 0, 0.012), mat="rust_dark", squash=(0.62, 1, 0.82), seg=13)
    body.ball(0.062, (0.118, 0, 0.002), mat="rust", squash=(0.95, 1.08, 0.86), seg=13)

    def face(s):
        body.cyl(0.031, 0.02, (0.142, s * 0.044, 0.026), axis=(0.75, s * 0.6, 0.35), mat="iron", seg=11, bevel=0)
        body.ball(0.027, (0.149, s * 0.049, 0.03), mat="white", seg=10)
        body.ball(0.0165, (0.1625, s * 0.0545, 0.0335), mat="glow_red", seg=8)
        body.dome(0.0305, (0.147, s * 0.048, 0.031), (s * 30, 24, 0), "rust_dark", seg=10)
        jaw = body.part("jaw_" + ("left" if s > 0 else "right"), (0.152, s * 0.032, -0.022))
        jaw.sways("z", 9 * s, 0.9)
        jaw.ball(0.021, mat="iron", seg=7)
        jaw.pipe([(0, 0, 0), (0.038, s * 0.03, -0.004), (0.082, s * 0.022, -0.006), (0.098, -s * 0.014, -0.006)], 0.0185, "rust", 7, 2, r2=0.007)
        for x, y in ((0.052, 0.008), (0.078, 0.002)):
            jaw.rod((x, s * (y + 0.01), -0.004), (x + 0.004, s * (y - 0.02), -0.004), 0.009, "bone", r2=0.001, seg=6)
        feeler = body.part("feeler_" + ("left" if s > 0 else "right"), (0.15, s * 0.024, 0.05))
        feeler.sways("y", 8, 0.7, 0.2 if s > 0 else 0.6)
        feeler.pipe([(0, 0, 0), (0.03, s * 0.012, 0.04), (0.07, s * 0.04, 0.05), (0.095, s * 0.06, 0.036)], 0.0055, "iron", 5, 2)
        feeler.ball(0.01, (0.095, s * 0.06, 0.036), mat="iron", seg=6)
        for i, angle in enumerate((48, 90, 134)):
            hip = body.part("hip_%d%s" % (i, "l" if s > 0 else "r"), ((0.055, -0.03, -0.115)[i], s * 0.062, -0.025), (0, 0, s * angle))
            hip.ball(0.018, mat="iron", seg=6)
            hip.rod((0, 0, 0), (0.055, 0, 0.028), 0.0125, "rust_dark", seg=7)
            knee = hip.part("knee_%d%s" % (i, "l" if s > 0 else "r"), (0.055, 0, 0.028))
            knee.ball(0.018, mat="iron", seg=6)
            knee.rod((0, 0, 0), (0.034, 0, -0.082), 0.0135, "rust", r2=0.007, seg=7)
            knee.rod((0.031, 0, -0.078), (0.056, 0, -0.104), 0.0085, "iron", r2=0.004, seg=6)
            scuttle(hip, knee, s * angle, 0.5 * ((i + (s > 0)) % 2), 20, 16)
    both(face)
    # The key.
    body.lathe([(0, 0), (0.034, 0), (0.03, 0.014), (0.017, 0.02), (0, 0.02)], (-0.05, 0, 0.09), mat="brass", seg=14)
    key = body.part("key", (-0.05, 0, 0.1))
    key.spins("z", 0.45)
    key.cyl(0.012, 0.11, (0, 0, 0.055), mat="steel", seg=10)
    key.cyl(0.018, 0.012, (0, 0, 0.068), mat="steel", seg=10)
    key.box((0.02, 0.05, 0.036), (0, 0, 0.115), mat="steel")
    both(lambda s: key.ring(0.034, 0.0145, (0, s * 0.048, 0.132), axis="x", mat="steel", seg=13, sides=6, squash=0.8))
    m.joint("muzzle", (0.24, 0, 0), on=body)


@model("foe_mine_crab")
def mine_crab(m):
    # A naval mine, horns and all, on six crab's legs. It has one eye, and it isn't pleased.
    r = 0.225
    mine = m.part("mine", (0, 0, 0.44))
    mine.bobs(0.02)
    mine.dome(r, mat="rust", seg=26)
    mine.dome(r, axis="-z", mat="rust_dark", seg=26)
    mine.lathe([(r * 0.9, -0.016), (r + 0.02, -0.016), (r + 0.02, 0.016), (r * 0.9, 0.016)], mat="iron", seg=26, bevel=0.005)
    studs(mine, [p for p, _ in ring_of(16, r + 0.009, 12, 0.015)], 0.0115)
    for a in (45, 135):
        w = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        mine.pipe([w * math.cos(b) * (r + 0.001) + Vector((0, 0, math.sin(b) * (r + 0.001))) for b in (i * math.pi / 12 for i in range(13))], 0.006, "rust_dark", 5, 1)
    # A patch somebody welded on, and the plate its number was on.
    grid = [[Vector((math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e)))) * (r + 0.008) for a in range(-122, -56, 11)] for e in (12, 22, 32, 40)]
    sheet(mine, grid, 0.02, "iron", 0.004)
    studs(mine, [grid[i][j] for i in (0, 3) for j in (0, 5)], 0.012, (-0.05, -0.85, 0.4))

    def horn(angle, up, long=0.095):
        a, b = math.radians(angle), math.radians(up)
        way = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
        mine.cyl(0.045, 0.03, way * (r + 0.006), axis=way, mat="iron", seg=6)
        mine.rod(way * r, way * (r + long), 0.028, "rust", r2=0.014, seg=9)
        mine.ball(0.019, way * (r + long), mat="steel", seg=6)
    horn(0, 90, 0.1)
    for a in (0, 60, 120, 180, 240, 300):
        horn(a, 45)
    for a in (-52, 52, 128, 180, 232):
        horn(a, 3 if a != 180 else -12, 0.075)
    # The eye, under a scowl.
    look = Vector((0.97, 0, -0.24))
    mine.cyl(0.082, 0.07, look * (r - 0.012), axis=look, mat="gunmetal", seg=18)
    eye(mine, look * (r + 0.024), 0.056, look)
    mine.ball(0.021, look * (r + 0.066), mat="black", squash=(0.7, 0.6, 1.15), seg=8)
    both(lambda s: mine.hull([(r - 0.03, 0, 0.015), (r - 0.03, s * 0.1, 0.045), (r - 0.03, 0, 0.06), (r - 0.05, s * 0.1, 0.075), (r + 0.068, 0, 0.0), (r + 0.04, s * 0.088, 0.036), (r + 0.068, 0, 0.026), (r + 0.04, s * 0.088, 0.06)], mat="rust", bevel=0.005))
    # What the legs hang off.
    mine.lathe([(0, -0.245), (0.1, -0.245), (0.155, -0.205), (0.155, -0.16), (0.12, -0.13), (0, -0.13)], mat="gunmetal", seg=12, bevel=0.006)

    def claw(s):
        arm = mine.part("claw_" + ("left" if s > 0 else "right"), (0.135, s * 0.055, -0.195))
        arm.sways("z", 7 * s, 1.7, 0.0 if s > 0 else 0.4)
        arm.ball(0.024, mat="iron", seg=10)
        arm.rod((0, 0, 0), (0.07, s * 0.022, -0.02), 0.016, "steel_dark", seg=8)
        arm.ball(0.026, (0.075, s * 0.023, -0.022), mat="iron", seg=10)
        arm.pipe([(0.075, s * 0.03, -0.022), (0.115, s * 0.058, -0.022), (0.155, s * 0.036, -0.026)], 0.015, "steel", 6, 3, r2=0.004)
        arm.pipe([(0.075, s * 0.016, -0.022), (0.115, -s * 0.006, -0.026), (0.15, s * 0.02, -0.03)], 0.013, "steel", 6, 3, r2=0.004)
    both(claw)
    for i, a in enumerate((36, 90, 144, -144, -90, -36)):
        w = math.radians(a)
        hip = mine.part("hip_%d" % i, (math.cos(w) * 0.135, math.sin(w) * 0.135, -0.185), (0, 0, a))
        hip.ball(0.04, mat="iron", seg=8)
        hip.beam((0.01, 0, 0), (0.14, 0, 0.062), (0.05, 0.044), "gunmetal")
        hip.rod((0.02, 0, 0.036), (0.12, 0, 0.09), 0.011, "chrome")
        knee = hip.part("knee_%d" % i, (0.14, 0, 0.062))
        knee.cyl(0.036, 0.074, axis="y", mat="iron", seg=10)
        # The shin is a claw of its own: fat at the top, and curling in to a point.
        shin = Spine([(-0.028, 0.038, 0.014, 0.012), (0.012, 0.04, 0.034, 0.03), (0.066, 0.008, 0.04, 0.036), (0.112, -0.072, 0.034, 0.03), (0.13, -0.17, 0.022, 0.02), (0.126, -0.262, 0.012, 0.011)])
        shin.fill(knee, "rust", 10, 2)
        knee.rod((0.1265, 0, -0.25), (0.118, 0, -0.317), 0.0135, "steel_dark", r2=0.003, seg=8)
        shin.strap(knee, 2.5, 0.0065, "rust_dark", 0.001, count=8)
        scuttle(hip, knee, a, 0.5 * (i % 2), 15, 14, -8)
    # The end of the chain it used to be on.
    tail = mine.part("chain", (-0.222, 0, 0.105))
    tail.sways("y", 9, 1.9)
    tail.ring(0.02, 0.007, (-0.012, 0, 0), axis="y", mat="iron", seg=12, sides=6)
    tail.chain([(-0.02, 0, -0.006), (-0.05, 0, -0.14)], 0.062, "iron")
    m.joint("muzzle", (0, 0, 0), on=mine)


# ---- A long way up ----

@model("foe_sniper_stilt")
def sniper_stilt(m):
    # A rusty hut on six legs like bent coat hangers, with a rifle that's longer than the hut.
    cab = m.part("cab", (0, 0, 0.83))
    cab.bobs(0.018)
    cab.lathe([(0, -0.05), (0.075, -0.05), (0.125, -0.02), (0.125, 0.015), (0, 0.015)], mat="gunmetal", seg=12, bevel=0.005)
    cab.box((0.27, 0.25, 0.03), (-0.01, 0, 0.026), mat="rust_dark")
    cab.box((0.245, 0.225, 0.23), (-0.01, 0, 0.14), mat="rust", taper=(0.96, 0.95))
    for x in (-0.128, 0.108):
        both(lambda s: cab.box((0.026, 0.026, 0.225), (x, s * 0.108, 0.14), (s * 1.5, 0, 0), mat="rust_dark", bevel=0.004))
    # A tin roof that doesn't quite fit.
    roof = cab.part("roof", (-0.01, 0, 0.268), (0, 5, 0))
    roof.box((0.32, 0.3, 0.018), mat="rust_dark")
    for i in range(6):
        roof.cyl(0.014, 0.33, (0, -0.125 + i * 0.05, 0.008), axis="x", mat="rust", seg=8, bevel=0)
    roof.box((0.1, 0.09, 0.012), (-0.07, 0.06, 0.024), (0, 0, 14), mat="iron")
    roof.cyl(0.02, 0.07, (-0.09, -0.08, 0.045), mat="iron", seg=10)
    roof.cyl(0.032, 0.012, (-0.09, -0.08, 0.085), mat="steel_dark", seg=10, r2=0.012)
    # Windows with shutters. The front one is propped open.
    cab.box((0.02, 0.17, 0.085), (0.11, 0, 0.185), mat="dark")
    cab.box((0.016, 0.145, 0.062), (0.117, 0, 0.185), mat="glass_dark")
    cab.box((0.018, 0.01, 0.07), (0.12, 0.0, 0.185), mat="rust_dark", bevel=0.002)
    cab.box((0.07, 0.18, 0.013), (0.146, 0, 0.247), (0, 10, 0), mat="rust")
    both(lambda s: cab.rod((0.112, s * 0.08, 0.16), (0.172, s * 0.08, 0.242), 0.005, "iron", seg=6))

    def side(s):
        cab.box((0.135, 0.018, 0.092), (0.0, s * 0.11, 0.18), mat="iron", bevel=0.004)
        cab.box((0.112, 0.014, 0.068), (0.0, s * 0.115, 0.18), mat="glass_dark", bevel=0.003)
        cab.box((0.009, 0.012, 0.07), (0.018, s * 0.119, 0.18), mat="iron", bevel=0)
        cab.box((0.046, 0.012, 0.096), (-0.07, s * 0.126, 0.172), (0, 9, 0), mat="rust_dark", bevel=0.004)
        studs(cab, [(-0.11 + i * 0.04, s * 0.1115, 0.055) for i in range(6)], 0.0105, "y" if s > 0 else "-y")
        cab.box((0.12, 0.012, 0.04), (-0.02, s * 0.113, 0.1), mat="iron" if s > 0 else "rust_dark", bevel=0.004)
    both(side)
    # A door behind, and an aerial.
    cab.box((0.014, 0.12, 0.175), (-0.131, 0.01, 0.13), mat="rust_dark")
    cab.box((0.016, 0.07, 0.05), (-0.135, 0.01, 0.175), mat="dark")
    for z in (0.08, 0.18):
        cab.box((0.012, 0.04, 0.016), (-0.139, 0.055, z), mat="iron", bevel=0.003)
    cab.ball(0.011, (-0.142, -0.032, 0.125), mat="brass", seg=8)
    aerial = cab.part("aerial", (-0.12, 0.09, 0.27))
    aerial.sways("y", 7, 1.3)
    aerial.cyl(0.013, 0.03, mat="iron", seg=8)
    aerial.rod((0, 0, 0), (-0.025, 0, 0.17), 0.005, "steel_dark", seg=5)
    aerial.ball(0.012, (-0.025, 0, 0.17), mat="red", seg=8)
    # The rifle, slung under its chin. The scope is its eye.
    gun = cab.part("rifle", (0.1, 0, -0.005))
    gun.box((0.06, 0.075, 0.075), (0.0, 0, 0.008), mat="steel_dark")
    gun.box((0.17, 0.05, 0.055), (0.075, 0, 0.0), mat="gunmetal")
    gun.box((0.045, 0.03, 0.07), (0.075, 0, -0.05), (0, 12, 0), mat="steel_dark")
    gun.rod((0.03, -0.03, 0.008), (0.02, -0.066, 0.0), 0.007, "steel")
    gun.ball(0.012, (0.02, -0.068, 0.0), mat="steel", seg=8)
    gun.cyl(0.021, 0.12, (0.2, 0, 0.004), axis="x", mat="gunmetal", seg=12)
    gun.cyl(0.0135, 0.24, (0.33, 0, 0.004), axis="x", mat="steel_dark", seg=10)
    for x in (0.17, 0.2, 0.23):
        gun.ring(0.021, 0.005, (x, 0, 0.004), axis="x", mat="steel_dark", seg=12, sides=5)
    gun.tube(0.023, 0.065, 0.009, (0.455, 0, 0.004), axis="x", mat="gunmetal", seg=12)
    gun.box((0.016, 0.052, 0.018), (0.445, 0, 0.004), mat="dark", bevel=0.002)
    gun.box((0.02, 0.018, 0.035), (0.06, 0, 0.035), mat="steel_dark")
    gun.cyl(0.024, 0.09, (0.075, 0, 0.066), axis="x", mat="steel_dark", seg=12)
    eye(gun, (0.128, 0, 0.066), 0.029)
    m.joint("muzzle", (0.49, 0, 0.004), on=gun)
    for i, a in enumerate((38, 92, 146, -146, -92, -38)):
        w = math.radians(a)
        hip = cab.part("hip_%d" % i, (math.cos(w) * 0.1, math.sin(w) * 0.1, -0.02), (0, 0, a))
        hip.cyl(0.026, 0.044, axis="y", mat="iron", seg=10)
        hip.beam((0, 0, 0), (0.085, 0, -0.18), (0.022, 0.026), "rust")
        hip.cyl(0.019, 0.036, (0.085, 0, -0.18), axis="y", mat="iron", seg=10)
        hip.beam((0.085, 0, -0.18), (0.145, 0, -0.125), (0.02, 0.022), "rust_dark")
        hip.rod((0.012, 0, -0.05), (0.135, 0, -0.128), 0.0065, "steel_dark", seg=6)
        knee = hip.part("knee_%d" % i, (0.145, 0, -0.125))
        knee.cyl(0.024, 0.04, axis="y", mat="iron", seg=10)
        knee.beam((0, 0, 0), (0.05, 0, -0.31), (0.022, 0.028), "rust", taper=(0.8, 0.8))
        knee.cyl(0.019, 0.034, (0.05, 0, -0.31), axis=(0.16, 0, -1), mat="iron", seg=6)
        knee.beam((0.05, 0, -0.3), (0.095, 0, -0.655), (0.015, 0.018), "rust_dark", taper=(0.7, 0.7))
        foot = knee.part("foot_%d" % i, (0.095, 0, -0.655))
        foot.ball(0.014, mat="iron", seg=6)
        foot.lathe([(0, -0.03), (0.026, -0.03), (0.022, -0.016), (0.01, -0.004), (0, -0.004)], mat="steel_dark", seg=10)
        scuttle(hip, knee, a, 0.5 * (i % 2), 11, 9, -10)
        foot.swings("y", 19, 0.5 * (i % 2) + 0.75, "lift")


# ---- Alive, more or less ----

@model("foe_spitter")
def spitter(m):
    # A toad made of boiler plate, with a drainpipe for a tongue and a goldfish bowl of acid for a belly.
    body = m.part("body", (0, 0, 0))
    body.bobs(0.016)
    skin = Spine([(-0.4, 0.2, 0.02, 0.02), (-0.375, 0.215, 0.1, 0.09), (-0.28, 0.27, 0.185, 0.165), (-0.14, 0.335, 0.22, 0.195), (0.02, 0.405, 0.215, 0.17),
                  (0.15, 0.455, 0.2, 0.125), (0.27, 0.465, 0.165, 0.095), (0.35, 0.455, 0.105, 0.068), (0.375, 0.45, 0.04, 0.03)])
    skin.fill(body, "rust_dark", 22, 2)
    # Plates down its back, each tucked under the one in front.
    for i, (t0, t1, a, grow) in enumerate(((1.35, 2.75, 38, 0.01), (2.45, 3.75, 30, 0.018), (3.5, 4.75, 24, 0.026))):
        skin.plate(body, t0, t1, a, 180 - a, "rust", grow, 0.03, 4, 10, 0.006)
        for b in (-48, -24, 0, 24, 48):
            studs(body, [skin.spot(t1 - 0.14, 90 + b, grow)], 0.014, (0.1, -math.sin(math.radians(b)), 0.9))
    # The top of its head.
    skin.plate(body, 4.65, 6.9, lambda f: 22 + 20 * f, lambda f: 158 - 20 * f, "rust", 0.014, 0.03, 5, 10, 0.006)
    studs(body, [skin.spot(6.3, a, 0.014) for a in (62, 90, 118)], 0.014, (0.5, 0, 0.85))
    # Warts, which are nuts and bolts.
    for t, a, r in ((2.0, 70, 0.022), (2.2, 118, 0.017), (3.1, 60, 0.018), (3.15, 100, 0.024), (3.2, 135, 0.016), (4.2, 82, 0.019), (4.3, 120, 0.022), (1.8, 96, 0.016)):
        at = skin.spot(t, a, 0.014)
        middle = skin.at(t)
        body.bolt(r, 0.03, at, axis=(at.x - middle[0], at.y, at.z - middle[1]), mat="iron")

    def side(s):
        # An eye on top, half shut.
        socket = Vector((0.19, s * 0.142, 0.565))
        look = Vector((0.62, s * 0.66, 0.2)).normalized()
        body.ball(0.079, socket, mat="rust", seg=14)
        body.cyl(0.06, 0.05, socket + look * 0.05, axis=look, mat="iron", seg=14)
        body.ball(0.051, socket + look * 0.052, mat="glow_red", seg=12)
        body.ball(0.02, socket + look * 0.091, mat="black", squash=(1, 1, 0.62), seg=8)
        body.dome(0.084, socket + Vector((0.004, s * 0.004, 0.012)), (s * -14, 12, 0), "rust_dark", (1, 1, 0.92), 14)
        # A wide mouth, and a gill made out of a grille.
        body.pipe([skin.spot(t, a, -0.002) for t, a in ((4.5, 90 - s * 112), (5.2, 90 - s * 106), (6.0, 90 - s * 104), (6.7, 90 - s * 106))], 0.011, "dark", 5, 2)
        body.pipe([skin.spot(t, a, 0.004) for t, a in ((4.45, 90 - s * 122), (5.2, 90 - s * 117), (6.0, 90 - s * 115), (6.8, 90 - s * 120))], 0.017, "rust", 6, 2)
        for i in range(3):
            at = skin.spot(3.3 + i * 0.28, 90 - s * 84, 0.004)
            body.box((0.016, 0.02, 0.085), at, (s * 12, -14, 0), mat="dark", bevel=0.004)
    both(side)
    # The pipe it spits out of.
    spout = body.part("spout", (0.335, 0, 0.462), (0, -9, 0))
    spout.cyl(0.064, 0.05, (0.015, 0, 0), axis="x", mat="iron", seg=16)
    spout.cyl(0.047, 0.1, (0.07, 0, 0), axis="x", mat="copper", seg=16)
    spout.ring(0.049, 0.009, (0.075, 0, 0), axis="x", mat="brass", seg=16, sides=6)
    spout.tube(0.05, 0.06, 0.014, (0.135, 0, 0), axis="x", mat="copper", r2=0.066, seg=16, inside="acid")
    spout.pipe([(0.152, 0, -0.05), (0.166, 0, -0.064), (0.167, 0, -0.092)], 0.012, "acid", 6, 2, r2=0.006)
    spout.ball(0.0135, (0.167, 0, -0.098), mat="acid", squash=(1, 1, 1.3), seg=8)
    m.joint("muzzle", (0.17, 0, 0), on=spout)
    # The belly. The acid in it slops about.
    middle, r = Vector((0.175, 0, 0.25)), 0.2
    bowl = body.part("belly", middle)
    bowl.sways("y", 4, 1.6)
    level, inner = 0.012, r - 0.016
    top = math.degrees(math.asin(level / inner))
    bowl.lathe([(0, -inner)] + [(math.cos(math.radians(a)) * inner, math.sin(math.radians(a)) * inner) for a in range(-72, int(top), 18)] + [(math.sqrt(inner ** 2 - level ** 2), level), (0, level)], mat="acid", seg=20)
    bowl.ball(r, mat="glass_clear", seg=20)
    for x, y, z, b in ((0.1, 0.05, level, 0.022), (0.05, -0.07, level, 0.028), (0.13, -0.03, level, 0.014), (0.08, -0.01, level, 0.017), (0.0, 0.1, level, 0.02)):
        bowl.dome(b, (x, y, z), mat="acid", seg=7)
    for a in (-24, 24):       # Straps that hold it on.
        w = math.radians(a)
        bowl.pipe([(math.cos(b) * math.cos(w) * (r + 0.004), math.cos(b) * math.sin(w) * (r + 0.004), math.sin(b) * (r + 0.004)) for b in (math.radians(c) for c in range(-90, 61, 15))], 0.009, "brass", 6, 1)
    bowl.ring(math.cos(math.radians(-38)) * (r + 0.002), 0.012, (0, 0, math.sin(math.radians(-38)) * (r + 0.002)), mat="brass", seg=24, sides=6)
    bowl.lathe([(0, -r - 0.012), (0.05, -r - 0.012), (0.05, -r + 0.008), (0, -r + 0.008)], mat="brass", seg=12)

    def toes(foot, s, long, mat="rust"):
        for y, turn in ((0.032, 24), (0, 0), (-0.032, -24)):
            w = math.radians(turn)
            tip = (0.05 + math.cos(w) * long, y + math.sin(w) * long, -0.006)
            foot.rod((0.01, y * 0.7, 0.006), tip, 0.021, mat, r2=0.015, seg=7)
            foot.ball(0.0235, tip, mat="iron", squash=(1.1, 1, 0.8), seg=6)

    def legs(s):
        side = "left" if s > 0 else "right"
        # Behind: a great folded haunch, with its knee up by its elbow.
        hip = body.part("hip_" + side, (-0.2, s * 0.17, 0.25))
        hip.ball(0.1, (0.045, s * 0.045, 0.0), (0, 8, s * 32), "rust", (1.4, 0.8, 1.0), 14)
        hip.cyl(0.05, 0.05, (0.02, s * 0.105, 0.012), axis="y" if s > 0 else "-y", mat="iron", seg=12)
        hip.cyl(0.026, 0.066, (0.02, s * 0.107, 0.012), axis="y" if s > 0 else "-y", mat="steel", seg=8)
        knee = hip.part("knee_" + side, (0.13, s * 0.1, -0.005))
        knee.cyl(0.048, 0.1, axis="y", mat="iron", seg=12)
        knee.rod((0, 0, 0), (-0.17, s * 0.015, -0.175), 0.047, "rust_dark", r2=0.032, seg=12)
        knee.rod((0.0, s * 0.045, -0.03), (-0.13, s * 0.05, -0.155), 0.011, "chrome", seg=8)
        foot = knee.part("foot_" + side, (-0.17, s * 0.015, -0.18))
        foot.cyl(0.036, 0.075, axis="y", mat="iron", seg=10)
        foot.rod((-0.02, 0, -0.018), (0.12, s * 0.02, -0.037), 0.031, "rust", r2=0.025, seg=9)
        paw = foot.part("paw_" + side, (0.1, s * 0.018, -0.042), (0, 0, s * 8))
        toes(paw, s, 0.055)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=13, lift=22)
        # In front: short arms, elbows out.
        arm = body.part("arm_" + side, (0.05, s * 0.2, 0.3))
        arm.ball(0.062, mat="iron", seg=12)
        arm.rod((0, 0, 0), (-0.035, s * 0.09, -0.12), 0.046, "rust", r2=0.036, seg=11)
        elbow = arm.part("elbow_" + side, (-0.035, s * 0.09, -0.125))
        elbow.cyl(0.04, 0.08, axis="y", mat="iron", seg=12)
        elbow.rod((0, 0, 0), (0.073, s * 0.01, -0.135), 0.037, "rust_dark", r2=0.028, seg=10)
        hand = elbow.part("hand_" + side, (0.075, s * 0.01, -0.147), (0, 0, s * 18))
        hand.ball(0.034, (0, 0, 0.006), mat="rust", squash=(1, 1, 0.75), seg=10)
        toes(hand, s, 0.045)
        stride(arm, elbow, hand, 0.5 if s > 0 else 0.0, by=13, lift=-24)
    both(legs)


def feather(p, root, tip, wide, mat, thick=0.012, roll=0.0):
    """One long feather, or a blade of anything."""
    root, tip = Vector(root), Vector(tip)
    way = tip - root
    side = way.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(way.normalized())
    c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    side, up = side * c + up * s, up * c - side * s
    points = []
    for along, w in ((0, 0.45), (0.3, 0.9), (0.7, 1.0), (0.9, 0.72), (1.0, 0.25)):
        at = root + way * along
        for y in (-w, w):
            points += [at + side * y * wide / 2 + up * z * thick / 2 for z in (-1, 1)]
        points.append(at + up * thick * (0.95 if along < 1 else 0.5))
    return p.hull(points, mat=mat, bevel=0)


@model("foe_magpie")
def magpie(m):
    # As fat as a pigeon, and up to no good. It's looking the other way.
    body = m.part("body", (0, 0, 0))
    body.bobs(0.035)
    skin = Spine([(-0.3, 0.43, 0.03, 0.028), (-0.27, 0.425, 0.07, 0.062), (-0.17, 0.395, 0.14, 0.13), (-0.04, 0.365, 0.195, 0.185), (0.08, 0.385, 0.198, 0.18), (0.155, 0.455, 0.165, 0.15), (0.185, 0.545, 0.128, 0.122), (0.19, 0.62, 0.1, 0.1)])
    skin.fill(body, "feather_dark", 24, 3)
    # The white belly, and the bib that comes down over it.
    skin.plate(body, 1.6, 5.25, lambda f: 270 - 95 * math.sin(math.pi * (0.1 + 0.84 * f)) ** 0.5, lambda f: 270 + 95 * math.sin(math.pi * (0.1 + 0.84 * f)) ** 0.5, "white", 0.012, 0.02, 11, 12)
    # Its head turns, to see who's watching.
    head = body.part("head", (0.195, 0, 0.62))
    head.sways("z", 16, 3.6)
    head.ball(0.132, (0.012, 0, 0.045), mat="feather_dark", squash=(1.06, 0.97, 0.95), seg=22)
    # A few feathers on top that won't lie down.
    for y, long in ((0, 0.13), (0.028, 0.1), (-0.028, 0.1)):
        feather(head, (0.0, y, 0.155), (-long, y * 1.7, 0.165 + long * 0.35), 0.035, "teal", 0.012)
    beak = Spine([(0.1, 0.045, 0.062, 0.048), (0.15, 0.045, 0.045, 0.036), (0.21, 0.034, 0.028, 0.023), (0.255, 0.008, 0.012, 0.012), (0.268, -0.014, 0.004, 0.004)])
    beak.fill(head, "steel_dark", 12, 2)
    Spine([(0.1, 0.012, 0.05, 0.024), (0.16, 0.01, 0.034, 0.017), (0.225, 0.004, 0.01, 0.007)]).fill(head, "gunmetal", 10, 2)
    # What it has just picked up.
    head.lathe([(0.013, -0.008), (0.027, -0.008), (0.027, 0.008), (0.013, 0.008), (0.013, -0.008)], (0.217, 0, -0.014), (20, 0, 0), axis="y", mat="gold", seg=6)

    def face(s):
        at = Vector((0.074, s * 0.095, 0.07))
        look = Vector((0.5, s * 0.84, 0.14)).normalized()
        head.cyl(0.05, 0.02, at, axis=look, mat="teal", seg=16)
        head.ball(0.042, at + look * 0.004, mat="white", seg=14)
        # Both eyes slide the same way.
        glance = (look + Vector((0.3, 0.5, 0.05))).normalized()
        head.ball(0.021, at + look * 0.004 + glance * 0.0295, mat="black", seg=10)
        head.dome(0.0475, at + look * 0.003, (s * 15, -3, 0), "feather_dark", seg=14)
        head.ball(0.012, (0.142, s * 0.034, 0.063), mat="black", squash=(1.6, 0.6, 0.7), seg=8)
    both(face)

    def wing(s):
        flap = body.part("wing_" + ("left" if s > 0 else "right"), (0.08, s * 0.19, 0.46))
        flap.swings("x", 4 * s, 0.0)
        # The shoulder is white, the arm is petrol blue, and the long feathers are both.
        flap.ball(0.12, (-0.05, s * 0.004, -0.035), (0, 14, s * 5), "feather_dark", (1.3, 0.34, 1.0), 16)
        for i in range(7):
            root = Vector((-0.05 - i * 0.004, s * (0.026 + i * 0.0035), 0.036 - i * 0.027))
            tip = Vector((-0.455 + i * 0.05, s * (-0.072 + i * 0.012), -0.07 - i * 0.017))
            feather(flap, root, tip, 0.058, "teal" if i % 3 == 1 else "feather_dark", 0.013, 80 * s)
        flap.ball(0.1, (-0.035, s * 0.02, -0.004), (0, 20, s * 4), "white", (1.15, 0.38, 0.84), 16)
        for i in range(5):
            root = Vector((-0.02 - 0.012 * (i % 4), s * 0.05, 0.05 - i * 0.026))
            feather(flap, root, root + Vector((-0.15 + abs(i - 1.5) * 0.013, -s * 0.012, -0.022 - i * 0.006)), 0.062, "white", 0.014, 82 * s)
    both(wing)
    # A tail as long as the rest of it.
    tail = body.part("tail", (-0.25, 0, 0.415), (0, -13, 0))
    tail.sways("y", 5, 1.1)
    for i, (y, long, mat) in enumerate(((0.05, 0.2, "feather_dark"), (-0.05, 0.2, "feather_dark"), (0.03, 0.245, "teal"), (-0.03, 0.245, "teal"), (0, 0.275, "feather_dark"))):
        feather(tail, (0.03, y * 0.35, 0.006 * i), (-long, y * 1.25, 0.006 * i), 0.062, mat, 0.013)
    # The sack, on a strap, with other people's property sticking out of it.
    sack = body.part("sack", (-0.1, 0, 0.55), (0, -14, 0))
    sack.swings("y", 5, 0.25)
    bag = Spine([(-0.0, -0.05, 0.03, 0.03), (0.0, -0.045, 0.1, 0.095), (0.0, 0.01, 0.142, 0.125), (0.0, 0.07, 0.132, 0.115), (0.0, 0.125, 0.088, 0.078), (0.0, 0.15, 0.076, 0.068), (0.0, 0.178, 0.105, 0.095), (0.0, 0.183, 0.085, 0.075)])
    bag.fill(sack, "canvas", 18, 2)
    bag.strap(sack, 5.0, 0.0125, "rope", 0.004, count=16)
    sack.rod((-0.075, 0.02, 0.15), (-0.115, 0.045, 0.1), 0.009, "rope", seg=6)
    sack.box((0.055, 0.06, 0.007), (-0.108, -0.045, 0.02), (0, -78, 12), "leather", 0.002)
    sack.gear(0.058, 0.02, 9, (0.02, 0.05, 0.215), (72, 0, 24), mat="steel")
    sack.cyl(0.02, 0.026, (0.02, 0.05, 0.215), (72, 0, 24), mat="steel_dark", seg=10)
    sack.rod((-0.02, -0.02, 0.14), (-0.05, -0.06, 0.28), 0.0125, "chrome", seg=8)
    sack.slab([(-0.03, 0), (0.03, 0), (0.036, 0.045), (0.016, 0.055), (0.012, 0.026), (-0.012, 0.026), (-0.016, 0.055), (-0.036, 0.045)], 0.016, (-0.05, -0.06, 0.275), (12, -12, 30), "yz", "chrome", 0.002)
    sack.coil((0.04, -0.035, 0.16), (0.075, -0.065, 0.245), 0.022, 3, 0.006, "brass", 5)
    sack.cyl(0.019, 0.1, (-0.045, 0.045, 0.21), (0, -28, 0), mat="copper", seg=10)
    sack.ball(0.02, (-0.068, 0.045, 0.255), mat="glow_red", seg=10)
    skin.strap(body, 5.4, 0.0145, "leather", 0.006, count=20)
    body.box((0.012, 0.045, 0.036), skin.spot(5.4, 236, 0.016), (-20, 24, -38), mat="brass", bevel=0.003)

    def leg(s):
        side = "left" if s > 0 else "right"
        hip = body.part("hip_" + side, (0.01, s * 0.088, 0.225))
        hip.limb((0, 0, 0.01), (-0.022, 0, -0.07), 0.052, "feather_dark", r2=0.026, seg=12)
        hip.rod((-0.02, 0, -0.06), (-0.035, 0, -0.108), 0.0145, "gunmetal", seg=8)
        knee = hip.part("knee_" + side, (-0.035, 0, -0.11))
        knee.ball(0.0185, mat="gunmetal", seg=10)
        knee.rod((0, 0, 0), (0.026, 0, -0.092), 0.0135, "gunmetal", seg=8)
        foot = knee.part("foot_" + side, (0.026, 0, -0.095))
        foot.ball(0.0185, mat="gunmetal", seg=10)
        for turn, long in ((26, 0.085), (0, 0.1), (-26, 0.085), (180, 0.062)):
            w = math.radians(turn)
            way = Vector((math.cos(w), math.sin(w), 0))
            foot.rod((0, 0, -0.004), way * long * 0.76 + Vector((0, 0, -0.0075)), 0.0125, "gunmetal", r2=0.0105, seg=7)
            foot.rod(way * long * 0.74 + Vector((0, 0, -0.006)), way * long + Vector((0, 0, -0.0185)), 0.0105, "black", r2=0.002, seg=6)
        # It hops: both feet at once, or nearly.
        stride(hip, knee, foot, 0.0 if s > 0 else 0.07, by=22, lift=34, fold=-1)
    both(leg)
    m.joint("muzzle", (0.27, 0, 0), on=head)


# ---- On tracks ----

@model("foe_minelayer")
def minelayer(m):
    # A coal hopper on tracks, heaped with mines, and a short fat mortar to throw them with.
    both(lambda s: m.track([(-0.355, 0.128, 0.09), (-0.13, 0.092, 0.05), (0.09, 0.092, 0.05), (0.315, 0.128, 0.09)], 0.15, (0, s * 0.265, 0), link=0.1, wheel_mat="iron", hub="rust", out=s))
    hull = m.part("hull", (0, 0, 0))
    hull.bobs(0.006)
    hull.box((0.72, 0.38, 0.13), (-0.02, 0, 0.18), mat="rust_dark")
    hull.box((0.74, 0.42, 0.028), (-0.02, 0, 0.252), mat="rust_dark", bevel=0.004)
    both(lambda s: hull.box((0.8, 0.15, 0.018), (-0.02, s * 0.265, 0.268), mat="rust_dark"))
    # The hopper: four leaning sides, with a rim, ribs and rivets.
    low, high, back, front = 0.25, 0.545, -0.43, 0.08
    corners = [(back + 0.1, 0.13, low), (front - 0.06, 0.13, low), (front - 0.06, -0.13, low), (back + 0.1, -0.13, low)]
    lips = [(back, 0.25, high), (front, 0.25, high), (front, -0.25, high), (back, -0.25, high)]
    for i in range(4):
        a, b, c, d = (Vector(v) for v in (corners[i], corners[(i + 1) % 4], lips[(i + 1) % 4], lips[i]))
        inwards = (b - a).cross(d - a).normalized()
        hull.hull([v + inwards * t for v in (a, b, c, d) for t in (-0.012, 0.012)], mat="rust", bevel=0.004)
        hull.beam(c, d, (0.036, 0.034), "rust_dark")
        out = inwards if inwards.dot((a + c) / 2 - Vector((-0.17, 0, 0.4))) > 0 else -inwards
        for f in ((0.3, 0.7) if i % 2 == 0 else (0.5,)):
            p, q = a + (b - a) * f, d + (c - d) * f
            hull.beam(p + out * 0.018, q + out * 0.018, (0.03, 0.02), "rust_dark")
        studs(hull, [a + (d - a) * 0.86 + (b + (c - b) * 0.86 - a - (d - a) * 0.86) * f + out * 0.012 for f in (0.1, 0.42, 0.58, 0.9)], 0.0125, out)
    hull.box((0.4, 0.34, 0.03), (-0.17, 0, 0.44), mat="dark")
    # Mines, piled up.
    luck = random.Random(4)
    for x, y, z in ((-0.33, 0.12, 0.525), (-0.32, -0.11, 0.53), (-0.18, 0.09, 0.545), (-0.16, -0.12, 0.535), (-0.03, 0.12, 0.525), (-0.04, -0.12, 0.525), (-0.25, 0.03, 0.62), (-0.1, -0.03, 0.62)):
        r = 0.077
        hull.ball(r, (x, y, z), mat="gunmetal", seg=11)
        spin = luck.random() * 90
        for a in (0, 90, 180, 270):
            w, u = math.radians(a + spin), math.radians(18)
            way = Vector((math.cos(w) * math.cos(u), math.sin(w) * math.cos(u), math.sin(u)))
            hull.rod(Vector((x, y, z)) + way * (r - 0.012), Vector((x, y, z)) + way * (r + 0.02), 0.0125, "copper", r2=0.007, seg=4)
        hull.rod((x, y, z + r - 0.012), (x, y, z + r + 0.022), 0.0125, "copper", r2=0.008, seg=5)
    # The mortar, between two cheeks.
    both(lambda s: hull.slab([(0.1, 0.23), (0.38, 0.23), (0.33, 0.33), (0.265, 0.425), (0.2, 0.425), (0.12, 0.33)], 0.034, (0, s * 0.125, 0), plane="xz", mat="rust"))
    both(lambda s: hull.cyl(0.036, 0.03, (0.232, s * 0.147, 0.375), axis="y", mat="steel_dark", seg=12))
    both(lambda s: hull.bolt(0.018, 0.05, (0.232, s * 0.147, 0.375), "y", "steel"))
    both(lambda s: studs(hull, [(0.16, s * 0.142, 0.262), (0.31, s * 0.142, 0.262)], 0.013, "y" if s > 0 else "-y"))
    tube = hull.part("tube", (0.232, 0, 0.375), (0, 47, 0))
    tube.lathe([(0, -0.13), (0.06, -0.125), (0.094, -0.08), (0.1, -0.02), (0.1, 0.03), (0.088, 0.05), (0.088, 0.2)], mat="steel_dark", seg=20)
    tube.tube(0.107, 0.075, 0.026, (0, 0, 0.225), mat="steel", seg=20)
    for z in (0.045, 0.12):
        tube.ring(0.092, 0.012, (0, 0, z), mat="iron", seg=18, sides=5)
    m.joint("muzzle", (0, 0, 0.27), on=tube)
    # Its face: one red lamp in an iron box, and a bumper for a chin.
    hull.box((0.11, 0.17, 0.15), (0.375, 0, 0.225), mat="iron")
    hull.box((0.13, 0.19, 0.022), (0.383, 0, 0.306), (0, 8, 0), mat="rust")
    eye(hull, (0.437, 0, 0.23), 0.045)
    hull.box((0.05, 0.36, 0.055), (0.4, 0, 0.135), mat="rust")
    for y in (-0.13, -0.045, 0.045, 0.13):
        hull.box((0.012, 0.03, 0.056), (0.426, y, 0.135), (25, 0, 0), mat="yellow", bevel=0.002)
    # The chute at the back, for when it's running away, and an exhaust.
    hull.box((0.12, 0.2, 0.02), (-0.43, 0, 0.185), (0, -34, 0), mat="rust")
    both(lambda s: hull.slab([(-0.36, 0.25), (-0.48, 0.16), (-0.48, 0.13), (-0.36, 0.13)], 0.018, (0, s * 0.1, 0), plane="xz", mat="rust_dark"))
    hull.pipe([(-0.36, -0.15, 0.24), (-0.455, -0.17, 0.27), (-0.465, -0.17, 0.4)], 0.02, "iron", 8, 3)
    hull.tube(0.026, 0.05, 0.008, (-0.465, -0.17, 0.42), mat="steel_dark", seg=10)


@model("foe_shield_hauler")
def shield_hauler(m):
    # A squat tracked engine that peers over the top of a shield as wide as it is.
    both(lambda s: m.track([(-0.375, 0.128, 0.09), (-0.21, 0.092, 0.05), (-0.055, 0.092, 0.05), (0.11, 0.128, 0.09)], 0.15, (0, s * 0.255, 0), link=0.1, wheel_mat="iron", hub="rust", out=s))
    hull = m.part("hull")
    hull.bobs(0.007)
    hull.box((0.56, 0.36, 0.16), (-0.13, 0, 0.21), mat="rust_dark")
    both(lambda s: hull.box((0.5, 0.15, 0.02), (-0.13, s * 0.255, 0.268), mat="rust_dark"))
    hull.box((0.5, 0.4, 0.08), (-0.14, 0, 0.32), mat="iron")
    # Its cab, with a brow, and two eyes behind a slot.
    hull.box((0.32, 0.31, 0.36), (-0.1, 0, 0.53), mat="rust", taper=(0.84, 0.86), shift=(-0.01, 0))
    hull.box((0.3, 0.3, 0.05), (-0.11, 0, 0.725), mat="rust_dark", taper=(0.84, 0.84))
    hull.box((0.15, 0.13, 0.025), (-0.12, 0, 0.755), mat="iron")
    hull.box((0.05, 0.25, 0.085), (0.03, 0, 0.63), (0, -5, 0), mat="dark")
    both(lambda s: hull.dome(0.03, (0.053, s * 0.062, 0.632), axis="x", mat="glow_red", squash=(1, 1, 0.5), seg=12))
    both(lambda s: hull.hull([(-0.02, 0, 0.665), (-0.02, s * 0.15, 0.69), (-0.02, 0, 0.7), (-0.02, s * 0.15, 0.725), (0.095, 0, 0.648), (0.075, s * 0.145, 0.678), (0.095, 0, 0.672), (0.075, s * 0.145, 0.7)], mat="rust", bevel=0.005))
    hull.box((0.03, 0.27, 0.03), (0.052, 0, 0.575), mat="rust_dark")
    hull.vents((0.17, 0.1), 4, (0.052, 0, 0.48), mat="dark", frame="iron")

    def side(s):
        way = "y" if s > 0 else "-y"
        # A drum on each shoulder.
        hull.lathe([(0, 0), (0.125, 0), (0.125, 0.09), (0.095, 0.125), (0, 0.125)], (-0.15, s * 0.135, 0.51), axis=way, mat="rust", seg=16, bevel=0.008)
        hull.ring(0.126, 0.012, (-0.15, s * 0.2, 0.51), axis="y", mat="iron", seg=16, sides=5)
        hull.cyl(0.05, 0.02, (-0.15, s * 0.262, 0.51), axis="y", mat="iron", seg=12)
        hull.bolt(0.025, 0.045, (-0.15, s * 0.262, 0.51), "y", "steel")
        studs(hull, [(-0.15 + x, s * 0.2585, 0.51 + z) for (x, z, _), _a in ring_of(6, 0.078, 30)], 0.013, way)
        studs(hull, [(x, s * 0.183, 0.358) for x in (-0.33, -0.25, -0.05, 0.05)], 0.012, "z")
        # The arms that hold the shield up: fists in front, and a ram beside each.
        hull.box((0.13, 0.13, 0.13), (0.07, s * 0.2, 0.375), mat="steel_dark")
        hull.cyl(0.05, 0.15, (0.07, s * 0.2, 0.385), axis="y", mat="iron", seg=12)
        hull.beam((0.08, s * 0.2, 0.385), (0.34, s * 0.23, 0.4), (0.085, 0.075), "steel_dark")
        hull.box((0.09, 0.12, 0.13), (0.312, s * 0.23, 0.4), mat="iron")
        hull.rod((-0.02, s * 0.275, 0.33), (0.16, s * 0.29, 0.31), 0.03, "iron", seg=10)
        hull.rod((0.15, s * 0.29, 0.311), (0.29, s * 0.3, 0.29), 0.016, "chrome", seg=8)
        hull.box((0.05, 0.05, 0.06), (0.283, s * 0.3, 0.29), mat="iron")
    both(side)
    # The engine, sticking out behind, with a stack on it.
    hull.box((0.17, 0.3, 0.2), (-0.36, 0, 0.44), mat="rust_dark", taper=(0.85, 0.9))
    hull.vents((0.2, 0.12), 3, (-0.445, 0, 0.44), (0, 0, 180), mat="dark", frame="iron")
    hull.pipe([(-0.36, 0.08, 0.52), (-0.375, 0.08, 0.6), (-0.375, 0.08, 0.7)], 0.027, "iron", 9, 3)
    hull.tube(0.036, 0.07, 0.01, (-0.375, 0.08, 0.73), mat="steel_dark", seg=12)
    hull.cyl(0.035, 0.03, (-0.36, -0.07, 0.55), mat="brass", seg=12)
    # The shield. It bends back at the sides, and has a lip like a bulldozer's.
    shield = hull.part("shield", (0.42, 0, 0))
    r = 0.8
    outline = [(r + 0.06, 0.035), (r + 0.045, 0.1), (r, 0.19), (r - 0.012, 0.45), (r - 0.004, 0.72)]
    at = (-r - 0.002, 0, 0)
    arc(shield, outline, -32, 32, 0.036, at, "slate", 11, 0.008)
    for a in (-31.3, 31.3):
        arc(shield, [(x + 0.012, z) for x, z in outline], a - 1.7, a + 1.7, 0.058, at, "slate", 1, 0.006)
    for a in (-12, 12):
        arc(shield, [(x + 0.011, z) for x, z in outline[2:]], a - 1.3, a + 1.3, 0.03, at, "slate", 1, 0.005)
    for z0, z1, grow in ((0.7, 0.745, 0.014), (0.17, 0.205, 0.014)):
        arc(shield, [(r + grow, z0), (r + grow, z1)], -32, 32, 0.05, at, "slate", 11, 0.006)
    arc(shield, [(r + 0.074, 0.03), (r + 0.064, 0.075)], -32, 32, 0.02, at, "steel", 11, 0.005)
    for z in (0.26, 0.64):
        for a in (-28, -21.5, -15.5, -8.5, 0, 8.5, 15.5, 21.5, 28):
            w = math.radians(a)
            out = r - 0.006 if z < 0.4 else r - 0.01
            studs(shield, [(at[0] + math.cos(w) * out, math.sin(w) * out, z)], 0.0145, (math.cos(w), math.sin(w), 0))
    # Dents, a patch, and a warning.
    arc(shield, [(r + 0.006, 0.31), (r + 0.004, 0.52)], 15, 27, 0.02, at, "iron", 3, 0.005)
    for a, z in ((16.3, 0.33), (25.7, 0.33), (16.3, 0.5), (25.7, 0.5)):
        w = math.radians(a)
        studs(shield, [(at[0] + math.cos(w) * (r + 0.002), math.sin(w) * (r + 0.002), z)], 0.0125, (math.cos(w), math.sin(w), 0))
    for a, z, b in ((-20, 0.5, 0.024), (-26, 0.38, 0.018), (-4, 0.36, 0.022), (5, 0.55, 0.018), (-17, 0.34, 0.015)):
        w = math.radians(a)
        way = Vector((math.cos(w), math.sin(w), 0))
        spot = Vector((at[0], 0, z)) + way * (r - 0.011)
        shield.ring(b, b * 0.32, spot, axis=way, mat="steel", seg=8, sides=4, squash=0.6)
        shield.cyl(b, 0.008, spot, axis=way, mat="dark", seg=9, bevel=0)
    m.joint("muzzle", (0.03, 0, 0.4), on=shield)


# ---- Things that stay put ----

@model("foe_sentry_gun")
def sentry_gun(m):
    # An eight-sided iron post on a concrete slab, a barrel on each side of it, and an eye on top that looks about.
    m.box((0.84, 0.84, 0.13), (0, 0, 0.065), mat="concrete", bevel=0.022)
    m.box((0.66, 0.66, 0.03), (0, 0, 0.14), mat="concrete", bevel=0.01)
    for x in (-0.355, 0.355):
        for y in (-0.355, 0.355):
            m.box((0.085, 0.085, 0.014), (x, y, 0.134), (0, 0, 8 if x * y > 0 else -5), mat="iron", bevel=0.004)
            m.bolt(0.022, 0.03, (x, y, 0.15), mat="steel")
    # It's been here a while.
    for x, y, r in ((0.3, -0.18, 0.055), (0.26, -0.245, 0.035), (-0.28, 0.21, 0.05), (0.13, 0.33, 0.04), (0.385, -0.1, 0.045), (0.2, -0.38, 0.04)):
        m.ball(r, (x, y, 0.13 if max(abs(x), abs(y)) > 0.33 else 0.15), mat="moss", squash=(1.2, 0.9, 0.34), seg=8)
    m.pipe([(0.17, -0.419, 0.03), (0.155, -0.421, 0.07), (0.175, -0.412, 0.121), (0.15, -0.37, 0.13), (0.165, -0.335, 0.13)], 0.0042, "dark", 4, 1)
    m.lathe([(0, 0), (0.255, 0), (0.255, 0.05), (0.215, 0.085), (0.205, 0.13), (0, 0.13)], (0, 0, 0.15), (0, 0, 22.5), mat="rust", seg=8, bevel=0.01)
    studs(m, [p for p, _ in ring_of(8, 0.222, 0, 0.2)], 0.018)
    m.cyl(0.165, 0.05, (0, 0, 0.3), mat="gunmetal", seg=20)
    m.ring(0.166, 0.011, (0, 0, 0.3), mat="steel", seg=20, sides=6)
    post = m.part("post", (0, 0, 0.32))
    post.lathe([(0, 0), (0.15, 0), (0.15, 0.24), (0.185, 0.275), (0.185, 0.325), (0.15, 0.352), (0, 0.352)], turn=(0, 0, 22.5), mat="rust", seg=8, bevel=0.009)
    post.lathe([(0.12, 0.0), (0.168, 0.0), (0.168, 0.028), (0.12, 0.04)], turn=(0, 0, 22.5), mat="rust_dark", seg=8, bevel=0.005)
    # Between the barrels, a hatch, a grille, a box of shells and a gauge.
    for a in (45, 135, 225, 315):
        w = math.radians(a)
        way = Vector((math.cos(w), math.sin(w), 0))
        post.box((0.02, 0.085, 0.15), way * 0.14 + Vector((0, 0, 0.14)), (0, 0, a), mat="rust_dark")
        studs(post, [way * 0.149 + Vector((-way.y * y, way.x * y, z)) for y in (-0.032, 0.032) for z in (0.08, 0.2)], 0.0105, way)
        if a == 315:
            post.cyl(0.03, 0.02, way * 0.152 + Vector((0, 0, 0.145)), axis=way, mat="brass", seg=14)
            post.cyl(0.023, 0.008, way * 0.163 + Vector((0, 0, 0.145)), axis=way, mat="cream", seg=14, bevel=0)
            post.box((0.004, 0.006, 0.022), way * 0.168 + Vector((0, 0, 0.15)), (30, 0, a), mat="black", bevel=0)
        else:
            post.vents((0.055, 0.085), 4, way * 0.15 + Vector((0, 0, 0.14)), (0, 0, a), mat="dark")
    for i, a in enumerate((0, 90, 180, 270)):
        w = math.radians(a)
        way, side = Vector((math.cos(w), math.sin(w), 0)), Vector((-math.sin(w), math.cos(w), 0))
        up = Vector((0, 0, 0.15))
        # A mantlet, a jacket with holes in, and a muzzle.
        post.box((0.06, 0.125, 0.15), way * 0.155 + up, (0, 0, a), mat="rust", taper=(0.8, 0.9))
        post.cyl(0.056, 0.04, way * 0.195 + up, axis=way, mat="iron", seg=14)
        post.cyl(0.034, 0.17, way * 0.28 + up, axis=way, mat="gunmetal", seg=12)
        for d in (0.235, 0.27, 0.305):
            post.ring(0.034, 0.008, way * d + up, axis=way, mat="steel_dark", seg=12, sides=5)
        post.cyl(0.02, 0.09, way * 0.4 + up, axis=way, mat="steel_dark", seg=10)
        post.tube(0.034, 0.055, 0.013, way * 0.45 + up, axis=way, mat="gunmetal", seg=12)
        # Its belt comes up out of a tin.
        post.box((0.05, 0.055, 0.075), way * 0.195 + side * 0.072 + Vector((0, 0, 0.085)), (0, 0, a), mat="olive")
        post.pipe([way * 0.195 + side * 0.075 + Vector((0, 0, 0.12)), way * 0.198 + side * 0.078 + Vector((0, 0, 0.165)), way * 0.2 + side * 0.035 + Vector((0, 0, 0.18))], 0.013, "brass", 5, 2)
        m.joint(("muzzle", "muzzle_left", "muzzle_back", "muzzle_right")[i], tuple(way * 0.48 + up), (0, 0, a), on=post)
    # The eye turns to look from side to side, though the guns can't.
    dome = post.part("dome", (0, 0, 0.352))
    dome.sways("z", 38, 4.4)
    dome.cyl(0.108, 0.03, (0, 0, 0.012), mat="iron", seg=18)
    dome.dome(0.092, (0, 0, 0.024), mat="rust", squash=(1, 1, 1.12), seg=18)
    eye(dome, Vector((0.072, 0, 0.066)), 0.034, (1, 0, 0.12), deep=0.05)
    dome.hull([(0.04, y, z) for y in (-0.05, 0.05) for z in (0.108, 0.126)] + [(0.128, y, z) for y in (-0.038, 0.038) for z in (0.103, 0.115)], mat="rust_dark", bevel=0.004)
    dome.pipe([(-0.06, 0.03, 0.09), (-0.1, 0.034, 0.1), (-0.115, 0.036, 0.04), (-0.08, 0.036, 0.012)], 0.009, "rubber", 6, 2)
    dome.cyl(0.014, 0.03, (-0.01, 0, 0.132), mat="steel_dark", seg=8)


@model("foe_old_boiler")
def old_boiler(m):
    # Somebody's hot water, once. Now it's for shooting at.
    can = m.part("can", (0, 0, 0.012), (0, -2.5, 1.5))
    can.lathe([(0, 0.0), (0.2, 0.0), (0.21, 0.02), (0.21, 0.05), (0.2, 0.06), (0.2, 0.475), (0.212, 0.485), (0.212, 0.505), (0.2, 0.515), (0.185, 0.56), (0.145, 0.605), (0.09, 0.628), (0, 0.635)], mat="iron", seg=26)
    can.lathe([(0, 0.62), (0.072, 0.62), (0.072, 0.64), (0.054, 0.646), (0.054, 0.7), (0.066, 0.704), (0.066, 0.73), (0.044, 0.73)], mat="rust", seg=16)
    can.cyl(0.0615, 0.01, (0, 0, 0.716), mat="dark", seg=16, bevel=0)
    studs(can, [p for p, _ in ring_of(10, 0.168, 10, 0.578)], 0.0125, "z")
    # Rust, where the old sheets have gone and new ones were put over them.
    for a0, a1, z0, z1, mat, out in ((-128, -70, 0.075, 0.27, "rust", 0.204), (-105, -48, 0.3, 0.46, "rust_dark", 0.204), (62, 118, 0.2, 0.45, "rust", 0.204), (130, 190, 0.08, 0.25, "rust_dark", 0.204), (200, 232, 0.24, 0.47, "rust", 0.204)):
        arc(can, [(out + 0.004, z0), (out + 0.004, z1)], a0, a1, 0.02, mat=mat, steps=6, bevel=0.004)
        for a in (a0 + 5, a1 - 5):
            w = math.radians(a)
            studs(can, [(math.cos(w) * (out + 0.003), math.sin(w) * (out + 0.003), z) for z in (z0 + 0.018, z1 - 0.018)], 0.0115, (math.cos(w), math.sin(w), 0))
    for z in (0.13, 0.4):
        can.lathe([(0.2, -0.021), (0.216, -0.021), (0.216, 0.021), (0.2, 0.021)], (0, 0, z), mat="steel_dark", seg=26, bevel=0.004)
        for a in (-62, 66, 180):
            w = math.radians(a)
            can.box((0.026, 0.05, 0.05), (math.cos(w) * 0.217, math.sin(w) * 0.217, z), (0, 0, a), mat="iron")
            can.bolt(0.013, 0.02, (math.cos(w) * 0.234, math.sin(w) * 0.234, z), (math.cos(w), math.sin(w), 0), "steel")
    # A flat plate wired across the front, with the target on it.
    can.hull([(x, y, z) for x in (0.16, 0.235) for y in (-0.152, 0.152) for z in (0.045, 0.475)], mat="steel_dark", bevel=0.008)
    studs(can, [(0.235, y, z) for y in (-0.127, 0.127) for z in (0.07, 0.17, 0.35, 0.45)], 0.0135, "x")
    middle = (0.2345, 0.004, 0.262)
    painted_ring(can, 0.122, 0.021, middle, seg=26)
    painted_ring(can, 0.078, 0.02, middle, seg=22)
    can.cyl(0.034, 0.008, (0.2365, 0.004, 0.262), axis="x", mat="red", seg=16, bevel=0)
    for y, z, long in ((-0.06, 0.157, 0.06), (0.016, 0.141, 0.085), (0.071, 0.165, 0.035), (0.03, 0.194, 0.03)):
        can.box((0.006, 0.011, long), (0.2365, y, z - long / 2 + 0.01), mat="white", bevel=0)
        can.cyl(0.0085, 0.006, (0.2365, y, z - long + 0.012), axis="x", mat="white", seg=7, bevel=0)
    # Some of them hit.
    for y, z, r in ((0.045, 0.3, 0.018), (-0.092, 0.215, 0.015), (-0.03, 0.395, 0.02), (0.098, 0.4, 0.014), (0.108, 0.118, 0.018), (-0.108, 0.405, 0.013), (-0.018, 0.247, 0.013)):
        can.ring(r, r * 0.36, (0.238, y, z), axis="x", mat="steel", seg=9, sides=5, squash=0.7)
        can.cyl(r, 0.01, (0.236, y, z), axis="x", mat="black", seg=9, bevel=0)
    # A tap, a gauge with a cracked face, and the pipe it used to be plumbed in with.
    can.rod((0, -0.19, 0.1), (0, -0.265, 0.1), 0.017, "brass", seg=10)
    can.rod((0, -0.255, 0.105), (0, -0.258, 0.06), 0.014, "brass", seg=10)
    can.cyl(0.012, 0.03, (0, -0.24, 0.122), mat="brass", seg=8)
    can.box((0.062, 0.013, 0.012), (0, -0.24, 0.14), (0, 0, 25), mat="red", bevel=0.004)
    can.cyl(0.04, 0.03, (-0.03, -0.212, 0.34), axis=(-0.14, -1, 0), mat="brass", seg=16)
    can.cyl(0.031, 0.008, (-0.0325, -0.229, 0.34), axis=(-0.14, -1, 0), mat="cream", seg=14, bevel=0)
    can.box((0.007, 0.006, 0.026), (-0.029, -0.234, 0.346), (0, 35, 0), mat="black", bevel=0)
    can.pipe([(-0.15, 0.08, 0.57), (-0.19, 0.105, 0.64), (-0.26, 0.14, 0.63), (-0.285, 0.155, 0.52)], 0.022, "copper", 9, 3)
    can.ring(0.0235, 0.008, (-0.285, 0.155, 0.52), axis=(-0.1, 0.05, -1), mat="copper", seg=10, sides=5)
    can.cyl(0.019, 0.01, (-0.286, 0.1555, 0.517), axis=(-0.1, 0.05, -1), mat="dark", seg=10, bevel=0)
    # Bricks under it, and what the rain has washed down.
    for x, y, turn in ((0.12, -0.13, 12), (0.1, 0.14, -20), (-0.15, 0.0, 85)):
        m.box((0.15, 0.08, 0.045), (x, y, 0.0225), (0, 0, turn), mat="stone", bevel=0.007)
    for x, y, r in ((0.02, -0.225, 0.05), (-0.2, -0.11, 0.055), (-0.08, 0.215, 0.05), (0.2, 0.03, 0.04)):
        m.dome(r, (x, y, 0), mat="moss", squash=(1.25, 0.9, 0.46), seg=8)


@model("foe_mound")
def mound(m):
    # A heap of dug earth with a hole in the top, and claw marks where something climbs out.
    luck = random.Random(11)
    around = 40
    waves = [(luck.uniform(0.6, 1.0), n, luck.random() * math.tau) for n in (2, 3, 5, 7, 11)]
    gullies = [luck.uniform(-1, 1) for _ in range(around)]

    def lump(a):
        return sum(w * math.sin(n * a + p) / n ** 0.8 for w, n, p in waves)
    # From the bottom of the hole, up over its lip and down the outside.
    rows = [(0.115, 0.13, 0.0), (0.125, 0.25, 0.3), (0.132, 0.33, 0.6), (0.152, 0.392, 0.9), (0.19, 0.41, 1.0), (0.226, 0.375, 1.0), (0.258, 0.31, 1.1),
            (0.294, 0.245, 1.2), (0.33, 0.18, 1.2), (0.37, 0.115, 1.2), (0.415, 0.055, 1.3), (0.45, 0.014, 1.2), (0.462, -0.002, 1.2)]
    grid = []
    for i, (r, z, rough) in enumerate(rows):
        row = []
        for j in range(around):
            a = math.tau * j / around
            groove = gullies[j] * 0.013 * (1 if 5 <= i <= 10 else 0)
            out = min(r * (1 + 0.03 * rough * lump(a)) + (luck.uniform(-0.008, 0.008) + groove) * rough, 0.485)
            high = z + ((0.012 * lump(a + 1) + luck.uniform(-0.011, 0.011) + groove) * rough if z > 0.03 else 0)
            if z > 0.33:       # The lip is lower in front, where it comes and goes.
                high -= 0.05 * max(math.cos(a), 0) ** 3
            row.append(Vector((math.cos(a) * out, math.sin(a) * out, high)))
        grid.append(row)
    # Damp streaks and dry ones, running down it.
    streaks = [luck.random() for _ in range(around)]
    for mat in ("black", "bark", "earth"):
        points, faces = [v for row in grid for v in row], []
        for i in range(len(rows) - 1):
            for j in range(around):
                k = (j + 1) % around
                a, b, c, d = (i + 1) * around + j, (i + 1) * around + k, i * around + k, i * around + j
                end = 6 + int(streaks[j - 3] * 6)       # Each streak runs down to here, and comes to a point.
                if streaks[j] < 0.34 and i == end:
                    faces.append((a, c, d) if mat == "bark" else (a, b, c) if mat == "earth" else None)
                elif mat == ("black" if i < 2 else "bark" if i < 4 or (streaks[j] < 0.34 and i < end) else "earth"):
                    faces.append((a, b, c, d))
        faces = [f for f in faces if f]
        used = sorted({v for f in faces for v in f})
        place = {v: n for n, v in enumerate(used)}
        m._solid([points[v] for v in used], [tuple(place[v] for v in f) for f in faces], (0, 0, 0), (0, 0, 0), mat, 0)
    m.cyl(0.13, 0.02, (0, 0, 0.135), mat="black", seg=14, bevel=0)

    def ground(a, r):
        """The spot on its outside at this angle, this far out."""
        j = int(round((a % math.tau) / math.tau * around)) % around
        for low, high in zip(grid[4:], grid[5:]):
            r0, r1 = math.hypot(low[j].x, low[j].y), math.hypot(high[j].x, high[j].y)
            if r0 <= r <= r1:
                return Vector((math.cos(a) * r, math.sin(a) * r, low[j].z + (high[j].z - low[j].z) * (r - r0) / (r1 - r0)))
        return Vector((math.cos(a) * r, math.sin(a) * r, 0 if r > 0.4 else grid[4][j].z))

    def clod(at, size, mat, flat=0.75):
        points = []
        for _ in range(12):
            way = Vector((luck.uniform(-1, 1), luck.uniform(-1, 1), luck.uniform(-1, 1))).normalized()
            points.append(Vector((way.x, way.y, way.z * flat)) * size * luck.uniform(0.88, 1.1))
        m.hull(points, at + Vector((0, 0, max(0, size * flat - at.z) * 0.4)), mat=mat, bevel=size * 0.16)
    # Clods that rolled down it, biggest at the bottom, and stones that came up with them.
    for i in range(26):
        r = 0.2 + 0.25 * luck.random() ** 0.6
        a = math.tau * (i + luck.random() * 0.7) / 26 * 5
        clod(ground(a, r), luck.uniform(0.024, 0.04) * (0.62 + r), ("earth", "bark", "earth")[i % 3])
    for a, r, size in ((-0.95, 0.37, 0.058), (0.42, 0.42, 0.045), (2.5, 0.36, 0.06), (-2.2, 0.42, 0.042), (1.5, 0.31, 0.04), (-0.42, 0.33, 0.034), (3.6, 0.29, 0.042)):
        clod(ground(a, r), size, "stone", 0.7)
    # Roots it had to dig through.
    for a, bend, long in ((0.85, 0.5, 0.13), (2.1, -0.6, 0.12), (-1.7, 0.4, 0.14), (3.9, 0.5, 0.11)):
        way, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * bend
        start = way * 0.17 + Vector((0, 0, 0.36))
        end = ground(a + bend * 0.45, 0.2 + long)
        m.pipe([start, start + way * 0.045 + Vector((0, 0, 0.075)), start + way * (0.03 + long * 0.5) + side * 0.06 + Vector((0, 0, 0.04)), end], 0.014, "wood_dark", 6, 3, r2=0.005)
    # Claw marks down the front.
    for a in (-0.27, -0.09, 0.09, 0.27):
        m.pipe([ground(a * (1.0 - i * 0.05), 0.185 + i * 0.03) for i in range(5 if abs(a) < 0.2 else 4)], 0.011, "wood_dark", 5, 2, r2=0.004)
    # Grass round the foot of it, where it hasn't been buried yet.
    for a in (-1.35, 1.9, 2.9, 3.7, 5.75, 0.9):
        at = Vector((math.cos(a) * 0.45, math.sin(a) * 0.45, 0.0))
        for i in range(6):
            w = a + luck.uniform(-1.2, 1.2)
            root = at + Vector((luck.uniform(-0.022, 0.022), luck.uniform(-0.022, 0.022), 0))
            m.rod(root, root + Vector((math.cos(w) * 0.03, math.sin(w) * 0.03, luck.uniform(0.07, 0.12))), 0.0095, "leaf" if i % 2 else "leaf_light", r2=0.001, seg=4)


# ---- In the air ----

@model("foe_repair_drone")
def repair_drone(m):
    # A toolbox that got itself a rotor, two arms and a bedside manner.
    box = m.part("box", (0, 0, 0.56))
    box.bobs(0.02)
    box.sways("x", 2.5, 2.7)
    box.box((0.25, 0.5, 0.17), (0, 0, -0.05), mat="rust")
    # The lid is round on top. The line under it is nearly a smile.
    lid = [(-0.128, 0.03), (0.128, 0.03), (0.128, 0.07), (0.1, 0.115), (0.05, 0.14), (-0.05, 0.14), (-0.1, 0.115), (-0.128, 0.07)]
    box.slab(lid, 0.51, plane="xz", mat="rust", bevel=0.007)
    box.box((0.262, 0.512, 0.018), (0, 0, 0.026), mat="dark", bevel=0.002)
    for y in (-0.19, 0.19):
        box.slab([(x * 1.035, 0.03 + (z - 0.03) * 1.05) for x, z in lid], 0.032, (0, y, 0), plane="xz", mat="rust_dark", bevel=0.004)
        box.box((0.262, 0.032, 0.165), (0, y, -0.05), mat="rust_dark", bevel=0.004)
        studs(box, [(0.131, y, z) for z in (-0.115, -0.005)], 0.0115, "x")
        studs(box, [(-0.131, y, z) for z in (-0.115, -0.005)], 0.0115, "-x")
    box.box((0.27, 0.52, 0.022), (0, 0, -0.13), mat="iron", bevel=0.005)
    # Its eye, between two clasps.
    eye(box, (0.132, 0, -0.045), 0.05, glow="glow_green", deep=0.04)
    box.hull([(0.12, y, z) for y in (-0.075, 0.075) for z in (0.015, 0.035)] + [(0.195, y, z) for y in (-0.052, 0.052) for z in (0.008, 0.02)], mat="rust", bevel=0.004)
    for y in (-0.125, 0.125):
        box.box((0.022, 0.05, 0.07), (0.134, y, 0.03), mat="steel", bevel=0.005)
        box.box((0.02, 0.032, 0.03), (0.146, y, 0.008), mat="steel_dark", bevel=0.004)
        box.box((0.025, 0.06, 0.014), (0.137, y, 0.062), mat="steel_dark", bevel=0.003)
    # A drawer that won't shut, with a screwdriver in it.
    box.box((0.02, 0.27, 0.05), (0.128, 0, -0.112), mat="rust_dark", bevel=0.004)
    both(lambda s: box.cyl(0.008, 0.02, (0.142, s * 0.09, -0.112), axis="x", mat="brass", seg=8))
    # On its back: a gas bottle, a reel of wire and a vent.
    box.cyl(0.05, 0.2, (-0.16, 0.1, -0.03), mat="green", seg=16, bevel=0.012)
    box.cyl(0.02, 0.05, (-0.16, 0.1, 0.09), mat="brass", seg=10)
    box.box((0.012, 0.05, 0.012), (-0.16, 0.1, 0.112), (0, 0, 20), mat="steel_dark", bevel=0.002)
    for z in (-0.09, 0.03):
        box.ring(0.051, 0.007, (-0.16, 0.1, z), mat="steel_dark", seg=16, sides=5)
    box.lathe([(0, -0.045), (0.068, -0.045), (0.068, -0.032), (0.05, -0.028), (0.05, 0.028), (0.068, 0.032), (0.068, 0.045), (0, 0.045)], (-0.175, -0.1, -0.04), axis="y", mat="copper", seg=16)
    box.rod((-0.12, -0.1, -0.04), (-0.18, -0.1, -0.04), 0.012, "steel_dark")
    both(lambda s: box.cyl(0.03, 0.012, (-0.175, -0.1 + s * 0.045, -0.04), axis="y", mat="steel_dark", seg=10))
    # A mast, and a rotor made of two bits of tin.
    box.lathe([(0, 0), (0.065, 0), (0.055, 0.02), (0.032, 0.032), (0.026, 0.055), (0, 0.055)], (0, 0, 0.135), mat="iron", seg=16)
    box.rod((0, 0, 0.17), (0, 0, 0.36), 0.0165, "steel", seg=10)
    box.coil((0, 0, 0.19), (0, 0, 0.27), 0.026, 3, 0.006, "steel_dark", 5)
    rotor = box.part("rotor", (0, 0, 0.36))
    rotor.spins("z", 2.4)
    rotor.cyl(0.034, 0.045, mat="rust", seg=12)
    rotor.dome(0.026, (0, 0, 0.022), mat="steel", seg=10)
    for turn in (0, 180):
        w = math.radians(turn)
        way, side = Vector((-math.sin(w), math.cos(w), 0)), Vector((math.cos(w), math.sin(w), 0))
        rotor.rod(way * 0.02, way * 0.09, 0.012, "steel_dark", seg=8)
        blade = []
        for d, wide, lean in ((0.07, 0.03, 0.016), (0.14, 0.055, 0.02), (0.26, 0.066, 0.016), (0.315, 0.056, 0.012), (0.33, 0.03, 0.007)):
            for e in (-1, 1):
                blade += [way * d + side * wide / 2 * e + Vector((0, 0, lean * e * 0.7 + t)) for t in (-0.005, 0.005)]
        rotor.hull(blade, mat="steel", bevel=0.002)
        rotor.box((0.06, 0.03, 0.013), way * 0.3, (0, -11, turn), mat="red", bevel=0.002)

    def arm(s):
        way = "y" if s > 0 else "-y"
        box.cyl(0.055, 0.03, (0.0, s * 0.262, -0.03), axis="y", mat="iron", seg=14)
        box.cyl(0.026, 0.016, (0.0, s * 0.258, 0.075), axis="y", mat="iron", seg=12)
        box.dome(0.019, (0.0, s * 0.266, 0.075), axis=way, mat="glow_green", seg=10)
        upper = box.part("arm_" + ("left" if s > 0 else "right"), (0.0, s * 0.29, -0.03))
        upper.sways("y", 7, 2.1, 0.0 if s > 0 else 0.45)
        upper.ball(0.036, mat="steel_dark", seg=12)
        elbow = Vector((-0.03, s * 0.055, -0.15))
        upper.beam((0, 0, 0), elbow, (0.034, 0.034), "iron")
        upper.rod((0.022, s * 0.01, -0.02), elbow + Vector((0.03, 0, 0.03)), 0.008, "chrome", seg=7)
        fore = upper.part("fore_" + ("left" if s > 0 else "right"), elbow)
        fore.sways("y", 9, 1.6, 0.3 if s > 0 else 0.8)
        fore.cyl(0.031, 0.05, axis="y", mat="steel_dark", seg=12)
        fore.bolt(0.016, 0.062, (0, 0, 0), "y", "steel")
        return fore
    # A spanner on the right, as big as it can lift.
    spanner = arm(-1)
    jaws = [(-0.02, -0.014), (0.13, -0.014), (0.152, -0.043), (0.196, -0.05), (0.224, -0.034), (0.186, -0.017), (0.176, 0.003), (0.19, 0.021), (0.228, 0.032), (0.202, 0.053), (0.156, 0.046), (0.13, 0.016), (-0.02, 0.016)]
    spanner.slab(jaws, 0.024, turn=(0, 28, 0), plane="xz", mat="steel", bevel=0.003)
    spanner.slab([(0.01, -0.007), (0.11, -0.007), (0.11, 0.008), (0.01, 0.008)], 0.029, turn=(0, 28, 0), plane="xz", mat="steel_dark", bevel=0.002)
    # A claw on the left, with a spark in it.
    claw = arm(1)
    claw.beam((0, 0, 0), (0.095, -0.012, -0.075), (0.03, 0.03), "iron")
    claw.cyl(0.033, 0.026, (0.1, -0.012, -0.079), axis=(0.78, -0.1, -0.62), mat="steel_dark", seg=12)
    for a in (0, 120, 240):
        w = math.radians(a)
        out = Vector((0.62 * math.sin(w), math.cos(w), 0.78 * math.sin(w)))
        on, palm = Vector((0.78, -0.1, -0.62)).normalized(), Vector((0.105, -0.012, -0.083))
        claw.pipe([palm + out * 0.022, palm + out * 0.052 + on * 0.035, palm + out * 0.044 + on * 0.075, palm + out * 0.012 + on * 0.105], 0.0125, "steel", 6, 2, r2=0.005)
    claw.rod((0.1, -0.012, -0.08), (0.146, -0.017, -0.117), 0.009, "brass", r2=0.004, seg=7)
    claw.ball(0.0125, (0.15, -0.018, -0.12), mat="glow_green", seg=8)
    m.joint("muzzle", (0.17, 0, -0.045), on=box)


# ---- On wheels and on water ----

@model("foe_rocket_truck")
def rocket_truck(m):
    # An old army lorry with a rack of rockets where the potatoes used to go.
    for i, x in enumerate((0.3, -0.165, -0.36)):
        def pair(s, x=x, i=i):
            w = m.part("wheel_%d%s" % (i, "l" if s > 0 else "r"), (x, s * 0.195, 0.1))
            w.rolls(0.1)
            tyre(w, 0.1, 0.085, s)
        both(pair)
        m.cyl(0.02, 0.36, (x, 0, 0.1), axis="y", mat="iron", seg=8, bevel=0)
        m.box((0.06, 0.07, 0.06), (x, 0, 0.105), mat="iron")
    truck = m.part("truck")
    truck.bobs(0.007)
    both(lambda s: truck.box((0.86, 0.035, 0.06), (-0.02, s * 0.09, 0.176), mat="rust_dark"))
    truck.box((0.5, 0.2, 0.04), (0.15, 0, 0.17), mat="rust_dark")
    # The bonnet, its grille, and one good headlamp.
    truck.box((0.23, 0.22, 0.13), (0.3, 0, 0.255), mat="rust", taper=(0.98, 0.84))
    truck.box((0.22, 0.07, 0.02), (0.3, 0, 0.323), mat="rust_dark", taper=(0.95, 0.7))
    both(lambda s: truck.vents((0.14, 0.05), 3, (0.3, s * 0.108, 0.26), (0, 0, 90 * s), mat="dark"))
    truck.box((0.03, 0.2, 0.15), (0.42, 0, 0.245), mat="iron")
    for y in (-0.075, -0.05, 0.05, 0.075):
        truck.box((0.012, 0.011, 0.12), (0.438, y, 0.245), mat="steel", bevel=0)
    eye(truck, (0.436, 0, 0.252), 0.033)
    for s, glow in ((-1, "glow_amber"), (1, "dark")):
        truck.cyl(0.034, 0.045, (0.405, s * 0.14, 0.255), axis="x", mat="iron", seg=12)
        truck.rod((0.405, s * 0.08, 0.235), (0.405, s * 0.13, 0.245), 0.013, "iron", seg=6)
        truck.dome(0.026, (0.426, s * 0.14, 0.255), axis="x", mat=glow, squash=(1, 1, 0.5), seg=10)
    truck.box((0.035, 0.44, 0.045), (0.465, 0, 0.15), mat="iron")
    both(lambda s: truck.box((0.06, 0.03, 0.04), (0.44, s * 0.09, 0.16), mat="iron"))
    both(lambda s: truck.ring(0.014, 0.005, (0.478, s * 0.13, 0.133), axis="y", mat="steel", seg=8, sides=5))
    # Mudguards over the front wheels, running back into a step.
    both(lambda s: arc(truck, [(0.122, -0.055 - (0.035 if s > 0 else 0)), (0.122, 0.055 + (0.035 if s < 0 else 0))], -66, 78, 0.016, (0.3, s * 0.19, 0.1), "rust_dark", 7, 0.004, "y"))
    both(lambda s: truck.box((0.19, 0.09, 0.018), (0.11, s * 0.185, 0.143), mat="rust_dark"))
    both(lambda s: truck.box((0.12, 0.02, 0.06), (0.1, s * 0.155, 0.17), mat="rust_dark", bevel=0))
    # The cab.
    truck.box((0.19, 0.36, 0.14), (0.095, 0, 0.255), mat="rust")
    truck.hull([(x, y, z) for y in (-0.178, 0.178) for x, z in ((0.0, 0.32), (0.19, 0.32))] + [(x, y, z) for y in (-0.158, 0.158) for x, z in ((0.008, 0.455), (0.152, 0.455))], mat="rust_dark", bevel=0.006)
    truck.box((0.2, 0.36, 0.03), (0.082, 0, 0.462), mat="rust", taper=(0.88, 0.9))
    truck.box((0.05, 0.34, 0.012), (0.185, 0, 0.458), (0, 16, 0), mat="rust")
    for y in (-0.077, 0.077):
        truck.box((0.012, 0.125, 0.09), (0.174, y, 0.387), (0, -15.5, 0), mat="glass_dark", bevel=0.003)
    truck.dome(0.017, (0.176, -0.09, 0.39), axis=(1, 0, 0.27), mat="glow_red", squash=(1, 1, 0.6), seg=10)
    truck.box((0.014, 0.022, 0.105), (0.177, 0, 0.387), (0, -15.5, 0), mat="rust", bevel=0.003)

    def door(s):
        truck.hull([(x, s * (0.176 - (z - 0.32) * 0.148) + s * d, z) for d in (0, 0.006) for x, z in ((0.035, 0.335), (0.15, 0.335), (0.135, 0.435), (0.035, 0.435))], mat="glass_dark", bevel=0.002)
        truck.box((0.145, 0.012, 0.115), (0.09, s * 0.181, 0.255), mat="rust")
        truck.box((0.035, 0.012, 0.01), (0.04, s * 0.19, 0.285), mat="steel", bevel=0.003)
        truck.rod((0.175, s * 0.175, 0.33), (0.2, s * 0.225, 0.355), 0.005, "iron", seg=5)
        truck.box((0.01, 0.036, 0.055), (0.2, s * 0.228, 0.365), mat="iron", bevel=0.003)
    both(door)
    # The back: a floor, boards down the sides, and posts to hold them.
    truck.box((0.45, 0.4, 0.03), (-0.24, 0, 0.215), mat="iron")

    def boards(s):
        for z in (0.255, 0.315):
            truck.box((0.45, 0.02, 0.053), (-0.24, s * 0.195, z), mat="rust")
        for x in (-0.445, -0.31, -0.17, -0.035):
            truck.box((0.026, 0.02, 0.15), (x, s * 0.208, 0.283), mat="rust_dark", bevel=0)
        truck.box((0.11, 0.075, 0.012), (-0.265, s * 0.19, 0.205), mat="rust_dark", bevel=0.003)
    both(boards)
    for x in (-0.455, -0.025):
        for z in (0.255, 0.315):
            truck.box((0.02, 0.37, 0.053), (x, 0, z), mat="rust")
    both(lambda s: truck.box((0.018, 0.022, 0.14), (-0.468, s * 0.1, 0.283), mat="rust_dark", bevel=0.004))
    both(lambda s: truck.dome(0.014, (-0.46, s * 0.165, 0.225), axis="-x", mat="glow_red", seg=8))
    # The rack, tipped back to fire over the cab.
    rack = truck.part("rack", (-0.25, 0, 0.44), (0, -13, 0))
    both(lambda s: truck.beam((-0.33, s * 0.12, 0.23), (-0.3, s * 0.12, 0.4), (0.026, 0.026), "iron"))
    both(lambda s: truck.beam((-0.13, s * 0.12, 0.23), (-0.12, s * 0.12, 0.45), (0.026, 0.026), "iron"))
    for x in (-0.13, 0.11):
        for z in (-0.043, 0.038, 0.119):
            rack.box((0.024, 0.36, 0.014), (x, 0, z), mat="iron", bevel=0.003)
        both(lambda s: rack.box((0.024, 0.02, 0.19), (x, s * 0.172, 0.04), mat="iron", bevel=0))
    for row, z in enumerate((-0.003, 0.078)):
        for y in (-0.126, -0.042, 0.042, 0.126):
            x = 0.012 if row else 0.05
            rack.lathe([(0, -0.225), (0.022, -0.225), (0.0345, -0.2), (0.0345, 0.11)], (x, y, z), axis="x", mat="white" if row else "steel", seg=9)
            rack.lathe([(0.0345, 0.095), (0.0385, 0.1), (0.0365, 0.13), (0.026, 0.18), (0, 0.226)], (x, y, z), axis="x", mat="red", seg=9)
            for a in (45, 135, 225, 315):
                w = math.radians(a)
                rack.box((0.07, 0.008, 0.03), (x - 0.185, y + math.cos(w) * 0.043, z + math.sin(w) * 0.043), (a - 90, 0, 0), mat="red", bevel=0, taper=(0.55, 1), shift=(-0.014, 0))
    m.joint("muzzle", (0.25, 0, 0.078), on=rack)
    # An exhaust, a jerrycan and an aerial.
    truck.pipe([(0.03, 0.2, 0.145), (-0.013, 0.215, 0.2), (-0.012, 0.215, 0.39)], 0.016, "iron", 8, 3)
    truck.tube(0.022, 0.12, 0.007, (-0.012, 0.215, 0.43), mat="steel_dark", seg=10)
    truck.box((0.075, 0.04, 0.095), (0.12, -0.208, 0.197), mat="olive")
    truck.cyl(0.01, 0.018, (0.143, -0.208, 0.252), mat="iron", seg=8)
    aerial = truck.part("aerial", (0.02, -0.14, 0.475))
    aerial.sways("y", 9, 1.1)
    aerial.rod((0, 0, 0), (-0.04, 0, 0.2), 0.005, "steel_dark", seg=5)
    aerial.box((0.055, 0.004, 0.034), (-0.064, 0, 0.18), (0, -10, 0), mat="red", bevel=0)


@model("foe_skiff")
def skiff(m):
    # A flat rusty boat with an aeroplane's back end, two guns and shark's teeth.
    boat = m.part("boat")
    boat.bobs(0.012)
    boat.sways("x", 1.6, 2.9)
    # The hull is wider at the top, and comes up at the front.
    ribs = [(-0.45, 0.012, 0.165, 0.205, 0.15), (-0.2, 0.0, 0.18, 0.235, 0.15), (0.08, 0.0, 0.18, 0.238, 0.152), (0.25, 0.012, 0.165, 0.222, 0.165), (0.37, 0.05, 0.135, 0.19, 0.185), (0.465, 0.115, 0.1, 0.15, 0.205)]

    def rim(x, high=0.0, out=0.0):
        for (x0, _, _, w0, z0), (x1, _, _, w1, z1) in zip(ribs, ribs[1:]):
            if x0 <= x <= x1:
                f = (x - x0) / (x1 - x0)
                return Vector((x, w0 + (w1 - w0) * f + out, z0 + (z1 - z0) * f + high))
    points = []
    for x, low, w, top, z in ribs:
        points += [(x, -top, z), (x, -w, low), (x, w, low), (x, top, z)]
    faces = [(3, 2, 1, 0), (20, 21, 22, 23)]
    for i in range(5):
        for j in range(4):
            a, b = i * 4 + j, i * 4 + (j + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    boat._solid(points, faces, (0, 0, 0), (0, 0, 0), "rust", 0.008)
    both(lambda s: boat.pipe([(v.x, s * v.y, v.z) for v in (rim(x, 0.012) for x in (-0.45, -0.32, -0.2, -0.06, 0.08, 0.17, 0.25, 0.31, 0.37, 0.42, 0.465))], 0.0175, "rust", 7, 1))
    boat.pipe([(0.465, y, 0.218) for y in (-0.15, 0, 0.15)], 0.0175, "rust", 7, 1)
    boat.pipe([(-0.45, y, 0.163) for y in (-0.205, 0, 0.205)], 0.0175, "rust", 7, 1)
    both(lambda s: boat.pipe([(v.x, s * v.y, v.z) for v in (rim(x, -0.062, -0.014) for x in (-0.45, -0.2, 0.08, 0.25, 0.37, 0.45))], 0.009, "rust_dark", 6, 1))
    # A tread-plate deck, and a covered nose.
    boat.box((0.58, 0.4, 0.014), (-0.12, 0, 0.155), mat="steel_dark", bevel=0.003)
    for i in range(7):
        for j in range(5):
            if i > 1 or abs(j - 2) > 1:
                boat.box((0.034, 0.008, 0.005), (-0.13 + i * 0.047, -0.14 + j * 0.07, 0.1635), (0, 0, 45 if (i + j) % 2 else -45), mat="steel", bevel=0)
    boat.hull([(0.19, y, z) for y in (-0.215, 0.215) for z in (0.15, 0.185)] + [(0.37, y, z) for y in (-0.18, 0.18) for z in (0.17, 0.205)] + [(0.455, y, z) for y in (-0.14, 0.14) for z in (0.19, 0.216)], mat="rust_dark", bevel=0.006)

    def teeth(s):
        # Painted on, by somebody who'd never seen a shark.
        for i in range(5):
            x = 0.262 + i * 0.044
            low = rim(x + 0.006, -0.094)
            a, b = rim(x - 0.0225, -0.026), rim(min(x + 0.0225, 0.464), -0.026)
            boat.hull([(v.x, s * (v.y - 0.012 + d), v.z) for v in (a, b) for d in (0, 0.013)] + [(low.x, s * (low.y - 0.036 + d), low.z + 0.004) for d in (0, 0.012)], mat="white", bevel=0)
        spot = rim(0.195, -0.052, -0.006)
        boat.cyl(0.037, 0.012, (spot.x, s * spot.y, spot.z), axis=(0.1, s, -0.42), mat="white", seg=14, bevel=0)
        boat.cyl(0.0175, 0.018, (spot.x + 0.008, s * spot.y, spot.z), axis=(0.1, s, -0.42), mat="black", seg=10, bevel=0)
        # A gun each side, on a pin.
        gun = boat.part("gun_" + ("left" if s > 0 else "right"), (0.275, s * 0.115, 0.262))
        boat.cyl(0.03, 0.02, (0.275, s * 0.115, 0.205), mat="iron", seg=12)
        boat.cyl(0.016, 0.06, (0.275, s * 0.115, 0.232), mat="steel_dark", seg=10)
        gun.box((0.13, 0.05, 0.055), (-0.01, 0, 0), mat="gunmetal")
        gun.box((0.06, 0.03, 0.015), (-0.01, 0, 0.034), mat="steel_dark")
        gun.box((0.05, 0.05, 0.06), (-0.01, s * 0.045, -0.008), mat="olive")
        gun.cyl(0.02, 0.1, (0.095, 0, 0.002), axis="x", mat="steel_dark", seg=10)
        for x in (0.07, 0.095, 0.12):
            gun.ring(0.02, 0.005, (x, 0, 0.002), axis="x", mat="gunmetal", seg=10, sides=5)
        gun.tube(0.0145, 0.07, 0.005, (0.17, 0, 0.002), axis="x", mat="steel", seg=10)
        both(lambda t: gun.rod((-0.07, t * 0.014, 0.01), (-0.105, t * 0.022, 0.025), 0.007, "leather", seg=6))
    both(teeth)
    # A searchlight between them, which is what it sees with.
    boat.cyl(0.02, 0.05, (0.36, 0, 0.225), mat="iron", seg=10)
    eye(boat, (0.37, 0, 0.268), 0.036, deep=0.05)
    # Where the driver would sit.
    boat.box((0.13, 0.17, 0.11), (-0.045, 0, 0.21), mat="rust")
    boat.box((0.13, 0.16, 0.035), (-0.035, 0, 0.28), mat="leather", bevel=0.01)
    boat.box((0.035, 0.16, 0.16), (-0.105, 0, 0.36), (0, -10, 0), mat="leather", bevel=0.01)
    boat.box((0.02, 0.17, 0.17), (-0.127, 0, 0.36), (0, -10, 0), mat="steel_dark")
    boat.ball(0.018, (0.04, 0.1, 0.164), mat="iron", seg=8)
    lever = boat.part("lever", (0.04, 0.1, 0.17))
    lever.sways("y", 8, 2.3)
    lever.rod((0, 0, 0), (0.02, 0, 0.17), 0.007, "steel", seg=6)
    lever.ball(0.0155, (0.02, 0, 0.175), mat="red", seg=8)
    # The engine, on a stand behind.
    both(lambda s: boat.beam((-0.18, s * 0.11, 0.16), (-0.225, s * 0.045, 0.36), (0.022, 0.022), "rust_dark"))
    both(lambda s: boat.beam((-0.36, s * 0.13, 0.16), (-0.27, s * 0.045, 0.36), (0.022, 0.022), "rust_dark"))
    boat.box((0.13, 0.1, 0.1), (-0.235, 0, 0.4), mat="iron")
    for s in (-1, 1):
        for x in (-0.265, -0.205):
            boat.rod((x, s * 0.03, 0.42), (x, s * 0.095, 0.47), 0.027, "steel_dark", seg=9)
            boat.rod((x, s * 0.083, 0.461), (x, s * 0.1, 0.474), 0.031, "steel", seg=9)
        boat.pipe([(-0.205, s * 0.042, 0.38), (-0.18, s * 0.1, 0.36), (-0.25, s * 0.13, 0.35)], 0.012, "copper", 6, 3)
    boat.cyl(0.022, 0.08, (-0.32, 0, 0.43), axis="x", mat="steel", seg=10)
    # The propeller, in its cage.
    hub, r = Vector((-0.355, 0, 0.43)), 0.245
    blades = boat.part("propeller", hub)
    blades.spins("x", 2.6)
    blades.lathe([(0, -0.03), (0.034, -0.03), (0.034, 0.012), (0.02, 0.038), (0, 0.044)], axis="-x", mat="red", seg=12)
    for a in (90, 210, 330):
        w = math.radians(a)
        way, side = Vector((0, math.cos(w), math.sin(w))), Vector((0, -math.sin(w), math.cos(w)))
        blade = []
        for d, wide, lean in ((0.02, 0.03, 0.017), (0.09, 0.056, 0.02), (0.17, 0.058, 0.013), (0.21, 0.04, 0.008)):
            for e in (-1, 1):
                blade += [way * d + side * wide / 2 * e + Vector((lean * e + t, 0, 0)) for t in (-0.004, 0.004)]
        blades.hull(blade, mat="steel", bevel=0.002)
        tip = way * 0.2
        blades.box((0.024, 0.05, 0.022), tip, (a - 90, 0, 0), mat="yellow", bevel=0)
    front, back = -0.315, -0.41
    for x in (front, back):
        boat.ring(r, 0.0115, (x, 0, hub.z), axis="x", mat="rust", seg=28, sides=6)
        boat.ring(r * 0.55, 0.0065, (x, 0, hub.z), axis="x", mat="rust", seg=20, sides=5)
        for i in range(8):
            w = math.tau * (i + 0.5) / 8
            boat.rod((x, math.cos(w) * 0.03, hub.z + math.sin(w) * 0.03), (x, math.cos(w) * r, hub.z + math.sin(w) * r), 0.0062, "rust", seg=5)
        boat.ring(0.034, 0.0075, (x, 0, hub.z), axis="x", mat="rust", seg=12, sides=5)
    for i in range(12):
        w = math.tau * i / 12
        boat.rod((front, math.cos(w) * r, hub.z + math.sin(w) * r), (back, math.cos(w) * r, hub.z + math.sin(w) * r), 0.007, "rust", seg=5)
    for x in (front, back):
        both(lambda s: boat.beam((x, s * 0.15, 0.155), (x, s * 0.13, 0.225), (0.022, 0.022), "rust_dark"))
    # Two rudders behind it.
    for y in (-0.095, 0.095):
        rudder = boat.part("rudder_" + ("left" if y > 0 else "right"), (-0.425, y, hub.z))
        rudder.sways("z", 13, 2.2)
        rudder.box((0.08, 0.012, 0.3), (-0.03, 0, 0), mat="rust_dark", bevel=0.004)
        rudder.cyl(0.0085, 0.4, (0.002, 0, -0.03), mat="iron", seg=7, bevel=0)
        rudder.box((0.081, 0.0135, 0.04), (-0.03, 0, 0.09), mat="cream", bevel=0)
    # A spare can, and a rope.
    boat.box((0.07, 0.05, 0.1), (0.1, -0.165, 0.21), (0, 0, 10), mat="red")
    boat.cyl(0.011, 0.02, (0.12, -0.162, 0.265), mat="iron", seg=8)
    for i, big in enumerate((0.046, 0.042, 0.047)):
        boat.ring(big, 0.0105, (0.11, 0.15, 0.172 + i * 0.017), mat="rope", seg=14, sides=5)
    m.joint("muzzle", (0.49, 0, 0.264), on=boat)
