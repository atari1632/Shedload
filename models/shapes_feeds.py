"""Everything that feeds a weapon. They clip on under it at 0 and hang down, with their best side outwards, along -Y."""
import math

from kit import both, model, ring_of


def shell(m, at, way, r, long, tip="copper", case="brass", seg=12, rim=True):
    """A round of ammunition, from the middle of its base."""
    if rim:
        m.lathe([(0, 0), (r * 1.12, 0), (r * 1.12, long * 0.05), (r, long * 0.06), (r, long * 0.6), (r * 0.86, long * 0.66)], at, axis=way, mat=case, seg=seg)
    else:
        m.lathe([(0, 0), (r, 0), (r, long * 0.6), (r * 0.86, long * 0.66)], at, axis=way, mat=case, seg=seg)
    m.lathe([(r * 0.86, long * 0.64), (r * 0.82, long * 0.74), (r * 0.52, long * 0.91), (0, long)], at, axis=way, mat=tip, seg=seg)


def bolt_sign(m, at, size, plane, mat="yellow", thick=0.008):
    """A flash of lightning."""
    line = [(0.15, 0.5), (-0.3, -0.06), (-0.03, -0.06), (-0.15, -0.5), (0.3, 0.1), (0.04, 0.1)]
    m.slab([(a * size, b * size) for a, b in line], thick, at, plane=plane, mat=mat, bevel=0.001)


def gauge(m, at, r, way="-y"):
    """A dial, facing outwards."""
    x, y, z = at
    m.cyl(r, 0.018, (x, y, z), axis=way, mat="brass", seg=14)
    m.cyl(r * 0.8, 0.004, (x, y - 0.010, z), axis=way, mat="white", seg=14, bevel=0)
    m.beam((x - r * 0.1, y - 0.0125, z - r * 0.15), (x + r * 0.42, y - 0.0125, z + r * 0.45), (r * 0.2, 0.003), mat="red", bevel=0)


def bar(m, a, b, size, mat, taper=(1, 1), parts=3):
    """A `beam` with both ends inside something else, in a few lengths, so that light gets to some of its corners."""
    for i in range(parts):
        t, u = i / parts, (i + 1) / parts
        near, far = ([1 + (k - 1) * v for k in taper] for v in (t, u))
        m.beam([p + (q - p) * t for p, q in zip(a, b)], [p + (q - p) * u for p, q in zip(a, b)], (size[0] * near[0], size[1] * near[1]), mat=mat, bevel=0, taper=(far[0] / near[0], far[1] / near[1]))


# ---- Rounds ----

@model("feed_clip", ground=False)
def clip(m):
    # Two fat rounds in a strip of bent steel.
    for x in (-0.031, 0.031):
        shell(m, (x, 0, -0.17), "z", 0.0275, 0.19)
    m.box((0.135, 0.07, 0.022), (0, 0, -0.165), mat="steel_dark", bevel=0.005)
    m.box((0.128, 0.064, 0.016), (0, 0, -0.098), mat="steel_dark", bevel=0.004)
    m.box((0.128, 0.012, 0.17), (0, 0.032, -0.08), mat="steel_dark", bevel=0.003)
    m.box((0.02, 0.010, 0.07), (0, -0.032, -0.13), mat="steel", bevel=0.003)


@model("feed_single_shot", ground=False)
def single_shot(m):
    # One big shell in a cradle, open on the outside.
    z = -0.085
    shell(m, (-0.115, -0.006, z), "x", 0.046, 0.25, tip="red", seg=16)
    m.cyl(0.0475, 0.012, (0.03, -0.006, z), axis="x", mat="copper", seg=16, bevel=0.002)
    m.box((0.15, 0.09, 0.024), (0, 0, -0.012), mat="steel_dark")
    m.box((0.15, 0.012, 0.1), (0, 0.0465, -0.055), mat="steel_dark", bevel=0.004)
    for x in (-0.058, 0.058):
        hoop = [(0.058, -0.01), (0.058, z - 0.02), (0.034, z - 0.054), (-0.02, z - 0.056), (-0.056, z - 0.034), (-0.062, z - 0.004), (-0.05, z - 0.004), (-0.044, z - 0.026), (-0.015, z - 0.044), (0.028, z - 0.042), (0.044, z - 0.016), (0.044, -0.01)]
        m.slab(hoop, 0.026, (x, 0, 0), plane="yz", mat="steel", bevel=0.003)


