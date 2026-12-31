"""Components to collect and build with: what goes on a mech's back, belly and nose, calibres, extras, loads, mounts and springs.

Each is made to whatever measurements are handy, and `fitted` puts its middle at 0 and makes it the right size.
`aim` gives a part that lies flat to the camera, so that a shape can be drawn as it'll be seen: its X goes across to the
right, its Z up, and -Y straight out at whoever's looking.
"""
import functools
import math

from mathutils import Matrix, Vector

from kit import _turned, model, ring_of

RIGHT, UP, OUT = Vector((0.7071, 0.7071, 0)), Vector((-0.3536, 0.3536, 0.866)), Vector((0.6124, -0.6124, 0.5))


def fitted(size=1.0):
    """Puts everything into one part, with its middle at 0, and `size` across whichever way it looks longest."""
    def around(make):
        @functools.wraps(make)
        def made(m):
            make(m)
            root, points, moved = m.root, [], []
            for part in m.parts:
                world = part.world()
                turn = world.to_3x3()
                moved.append((part, [world @ v for v in part.verts], [[(turn @ n).normalized() for n in f] for f in part.normals]))
                points += moved[-1][1]
            low, high = (Vector(f(p[i] for p in points) for i in range(3)) for f in (min, max))
            long = max(max(p.dot(w) for p in points) - min(p.dot(w) for p in points) for w in (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), RIGHT, UP))
            mid, times = (low + high) / 2, size / long
            faces, mats, wear, tone, normals, verts = [], [], [], [], [], []
            for part, spots, turned in moved:
                first = len(verts)
                verts += [(v - mid) * times for v in spots]
                faces += [tuple(i + first for i in f) for f in part.faces]
                mats, wear, tone, normals = mats + part.mats, wear + part.wear, tone + part.tone, normals + turned
            root.verts, root.faces, root.mats, root.wear, root.tone, root.normals = verts, faces, mats, wear, tone, normals
            m.parts[:] = [root]
        return made
    return around


def aim(m, angle=0, out=0, roll=0, at=(0, 0, 0), name="it", on=(0, 0, 0)):
    """A part whose X points across the picture at `angle`, 0 for right and 90 for up, and `out` degrees towards you.
    `at` is across, away and up in the picture, from `on`, which is an ordinary place in the model."""
    part = m.part(name)
    flat = Matrix((RIGHT, -OUT, UP)).transposed()
    spot = Vector(on) + flat @ Vector(at)
    turn = flat @ Matrix.Rotation(math.radians(-angle), 3, "Y") @ Matrix.Rotation(math.radians(-out), 3, "Z") @ Matrix.Rotation(math.radians(roll), 3, "X")
    part.local = Matrix.Translation(spot) @ turn.to_4x4()
    return part


# ---- Families ----

def nose(r, start, long, sharp, steps=7):
    """The outline of a bullet's nose. `sharp` is 0 for round, and 1 for a point."""
    a, b = 2 - 0.35 * sharp, 0.5 + 0.45 * sharp
    return [(r * (1 - (i / steps) ** a) ** b, start + long * i / steps) for i in range(steps)] + [(0, start + long)]


def cartridge(p, r, case, tip, mat="brass", tip_mat="steel_dark", sharp=0.3, bands=(), neck=0.86, rim="brass", primer="copper"):
    """A round along X, with the back of its case at 0. `bands` are (from, to, what it's made of)."""
    p.lathe([(0, 0), (r * 1.1, 0), (r * 1.1, r * 0.22), (r * 0.9, r * 0.32), (r * 0.9, r * 0.5), (0, r * 0.5)], axis="x", mat=rim, bevel=r * 0.05, seg=24)
    p.cyl(r, case - r * 0.44, (case / 2 + r * 0.22, 0, 0), axis="x", mat=mat, seg=24, bevel=r * 0.06)
    p.lathe([(0, case - 0.01)] + nose(r * neck, case - 0.01, tip, sharp), axis="x", mat=tip_mat, seg=20)
    p.ring(r * 0.52, r * 0.07, (0, 0, 0), axis="x", mat="dark", seg=20, sides=4)
    p.cyl(r * 0.42, r * 0.1, (-r * 0.01, 0, 0), axis="x", mat=primer, seg=16, bevel=r * 0.03)
    for a, b, what in bands:
        p.cyl(r * 1.05, b - a, ((a + b) / 2, 0, 0), axis="x", mat=what, seg=24, bevel=r * 0.04)


def wrap(p, radius, rows, mat, lift=0.008, across=5):
    """Paint on something round that lies along X. `rows` are (x, angle, half its width), in degrees: 0 faces you and 90 is up.
    `radius` is how thick the thing is, or a function of x."""
    rows = sorted(rows)
    points, faces, n = [], [], across + 2
    for x, angle, half in rows:
        r = radius(x) if callable(radius) else radius
        for i in range(n):
            a = math.radians(angle - half + 2 * half * min(max(i - 1, 0), across - 1) / (across - 1))
            far = r + (lift if 0 < i < n - 1 else -lift)
            points.append((x, -math.cos(a) * far, math.sin(a) * far))
    for i in range(len(rows) - 1):
        faces += [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for j in range(n - 1)]
    p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)


def licks(p, radius, start, long, mat, count=5, lift=0.008, turn=0.0, wide=38):
    """Flames painted round something that lies along X, licking forwards."""
    for i in range(count):
        a, tall = turn + 360 * i / count, long * (1.0 if i % 2 else 0.72)
        wrap(p, radius, [(start, a, wide), (start + tall * 0.25, a + 3, wide * 0.8), (start + tall * 0.5, a + 9, wide * 0.42), (start + tall * 0.75, a + 6, wide * 0.24), (start + tall, a - 6, 1.5)], mat, lift)


def tongue(p, at, tall, r, mat, lean=0.0, out=0.0, bend=0.35):
    """One lick of flame, or one spurt of water, going up from a point. `lean` is how far its tip goes to the right."""
    x, y, z = at
    p.pipe([(x, y, z), (x - lean * bend, y + out * 0.3, z + tall * 0.33), (x + lean * 0.35, y + out * 0.7, z + tall * 0.68), (x + lean, y + out, z + tall)], r, mat, seg=7, smooth=2, r2=r * 0.05)
    p.ball(r * 1.02, at, mat=mat, seg=6)


def flame(p, at, size, cold=False):
    """A fire that stands up along Z, and is seen from -Y."""
    outer, middle, inner = ("blue", "glow_blue", "glow_white") if cold else ("orange", "glow_orange", "glow_amber")
    x, y, z = at
    s = size
    for dx, tall, lean in ((-0.26, 0.62, -0.12), (0.25, 0.7, 0.14), (0.0, 1.0, 0.06)):
        tongue(p, (x + dx * s, y + 0.06 * s, z + 0.2 * s), tall * s * 0.8, 0.2 * s, outer, lean * s)
    for dx, tall, lean in ((-0.13, 0.5, -0.05), (0.13, 0.62, 0.05)):
        tongue(p, (x + dx * s, y - 0.1 * s, z + 0.16 * s), tall * s * 0.8, 0.15 * s, middle, lean * s)
    tongue(p, (x, y - 0.2 * s, z + 0.13 * s), 0.36 * s, 0.1 * s, inner, 0.02 * s)


def star(p, at, r, mat="glow_white", points=4, thin=0.16):
    """A twinkle, seen from -Y."""
    x, y, z = at
    line = []
    for i in range(points * 2):
        a, far = math.pi * i / points + math.pi / 2, r if i % 2 == 0 else r * thin * 1.5
        line.append((x + math.cos(a) * far, z + math.sin(a) * far))
    n = len(line)
    spots = [(a, y, b) for a, b in line] + [(x, y - r * thin, z), (x, y + r * thin, z)]
    p._solid(spots, [(i, (i + 1) % n, n) for i in range(n)] + [((i + 1) % n, i, n + 1) for i in range(n)], (0, 0, 0), (0, 0, 0), mat, 0)


def puffs(p, balls, mats=("white", "concrete")):
    """Smoke. `balls` are (x, y, z, radius)."""
    for i, (x, y, z, r) in enumerate(balls):
        p.ball(r, (x, y, z), mat=mats[i % len(mats)], seg=14)


def crystal(p, r, up, down, mats, at=(0, 0, 0), turn=(0, 0, 0), sides=6, waist=0.12, start=0.0, squash=1.0):
    """A cut stone, pointed at both ends, along Z. Each face is one of `mats`, in turn, so that it sparkles."""
    def cut(q):
        ring = [ring_of(sides, r * k, start, z) for k, z in ((0.93, -waist), (1.0, waist))]
        low, high = ([Vector((v[0], v[1] * squash, v[2])) for v, _ in one] for one in ring)
        top, end = Vector((0, 0, up)), Vector((0, 0, -down))
        for i in range(sides):
            j = (i + 1) % sides
            for k, face in enumerate(([low[i], low[j], high[j], high[i]], [high[i], high[j], top], [low[j], low[i], end])):
                # Each face is cut in from its edges, and the rest of it is a thin bright edge.
                mid = sum(face, Vector()) / len(face)
                inner = [mid + (v - mid) * 0.9 + mid.normalized() * r * 0.02 for v in face]
                n = len(face)
                q._solid(face + inner, [tuple(range(n, 2 * n))], (0, 0, 0), (0, 0, 0), mats[(i * 2 + k * 3 + (i * k) % 2) % (len(mats) - 1)], 0)
                q._solid(face + inner, [(a, (a + 1) % n, n + (a + 1) % n, n + a) for a in range(n)], (0, 0, 0), (0, 0, 0), mats[-1], 0)
    p._placed(cut, Matrix.Translation(Vector(at)) @ _turned(turn))


def zigzag(p, points, r, mat):
    """Lightning."""
    p.pipe(points, r, mat, seg=5, smooth=1)


def spring(p, a, b, r, turns, wire, mat):
    """A stout spring along X from a to b."""
    p.coil((a, 0, 0), (b, 0, 0), r, turns, wire, mat, seg=7)


def eyelet(p, x, r, wide, mat="steel", inner="dark"):
    """The loop on the end of a spring, seen from -Y."""
    p.cyl(r, wide, (x, 0, 0), axis="y", mat=mat, seg=18)
    p.cyl(r * 0.55, wide * 1.12, (x, 0, 0), axis="y", mat="steel_dark" if inner == "dark" else inner, seg=14, bevel=0)
    p.cyl(r * 0.34, wide * 1.2, (x, 0, 0), axis="y", mat=inner, seg=12, bevel=0)


# ---- Calibres. Bigger and fatter, one after another ----

@model("piece_12_mm", ground=False)
@fitted(0.52)
def mm12(m):
    # Thin, and brass all over, with a twinkle on the end.
    p = aim(m, 45, -22)
    cartridge(p, 0.085, 0.5, 0.2, tip_mat="gold", sharp=0.4)
    star(p, (0.72, -0.05, 0.05), 0.15)


@model("piece_20_mm", ground=False)
@fitted(0.6)
def mm20(m):
    cartridge(aim(m, 45, -22), 0.12, 0.5, 0.22, tip_mat="black", sharp=0.0)


@model("piece_30_mm", ground=False)
@fitted(0.68)
def mm30(m):
    cartridge(aim(m, 45, -22), 0.14, 0.52, 0.3, tip_mat="slate", sharp=0.5, bands=[(0.44, 0.5, "steel")])


@model("piece_40_mm", ground=False)
@fitted(0.77)
def mm40(m):
    cartridge(aim(m, 45, -22), 0.16, 0.56, 0.3, tip_mat="copper", sharp=0.6, bands=[(0.42, 0.46, "copper"), (0.5, 0.54, "copper")])


@model("piece_57_mm", ground=False)
@fitted(0.86)
def mm57(m):
    cartridge(aim(m, 45, -22), 0.185, 0.6, 0.32, tip_mat="brass", sharp=0.6, bands=[(0.3, 0.54, "red")])


@model("piece_76_mm", ground=False)
@fitted(0.95)
def mm76(m):
    p = aim(m, 45, -22)
    cartridge(p, 0.205, 0.62, 0.36, tip_mat="brass", sharp=0.7, bands=[(0.24, 0.34, "yellow"), (0.42, 0.52, "yellow")])
    p.cyl(0.19, 0.03, (0.625, 0, 0), axis="x", mat="steel_dark")


@model("piece_105_mm", ground=False)
@fitted(1.04)
def mm105(m):
    # All iron, with copper driving bands.
    p = aim(m, 45, -22)
    cartridge(p, 0.215, 0.6, 0.5, "iron", "steel_dark", 0.9, [(0.12, 0.17, "copper"), (0.22, 0.27, "copper"), (0.5, 0.58, "rust")], 0.98, "steel_dark", "brass")
    p.cyl(0.07, 0.1, (1.0, 0, 0), axis="x", mat="copper", r2=0.03)


@model("piece_155_mm", ground=False)
@fitted(1.14)
def mm155(m):
    # Striped like a wasp, so that nobody drops it.
    p = aim(m, 45, -22)
    cartridge(p, 0.25, 0.66, 0.5, "yellow", "yellow", 0.8, (), 1.0)

    def thick(x):
        t = max(0, (x - 0.65) / 0.5)
        return 0.25 * (1 - t ** 1.72) ** 0.86 if t < 1 else 0.0
    for i in range(4):
        wrap(p, thick, [(0.13 + 0.09 * k, i * 90 + k * 20, 23) for k in range(10)], "black", 0.009)
    p.cyl(0.115, 0.17, (1.09, 0, 0), axis="x", mat="steel", r2=0.03)


# ---- Rounds, darts and whatever else a gun is loaded with ----

