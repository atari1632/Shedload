"""Enemies of the High Wires, a moor with too many pylons on it, and of Lights Out, a mine."""
import math
import random

from kit import both, model, ring_of, stride
from mathutils import Euler, Vector
from shapes_foes_a import _closed, _rows, bead, crawler, grille, screw, shell, studs, sweep
from shapes_foes_b import Spine, scuttle
from shapes_foes_snow_ash import crust, packed, shingle, spread


# ---- Shapes that only these need ----

def strut(p, a, b, wide, mat):
    """A thin square bar whose ends are hidden in something else, so it has none."""
    way = (b - a).normalized()
    u = way.cross(Vector((0, 0, 1)))
    u = (u if u.length > 1e-3 else Vector((0, 1, 0))).normalized() * wide / 2
    v = way.cross(u)
    points = [end + u * i + v * j for end in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p._solid(points, [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)], (0, 0, 0), (0, 0, 0), mat, 0)


def lattice(p, a, b, wide, far, bays, rail=0.016, mat="storm", brace="gunmetal", cross=False, side=(0, 1, 0)):
    """Four rails with braces between them, like the leg of a pylon. It's `wide` across where it starts and `far` at its
    other end. `cross` braces it both ways."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    u = Vector(side)
    u = (u - way * u.dot(way)).normalized()
    v = way.cross(u)

    def spot(t, k):
        w = (wide + (far - wide) * t) / 2
        i, j = ((-1, -1), (1, -1), (1, 1), (-1, 1))[k % 4]
        return a + (b - a) * t + u * i * w + v * j * w
    thin = rail * 0.74
    for k in range(4):
        p.beam(spot(0, k), spot(1, k), (rail, rail), mat, 0)
        for n in range(bays):
            t0, t1 = n / bays, (n + 1) / bays
            if n < bays - 1:
                strut(p, spot(t1, k), spot(t1, k + 1), thin, brace)
            if cross or (n + k) % 2 == 0:
                strut(p, spot(t0, k), spot(t1, k + 1), thin, brace)
            if cross or (n + k) % 2:
                strut(p, spot(t0, k + 1), spot(t1, k), thin, brace)


def china(p, a, b, r, discs, mat="white", seg=12, r2=None, cap="steel_dark"):
    """A stack of insulators from one point to another, with a metal cap at each end."""
    a, b = Vector(a), Vector(b)
    long = (b - a).length
    r2 = r if r2 is None else r2
    end = min(long * 0.09, 0.02) if cap else 0
    step = (long - end * 2) / discs
    line = [(0, 0)]
    for i in range(discs):
        z, w = i * step, r + (r2 - r) * (i / max(discs - 1, 1))
        line += [(w * 0.62, z), (w, z + step * 0.3), (w * 0.93, z + step * 0.58)]
    line += [(r2 * 0.62, discs * step), (0, discs * step)]
    way = (b - a) / long
    p.lathe(line, a + way * end, axis=way, mat=mat, seg=seg)
    if cap:
        for at, w in ((a + way * end * 0.6, r), (b - way * end * 0.6, r2)):
            p.cyl(w * 0.7, end * 1.4, at, axis=way, mat=cap, seg=seg, bevel=0)


def lamp(p, at, r, axis="x", rim="steel_dark", glow="glow_red", deep=0.9):
    """A lamp in a rim, for looking at you."""
    way = Vector({"x": (1, 0, 0), "-x": (-1, 0, 0), "z": (0, 0, 1)}[axis] if isinstance(axis, str) else axis).normalized()
    at = Vector(at)
    p.lathe([(0, -deep * r), (r * 1.3, -deep * r), (r * 1.4, 0), (r * 1.3, r * 0.28), (r * 1.04, r * 0.3), (r * 1.0, 0), (0, 0)], at, axis=way, mat=rim, seg=12)
    p.dome(r * 1.02, at, axis=way, mat=glow, squash=(1, 1, 0.55), seg=10)


def winding(p, a, b, r, turns, mat="copper", seg=16, r2=None):
    """Thick wire wound round something straight."""
    a, b = Vector(a), Vector(b)
    long = (b - a).length
    r2 = r if r2 is None else r2
    step = long / turns
    line = [(0, 0)]
    for i in range(turns):
        w = r + (r2 - r) * (i + 0.5) / turns
        line += [(w - step * 0.24, i * step), (w, i * step + step * 0.27), (w, i * step + step * 0.73)]
    line += [(r2 - step * 0.24, long), (0, long)]
    p.lathe(line, a, axis=b - a, mat=mat, seg=seg)


def wound(p, line, turns, mat="copper", seg=10, deep=0.17):
    """The same round something that curves. `line` is points with a radius each."""
    rows = _rows(line, 4)
    far = [0.0]
    for a, b in zip(rows, rows[1:]):
        far.append(far[-1] + (b[0] - a[0]).length)
    points, count, i = [], turns * 3, 0
    for n in range(count + 1):
        want = far[-1] * n / count
        while i < len(rows) - 2 and far[i + 1] < want:
            i += 1
        t = (want - far[i]) / max(far[i + 1] - far[i], 1e-6)
        c, side, up = (rows[i][k].lerp(rows[i + 1][k], t) for k in (0, 2, 3))
        r = rows[i][4] + (rows[i + 1][4] - rows[i][4]) * t
        r *= 1 if n % 3 else 1 - deep
        points += [c + (side * math.cos(math.tau * k / seg) + up * math.sin(math.tau * k / seg)) * r for k in range(seg)]
    faces = [(n * seg + k, n * seg + (k + 1) % seg, (n + 1) * seg + (k + 1) % seg, (n + 1) * seg + k) for n in range(count) for k in range(seg)]
    faces += [tuple(range(seg)), tuple(range(count * seg, count * seg + seg))]
    _closed(p, points, faces, mat)


def hoop(p, line, a, b, begin, end, mat, flare=0.014, thick=0.014, seg=9, bevel=0.005):
    """A plate round part of a `sweep` of the same points, from `a` to `b` along them, which stands out more towards `b`."""
    def at(t):
        i = min(int(t), len(line) - 2)
        return [u + (v - u) * (t - i) for u, v in zip(line[i], line[i + 1])]
    spots = [at(a + (b - a) * k / 2) for k in range(3)]
    for k, spot in enumerate(spots):
        spot[3] += 0.004 + flare * k / 2
        spot[4] += 0.004 + flare * k / 2
    spots = [tuple(spot) for spot in spots]
    if spots[-1][2] < spots[0][2] - 0.05:      # `shell` goes by which way it runs, so it always runs up.
        spots.reverse()
    shell(p, spots, begin, end, thick, mat, seg=seg, smooth=1, bevel=bevel)


def zap(p, a, b, kinks, jag, r, luck, mat="glow_cyan", r2=None):
    """A crooked line of lightning from one point to another."""
    a, b = Vector(a), Vector(b)
    line = [a]
    for i in range(1, kinks + 1):
        off = Vector((luck.uniform(-1, 1), luck.uniform(-1, 1), luck.uniform(-1, 1)))
        line.append(a.lerp(b, i / (kinks + 1)) + off * jag)
    p.pipe(line + [b], r, mat, 4, smooth=1, r2=r2 or r * 0.6)


def spark(p, r, count, luck, at=(0, 0, 0), mat="glow_cyan", heart="glow_white", thick=0.1):
    """A burst of lightning, crackling every way."""
    at = Vector(at)
    bead(p, r * 0.34, at, heart, seg=8)
    for i in range(count):
        z = 1 - 2 * (i + 0.5) / count
        a = math.pi * (3 - math.sqrt(5)) * i + luck.random() * 0.6
        way = Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z)) * r * luck.uniform(0.75, 1.15)
        bend = Vector((luck.uniform(-1, 1), luck.uniform(-1, 1), luck.uniform(-1, 1))) * r * 0.2
        p.pipe([at + way * 0.15, at + way * 0.55 + bend, at + way], r * thick, mat, 4, smooth=1, r2=r * thick * 0.25)


def gem(p, at, way, r, long, mat="crystal", seg=6, turn=0.0, tip=0.34, bevel=0.004):
    """A crystal, growing out of `at`."""
    way = Vector(way).normalized()
    p.cyl(r * 0.8, long * (1 - tip), Vector(at) + way * long * (1 - tip) / 2, axis=way, mat=mat, r2=r, seg=seg, bevel=0)
    p.lathe([(0, 0), (r, 0), (r * 0.34, long * tip * 0.82), (0, long * tip)], Vector(at) + way * long * (1 - tip - 0.001), axis=way, mat=mat, seg=seg, bevel=bevel)


def lump(p, at, r, mat, luck, flat=0.8):
    """A bit of broken rock."""
    points = []
    for i in range(11):
        z = 1 - 2 * (i + 0.5) / 11
        a = math.pi * (3 - math.sqrt(5)) * i + luck.random()
        w = r * luck.uniform(0.8, 1.15)
        points.append((math.cos(a) * math.sqrt(1 - z * z) * w, math.sin(a) * math.sqrt(1 - z * z) * w, z * w * flat))
    p.hull(points, at, (0, 0, luck.random() * 360), mat, 0)


def warning(p, at, r, turn=(0, 0, 0)):
    """The yellow triangle that says it will kill you. It faces +X."""
    base = Euler([math.radians(a) for a in turn]).to_matrix()
    p.slab([(0, r), (-r * 0.94, -r * 0.66), (r * 0.94, -r * 0.66)], 0.012, at, turn, "yz", "yellow", 0.002)
    p.slab([(r * 0.14, r * 0.56), (-r * 0.28, -r * 0.06), (-r * 0.02, 0.0), (-r * 0.16, -r * 0.5), (r * 0.28, r * 0.14), (r * 0.04, r * 0.1)], 0.008, Vector(at) + base @ Vector((0.006, 0, 0)), turn, "yz", "black", 0)


# ---- The High Wires ----

@model("foe_wire_walker")
def wire_walker(m):
    # A pylon that went for a walk, with a coil gun where its head would be.
    luck = random.Random(3)
    body = m.part("body", (0, 0, 0.63))
    body.bobs(0.022)
    body.box((0.17, 0.2, 0.06), (-0.01, 0, 0.02), mat="storm")
    body.box((0.13, 0.27, 0.035), (-0.01, 0, 0.015), mat="gunmetal")
    body.box((0.13, 0.13, 0.04), (-0.01, 0, -0.025), mat="gunmetal", taper=(1.3, 1.3))
    studs(body, [(0.076, y, 0.025) for y in (-0.075, 0.075)], 0.012, "x", "steel")
    warning(body, (0.08, 0, 0.022), 0.034)
    # The arms that used to carry the wires, with china hanging from their ends.
    for s in (-1, 1):
        tip = Vector((-0.03, s * 0.36, 0.085))
        for x in (-0.07, 0.03):
            body.beam((x, s * 0.09, 0.03), tip, (0.017, 0.017), "storm", 0.003)
            body.beam((x, s * 0.07, 0.115), tip, (0.017, 0.017), "storm", 0.003)
            for a, b in ((0.0, 0.36), (0.36, 0.7)):
                low, high = Vector((x, s * 0.09, 0.03)), Vector((x, s * 0.07, 0.115))
                body.beam(low.lerp(tip, a), high.lerp(tip, b), (0.011, 0.011), "gunmetal", 0)
                body.beam(low.lerp(tip, b), high.lerp(tip, b), (0.011, 0.011), "gunmetal", 0)
        for t in (0.36, 0.7):
            body.beam(Vector((-0.07, s * 0.09, 0.03)).lerp(tip, t), Vector((0.03, s * 0.09, 0.03)).lerp(tip, t), (0.011, 0.011), "gunmetal", 0)
        body.box((0.03, 0.03, 0.03), tip, mat="steel_dark", bevel=0.004)
        string = body.part("string_" + ("left" if s > 0 else "right"), tip)
        string.sways("x", 7, 1.7, 0.0 if s > 0 else 0.3)
        china(string, (0, 0, -0.01), (0, 0, -0.145), 0.033, 5, seg=10)
        # What's left of the wire.
        string.pipe([(0, 0, -0.14), (0.0, s * 0.012, -0.175), (-0.02, s * 0.03, -0.215 - 0.03 * (s > 0)), (0.005, s * 0.035, -0.26 - 0.05 * (s > 0))], 0.0085, "rubber", 6, 2)
        zap(string, (0.005, s * 0.035, -0.26 - 0.05 * (s > 0)), (0.012, s * 0.045, -0.30 - 0.05 * (s > 0)), 2, 0.012, 0.007, luck, "glow_cyan", 0.002)
    # Somebody's trainers, thrown over it years ago.
    shoes = body.part("trainers", (-0.03, -0.24, 0.065))
    shoes.sways("y", 9, 1.4)
    for x, y, down, turn in ((0.018, -0.016, 0.13, 70), (-0.018, 0.014, 0.19, -100)):
        shoes.pipe([(0, 0, 0.03), (x, y, 0.0), (x * 1.2, y, -down)], 0.005, "cream", 4, 2)
        shoe = shoes.part("shoe_%d" % turn, (x * 1.2, y, -down), (0, 38, turn))
        shoe.box((0.125, 0.046, 0.018), (0.028, 0, -0.045), mat="white", bevel=0.005)
        shoe.hull([(a, b * k, c) for k in (-1, 1) for a, b, c in ((-0.032, 0.02, -0.038), (-0.03, 0.017, 0.016), (0.012, 0.016, 0.012), (0.045, 0.019, -0.014), (0.083, 0.016, -0.024), (0.088, 0.018, -0.038))], mat="red", bevel=0.005)
        shoe.box((0.02, 0.04, 0.02), (0.08, 0, -0.03), mat="white", bevel=0.005)
        shoe.cyl(0.013, 0.012, (-0.006, 0, 0.012), mat="black", seg=8, bevel=0)
    # The gun: a breech, six turns of copper, and a lens.
    gun = body.part("gun", (0, 0, 0.225))
    gun.sways("y", 2.5, 2.9)
    both(lambda s: gun.slab([(-0.045, -0.19), (0.045, -0.19), (0.03, 0.03), (-0.03, 0.03)], 0.02, (0, s * 0.108, 0), plane="xz", mat="storm"))
    gun.cyl(0.026, 0.25, axis="y", mat="steel_dark", seg=12)
    gun.lathe([(0, -0.27), (0.062, -0.27), (0.092, -0.245), (0.098, -0.2), (0.098, -0.12), (0, -0.12)], axis="x", mat="gunmetal", seg=18, bevel=0.005)
    gun.lathe([(0.05, 0), (0.066, 0), (0.066, 0.016), (0.05, 0.016)], (-0.284, 0, 0), axis="x", mat="steel", seg=16)
    gun.dome(0.05, (-0.268, 0, 0), axis="-x", mat="glow_cyan", squash=(1, 1, 0.35), seg=14)
    for x in (-0.12, 0.115):
        gun.lathe([(0, 0), (0.106, 0), (0.112, 0.01), (0.106, 0.02), (0, 0.02)], (x - 0.01, 0, 0), axis="x", mat="white", seg=18)
    winding(gun, (-0.11, 0, 0), (0.105, 0, 0), 0.096, 6, seg=18)
    gun.lathe([(0, 0.12), (0.088, 0.12), (0.088, 0.155), (0.06, 0.185), (0.046, 0.19), (0.046, 0.32), (0, 0.32)], axis="x", mat="gunmetal", seg=16, bevel=0.004)
    for x in (0.215, 0.25, 0.285):
        gun.lathe([(0.04, -0.01), (0.062, -0.006), (0.062, 0.006), (0.04, 0.01)], (x, 0, 0), axis="x", mat="white", seg=14)
    gun.tube(0.052, 0.075, 0.014, (0.35, 0, 0), axis="x", mat="steel_dark", r2=0.068, seg=16)
    gun.dome(0.05, (0.355, 0, 0), axis="x", mat="glow_cyan", squash=(1, 1, 0.4), seg=14)
    m.joint("muzzle", (0.39, 0, 0), on=gun)
    # The eye it aims with, on a rail over the coil.
    for x in (-0.12, 0.115):
        gun.box((0.022, 0.03, 0.05), (x, 0, 0.115), mat="steel_dark", bevel=0.003)
    gun.box((0.27, 0.036, 0.018), (0.005, 0, 0.142), mat="storm", bevel=0.004)
    gun.box((0.1, 0.05, 0.05), (0.09, 0, 0.165), mat="gunmetal")
    lamp(gun, (0.143, 0, 0.167), 0.028)
    # Cables from the breech down into its hips.
    for s in (-1, 1):
        body.pipe([(-0.19, s * 0.06, 0.16), (-0.2, s * 0.1, 0.08), (-0.13, s * 0.12, -0.03), (-0.05, s * 0.06, -0.03)], 0.014, "copper", 7, 3)
    body.pipe([(-0.24, 0.02, 0.15), (-0.25, 0.03, 0.03), (-0.16, 0.01, -0.07), (-0.05, 0.0, -0.035)], 0.016, "rubber", 7, 3)

    def leg(s):
        name = "left" if s > 0 else "right"
        hip = body.part("hip_" + name, (0, s * 0.125, 0.0))
        hip.cyl(0.05, 0.062, axis="y", mat="gunmetal", seg=14)
        hip.cyl(0.022, 0.08, axis="y", mat="copper", seg=8, bevel=0)
        lattice(hip, (0.0, 0, -0.02), (0.055, s * 0.015, -0.285), 0.094, 0.07, 3, 0.0145)
        knee = hip.part("knee_" + name, (0.055, s * 0.015, -0.295))
        knee.cyl(0.04, 0.074, axis="y", mat="gunmetal", seg=12)
        knee.cyl(0.018, 0.09, axis="y", mat="copper", seg=6, bevel=0)
        knee.box((0.03, 0.07, 0.075), (0.036, 0, 0.0), mat="storm", taper=(0.6, 0.8))
        lattice(knee, (0, 0, -0.015), (-0.06, s * 0.005, -0.235), 0.07, 0.042, 3, 0.0135)
        foot = knee.part("foot_" + name, (-0.062, s * 0.005, -0.25))
        # It stands on china, or it would go off every time it put a foot down.
        china(foot, (0, 0, 0.018), (0, 0, -0.056), 0.045, 2, seg=12)
        foot.box((0.15, 0.1, 0.022), (0.012, 0, -0.074), mat="storm", taper=(0.88, 0.85), bevel=0.005)
        for y in (-0.03, 0.03):
            foot.box((0.05, 0.026, 0.018), (0.095, y, -0.076), mat="gunmetal", taper=(0.6, 0.8), bevel=0)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=19, lift=34)
    both(leg)


@model("foe_storm_kite")
def storm_kite(m):
    # A kite that somebody flew too near the wires. It came back.
    luck = random.Random(8)
    kite = m.part("kite", (0, 0, 0.56), (0, 5, 0))
    kite.sways("x", 6, 2.3)
    nose, end, mid = Vector((0.365, 0, -0.015)), Vector((-0.385, 0, -0.03)), Vector((0.1, 0, 0.065))
    tips = {s: Vector((0.085, s * 0.32, -0.05)) for s in (-1, 1)}

    def sail(a, b, c, mat, sag, steps=4):
        # One quarter of it, blown up a little between the rods.
        up, spots, index = (b - a).cross(c - a).normalized(), [], {}
        up = up if up.z > 0 else -up
        for i in range(steps + 1):
            for j in range(steps + 1 - i):
                u, v = i / steps, j / steps
                w = 1 - u - v
                index[i, j] = len(spots)
                spots.append(a * w + b * u + c * v + up * sag * (u * v * w * 27 + 1.2 * (u * v + v * w + w * u) * 0.5))
        n = len(spots)
        spots += [p - up * 0.009 for p in spots]
        faces, rim = [], [(i, 0) for i in range(steps)] + [(steps - j, j) for j in range(steps)] + [(0, steps - j) for j in range(steps)]
        for i in range(steps):
            for j in range(steps - i):
                faces.append((index[i, j], index[i + 1, j], index[i, j + 1]))
                if i + j < steps - 1:
                    faces.append((index[i + 1, j], index[i + 1, j + 1], index[i, j + 1]))
        faces += [tuple(k + n for k in f) for f in faces]
        rim = [index[r] for r in rim]
        faces += [(p, q, q + n, p + n) for p, q in zip(rim, rim[1:] + rim[:1])]
        _closed(kite, spots, faces, mat)
    for s in (-1, 1):
        sail(nose, mid, tips[s], "storm" if s > 0 else "navy", 0.012)
        sail(mid, end, tips[s], "navy" if s > 0 else "storm", 0.014)
        # The frame, with a copper cap on each corner.
        kite.limb(nose, tips[s], 0.0115, "steel_dark", seg=7)
        kite.limb(tips[s], end, 0.0115, "steel_dark", seg=7)
        kite.pipe([mid + Vector((0, 0, 0.004)), mid.lerp(tips[s], 0.5) + Vector((0, 0, 0.016)), tips[s]], 0.012, "steel", 7, 3)
        way = (tips[s] - mid).normalized()
        kite.cyl(0.02, 0.05, tips[s] - way * 0.005, axis=way, mat="copper", seg=10)
        bead(kite, 0.017, tips[s] + way * 0.03, "white", seg=8)
        # A patch, sewn on in a hurry.
        other = end if s < 0 else nose
        c = mid * 0.4 + other * 0.27 + tips[s] * 0.33
        along = (other - mid).normalized()
        out = along.cross(tips[s] - mid).normalized()
        out = out if out.z > 0 else -out
        c += out * 0.0165
        u = (along * 0.8 + (tips[s] - mid).normalized() * 0.6).normalized()
        v = out.cross(u)
        kite.hull([c + u * i * 0.046 + v * j * 0.038 + out * k for i in (-1, 1) for j in (-1, 1) for k in (-0.008, 0.004)], mat="slate" if s > 0 else "canvas", bevel=0)
        for i in (-1, 1):
            for j in (-0.026, 0, 0.026):
                kite.beam(c + u * i * 0.034 + v * j + out * 0.006, c + u * i * 0.06 + v * j + out * 0.004, (0.007, 0.007), "cream", 0)
    kite.pipe([nose, (0.24, 0, 0.035), mid + Vector((0, 0, 0.004)), (-0.17, 0, 0.031), end], 0.0135, "steel", 8, 3)
    # The coil in its middle, on a box that keeps the lightning in.
    kite.cyl(0.1, 0.022, mid + Vector((0, 0, 0.012)), mat="gunmetal", seg=18)
    winding(kite, mid + Vector((0, 0, 0.02)), mid + Vector((0, 0, 0.115)), 0.09, 4, seg=20, r2=0.08)
    kite.lathe([(0.076, 0), (0.084, 0.004), (0.084, 0.016), (0.05, 0.02), (0.046, 0.004), (0, 0.004)], mid + Vector((0, 0, 0.11)), mat="gunmetal", seg=18)
    kite.dome(0.046, mid + Vector((0, 0, 0.112)), mat="glow_cyan", squash=(1, 1, 0.75), seg=14)
    kite.box((0.13, 0.11, 0.055), mid + Vector((0, 0, -0.03)), mat="gunmetal", taper=(1.15, 1.15))
    kite.box((0.09, 0.075, 0.03), mid + Vector((0, 0, -0.065)), mat="storm")
    for y in (-0.03, 0.03):
        kite.pipe([(0.17, y, 0.067), (0.215, y * 0.7, 0.056), (0.275, y * 0.5, 0.034), (0.33, y * 0.3, 0.008)], 0.0085, "copper", 6, 2)
    # Two red eyes, on either side of its nose.
    for s in (-1, 1):
        kite.cyl(0.027, 0.026, (0.25, s * 0.046, 0.028), (s * -18, 24, 0), mat="gunmetal", seg=12)
        kite.dome(0.02, (0.255, s * 0.049, 0.04), (s * -18, 24, 0), "glow_red", (1, 1, 0.8), 10)
        kite.box((0.052, 0.014, 0.018), (0.243, s * 0.025, 0.048), (s * 20, 10, s * -14), "steel_dark", 0.003)
    # China at the very front, and then a spark that never goes out.
    china(kite, nose - Vector((0.012, 0, 0)), nose + Vector((0.055, 0, -0.003)), 0.027, 3, seg=10)
    front = kite.part("spark", nose + Vector((0.075, 0, -0.004)))
    front.spins("x", 1.3)
    spark(front, 0.075, 9, luck, thick=0.09)
    m.joint("muzzle", (0.03, 0, 0), on=front)
    # The strings it was flown on. The last one snapped.
    knot = Vector((0.13, 0, -0.16))
    for p in (nose - Vector((0.08, 0, 0)), tips[1].lerp(mid, 0.45), tips[-1].lerp(mid, 0.45), end + Vector((0.12, 0, 0.0))):
        kite.rod(p, knot, 0.0045, "cream", seg=5)
    kite.ring(0.014, 0.005, knot - Vector((0, 0, 0.012)), axis="y", mat="copper", seg=10, sides=5)
    loose = kite.part("string", knot - Vector((0, 0, 0.024)))
    loose.sways("y", 16, 1.5)
    loose.pipe([(0, 0, 0), (-0.02, 0.01, -0.04), (0.01, 0.0, -0.075), (-0.015, -0.01, -0.1)], 0.0045, "cream", 5, 3)

    def bow(p, at, wide, mat, turn):
        # Two loops of cloth and a knot.
        for s in (-1, 1):
            p.hull([(x, s * y * wide, z * wide) for x, y, z in ((-0.006, 0, 0.08), (0.006, 0, 0.08), (-0.006, 0, -0.08), (0.006, 0, -0.08), (-0.012, 0.5, 0.3), (0.012, 0.5, 0.3), (-0.012, 0.56, -0.22), (0.012, 0.56, -0.22))], at, (0, 0, turn), mat, 0.004)
        bead(p, wide * 0.12, at, mat, seg=7, rows=4)
    # Its tail, in links that follow each other.
    part, at = kite, end
    steps = (Vector((-0.065, 0, -0.025)), Vector((-0.055, 0.012, -0.06)), Vector((-0.015, -0.02, -0.08)), Vector((0.03, 0.01, -0.075)), Vector((0.02, 0.0, -0.075)), Vector((-0.02, 0.0, -0.065)))
    for i, step in enumerate(steps):
        part = part.part("tail_%d" % i, at)
        part.sways("z" if i < 1 else "x", 11 + i * 2, 1.8, -0.12 * i)
        after = steps[min(i + 1, len(steps) - 1)]
        part.pipe([(0, 0, 0), step * 0.5 + (step - after) * 0.08, step], 0.0075, "rope", 6, 3)
        bow(part, step, 0.125 - i * 0.008, "works_red" if i % 2 == 0 else "cream", 0 if i < 2 else 70 - i * 25)
        at = step


@model("foe_substation")
def substation(m):
    # Somebody left the gate open. It has a transformer, two stacks of china and a grudge.
    luck = random.Random(12)
    m.box((0.92, 0.92, 0.085), (0, 0, 0.0425), mat="concrete", bevel=0.018, taper=(0.97, 0.97))
    m.box((0.78, 0.78, 0.02), (0, 0, 0.093), mat="concrete", bevel=0.006)
    for x in (-0.41, 0.41):
        for y in (-0.41, 0.41):
            m.cyl(0.021, 0.026, (x, y, 0.094), mat="iron", seg=6, bevel=0)
    # The transformer, ribbed all round to keep it cool.
    x0 = -0.15
    m.box((0.36, 0.5, 0.035), (x0, 0, 0.118), mat="steel_dark")
    m.box((0.28, 0.42, 0.3), (x0, 0, 0.28), mat="storm", bevel=0.014)
    for i in range(7):
        y = -0.18 + i * 0.06
        m.box((0.075, 0.022, 0.24), (x0 - 0.165, y, 0.275), mat="gunmetal", bevel=0)
    for s in (-1, 1):
        for i in range(5):
            m.box((0.022, 0.07, 0.24), (x0 - 0.11 + i * 0.055, s * 0.235, 0.275), mat="gunmetal", bevel=0)
        m.rod((x0 - 0.13, s * 0.262, 0.38), (x0 + 0.13, s * 0.262, 0.38), 0.012, "steel_dark", seg=8)
        m.rod((x0 - 0.13, s * 0.262, 0.17), (x0 + 0.13, s * 0.262, 0.17), 0.012, "steel_dark", seg=8)
    m.box((0.33, 0.47, 0.035), (x0, 0, 0.44), mat="gunmetal", bevel=0.008)
    studs(m, [(x0 + x, y, 0.457) for x in (-0.145, 0.145) for y in (-0.2, -0.1, 0, 0.1, 0.2)], 0.012, mat="steel")
    # Its face is the panel on the front: two red lamps over a vent.
    front = x0 + 0.14
    m.box((0.02, 0.32, 0.22), (front + 0.004, 0, 0.3), mat="gunmetal", bevel=0.006)
    for s in (-1, 1):
        lamp(m, (front + 0.03, s * 0.085, 0.35), 0.034)
        m.box((0.036, 0.1, 0.016), (front + 0.03, s * 0.085, 0.402), (s * 14, 14, 0), "steel_dark", 0.004)
    grille(m, (0.18, 0.075), 4, (front + 0.018, 0, 0.245), frame="steel_dark", slat="steel_dark")
    # A tank of oil across the back of the lid.
    m.cyl(0.062, 0.36, (x0 - 0.1, 0, 0.565), axis="y", mat="storm", seg=16, bevel=0.01)
    for y in (-0.11, 0.11):
        m.box((0.06, 0.03, 0.08), (x0 - 0.1, y, 0.485), mat="steel_dark")
        m.ring(0.063, 0.008, (x0 - 0.1, y, 0.565), axis="y", mat="steel_dark", seg=16, sides=4)
    m.cyl(0.03, 0.012, (x0 - 0.1, -0.185, 0.565), axis="-y", mat="white", seg=12, bevel=0)
    # Three horns of china on the lid.
    tops = []
    for y in (-0.14, 0, 0.14):
        a, b = Vector((x0 + 0.06, y, 0.45)), Vector((x0 + 0.095, y * 1.25, 0.62))
        m.cyl(0.036, 0.02, a + Vector((0, 0, 0.012)), mat="steel_dark", seg=10, bevel=0)
        china(m, a, b, 0.037, 5, seg=10, r2=0.029)
        top = b + (b - a).normalized() * 0.02
        m.cyl(0.013, 0.05, top, axis=b - a, mat="copper", seg=6, bevel=0)
        bead(m, 0.018, top + (b - a).normalized() * 0.022, "copper", seg=8)
        tops.append(top)
    # The two stacks in front, each with a copper ball on it.
    balls = []
    for s in (-1, 1):
        at = Vector((0.25, s * 0.2, 0.1))
        m.box((0.18, 0.18, 0.03), at + Vector((0, 0, 0.014)), mat="steel_dark", bevel=0.006)
        for x in (-0.068, 0.068):
            for y in (-0.068, 0.068):
                m.cyl(0.013, 0.016, at + Vector((x, y, 0.034)), mat="steel", seg=6, bevel=0)
        china(m, at + Vector((0, 0, 0.026)), at + Vector((0, 0, 0.36)), 0.08, 7, "brick", 15, r2=0.068)
        m.cyl(0.056, 0.022, at + Vector((0, 0, 0.368)), mat="gunmetal", seg=16)
        m.cyl(0.02, 0.05, at + Vector((0, 0, 0.395)), mat="copper", seg=10, bevel=0)
        ball = at + Vector((0, 0, 0.44))
        m.ball(0.048, ball, mat="copper", seg=12)
        balls.append(ball)
        m.pipe([tops[0 if s < 0 else 2], tops[0 if s < 0 else 2] + Vector((0.05, s * 0.02, 0.012)), ball + Vector((-0.12, 0, 0.075)), ball + Vector((-0.02, 0, 0.03))], 0.0125, "copper", 7, 4)
    m.box((0.05, 0.3, 0.03), (0.25, 0, 0.14), mat="gunmetal")
    # What jumps between them.
    middle = (balls[0] + balls[1]) / 2
    for i, (speed, mat, r) in enumerate(((1.7, "glow_cyan", 0.011), (-2.3, "glow_blue", 0.009))):
        arc = m.part("arc_%d" % i, middle)
        arc.spins("y", speed)
        zap(arc, (0, -0.17, 0.0), (0, 0.17, 0.0), 6, 0.034 + 0.016 * i, r, luck, mat, r)
    star = m.part("star", middle + Vector((0, 0, 0.0)))
    star.spins("z", 0.8)
    spark(star, 0.075, 8, luck, thick=0.09)
    m.joint("muzzle", middle + Vector((0, 0, 0.06)))
    # The mast, which is there to be struck.
    at = Vector((-0.33, 0.35, 0.1))
    m.cyl(0.055, 0.03, at + Vector((0, 0, 0.012)), mat="steel_dark", seg=14)
    lattice(m, at + Vector((0, 0, 0.02)), at + Vector((0, 0, 0.4)), 0.08, 0.05, 4, 0.014)
    china(m, at + Vector((0, 0, 0.4)), at + Vector((0, 0, 0.5)), 0.036, 3, seg=11)
    m.rod(at + Vector((0, 0, 0.5)), at + Vector((0, 0, 0.88)), 0.012, "copper", r2=0.008, seg=8)
    for z in (0.56, 0.72):
        m.cyl(0.02, 0.016, at + Vector((0, 0, z)), mat="steel_dark", seg=10, bevel=0)
    tip = m.part("tip", at + Vector((0, 0, 0.9)))
    tip.spins("z", 1.1)
    spark(tip, 0.055, 7, luck, thick=0.1)
    m.pipe([at + Vector((0, 0, 0.56)), at + Vector((0.03, -0.07, 0.43)), at + Vector((0.09, -0.16, 0.41)), at + Vector((0.12, -0.2, 0.49))], 0.009, "rubber", 6, 4)
    # A box with a lamp on it, and a cable that goes off over the edge.
    m.box((0.12, 0.09, 0.17), (0.02, -0.36, 0.185), mat="storm")
    m.box((0.1, 0.014, 0.13), (0.02, -0.408, 0.19), mat="gunmetal", bevel=0.004)
    warning(m, (0.02, -0.418, 0.195), 0.045, (0, 0, -90))
    m.cyl(0.015, 0.03, (0.02, -0.36, 0.283), mat="glow_red", seg=10)
    m.pipe([(0.0, -0.33, 0.12), (-0.04, -0.29, 0.112), (-0.1, -0.24, 0.13), (-0.15, -0.2, 0.15)], 0.016, "rubber", 7, 3)
    m.pipe([(0.06, -0.36, 0.13), (0.14, -0.36, 0.118), (0.26, -0.37, 0.115), (0.37, -0.39, 0.113), (0.44, -0.4, 0.105), (0.472, -0.405, 0.05), (0.475, -0.405, 0.008)], 0.017, "rubber", 7, 3)


@model("foe_thunder_ram")
def thunder_ram(m):
    # Black iron, bad temper, and two horns that are really a generator.
    luck = random.Random(5)
    body = m.part("body", (-0.02, 0, 0.42))
    body.bobs(0.018)
    line = [(-0.36, 0, 0.02, 0.085, 0.09), (-0.29, 0, 0.025, 0.125, 0.13), (-0.14, 0, 0.02, 0.135, 0.135), (0.0, 0, 0.015, 0.14, 0.15), (0.11, 0, 0.025, 0.15, 0.17), (0.2, 0, 0.045, 0.115, 0.13)]
    sweep(body, line, "black", seg=14, smooth=1)

    hoop(body, line, 4.6, 3.3, -15, 195, "storm")
    hoop(body, line, 3.5, 2.4, -20, 200, "storm")
    hoop(body, line, 2.6, 1.5, -20, 200, "storm")
    hoop(body, line, 1.7, 0.55, -20, 200, "storm", seg=8)
    hoop(body, line, 0.75, 0.0, -20, 200, "storm", seg=8)
    for s in (-1, 1):
        studs(body, [(x, s * 0.158, z) for x in (-0.135, -0.015) for z in (0.005, 0.075)], 0.013, "y" if s > 0 else "-y", "steel")
    # A pack of coils along its back, that the horns are wired to.
    body.box((0.2, 0.1, 0.03), (-0.13, 0, 0.175), mat="gunmetal")
    for x in (-0.19, -0.13, -0.07):
        body.cyl(0.028, 0.02, (x, 0, 0.195), mat="white", seg=10, bevel=0)
        winding(body, (x, 0, 0.2), (x, 0, 0.245), 0.03, 2, seg=9)
        bead(body, 0.017, (x, 0, 0.252), "glow_cyan", (1, 1, 0.8), seg=7, rows=4)
    # Its fleece is iron wool, and only its neck still has any.
    for i in range(21):
        a = math.radians(-38 + 256 * ((i % 7) + 0.5 * (i // 7 % 2)) / 6.5)
        x = 0.14 + (i // 7) * 0.057
        r = (0.165, 0.15, 0.125)[i // 7]
        bead(body, 0.054 + luck.random() * 0.012, (x + luck.uniform(-0.01, 0.01), math.cos(a) * (r - 0.012), 0.035 + 0.02 * (i // 7) + math.sin(a) * r), "char", (0.9, 1, 0.9), (luck.random() * 90, luck.random() * 90, 0), 6, 4)
    # Its head is down, and the plate on it is the first thing you'll meet.
    sweep(body, [(0.18, 0, 0.05, 0.1, 0.12), (0.26, 0, 0.09, 0.075, 0.09), (0.33, 0, 0.12, 0.055, 0.06)], "char", seg=10, smooth=1)
    head = body.part("head", (0.335, 0, 0.125), (0, 56, 0))
    head.sways("y", 3, 2.4)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.09, 0.06, -0.05), (-0.09, 0.055, 0.05), (0.02, 0.078, 0.045), (0.03, 0.072, -0.055), (0.13, 0.058, 0.03), (0.14, 0.05, -0.05), (0.235, 0.042, 0.005), (0.24, 0.036, -0.055))], mat="storm", bevel=0.01)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.07, 0.05, 0.05), (-0.06, 0.042, 0.082), (0.05, 0.062, 0.076), (0.05, 0.07, 0.04), (0.16, 0.036, 0.05), (0.17, 0.042, 0.018))], mat="iron", bevel=0.008)
    studs(head, [(-0.035, s * 0.032, 0.082) for s in (-1, 1)] + [(0.045, s * 0.042, 0.076) for s in (-1, 1)] + [(0.13, 0, 0.056)], 0.014, mat="steel")
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.2, 0.046, -0.05), (0.2, 0.046, 0.0), (0.262, 0.036, -0.004), (0.268, 0.032, -0.05), (0.2, 0.03, 0.022), (0.25, 0.024, 0.016))], mat="black", bevel=0.007)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.0, 0.05, -0.05), (0.0, 0.044, -0.085), (0.19, 0.032, -0.05), (0.2, 0.03, -0.075))], mat="gunmetal", bevel=0.006)
    for s in (-1, 1):
        head.cyl(0.029, 0.016, (0.062, s * 0.069, 0.012), (0, 0, s * -10), axis="y", mat="black", seg=12, bevel=0)
        bead(head, 0.024, (0.063, s * 0.075, 0.013), "glow_red", (1, 0.6, 1), seg=10)
        head.box((0.075, 0.028, 0.016), (0.06, s * 0.078, 0.04), (s * -16, 16, s * -8), "iron", 0.004)
        ear = head.part("ear_" + ("left" if s > 0 else "right"), (-0.045, s * 0.06, -0.02), (0, 0, s * 24))
        ear.sways("x", 9, 1.1, 0.0 if s > 0 else 0.4)
        ear.hull([(-0.02, 0, 0.0), (0.022, 0, 0.0), (0.0, s * 0.012, 0.02), (0.0, s * 0.1, -0.02), (0.0, s * 0.085, -0.035), (0.028, s * 0.05, -0.012), (-0.02, s * 0.05, -0.008)], mat="gunmetal", bevel=0.004)

    def horn(s):
        horns = head.part("horn_" + ("left" if s > 0 else "right"), (-0.02, 0, 0.035), (0, -56, 0))
        spots = []
        for i in range(17):
            t = i / 16
            a = math.radians(66 + 345 * t)
            r = 0.17 - 0.045 * t
            spots.append((-0.105 + math.cos(a) * r, s * (0.045 + 0.17 * t ** 0.5 + 0.09 * max(t - 0.7, 0)), -0.085 + math.sin(a) * r, 0.064 - 0.044 * t ** 1.3))
        wound(horns, spots, 24, seg=8, deep=0.15)
        tip, way = Vector(spots[-1][:3]), (Vector(spots[-1][:3]) - Vector(spots[-2][:3])).normalized()
        horns.cyl(0.024, 0.022, tip, axis=way, mat="white", seg=10, bevel=0)
        horns.cyl(0.016, 0.07, tip + way * 0.04, axis=way, mat="gunmetal", r2=0.004, seg=8, bevel=0)
        end = horns.part("spark_" + ("left" if s > 0 else "right"), tip + way * 0.08)
        end.spins("z", 1.4 * s)
        spark(end, 0.05, 5, luck, thick=0.11)
        # The wire that brings it all back.
        body.pipe([(-0.13, s * 0.045, 0.18), (-0.06, s * 0.09, 0.22), (0.05, s * 0.07, 0.25), (0.17, s * 0.04, 0.225), (0.26, s * 0.03, 0.2)], 0.012, "copper", 6, 2)
    both(horn)
    m.joint("muzzle", (0.27, 0, 0.0), on=head)

    def leg(front, s):
        name = ("front_" if front else "back_") + ("left" if s > 0 else "right")
        hip = body.part("hip_" + name, (0.1 if front else -0.24, s * 0.135, -0.045))
        hip.cyl(0.074, 0.05, (0, s * 0.012, 0.01), axis="y", mat="storm", seg=14)
        hip.cyl(0.042, 0.066, (0, s * 0.012, 0.01), axis="y", mat="copper", seg=10, bevel=0)
        hip.cyl(0.02, 0.078, (0, s * 0.012, 0.01), axis="y", mat="steel", seg=6, bevel=0)
        bend = -0.035 if front else 0.045
        hip.beam((0, s * 0.008, 0), (bend, s * 0.01, -0.155), (0.072, 0.092), "gunmetal", taper=(0.78, 0.68))
        hip.beam((-bend * 0.5, s * 0.036, -0.01), (bend * 0.9, s * 0.034, -0.12), (0.022, 0.06), "storm", taper=(1, 0.8), bevel=0)
        knee = hip.part("knee_" + name, (bend, s * 0.01, -0.165))
        knee.cyl(0.038, 0.066, axis="y", mat="steel_dark", seg=10, bevel=0)
        knee.cyl(0.018, 0.08, axis="y", mat="copper", seg=6, bevel=0)
        low = Vector((0.025 if front else -0.055, 0, -0.14))
        knee.beam((0, 0, 0), low, (0.05, 0.06), "storm", taper=(0.85, 0.8))
        knee.rod((-bend * 0.8, 0, -0.02), low + Vector((-bend * 0.6, 0, 0.03)), 0.01, "steel", seg=6)
        foot = knee.part("foot_" + name, low)
        foot.cyl(0.03, 0.058, axis="y", mat="steel_dark", seg=10, bevel=0)
        # Cloven hooves, as big as buckets.
        foot.box((0.09, 0.082, 0.022), (0.008, 0, -0.022), mat="copper", bevel=0.004, taper=(0.86, 0.86))
        for y in (-0.024, 0.024):
            foot.box((0.12, 0.04, 0.042), (0.018, y, -0.049), mat="black", taper=(0.72, 0.86), shift=(-0.012, 0), bevel=0)
        stride(hip, knee, foot, 0.0 if front == (s > 0) else 0.5, by=22, lift=32, fold=-1 if front else 1)
    for front in (True, False):
        both(lambda s: leg(front, s))
    # Half a tail, and what it would rather you didn't see: the fuse.
    tail = body.part("tail", (-0.41, 0, 0.085))
    tail.sways("z", 16, 0.8)
    sweep(tail, [(0.03, 0, 0, 0.03), (-0.03, 0, 0.022, 0.035), (-0.075, 0, -0.005, 0.01)], "char", seg=7, smooth=2)
    body.cyl(0.068, 0.05, (-0.415, 0, -0.005), axis="x", mat="gunmetal", seg=12, bevel=0)
    body.ring(0.05, 0.013, (-0.442, 0, -0.005), axis="x", mat="copper", seg=12, sides=5)
    body.dome(0.037, (-0.438, 0, -0.005), axis="-x", mat="glow_cyan", squash=(1, 1, 0.7), seg=10)


@model("foe_the_conductor")
def the_conductor(m):
    # BOSS. A coil as big as a bandstand, on four pylons.
    luck = random.Random(21)
    body = m.part("body", (0, 0, 0.5))
    body.bobs(0.01)
    body.lathe([(0, -0.17), (0.11, -0.17), (0.2, -0.115), (0.285, -0.03), (0.3, 0.05), (0.27, 0.1), (0.215, 0.125), (0, 0.125)], mat="storm", seg=24, bevel=0.008)
    body.lathe([(0.29, -0.022), (0.316, -0.016), (0.32, 0.03), (0.3, 0.036)], mat="gunmetal", seg=24)
    body.lathe([(0, 0), (0.13, 0), (0.1, -0.05), (0, -0.05)][::-1], (0, 0, -0.165), mat="gunmetal", seg=16)
    body.dome(0.07, (0, 0, -0.205), axis="-z", mat="glow_blue", squash=(1, 1, 0.5), seg=14)
    studs(body, [(math.cos(math.radians(a)) * 0.318, math.sin(math.radians(a)) * 0.318, 0.007) for a in range(15, 360, 30)], 0.013, "z", "steel")
    # Plates bolted over the seams.
    for a in (0, 90, 180, 270):
        t = math.radians(a)
        c, s = math.cos(t), math.sin(t)
        if a:
            body.box((0.03, 0.24, 0.09), (c * 0.268, s * 0.268, 0.066), (0, -24, a), "gunmetal", 0.007)
            for k in (-0.09, 0.09):
                studs(body, [(c * 0.29 - s * k, s * 0.29 + c * k, 0.074)], 0.012, (c, s, 0.45), "steel")
        body.box((0.03, 0.2, 0.09), (c * 0.246, s * 0.246, -0.075), (0, 44, a), "gunmetal", 0.007)
    # Its face, under the coil.
    body.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.25, 0.16, -0.05), (0.2, 0.15, 0.11), (0.335, 0.13, -0.035), (0.32, 0.13, 0.05), (0.26, 0.12, 0.115))], mat="gunmetal", bevel=0.009)
    for s in (-1, 1):
        lamp(body, (0.345, s * 0.075, 0.022), 0.038, axis=(1, s * 0.12, 0.1))
        body.box((0.05, 0.105, 0.018), (0.338, s * 0.077, 0.078), (s * 15, 12, 0), "storm", 0.005)
    grille(body, (0.17, 0.05), 3, (0.328, 0, -0.035), (0, 14, 0), "dark", "steel_dark", "steel_dark")
    warning(body, (-0.296, 0, 0.068), 0.05, (0, -24, 180))
    # The coil: china under it, eight turns of copper as thick as an arm, and china over it.
    body.lathe([(0, 0.12), (0.215, 0.12), (0.235, 0.135), (0.235, 0.15), (0.2, 0.16), (0.225, 0.172), (0.22, 0.187), (0, 0.187)], mat="white", seg=24)
    winding(body, (0, 0, 0.18), (0, 0, 0.45), 0.212, 7, seg=20, r2=0.165)
    body.lathe([(0, 0.445), (0.15, 0.445), (0.168, 0.458), (0.15, 0.472), (0.09, 0.478), (0.12, 0.49), (0.12, 0.502), (0.08, 0.51), (0, 0.51)], mat="white", seg=22)
    for a in (45, 135, 225, 315):      # Straps that hold it down.
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        body.beam((c * 0.228, s * 0.228, 0.13), (c * 0.178, s * 0.178, 0.46), (0.03, 0.02), "gunmetal", 0.004)
        studs(body, [(c * 0.232, s * 0.232, 0.2), (c * 0.192, s * 0.192, 0.42)], 0.017, (c, s, 0.15), "steel")
    # The great ring on top.
    body.lathe([(0, 0.505), (0.1, 0.505), (0.185, 0.56), (0.185, 0.58), (0.09, 0.545), (0, 0.545)], mat="gunmetal", seg=22)
    body.ring(0.205, 0.062, (0, 0, 0.605), mat="steel", seg=28, sides=10)
    for (x, y, _), a in ring_of(6, 0.205, 30):
        body.ring(0.063, 0.008, (x, y, 0.605), axis=(-y, x, 0), mat="copper", seg=10, sides=4)
    # And what's in it.
    ball = body.part("ball", (0, 0, 0.665))
    ball.spins("z", 0.45)
    ball.ball(0.122, mat="glow_cyan", seg=16)
    ball.ball(0.07, (0, 0, -0.07), mat="glow_blue", seg=12)
    for (x, y, _), a in ring_of(5, 1, 10):
        zap(ball, (x * 0.09, y * 0.09, 0.03), (x * 0.225, y * 0.225, 0.02), 2, 0.03, 0.012, luck, "glow_blue", 0.006)
    crown = body.part("crown", (0, 0, 0.66))
    crown.spins("z", -0.8)
    for (x, y, _), a in ring_of(6, 1, 0):
        up = luck.uniform(0.13, 0.2)
        zap(crown, (x * 0.08, y * 0.08, 0.07), (x * 0.16, y * 0.16, up), 2, 0.025, 0.012, luck, "glow_white" if a % 120 == 0 else "glow_cyan", 0.003)
    m.joint("muzzle", (0, 0, 0.0), on=ball)
    # Loops of cable that nobody tidied away.
    for a, d in ((20, 0.09), (85, 0.06), (150, 0.1), (225, 0.07), (290, 0.1)):
        t, u = math.radians(a), math.radians(a + 38)
        body.pipe([(math.cos(t) * 0.2, math.sin(t) * 0.2, -0.09), (math.cos(t + 0.15) * 0.24, math.sin(t + 0.15) * 0.24, -0.13 - d), (math.cos(u - 0.15) * 0.22, math.sin(u - 0.15) * 0.22, -0.13 - d), (math.cos(u) * 0.17, math.sin(u) * 0.17, -0.11)], 0.014, "rubber" if a % 2 else "copper", 5, 3)

    for i, a in enumerate((45, 135, -135, -45)):
        t = math.radians(a)
        hip = body.part("hip_%d" % i, (math.cos(t) * 0.27, math.sin(t) * 0.27, 0.0), (0, 0, a))
        hip.cyl(0.075, 0.12, axis="y", mat="gunmetal", seg=14)
        hip.cyl(0.04, 0.15, axis="y", mat="copper", seg=10, bevel=0)
        lattice(hip, (0.03, 0, 0.02), (0.25, 0, 0.165), 0.11, 0.09, 3, 0.019)
        hip.rod((0.04, 0, -0.05), (0.15, 0, 0.03), 0.026, "steel_dark", seg=10, bevel=0.003)
        hip.rod((0.14, 0, 0.025), (0.255, 0, 0.115), 0.015, "chrome", seg=8)
        knee = hip.part("knee_%d" % i, (0.27, 0, 0.18))
        knee.cyl(0.066, 0.13, axis="y", mat="gunmetal", seg=14)
        knee.cyl(0.036, 0.155, axis="y", mat="copper", seg=10, bevel=0)
        china(knee, (0, 0, 0.05), (0.02, 0, 0.16), 0.042, 3, seg=9, r2=0.034)
        bead(knee, 0.026, (0.023, 0, 0.175), "copper", seg=8)
        lattice(knee, (0.012, 0, -0.03), (0.175, 0, -0.575), 0.115, 0.066, 5, 0.019)
        # The cable that feeds it, down its back.
        knee.pipe([(0.02, 0, 0.17), (0.1, 0, 0.13), (0.115, 0, 0.0), (0.12, 0, -0.18), (0.17, 0, -0.33), (0.185, 0, -0.52)], 0.012, "rubber", 5, 2)
        foot = knee.part("foot_%d" % i, (0.18, 0, -0.59))
        china(foot, (0, 0, 0.03), (0, 0, -0.05), 0.056, 2, seg=12)
        foot.lathe([(0, -0.09), (0.105, -0.09), (0.105, -0.07), (0.07, -0.045), (0, -0.045)], mat="storm", seg=8, bevel=0)
        for b in (-45, 0, 45, 180):
            c, s = math.cos(math.radians(b)), math.sin(math.radians(b))
            foot.box((0.06, 0.034, 0.03), (c * 0.1, s * 0.1, -0.075), (0, 0, b), "gunmetal", 0, (0.6, 0.8))
        scuttle(hip, knee, a, 0.5 * (i % 2), 11, 13)
        foot.swings("y", 13, 0.5 * (i % 2) + 0.75, "lift")


# ---- Lights Out ----

@model("foe_drill_mole")
def drill_mole(m):
    # It was sent down to look for something. It hasn't found it yet.
    luck = random.Random(6)
    body = m.part("body", (-0.07, 0, 0.27))
    body.bobs(0.009)
    line = [(0.02, 0, -0.12, 0.125, 0.115), (-0.005, 0, -0.03, 0.185, 0.165), (-0.02, 0, 0.09, 0.215, 0.19), (-0.005, 0, 0.21, 0.215, 0.185), (0.045, 0, 0.31, 0.18, 0.165), (0.1, 0, 0.365, 0.135, 0.13)]
    sweep(body, line, "steel_dark", seg=16, smooth=2, ends=(0.5, 0.4))
    # Its back is in hoops, so that it can bend. It never does.
    for a, b in ((1.5, 0.1), (2.6, 1.35), (3.6, 2.45), (4.75, 3.45)):
        hoop(body, line, a, b, -38, 218, "iron", 0.02, 0.016, 12)
    for a, x, z in ((30, 0.0, 0.03), (90, 0.0, 0.03), (150, 0.0, 0.03), (30, 0.0, 0.145), (90, 0.0, 0.145), (150, 0.0, 0.145), (60, 0.0, 0.145), (120, 0.0, 0.145)):
        way = Vector((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
        r = 0.232 if z > 0.1 else 0.216
        studs(body, [Vector((-0.016, 0, z)) + Vector((way.x * (r - 0.026), way.y * r, 0))], 0.015, way, "steel")
    # A rusty door in its belly, with a wheel on it.
    shell(body, [(-0.006, 0, -0.04, 0.183, 0.168), (-0.02, 0, 0.09, 0.216, 0.192), (-0.006, 0, 0.2, 0.217, 0.188)], 232, 308, 0.016, "rust_dark", seg=5, smooth=1, bevel=0.004)
    body.cyl(0.018, 0.03, (0.192, 0, 0.075), axis="x", mat="iron", seg=8, bevel=0)
    body.ring(0.038, 0.009, (0.208, 0, 0.075), axis="x", mat="brass", seg=14, sides=5)
    for a in (0, 60, 120):
        c, s = math.cos(math.radians(a)) * 0.036, math.sin(math.radians(a)) * 0.036
        strut(body, Vector((0.208, -c, 0.075 - s)), Vector((0.208, c, 0.075 + s)), 0.01, "brass")
    # What it brought up with it, and hasn't brushed off.
    for x, y, z, r in ((-0.14, 0.095, 0.34, 0.052), (-0.175, 0.03, 0.32, 0.038), (-0.12, -0.125, 0.34, 0.046), (-0.075, 0.17, 0.335, 0.036)):
        lump(body, (x, y, z), r, "mine_rock", luck, 0.7)
    gem(body, (-0.145, 0.075, 0.355), (-0.4, 0.3, 1), 0.021, 0.09)
    # Air for the engine, and a patch where the roof fell on it.
    grille(body, (0.13, 0.075), 3, (-0.232, 0, 0.085), (0, 6, 180), "dark", "rust_dark", "steel_dark")
    shell(body, [(-0.013, 0, 0.155, 0.247, 0.219), (0.012, 0, 0.245, 0.236, 0.206)], 112, 150, 0.01, "rust_dark", seg=3, smooth=1, bevel=0.003)
    # The head has a lamp on it, because it's dark down there.
    head = body.part("head", (0.105, 0, 0.375), (0, 17, 0))
    head.sways("y", 2.5, 2.2)
    head.ball(0.138, (0.0, 0, 0), mat="iron", squash=(1.08, 1.04, 0.98), seg=16)
    head.lathe([(0.1, 0), (0.128, 0), (0.12, 0.035), (0.1, 0.035)], (0.062, 0, 0), axis="x", mat="rust_dark", seg=18)
    head.cyl(0.115, 0.05, (0.105, 0, 0), axis="x", mat="steel_dark", seg=18)
    for (y, z, _), a in ring_of(12, 0.112):
        head.box((0.028, 0.032, 0.026), (0.134, y, z), (a, 0, 0), "iron", 0)
    for s in (-1, 1):
        head.cyl(0.032, 0.03, (0.066, s * 0.104, 0.057), axis=(0.72, s * 0.6, 0.25), mat="steel_dark", seg=12, bevel=0)
        bead(head, 0.021, (0.078, s * 0.115, 0.062), "glow_red", (1, 1, 1), seg=9)
        head.box((0.055, 0.052, 0.013), (0.072, s * 0.108, 0.095), (s * -24, 14, s * 24), "steel_dark", 0.003)
    head.pipe([(-0.01 + 0.0 * a, math.cos(math.radians(a)) * 0.146, math.sin(math.radians(a)) * 0.138) for a in range(-10, 191, 25)], 0.012, "leather", 6, 1)
    head.box((0.05, 0.075, 0.05), (0.01, 0, 0.146), mat="leather", bevel=0.006)
    lamp(head, (0.052, 0, 0.158), 0.034, rim="brass", glow="glow_amber")
    drill = head.part("drill", (0.13, 0, 0))
    drill.spins("x", 0.9)
    drill.cyl(0.1, 0.03, axis="x", mat="steel_dark", seg=16, bevel=0)
    drill.cyl(0.082, 0.23, (0.115, 0, 0), axis="x", mat="steel_dark", r2=0.012, seg=14, bevel=0)
    screw(drill, 0.112, 0.265, 4.5, "steel", seg=15, deep=0.22)
    drill.cyl(0.018, 0.05, (0.268, 0, 0), axis="x", mat="chrome", r2=0.002, seg=7, bevel=0)
    m.joint("muzzle", (0.28, 0, 0), on=drill)

    def arm(s):
        side = "left" if s > 0 else "right"
        shoulder = body.part("shoulder_" + side, (0.01, s * 0.225, 0.215))
        shoulder.swings("y", 13, 0.5 if s > 0 else 0.0)
        shoulder.sways("y", 3, 2.7, 0.0 if s > 0 else 0.4)
        shoulder.dome(0.092, (0, s * -0.01, 0), axis="y" if s > 0 else "-y", mat="iron", squash=(1, 1, 0.72), seg=16)
        shoulder.lathe([(0.09, 0), (0.1, 0), (0.1, 0.018), (0.088, 0.024)], (0, s * -0.012, 0), axis="y" if s > 0 else "-y", mat="rust_dark", seg=16)
        shoulder.cyl(0.03, 0.03, (0, s * 0.056, 0), axis="y", mat="steel_dark", seg=8)
        elbow_at = Vector((0.0, s * 0.085, -0.165))
        shoulder.beam((0, s * 0.03, -0.02), elbow_at, (0.066, 0.075), "steel_dark", taper=(0.95, 0.9))
        elbow = shoulder.part("elbow_" + side, elbow_at)
        elbow.cyl(0.049, 0.085, axis="y", mat="iron", seg=14)
        elbow.cyl(0.022, 0.1, axis="y", mat="steel", seg=6, bevel=0)
        elbow.hull([(x, y, z) for x, w, low, high in ((-0.02, 0.034, -0.045, 0.03), (0.09, 0.054, -0.085, 0.022), (0.155, 0.05, -0.105, -0.005)) for y in (-w, w) for z in (low, high)], mat="iron", bevel=0.01)
        elbow.box((0.03, 0.115, 0.1), (0.115, 0, -0.04), (0, 18, 0), "rust_dark", 0.006)
        elbow.rod((0.0, 0, -0.045), (0.09, 0, -0.092), 0.012, "chrome", seg=7)
        # A hand like a mole's: all palm, and claws as long as the arm.
        hand = elbow.part("hand_" + side, (0.16, 0, -0.055), (0, 10, 0))
        hand.sways("y", 9, 1.3, 0.0 if s > 0 else 0.5)
        hand.cyl(0.046, 0.13, axis="y", mat="steel_dark", seg=12)
        for y in (-0.047, 0, 0.047):
            sweep(hand, [(0.0, y, 0.0, 0.021, 0.026), (0.065, y * 1.35, 0.022, 0.022, 0.03), (0.135, y * 1.45, -0.012, 0.018, 0.026), (0.168, y * 1.3, -0.085, 0.004, 0.006)], "steel", seg=6, smooth=2, square=2.6, ends=(0, 0.5))
            bead(hand, 0.027, (0.028, y * 1.15, 0.014), "iron", seg=7, rows=4)
        sweep(hand, [(0.0, s * -0.045, -0.02, 0.018, 0.024), (0.05, s * -0.05, -0.065, 0.016, 0.022), (0.1, s * -0.03, -0.09, 0.003, 0.004)], "steel", seg=6, smooth=2, square=2.6, ends=(0, 0.5))

        hip = body.part("hip_" + side, (0.02, s * 0.105, -0.1))
        bead(hip, 0.07, (0, 0, 0.005), "iron", (1, 0.85, 1), seg=12)
        hip.beam((0, 0, 0), (0.025, 0, -0.075), (0.08, 0.09), "steel_dark")
        knee = hip.part("knee_" + side, (0.025, 0, -0.07))
        knee.cyl(0.043, 0.1, axis="y", mat="iron", seg=12)
        knee.beam((0, 0, 0), (-0.02, 0, -0.06), (0.074, 0.08), "steel_dark")
        foot = knee.part("foot_" + side, (-0.02, 0, -0.055))
        foot.hull([(x, y, z) for x, w, z in ((-0.06, 0.05, -0.045), (-0.055, 0.042, 0.005), (0.0, 0.045, 0.03), (0.03, 0.045, 0.022), (0.1, 0.055, -0.015), (0.105, 0.06, -0.045)) for y in (-w, w)], mat="iron", bevel=0.007)
        for y in (-0.038, 0, 0.038):
            foot.cyl(0.017, 0.06, (0.122, y, -0.03), axis=(1, 0, -0.22), mat="steel", r2=0.003, seg=6, bevel=0)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=24, lift=44)
    both(arm)
    # Hardly a tail at all.
    tail = body.part("tail", (-0.12, 0, -0.1))
    tail.sways("z", 14, 0.9)
    for i, r in enumerate((0.03, 0.025, 0.019)):
        tail.cyl(r, 0.032, (-0.018 - i * 0.027, 0, -0.012 + i * 0.012), axis=(-1, 0, 0.4), mat="iron", r2=r * 0.8, seg=10, bevel=0)


def tooth(p, at, way, r, long, mat="steel"):
    """A fat spike with four sides."""
    p.cyl(r, long, Vector(at) + Vector(way).normalized() * long / 2, axis=way, mat=mat, r2=r * 0.16, seg=4, bevel=0)


@model("foe_rock_crusher")
def rock_crusher(m):
    # Mostly mouth. The rest of it is there to bring the mouth along.
    luck = random.Random(4)
    both(lambda s: crawler(m, s, 0.29, (-0.33, 0.084), (0.1, 0.084), 0.17, 4, 0.1, hub="rust_dark"))
    m.box((0.54, 0.42, 0.13), (-0.13, 0, 0.19), mat="steel_dark")
    for s in (-1, 1):      # Mudguards.
        m.box((0.44, 0.17, 0.02), (-0.13, s * 0.29, 0.262), mat="iron", bevel=0.005)
        m.box((0.09, 0.17, 0.02), (-0.385, s * 0.29, 0.242), (0, -28, 0), "iron", 0.005)
        studs(m, [(x, s * 0.35, 0.272) for x in (-0.32, -0.2, -0.08, 0.04)], 0.012, mat="steel")
    # The engine, under a hood that's been hit from all sides.
    m.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.43, 0.2, 0.25), (-0.44, 0.19, 0.42), (-0.38, 0.15, 0.51), (-0.04, 0.17, 0.54), (0.0, 0.21, 0.47), (0.0, 0.215, 0.25))], mat="iron", bevel=0.013)
    m.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.36, 0.115, 0.505), (-0.34, 0.1, 0.535), (-0.12, 0.115, 0.55), (-0.1, 0.13, 0.525))], mat="rust_dark", bevel=0.007)
    grille(m, (0.26, 0.11), 4, (-0.443, 0, 0.34), (0, 0, 180), "dark", "rust_dark", "steel_dark")
    for s in (-1, 1):
        grille(m, (0.17, 0.11), 4, (-0.29, s * 0.202, 0.37), (0, 0, 90 * s), "dark", "steel_dark", "steel_dark")
        m.box((0.13, 0.018, 0.15), (-0.11, s * 0.209, 0.37), mat="rust_dark", bevel=0.005)
        studs(m, [(x, s * 0.219, z) for x in (-0.16, -0.06) for z in (0.315, 0.425)], 0.012, "y" if s > 0 else "-y", "steel")
        lamp(m, (-0.44, s * 0.165, 0.45), 0.02, "-x")
        m.cyl(0.026, 0.1, (-0.3, s * 0.08, 0.57), mat="steel_dark", seg=10, bevel=0)
        m.tube(0.031, 0.075, 0.008, (-0.3, s * 0.08, 0.63), mat="rust_dark", seg=11)
    # The bottom jaw is a scoop with teeth along it.
    low = [(-0.03, 0.262), (0.17, 0.262), (0.31, 0.19), (0.455, 0.19), (0.485, 0.31)]
    m.slab(low + [(0.45, 0.31), (0.43, 0.228), (0.325, 0.228), (0.19, 0.3), (-0.03, 0.3)], 0.52, plane="xz", mat="iron", bevel=0.007)
    for s in (-1, 1):
        m.slab(low + [(0.3, 0.335), (0.12, 0.36), (-0.03, 0.4)], 0.032, (0, s * 0.257, 0), plane="xz", mat="iron", bevel=0.006)
        m.slab([(0.06, 0.275), (0.18, 0.275), (0.31, 0.21), (0.44, 0.21), (0.455, 0.285), (0.3, 0.305), (0.06, 0.335)], 0.012, (0, s * 0.276, 0), plane="xz", mat="rust_dark", bevel=0.003)
        studs(m, [(x, s * 0.282, z) for x, z in ((0.1, 0.3), (0.2, 0.285), (0.31, 0.24), (0.425, 0.25))], 0.012, "y" if s > 0 else "-y", "steel")
        for x, z in ((0.375, 0.32), (0.275, 0.335), (0.175, 0.35)):
            tooth(m, (x, s * 0.255, z), (0, 0, 1), 0.031, 0.075)
    for y in (-0.205, -0.103, 0, 0.103, 0.205):
        tooth(m, (0.468, y, 0.3), (0.12, 0, 1), 0.039, 0.105)
    m.box((0.05, 0.6, 0.026), (0.475, 0, 0.225), (0, -14, 0), "steel_dark", 0.006)
    m.box((0.03, 0.42, 0.2), (-0.01, 0, 0.4), mat="dark", bevel=0)
    # What it's having.
    for x, y, z, r in ((0.35, 0.09, 0.265, 0.062), (0.37, -0.1, 0.255, 0.05), (0.27, -0.02, 0.29, 0.055), (0.26, 0.17, 0.3, 0.036), (0.3, -0.18, 0.29, 0.034), (0.41, 0.0, 0.248, 0.032), (0.4, 0.19, 0.25, 0.028)):
        lump(m, (x, y, z), r, "mine_rock", luck)
    gem(m, (0.33, -0.04, 0.27), (0.3, -0.5, 1), 0.02, 0.085)
    gem(m, (0.24, 0.09, 0.3), (0.2, 0.6, 1), 0.015, 0.06)
    # A roller at the back of its throat, for swallowing.
    roller = m.part("roller", (0.08, 0, 0.365))
    roller.spins("y", 0.5)
    roller.cyl(0.05, 0.47, axis="y", mat="steel_dark", seg=12, bevel=0)
    for i in range(5):
        for k in range(4):
            a = math.tau * (k / 4 + i * 0.11)
            way = Vector((math.cos(a), 0, math.sin(a)))
            tooth(roller, way * 0.042 + Vector((0, -0.18 + i * 0.09, 0)), way, 0.022, 0.042)
    # The top jaw, which never quite stops.
    jaw = m.part("jaw", (-0.05, 0, 0.47), (0, -24, 0))
    jaw.sways("y", 13, 1.7)
    top = [(-0.07, 0.01), (-0.01, 0.095), (0.2, 0.135), (0.4, 0.08), (0.53, -0.04), (0.545, -0.1)]
    jaw.slab(top + [(0.51, -0.1), (0.495, -0.05), (0.385, 0.04), (0.2, 0.093), (0.02, 0.055), (-0.03, -0.01)], 0.52, plane="xz", mat="iron", bevel=0.007)
    jaw.box((0.17, 0.4, 0.02), (0.1, 0, 0.122), (0, -10.5, 0), "rust_dark", 0.006)
    jaw.box((0.15, 0.44, 0.02), (0.305, 0, 0.115), (0, 15.5, 0), "rust_dark", 0.006)
    studs(jaw, [(0.305 + x * 0.96, y, 0.125 - x * 0.27) for x in (-0.05, 0.05) for y in (-0.18, 0, 0.18)], 0.013, (0.27, 0, 1), "steel")
    for s in (-1, 1):
        jaw.slab(top + [(0.3, -0.08), (0.06, -0.055), (-0.05, -0.07)], 0.034, (0, s * 0.262, 0), plane="xz", mat="iron", bevel=0.006)
        jaw.cyl(0.062, 0.06, (0, s * 0.27, 0), axis="y", mat="steel_dark", seg=16)
        jaw.cyl(0.026, 0.085, (0, s * 0.27, 0), axis="y", mat="steel", seg=6, bevel=0)
        for x in (0.42, 0.32, 0.22):
            tooth(jaw, (x, s * 0.26, -0.08), (0, 0, -1), 0.031, 0.075)
        # Eyes on top, like a crocodile's.
        jaw.hull([(x, s * y, z) for y in (0.125, 0.225) for x, z in ((0.02, 0.1), (0.05, 0.185), (0.13, 0.19), (0.165, 0.12))], mat="iron", bevel=0.007)
        lamp(jaw, (0.156, s * 0.175, 0.163), 0.031, (1, 0, 0.35))
        jaw.box((0.06, 0.11, 0.014), (0.15, s * 0.175, 0.203), (s * 10, 12, 0), "rust_dark", 0.004)
        # The rams that work it.
        m.rod((-0.36, s * 0.255, 0.33), (-0.13, s * 0.29, 0.44), 0.031, "steel_dark", seg=10, bevel=0.004)
        jaw.rod((-0.12, s * 0.29, 0.005), (0.16, s * 0.29, 0.03), 0.017, "chrome", seg=8)
        jaw.cyl(0.03, 0.035, (0.16, s * 0.288, 0.03), axis="y", mat="steel_dark", seg=10, bevel=0)
    for y in (-0.205, -0.103, 0, 0.103, 0.205):
        tooth(jaw, (0.527, y, -0.09), (0.05, 0, -1), 0.039, 0.105)
    m.joint("muzzle", (0.5, 0, 0.35))


@model("foe_mine_cart")
def mine_cart(m):
    # Nobody has pushed it for years. It goes anyway.
    luck = random.Random(10)
    for x in (-0.2, 0.2):
        m.rod((x, -0.27, 0.118), (x, 0.27, 0.118), 0.018, "steel_dark", seg=8)
        for s in (-1, 1):
            w = m.part("wheel_%s%s" % ("f" if x > 0 else "b", "l" if s > 0 else "r"), (x, s * 0.235, 0.118))
            w.rolls(0.118)
            way = "y" if s > 0 else "-y"
            # A rim to keep it on the rails. There aren't any rails.
            w.lathe([(0, -0.035), (0.118, -0.035), (0.118, -0.018), (0.1, -0.012), (0.096, 0.035), (0.078, 0.035), (0.074, 0.016), (0.034, 0.016), (0.034, 0.04), (0.024, 0.048), (0, 0.048)], axis=way, mat="iron", seg=18)
            for (a, b, _), _t in ring_of(5, 0.056):
                w.cyl(0.0145, 0.012, (a, s * 0.012, b), axis=way, mat="dark", seg=8, bevel=0)
            w.cyl(0.012, 0.012, (0, s * 0.05, 0), axis=way, mat="steel", seg=6, bevel=0)
    # A frame of old beams.
    for s in (-1, 1):
        m.beam((-0.37, s * 0.155, 0.19), (0.37, s * 0.155, 0.19), (0.05, 0.055), "wood_dark", 0.006)
        for x in (-0.2, 0.2):
            m.slab([(-0.055, 0.03), (0.055, 0.03), (0.028, -0.095), (-0.028, -0.095)], 0.028, (x, s * 0.178, 0.19), plane="xz", mat="steel_dark", bevel=0.004)
    for x in (-0.36, 0.36):
        m.box((0.05, 0.4, 0.06), (x, 0, 0.19), mat="steel_dark", bevel=0.006)
        studs(m, [(x + math.copysign(0.025, x), y, 0.19) for y in (-0.16, 0.16)], 0.014, "x" if x > 0 else "-x", "steel")
    # The tub, wider at the top.
    x0, y0, z0, x1, y1, z1 = 0.27, 0.165, 0.215, 0.385, 0.265, 0.525

    def wall(u, v, t, out=0.0):
        # A point on the outside of it: u and v are where it is from the middle, as shares, and t is how high.
        return Vector((u * (x0 + (x1 - x0) * t + out), v * (y0 + (y1 - y0) * t + out), z0 + (z1 - z0) * t))
    m.hull([wall(u, v, t) for u in (-1, 1) for v in (-1, 1) for t in (0, 1)], mat="rust", bevel=0.01)
    for u in (-1, 1):
        for v in (-1, 1):
            m.beam(wall(u, v, 0), wall(u, v, 0.98), (0.045, 0.045), "rust_dark", 0.007)
        for v in (-0.36, 0.36):
            m.beam(wall(u, v, 0.02, 0.004), wall(u, v, 0.95, 0.004), (0.04, 0.016), "rust_dark", 0.004)
            studs(m, [wall(u, v, t, 0.012) for t in (0.2, 0.75)], 0.013, "x" if u > 0 else "-x", "iron")
        m.beam(wall(u, -1.04, 1), wall(u, 1.04, 1), (0.05, 0.04), "rust_dark", 0.008)
        m.beam(wall(-1.04, u, 1), wall(1.04, u, 1), (0.05, 0.04), "rust_dark", 0.008)
        for w in (-0.46, 0.0, 0.46):
            m.beam(wall(w, u, 0.02, 0.004), wall(w, u, 0.95, 0.004), (0.04, 0.016), "rust_dark", 0.004)
            studs(m, [wall(w, u, t, 0.013) for t in (0.2, 0.75)], 0.013, "y" if u > 0 else "-y", "iron")
    # A plate over the worst of the holes.
    c = wall(-0.23, -1, 0.42, 0.006)
    m.box((0.13, 0.012, 0.11), c, (-18, 7, 0), "iron", 0.004)
    for u in (-1, 1):
        for v in (-1, 1):
            m.box((0.07, 0.07, 0.016), wall(u, v, 1.075), mat="steel_dark", bevel=0.004)
    # The load.
    heap = [wall(u, v, 1.0) * 0.5 + wall(u, v, 1.0) * 0.45 for u, v in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0))]
    m.hull([(p.x, p.y, 0.515) for p in heap] + [(p.x * luck.uniform(0.55, 0.75), p.y * luck.uniform(0.5, 0.75), luck.uniform(0.565, 0.59)) for p in heap] + [(0.05, 0.02, 0.61)], mat="mine_rock", bevel=0)
    for i in range(16):
        a = i * 2.4 + luck.random()
        r = math.sqrt((i + 1.5) / 17.5)
        lump(m, (math.cos(a) * r * 0.32, math.sin(a) * r * 0.21, 0.585 - 0.05 * r), luck.uniform(0.045, 0.07), "mine_rock" if i % 4 else "rock_dark", luck)
    for x, y, lean_x, lean_y, r, long in ((0.02, 0.02, 0.05, 0.1, 0.066, 0.36), (-0.13, -0.05, -0.35, -0.2, 0.056, 0.3), (0.15, -0.04, 0.4, -0.15, 0.054, 0.29), (-0.06, 0.12, -0.15, 0.5, 0.05, 0.27),
                                          (0.09, 0.13, 0.35, 0.6, 0.044, 0.22), (-0.22, 0.08, -0.7, 0.35, 0.047, 0.24), (0.24, 0.07, 0.75, 0.25, 0.046, 0.22), (0.04, -0.14, 0.1, -0.7, 0.046, 0.23),
                                          (-0.24, -0.13, -0.7, -0.6, 0.038, 0.18), (0.25, -0.14, 0.7, -0.65, 0.036, 0.17), (-0.09, -0.16, -0.25, -0.8, 0.034, 0.16), (-0.04, -0.03, -0.1, -0.35, 0.036, 0.27)):
        gem(m, (x, y, 0.53), (lean_x, lean_y, 1), r, long)
    # A red lamp, a bell, and something to stop with.
    m.box((0.05, 0.11, 0.11), (0.345, 0, 0.395), (0, 20, 0), "steel_dark", 0.007)
    lamp(m, (0.39, 0, 0.39), 0.044)
    m.cyl(0.05, 0.05, (0.395, 0, 0.19), axis="x", mat="iron", seg=12)
    m.cyl(0.043, 0.13, (0.47, 0, 0.19), axis="x", mat="steel_dark", r2=0.008, seg=8, bevel=0)
    m.pipe([(0.385, -0.17, 0.5), (0.41, -0.17, 0.62), (0.425, -0.17, 0.7), (0.465, -0.17, 0.715)], 0.012, "steel_dark", 7, 3)
    bell = m.part("bell", (0.462, -0.17, 0.708))
    bell.sways("y", 20, 0.7)
    bell.lathe([(0, 0), (0.02, -0.002), (0.034, -0.02), (0.038, -0.05), (0.055, -0.078), (0.05, -0.08), (0.03, -0.055), (0, -0.05)][::-1], mat="brass", seg=16)
    bell.rod((0, 0, -0.03), (0, 0, -0.085), 0.006, "steel_dark", seg=5)
    bead(bell, 0.014, (0, 0, -0.09), "steel_dark", seg=7, rows=4)
    # The brake, or most of it.
    m.cyl(0.03, 0.03, (0.02, -0.2, 0.19), axis="y", mat="steel_dark", seg=10)
    m.pipe([(0.02, -0.215, 0.19), (-0.02, -0.25, 0.3), (-0.05, -0.3, 0.41), (-0.045, -0.31, 0.44)], 0.012, "steel", 6, 2)
    # A hook behind, and the chain that broke.
    m.pipe([(-0.38, 0, 0.19), (-0.43, 0, 0.19), (-0.455, 0, 0.165), (-0.435, 0, 0.14), (-0.415, 0, 0.15)], 0.013, "steel_dark", 7, 3)
    chain = m.part("chain", (-0.44, 0, 0.15))
    chain.sways("x", 14, 0.9)
    chain.chain([(0, 0, 0), (-0.005, 0, -0.13)], 0.06, "iron", 0.009)


@model("foe_crystal_gun")
def crystal_gun(m):
    # They dug it up, and somebody looked through it.
    body = m.part("body", (-0.06, 0, 0.36))
    body.bobs(0.008)
    body.lathe([(0, -0.12), (0.07, -0.12), (0.13, -0.085), (0.175, -0.03), (0.175, 0.015), (0.14, 0.04), (0, 0.04)], mat="steel_dark", seg=16, bevel=0.007)
    body.lathe([(0.165, -0.024), (0.192, -0.02), (0.192, 0.006), (0.165, 0.01)], mat="rust_dark", seg=16)
    body.dome(0.05, (0, 0, -0.115), axis="-z", mat="iron", squash=(1, 1, 0.5), seg=12)
    gun = body.part("gun", (0, 0, 0.04))
    gun.sways("z", 5, 4.5)
    gun.cyl(0.135, 0.03, (0, 0, 0.008), mat="rust_dark", seg=16)
    gun.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.23, 0.1, 0.02), (-0.25, 0.115, 0.08), (-0.24, 0.11, 0.19), (-0.17, 0.075, 0.265), (0.05, 0.08, 0.275), (0.14, 0.105, 0.2), (0.155, 0.115, 0.08), (0.12, 0.1, 0.015))], mat="iron", bevel=0.012)
    gun.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.15, 0.055, 0.26), (-0.13, 0.045, 0.292), (0.01, 0.05, 0.3), (0.03, 0.062, 0.27))], mat="rust_dark", bevel=0.006)
    studs(gun, [(x, s * 0.04, 0.294 + x * 0.05) for s in (-1, 1) for x in (-0.11, -0.01)], 0.012, mat="steel")
    for s in (-1, 1):
        # A great round shoulder on each side, for the works.
        gun.lathe([(0, -0.18), (0.045, -0.18), (0.08, -0.14), (0.084, -0.02), (0.084, 0.05), (0.066, 0.09), (0.04, 0.095), (0, 0.095)], (-0.055, s * 0.155, 0.15), axis="x", mat="iron", seg=14, bevel=0.005)
        for x in (-0.15, -0.03):
            gun.ring(0.083, 0.009, (x, s * 0.155, 0.15), axis="x", mat="rust_dark", seg=14, sides=4)
        gun.cyl(0.034, 0.014, (0.042, s * 0.155, 0.15), axis="x", mat="dark", seg=10, bevel=0)
        gun.box((0.09, 0.02, 0.06), (-0.088, s * 0.238, 0.15), mat="rust_dark", bevel=0.005)
        studs(gun, [(x, s * 0.247, 0.15) for x in (-0.118, -0.058)], 0.012, "y" if s > 0 else "-y", "steel")
        gun.pipe([(-0.22, s * 0.14, 0.13), (-0.275, s * 0.12, 0.1), (-0.275, s * 0.07, 0.07), (-0.23, s * 0.05, 0.06)], 0.015, "rubber", 6, 3)
        # Two eyes over the barrel.
        gun.box((0.07, 0.056, 0.055), (0.085, s * 0.044, 0.265), (0, 14, 0), "steel_dark", 0.006)
        lamp(gun, (0.125, s * 0.044, 0.258), 0.023, (1, 0, -0.12))
    # The barrel: a crystal as long as the rest of it, held like the stone in a ring.
    axis = 0.118
    gun.lathe([(0, 0.1), (0.108, 0.1), (0.116, 0.115), (0.116, 0.17), (0.102, 0.19), (0.078, 0.19), (0.078, 0.17)], (0, 0, axis), axis="x", mat="steel_dark", seg=18, bevel=0.004)
    gun.ring(0.108, 0.013, (0.186, 0, axis), axis="x", mat="brass", seg=18, sides=6)
    gem(gun, (0.1, 0, axis), (1, 0, 0), 0.077, 0.47, tip=0.2, bevel=0.006)
    for (y, z, _), a in ring_of(3, 1, 90):
        way = Vector((0, y, z))
        at = Vector((0, 0, axis))
        sweep(gun, [(*(at + way * 0.107 + Vector((0.17, 0, 0))), 0.02, 0.017), (*(at + way * 0.108 + Vector((0.25, 0, 0))), 0.019, 0.015), (*(at + way * 0.09 + Vector((0.31, 0, 0))), 0.015, 0.012), (*(at + way * 0.066 + Vector((0.33, 0, 0))), 0.01, 0.007)], "brass", seg=6, smooth=2, square=2.8)
    for a, r, long, out in ((30, 0.024, 0.2, 0.3), (155, 0.028, 0.24, 0.24), (205, 0.02, 0.17, 0.36), (330, 0.026, 0.21, 0.28)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        gem(gun, (0.13, c * 0.07, axis + s * 0.07), (1, c * out, s * out), r, long)
    m.joint("muzzle", (0.57, 0, axis), on=gun)
    # It has started to grow out of the back as well.
    gun.box((0.03, 0.15, 0.13), (-0.246, 0, 0.13), mat="rust_dark", bevel=0.006)
    grille(gun, (0.11, 0.05), 3, (-0.263, 0, 0.095), (0, 0, 180), "dark", None, "steel_dark")
    for y, z, dx, dy, dz, r, long in ((0.03, 0.18, -0.8, 0.3, 0.9, 0.028, 0.15), (-0.035, 0.17, -1, -0.4, 0.5, 0.024, 0.12), (-0.01, 0.2, -0.5, -0.15, 1, 0.022, 0.13)):
        gem(gun, (-0.225, y, z), (dx, dy, dz), r, long)
    for i, a in enumerate((42, 138, -138, -42)):
        t = math.radians(a)
        hip = body.part("hip_%d" % i, (math.cos(t) * 0.145, math.sin(t) * 0.145, -0.03), (0, 0, a))
        hip.cyl(0.046, 0.1, axis="y", mat="steel_dark", seg=12)
        hip.beam((0, 0, 0), (0.135, 0, 0.075), (0.07, 0.075), "iron", taper=(0.95, 0.9))
        hip.rod((0.02, 0, -0.045), (0.125, 0, 0.02), 0.015, "chrome", seg=7)
        knee = hip.part("knee_%d" % i, (0.145, 0, 0.08))
        knee.cyl(0.05, 0.088, axis="y", mat="rust_dark", seg=14)
        knee.cyl(0.022, 0.1, axis="y", mat="steel", seg=6, bevel=0)
        knee.hull([(x, y, z) for x, z, w in ((-0.012, 0.045, 0.03), (0.045, 0.05, 0.03), (0.075, 0.0, 0.037), (0.095, -0.2, 0.04), (0.02, -0.2, 0.04), (-0.022, -0.02, 0.036)) for y in (-w, w)], mat="iron", bevel=0.009)
        knee.beam((0.055, 0, -0.17), (0.078, 0, -0.355), (0.056, 0.05), "steel_dark", taper=(0.9, 0.9), bevel=0.006)
        knee.box((0.09, 0.092, 0.03), (0.06, 0, -0.19), (0, -5, 0), "rust_dark", 0.005)
        foot = knee.part("foot_%d" % i, (0.08, 0, -0.362))
        bead(foot, 0.034, (0, 0, 0.0), "steel_dark", seg=9, rows=4)
        foot.box((0.125, 0.105, 0.032), (0.012, 0, -0.032), mat="iron", taper=(0.7, 0.72), bevel=0.006)
        scuttle(hip, knee, a, 0.5 * (i % 2), 14, 14)
        foot.swings("y", 14, 0.5 * (i % 2) + 0.75, "lift")


@model("foe_the_excavator")
def the_excavator(m):
    # BOSS. It has eaten most of the mine, and it's still hungry.
    luck = random.Random(17)
    both(lambda s: crawler(m, s, 0.34, (-0.36, 0.088), (0.22, 0.088), 0.21, 5, 0.105, hub="rust_dark"))
    m.box((0.5, 0.5, 0.11), (-0.07, 0, 0.17), mat="steel_dark")
    for s in (-1, 1):
        m.box((0.4, 0.04, 0.06), (-0.07, s * 0.452, 0.125), mat="iron", bevel=0.007)
        studs(m, [(x, s * 0.472, 0.125) for x in (-0.22, -0.07, 0.08)], 0.015, "y" if s > 0 else "-y", "steel")
    m.cyl(0.24, 0.06, (-0.07, 0, 0.25), mat="rust_dark", seg=22, bevel=0)
    top = m.part("top", (-0.07, 0, 0.27))
    top.sways("z", 2.5, 6.0)
    # From here on, 0 is the middle of its turntable.
    top.lathe([(0, 0), (0.27, 0), (0.285, 0.015), (0.285, 0.05), (0, 0.05)], mat="iron", seg=22, bevel=0.005)
    top.box((0.36, 0.44, 0.035), (-0.13, 0, 0.062), mat="steel_dark", bevel=0.006)
    # The engine house.
    top.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.32, 0.18, 0.07), (-0.32, 0.18, 0.24), (-0.28, 0.13, 0.29), (-0.05, 0.13, 0.29), (-0.01, 0.18, 0.24), (-0.01, 0.18, 0.07))], mat="iron", bevel=0.011)
    top.box((0.2, 0.2, 0.025), (-0.165, 0, 0.298), mat="rust_dark", bevel=0.006)
    for s in (-1, 1):
        grille(top, (0.13, 0.1), 4, (-0.23, s * 0.182, 0.16), (0, 0, 90 * s), "dark", "steel_dark", "steel_dark")
        top.box((0.1, 0.014, 0.13), (-0.075, s * 0.183, 0.155), mat="rust_dark", bevel=0)
        studs(top, [(x, s * 0.192, z) for x in (-0.112, -0.038) for z in (0.105, 0.205)], 0.011, "y" if s > 0 else "-y", "steel")
    top.cyl(0.026, 0.12, (-0.27, 0.08, 0.33), mat="steel_dark", seg=9, bevel=0)
    top.tube(0.034, 0.07, 0.009, (-0.27, 0.08, 0.4), mat="rust_dark", seg=11)
    # A mast, to hold both ends of it up.
    peak = {s: Vector((-0.02, s * 0.075, 0.87)) for s in (-1, 1)}
    for s in (-1, 1):
        lattice(top, (-0.02, s * 0.135, 0.27), peak[s], 0.075, 0.05, 5, 0.0165, "iron", "rust_dark")
    for z, w in ((0.47, 0.115), (0.68, 0.09)):
        top.beam((-0.02, -w, z), (-0.02, w, z), (0.03, 0.03), "iron", 0.004)
    top.box((0.08, 0.22, 0.035), (-0.02, 0, 0.88), mat="iron", bevel=0.006)
    top.cyl(0.036, 0.1, (-0.02, 0, 0.9), axis="y", mat="steel_dark", seg=14, bevel=0)
    for s in (-1, 1):
        top.cyl(0.044, 0.014, (-0.02, s * 0.045, 0.9), axis="y", mat="iron", seg=14, bevel=0)
        lamp(top, (0.024, s * 0.085, 0.882), 0.017)
    # The boom, and the thing on the end of it.
    hub = Vector((0.5, 0, 0.1))
    for s in (-1, 1):
        lattice(top, (-0.02, s * 0.13, 0.22), (0.45, s * 0.13, 0.115), 0.085, 0.06, 5, 0.019, "iron", "rust_dark")
        top.cyl(0.062, 0.05, hub + Vector((0, s * 0.128, 0)), axis="y", mat="iron", seg=14, bevel=0)
        top.cyl(0.03, 0.075, hub + Vector((0, s * 0.128, 0)), axis="y", mat="steel", seg=6, bevel=0)
        top.box((0.1, 0.03, 0.075), (0.425, s * 0.13, 0.119), (0, 13, 0), "iron", 0.006)
        # Its cables.
        for a, b in ((peak[s] + Vector((0.02, 0, 0.03)), (0.43, s * 0.13, 0.155)), (peak[s] + Vector((0.02, 0, 0.01)), (0.24, s * 0.13, 0.2)), (peak[s] + Vector((-0.02, 0, 0.03)), (-0.52, s * 0.07, 0.44)), (peak[s] + Vector((-0.02, 0, 0.0)), (-0.36, s * 0.07, 0.4))):
            top.rod(a, b, 0.0075, "rubber", seg=5)
    top.cyl(0.05, 0.085, hub + Vector((0, 0.185, 0)), axis="y", mat="steel_dark", seg=12)
    top.pipe([hub + Vector((0, 0.2, 0.03)), (0.38, 0.19, 0.17), (0.2, 0.185, 0.2), (0.02, 0.19, 0.2)], 0.014, "rubber", 6, 3)
    wheel = top.part("wheel", hub)
    wheel.spins("y", 0.13)
    wheel.lathe([(0.185, -0.066), (0.218, -0.066), (0.218, 0.066), (0.185, 0.066), (0.185, -0.066)], axis="y", mat="iron", seg=27)
    for s in (-1, 1):
        wheel.lathe([(0.17, -0.01), (0.226, -0.01), (0.226, 0.01), (0.17, 0.01), (0.17, -0.01)], (0, s * 0.066, 0), axis="y", mat="rust_dark", seg=27)
    wheel.cyl(0.062, 0.19, axis="y", mat="steel_dark", seg=16)
    count = 9
    for i in range(count):
        a = math.tau * i / count

        def at(r, t):
            # `r` is out from the hub, and `t` the way it's turning.
            return math.cos(a) * r + math.sin(a) * t, math.sin(a) * r - math.cos(a) * t
        for s in (-1, 1):
            (x, z), (u, w) = at(0.05, 0), at(0.182, 0)
            wheel.beam((x, s * 0.05, z), (u, s * 0.055, w), (0.022, 0.03), "iron", 0)
        # A bucket: a bent plate, two cheeks and three teeth.
        wheel.slab([at(r, t) for r, t in ((0.215, -0.05), (0.262, -0.05), (0.298, -0.012), (0.306, 0.05), (0.29, 0.05), (0.28, 0.0), (0.252, -0.03), (0.215, -0.03))], 0.165, plane="xz", mat="iron", bevel=0)
        for s in (-1, 1):
            wheel.slab([at(r, t) for r, t in ((0.215, -0.05), (0.262, -0.05), (0.298, -0.012), (0.306, 0.05), (0.215, 0.032))], 0.013, (0, s * 0.083, 0), plane="xz", mat="rust_dark", bevel=0)
        for y in (-0.058, 0, 0.058):
            (x, z), (u, w) = at(0.297, 0.04), at(0.308, 0.095)
            tooth(wheel, (x, y, z), (u - x, 0, w - z), 0.021, 0.062)
        (x, z), (u, w) = at(0.235, -0.005), at(1, 0.25)
        if i % 3 == 0:
            gem(wheel, (x, 0.02, z), (u, 0.2, w), 0.026, 0.105)
            gem(wheel, (x, -0.035, z), (u, -0.5, w), 0.018, 0.075)
        else:
            lump(wheel, (x, luck.uniform(-0.03, 0.03), z), 0.042, "mine_rock", luck)
    m.joint("muzzle", (0.66, 0, 0.36))
    # A belt that carries off what it digs.
    top.beam((0.27, 0, 0.21), (-0.01, 0, 0.33), (0.15, 0.022), "rubber", 0.003)
    for t in (0.0, 1.0):
        top.cyl(0.024, 0.19, Vector((0.275, 0, 0.2)).lerp(Vector((0.0, 0, 0.318)), t), axis="y", mat="steel", seg=9, bevel=0)
    for t, y, r in ((0.12, 0.02, 0.032), (0.34, -0.03, 0.036), (0.55, 0.03, 0.03), (0.78, -0.01, 0.036)):
        lump(top, Vector((0.27, y, 0.235)).lerp(Vector((-0.01, y, 0.355)), t), r, "mine_rock", luck)
    gem(top, (0.15, 0.03, 0.27), (0.3, 0.4, 1), 0.018, 0.08)
    # Behind, an arm with a weight on it, so that it doesn't fall on its face.
    lattice(top, (-0.26, 0, 0.32), (-0.56, 0, 0.39), 0.16, 0.13, 3, 0.019, "iron", "rust_dark")
    top.box((0.15, 0.36, 0.18), (-0.54, 0, 0.33), mat="iron", bevel=0.014)
    top.box((0.165, 0.09, 0.195), (-0.54, -0.1, 0.33), mat="rust_dark", bevel=0.007)
    top.box((0.165, 0.09, 0.195), (-0.54, 0.1, 0.33), mat="rust_dark", bevel=0.007)
    studs(top, [(-0.622, y, z) for y in (-0.1, 0.1) for z in (0.27, 0.39)], 0.015, "-x", "steel")
    lamp(top, (-0.62, 0, 0.35), 0.024, "-x")
    for x, y, dx, dy, r, long in ((-0.55, 0.11, -0.2, 0.25, 0.032, 0.16), (-0.51, 0.06, 0.15, -0.1, 0.024, 0.11), (-0.57, -0.09, -0.3, -0.2, 0.028, 0.13), (-0.52, -0.13, 0.2, -0.35, 0.02, 0.09)):
        gem(top, (x, y, 0.41), (dx, dy, 1), r, long)
    # The cab. There's a light on, but nobody's in.
    top.beam((0.0, -0.2, 0.05), (0.06, -0.225, 0.33), (0.07, 0.05), "steel_dark")
    cab = top.part("cab", (0.07, -0.235, 0.33))
    cab.box((0.19, 0.17, 0.03), (0, 0, 0.0), mat="steel_dark")
    cab.box((0.17, 0.15, 0.17), (0, 0, 0.095), mat="iron", taper=(1.06, 1.0))
    cab.box((0.02, 0.115, 0.075), (0.083, 0, 0.115), (0, 2, 0), "glow_amber", 0.004)
    cab.box((0.026, 0.012, 0.08), (0.084, 0, 0.115), mat="steel_dark", bevel=0)
    for s in (-1, 1):
        cab.box((0.09, 0.02, 0.07), (0.0, s * 0.071, 0.12), mat="glass_dark", bevel=0.003)
        lamp(cab, (0.106, s * 0.052, 0.192), 0.022)
        cab.box((0.05, 0.05, 0.03), (0.075, s * 0.052, 0.195), mat="steel_dark", bevel=0)
    cab.box((0.215, 0.185, 0.022), (0.005, 0, 0.187), mat="rust_dark", bevel=0.006)
    cab.box((0.08, 0.06, 0.012), (-0.083, 0.0, 0.06), (0, 90, 0), "rust_dark", 0.003)
    # They took a canary down, to tell them when to leave. It's fine.
    cab.pipe([(0.07, -0.08, 0.195), (0.1, -0.12, 0.215), (0.12, -0.135, 0.19)], 0.007, "steel_dark", 5, 3)
    cage = cab.part("cage", (0.12, -0.135, 0.187))
    cage.sways("x", 11, 1.6)
    cage.cyl(0.038, 0.01, (0, 0, -0.11), mat="brass", seg=12, bevel=0)
    cage.ring(0.036, 0.005, (0, 0, -0.045), mat="brass", seg=12, sides=4)
    for (x, y, _), a in ring_of(6, 0.036):
        cage.pipe([(x, y, -0.11), (x, y, -0.045), (x * 0.65, y * 0.65, -0.018), (0, 0, -0.004)], 0.0042, "brass", 4, 1)
    bead(cage, 0.02, (0.0, 0, -0.078), "yellow", (1.15, 0.9, 1), seg=7, rows=4)
    bead(cage, 0.013, (0.014, 0, -0.056), "yellow", seg=6, rows=4)
    cage.cyl(0.005, 0.014, (0.03, 0, -0.057), axis="x", mat="orange", r2=0.001, seg=4, bevel=0)
    cage.rod((0, -0.034, -0.095), (0, 0.034, -0.095), 0.004, "wood", seg=4)
    # A drum of cable on the other side, and a ladder that nobody uses.
    for y in (0.2, 0.29):
        top.cyl(0.068, 0.014, (0.02, y, 0.13), axis="y", mat="iron", seg=16, bevel=0)
    winding(top, (0.02, 0.205, 0.13), (0.02, 0.285, 0.13), 0.052, 4, "rubber", 11)
    top.box((0.09, 0.12, 0.03), (0.02, 0.235, 0.06), mat="steel_dark", bevel=0)
    for x in (-0.185, -0.105):
        top.rod((x, 0.205, 0.06), (x, 0.205, 0.33), 0.0085, "steel_dark", seg=5)
    for i in range(5):
        top.rod((-0.185, 0.205, 0.09 + i * 0.05), (-0.105, 0.205, 0.09 + i * 0.05), 0.0065, "steel_dark", seg=5)


# ---- More of the High Wires ----

@model("foe_cable_spider")
def cable_spider(m):
    # It carries its own reel, and it's always a bit short.
    body = m.part("body", (0.06, 0, 0.3))
    body.bobs(0.01)
    body.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.15, 0.07, -0.04), (0.12, 0.08, -0.045), (-0.16, 0.1, 0.02), (0.14, 0.105, 0.015), (-0.12, 0.07, 0.07), (0.1, 0.075, 0.075))], mat="rust", bevel=0.01)
    body.box((0.24, 0.15, 0.03), (-0.01, 0, -0.052), mat="gunmetal", bevel=0.006)
    studs(body, [(x, s * 0.055, 0.074) for x in (-0.09, 0.0, 0.08) for s in (-1, 1)], 0.011, "z", "steel")
    # The head, which is nearly all eyes.
    head = body.part("head", (0.15, 0, 0.02))
    head.sways("z", 5, 2.7)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.02, 0.085, -0.045), (-0.03, 0.095, 0.03), (-0.02, 0.065, 0.085), (0.09, 0.075, -0.035), (0.105, 0.08, 0.02), (0.07, 0.055, 0.075))], mat="rust_dark", bevel=0.01)
    for s in (-1, 1):
        for x, y, z, r, turn in ((0.104, 0.034, 0.022, 0.031, 0.1), (0.083, 0.074, 0.032, 0.019, 0.8), (0.083, 0.028, 0.066, 0.016, 0.1), (0.066, 0.06, 0.066, 0.013, 0.6)):
            lamp(head, (x, s * y, z), r, (1, s * turn, 0.25 if z > 0.05 else 0), "steel_dark")
        # Jaws that were wire cutters.
        jaw = head.part("jaw_" + ("left" if s > 0 else "right"), (0.085, s * 0.035, -0.035))
        jaw.sways("z", 11 * s, 0.9)
        jaw.hull([(0, -0.016, 0.01), (0, 0.016, 0.01), (0, -0.016, -0.02), (0, 0.016, -0.02), (0.06, s * 0.03, 0.006), (0.06, s * 0.006, -0.016), (0.062, s * 0.028, -0.014)], mat="red", bevel=0.003)
        jaw.hull([(0.055, s * 0.032, 0.004), (0.055, s * 0.004, 0.0), (0.055, s * 0.018, -0.016), (0.105, s * -0.012, -0.004), (0.1, s * 0.0, -0.014)], mat="steel", bevel=0)
    # The reel, off the back of a lorry.
    for s in (-1, 1):
        body.beam((-0.1, s * 0.06, 0.03), (-0.235, s * 0.168, 0.17), (0.035, 0.045), "gunmetal", 0.005)
        body.cyl(0.034, 0.03, (-0.24, s * 0.168, 0.175), axis="y", mat="steel_dark", seg=12)
    reel = body.part("reel", (-0.24, 0, 0.175))
    reel.spins("y", -0.08)
    line, turns, r = [(0, -0.115)], 9, 0.155
    for i in range(turns):
        y = -0.112 + 0.224 * i / turns
        line += [(r - 0.012, y + 0.001), (r, y + 0.007), (r, y + 0.018), (r - 0.012, y + 0.024)]
    reel.lathe(line + [(0, 0.115)], axis="y", mat="copper", seg=18)
    for s in (-1, 1):
        reel.lathe([(0, 0), (0.2, 0), (0.205, 0.006), (0.205, 0.02), (0.2, 0.026), (0, 0.026)], (0, s * 0.112, 0), axis="y" if s > 0 else "-y", mat="wood", seg=20)
        reel.cyl(0.06, 0.008, (0, s * 0.141, 0), axis="y", mat="rust", seg=12, bevel=0)
        for i, a in enumerate((20, 80, 140)):      # Planks, seen from the end.
            reel.box((0.395, 0.006, 0.01), (0, s * 0.1385, 0), (0, a, 0), "wood_dark", 0)
        studs(reel, [(x, s * 0.143, z) for (x, z, _), _a in ring_of(5, 0.042)], 0.011, "y" if s > 0 else "-y", "steel")
        reel.cyl(0.02, 0.05, (0, s * 0.15, 0), axis="y", mat="steel", seg=8, bevel=0)
    # The cable goes over its head and out of a nozzle, ready to throw.
    for s in (-1, 1):
        body.rod((-0.02, s * 0.045, 0.06), (0.03, s * 0.022, 0.27), 0.011, "gunmetal", seg=6)
    body.cyl(0.03, 0.05, (0.03, 0, 0.275), axis="y", mat="steel_dark", seg=12)
    body.pipe([(-0.24, 0.0, 0.33), (-0.12, 0.0, 0.335), (0.0, 0, 0.315), (0.06, 0, 0.305)], 0.0135, "copper", 7, 3)
    body.tube(0.026, 0.09, 0.008, (0.085, 0, 0.3), axis=(1, 0, 0.12), mat="rust", r2=0.034, seg=12)
    m.joint("muzzle", (0.135, 0, 0.306), on=body)
    body.pipe([(-0.36, -0.06, 0.07), (-0.41, -0.05, -0.05), (-0.4, 0.0, -0.18), (-0.43, 0.04, -0.28)], 0.0125, "copper", 6, 3)

    def leg(s):
        for i, a in enumerate((28, 66, 108, 146)):
            name = "%d%s" % (i, "l" if s > 0 else "r")
            t = math.radians(a)
            long = (0.2, 0.16, 0.16, 0.2)[i]
            hip = body.part("hip_" + name, (0.05 - 0.055 * i, s * 0.085, -0.01), (0, 0, s * a))
            bead(hip, 0.03, (0, 0, 0), "steel_dark", seg=8)
            up = Vector((long, 0, 0.16))
            strut(hip, Vector((0, 0.014, 0)), up + Vector((0, 0.01, 0)), 0.018, "storm")
            strut(hip, Vector((0, -0.014, 0)), up + Vector((0, -0.01, 0)), 0.018, "storm")
            strut(hip, Vector((0.0, 0, 0.035)), up + Vector((-0.02, 0, 0.0)), 0.014, "gunmetal")
            hip.beam(up * 0.35, up * 0.75, (0.045, 0.04), "rust", 0.004)
            knee = hip.part("knee_" + name, up)
            knee.cyl(0.026, 0.05, axis="y", mat="rust_dark", seg=10, bevel=0)
            knee.cyl(0.011, 0.06, axis="y", mat="copper", seg=6, bevel=0)
            foot = Vector((0.1, 0, -0.42))
            knee.beam((0, 0, 0), foot * 0.55, (0.034, 0.034), "storm", 0.004, (0.8, 0.8))
            knee.beam(foot * 0.5, foot * 0.97, (0.022, 0.022), "gunmetal", 0, (0.5, 0.5))
            china(knee, foot * 0.8, foot * 1.06, 0.024, 2, "white", 8, 0.017, None)
            scuttle(hip, knee, s * a, 0.5 * ((i + (s > 0)) % 2), 12, 13)
    both(leg)


@model("foe_insulator")
def insulator(m):
    # The biggest insulator on the moor. Everybody wants to stand under it.
    body = m.part("body", (0, 0, 0.36))
    body.bobs(0.012)
    body.lathe([(0, -0.1), (0.08, -0.1), (0.13, -0.07), (0.15, -0.02), (0.15, 0.07), (0.125, 0.1), (0, 0.1)], mat="rust", seg=18, bevel=0.006)
    body.lathe([(0.14, -0.012), (0.162, -0.008), (0.162, 0.014), (0.14, 0.018)], (0, 0, -0.03), mat="rust_dark", seg=18)
    studs(body, [p for p, _a in ring_of(10, 0.135, 18, 0.083)], 0.012, "z", "steel")
    for y in (-0.055, 0.055):
        lamp(body, (0.142, y, 0.03), 0.034, (1, y * 4, 0))
    warning(body, (-0.157, 0, 0.03), 0.055, (0, 0, 180))
    # China skirts, each one wider than the last.
    for z, r, high, mat in ((0.1, 0.17, 0.05, "white"), (0.165, 0.25, 0.06, "white"), (0.24, 0.34, 0.07, "white")):
        body.lathe([(0, 0.01), (r * 0.5, 0.016), (r * 0.72, 0.012), (r * 0.78, -0.006), (r * 0.84, 0.01), (r * 0.94, -0.012), (r, -0.014), (r * 1.01, 0.0), (r * 0.86, high * 0.42), (r * 0.55, high * 0.78), (r * 0.36, high), (0, high)], (0, 0, z), mat=mat, seg=26)
    # And the big one, like an umbrella.
    r = 0.455
    body.lathe([(0, 0.05), (r * 0.3, 0.05), (r * 0.6, 0.028), (r * 0.66, 0.006), (r * 0.72, 0.02), (r * 0.84, -0.004), (r * 0.89, -0.026), (r * 0.93, -0.01), (r * 0.985, -0.034), (r, -0.032), (r * 1.005, -0.014), (r * 0.93, 0.034), (r * 0.78, 0.078), (r * 0.56, 0.116), (r * 0.34, 0.142), (r * 0.25, 0.165), (0, 0.168)], (0, 0, 0.345), mat="white", seg=32)
    for far, up, thick in ((0.9, 0.395, 0.012), (0.66, 0.445, 0.01), (0.42, 0.479, 0.009)):      # The glaze has run in rings.
        body.ring(r * far, thick, (0, 0, up), mat="brick", seg=32, sides=5)
    # Somebody has shot at it before.
    for a, far, up, wide in ((35, 0.37, 0.424, 0.03), (200, 0.3, 0.455, 0.022), (290, 0.4, 0.404, 0.026)):
        t = math.radians(a)
        way = Vector((math.cos(t) * 0.45, math.sin(t) * 0.45, 1)).normalized()
        body.cyl(wide, 0.01, (math.cos(t) * far, math.sin(t) * far, up), axis=way, mat="rust_dark", seg=7, bevel=0)
        body.cyl(wide * 0.5, 0.014, (math.cos(t) * far, math.sin(t) * far, up), axis=way, mat="dark", seg=6, bevel=0)
    # The cap, with a bit of the line still in its clamp.
    body.lathe([(0, 0), (0.12, 0), (0.125, 0.02), (0.095, 0.045), (0.06, 0.06), (0, 0.06)], (0, 0, 0.505), mat="rust", seg=16, bevel=0.004)
    both(lambda s: body.box((0.06, 0.016, 0.07), (0, s * 0.03, 0.59), mat="steel_dark", bevel=0.005))
    body.pipe([(0.03, -0.2, 0.55), (0.0, -0.1, 0.6), (0, 0, 0.605), (0, 0.1, 0.6), (-0.02, 0.19, 0.57), (-0.04, 0.24, 0.5)], 0.014, "copper", 7, 3)
    luck = random.Random(8)
    for end in ((0.03, -0.2, 0.55), (-0.04, 0.24, 0.5)):
        tip = body.part("spark_%d" % (end[1] > 0), end)
        tip.sways("x", 60, 0.23)
        spark(tip, 0.05, 6, luck)
    for i, a in enumerate((45, 135, -135, -45)):
        t = math.radians(a)
        hip = body.part("hip_%d" % i, (math.cos(t) * 0.11, math.sin(t) * 0.11, -0.05), (0, 0, a))
        hip.cyl(0.04, 0.08, axis="y", mat="gunmetal", seg=12)
        hip.cyl(0.018, 0.095, axis="y", mat="copper", seg=6, bevel=0)
        lattice(hip, (0.02, 0, 0.0), (0.175, 0, 0.01), 0.065, 0.05, 2, 0.014)
        knee = hip.part("knee_%d" % i, (0.185, 0, 0.01))
        knee.cyl(0.034, 0.07, axis="y", mat="rust_dark", seg=12)
        knee.cyl(0.015, 0.084, axis="y", mat="copper", seg=6, bevel=0)
        lattice(knee, (0, 0, -0.01), (0.03, 0, -0.245), 0.055, 0.036, 3, 0.013)
        china(knee, (0.03, 0, -0.235), (0.034, 0, -0.3), 0.038, 2, "white", 10)
        knee.cyl(0.05, 0.022, (0.034, 0, -0.309), mat="storm", seg=12, r2=0.04, bevel=0.003)
        scuttle(hip, knee, a, 0.5 * (i % 2), 13, 13)


# ---- More of Lights Out ----

@model("foe_geode")
def geode(m):
    # Plain rock, with something better in the middle.
    luck = random.Random(4)
    body = m.part("body", (-0.02, 0, 0.47))
    body.bobs(0.01)
    size = Vector((0.275, 0.3, 0.27))
    body._shaped([(math.sin(math.pi * i / 9), -math.cos(math.pi * i / 9)) for i in range(10)], 16, (0, 0, 0), (0, 0, 0), "crystal_violet", size * 0.96)

    def out(way, up):
        return Vector((way.x * (size.x + up), way.y * (size.y + up), way.z * (size.z + up)))
    ways = spread(30, -1, luck, 0.1)
    # Where it has started to come open.
    face = Vector((0.86, 0.3, 0.42)).normalized()
    gone = [i for i, w in enumerate(ways) if w.normalized().dot(face) > 0.84]
    crust(body, ways, out, 0.02, ("mine_rock", "mine_rock", "rock_dark"), luck, -0.05, 0.03, {i: luck.uniform(0.02, 0.05) for i in range(0, 30, 4)}, (), 0.006, gone)
    side = face.cross(Vector((0, 0, 1))).normalized()
    top = side.cross(face)
    for i in range(11):
        a, far = 2.4 * i, 0.03 + 0.033 * math.sqrt(i) * 1.15
        way = (face + (side * math.cos(a) + top * math.sin(a)) * far * 4.2).normalized()
        gem(body, out(way, -0.06), way, luck.uniform(0.026, 0.042), luck.uniform(0.11, 0.17), "crystal" if i % 4 == 1 else "crystal_violet", turn=a, bevel=0)
    for s in (-1, 1):      # Who's in there?
        way = (face + side * s * 0.19 - top * 0.3).normalized()
        lamp(body, out(way, 0.045), 0.03, (1, 0.12, 0.1), "rust_dark")

    def limb(s):
        name = "left" if s > 0 else "right"
        arm = body.part("arm_" + name, (0.02, s * 0.3, 0.06))
        arm.swings("y", 12, 0.5 if s > 0 else 0.0)
        bead(arm, 0.06, (0, 0, 0), "rust_dark", seg=10)
        elbow = Vector((0.0, s * 0.075, -0.14))
        arm.beam((0, 0, 0), elbow, (0.08, 0.08), "rust_dark", 0.008)
        lump(arm, elbow * 0.45 + Vector((0, s * 0.02, 0)), 0.08, "mine_rock", luck, 1.0)
        fore = arm.part("fore_" + name, elbow)
        fore.sways("y", 4, 2.3, 0.0 if s > 0 else 0.4)
        fore.cyl(0.045, 0.1, axis="y", mat="rust", seg=12)
        fore.beam((0, 0, 0), (0.11, 0, -0.07), (0.065, 0.065), "rust_dark", 0.006)
        lump(fore, (0.14, 0, -0.085), 0.12, "mine_rock", luck, 0.9)
        lump(fore, (0.2, s * 0.03, -0.12), 0.065, "rock_dark", luck, 0.9)
        gem(fore, (0.15, s * 0.02, -0.02), (0.5, s * 0.4, 1), 0.02, 0.11, "crystal_violet", bevel=0)
        hip = body.part("hip_" + name, (0.0, s * 0.14, -0.2))
        hip.cyl(0.06, 0.11, axis="y", mat="rust_dark", seg=12)
        hip.beam((0, 0, 0), (0.025, 0, -0.1), (0.1, 0.1), "rust_dark", 0.008)
        knee = hip.part("knee_" + name, (0.025, 0, -0.11))
        knee.cyl(0.048, 0.11, axis="y", mat="rust", seg=12)
        knee.cyl(0.02, 0.125, axis="y", mat="steel", seg=6, bevel=0)
        knee.beam((0, 0, 0), (-0.02, 0, -0.1), (0.085, 0.085), "rust_dark", 0.006)
        foot = knee.part("foot_" + name, (-0.02, 0, -0.1))
        packed(foot, (0.025, s * 0.01, 0.0), (0.145, 0.115, 0.09), luck, "mine_rock", 9, 0.2, -0.06)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=17, lift=28)
    both(limb)
    m.joint("muzzle", (0.32, 0, 0.0), on=body)


@model("foe_crystal_shard")
def crystal_shard(m):
    # Its front is as flat as a mirror, and it keeps turning it towards you.
    body = m.part("body", (-0.01, 0, 0.2))
    body.bobs(0.008)
    body.sways("y", 2, 1.9)
    line = ((-0.15, -0.03), (-0.19, 0.12), (-0.08, 0.35), (0.06, 0.385), (0.17, 0.2), (0.155, 0.0), (0.03, -0.085))

    def outline(grow, x):
        return [(x + z * 0.06, y * grow, 0.15 + (z - 0.15) * grow) for y, z in line]
    body.hull(outline(0.84, 0.115) + outline(1.0, 0.085) + outline(0.9, 0.045), mat="crystal_violet", bevel=0.003)
    # The light it throws back at you.
    for at, long, wide in (((0.13, 0.03, 0.21), 0.2, 0.02), ((0.127, -0.012, 0.175), 0.23, 0.008)):
        body.box((0.006, wide, long), at, (-38, 3, 0), "glow_pale", 0)
    for y, z, way, r, long, mat in ((0.0, 0.06, (-0.75, 0.0, 0.8), 0.075, 0.33, "crystal_violet"), (0.07, 0.04, (-0.9, 0.5, 0.45), 0.055, 0.24, "crystal"), (-0.07, 0.05, (-0.8, -0.5, 0.6), 0.055, 0.26, "crystal_violet"), (0.03, 0.01, (-1, -0.05, 0.05), 0.05, 0.19, "crystal_violet"), (-0.05, 0.0, (-0.7, -0.6, 0.05), 0.04, 0.16, "crystal")):
        gem(body, (0.07, y, z), way, r, long, mat, bevel=0.003)
    lump(body, (0.01, 0, 0.0), 0.105, "mine_rock", random.Random(3), 0.6)
    for y, z in ((0.05, 0.365), (-0.03, 0.39)):      # Two eyes, looking over the top.
        body.rod((0.05, y, z - 0.09), (0.09, y, z + 0.02), 0.012, "rust_dark", seg=6)
        lamp(body, (0.105, y, z + 0.025), 0.022, rim="rust")
    m.joint("muzzle", (0.17, 0, 0.16), on=body)
    for i, a in enumerate((50, 130, -130, -50)):
        t = math.radians(a)
        hip = body.part("hip_%d" % i, (math.cos(t) * 0.07, math.sin(t) * 0.08, -0.005), (0, 0, a))
        bead(hip, 0.028, (0, 0, 0), "rust_dark", seg=8)
        hip.beam((0, 0, 0), (0.1, 0, 0.045), (0.034, 0.034), "rust", 0.004)
        knee = hip.part("knee_%d" % i, (0.105, 0, 0.047))
        bead(knee, 0.026, (0, 0, 0), "rust_dark", seg=8)
        gem(knee, (-0.002, 0, 0.02), (0.17, 0, -1), 0.027, 0.264, "crystal_violet", tip=0.55, bevel=0)
        scuttle(hip, knee, a, 0.5 * (i % 2), 18, 20)


@model("foe_cave_moth")
def cave_moth(m):
    # As big as a door, and quite as soft. It eats cable insulation, and light.
    luck = random.Random(6)
    body = m.part("body", (-0.02, 0, 0.5), (0, -20, 0))
    body.sways("y", 5, 1.1)
    skin = Spine([(-0.26, -0.02, 0.012, 0.012), (-0.2, -0.015, 0.05, 0.05), (-0.1, -0.005, 0.07, 0.07), (-0.02, 0.0, 0.065, 0.066), (0.06, 0.01, 0.088, 0.09), (0.13, 0.015, 0.06, 0.062), (0.15, 0.016, 0.03, 0.03)])
    skin.fill(body, "rust_dark", 12, 2)
    for t in (0.9, 1.5, 2.1, 2.7):
        skin.strap(body, t, 0.01, "bone", 0.001, count=12)
    # A ruff like an old fur collar.
    for t, count, long, lean in ((5.0, 13, 0.1, 0.35), (4.5, 13, 0.11, 0.55), (4.0, 12, 0.11, 0.45)):
        for i in range(count):
            a = 360 * (i + 0.5 * (t == 4.5)) / count
            out = (skin.spot(t, a, 0.1) - skin.spot(t, a, 0)).normalized()
            shingle(body, skin.spot(t, a, 0.0), Vector((-1, 0, 0)) + out * lean, out, 0.055, long * luck.uniform(0.85, 1.15), 0.014, "bone" if (i + int(t * 2)) % 3 else "driftwood")

    head = body.part("head", (0.155, 0, 0.02), (0, 20, 0))
    head.sways("z", 6, 2.1)
    head.ball(0.055, (0, 0, 0), mat="driftwood", squash=(0.9, 1.05, 0.95), seg=12)
    for s in (-1, 1):
        lamp(head, (0.022, s * 0.045, 0.012), 0.034, (0.72, s * 0.7, 0.1), "rust")
        # Feelers like television aerials.
        feeler = head.part("feeler_" + ("left" if s > 0 else "right"), (0.01, s * 0.022, 0.045), (s * -24, 18, s * 14))
        feeler.sways("y", 9, 0.8, 0.0 if s > 0 else 0.3)
        feeler.pipe([(0, 0, 0), (0.05, s * 0.02, 0.1), (0.12, s * 0.03, 0.17)], 0.006, "brass", 5, 2, r2=0.003)
        for i in range(6):
            t = 0.3 + i * 0.13
            at = Vector((0.12 * t * t + 0.03 * t, s * 0.03 * t, 0.19 * t - 0.02 * t * t))
            w = 0.05 * math.sin(math.pi * (0.25 + 0.65 * i / 6))
            feeler.rod(at + Vector((0.008, -w, 0.016)), at, 0.0035, "brass", seg=4)
            feeler.rod(at, at + Vector((0.008, w, 0.016)), 0.0035, "brass", seg=4)
    # A tongue like a watch spring.
    line = []
    for i in range(15):
        a, r = math.radians(90 - i * 42), 0.038 - 0.0022 * i
        line.append((0.06 + math.cos(a) * r, 0, -0.06 + math.sin(a) * r))
    head.pipe([(0.03, 0, -0.01)] + line, 0.007, "copper", 5, 1, r2=0.004)
    m.joint("muzzle", (0.1, 0, -0.06), on=head)

    def wing(s):
        side = "left" if s > 0 else "right"

        def panel(p, outline, eye_at, eye_r, ribs, z):
            # Old canvas on wire, with a pair of eyes painted on to frighten bats.
            edge = [(x, s * y) for x, y in outline]
            cx, cy = sum(x for x, _ in edge) / len(edge), sum(y for _, y in edge) / len(edge)
            p.slab(edge, 0.009, (0, 0, z), mat="wood_dark", bevel=0)
            p.slab([(cx + (x - cx) * 0.86, cy + (y - cy) * 0.86) for x, y in edge], 0.0125, (0, 0, z), mat="canvas", bevel=0)
            p.slab([(cx + (x - cx) * 0.62, cy + (y - cy) * 0.62) for x, y in edge], 0.016, (0, 0, z), mat="bone", bevel=0)
            for r, mat, thick in ((1.0, "rust_dark", 0.02), (0.72, "glow_amber", 0.024), (0.36, "black", 0.028)):
                p.cyl(eye_r * r, thick, (eye_at[0], s * eye_at[1], z), mat=mat, seg=12, bevel=0)
            for x, y in ribs:
                p.rod((0, 0, z), (x, s * y, z), 0.0095, "rust_dark", r2=0.005, seg=5)
        fore = body.part("wing_" + side, (0.07, s * 0.05, 0.06), (s * 20, 10, 0))
        fore.sways("x", 22 * s, 0.5)
        panel(fore, [(0.02, 0.0), (0.09, 0.14), (0.13, 0.3), (0.13, 0.42), (0.08, 0.475), (0.0, 0.45), (-0.05, 0.38), (-0.11, 0.3), (-0.13, 0.18), (-0.1, 0.04), (-0.05, 0.0)], (0.02, 0.3), 0.062, ((0.12, 0.41), (0.0, 0.43), (-0.1, 0.27)), 0.0)
        hind = body.part("hind_" + side, (-0.01, s * 0.045, 0.045), (s * 13, 6, 0))
        hind.sways("x", 20 * s, 0.5, 0.1)
        panel(hind, [(0.02, 0.0), (0.03, 0.12), (0.0, 0.24), (-0.06, 0.32), (-0.14, 0.33), (-0.2, 0.28), (-0.26, 0.3), (-0.27, 0.2), (-0.22, 0.09), (-0.12, 0.01)], (-0.11, 0.2), 0.045, ((-0.08, 0.3), (-0.24, 0.26)), -0.012)
        for i, (x, back) in enumerate(((0.1, 0.05), (0.05, -0.01), (0.0, -0.06))):
            leg = body.part("leg_%d_%s" % (i, side), (x, s * 0.035, -0.06), (0, 20, 0))
            leg.sways("y", 9, 0.9, 0.2 * i + (0.1 if s > 0 else 0))
            leg.pipe([(0, 0, 0.01), (back * 0.4 + 0.02, s * 0.05, -0.05), (back, s * 0.045, -0.12), (back + 0.03, s * 0.05, -0.16)], 0.009, "rust_dark", 5, 2, r2=0.004)
    both(wing)