@model("feed_long_magazine", ground=False)
def long_magazine(m):
    # A banana of a thing, with a yellow foot.
    far, low = 0.30, -0.028      # The middle of the curve, in front of it.

    def spot(a, out):
        a = math.radians(a)
        return far - math.cos(a) * out, low - math.sin(a) * out
    turns = [-6, 3, 12, 21, 30, 37]
    line = [spot(a, 0.355) for a in turns] + [spot(a, 0.255) for a in reversed(turns)]
    m.slab(line, 0.064, plane="xz", mat="gunmetal", bevel=0.007)
    for out in (0.278, 0.305, 0.332):
        rib = [spot(a, out + 0.006) for a in turns[1:]] + [spot(a, out - 0.006) for a in reversed(turns[1:])]
        m.slab(rib, 0.076, plane="xz", mat="steel_dark", bevel=0.003)
    for a, mat, grow in ((36, "yellow", 1.0), (6, "steel_dark", 0.93)):
        x, z = spot(a + 1.5, 0.305)
        m.box((0.118 * grow, 0.084, 0.024), (x, 0, z), (0, -a, 0), mat=mat, bevel=0.005)
    m.box((0.1, 0.06, 0.03), (-0.004, 0, -0.004), mat="steel_dark", bevel=0.005)
    shell(m, (-0.04, 0, 0.016), "x", 0.017, 0.085, seg=10)


@model("feed_drum", ground=False)
def drum(m):
    # A pan of rounds, with a key to wind it.
    z = -0.118
    m.lathe([(0, -0.05), (0.09, -0.05), (0.1, -0.04), (0.1, 0.04), (0.09, 0.05), (0, 0.05)], (0, 0, z), axis="x", mat="steel", seg=26, bevel=0.003)
    m.cyl(0.1035, 0.02, (0, 0, z), axis="x", mat="steel_dark", seg=26, bevel=0.004)
    for s in (1, -1):
        way = "x" if s > 0 else "-x"
        m.ring(0.078, 0.007, (s * 0.05, 0, z), axis="x", mat="steel_dark", seg=24, sides=6)
        for (y, up, _), a in ring_of(8, 0.053, 22):
            m.beam((s * 0.052, y * 0.62, z + up * 0.62), (s * 0.052, y * 1.36, z + up * 1.36), (0.012, 0.010), mat="steel_dark", bevel=0.002)
        m.cyl(0.028, 0.018, (s * 0.055, 0, z), axis=way, mat="yellow", seg=14)
    m.box((0.014, 0.05, 0.016), (0.07, 0, z), (35, 0, 0), mat="steel_dark", bevel=0.004)
    m.box((0.1, 0.075, 0.045), (0, 0, -0.014), mat="gunmetal")
    for x in (-0.028, 0.0, 0.028):
        m.cyl(0.0125, 0.02, (x, -0.038, -0.01), axis="y", mat="brass", seg=10)


def rounds(m, line, long, r=0.0105, step=0.0235, tip="copper", x=0.0, link="steel_dark"):
    """A belt of rounds down a curve. `line` is points across and up: (y, z)."""
    lengths = [math.dist(a, b) for a, b in zip(line, line[1:])]
    count = round(sum(lengths) / step)
    last = None
    for i in range(count + 1):
        far = sum(lengths) * i / count
        for n, one in enumerate(lengths):
            if far <= one + 1e-6 or n == len(lengths) - 1:
                a, b = line[n], line[n + 1]
                y, z = a[0] + (b[0] - a[0]) * far / one, a[1] + (b[1] - a[1]) * far / one
                break
            far -= one
        m.lathe([(0, 0), (r, 0), (r, long * 0.62), (r * 0.8, long * 0.68)], (x - long / 2, y, z), axis="x", mat="brass", seg=8)
        m.lathe([(r * 0.8, long * 0.66), (r * 0.7, long * 0.8), (0, long)], (x - long / 2, y, z), axis="x", mat=tip, seg=8)
        if last:
            for at in (-0.3, 0.02):
                m.beam((x + long * at, *last), (x + long * at, y, z), (long * 0.12, r * 1.3), mat=link, bevel=0)
        last = (y, z)