@model("piece_armour_piercing", ground=False)
@fitted()
def armour_piercing(m):
    # Long, black and very pointed.
    p = aim(m, 45, -22)
    cartridge(p, 0.15, 0.6, 0.62, "black", "black", 1.0, [(0.12, 0.16, "copper"), (0.52, 0.58, "copper")], 0.98, "steel_dark", "steel")
    p.lathe([(0, 0.96)] + nose(0.09, 0.96, 0.33, 1.0), axis="x", mat="chrome", seg=16)


@model("piece_high_explosive", ground=False)
@fitted()
def high_explosive(m):
    p = aim(m, 45, -22)
    cartridge(p, 0.25, 0.74, 0.12, "red", "steel_dark", 0.0, [(0.14, 0.24, "yellow"), (0.55, 0.65, "yellow")], 0.92, "red", "yellow")
    p.cyl(0.14, 0.16, (0.88, 0, 0), axis="x", mat="steel", r2=0.1)
    p.cyl(0.06, 0.1, (0.99, 0, 0), axis="x", mat="steel_dark")


@model("piece_hollow_point", ground=False)
@fitted()
def hollow_point(m):
    # The end has split into petals round a hole.
    p = aim(m, 40, 32)
    r = 0.15
    p.lathe([(0, 0), (r * 1.1, 0), (r * 1.1, 0.035), (r * 0.9, 0.05), (r * 0.9, 0.08), (r, 0.1), (r, 0.56), (0, 0.56)], axis="x", mat="brass", bevel=0.008, seg=24)
    p.cyl(r * 1.03, 0.04, (0.5, 0, 0), axis="x", mat="copper", seg=24)
    p.tube(r * 0.93, 0.2, 0.05, (0.62, 0, 0), axis="x", mat="copper", inside="black", seg=20)
    for (y, z, _), a in ring_of(5, 1.0, 18):
        p.hull([(x, y * o - z * s * w, z * o + y * s * w) for x, o, w in ((0.6, 0.142, 0.085), (0.6, 0.09, 0.055), (0.78, 0.18, 0.095), (0.78, 0.13, 0.07), (0.9, 0.235, 0.05), (0.89, 0.2, 0.04)) for s in (-1, 1)], mat="copper")


@model("piece_incendiary", ground=False)
@fitted()
def incendiary(m):
    p = aim(m, 45, -20)
    cartridge(p, 0.21, 0.56, 0.36, "steel_dark", "steel_dark", 0.5, (), 0.98, "iron", "brass")
    licks(p, 0.21, 0.13, 0.5, "orange", 4, wide=44)
    licks(p, 0.21, 0.13, 0.3, "yellow", 4, 0.015, wide=27)
    q = aim(m, 0, 0, at=(0.6, 0, 0.58), name="fire")
    flame(q, (0, 0, 0), 0.42)


@model("piece_slug", ground=False)
@fitted()
def slug(m):
    # A shotgun shell in two colours, with a lump of lead poking out.
    p = aim(m, 42, -22)
    r = 0.2
    p.lathe([(0, 0), (r * 1.12, 0), (r * 1.12, 0.05), (r * 1.02, 0.07), (r * 1.02, 0.24), (0, 0.24)], axis="x", mat="brass", bevel=0.01, seg=24)
    p.ring(r * 0.52, 0.016, axis="x", mat="dark", seg=20, sides=4)
    p.cyl(r * 0.4, 0.03, axis="x", mat="copper", seg=16)
    p.cyl(r * 0.92, 0.6, (0.52, 0, 0), axis="x", mat="red", seg=24)
    for i in range(12):
        a = math.radians(30 * i)
        p.box((0.56, 0.05, 0.035), (0.52, -math.cos(a) * r * 0.93, math.sin(a) * r * 0.93), (90 - 30 * i, 0, 0), "blue" if i in (9, 10, 11, 0) else "red")
    p.lathe([(0, 0.78)] + nose(r * 0.82, 0.78, 0.2, 0), axis="x", mat="steel", seg=20)


@model("piece_ball", ground=False)
@fitted(0.9)
def ball(m):
    # One fat round lump of lead, standing on its base.
    m.lathe([(0, 0), (0.36, 0), (0.4, 0.04), (0.4, 0.17), (0.37, 0.2), (0.37, 0.24), (0.4, 0.27), (0.4, 0.32), (0, 0.32)], mat="steel_dark", bevel=0.01, seg=32)
    m.lathe([(0, 0.3)] + [(r, z) for r, z in nose(0.4, 0.3, 0.62, 0, 9)], mat="steel", seg=32)
    m.cyl(0.36, 0.05, (0, 0, 0.0), mat="iron")


@model("piece_rubber", ground=False)
@fitted(0.92)
def rubber(m):
    # A bouncy ball, with the seams it was moulded with.
    p = aim(m, 24, 0)
    p.ball(0.5, mat="black", seg=32)
    p.ring(0.485, 0.03, axis="x", mat="rubber", seg=32, sides=8)


@model("piece_buckshot", ground=False)
@fitted()
def buckshot(m):
    p = aim(m)
    for i, (x, y, z) in enumerate(((-0.3, 0, 0.12), (0.02, 0.02, 0.0), (0.3, 0.05, 0.14), (-0.12, 0.05, 0.3), (0.17, 0.0, 0.36), (-0.2, -0.03, -0.18), (0.12, -0.06, -0.24), (0.36, 0.0, -0.14), (0.0, -0.17, 0.1))):
        p.ball(0.155, (x, y, z), mat="steel" if i % 3 else "steel_dark", seg=16)


@model("piece_flechette", ground=False)
@fitted()
def flechette(m):
    # Four fat darts in a fan, with fins at the back.
    for i in range(4):
        p = aim(m, 24 + 15 * i, 6 - 5 * i, 25 * i, (0, 0.07 * (i % 2), 0), "dart%d" % i)
        p.cyl(0.045, 0.6, (0.6, 0, 0), axis="x", mat="steel" if i % 2 else "steel_dark", seg=10)
        p.cyl(0.062, 0.06, (0.84, 0, 0), axis="x", mat="copper", seg=12)
        p.cyl(0.062, 0.26, (1.0, 0, 0), axis="x", mat="chrome", r2=0.002, seg=10)
        for k in range(3):
            p.slab([(0.2, 0.0), (0.16, 0.14), (0.3, 0.14), (0.52, 0.0)], 0.026, turn=(120 * k + 30, 0, 0), plane="xz", mat="red")


# ---- Crystals ----

@model("piece_red_crystal", ground=False)
@fitted()
def red_crystal(m):
    # One stout stone, and a sprig beside it.
    p = aim(m, 0, 0, 0)
    crystal(p, 0.27, 0.62, 0.52, ("red", "glow_red", "rust", "red", "glow_red"), turn=(0, 6, 12), waist=0.16)
    crystal(p, 0.12, 0.27, 0.24, ("red", "rust", "red", "glow_red"), (-0.25, -0.12, -0.27), (0, -24, 0), waist=0.06)
    crystal(p, 0.09, 0.2, 0.18, ("rust", "red", "glow_red", "glow_red"), (0.24, -0.1, -0.33), (0, 26, 0), waist=0.05)


@model("piece_blue_crystal", ground=False)
@fitted()
def blue_crystal(m):
    # A cluster of icicles, thin and cold, with twinkles.
    p = aim(m)
    crystal(p, 0.19, 0.66, 0.5, ("blue", "glow_blue", "cloth_blue", "blue", "glow_cyan"), turn=(0, 0, 20), waist=0.16)
    for x, y, z, r, up, turn in ((-0.2, 0.04, -0.12, 0.12, 0.42, -22), (0.2, -0.05, -0.16, 0.13, 0.44, 24), (0.05, -0.18, -0.28, 0.09, 0.26, 8)):
        crystal(p, r, up, up * 0.6, ("blue", "glow_blue", "cloth_blue", "glow_cyan"), (x, y, z), (0, turn, 10), waist=0.08)
    star(p, (-0.3, -0.1, 0.42), 0.12, "glow_cyan")
    star(p, (0.36, -0.1, 0.4), 0.09, "glow_cyan")


@model("piece_violet_crystal", ground=False)
@fitted()
def violet_crystal(m):
    # Lightning crawls all over it.
    p = aim(m)
    crystal(p, 0.24, 0.56, 0.5, ("purple", "glow_violet", "purple", "purple", "pink"), turn=(0, 0, 8), waist=0.12)
    for s in (0, 1, 2, 3):
        a = 90 * s + 30
        line = []
        for k, (far, more) in enumerate(((0.2, 0), (0.42, 12), (0.33, 30), (0.5, 44), (0.38, 62), (0.22, 78))):
            b = math.radians(a + more)
            line.append((math.cos(b) * far, -0.2 + 0.03 * (k % 2), math.sin(b) * far * 1.05))
        zigzag(p, line, 0.024, "glow_violet" if s % 2 else "pink")


@model("piece_white_crystal", ground=False)
@fitted()
def white_crystal(m):
    # A plain clear stone, with light bursting out all round it.
    p = aim(m)
    crystal(p, 0.21, 0.56, 0.5, ("white", "glow_white", "white", "chrome", "steel"), turn=(0, 0, 14), waist=0.1)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        near, far = 0.33, 0.5 if i % 2 else 0.44
        p.rod((math.cos(a) * near, 0.1, math.sin(a) * near), (math.cos(a) * far, 0.1, math.sin(a) * far), 0.026, "glow_amber", r2=0.008, seg=6)


# ---- Jars, cans and pots ----

@model("piece_bees", ground=False)
@fitted()
def bees(m):
    # A jar of honey-coloured fury.
    m.lathe([(0, 0), (0.3, 0), (0.33, 0.04), (0.33, 0.52), (0, 0.52)], mat="yellow", bevel=0.02, seg=24)
    m.lathe([(0.33, 0.51), (0.33, 0.62), (0.26, 0.7), (0.26, 0.78)], mat="glass_clear", seg=24)
    m.cyl(0.29, 0.13, (0, 0, 0.8), mat="slate", seg=24, bevel=0.015)
    m.ring(0.285, 0.018, (0, 0, 0.75), mat="steel", seg=24, sides=6)

    def bee(name, turn, z, far, tip, s=1.0):
        a = math.radians(turn)
        q = m.part(name, (math.cos(a) * far, math.sin(a) * far, z), (tip, 0, turn + 90))
        q.ball(0.078 * s, mat="orange", squash=(1.35, 0.98, 1), seg=10)
        for x in (-0.045, 0.03):
            q.cyl(0.084 * s, 0.034 * s, (x * s, 0, 0), axis="x", mat="black", seg=10, bevel=0)
        q.ball(0.05 * s, (0.1 * s, 0, 0), mat="black", seg=8)
        for w in (-1, 1):
            q.ball(0.07 * s, (-0.01, w * 0.03 * s, 0.09 * s), (w * -30, -20, 0), "white", (0.75, 0.3, 1.1), 7)
    for i, (turn, z, tip) in enumerate(((-70, 0.38, 20), (-36, 0.18, -30), (-2, 0.38, 15))):
        bee("bee%d" % i, turn, z, 0.31, tip, 1.15)
    bee("loose", -10, 0.93, 0.44, 0, 1.3)


@model("piece_freezing_foam", ground=False)
@fitted()
def freezing_foam(m):
    # A spray can, with frost running down it and foam on its nozzle.
    m.lathe([(0, 0), (0.23, 0), (0.25, 0.03), (0.25, 0.62), (0, 0.62)], mat="blue", bevel=0.012, seg=20)
    m.cyl(0.256, 0.2, (0, 0, 0.17), mat="glass", seg=20)
    m.ring(0.245, 0.02, (0, 0, 0.03), mat="steel", seg=24, sides=6)
    m.lathe([(0, 0.6), (0.255, 0.6), (0.25, 0.66), (0.14, 0.76), (0.1, 0.77), (0.1, 0.82), (0, 0.82)], mat="steel", seg=20)
    m.cyl(0.07, 0.1, (0, 0, 0.86), mat="white", seg=14)
    m.cyl(0.03, 0.08, (0.07, -0.07, 0.87), axis=(1, -1, 0), mat="red", seg=10)
    m.cyl(0.262, 0.1, (0, 0, 0.55), mat="white", seg=20)
    for i in range(9):
        a, long = math.radians(40 * i + 15), (0.18, 0.07, 0.24)[i % 3]
        x, y = math.cos(a) * 0.245, math.sin(a) * 0.245
        m.limb((x, y, 0.52), (x, y, 0.5 - long), 0.055, "white", r2=0.03, seg=7)
    p = aim(m, name="flake", on=(0, 0, 0.2))
    star(p, (0, -0.28, -0.03), 0.12, "glow_white", 6, 0.12)
    for x, z, r in ((0.15, 0.6, 0.09), (0.27, 0.57, 0.07), (0.24, 0.67, 0.06)):
        p.ball(r, (x, -0.1, z), mat="white", seg=8)


@model("piece_sticky_acid", ground=False)
@fitted()
def sticky_acid(m):
    # A squat jar of slime, that's run down the outside.
    m.lathe([(0, 0), (0.34, 0), (0.39, 0.05), (0.39, 0.52), (0.3, 0.62), (0, 0.62)], mat="acid", bevel=0.02, seg=24)
    m.lathe([(0.34, 0.5), (0.41, 0.5), (0.33, 0.61), (0.31, 0.7), (0.28, 0.7)], mat="glass_clear", seg=24)
    m.cyl(0.34, 0.15, (0, 0, 0.72), mat="wood", seg=24, bevel=0.02)
    m.ring(0.335, 0.02, (0, 0, 0.66), mat="wood_dark", seg=24, sides=6)
    for i, (turn, top, long, r) in enumerate(((-80, 0.7, 0.36, 0.07), (-52, 0.68, 0.18, 0.06), (-22, 0.7, 0.5, 0.075), (12, 0.68, 0.24, 0.06))):
        a = math.radians(turn)
        x, y = math.cos(a), math.sin(a)
        m.limb((x * 0.36, y * 0.36, top), (x * 0.4, y * 0.4, top - long), r * 0.7, "leaf_light", r2=r * 0.9, seg=8)
    for turn, z, r in ((-65, 0.2, 0.05), (-35, 0.12, 0.035), (-95, 0.12, 0.04), (0, 0.15, 0.045), (-45, 0.38, 0.03)):
        a = math.radians(turn)
        m.ball(r, (math.cos(a) * 0.385, math.sin(a) * 0.385, z), mat="leaf_light", seg=8)