def ammo_box(m, x, long, wide, high, y=0.018, top=-0.05):
    """A tin with a lid, a catch and a stripe."""
    m.box((long, wide, high), (x, y, top - high / 2), mat="olive")
    m.box((long + 0.0075, wide + 0.0075, 0.026), (x, y, top - 0.006), mat="olive", bevel=0.005)
    m.box((long + 0.006, wide + 0.006, 0.014), (x, y, top - high + 0.012), mat="steel_dark", bevel=0.003)
    m.box((0.010, wide * 0.42, high * 0.5), (x + long / 2 + 0.002, y, top - high * 0.52), mat="yellow", bevel=0.002)


CURTAIN = [(-0.028, 0.0), (-0.05, -0.012), (-0.064, -0.034), (-0.066, -0.07), (-0.058, -0.11), (-0.060, -0.15), (-0.074, -0.19)]


@model("feed_belt", ground=False)
def belt(m):
    # A tin of rounds, with the belt running up the outside of it.
    ammo_box(m, -0.005, 0.17, 0.095, 0.15)
    m.box((0.09, 0.07, 0.06), (0, 0.015, -0.028), mat="steel_dark")
    m.box((0.02, 0.05, 0.05), (0.084, 0.018, -0.07), mat="steel", bevel=0.004)
    rounds(m, CURTAIN, 0.115)


@model("feed_twin_belt", ground=False)
def twin_belt(m):
    # Two tins, and two belts.
    m.box((0.2, 0.07, 0.06), (0, 0.015, -0.028), mat="steel_dark")
    for x, tip in ((-0.066, "copper"), (0.066, "red")):
        ammo_box(m, x, 0.116, 0.095, 0.145)
        rounds(m, [(y, z * 0.96) for y, z in CURTAIN], 0.098, r=0.0115, step=0.0275, tip=tip, x=x)


@model("feed_revolver", ground=False)
def revolver(m):
    # Six fat chambers in a frame.
    z, r = -0.115, 0.092
    outline = []
    for i in range(6):
        for a, out in ((-19, r), (-7, r * 1.02), (7, r * 1.02), (19, r), (26, r * 0.86), (34, r * 0.86)):
            b = math.radians(60 * i + 30 + a)
            outline.append((math.cos(b) * out, math.sin(b) * out))
    m.slab(outline, 0.115, (0, 0, z), plane="yz", mat="steel", bevel=0.005)
    m.cyl(0.0935, 0.014, (-0.045, 0, z), axis="x", mat="steel_dark", seg=24, bevel=0.003)
    for (y, up, _), _a in ring_of(6, 0.057, 30):
        m.cyl(0.0225, 0.008, (0.057, y, z + up), axis="x", mat="black", seg=12, bevel=0)
        m.lathe([(0.0165, 0), (0.0155, 0.012), (0.009, 0.026), (0, 0.031)], (0.052, y, z + up), axis="x", mat="copper", seg=10)
        m.cyl(0.022, 0.012, (-0.06, y, z + up), axis="x", mat="brass", seg=12, bevel=0.002)
    m.cyl(0.021, 0.16, (0, 0, z), axis="x", mat="steel_dark", seg=12)
    for x in (-0.077, 0.077):
        m.beam((x, 0, z - 0.01), (x, 0, -0.005), (0.036, 0.016), mat="gunmetal")
    m.box((0.17, 0.05, 0.024), (0, 0, -0.01), mat="gunmetal")
    m.bolt(0.014, 0.012, (0.088, 0, z), "x", "steel")