@model("piece_strong_acid", ground=False)
@fitted()
def strong_acid(m):
    # A chemist's flask, with a cork, and a skull on the label if you look closely.
    r, level = 0.37, 5
    round_ = [(math.sin(math.pi * i / 10) * r, r - math.cos(math.pi * i / 10) * r) for i in range(11)]
    m.lathe([(0, 0.02), (0.2, 0.02)] + round_[2:level + 2] + [(0, round_[level + 1][1])], mat="green", seg=24)
    m.lathe([(0, round_[level + 1][1]), (round_[level + 1][0] * 0.98, round_[level + 1][1] + 0.001), (0, round_[level + 1][1] + 0.012)], mat="acid", seg=24)
    m.lathe(round_[level + 1:-1] + [(0.12, 0.76), (0.12, 0.93), (0.16, 0.95), (0.16, 0.99), (0.1, 0.99)], mat="glass_clear", seg=20)
    m.ring(0.13, 0.025, (0, 0, 0.8), mat="steel", seg=18, sides=6)
    m.cyl(0.095, 0.2, (0, 0, 1.0), mat="cardboard", r2=0.12, seg=16)
    p = aim(m, name="bubbles", on=(0, 0, r))
    for x, z, big in ((-0.14, 0.0, 0.05), (0.12, -0.1, 0.07), (0.02, 0.06, 0.04), (-0.06, -0.15, 0.055), (0.22, 0.04, 0.035)):
        p.ball(big, (x, -math.sqrt(r * r - x * x - z * z) + big * 0.4, z), mat="acid", seg=10)
    star(p, (-0.2, -0.34, 0.2), 0.08, "glow_white")


@model("piece_thermite", ground=False)
@fitted()
def thermite(m):
    # A crucible of something far too hot, spilling and spitting.
    m.lathe([(0, 0), (0.27, 0), (0.37, 0.5), (0.41, 0.52), (0.41, 0.6), (0.34, 0.6), (0.33, 0.52)], mat="iron", bevel=0.014, seg=22)
    for z, r in ((0.14, 0.305), (0.4, 0.357)):
        m.ring(r, 0.022, (0, 0, z), mat="rust", seg=22, sides=5)
    m.cyl(0.35, 0.06, (0, 0, 0.53), mat="glow_orange", seg=22, bevel=0)
    m.ball(0.12, (0.08, -0.04, 0.55), mat="glow_amber", squash=(1.2, 1, 0.4), seg=12)
    for turn, long in ((-62, 0.3), (-40, 0.16), (-85, 0.14)):
        a = math.radians(turn)
        x, y = math.cos(a), math.sin(a)
        m.limb((x * 0.37, y * 0.37, 0.58), (x * (0.42 - long * 0.18), y * (0.42 - long * 0.18), 0.56 - long), 0.05, "orange", r2=0.04, seg=8)
        m.ball(0.06, (x * 0.36, y * 0.36, 0.59), mat="orange", seg=8)
    p = aim(m, name="spits", on=(0, 0, 0.5))
    for x, tall, lean in ((-0.2, 0.24, -0.1), (-0.05, 0.42, -0.04), (0.12, 0.32, 0.08), (0.24, 0.18, 0.1)):
        tongue(p, (x, -0.02, 0.04), tall, 0.055, "orange", lean)
    for x, z, r in ((-0.36, 0.34, 0.07), (0.3, 0.42, 0.08), (0.04, 0.56, 0.06)):
        star(p, (x, -0.05, z), r, "glow_amber", 4, 0.22)


@model("piece_smoke", ground=False)
@fitted()
def smoke(m):
    # A canister, and what's coming out of it.
    m.lathe([(0, 0), (0.24, 0), (0.24, 0.05), (0.22, 0.07), (0.22, 0.38), (0.24, 0.4), (0.24, 0.46), (0, 0.46)], mat="steel", bevel=0.01, seg=24)
    m.cyl(0.225, 0.1, (0, 0, 0.23), mat="white", seg=24)
    m.cyl(0.11, 0.08, (0, 0, 0.5), mat="steel_dark", seg=16)
    p = aim(m, name="cloud", on=(0, 0, 0.52))
    puffs(p, ((0.0, 0, 0.03, 0.12), (0.12, 0.0, 0.17, 0.17), (-0.1, 0.05, 0.27, 0.16), (0.32, 0.02, 0.27, 0.2), (0.1, -0.06, 0.38, 0.2), (0.44, 0.05, 0.1, 0.13), (0.34, 0.1, 0.46, 0.16)))


@model("piece_fuel_gel", ground=False)
@fitted()
def fuel_gel(m):
    # A red jerrycan, with a flame on it.
    m.box((0.66, 0.3, 0.78), (0, 0, 0.39), mat="red", bevel=0.05)
    m.hull([(x, y, z) for y in (-0.13, 0.13) for x, z in ((-0.3, 0.74), (0.3, 0.74), (-0.12, 0.9), (0.28, 0.9))], mat="red", bevel=0.03)
    for y in (-0.07, 0.07):
        m.pipe([(-0.08, y, 0.86), (-0.04, y, 0.99), (0.22, y, 0.99), (0.27, y, 0.88)], 0.03, "red", smooth=2)
    m.cyl(0.08, 0.13, (-0.24, 0, 0.88), axis=(-0.6, 0, 1), mat="steel_dark", seg=14)
    m.cyl(0.1, 0.05, (-0.28, 0, 0.94), axis=(-0.6, 0, 1), mat="black", seg=14)
    for a, b in (((-0.25, 0.1), (0.25, 0.68)), ((-0.25, 0.68), (0.25, 0.1))):
        m.beam((a[0], -0.145, a[1]), (b[0], -0.145, b[1]), (0.075, 0.05), "red")
    m.cyl(0.17, 0.05, (0, -0.16, 0.39), axis="y", mat="yellow", seg=20)
    m.slab([(0.0, 0.53), (0.05, 0.44), (0.1, 0.46), (0.1, 0.34), (0.04, 0.27), (-0.05, 0.27), (-0.1, 0.35), (-0.08, 0.43), (-0.03, 0.42)], 0.03, (0, -0.19, 0), plane="xz", mat="black", bevel=0)
    m.box((0.02, 0.18, 0.5), (0.325, 0, 0.38), mat="rust")


@model("piece_shaped_charge", ground=False)
@fitted(0.95)
def shaped_charge(m):
    # A copper pot, with a hollow in it that points the bang.
    m.lathe([(0, 0), (0.3, 0), (0.34, 0.04), (0.35, 0.16), (0.32, 0.18), (0.32, 0.22), (0.35, 0.24), (0.33, 0.42), (0.17, 0.78), (0.18, 0.82), (0.18, 0.88), (0.13, 0.88), (0.1, 0.8)], mat="copper", bevel=0.012, seg=28)
    m.cyl(0.125, 0.04, (0, 0, 0.83), mat="black", seg=18, bevel=0)
    m.ring(0.335, 0.022, (0, 0, 0.2), mat="wood_dark", seg=28, sides=6)
    m.ring(0.245, 0.022, (0, 0, 0.62), mat="brass", seg=24, sides=6)
    m.ring(0.3, 0.022, (0, 0, 0.48), mat="wood_dark", seg=26, sides=6)


# ---- The rest of what's loaded ----

@model("piece_airburst", ground=False)
@fitted()
def airburst(m):
    # A shell caught halfway through going off.
    p = aim(m, 45, -10)
    r = 0.17
    p.lathe([(0, -0.62), (r * 1.1, -0.62), (r * 1.1, -0.57), (r * 0.95, -0.55), (r, -0.52), (r, -0.26), (r * 0.8, -0.26), (r * 0.8, -0.4), (0, -0.4)], axis="x", mat="steel_dark", bevel=0.008, seg=20)
    p.cyl(r * 1.04, 0.07, (-0.46, 0, 0), axis="x", mat="brass", seg=20)
    p.lathe([(0, 0.33), (r, 0.33)] + nose(r, 0.36, 0.3, 0.7), axis="x", mat="brass", seg=18)
    q = aim(m, name="bang")
    for i in range(9):
        a = math.radians(40 * i + 14)
        far = (0.46, 0.34, 0.4)[i % 3]
        q.cyl(0.13, far, (math.cos(a) * far * 0.5, 0, math.sin(a) * far * 0.5), axis=(math.cos(a), -0.25, math.sin(a)), mat=("orange", "glow_orange", "red")[i % 3], r2=0.004, seg=8, bevel=0)
    q.ball(0.2, (0, -0.04, 0), mat="glow_orange", seg=12)
    q.ball(0.13, (0, -0.13, 0), mat="glow_amber", seg=10)
    for i, (x, z, r) in enumerate(((-0.34, 0.36, 0.06), (-0.12, 0.5, 0.045), (0.36, -0.3, 0.065), (0.5, -0.02, 0.045), (0.1, -0.48, 0.05), (-0.5, 0.1, 0.045))):
        q.box((r * 1.7, r, r * 1.3), (x, -0.05, z), (30 * i, 50 * i, 20), "steel_dark", bevel=0.006)


@model("piece_cluster", ground=False)
@fitted()
def cluster(m):
    # A bomb that's come apart in the middle, and the little ones dropping out.
    r = 0.2
    for i, (angle, out, x) in enumerate(((146, 24, -0.1), (30, 24, 0.1))):
        q = aim(m, angle, -out, 0, (x, 0, 0.12), name="half%d" % i)
        q.lathe([(0, 0.13), (r * 0.8, 0.13), (r * 0.8, 0.0), (r, 0.0), (r, 0.3), (r * 0.55, 0.5), (0, 0.52)], axis="x", mat="olive", bevel=0.006, seg=20)
        q.cyl(r * 0.79, 0.03, (0.125, 0, 0), axis="x", mat="black", seg=18, bevel=0)
        q.ring(r * 0.98, 0.024, (0.2, 0, 0), axis="x", mat=("yellow", "red")[i], seg=20, sides=5)
        if i:
            q.cyl(0.07, 0.08, (0.54, 0, 0), axis="x", mat="brass", seg=12)
        else:
            for k in range(4):
                q.box((0.2, 0.02, 0.15), (0.47, math.cos(math.radians(90 * k)) * 0.13, math.sin(math.radians(90 * k)) * 0.13), (90 * k - 90, 0, 0), "yellow")
    p = aim(m)
    for i, (x, z) in enumerate(((0.0, 0.08), (-0.2, -0.12), (0.19, -0.14), (0.0, -0.25), (-0.27, -0.4), (0.27, -0.42))):
        p.ball(0.088, (x, -0.16, z), mat="brass", seg=8)
        p.cyl(0.095, 0.03, (x, -0.16, z), axis="z", mat="red" if i % 2 else "steel_dark", seg=12, bevel=0)
        p.cyl(0.03, 0.06, (x, -0.16, z + 0.1), axis="z", mat="steel_dark", seg=8, bevel=0)


@model("piece_concussion", ground=False)
@fitted()
def concussion(m):
    # A fat steel round, and the ring of air it knocks out of the way.
    p = aim(m, 40, -20)
    r = 0.165
    for x in (-0.33, 0.24):
        p.cyl(r * 1.1, 0.15, (x, 0, 0), axis="x", mat="brass", seg=22)
    p.cyl(r, 0.62, (-0.05, 0, 0), axis="x", mat="slate", seg=22)
    p.ring(r * 0.55, 0.018, (-0.405, 0, 0), axis="x", mat="dark", seg=18, sides=4)
    p.cyl(r * 0.4, 0.03, (-0.405, 0, 0), axis="x", mat="copper", seg=14)
    q = aim(m, name="wave", at=(0.08, 0.1, 0.05))
    q.ring(0.45, 0.045, axis="y", mat="glow_white", seg=32, sides=6)
    for turn in range(3):
        a = 25 + 120 * turn
        q.pipe([(math.cos(math.radians(a + k * 13)) * 0.57, 0, math.sin(math.radians(a + k * 13)) * 0.57) for k in range(5)], 0.028, "white", seg=6, smooth=1)


@model("piece_tungsten", ground=False)
@fitted()
def tungsten(m):
    # Nothing but a rod: solid, dark and very heavy, with a bright cut end.
    p = aim(m, 38, 24)
    p.lathe([(0, 0), (0.1, 0), (0.125, 0.03), (0.125, 0.92), (0, 0.92)], axis="x", mat="gunmetal", bevel=0.008, seg=22)
    p.lathe([(0, 0.91), (0.122, 0.91), (0.09, 0.96), (0, 0.96)], axis="x", mat="steel", bevel=0.006, seg=22)
    for x in (0.1, 0.15, 0.2, 0.8):
        p.ring(0.124, 0.011, (x, 0, 0), axis="x", mat="steel", seg=22, sides=5)


@model("piece_ricochet", ground=False)
@fitted()
def ricochet(m):
    # A bullet bouncing off a plate.
    m.box((0.72, 0.72, 0.09), (0, 0, 0), mat="steel_dark", bevel=0.02)
    m.box((0.6, 0.6, 0.03), (0, 0, 0.05), mat="steel")
    m.rivets([(x, y, 0.05) for x in (-0.31, 0.31) for y in (-0.31, 0.31)], 0.035)
    m.cyl(0.11, 0.03, (0, 0, 0.062), mat="black", seg=14)
    p = aim(m, -52, 14, on=(0, 0, 0.08), name="bullet")
    r = 0.085
    p.cyl(r, 0.34, (-0.42, 0, 0), axis="x", mat="brass", seg=16)
    p.lathe([(0, -0.26)] + nose(r * 0.95, -0.26, 0.24, 0.5), axis="x", mat="copper", seg=16)
    p.cyl(r * 1.12, 0.05, (-0.58, 0, 0), axis="x", mat="brass", seg=16)
    q = aim(m, on=(0, 0, 0.08), name="sparks")
    for i, (a, far) in enumerate(((72, 0.6), (48, 0.68), (26, 0.52), (92, 0.36), (8, 0.36), (60, 0.42), (150, 0.26), (174, 0.3))):
        b = math.radians(a)
        q.rod((0, -0.02, 0), (math.cos(b) * far, -0.1, math.sin(b) * far), 0.04, "glow_amber" if i % 2 else "glow_orange", r2=0.006, seg=6)
    star(q, (0.03, -0.14, 0.05), 0.2, "glow_white", 5, 0.25)


@model("piece_piano", ground=False)
@fitted()
def piano(m):
    # An upright, with its front towards you and its lid shut.
    p = m.part("it", turn=(0, 0, 18))
    p.box((0.92, 0.24, 0.8), (0, 0.08, 0.44), mat="wood")
    p.box((1.0, 0.32, 0.06), (0, 0.06, 0.87), mat="wood_dark")
    p.box((0.8, 0.03, 0.24), (0, -0.045, 0.68), mat="wood_dark")
    p.box((0.7, 0.03, 0.15), (0, -0.055, 0.68), mat="leather")
    p.box((0.96, 0.3, 0.08), (0, -0.16, 0.42), mat="wood_dark")
    p.box((0.84, 0.2, 0.05), (0, -0.2, 0.465), mat="cream", bevel=0.004)
    for i in range(13):
        if i % 7 not in (2, 6):
            p.box((0.035, 0.12, 0.035), (-0.36 + i * 0.06, -0.165, 0.5), mat="black", bevel=0.004)
    for i in range(1, 14):
        p.box((0.007, 0.2, 0.006), (-0.42 + i * 0.06, -0.202, 0.49), mat="dark", bevel=0)
    p.box((0.86, 0.03, 0.05), (0, -0.085, 0.53), mat="red")
    for x in (-0.45, 0.45):
        p.box((0.08, 0.32, 0.18), (x, -0.16, 0.47), mat="wood")
        p.box((0.07, 0.08, 0.4), (x, -0.27, 0.2), mat="wood_dark", taper=(1.2, 1.3))
        p.box((0.1, 0.44, 0.07), (x, -0.08, 0.03), mat="wood_dark")
    p.box((0.8, 0.02, 0.26), (0, -0.045, 0.22), mat="wood_dark")
    for x in (-0.05, 0.05):
        p.box((0.045, 0.1, 0.02), (x, -0.09, 0.07), mat="brass")


# ---- What goes on its back ----

@model("piece_coolant_flush", ground=False)
@fitted()
def coolant_flush(m):
    # A tank with the plug out.
    m.lathe([(0, 0), (0.27, 0), (0.29, 0.03), (0.29, 0.1), (0, 0.1)], mat="slate", bevel=0.01, seg=24)
    m.cyl(0.27, 0.44, (0, 0, 0.3), mat="blue", seg=24)
    m.cyl(0.276, 0.16, (0, 0, 0.36), mat="glass", seg=24)
    m.lathe([(0, 0.5), (0.29, 0.5), (0.29, 0.58), (0.2, 0.67), (0.09, 0.69), (0.09, 0.76), (0, 0.76)], mat="steel", bevel=0.008, seg=24)
    m.cyl(0.13, 0.04, (0, 0, 0.77), mat="steel_dark", seg=16)
    p = aim(m, name="spout", on=(0, 0, 0.3))
    p.tube(0.09, 0.12, 0.03, (0.28, -0.1, 0), axis=(1, -0.3, 0), mat="steel_dark", seg=14)
    for i, (dx, dz, r) in enumerate(((0.4, 0.24, 0.05), (0.5, 0.06, 0.07), (0.44, -0.14, 0.06), (0.3, -0.28, 0.045))):
        p.pipe([(0.3, -0.12, 0), (0.3 + dx * 0.5, -0.14, dz * 0.75 + 0.05), (0.3 + dx, -0.16, dz)], r, "glass" if i % 2 else "glow_cyan", seg=7, smooth=3, r2=0.012)
        p.ball(0.045 + 0.01 * (i % 2), (0.36 + dx, -0.16, dz + (0.06 if i % 2 else -0.05)), mat="glow_cyan" if i % 2 else "glass", seg=8)


@model("piece_mine_dropper", ground=False)
@fitted()
def mine_dropper(m):
    # A chute with a mine sliding out of the bottom.
    c = aim(m, 68, 12, name="chute", at=(-0.02, 0.08, 0.08))
    c.box((0.42, 0.34, 0.3), (0.3, 0, 0), mat="slate", taper=(1, 1))
    c.box((0.07, 0.4, 0.36), (0.1, 0, 0), mat="yellow")
    c.box((0.07, 0.4, 0.36), (0.5, 0, 0), mat="steel_dark")
    for y in (-0.13, 0.0, 0.13):
        c.box((0.075, 0.055, 0.365), (0.1, y, 0), (30, 0, 0), mat="black", bevel=0)
    c.box((0.02, 0.28, 0.24), (0.062, 0, 0), mat="black", bevel=0)
    c.rivets([(x, -0.17, z) for x in (0.2, 0.42) for z in (-0.1, 0.1)], 0.018, "-y")
    d = m.part("mine", tuple(aim(m, at=(0.06, -0.1, -0.24), name="spot").local.translation), (26, 24, 0))
    d.lathe([(0, -0.09), (0.3, -0.09), (0.36, -0.04), (0.36, 0.03), (0.3, 0.07), (0.24, 0.07), (0.24, 0.1), (0.16, 0.12), (0.16, 0.14), (0, 0.14)], mat="canvas", bevel=0.012, seg=28)
    d.ring(0.355, 0.02, (0, 0, -0.005), mat="iron", seg=28, sides=6)
    d.cyl(0.085, 0.06, (0, 0, 0.15), mat="red", seg=16)
    d.rivets([(x, y, 0.07) for (x, y, _), _ in ring_of(6, 0.275)], 0.022)


@model("piece_oil_slick", ground=False)
@fitted()
def oil_slick(m):
    # A drum tipped over, with its lid off.
    p = m.part("it", (-0.1, 0.06, 0.42), (0, 17, -8))
    p.lathe([(0, -0.4), (0.27, -0.4), (0.27, 0.36), (0.23, 0.36), (0.23, 0.2)], axis="x", mat="rust", bevel=0.01, seg=22)
    for x in (-0.39, -0.13, 0.12, 0.35):
        p.ring(0.27, 0.022, (x, 0, 0), axis="x", mat="rust_dark", seg=22, sides=5)
    p.cyl(0.235, 0.05, (0.27, 0, 0), axis="x", mat="oil", seg=22, bevel=0)
    wrap(p, 0.27, [(-0.09, 35, 13), (0.08, 35, 13)], "yellow", 0.008)
    m.hull([(x, y, z) for x, y, z in ((0.14, -0.15, 0.3), (0.14, 0.13, 0.3), (0.3, -0.14, 0.2), (0.3, 0.12, 0.2), (0.34, -0.15, 0.0), (0.34, 0.13, 0.0), (0.18, -0.15, 0.0), (0.18, 0.13, 0.0))], mat="oil", bevel=0.03)
    for x, y, a, b in ((0.34, 0.0, 0.3, 0.26), (0.44, -0.22, 0.17, 0.13), (0.5, 0.17, 0.17, 0.15), (0.2, -0.22, 0.2, 0.12)):
        m.ball(a, (x, y, 0), mat="oil", squash=(1, b / a, 0.12), seg=14)


@model("piece_overdrive", ground=False)
@fitted()
def overdrive(m):
    # A lever pushed all the way over, and something catching fire.
    p = m.part("it", turn=(0, 0, 40))
    p.hull([(x, y, z) for y in (-0.2, 0.2) for x, z in ((-0.4, 0), (0.4, 0), (0.4, 0.08), (-0.4, 0.08), (0.24, 0.26), (-0.24, 0.26), (0, 0.33))], mat="iron", bevel=0.02)
    p.box((0.92, 0.5, 0.07), (0, 0, 0.0), mat="rust", bevel=0.015)
    p.cyl(0.125, 0.07, (0, -0.2, 0.16), axis="y", mat="steel_dark", seg=20)
    p.box((0.4, 0.09, 0.06), (0, 0, 0.3), mat="black", bevel=0.01)
    p.rod((0.02, 0, 0.2), (-0.24, 0, 0.72), 0.045, "steel", seg=12)
    p.ball(0.135, (-0.26, 0, 0.78), mat="red", seg=18)
    p.rivets([(x, y, 0.035) for x in (-0.41, 0.41) for y in (-0.2, 0.2)], 0.03)
    for i in range(3):
        p.box((0.04, 0.03, 0.075), (-0.065 + 0.065 * i, -0.24, 0.16 + (0.03 if i == 1 else 0)), (0, (i - 1) * 40, 0), ("green", "yellow", "red")[i], 0.004)
    flame(aim(m, name="fire", on=(0.16, 0.16, 0.32)), (0.02, 0, 0), 0.42)


@model("piece_turbo", ground=False)
@fitted()
def turbo(m):
    # A bottle of something that burns too fast, with flames painted up it.
    p = aim(m, 66, -6)

    def thick(x):
        return 0.21 if 0.08 < x < 0.62 else 0.21 - 0.02
    p.lathe([(0, 0), (0.15, 0), (0.2, 0.04), (0.21, 0.09), (0.21, 0.6), (0.19, 0.68), (0.13, 0.75), (0.08, 0.78), (0, 0.78)], axis="x", mat="red", bevel=0.0, seg=26)
    licks(p, 0.21, 0.09, 0.42, "white", 5, 0.008, wide=40)
    licks(p, 0.21, 0.09, 0.34, "blue", 5, 0.014, wide=32)
    licks(p, 0.21, 0.09, 0.22, "orange", 5, 0.02, wide=24)
    p.cyl(0.085, 0.1, (0.81, 0, 0), axis="x", mat="brass", seg=14)
    p.cyl(0.06, 0.12, (0.89, 0, 0), axis="x", mat="steel_dark", seg=12)
    p.cyl(0.045, 0.2, (0.88, 0, -0.1), axis="-z", mat="steel", seg=10)
    p.cyl(0.1, 0.05, (0.97, 0, 0), axis="x", mat="black", seg=8)
    p.pipe([(0.88, 0, -0.18), (0.8, -0.02, -0.29), (0.6, -0.03, -0.31)], 0.032, "rubber", smooth=3)


# ---- What goes under its belly ----

@model("piece_anchor_spikes", ground=False)
@fitted()
def anchor_spikes(m):
    # A ship's anchor, thick enough to hold a mech.
    p = m.part("it", turn=(0, 0, 25))
    p.ring(0.12, 0.038, (0, 0, 0.94), axis="y", mat="steel", seg=20, sides=8)
    p.beam((0, 0, -0.02), (0, 0, 0.86), (0.13, 0.11), "steel_dark", taper=(0.75, 0.8))
    p.cyl(0.05, 0.6, (0, 0, 0.7), axis="x", mat="rust", seg=12)
    for x in (-0.31, 0.31):
        p.ball(0.075, (x, 0, 0.7), mat="steel", seg=10)
    arc = [(math.cos(math.radians(a)) * 0.42, math.sin(math.radians(a)) * 0.42 + 0.4) for a in range(200, 341, 14)]
    for s in (-1, 1):
        run = [(0, -0.02)] + [(x, z) for x, z in arc if x * s > 0.05][:: (1 if s > 0 else -1)]
        for a, b in zip(run, run[1:]):
            p.beam((a[0], 0, a[1]), (b[0], 0, b[1]), (0.12, 0.13), "steel_dark", bevel=0.01)
        p.hull([(s * x, y, z) for x, z, w in ((0.25, 0.23, 0.08), (0.53, 0.18, 0.08), (0.46, 0.52, 0.015), (0.4, 0.2, 0.12)) for y in (-w, w)], mat="steel", bevel=0.012)
    p.hull([(-0.1, -0.07, 0.03), (0.1, -0.07, 0.03), (-0.1, 0.07, 0.03), (0.1, 0.07, 0.03), (0, 0, -0.16)], mat="steel", bevel=0.01)


@model("piece_decoy", ground=False)
@fitted()
def decoy(m):
    # A cardboard cut-out on a stick, with a lamp where its heart would be.
    p = m.part("it", turn=(0, 0, 28))
    half = [(0.12, 0.98), (0.14, 0.86), (0.38, 0.86), (0.42, 0.78), (0.42, 0.46), (0.3, 0.42), (0.26, 0.5), (0.24, 0.4), (0.3, 0.12), (0.34, 0.0), (0.08, 0.0), (0.06, 0.26)]
    p.slab(half + [(-x, z) for x, z in reversed(half)], 0.07, plane="xz", mat="cardboard", bevel=0.01)
    p.box((0.08, 0.08, 1.15), (0, 0.07, 0.3), mat="wood")
    pen = "wood_dark"
    p.box((0.34, 0.03, 0.03), (0, -0.035, 0.42), mat=pen, bevel=0)
    p.box((0.34, 0.03, 0.03), (0, -0.035, 0.78), mat=pen, bevel=0)
    for s in (-1, 1):
        p.box((0.03, 0.03, 0.38), (s * 0.18, -0.035, 0.6), mat=pen, bevel=0)
        p.box((0.13, 0.03, 0.03), (s * 0.34, -0.035, 0.64), mat=pen, bevel=0)
        p.box((0.16, 0.03, 0.03), (s * 0.19, -0.035, 0.2), mat=pen, bevel=0)
        p.cyl(0.03, 0.03, (s * 0.05, -0.035, 0.89), axis="y", mat=pen, seg=10, bevel=0)
    p.cyl(0.12, 0.06, (0, -0.04, 0.6), axis="y", mat="steel_dark", seg=18)
    p.ball(0.09, (0, -0.07, 0.6), mat="glow_red", squash=(1, 0.7, 1), seg=14)
    p.box((0.2, 0.02, 0.05), (0.2, -0.04, 0.1), (0, 25, 0), mat="canvas")