@model("feed_autoloader", ground=False)
def autoloader(m):
    # A robot arm with a shell in its hand.
    m.box((0.13, 0.09, 0.026), (-0.02, 0, -0.012), mat="steel_dark")
    m.cyl(0.036, 0.03, (-0.045, 0, -0.035), mat="steel", seg=16)
    m.box((0.05, 0.056, 0.05), (-0.045, 0, -0.055), mat="yellow", bevel=0.008)
    upper = m.part("upper", (-0.045, 0, -0.065))
    upper.sways("y", 5, 3.1)
    upper.cyl(0.028, 0.078, axis="y", mat="steel_dark", seg=14)
    both(lambda s: bar(upper, (0, s * 0.026, 0), (-0.055, s * 0.026, -0.095), (0.016, 0.04), "yellow"))
    upper.rod((-0.004, 0, -0.012), (-0.05, 0, -0.085), 0.010, mat="chrome", seg=8)
    fore = upper.part("fore", (-0.055, 0, -0.095))
    fore.sways("y", 7, 2.3, 0.4)
    fore.cyl(0.027, 0.076, axis="y", mat="steel_dark", seg=14)
    fore.cyl(0.014, 0.084, axis="y", mat="steel", seg=8)
    bar(fore, (0, 0, 0), (0.098, 0, -0.024), (0.036, 0.042), "yellow", taper=(0.8, 0.75))
    fore.cyl(0.02, 0.056, (0.103, 0, -0.025), axis="y", mat="steel_dark", seg=12)
    # The hand, and what's in it.
    fore.box((0.03, 0.08, 0.034), (0.122, 0, -0.022), (0, -14, 0), mat="steel_dark", bevel=0.005)
    both(lambda s: fore.beam((0.125, s * 0.036, -0.018), (0.178, s * 0.034, -0.006), (0.012, 0.03), mat="steel", bevel=0.003))
    shell(fore, (0.170, 0, -0.058), (0.12, 0, 1), 0.029, 0.165, tip="red", seg=14)
    m.pipe([(-0.08, -0.03, -0.015), (-0.115, -0.04, -0.05), (-0.128, -0.036, -0.11), (-0.105, -0.03, -0.152)], 0.0075, mat="rubber", seg=6, smooth=3)


@model("feed_hopper", ground=False)
def hopper(m):
    # A funnel of shells beside the gun, with a chute into the side of it.
    y, low = -0.212, 0.03
    m.lathe([(0.032, 0), (0.036, 0.02), (0.045, 0.035), (0.066, 0.069), (0.079, 0.09), (0.1, 0.125), (0.106, 0.165)], (0, y, low), mat="steel", seg=20)
    m.lathe([(0.1, 0.165), (0.094, 0.125), (0.06, 0.07), (0, 0.07)], (0, y, low), mat="dark", seg=20)
    m.ring(0.104, 0.009, (0, y, low + 0.165), mat="yellow", seg=22, sides=6)
    m.ring(0.0715, 0.005, (0, y, low + 0.075), mat="steel_dark", seg=20, sides=5)
    m.pipe([(0, y, low + 0.02), (0, y, 0.0), (0, y + 0.03, -0.03), (0, y + 0.08, -0.04), (0, -0.09, -0.04), (0, 0.0, -0.04)], 0.031, mat="steel_dark", seg=12, smooth=3)
    m.cyl(0.038, 0.022, (0, y, low + 0.004), mat="yellow", seg=16)
    m.cyl(0.039, 0.02, (0, -0.066, -0.04), axis="y", mat="steel", seg=16)
    m.box((0.08, 0.08, 0.07), (0, 0.004, -0.03), mat="steel_dark")
    # What's in it.
    for x, dy, z, way in ((-0.05, -0.02, 0.115, (0.8, 0.5, 0.45)), (0.03, -0.055, 0.12, (-0.35, 0.5, 0.75)), (0.035, 0.035, 0.115, (0.3, 0.2, 0.9)), (-0.03, 0.05, 0.12, (-0.5, -0.45, 0.6)), (0.0, 0.0, 0.11, (0.5, -0.55, 0.65))):
        shell(m, (x, y + dy, low + z + 0.012), way, 0.023, 0.1, seg=10, rim=False)
    m.dome(0.088, (0, y, low + 0.122), mat="brass", squash=(1, 1, 0.22), seg=14)


# ---- Power ----

@model("feed_battery", ground=False)
def battery(m):
    # Off a car. Red is the end that bites.
    m.box((0.17, 0.105, 0.125), (0, 0, -0.145), mat="blue")
    m.box((0.178, 0.113, 0.026), (0, 0, -0.082), mat="steel_dark", bevel=0.006)
    m.box((0.176, 0.111, 0.016), (0, 0, -0.203), mat="steel_dark", bevel=0.004)
    bolt_sign(m, (0, -0.053, -0.143), 0.095, "xz")
    bolt_sign(m, (0.086, 0, -0.143), 0.085, "yz")
    m.box((0.07, 0.06, 0.08), (0, 0.01, -0.038), mat="gunmetal")
    for x, mat in ((0.058, "red"), (-0.058, "black")):
        m.cyl(0.014, 0.03, (x, -0.02, -0.062), mat="steel", seg=10)
        m.cyl(0.022, 0.024, (x, -0.02, -0.048), mat=mat, seg=12)
        m.pipe([(x, -0.02, -0.044), (x * 0.95, -0.026, -0.018), (x * 0.6, -0.022, -0.008), (x * 0.25, 0, -0.014)], 0.0115, mat=mat, seg=8, smooth=3)


@model("feed_capacitor", ground=False)
def capacitor(m):
    # A can as big as a bucket, with its charge showing in a strip of lights.
    m.box((0.1, 0.07, 0.024), (0, 0, -0.01), mat="steel_dark")
    m.cyl(0.066, 0.02, (0, 0, -0.042), mat="steel", seg=22)
    m.cyl(0.069, 0.145, (0, 0, -0.12), mat="blue", seg=22, bevel=0.008)
    m.cyl(0.064, 0.02, (0, 0, -0.2), mat="steel", seg=22)
    m.cyl(0.0705, 0.018, (0, 0, -0.072), mat="white", seg=22, bevel=0.002)
    m.cyl(0.0705, 0.010, (0, 0, -0.18), mat="white", seg=22, bevel=0.002)
    # The strip faces outwards and forwards.
    a = math.radians(-45)
    x, y = math.cos(a), math.sin(a)
    m.box((0.012, 0.034, 0.09), (x * 0.068, y * 0.068, -0.126), (0, 0, -45), mat="dark", bevel=0.003)
    for i in range(4):
        m.box((0.010, 0.022, 0.014), (x * 0.073, y * 0.073, -0.158 + i * 0.0205), (0, 0, -45), mat="glow_cyan" if i < 3 else "glass_dark", bevel=0.001)
    for s in (1, -1):
        m.cyl(0.013, 0.036, (s * 0.04, 0, -0.03), mat="copper", seg=10)
    for px, py in ((0.052, 0.035), (-0.052, 0.035)):
        m.rod((px * 0.9, py, -0.015), (px * 0.9, py, -0.045), 0.009, mat="steel_dark")
    m.pipe([(-0.04, -0.012, -0.024), (-0.074, -0.03, -0.034), (-0.084, -0.034, -0.08), (-0.066, -0.026, -0.12)], 0.0085, mat="red", seg=7, smooth=3)


@model("feed_overcharger", ground=False)
def overcharger(m):
    # A transformer with too much in it. The grille shouldn't glow.
    m.box((0.16, 0.11, 0.125), (0, 0, -0.142), mat="steel_dark")
    m.box((0.17, 0.12, 0.018), (0, 0, -0.2), mat="gunmetal", bevel=0.005)
    m.box((0.168, 0.118, 0.018), (0, 0, -0.08), mat="gunmetal", bevel=0.005)
    m.box((0.11, 0.008, 0.074), (0, -0.056, -0.14), mat="yellow", bevel=0.002)
    for i in range(3):
        x = -0.034 + i * 0.034
        m.slab([(x - 0.019, -0.036), (x - 0.003, -0.036), (x + 0.019, 0.036), (x + 0.003, 0.036)], 0.004, (0, -0.0605, -0.14), plane="xz", mat="black", bevel=0)
    m.box((0.008, 0.08, 0.078), (0.079, 0, -0.14), mat="glow_orange", bevel=0)
    for i in range(4):
        m.box((0.014, 0.09, 0.009), (0.084, 0, -0.171 + i * 0.0207), mat="gunmetal", bevel=0.002)
    # Two stacks of insulators, with a coil round each.
    for x in (-0.048, 0.048):
        m.cyl(0.016, 0.075, (x, 0, -0.04), mat="copper", seg=10)
        for z, r in ((-0.066, 0.034), (-0.047, 0.030), (-0.028, 0.026)):
            m.cyl(r, 0.010, (x, 0, z), mat="white", seg=14, bevel=0.003)
    m.box((0.14, 0.05, 0.018), (0, 0, -0.006), mat="gunmetal", bevel=0.004)
    m.pipe([(-0.04, 0, -0.05), (-0.018, -0.008, -0.036), (-0.006, 0.006, -0.054), (0.016, -0.006, -0.038), (0.04, 0, -0.052)], 0.0052, mat="glow_cyan", seg=5, smooth=1)