@model("piece_jump_jets", ground=False)
@fitted()
def jump_jets(m):
    # Two rockets side by side, burning.
    p = m.part("it", turn=(0, 0, 45))
    for s in (-1, 1):
        x = s * 0.24
        p.lathe([(0, 0.1), (0.13, 0.1), (0.155, 0.2), (0.155, 0.62), (0.13, 0.76), (0.07, 0.88), (0, 0.92)], (x, 0, 0), mat="steel", seg=20)
        p.cyl(0.162, 0.05, (x, 0, 0.62), mat="orange", seg=20)
        p.cyl(0.162, 0.05, (x, 0, 0.26), mat="steel_dark", seg=20)
        p.lathe([(0, 0.12), (0.09, 0.12), (0.13, 0.0), (0.1, 0.0), (0.06, 0.08)], (x, 0, 0), mat="gunmetal", seg=18)
        p.slab([(x + s * 0.12, 0.42), (x + s * 0.27, 0.18), (x + s * 0.27, 0.06), (x + s * 0.12, 0.16)], 0.05, plane="xz", mat="paint")
        p.lathe([(0, 0.06), (0.095, 0.03), (0.1, -0.05), (0.06, -0.17), (0, -0.32)][::-1], (x, 0, 0), mat="glow_blue", seg=14)
        p.lathe([(0, 0.05), (0.075, 0.02), (0.05, -0.1), (0, -0.2)][::-1], (x, -0.045, 0), mat="glow_white", seg=12)
    for z in (0.32, 0.54):
        p.box((0.26, 0.12, 0.09), (0, 0, z), mat="rust")
    p.box((0.1, 0.17, 0.4), (0, 0, 0.43), mat="steel_dark")


@model("piece_shield_dome", ground=False)
@fitted()
def shield_dome(m):
    # A bubble over the little machine that blows it.
    m.lathe([(0, 0), (0.5, 0), (0.5, 0.05), (0.45, 0.08), (0, 0.08)], mat="steel_dark", bevel=0.01, seg=32)
    m.dome(0.45, (0, 0, 0.07), mat="glass_clear", squash=(1, 1, 1), seg=24)
    m.ring(0.45, 0.028, (0, 0, 0.09), mat="glow_cyan", seg=30, sides=6)
    m.cyl(0.13, 0.12, (0, 0, 0.13), mat="steel", r2=0.08, seg=16)
    m.ball(0.12, (0, 0, 0.27), mat="glow_cyan", seg=14)
    for i in range(3):
        m.pipe([(math.cos(a) * 0.445 * math.cos(math.radians(60 * i)), math.cos(a) * 0.445 * math.sin(math.radians(60 * i)), 0.07 + math.sin(a) * 0.445) for a in (math.pi * k / 12 for k in range(13))], 0.014, "glow_cyan", seg=5, smooth=1)
    m.ring(0.32, 0.014, (0, 0, 0.385), mat="glow_cyan", seg=28, sides=5)
    m.rivets([(x, y, 0.05) for (x, y, _), _ in ring_of(8, 0.475)], 0.025)


# ---- Extras ----

@model("piece_ammo_locker", ground=False)
@fitted()
def ammo_locker(m):
    # An ammunition tin, with a carrying handle and a catch.
    m.box((0.42, 0.78, 0.44), (0, 0, 0.22), mat="olive", bevel=0.02)
    m.box((0.48, 0.84, 0.12), (0, 0, 0.5), mat="olive", bevel=0.02)
    m.box((0.36, 0.72, 0.04), (0, 0, 0.57), mat="moss")
    for y in (-0.17, 0.17):
        m.box((0.07, 0.07, 0.07), (0, y, 0.61), mat="steel_dark")
    m.pipe([(0, -0.17, 0.61), (0, -0.15, 0.7), (0, 0.15, 0.7), (0, 0.17, 0.61)], 0.032, "steel_dark", smooth=3)
    m.box((0.16, 0.05, 0.26), (0, -0.41, 0.4), mat="steel")
    m.box((0.1, 0.05, 0.08), (0, -0.44, 0.33), mat="steel_dark")
    m.box((0.02, 0.5, 0.09), (0.213, 0, 0.32), mat="yellow", bevel=0.004)
    for y in (-0.12, 0.0, 0.12):
        m.cyl(0.03, 0.16, (0.225, y, 0.14), mat="yellow", seg=8)
        m.cyl(0.03, 0.06, (0.225, y, 0.25), mat="yellow", r2=0.004, seg=8, bevel=0)
    m.box((0.45, 0.81, 0.03), (0, 0, 0.02), mat="moss")


@model("piece_bagpipes", ground=False)
@fitted()
def bagpipes(m):
    # A tartan bag under one arm, and pipes going everywhere.
    p = aim(m)
    bag = (0.34, 0.2, 0.22)
    p.ball(1, mat="green", squash=bag, seg=22)
    for axis, spots, mat, wire in (("x", (-0.62, -0.1, 0.42), "red", 0.022), ("x", (-0.36, 0.16), "yellow", 0.01), ("z", (-0.45, 0.35), "red", 0.02), ("z", (-0.05,), "yellow", 0.01)):
        for t in spots:
            k = math.sqrt(1 - t * t)
            round_ = [(math.cos(math.tau * i / 14) * k, math.sin(math.tau * i / 14) * k) for i in range(14)]
            line = [(t, a, b) if axis == "x" else (a, b, t) for a, b in round_]
            p.pipe([(x * bag[0], y * bag[1], z * bag[2]) for x, y, z in line], wire, mat, seg=5, smooth=1, closed=True)

    def drone(a, b, r):
        a, b = Vector(a), Vector(b)
        p.rod(a, b, r, "wood_dark", seg=10)
        p.rod(a + (b - a) * 0.42, a + (b - a) * 0.5, r * 1.5, "cream", seg=10)
        p.rod(a + (b - a) * 0.9, b, r * 1.7, "cream", seg=10)
    drone((-0.18, 0.02, 0.12), (-0.42, 0.05, 0.62), 0.036)
    drone((-0.03, 0.02, 0.16), (-0.1, 0.05, 0.76), 0.036)
    drone((0.12, 0.0, 0.15), (0.24, 0.0, 0.62), 0.036)
    drone((0.26, -0.04, 0.06), (0.52, -0.1, 0.34), 0.03)
    drone((-0.24, -0.05, -0.08), (-0.5, -0.12, -0.42), 0.04)
    p.pipe([(-0.42, 0.05, 0.52), (-0.26, 0.0, 0.44), (-0.1, 0.05, 0.56), (0.08, 0, 0.44), (0.23, 0, 0.5)], 0.02, "gold", seg=6, smooth=3)


@model("piece_bayonet", ground=False)
@fitted()
def bayonet(m):
    p = aim(m, 225, 14, 180 + 28)
    p.slab([(0.0, -0.085), (0.52, -0.085), (0.68, -0.05), (0.8, 0.02), (0.6, 0.085), (0.0, 0.085)], 0.045, plane="xz", mat="chrome", bevel=0.018)
    p.box((0.46, 0.056, 0.035), (0.24, 0, 0.015), mat="steel_dark", bevel=0.004)
    for i in range(5):
        p.box((0.035, 0.05, 0.05), (0.08 + i * 0.07, 0, 0.09), (0, 45, 0), "chrome", 0.004)
    p.box((0.055, 0.1, 0.34), (-0.02, 0, 0), mat="brass", bevel=0.014)
    p.box((0.34, 0.09, 0.12), (-0.2, 0, 0), mat="black", bevel=0.025)
    for i in range(4):
        p.box((0.025, 0.1, 0.13), (-0.09 - i * 0.07, 0, 0), mat="leather", bevel=0.006)
    p.box((0.06, 0.1, 0.16), (-0.39, 0, 0), mat="steel", bevel=0.016)
    p.ring(0.055, 0.02, (0.0, 0, -0.19), axis="x", mat="steel", seg=14, sides=6)


@model("piece_booster_coil", ground=False)
@fitted()
def booster_coil(m):
    # Fat copper wire, wound round a rod, with a glow at either end.
    p = aim(m, 45, -14)
    p.cyl(0.055, 1.06, (0.5, 0, 0), axis="x", mat="steel", seg=14)
    p.cyl(0.1, 0.6, (0.5, 0, 0), axis="x", mat="dark", seg=16)
    p.coil((0.23, 0, 0), (0.77, 0, 0), 0.125, 6, 0.042, "copper", seg=7)
    for x in (0.19, 0.81):
        p.cyl(0.17, 0.05, (x, 0, 0), axis="x", mat="cream", seg=20)
        p.cyl(0.085, 0.06, (x + (0.09 if x > 0.5 else -0.09), 0, 0), axis="x", mat="glow_cyan", seg=14)
    for x in (-0.02, 1.02):
        p.cyl(0.08, 0.07, (x, 0, 0), axis="x", mat="steel_dark", seg=6)


@model("piece_collar_adapter", ground=False)
@fitted()
def collar_adapter(m):
    # A wide flat ring with a hole that's too big, and a bolt every so often.
    p = m.part("it", turn=(14, 14, 0))
    p.lathe([(0.26, -0.09), (0.5, -0.09), (0.5, 0.03), (0.47, 0.06), (0.34, 0.06), (0.34, 0.13), (0.26, 0.13), (0.26, -0.09)], mat="steel", bevel=0.01, seg=32)
    p.lathe([(0.245, 0.1), (0.245, -0.09), (0.27, -0.09), (0.27, 0.1)][::-1], mat="black", seg=28)
    for (x, y, _), a in ring_of(8, 0.415):
        p.bolt(0.036, 0.05, (x, y, 0.07), mat="steel_dark")
    p.ring(0.5, 0.018, (0, 0, -0.03), mat="copper", seg=32, sides=6)


@model("piece_sleeve_adapter", ground=False)
@fitted(0.95)
def sleeve_adapter(m):
    # A thin pipe standing in a thick one.
    m.lathe([(0, 0), (0.36, 0), (0.36, 0.3), (0.25, 0.36), (0, 0.36)], mat="steel_dark", bevel=0.014, seg=28)
    m.ring(0.36, 0.024, (0, 0, 0.09), mat="brass", seg=28, sides=6)
    m.ring(0.36, 0.024, (0, 0, 0.21), mat="brass", seg=28, sides=6)
    m.tube(0.24, 0.5, 0.055, (0, 0, 0.56), mat="steel", inside="black", seg=26)
    for z in (0.46, 0.54):
        m.ring(0.24, 0.014, (0, 0, z), mat="steel_dark", seg=26, sides=5)


@model("piece_fire_computer", ground=False)
@fitted()
def fire_computer(m):
    # An old green screen that's good at sums.
    p = m.part("it", turn=(0, 0, 16))
    p.box((0.62, 0.56, 0.6), (0, 0.06, 0.44), mat="concrete", bevel=0.03, taper=(0.94, 0.92))
    p.box((0.54, 0.05, 0.46), (0, -0.215, 0.46), mat="steel_dark", bevel=0.02)
    p.box((0.44, 0.05, 0.36), (0, -0.23, 0.47), mat="black", bevel=0.012)
    p.box((0.4, 0.03, 0.32), (0, -0.247, 0.47), mat="green", bevel=0.01)
    p.pipe([(-0.17 + 0.034 * i, -0.268, 0.36 + 0.21 * (1 - ((i - 5) / 5) ** 2)) for i in range(11)], 0.014, "glow_green", seg=5, smooth=1)
    p.box((0.36, 0.02, 0.02), (0, -0.266, 0.345), mat="glow_green", bevel=0)
    p.box((0.06, 0.02, 0.06), (0.13, -0.266, 0.385), mat="glow_red", bevel=0)
    p.box((0.7, 0.62, 0.14), (0, 0.04, 0.07), mat="concrete", bevel=0.02)
    p.box((0.62, 0.26, 0.08), (0, -0.38, 0.05), (10, 0, 0), "concrete", 0.015)
    for r in range(3):
        for i in range(7):
            p.box((0.055, 0.05, 0.04), (-0.225 + i * 0.075, -0.46 + r * 0.072, 0.085 + r * 0.012), (10, 0, 0), "red" if (r, i) == (2, 6) else "steel_dark", 0)
    p.vents((0.36, 0.24), 4, (0.305, 0.08, 0.46), mat="dark")
    p.rod((-0.2, 0.2, 0.7), (-0.27, 0.22, 0.98), 0.02, "steel", seg=8)
    p.ball(0.04, (-0.27, 0.22, 0.99), mat="red", seg=10)


@model("piece_flash_hider", ground=False)
@fitted()
def flash_hider(m):
    # A cone with slots down it, wide end out.
    p = aim(m, 32, 30)
    p.cyl(0.11, 0.2, (0.08, 0, 0), axis="x", mat="steel_dark", seg=22)
    for x in (0.03, 0.08, 0.13):
        p.ring(0.11, 0.013, (x, 0, 0), axis="x", mat="steel", seg=20, sides=5)
    p.cyl(0.12, 0.62, (0.48, 0, 0), axis="x", mat="steel", r2=0.255, seg=26)
    p.tube(0.27, 0.12, 0.05, (0.83, 0, 0), axis="x", mat="steel", inside="black", seg=26)
    for i in range(8):
        a = math.radians(45 * i + 10)
        spots = [(x, -math.cos(a) * r, math.sin(a) * r) for x, r in ((0.3, 0.158), (0.7, 0.243))]
        p.limb(*spots, 0.026, "black", r2=0.036, seg=8)