# ---- Tanks ----

def tank_body(m, z, r, long, mat):
    """A drum on its side with round ends."""
    n = 5
    ends = [(math.sin(math.pi / 2 * i / n) * r, -math.cos(math.pi / 2 * i / n) * r * 0.55) for i in range(n + 1)]
    ends[0] = (0, -r * 0.55)
    half = long / 2 - r * 0.55
    m.lathe([(a, b - half) for a, b in ends] + [(a, half - b) for a, b in reversed(ends)], (0, 0, z), axis="x", mat=mat, seg=22)


@model("feed_tank", ground=False)
def tank(m):
    # A green drum with a filler cap, a tap and a glass to see how much is left.
    z, r = -0.115, 0.075
    tank_body(m, z, r, 0.25, "green")
    for x in (-0.055, 0.055):
        m.cyl(r + 0.004, 0.02, (x, 0, z), axis="x", mat="steel_dark", seg=22, bevel=0.003)
        m.box((0.026, 0.07, 0.05), (x, 0, -0.024), mat="steel_dark", bevel=0.005)
    m.box((0.15, 0.06, 0.02), (0, 0, -0.008), mat="gunmetal", bevel=0.004)
    # The glass.
    for up in (-0.046, 0.046):
        m.box((0.032, 0.034, 0.02), (0, -r - 0.004, z + up), mat="brass", bevel=0.005)
    m.cyl(0.0125, 0.09, (0, -r - 0.008, z), mat="glass", seg=12, bevel=0)
    m.cyl(0.0135, 0.034, (0, -r - 0.008, z + 0.022), mat="glass_dark", seg=12, bevel=0)
    # The cap, and the tap on the end.
    m.cyl(0.02, 0.02, (0.092, -0.022, z + 0.058), mat="brass", seg=12)
    m.cyl(0.013, 0.04, (0.13, 0, z - 0.02), axis="x", mat="brass", seg=10)
    m.cyl(0.011, 0.03, (0.142, 0, z - 0.034), mat="brass", seg=10)
    m.limb((0.13, -0.02, z - 0.002), (0.13, 0.02, z - 0.002), 0.0075, mat="red", seg=8)


@model("feed_pressure_tank", ground=False)
def pressure_tank(m):
    # A red bottle with its valve on the front and a gauge that's gone past the red.
    z, r = -0.11, 0.07
    tank_body(m, z, r, 0.23, "red")
    for x in (-0.05, 0.036):
        m.cyl(r + 0.004, 0.024, (x, 0, z), axis="x", mat="black", seg=22, bevel=0.003)
        m.box((0.028, 0.066, 0.05), (x, 0, -0.024), mat="steel_dark", bevel=0.005)
    m.cyl(r + 0.002, 0.016, (-0.007, 0, z), axis="x", mat="white", seg=22, bevel=0.002)
    m.box((0.13, 0.06, 0.02), (-0.005, 0, -0.008), mat="gunmetal", bevel=0.004)
    # The valve and its wheel, and the pipe up to the gun.
    m.cyl(0.024, 0.03, (0.118, 0, z), axis="x", mat="brass", seg=12)
    m.cyl(0.014, 0.05, (0.14, 0, z), axis="x", mat="brass", seg=10)
    m.ring(0.027, 0.0075, (0.162, 0, z), axis="x", mat="steel", seg=14, sides=6)
    m.box((0.008, 0.052, 0.010), (0.162, 0, z), mat="steel", bevel=0.002)
    m.pipe([(0.138, 0, z), (0.14, 0, z + 0.035), (0.125, 0, -0.03), (0.08, 0, -0.01), (0.05, 0, -0.008)], 0.0105, mat="copper", seg=8, smooth=3)
    m.cyl(0.010, 0.03, (-0.007, -r - 0.004, z + 0.012), axis="y", mat="brass", seg=8)
    gauge(m, (-0.007, -r - 0.024, z + 0.012), 0.031)


# ---- Turning things ----

@model("feed_motor", ground=False)
def motor(m):
    # Off a washing machine, belt and all.
    z = -0.115
    m.cyl(0.066, 0.13, (-0.02, 0, z), axis="x", mat="copper", seg=20)
    m.gear(0.078, 0.095, 18, (-0.02, 0, z), axis="x", mat="orange", deep=0.011)
    for x in (-0.082, 0.042):
        m.cyl(0.073, 0.028, (x, 0, z), axis="x", mat="steel_dark", seg=22, bevel=0.007)
    for (y, up, _), _a in ring_of(6, 0.047, 0):
        m.cyl(0.0105, 0.006, (0.0575, y, z + up), axis="x", mat="black", seg=8, bevel=0)
    m.cyl(0.012, 0.06, (0.075, 0, z), axis="x", mat="chrome", seg=10)
    m.lathe([(0, 0), (0.043, 0), (0.034, 0.012), (0.043, 0.024), (0, 0.024)], (0.075, 0, z), axis="x", mat="steel", seg=18, bevel=0.001)
    m.bolt(0.014, 0.014, (0.104, 0, z), "x", "brass")
    # The belt, up to a little pulley in the gun.
    both(lambda s: m.beam((0.087, s * 0.036, z), (0.087, s * 0.02, -0.012), (0.009, 0.014), mat="rubber", bevel=0.002))
    m.pipe([(0.087, math.cos(math.radians(a)) * 0.037, z + math.sin(math.radians(a)) * 0.037) for a in range(180, 361, 30)], 0.0068, mat="rubber", seg=6, smooth=1)
    m.cyl(0.025, 0.024, (0.087, 0, -0.012), axis="x", mat="steel_dark", seg=14)
    m.box((0.2, 0.05, 0.024), (0.0, 0, -0.01), mat="gunmetal")
    m.box((0.1, 0.06, 0.036), (-0.02, 0, -0.034), mat="steel_dark")
    # Its wires.
    m.box((0.055, 0.03, 0.045), (-0.02, -0.08, z + 0.012), mat="steel_dark", bevel=0.006)
    m.pipe([(-0.02, -0.084, z + 0.03), (-0.024, -0.08, -0.055), (-0.03, -0.05, -0.022), (-0.03, -0.02, -0.012)], 0.0085, mat="red", seg=7, smooth=3)


@model("feed_flywheel", ground=False)
def flywheel(m):
    # Mostly rim.
    z, r = -0.12, 0.106
    m.box((0.1, 0.12, 0.024), (0, 0, -0.008), mat="gunmetal")
    both(lambda s: m.beam((0, s * 0.052, -0.008), (0, s * 0.052, z), (0.012, 0.024), mat="gunmetal", bevel=0.003))
    both(lambda s: m.cyl(0.022, 0.016, (0, s * 0.056, z), axis="y", mat="steel_dark", seg=12))
    wheel = m.part("wheel", (0, 0, z))
    wheel.spins("y", 0.9)
    wheel.lathe([(r - 0.024, -0.03), (r - 0.004, -0.03), (r, -0.024), (r, 0.024), (r - 0.004, 0.03), (r - 0.024, 0.03), (r - 0.024, -0.03)], axis="y", mat="steel_dark", seg=28)
    both(lambda s: wheel.ring(r - 0.0125, 0.0065, (0, s * 0.029, 0), axis="y", mat="steel", seg=28, sides=5))
    wheel.cyl(0.026, 0.07, axis="y", mat="steel_dark", seg=14)
    wheel.cyl(0.012, 0.128, axis="y", mat="chrome", seg=8)
    for i in range(5):
        a = math.radians(72 * i + 18)
        wheel.beam((math.cos(a) * 0.015, 0, math.sin(a) * 0.015), (math.cos(a) * 0.082, 0, math.sin(a) * 0.082), (0.044, 0.024), mat="red", bevel=0.005, taper=(1, 0.75))