@model("piece_gyro", ground=False)
@fitted()
def gyro(m):
    # Hoops inside hoops, and a heavy wheel spinning in the middle.
    p = aim(m)
    p.ring(0.47, 0.034, axis="y", mat="brass", seg=32, sides=8)
    p.ring(0.37, 0.028, turn=(0, 0, 58), axis="y", mat="gold", seg=30, sides=7)
    q = aim(m, 90, 0, 0, name="wheel")
    q.local = q.local @ Matrix.Rotation(math.radians(24), 4, "Y") @ Matrix.Rotation(math.radians(-24), 4, "Z")
    q.lathe([(0, -0.05), (0.2, -0.05), (0.22, -0.075), (0.29, -0.075), (0.29, 0.075), (0.22, 0.075), (0.2, 0.05), (0, 0.05)], axis="x", mat="steel", bevel=0.01, seg=28)
    q.cyl(0.03, 0.74, axis="x", mat="steel_dark", seg=10)
    q.cyl(0.08, 0.2, axis="x", mat="red", seg=14)
    for z in (-0.47, 0.47):
        p.cyl(0.055, 0.09, (0, 0, z), mat="steel_dark", seg=12)


@model("piece_heat_fins", ground=False)
@fitted()
def heat_fins(m):
    # A stack of thin plates on a copper pipe.
    m.box((0.5, 0.5, 0.62), (0, 0, 0.36), mat="black", bevel=0)
    for i in range(8):
        m.box((0.72, 0.72, 0.042), (0, 0, 0.04 + i * 0.092), mat="steel", bevel=0.007)
    for x, y in ((0.2, 0.2), (-0.2, -0.2)):
        m.cyl(0.055, 0.82, (x, y, 0.37), mat="copper", seg=14)
    m.pipe([(0.2, 0.2, 0.74), (0.17, 0.17, 0.86), (-0.17, -0.17, 0.86), (-0.2, -0.2, 0.74)], 0.055, "copper", smooth=3)


@model("piece_muzzle_brake", ground=False)
@fitted()
def muzzle_brake(m):
    # A stubby pipe with big square holes in its sides.
    p = aim(m, 28, -30)
    r = 0.225
    p.cyl(r * 0.86, 0.78, (0.42, 0, 0), axis="x", mat="black", seg=22, bevel=0)
    p.tube(r, 0.16, 0.065, (0.05, 0, 0), axis="-x", mat="steel", inside="black", seg=26)
    for x, wide in ((0.27, 0.07), (0.46, 0.07), (0.7, 0.24)):
        p.cyl(r, wide, (x, 0, 0), axis="x", mat="steel", seg=26)
    for i in range(4):
        a = math.radians(90 * i + 52)
        p.box((0.6, 0.13, 0.07), (0.4, -math.cos(a) * r * 0.86, math.sin(a) * r * 0.86), (90 - math.degrees(a), 0, 0), "steel", 0.008)
    p.cyl(r * 0.8, 0.14, (0.87, 0, 0), axis="x", mat="steel_dark", seg=22)
    p.ring(r, 0.016, (0.72, 0, 0), axis="x", mat="copper", seg=26, sides=6)


@model("piece_rangefinder", ground=False)
@fitted()
def rangefinder(m):
    # Field glasses with a box of sums on top.
    p = m.part("it", turn=(-14, 0, 12))
    for s in (-1, 1):
        x = s * 0.21
        p.cyl(0.13, 0.42, (x, 0.12, 0), axis="y", mat="olive", seg=20)
        p.lathe([(0, 0), (0.14, 0), (0.18, 0.08), (0.18, 0.26), (0.145, 0.26), (0.14, 0.2), (0, 0.2)], (x, -0.05, 0), axis="-y", mat="steel_dark", bevel=0.008, seg=22)
        p.dome(0.14, (x, -0.24, 0), mat="glass", squash=(1, 1, 0.35), seg=18, axis="-y")
        p.cyl(0.09, 0.13, (x, 0.38, 0), axis="y", mat="black", r2=0.105, seg=16)
        star(p, (x - 0.05, -0.3, 0.05), 0.05, "glow_white")
    p.box((0.34, 0.3, 0.14), (0, 0.1, 0.04), mat="canvas")
    p.box((0.44, 0.26, 0.13), (0, 0.1, 0.16), mat="olive")
    p.cyl(0.05, 0.05, (0, -0.045, 0.165), axis="y", mat="glow_red", seg=12)
    p.cyl(0.06, 0.06, (0.1, 0.1, 0.25), mat="brass", seg=12)


@model("piece_second_trigger", ground=False)
@fitted()
def second_trigger(m):
    # A pistol grip with one trigger behind another.
    p = m.part("it", turn=(0, 0, 32))
    p.box((0.86, 0.17, 0.2), (-0.1, 0, 0.3), mat="gunmetal", bevel=0.02)
    p.box((0.7, 0.13, 0.08), (-0.14, 0, 0.17), mat="steel_dark")
    p.box((0.1, 0.05, 0.06), (0.26, 0, 0.42), mat="steel_dark")
    for i in range(4):
        p.box((0.025, 0.18, 0.13), (0.2 + i * 0.045, 0, 0.31), mat="dark", bevel=0.004)
    p.cyl(0.06, 0.05, (-0.53, 0, 0.32), axis="x", mat="black", seg=14)
    p.hull([(x, y, z) for y in (-0.085, 0.085) for x, z in ((0.04, 0.2), (0.33, 0.2), (0.44, -0.42), (0.17, -0.42), (0.1, -0.05))], mat="wood", bevel=0.03)
    for i in range(3):
        p.box((0.2, 0.18, 0.025), (0.235 + i * 0.025, 0, -0.06 - i * 0.11), (0, 8, 0), "wood_dark", 0.005)
    p.box((0.32, 0.17, 0.05), (0.31, 0, -0.42), mat="steel_dark")
    p.pipe([(0.1, 0, -0.1), (-0.02, 0, -0.15), (-0.36, 0, -0.13), (-0.43, 0, -0.02), (-0.42, 0, 0.14)], 0.032, "steel_dark", smooth=3)
    for x in (-0.06, -0.25):
        p.pipe([(x, 0, 0.16), (x - 0.045, 0, 0.05), (x, 0, -0.07)], 0.036, "red", smooth=3, r2=0.024)


@model("piece_shell_catcher", ground=False)
@fitted()
def shell_catcher(m):
    # A sack, with brass spilling out of it.
    m.lathe([(0, 0), (0.26, 0.0), (0.38, 0.1), (0.4, 0.25), (0.33, 0.43), (0.18, 0.56), (0.17, 0.61), (0.29, 0.73), (0.24, 0.73), (0.13, 0.64)], mat="canvas", seg=22)
    m.ring(0.18, 0.034, (0, 0, 0.585), mat="rope", seg=20, sides=7)
    m.cyl(0.21, 0.04, (0, 0, 0.67), mat="dark", seg=18, bevel=0)

    def empty(name, at, turn, long=0.24):
        q = m.part(name, at, turn)
        q.tube(0.05, long, 0.014, axis="x", mat="brass", inside="black", seg=10)
        q.cyl(0.056, 0.03, (-long / 2, 0, 0), axis="x", mat="brass", seg=10, bevel=0)
    for i, (at, turn) in enumerate((((0.06, -0.08, 0.76), (0, -62, 20)), ((-0.08, -0.03, 0.76), (0, -110, 30)), ((0.03, 0.09, 0.78), (0, -80, 100)), ((0.44, 0.06, 0.03), (0, 0, -30)), ((0.38, -0.2, 0.03), (0, 0, 35)), ((0.6, -0.08, 0.04), (0, -8, 80)))):
        empty("empty%d" % i, at, turn)
    p = aim(m, name="patch", on=(0, 0, 0.24))
    p.box((0.2, 0.05, 0.18), (-0.1, -0.375, -0.02), (-14, 0, -14), "leather", 0.01)


@model("piece_spotlight", ground=False)
@fitted()
def spotlight(m):
    # A big round lamp in a bracket.
    p = aim(m, 205, 42, 180)
    p.lathe([(0, -0.3), (0.13, -0.29), (0.25, -0.2), (0.35, 0.0), (0.38, 0.05), (0.38, 0.14), (0.32, 0.14), (0.3, 0.06), (0, 0.06)], axis="x", mat="cream", bevel=0.01, seg=28)
    p.cyl(0.31, 0.03, (0.07, 0, 0), axis="x", mat="glow_amber", seg=26, bevel=0)
    p.dome(0.2, (0.08, 0, 0), mat="glow_white", squash=(1, 1, 0.35), seg=18, axis="x")
    p.ring(0.35, 0.032, (0.13, 0, 0), axis="x", mat="brass", seg=28, sides=6)
    for x in (-0.13, -0.19):
        p.ring(0.31 if x > -0.15 else 0.265, 0.018, (x, 0, 0), axis="x", mat="steel_dark", seg=24, sides=5)
    q = aim(m, name="bracket", at=(0.06, 0.1, 0))
    q.pipe([(0.0, 0.0, 0.42), (0.28, 0.0, 0.34), (0.4, 0.0, 0.0), (0.28, 0.0, -0.36), (0.02, 0.0, -0.52)], 0.04, "steel_dark", smooth=3)
    q.rod((0.05, 0, 0), (0.42, 0, 0), 0.06, "steel_dark", seg=12)
    q.box((0.38, 0.26, 0.08), (0.04, 0, -0.53), mat="steel_dark")
    q.cyl(0.07, 0.16, (0.0, 0.0, 0.4), mat="brass", seg=12)


@model("piece_suppressor", ground=False)
@fitted()
def suppressor(m):
    # A long fat black pipe with a small hole in it.
    p = aim(m, 40, -28)
    r = 0.135
    p.tube(r, 0.98, r * 0.62, (0.5, 0, 0), axis="-x", mat="black", inside="dark", seg=26, bevel=0.012)
    p.ring(r * 0.42, 0.014, (0.012, 0, 0), axis="x", mat="steel", seg=18, sides=6)
    for x in (0.14, 0.19, 0.24, 0.29):
        p.ring(r, 0.011, (x, 0, 0), axis="x", mat="steel_dark", seg=26, sides=5)
    p.cyl(r * 1.05, 0.13, (0.78, 0, 0), axis="x", mat="gunmetal", seg=26)
    p.cyl(r * 0.6, 0.14, (1.04, 0, 0), axis="x", mat="steel", seg=18)


@model("piece_water_jacket", ground=False)
@fitted()
def water_jacket(m):
    # A fat jacket round a barrel, with a hose, and a window to see the water in.
    m.lathe([(0, 0), (0.25, 0), (0.27, 0.03), (0.27, 0.12), (0.23, 0.15), (0.23, 0.6), (0.27, 0.63), (0.27, 0.72), (0.25, 0.75), (0, 0.75)], mat="slate", bevel=0.01, seg=26)
    m.tube(0.12, 0.24, 0.04, (0, 0, 0.85), mat="steel_dark", seg=20, inside="black")
    for z in (0.22, 0.53):
        m.ring(0.232, 0.02, (0, 0, z), mat="steel", seg=26, sides=6)
    p = aim(m, name="front", on=(0, 0, 0.375))
    p.box((0.15, 0.06, 0.24), (-0.03, -0.235, -0.0), mat="steel_dark", bevel=0.02)
    p.box((0.09, 0.05, 0.17), (-0.03, -0.255, 0.0), mat="glass", bevel=0.015)
    p.cyl(0.065, 0.1, (0.26, -0.08, 0.2), axis="x", mat="brass", seg=12)
    p.pipe([(0.28, -0.08, 0.2), (0.42, -0.08, 0.17), (0.42, -0.08, -0.06), (0.36, -0.12, -0.26), (0.46, -0.16, -0.4), (0.62, -0.16, -0.32)], 0.042, "rubber", smooth=3)
    p.cyl(0.06, 0.13, (0.66, -0.16, -0.29), axis=(1, 0, 0.6), mat="brass", seg=12)


# ---- Mounts ----

@model("piece_counterweight", ground=False)
@fitted()
def counterweight(m):
    # A great lump of iron with an eye on top.
    m.box((0.74, 0.74, 0.5), (0, 0, 0.25), mat="iron", bevel=0.03, taper=(0.8, 0.8))
    m.box((0.8, 0.8, 0.1), (0, 0, 0.02), mat="rust", bevel=0.02)
    m.box((0.3, 0.3, 0.06), (0, 0, 0.52), mat="steel_dark")
    m.ring(0.13, 0.045, (0, 0, 0.67), (0, 0, 45), axis="y", mat="steel", seg=20, sides=8)
    for turn in (-90, 0):
        q = m.part("side%d" % turn, (0, 0, 0.27), (0, 0, turn))
        q.box((0.03, 0.46, 0.3), (0.332, 0, 0), (0, -8, 0), "steel_dark", 0.01)
        # One ton.
        for size, y, z in (((0.03, 0.06, 0.2), -0.1, 0), ((0.03, 0.06, 0.2), 0.09, 0), ((0.03, 0.2, 0.055), 0.09, 0.075), ((0.03, 0.05, 0.05), -0.14, 0.06)):
            q.box(size, (0.343 - z * 0.14, y, z), (0, -8, 0), "cream", 0.004)
        q.rivets([(0.338 - z * 0.14, y, z) for y in (-0.27, 0.27) for z in (-0.13, 0.13)], 0.03, "x")


@model("piece_fixed_mount", ground=False)
@fitted()
def fixed_mount(m):
    # A bracket: an L of thick plate, with a web across the corner.
    p = m.part("it", turn=(0, 0, 0))
    p.box((0.1, 0.72, 0.8), (-0.3, 0, 0.4), mat="steel", bevel=0.02)
    p.box((0.7, 0.72, 0.1), (0.02, 0, 0.0), mat="steel", bevel=0.02)
    for y in (-0.16, 0.16):
        p.hull([(x, y + w, z) for w in (-0.035, 0.035) for x, z in ((-0.27, 0.03), (0.18, 0.03), (-0.27, 0.5))], mat="steel_dark", bevel=0.008)
    for y in (-0.27, 0.27):
        for x in (-0.06, 0.26):
            p.cyl(0.075, 0.02, (x, y, 0.055), mat="steel", seg=14, bevel=0)
            p.bolt(0.052, 0.06, (x, y, 0.08), mat="brass")
        for z in (0.24, 0.66):
            p.cyl(0.075, 0.02, (-0.245, y, z), axis="x", mat="steel", seg=14, bevel=0)
            p.bolt(0.052, 0.06, (-0.22, y, z), axis="x", mat="brass")


@model("piece_gimbal", ground=False)
@fitted()
def gimbal(m):
    # Gold hoops, one in another, in an iron cradle.
    p = m.part("it", turn=(0, 0, 30))
    for s in (-1, 1):
        p.hull([(s * x, y, z) for y in (-0.09, 0.09) for x, z in ((0.44, 0.52), (0.53, 0.52), (0.53, -0.02), (0.3, -0.02))], mat="steel_dark", bevel=0.012)
        p.cyl(0.075, 0.12, (s * 0.47, 0, 0.5), axis="x", mat="steel", seg=14)
    p.box((1.12, 0.34, 0.1), (0, 0, -0.03), mat="steel_dark", bevel=0.02)
    p.rivets([(x, y, 0.02) for x in (-0.48, 0.48) for y in (-0.13, 0.13)], 0.03)
    c = (0, 0, 0.5)
    p.ring(0.385, 0.045, c, axis="y", mat="gold", seg=32, sides=8)
    p.ring(0.275, 0.04, c, (0, 0, 28), axis="y", mat="brass", seg=28, sides=8)
    p.ring(0.17, 0.036, c, (24, 0, 0), axis="y", mat="gold", seg=24, sides=8)
    p.cyl(0.085, 0.2, c, axis="y", mat="gunmetal", seg=16)
    p.cyl(0.05, 0.22, c, axis="y", mat="black", seg=12, bevel=0)


@model("piece_outrigger", ground=False)
@fitted()
def outrigger(m):
    # Two legs that fold out, each with a big flat foot.
    p = aim(m, name="top", at=(0, 0, 0.36))
    p.box((0.34, 0.24, 0.2), (0, 0, 0), mat="paint", bevel=0.02)
    p.box((0.2, 0.26, 0.08), (0, 0, 0.0), mat="paint_dark")
    q = aim(m, name="legs")
    for s in (-1, 1):
        q.cyl(0.075, 0.26, (s * 0.15, -0.02, 0.32), axis="y", mat="steel", seg=14)
        q.beam((s * 0.15, 0, 0.32), (s * 0.4, 0, -0.2), (0.125, 0.13), "steel_dark", taper=(0.85, 0.85))
        q.rod((s * 0.37, 0, -0.14), (s * 0.45, 0, -0.34), 0.05, "chrome", seg=10)
        q.rod((s * 0.05, -0.05, 0.22), (s * 0.3, -0.05, 0.02), 0.032, "chrome", seg=10)
        q.rod((s * 0.05, -0.05, 0.22), (s * 0.19, -0.05, 0.11), 0.05, "steel", seg=10)
        q.ball(0.06, (s * 0.45, 0, -0.34), mat="steel", seg=10)
        f = m.part("foot%d" % s, tuple(aim(m, at=(s * 0.45, 0, -0.41), name="spot%d" % s).local.translation))
        f.lathe([(0, -0.04), (0.16, -0.04), (0.16, 0.01), (0.07, 0.05), (0, 0.05)], mat="yellow", bevel=0.01, seg=18)


@model("piece_quick_release", ground=False)
@fitted()
def quick_release(m):
    # A clamp, and the red lever that lets go of it.
    p = aim(m)
    turn = Matrix.Rotation(math.radians(24), 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "X")
    p.local = p.local @ turn
    arc = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(40, 321, 20)]
    p.slab([(x * 0.36, z * 0.36) for x, z in arc] + [(x * 0.22, z * 0.22) for x, z in reversed(arc)], 0.24, (0, 0, -0.12), plane="xz", mat="steel", bevel=0.014)
    for z in (0.2, -0.2):
        p.box((0.2, 0.24, 0.12), (0.31, 0, -0.12 + z), mat="steel_dark", bevel=0.016)
    p.cyl(0.045, 0.62, (0.33, 0, -0.08), mat="chrome", seg=12)
    p.bolt(0.085, 0.07, (0.33, 0, -0.41), mat="brass")
    p.cyl(0.085, 0.2, (0.33, 0, 0.22), axis="y", mat="steel_dark", seg=16)
    p.hull([(x, y, z) for x, z, w in ((0.38, 0.17, 0.06), (0.36, 0.3, 0.06), (0.05, 0.31, 0.055), (0.05, 0.44, 0.055), (-0.33, 0.46, 0.07), (-0.36, 0.57, 0.07)) for y in (-w, w)], mat="red", bevel=0.02)
    p.cyl(0.04, 0.22, (0.33, 0, 0.23), axis="y", mat="brass", seg=12)


@model("piece_recoil_sled", ground=False)
@fitted()
def recoil_sled(m):
    # A carriage on two rails, with a long spring behind it.
    p = aim(m, 24, 10, 34)
    p.box((1.06, 0.4, 0.06), (0, 0, 0), mat="steel_dark", bevel=0.012)
    for y in (-0.17, 0.17):
        p.box((1.06, 0.07, 0.12), (0, y, 0.07), mat="gunmetal")
        p.cyl(0.03, 1.0, (0, y, 0.15), axis="x", mat="chrome", seg=10)
    for x in (-0.5, 0.5):
        p.box((0.08, 0.42, 0.24), (x, 0, 0.1), mat="steel_dark", bevel=0.014)
    p.cyl(0.035, 1.0, (0, 0, 0.19), axis="x", mat="steel", seg=10)
    p.coil((-0.46, 0, 0.19), (0.14, 0, 0.19), 0.115, 7, 0.034, "yellow", seg=6)
    p.box((0.26, 0.42, 0.17), (0.27, 0, 0.23), mat="paint", bevel=0.016)
    p.box((0.17, 0.26, 0.06), (0.27, 0, 0.34), mat="steel")
    p.rivets([(0.27 + x, y, 0.315) for x in (-0.1, 0.1) for y in (-0.17, 0.17)], 0.02)


@model("piece_shielded_mount", ground=False)
@fitted()
def shielded_mount(m):
    # The door off a bank vault, on two brackets.
    p = m.part("it", turn=(0, 0, 32))
    p.box((0.72, 0.1, 0.9), (0.06, 0, 0), mat="brass", bevel=0.02)
    p.box((0.58, 0.05, 0.76), (0.06, -0.06, 0), mat="gold", bevel=0.016)
    p.rivets([(0.06 + x, -0.052, z) for x in (-0.32, 0.32) for z in (-0.4, -0.2, 0, 0.2, 0.4)] + [(0.06 + x, -0.052, z) for x in (-0.16, 0.0, 0.16) for z in (-0.415, 0.415)], 0.026, "-y")
    p.ring(0.17, 0.03, (0.06, -0.17, 0.02), axis="y", mat="steel", seg=24, sides=8)
    for i in range(3):
        a = math.radians(60 * i + 15)
        p.rod((0.06 - math.cos(a) * 0.17, -0.17, 0.02 - math.sin(a) * 0.17), (0.06 + math.cos(a) * 0.17, -0.17, 0.02 + math.sin(a) * 0.17), 0.022, "steel", seg=8)
    p.cyl(0.055, 0.16, (0.06, -0.12, 0.02), axis="y", mat="steel_dark", seg=14)
    for z in (-0.27, 0.27):
        p.box((0.2, 0.2, 0.09), (-0.34, 0.1, z), mat="steel_dark", bevel=0.012)
        p.cyl(0.06, 0.2, (-0.39, 0, z), mat="steel", seg=14)
        p.beam((-0.2, 0.05, z), (0.06, 0.34, 0), (0.08, 0.08), "steel_dark")


@model("piece_shoulder_brace", ground=False)
@fitted()
def shoulder_brace(m):
    # A padded crossbar in an iron frame.
    p = m.part("it", turn=(0, 0, 28))
    for s in (-1, 1):
        p.box((0.09, 0.12, 0.78), (s * 0.45, 0, 0.0), mat="steel", bevel=0.014)
        p.box((0.13, 0.34, 0.08), (s * 0.45, 0.0, -0.4), mat="steel_dark", bevel=0.014)
        p.cyl(0.07, 0.13, (s * 0.45, 0, 0.36), axis="y", mat="steel_dark", seg=14)
    p.cyl(0.045, 0.94, (0, 0, 0.27), axis="x", mat="steel_dark", seg=12)
    p.cyl(0.155, 0.56, (0, 0, 0.27), axis="x", mat="leather", seg=22, bevel=0.03)
    for x in (-0.19, 0.0, 0.19):
        p.ring(0.153, 0.016, (x, 0, 0.27), axis="x", mat="brass", seg=22, sides=5)
    p.cyl(0.036, 0.94, (0, 0, -0.26), axis="x", mat="steel_dark", seg=12)
    p.beam((-0.42, 0, -0.24), (0.42, 0, 0.08), (0.05, 0.06), "steel")


@model("piece_spring_mount", ground=False)
@fitted()
def spring_mount(m):
    # One enormous spring between two plates.
    m.lathe([(0, 0), (0.33, 0), (0.33, 0.07), (0.2, 0.1), (0, 0.1)], mat="steel_dark", bevel=0.012, seg=26)
    m.coil((0, 0, 0.1), (0, 0, 0.8), 0.215, 4.5, 0.055, "steel", seg=8)
    m.cyl(0.1, 0.8, (0, 0, 0.45), mat="black", seg=14)
    m.lathe([(0, 0.8), (0.2, 0.8), (0.31, 0.84), (0.31, 0.93), (0.13, 0.93), (0.12, 0.87), (0, 0.87)], mat="steel", bevel=0.01, seg=26)
    m.rivets([(x, y, 0.925) for (x, y, _), _ in ring_of(6, 0.22, 15)], 0.03, mat="brass")
    m.cyl(0.12, 0.02, (0, 0, 0.87), mat="black", seg=18, bevel=0)


@model("piece_swivel_mount", ground=False)
@fitted()
def swivel_mount(m):
    # A turntable, with arrows to say which ways it goes.
    m.lathe([(0, 0), (0.3, 0), (0.3, 0.05), (0.2, 0.09), (0.17, 0.3), (0, 0.3)], mat="steel_dark", bevel=0.01, seg=26)
    for z in (0.13, 0.19, 0.25):
        m.ring(0.19, 0.026, (0, 0, z), mat="black", seg=18, sides=6)
    m.lathe([(0, 0.3), (0.42, 0.3), (0.45, 0.33), (0.45, 0.39), (0.42, 0.42), (0, 0.42)], mat="steel", bevel=0.01, seg=28)
    m.cyl(0.15, 0.07, (0, 0, 0.44), mat="steel", seg=20)
    m.cyl(0.075, 0.09, (0, 0, 0.445), mat="black", seg=14, bevel=0)
    for (x, y, _), _a in ring_of(6, 0.32, 15):
        m.bolt(0.04, 0.05, (x, y, 0.435), mat="brass")
    for s in (-1, 1):
        mid = -45
        line = [mid + s * (10 + 10 * k) for k in range(6)]
        m.pipe([(math.cos(math.radians(a)) * 0.46, math.sin(math.radians(a)) * 0.46, 0.02) for a in line], 0.036, "yellow", seg=6, smooth=1)
        a = math.radians(line[-1])
        tip = Vector((-math.sin(a), math.cos(a), 0)) * s
        m.cyl(0.11, 0.22, Vector((math.cos(a) * 0.46, math.sin(a) * 0.46, 0.02)) + tip * 0.09, axis=tip, mat="yellow", r2=0.004, seg=12, bevel=0)


# ---- What goes on its nose ----

@model("piece_ram_plate", ground=False)
@fitted()
def ram_plate(m):
    # A bulldozer's blade, with teeth along the bottom.
    p = m.part("it", turn=(0, 0, 26))
    curve = [(0.05, 0.72), (0.0, 0.62), (0.07, 0.34), (0.02, 0.05), (-0.12, -0.08)]
    outline = curve + [(a + 0.09, b) for a, b in reversed(curve)]
    p.slab(outline, 1.06, plane="yz", mat="yellow", bevel=0.01)
    p.box((1.12, 0.12, 0.09), (0, 0.08, 0.72), mat="paint", bevel=0.016)
    p.box((1.1, 0.08, 0.13), (0, -0.08, -0.03), (-52, 0, 0), "steel_dark", 0.012)
    for x in (-0.44, -0.22, 0, 0.22, 0.44):
        p.hull([(x + w * s, y, z) for s in (-1, 1) for w, y, z in ((0.075, 0.02, 0.03), (0.075, -0.07, 0.07), (0.045, -0.21, -0.12), (0.045, -0.1, -0.13))], mat="steel", bevel=0.008)
    for x in (-0.49, 0.49):
        p.rivets([(x, y, z) for y, z in ((-0.005, 0.6), (0.045, 0.44), (0.055, 0.28), (0.02, 0.13))], 0.03, "-y")
    for i in range(4):
        q = -0.33 + i * 0.22
        p.beam((q - 0.07, 0.06, 0.25), (q + 0.07, 0.02, 0.56), (0.09, 0.05), "black", bevel=0)


@model("piece_repair_arm", ground=False)
@fitted()
def repair_arm(m):
    # A jointed arm holding out a spanner.
    m.lathe([(0, 0), (0.2, 0), (0.2, 0.05), (0.14, 0.09), (0.13, 0.16), (0, 0.16)], (0, 0, -0.02), mat="steel_dark", bevel=0.01, seg=20)
    p = aim(m, on=(0, 0, 0.16))
    p.cyl(0.105, 0.2, (0, 0, 0.0), axis="y", mat="steel_dark", seg=18)
    p.cyl(0.05, 0.23, (0, 0, 0.0), axis="y", mat="brass", seg=12)
    p.beam((0, 0, 0), (-0.13, 0, 0.5), (0.14, 0.15), "orange", bevel=0.016)
    p.rod((0.07, -0.02, 0.05), (-0.02, -0.02, 0.42), 0.03, "chrome", seg=10)
    p.cyl(0.1, 0.2, (-0.13, 0, 0.52), axis="y", mat="steel_dark", seg=18)
    p.cyl(0.05, 0.23, (-0.13, 0, 0.52), axis="y", mat="brass", seg=12)
    p.beam((-0.13, 0, 0.52), (0.26, 0, 0.62), (0.12, 0.13), "paint", bevel=0.016)
    p.cyl(0.08, 0.17, (0.27, 0, 0.62), axis="y", mat="steel_dark", seg=16)
    # The spanner hangs from its wrist.
    a, b = Vector((0.27, -0.06, 0.62)), Vector((0.56, -0.06, 0.1))
    way = (b - a).normalized()
    p.beam(a, b, (0.06, 0.1), "chrome", bevel=0.012)
    angle = math.atan2(way.z, way.x)
    for end, face, size in ((b, angle, 0.15), (a, angle + math.pi, 0.11)):
        arc = [face + math.radians(k) for k in range(35, 326, 29)]
        ring = [(end.x + math.cos(t) * size, end.z + math.sin(t) * size) for t in arc]
        inner = [(end.x + math.cos(t) * size * 0.45, end.z + math.sin(t) * size * 0.45) for t in (arc[0] - 0.1, face + math.pi * 0.6, face + math.pi * 1.4, arc[-1] + 0.1)]
        p.slab(ring + inner[::-1], 0.085, (0, -0.06, 0), plane="xz", mat="chrome", bevel=0.01)


@model("piece_shock_pulse", ground=False)
@fitted()
def shock_pulse(m):
    # A thumper on a post, and the rings that come off it.
    m.lathe([(0, 0), (0.2, 0), (0.2, 0.07), (0, 0.07)], mat="steel_dark", bevel=0.01, seg=22)
    m.coil((0, 0, 0.07), (0, 0, 0.36), 0.115, 4, 0.034, "copper", seg=6)
    m.cyl(0.085, 0.36, (0, 0, 0.22), mat="dark", seg=14)
    m.lathe([(0, 0.36), (0.16, 0.36), (0.16, 0.42), (0.1, 0.46), (0, 0.46)], mat="steel", bevel=0.008, seg=20)
    m.ball(0.12, (0, 0, 0.55), mat="glow_amber", seg=14)
    for r, thick in ((0.33, 0.034), (0.5, 0.034)):
        m.ring(r, thick, (0, 0, 0.04), mat="yellow" if r > 0.4 else "glow_amber", seg=32, sides=6, squash=0.7)
    p = aim(m, name="bracket")
    p.box((0.34, 0.2, 0.09), (0.16, 0.16, 0.54), mat="slate", bevel=0.012)
    p.box((0.1, 0.24, 0.46), (0.33, 0.16, 0.36), mat="slate", bevel=0.012)
    p.rivets([(0.33, 0.04, z) for z in (0.22, 0.48)], 0.026, "-y")


@model("piece_smoke_launcher", ground=False)
@fitted()
def smoke_launcher(m):
    # Three tubes in a rack, and one of them has just gone.
    p = aim(m, 26, 22, at=(-0.16, 0, -0.14))
    for i, (y, z) in enumerate(((-0.02, 0.2), (-0.165, -0.04), (0.13, -0.04))):
        p.tube(0.13, 0.7, 0.03, (0, y, z), axis="x", mat="rust", inside="black", seg=16)
        p.ring(0.13, 0.02, (0.32, y, z), axis="x", mat="steel", seg=16, sides=5)
    for x in (-0.22, 0.1):
        p.hull([(x + w, y, z) for w in (-0.035, 0.035) for y, z in ((-0.3, -0.12), (0.27, -0.12), (0.27, 0.05), (0.08, 0.26), (-0.12, 0.26), (-0.3, 0.05))], mat="steel_dark", bevel=0.01)
    q = aim(m, name="cloud", at=(0.19, 0.0, 0.14))
    puffs(q, ((0.0, 0, 0.0, 0.09), (0.08, 0.0, 0.1, 0.12), (-0.03, 0.04, 0.2, 0.12), (0.2, 0.0, 0.18, 0.14), (0.09, -0.04, 0.29, 0.14)), ("concrete", "white"))


@model("piece_winch", ground=False)
@fitted()
def winch(m):
    # A drum of cable in a frame, with the hook let out.
    p = m.part("it", turn=(0, 0, 28))
    for x in (-0.4, 0.4):
        p.cyl(0.27, 0.07, (x, 0, 0.12), axis="x", mat="steel", seg=20)
        p.cyl(0.09, 0.14, (x * 1.08, 0, 0.12), axis="x", mat="steel_dark", seg=14)
        p.box((0.09, 0.42, 0.12), (x, 0.0, -0.13), mat="steel_dark", bevel=0.012)
    p.cyl(0.15, 0.78, (0, 0, 0.12), axis="x", mat="steel_dark", seg=18, bevel=0)
    for i in range(8):
        p.ring(0.17, 0.045, (-0.3 + i * 0.086, 0, 0.12), axis="x", mat="rope", seg=14, sides=5)
    p.box((0.74, 0.08, 0.07), (0, 0.17, -0.14), mat="steel_dark")
    p.rod((0.08, -0.2, 0.12), (0.08, -0.2, -0.34), 0.032, "rope", seg=8)
    p.box((0.11, 0.09, 0.1), (0.08, -0.2, -0.33), mat="yellow", bevel=0.012)
    hook = [(0.08, -0.36), (0.08, -0.43), (0.19, -0.5), (0.19, -0.62), (0.07, -0.68), (-0.05, -0.61), (-0.05, -0.52)]
    p.pipe([(x, -0.2, z) for x, z in hook], 0.04, "steel", smooth=3, r2=0.02)
    p.rod((0.46, 0, 0.12), (0.52, -0.16, 0.3), 0.03, "steel", seg=8)
    p.cyl(0.045, 0.16, (0.58, -0.16, 0.3), axis="x", mat="red", seg=10)


# ---- Springs ----

def strut(p, coil=None, turns=6, body="steel", fat=1.0):
    """A shock absorber along X, 1 long, with an eye at each end, and a spring round it if `coil` is a colour."""
    eyelet(p, 0.0, 0.085, 0.13)
    eyelet(p, 1.0, 0.085, 0.13)
    p.cyl(0.075 * fat, 0.42, (0.29, 0, 0), axis="x", mat=body, seg=18)
    p.cyl(0.035 * fat, 0.46, (0.71, 0, 0), axis="x", mat="chrome", seg=12)
    if coil:
        for x in (0.14, 0.86):
            p.cyl(0.165, 0.05, (x, 0, 0), axis="x", mat="steel_dark", seg=20)
        p.coil((0.17, 0, 0), (0.83, 0, 0), 0.125, turns, 0.036, coil, seg=7)


@model("piece_coil_springs", ground=False)
@fitted()
def coil_springs(m):
    strut(aim(m, 48, -8), "yellow", 6)


@model("piece_hydraulic_springs", ground=False)
@fitted()
def hydraulic_springs(m):
    # All chrome: a fat cylinder, and the ram that slides in it.
    p = aim(m, 48, -8)
    eyelet(p, 0.0, 0.12, 0.16)
    eyelet(p, 1.0, 0.12, 0.16)
    p.cyl(0.05, 0.4, (0.25, 0, 0), axis="x", mat="chrome", seg=14)
    p.lathe([(0, 0.36), (0.11, 0.36), (0.15, 0.39), (0.15, 0.82), (0.11, 0.86), (0, 0.86)], axis="x", mat="chrome", bevel=0.008, seg=22)
    for x in (0.42, 0.79):
        p.cyl(0.162, 0.055, (x, 0, 0), axis="x", mat="steel_dark", seg=22)
    p.cyl(0.154, 0.07, (0.6, 0, 0), axis="x", mat="blue", seg=22)
    p.pipe([(0.46, -0.03, 0.14), (0.46, -0.04, 0.24), (0.74, -0.04, 0.24), (0.74, -0.03, 0.14)], 0.03, "copper", smooth=3)


@model("piece_active_springs", ground=False)
@fitted()
def active_springs(m):
    # A strut with a box of electronics strapped to it, feeling the ground.
    p = aim(m, 78, -4)
    strut(p, "rust", 5)
    q = aim(m, name="box", at=(0.34, -0.06, 0.52))
    q.box((0.3, 0.24, 0.3), (0, 0, 0), mat="cream", bevel=0.02)
    q.box((0.18, 0.03, 0.1), (0, -0.125, 0.05), mat="black", bevel=0.006)
    zigzag(q, [(-0.07, -0.145, 0.04), (-0.03, -0.145, 0.04), (0.0, -0.145, 0.085), (0.03, -0.145, 0.03), (0.07, -0.145, 0.05)], 0.011, "glow_green")
    for x, mat in ((-0.06, "glow_red"), (0.06, "glow_green")):
        q.cyl(0.026, 0.04, (x, -0.12, -0.07), axis="y", mat=mat, seg=10, bevel=0)
    q.box((0.16, 0.12, 0.1), (-0.18, 0.02, 0), mat="steel_dark")
    q.pipe([(0.02, 0, -0.14), (0.05, 0, -0.32), (-0.1, -0.02, -0.42), (-0.28, -0.04, -0.45)], 0.026, "red", smooth=3)
    q.pipe([(0.02, 0, 0.14), (0.0, 0, 0.32), (-0.13, 0, 0.36)], 0.026, "blue", smooth=3)


@model("piece_leaf_springs", ground=False)
@fitted()
def leaf_springs(m):
    # Bent strips of steel, one on another, held by a strap.
    p = m.part("it", turn=(0, 0, 30))

    def leaf(half, drop, mat):
        top = [(x, 0.95 * x * x - drop) for x in (half * k / 6 for k in range(-6, 7))]
        p.slab(top + [(x, z - 0.052) for x, z in reversed(top)], 0.3, plane="xz", mat=mat, bevel=0.007)
    for i, half in enumerate((0.52, 0.46, 0.38, 0.29, 0.2)):
        leaf(half, i * 0.066, "steel" if i % 2 == 0 else "steel_dark")
    for s in (-1, 1):
        p.cyl(0.07, 0.32, (s * 0.54, 0, 0.26), axis="y", mat="steel_dark", seg=16)
        p.cyl(0.035, 0.36, (s * 0.54, 0, 0.26), axis="y", mat="brass", seg=12)
    p.box((0.14, 0.38, 0.42), (0, 0, -0.16), mat="rust", bevel=0.014)
    for y in (-0.12, 0.12):
        p.bolt(0.04, 0.06, (0, y, 0.07), mat="steel")


@model("piece_locked_springs", ground=False)
@fitted()
def locked_springs(m):
    # A strut wound up in chain, with a padlock on it.
    p = aim(m, 48, -8)
    strut(p, None, body="iron", fat=1.5)
    p.cyl(0.1, 0.3, (0.7, 0, 0), axis="x", mat="rust", seg=16)
    for x, lean in ((0.3, 0.1), (0.62, -0.1)):
        line = [(x + lean * math.cos(math.tau * i / 8), -math.cos(math.tau * i / 8) * 0.155, math.sin(math.tau * i / 8) * 0.155) for i in range(9)]
        p.chain(line, 0.17, "steel", 0.026)
    q = aim(m, name="lock", at=(0.47, -0.24, 0.1))
    q.pipe([(-0.09, 0, 0.0), (-0.09, 0, 0.14), (-0.05, 0, 0.21), (0.05, 0, 0.21), (0.09, 0, 0.14), (0.09, 0, 0.0)], 0.032, "chrome", smooth=2)
    q.box((0.32, 0.14, 0.27), (0, 0, -0.1), mat="gold", bevel=0.025)
    q.cyl(0.038, 0.03, (0, -0.07, -0.07), axis="y", mat="black", seg=12, bevel=0)
    q.box((0.035, 0.03, 0.1), (0, -0.07, -0.12), mat="black", bevel=0)


@model("piece_rocker", ground=False)
@fitted()
def rocker(m):
    # An iron arm with a pivot in its middle and an eye at each end.
    p = aim(m, 38, -6)
    p.local = p.local @ Matrix.Rotation(math.radians(18), 4, "Z")
    top = [(-0.5, 0.1), (-0.3, 0.09), (-0.14, 0.17), (0.14, 0.17), (0.3, 0.09), (0.5, 0.1)]
    p.slab(top + [(x, -z) for x, z in reversed(top)], 0.13, plane="xz", mat="iron", bevel=0.016)
    for x, r in ((-0.5, 0.135), (0.5, 0.135), (0.0, 0.2)):
        p.cyl(r, 0.22, (x, 0, 0), axis="y", mat="steel_dark", seg=20)
        p.cyl(r * 0.6, 0.25, (x, 0, 0), axis="y", mat="brass" if r > 0.15 else "steel", seg=16)
        p.bolt(r * 0.32, 0.29, (x, 0, 0), axis="y", mat="steel_dark" if r > 0.15 else "black")
    for x in (-0.27, 0.27):
        p.cyl(0.05, 0.14, (x, 0, 0), axis="y", mat="black", seg=14, bevel=0)
