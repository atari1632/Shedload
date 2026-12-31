"""The mech's weapons, all but the autocannon, and the pintle one stands on when it's on a roof.

Every gun is made round its own middle: X along the barrel, and the shoulder box's underside at z 0.065. So nothing
taller than that may be further back than x 0.14, or it goes through the shoulder. Hoses that join the two belong to
the shoulder, so that they go away with it on a roof.
"""
import math

from kit import both, model, ring_of
from mathutils import Euler, Matrix, Vector

GUN = (0, -0.155, -0.15)
# What a collar has to be for the barrels, lenses and heads of each size.
LIGHT, MEDIUM, HEAVY = 0.046, 0.058, 0.085


# ---- Helpers ----

def studs(p, points, r=0.011, axis="z", mat="steel"):
    """Bolt heads, for a third of what rivets cost."""
    for at in points:
        p.cyl(r, r * 1.1, at, axis=axis, mat=mat, r2=r * 0.62, seg=6, bevel=0)


def stud_ring(p, x, radius, count, r=0.009, y=0, z=0, mat="steel", start=0.0):
    """Bolt heads round a disc that faces forwards."""
    studs(p, [(x, y + a, z + b) for (a, b, _), _t in ring_of(count, radius, start)], r, "x", mat)


def tilted(p, at, turn, make):
    """Makes shapes in a space of their own, for whatever sits at an angle, without making another part of them."""
    move = Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in turn], "XYZ").to_matrix().to_4x4()
    p._placed(make, move)


def collar(p, x, r, mat="steel_dark", lip="steel", long=0.055, y=0, z=0):
    """What a barrel, a lens or a head plugs into. It ends at `x`, and the socket goes a little inside it."""
    p.lathe([(0, -long), (r * 0.98, -long), (r * 0.98, -0.018)], (x, y, z), axis="x", mat=mat)
    p.lathe([(r * 0.94, -0.023), (r * 1.1, -0.023), (r * 1.1, 0), (r * 0.86, 0), (r * 0.86, -0.014)], (x, y, z), axis="x", mat=lip, bevel=0.004)
    p.lathe([(r * 0.87, -0.01), (r * 0.87, -0.03), (0, -0.03)], (x, y, z), axis="x", mat="dark")


def canister(p, at, r, h, liquid, fill=0.62, cap="steel", bars="steel", bubbles=None):
    """A glass jar of something, standing up in a cage."""
    x, y, z = at
    top = 0.02 + (h - 0.02) * fill
    p.lathe([(0, -0.012), (r * 1.22, -0.012), (r * 1.22, 0.014), (r * 1.08, 0.024), (0, 0.024)], at, mat="steel_dark", seg=16, bevel=0.002)
    p.lathe([(r * 0.87, 0.02), (r * 0.87, top - 0.004), (r * 0.8, top), (0, top)], at, mat=liquid, seg=16)
    p.lathe([(r, 0.02), (r, h + 0.004)], at, mat="glass_clear", seg=16)
    p.lathe([(0, h), (r * 1.13, h), (r * 1.13, h + 0.022), (r * 0.8, h + 0.034), (0, h + 0.034)], at, mat=cap, seg=16, bevel=0.003)
    p.cyl(r * 0.42, 0.03, (x, y, z + h + 0.038), mat=cap, seg=10, bevel=0.003)
    for (a, b, _), _t in ring_of(4, r * 1.05):
        p.rod((x + a, y + b, z + 0.01), (x + a, y + b, z + h + 0.01), 0.006, mat=bars, seg=6)
    if bubbles:
        for a, b, s in ((0.35, -0.4, 0.3), (-0.3, -0.5, 0.2), (0.5, 0.25, 0.22), (-0.2, 0.3, 0.32)):
            p.dome(r * s, (x + a * r, y + b * r, z + top - 0.002), mat=bubbles, seg=6)


def grille(p, size, count, at, turn=(0, 0, 0), frame="paint_dark", slats="paint_dark"):
    """Slats over a dark hole, on a panel that faces +X. Turn it like `vents`, which it's a cheaper cousin of."""
    wide, high = size

    def make(q):
        q.box((0.02, wide + 0.026, high + 0.026), (0, 0, 0), mat=frame)
        q.box((0.02, wide, high), (0.003, 0, 0), mat="black", bevel=0)
        for i in range(count):
            q.box((0.014, wide + 0.004, high / count * 0.42), (0.012, 0, high * ((i + 0.5) / count - 0.5)), (0, 32, 0), slats, 0)
    tilted(p, at, turn, make)


def gauge(p, at, r, axis="-y", needle="red", face="cream", ring="brass"):
    """A dial with a needle."""
    way = Vector({"x": (1, 0, 0), "-x": (-1, 0, 0), "y": (0, 1, 0), "-y": (0, -1, 0), "z": (0, 0, 1)}[axis])
    side = Vector((0.7, 0, 0.7)) if axis[-1] == "y" else Vector((0, -0.7, 0.7)) if axis[-1] == "x" else Vector((0.7, -0.7, 0))
    at = Vector(at)
    p.lathe([(0, -0.012), (r, -0.012), (r, 0.01), (r * 0.8, 0.01), (r * 0.8, 0.004)], at, axis=axis, mat=ring, seg=14, bevel=0.002)
    p.cyl(r * 0.84, 0.006, at + way * 0.003, axis=axis, mat=face, seg=14, bevel=0)
    p.beam(at + way * 0.008 - side * r * 0.3, at + way * 0.008 + side * r * 0.68, (0.005, 0.004), mat=needle, bevel=0)


def star(p, r, thick, at, plane="xz", mat="gold", turn=(0, 0, 0)):
    line = []
    for i in range(10):
        a, out = math.radians(90 + 36 * i), r if i % 2 == 0 else r * 0.45
        line.append((math.cos(a) * out, math.sin(a) * out))
    p.slab(line, thick, at, turn, plane, mat, bevel=0.002)


def handwheel(p, at, r, axis="-y", mat="red", spokes=3):
    """A little wheel for a valve or a winch."""
    at = Vector(at)
    p.ring(r, r * 0.17, at, axis=axis, mat=mat, seg=14, sides=5)
    p.cyl(r * 0.28, r * 0.5, at, axis=axis, mat="steel", seg=8, bevel=0)
    for i in range(spokes):
        a = math.pi * i / spokes + 0.3
        one = Vector((math.cos(a), 0, math.sin(a))) if axis[-1] == "y" else Vector((0, math.cos(a), math.sin(a))) if axis[-1] == "x" else Vector((math.cos(a), math.sin(a), 0))
        p.beam(at - one * r, at + one * r, (r * 0.2, r * 0.2), mat=mat, bevel=0)


def windings(p, x0, x1, r, turns, at=(0, 0, 0), mat="copper", deep=0.16, seg=16):
    """Thick wire wound round and round, as one ridged shape."""
    step = (x1 - x0) / turns
    line = [(0, x0)]
    for i in range(turns):
        a = x0 + step * i
        line += [(r * (1 - deep), a), (r, a + step * 0.32), (r, a + step * 0.68)]
    p.lathe(line + [(r * (1 - deep), x1), (0, x1)], at, axis="x", mat=mat, seg=seg)


def shoulder(m, side="plate", top="plate", front="studs", hose=None, planks=False):
    """The amber box every weapon hangs from. They're all the same size, and none has quite the same bits on."""
    b = m.part("shoulder")
    b.cyl(0.07, 0.06, (0, -0.02, 0), axis="y", mat="steel_dark")
    if planks:
        b.box((0.25, 0.21, 0.24), (0, -0.155, 0.04), mat="paint_dark", bevel=0)
        for z in (-0.0455, 0.04, 0.1255):
            b.box((0.27, 0.23, 0.079), (0, -0.155, z), mat="paint")
    else:
        b.box((0.27, 0.23, 0.25), (0, -0.155, 0.04), mat="paint")
    # What the gun hangs by.
    b.box((0.17, 0.09, 0.05), (0, -0.155, -0.1), mat="steel_dark")
    corners = [(x, -0.271, z) for x in (-0.11, 0.11) for z in (-0.05, 0.13)]
    if side == "plate":
        b.box((0.18, 0.02, 0.15), (0, -0.272, 0.04), mat="paint_dark")
        studs(b, corners, 0.012, "-y")
    elif side == "ribs":
        for x in (-0.093, -0.031, 0.031, 0.093):
            b.box((0.028, 0.026, 0.21), (x, -0.27, 0.04), mat="paint_dark")
    elif side == "hatch":
        b.cyl(0.078, 0.022, (0, -0.272, 0.04), axis="y", mat="paint_dark", seg=20)
        b.box((0.09, 0.02, 0.02), (0, -0.286, 0.04), (0, 25, 0), mat="steel")
        studs(b, corners, 0.012, "-y")
    elif side == "vents":
        grille(b, (0.16, 0.13), 5, (0, -0.271, 0.045), (0, 0, -90))
    elif side == "cross":
        for s in (-1, 1):
            b.beam((-0.1, -0.27, 0.04 - s * 0.085), (0.1, -0.27, 0.04 + s * 0.085), (0.026, 0.024), mat="paint_dark")
        b.cyl(0.026, 0.02, (0, -0.28, 0.04), axis="-y", mat="steel", seg=8)
    elif side == "bands":
        for x in (-0.075, 0.075):
            b.box((0.036, 0.242, 0.262), (x, -0.155, 0.04), mat="paint_dark")
            studs(b, [(x, -0.276, z) for z in (-0.05, 0.13)], 0.011, "-y")
    elif side == "dial":
        b.box((0.13, 0.02, 0.15), (0.03, -0.271, 0.05), mat="white")
        gauge(b, (0.03, -0.29, 0.082), 0.034)
        b.box((0.09, 0.02, 0.026), (0.03, -0.274, 0.01), mat="red", bevel=0.003)
        studs(b, corners, 0.012, "-y")
    elif side == "stripes":
        b.box((0.23, 0.018, 0.056), (0, -0.271, -0.035), mat="yellow")
        for i in range(4):
            b.box((0.024, 0.02, 0.054), (-0.084 + i * 0.056, -0.272, -0.035), (0, 28, 0), mat="black", bevel=0)
        b.box((0.13, 0.018, 0.09), (-0.03, -0.271, 0.075), mat="paint_dark")
        studs(b, [(0.085, -0.271, 0.12), (0.085, -0.271, 0.04)], 0.012, "-y")
    if top == "plate":
        b.box((0.2, 0.17, 0.03), (0, -0.155, 0.175), mat="paint_dark")
    elif top == "ridges":
        for y in (-0.215, -0.155, -0.095):
            b.box((0.22, 0.032, 0.035), (0, y, 0.17), mat="paint_dark")
    elif top == "cap":
        b.lathe([(0, 0), (0.088, 0), (0.08, 0.018), (0.034, 0.018), (0.03, 0.03), (0, 0.03)], (0, -0.155, 0.16), mat="paint_dark", seg=20, bevel=0.003)
        studs(b, [(x, y, 0.167) for x in (-0.108, 0.108) for y in (-0.243, -0.067)], 0.012)
    elif top == "handle":
        b.box((0.23, 0.1, 0.02), (0, -0.155, 0.17), mat="paint_dark")
        b.pipe([(-0.07, -0.155, 0.17), (-0.06, -0.155, 0.195), (0.06, -0.155, 0.195), (0.07, -0.155, 0.17)], 0.01, "steel", 6, 2)
    elif top == "vents":
        grille(b, (0.14, 0.17), 6, (0, -0.155, 0.17), (0, -90, 0))
    if front == "studs":
        studs(b, [(0.136, y, z) for y in (-0.245, -0.065) for z in (-0.05, 0.13)], 0.012, "x")
    elif front == "plate":
        b.box((0.018, 0.16, 0.15), (0.137, -0.155, 0.05), mat="paint_dark")
    elif front == "vents":
        grille(b, (0.13, 0.07), 3, (0.135, -0.155, 0.1))
    elif front == "lamp":
        b.cyl(0.03, 0.026, (0.143, -0.215, 0.115), axis="x", mat="steel_dark", seg=12)
        b.cyl(0.021, 0.012, (0.155, -0.215, 0.115), axis="x", mat="glow_amber", seg=12, bevel=0)
        studs(b, [(0.136, y, z) for y, z in ((-0.245, -0.05), (-0.065, -0.05), (-0.065, 0.13))], 0.012, "x")
    if hose:
        b.cyl(0.022, 0.03, (-0.14, -0.215, 0.09), axis="x", mat="steel", seg=8)
        b.pipe([(-0.14, -0.215, 0.09), (-0.195, -0.22, 0.07), (-0.215, -0.215, -0.04), (-0.19, -0.195, -0.13), (-0.12, -0.185, -0.145)], 0.014, hose, 7, 3)
    else:
        b.box((0.016, 0.15, 0.1), (-0.137, -0.155, 0.07), mat="paint_dark")


# ---- Sprayers ----

@model("arm_acid_sprayer", ground=False)
def acid_sprayer(m):
    # A garden sprayer: a green pump with a jar of acid on top and a handle to pump it with sticking out behind.
    shoulder(m, side="ribs", top="cap")
    g = m.part("gun", GUN)
    g.box((0.27, 0.095, 0.1), (-0.015, 0, 0), mat="olive")
    g.box((0.29, 0.106, 0.03), (-0.01, 0, -0.012), mat="gunmetal")
    g.box((0.19, 0.125, 0.105), (0.205, 0, -0.002), mat="olive", taper=(0.94, 0.86))
    g.box((0.03, 0.134, 0.112), (0.13, 0, -0.002), mat="gunmetal")
    canister(g, (0.205, 0, 0.055), 0.056, 0.16, "acid", 0.6, bubbles="acid", cap="steel_dark")
    collar(g, 0.345, LIGHT, mat="gunmetal")
    g.pipe([(0.15, -0.062, 0.02), (0.18, -0.085, -0.005), (0.26, -0.085, -0.02), (0.315, -0.04, -0.01)], 0.011, "copper", 7)
    g.cyl(0.018, 0.02, (0.15, -0.064, 0.02), axis="y", mat="brass", seg=8, bevel=0.002)
    gauge(g, (0.02, -0.055, 0.02), 0.03)
    # The pump.
    g.cyl(0.032, 0.03, (-0.16, 0, 0), axis="x", mat="steel_dark", seg=12)
    g.rod((-0.16, 0, 0), (-0.235, 0, 0), 0.01, mat="chrome", seg=8)
    g.limb((-0.24, -0.045, 0), (-0.24, 0.045, 0), 0.015, mat="wood", seg=8)
    # It drips.
    g.limb((0.34, 0, -0.05), (0.34, 0, -0.068), 0.008, mat="acid", r2=0.012, seg=8)
    m.joint("socket", (0.33, 0, 0), on=g)
    m.joint("feed", (-0.03, -0.03, -0.05), on=g)
    m.joint("bolt", (0.05, 0, -0.05), on=g)


@model("arm_flamethrower", ground=False)
def flamethrower(m):
    # Scorched iron and copper pipes, a jar of something that's already hot, and a pilot light under the nozzle.
    shoulder(m, side="stripes", top="vents", front="plate")
    g = m.part("gun", GUN)
    g.box((0.29, 0.125, 0.125), (-0.01, 0, 0), mat="iron")
    g.box((0.17, 0.138, 0.05), (-0.035, 0, 0.0), mat="dark")
    g.box((0.2, 0.15, 0.13), (0.215, 0, -0.004), mat="iron", taper=(0.92, 0.84))
    canister(g, (0.21, 0, 0.066), 0.064, 0.165, "glow_orange", 0.6, bubbles="glow_amber", cap="steel_dark", bars="copper")
    # A heat shield with holes in it, blackened at the end.
    g.lathe([(0, 0.3), (0.055, 0.3), (0.068, 0.31), (0.068, 0.345), (0.055, 0.35), (0, 0.35)], axis="x", mat="copper", seg=18)
    collar(g, 0.4, MEDIUM, mat="dark", lip="steel_dark")
    for (y, z, _), _a in ring_of(8, 0.066, 22.5):
        g.box((0.022, 0.012, 0.012), (0.328, y, z), mat="black", bevel=0)
    # Fuel goes round the side, through a valve.
    g.pipe([(0.13, -0.07, 0.02), (0.15, -0.098, 0.01), (0.26, -0.1, 0.0), (0.33, -0.06, -0.015)], 0.013, "copper", 7)
    g.pipe([(0.13, 0.07, 0.0), (0.15, 0.098, 0.0), (0.26, 0.1, -0.01), (0.33, 0.06, -0.015)], 0.013, "copper", 7)
    handwheel(g, (0.2, -0.122, 0.006), 0.034)
    g.rod((0.2, -0.09, 0.005), (0.2, -0.125, 0.006), 0.009, mat="steel")
    gauge(g, (-0.06, -0.07, 0.0), 0.033)
    # The pilot light.
    g.pipe([(0.22, 0, -0.06), (0.26, 0, -0.092), (0.34, 0, -0.094), (0.39, 0, -0.088)], 0.009, "copper", 6)
    g.cyl(0.015, 0.03, (0.385, 0, -0.088), axis="x", mat="brass", seg=8, bevel=0.002)
    flame = g.part("pilot", (0.4, 0, -0.088))
    flame.lathe([(0, -0.005), (0.012, 0), (0.014, 0.012), (0.007, 0.03), (0, 0.048)], axis="x", mat="glow_orange", seg=8)
    flame.lathe([(0, -0.004), (0.007, 0.003), (0.0, 0.026)], (0, -0.002, 0.007), axis="x", mat="glow_amber", seg=6)
    flame.sways("y", 9, 0.45)
    grille(g, (0.08, 0.075), 4, (-0.156, 0, 0), (0, 0, 180), "steel_dark", "steel")
    m.joint("socket", (0.385, 0, 0), on=g)
    m.joint("feed", (-0.03, -0.03, -0.062), on=g)
    m.joint("bolt", (0.06, 0, -0.063), on=g)


@model("arm_foam_gun", ground=False)
def foam_gun(m):
    # Blue, and brim full: froth has got out round the lid and the nozzle, and there are two gas bottles to push it.
    shoulder(m, side="hatch", top="ridges", front="plate")
    g = m.part("gun", GUN)
    g.box((0.27, 0.095, 0.1), (-0.015, 0, 0), mat="slate")
    g.box((0.2, 0.125, 0.105), (0.2, 0, -0.002), mat="slate", taper=(0.94, 0.86))
    for x in (0.112, 0.288):
        g.box((0.022, 0.134, 0.112), (x, 0, -0.002), mat="white")
    canister(g, (0.2, 0, 0.055), 0.056, 0.16, "glow_blue", 0.52, cap="white", bubbles="glow_white")
    for a, b, s in ((-0.4, 0.0, 0.42), (0.1, -0.35, 0.45), (0.4, 0.3, 0.42), (0.05, 0.45, 0.38)):
        g.dome(0.056 * s, (0.2 + a * 0.056, b * 0.056, 0.134), mat="glow_white", seg=7)
    for x, y, z, r in ((0.236, -0.045, 0.232, 0.016), (0.25, -0.03, 0.222, 0.012), (0.222, -0.057, 0.222, 0.011)):
        g.ball(r, (x, y, z), mat="white", seg=8)
    collar(g, 0.345, LIGHT, mat="white", lip="blue")
    for y, z, r in ((-0.03, -0.045, 0.018), (-0.008, -0.052, 0.021), (0.018, -0.047, 0.015), (-0.006, -0.068, 0.012)):
        g.ball(r, (0.338, y, z), mat="white", seg=8)
    # Gas bottles, one each side.
    for s in (-1, 1):
        g.limb((-0.12, s * 0.052, -0.012), (0.03, s * 0.052, -0.012), 0.027, mat="red", seg=10)
        g.cyl(0.012, 0.026, (0.065, s * 0.052, -0.012), axis="x", mat="brass", seg=8, bevel=0)
        g.box((0.018, 0.024, 0.066), (-0.045, s * 0.068, -0.012), mat="steel_dark")
        g.pipe([(0.07, s * 0.052, -0.012), (0.1, s * 0.074, -0.01), (0.15, s * 0.072, -0.004)], 0.008, "rubber", 6, 3)
    # The lever that lets it out.
    g.beam((-0.14, 0, 0.03), (-0.215, 0, 0.05), (0.03, 0.014), mat="steel")
    g.beam((-0.14, 0, -0.005), (-0.21, 0, -0.03), (0.03, 0.014), mat="steel_dark")
    m.joint("socket", (0.33, 0, 0), on=g)
    m.joint("feed", (-0.03, -0.03, -0.05), on=g)
    m.joint("bolt", (0.05, 0, -0.05), on=g)


# ---- Pots and mortars ----

def cauldron(m, g, x, r, tube, angle, long, liquid, bubbles, size, mat="brass", low=0.0):
    """A pot of something nasty with a tube coming out of its side. Gives back where the tube ends."""
    z = -r * 0.95 + low
    rim = r * 1.72
    g.lathe([(0, 0), (r * 0.45, 0.004), (r * 0.76, r * 0.18), (r * 0.95, r * 0.5), (r, r * 0.85), (r * 0.94, r * 1.22), (r * 0.8, r * 1.56)], (x, 0, z), mat=mat, seg=20)
    g.lathe([(r * 0.78, r * 1.54), (r * 0.92, r * 1.58), (r * 0.92, rim), (r * 0.75, rim), (r * 0.74, r * 1.55)], (x, 0, z), mat=mat, seg=20, bevel=0.004)
    g.cyl(r * 0.76, 0.02, (x, 0, z + r * 1.6), mat=liquid, seg=16, bevel=0)
    for a, b, s in ((-0.36, -0.3, 0.2), (0.05, -0.45, 0.15), (-0.45, 0.2, 0.13), (-0.05, 0.05, 0.23), (0.1, 0.45, 0.17), (-0.2, 0.5, 0.1)):
        g.dome(r * s, (x + a * r, b * r, z + r * 1.6 + 0.008), mat=bubbles, seg=7)
    # Hoops round its belly.
    for h, out in ((0.5, 0.955), (1.05, 0.995)):
        g.lathe([(r * (out - 0.04), r * h - 0.011), (r * (out + 0.035), r * h - 0.011), (r * (out + 0.035), r * h + 0.011), (r * (out - 0.04), r * h + 0.011)], (x, 0, z), mat="iron", seg=20, bevel=0.003 if h > 1 else 0)
    # The tube, whose own X runs up along it.
    a = math.radians(angle)
    foot = Vector((x + r * 0.62, 0, z + r * 0.95))
    end = foot + Vector((math.cos(a), 0, math.sin(a))) * long

    def pipe(p):
        p.lathe([(0, 0), (tube * 1.08, 0), (tube, long * 0.4), (tube * 0.94, long - 0.04), (0, long - 0.04)], axis="x", mat=mat, seg=16)
        p.lathe([(tube * 0.9, long * 0.5), (tube * 1.16, long * 0.5), (tube * 1.16, long * 0.5 + 0.022), (tube * 0.9, long * 0.5 + 0.022)], axis="x", mat="iron", seg=16)
        collar(p, long, size, mat="iron", lip=mat, long=0.05)
    tilted(g, foot, (0, -angle, 0), pipe)
    m.joint("socket", foot + (end - foot) * ((long - 0.015) / long), (0, -angle, 0), on=g)


@model("arm_acid_lobber", ground=False)
def acid_lobber(m):
    # A brass pot of it, boiling over, and two jars filled ready to throw.
    shoulder(m, side="bands", top="plate")
    g = m.part("gun", GUN)
    g.box((0.28, 0.1, 0.09), (-0.01, 0, 0.005), mat="steel_dark")
    g.box((0.24, 0.09, 0.05), (0.06, 0, -0.06), mat="gunmetal")
    cauldron(m, g, 0.232, 0.117, 0.05, 45, 0.2, "acid", "acid", MEDIUM, low=0.012)
    both(lambda s: g.box((0.2, 0.02, 0.04), (0.11, s * 0.105, -0.012), mat="iron"))
    both(lambda s: g.box((0.03, 0.08, 0.04), (0.03, s * 0.075, -0.012), mat="iron"))
    # It has run down the outside.
    for x, y, low in ((0.17, -0.085, -0.01), (0.2, -0.105, 0.03), (0.245, -0.108, -0.035)):
        g.limb((x + (0.232 - x) * 0.1, y * 0.95, 0.083), (x, y * 1.06, low), 0.009, mat="acid", r2=0.013, seg=7)
    # The jars.
    for x in (-0.1, -0.038):
        g.lathe([(0, -0.045), (0.024, -0.045), (0.026, -0.03), (0.026, 0.012), (0.018, 0.024), (0, 0.024)], (x, -0.078, 0), mat="acid", seg=10)
        g.lathe([(0, 0.02), (0.019, 0.02), (0.019, 0.04), (0, 0.04)], (x, -0.078, 0), mat="cream", seg=10, bevel=0.002)
    g.box((0.135, 0.062, 0.014), (-0.069, -0.076, -0.05), mat="iron")
    g.box((0.135, 0.006, 0.02), (-0.069, -0.106, -0.012), mat="iron", bevel=0)
    for x in (-0.135, -0.069, -0.003):
        g.box((0.007, 0.06, 0.02), (x, -0.078, -0.012), mat="iron", bevel=0)
    m.joint("feed", (-0.07, -0.03, -0.048), on=g)
    m.joint("bolt", (0.06, 0, -0.085), on=g)


@model("arm_napalm_lobber", ground=False)
def napalm_lobber(m):
    # A bigger pot, over a burner, with soot up its sides.
    shoulder(m, side="stripes", top="ridges", front="plate", hose="copper")
    g = m.part("gun", GUN)
    g.box((0.29, 0.14, 0.12), (-0.01, 0, 0.0), mat="steel_dark")
    g.box((0.2, 0.152, 0.05), (-0.04, 0, 0.0), mat="iron")
    g.box((0.2, 0.11, 0.05), (0.05, 0, -0.08), mat="gunmetal")
    cauldron(m, g, 0.27, 0.142, 0.07, 45, 0.24, "glow_red", "glow_orange", HEAVY, low=0.018)
    g.lathe([(0, -0.004), (0.068, 0), (0.111, 0.024), (0.1375, 0.066)], (0.27, 0, -0.118), mat="black", seg=20)
    both(lambda s: g.box((0.22, 0.022, 0.045), (0.12, s * 0.128, -0.02), mat="iron"))
    both(lambda s: g.box((0.03, 0.08, 0.045), (0.035, s * 0.1, -0.02), mat="iron"))
    # The burner.
    g.ring(0.062, 0.011, (0.27, 0, -0.142), mat="copper", seg=16, sides=6)
    g.pipe([(0.21, 0, -0.142), (0.17, 0, -0.142), (0.13, 0, -0.11)], 0.011, "copper", 6, 3)
    for (x, y, _), a in ring_of(6, 0.062, 10):
        g.lathe([(0, 0), (0.011, 0.006), (0.012, 0.014), (0, 0.036)], (0.27 + x, y, -0.136), mat="glow_orange", seg=6)
    both(lambda s: g.beam((0.27, s * 0.13, -0.03), (0.27, s * 0.06, -0.15), (0.022, 0.012), mat="iron"))
    # A fuel tank with a flame on it.
    g.limb((-0.12, -0.085, -0.02), (0.01, -0.085, -0.02), 0.032, mat="red", seg=12)
    for x in (-0.095, -0.015):
        g.box((0.016, 0.05, 0.074), (x, -0.095, -0.02), mat="steel_dark")
    g.pipe([(0.03, -0.085, -0.02), (0.07, -0.1, -0.05), (0.1, -0.06, -0.09)], 0.009, "copper", 6, 3)
    m.joint("feed", (-0.06, -0.02, -0.06), on=g)
    m.joint("bolt", (0.06, 0, -0.105), on=g)


def stand(g, x, z, r):
    """The dished plate and two brass-footed legs that a mortar stands on. The tube's foot is at x, z, and is `r` thick."""
    g.box((0.27, 0.11, 0.09), (-0.015, 0, 0.015), mat="olive")
    g.box((0.29, 0.122, 0.028), (-0.012, 0, 0.012), mat="steel_dark")
    g.slab([(-0.12, z - 0.012), (-0.14, z + 0.03), (-0.105, z + 0.03), (-0.08, z + 0.012), (0.27, z + 0.012), (0.3, z + 0.025), (0.315, z + 0.01), (0.285, z - 0.014)], r * 2 + 0.04, plane="xz", mat="olive")
    g.box((0.165, 0.08, 0.08), (-0.028, 0, z / 2 - 0.01), mat="steel_dark")
    g.box((0.16, 0.13, 0.035), (0.06, 0, z - 0.02), mat="steel_dark")
    both(lambda s: g.hull([(x - 0.07, s * (r + 0.004), z), (x + 0.07, s * (r + 0.004), z), (x - 0.03, s * (r + 0.004), z + 0.075), (x + 0.03, s * (r + 0.004), z + 0.075), (x - 0.07, s * (r + 0.022), z), (x + 0.07, s * (r + 0.022), z), (x - 0.03, s * (r + 0.022), z + 0.075), (x + 0.03, s * (r + 0.022), z + 0.075)], mat="olive"))


@model("arm_mortar", ground=False)
def mortar(m):
    # A green drainpipe on a dished plate, with its legs in brass shoes and two shells to hand.
    shoulder(m, side="plate", top="plate", hose=None, planks=True)
    g = m.part("gun", GUN)
    low, x, angle, long = -0.085, 0.15, 55, 0.33
    stand(g, x, low, 0.062)
    foot = Vector((x, 0, low + 0.045))
    a = math.radians(angle)
    up = Vector((math.cos(a), 0, math.sin(a)))

    def tube(p):
        p.ball(0.066, (0, 0, 0), mat="steel_dark", seg=16)
        p.lathe([(0, 0.0), (0.063, 0.0), (0.066, 0.05), (0.06, 0.06), (0.06, long - 0.05), (0, long - 0.05)], axis="x", mat="olive", seg=18)
        for d in (0.075, 0.185):
            p.lathe([(0.055, d), (0.071, d), (0.071, d + 0.022), (0.055, d + 0.022)], axis="x", mat="steel", seg=18, bevel=0.003)
        p.box((0.03, 0.03, 0.03), (0.196, 0, -0.07), mat="steel_dark")
        collar(p, long, MEDIUM * 1.08, mat="steel_dark")
    tilted(g, foot, (0, -angle, 0), tube)
    mid = foot + up * 0.196 + Vector((math.sin(a), 0, -math.cos(a))) * 0.07

    def leg(s):
        g.rod(mid + Vector((0, s * 0.012, 0)), (0.335, s * 0.075, low - 0.01), 0.011, mat="steel", seg=8)
        g.lathe([(0, -0.024), (0.034, -0.024), (0.034, -0.008), (0.02, 0.014), (0, 0.016)], (0.335, s * 0.075, low - 0.008), mat="brass", seg=12, bevel=0.003)
    both(leg)
    g.cyl(0.018, 0.05, mid, axis="y", mat="steel_dark", seg=10)
    half = (mid + Vector((0.335, 0, low - 0.01))) / 2
    g.rod(half + Vector((0, -0.05, 0)), half + Vector((0, 0.05, 0)), 0.007, mat="steel", seg=6)
    # The crank that raises it.
    handwheel(g, (0.15, -0.106, low + 0.045), 0.032, mat="brass")
    g.rod((0.15, -0.07, low + 0.045), (0.15, -0.11, low + 0.045), 0.01, mat="steel")
    # Shells.
    for z in (0.028, -0.026):
        g.lathe([(0, -0.055), (0.022, -0.055), (0.024, -0.02), (0.024, 0.02), (0.012, 0.055), (0, 0.062)], (-0.04, -0.074, z), axis="x", mat="olive", seg=10)
        g.lathe([(0.0235, 0.004), (0.0252, 0.006), (0.0252, 0.014), (0.0235, 0.016)], (-0.04, -0.074, z), axis="x", mat="yellow", seg=10)
        for t in (0, 90):
            g.box((0.03, 0.05, 0.005), (-0.103, -0.074, z), (t, 0, 0), mat="steel", bevel=0)
    for px in (-0.07, 0.0):
        g.box((0.012, 0.05, 0.115), (px, -0.075, 0.001), mat="steel_dark", bevel=0.002)
    m.joint("socket", foot + up * (long - 0.015), (0, -angle, 0), on=g)
    m.joint("feed", (-0.06, -0.02, low - 0.01), on=g)
    m.joint("bolt", (0.06, 0, low - 0.037), on=g)


@model("arm_lion_cannon", ground=False)
def lion_cannon(m):
    # A circus cannon: red with gold stars, light bulbs round its mouth, and a fuse that's already lit.
    shoulder(m, side="hatch", top="handle")
    g = m.part("gun", GUN)
    low, x, angle, long = -0.095, 0.17, 52, 0.38
    stand(g, x, low, 0.086)
    foot = Vector((x, 0, low + 0.065))
    a = math.radians(angle)
    up = Vector((math.cos(a), 0, math.sin(a)))
    down = Vector((math.sin(a), 0, -math.cos(a)))

    def tube(p):
        p.lathe([(0, -0.098), (0.016, -0.096), (0.02, -0.084), (0.012, -0.074), (0.05, -0.062), (0.074, -0.035), (0.082, 0.0), (0.084, 0.07), (0.079, 0.08), (0.079, 0.2), (0.084, long - 0.07), (0.096, long - 0.035)], axis="x", mat="red", seg=20)
        p.lathe([(0, -0.1), (0.018, -0.094), (0.022, -0.084), (0.014, -0.072), (0, -0.072)], axis="x", mat="gold", seg=12)
        for d, r in ((-0.012, 0.081), (0.085, 0.083), (0.215, 0.083)):
            p.lathe([(r - 0.012, d), (r + 0.007, d), (r + 0.007, d + 0.024), (r - 0.012, d + 0.024)], axis="x", mat="gold", seg=20)
        # The mouth.
        p.lathe([(0.08, long - 0.06), (0.1, long - 0.045), (0.122, long - 0.012), (0.124, long), (0.112, long + 0.006), (0.096, long), (0.084, long - 0.03)], axis="x", mat="gold", seg=20)
        p.lathe([(0.09, long - 0.012), (0.076, long - 0.04), (0.07, long - 0.13), (0, long - 0.13)], axis="x", mat="black", seg=20)
        for (y, z, _), _t in ring_of(10, 0.117, 18):
            p.dome(0.0105, (long + 0.0, y, z), mat="glow_amber", seg=6, axis="x")
        for s in (-1, 1):
            star(p, 0.05, 0.016, (0.162, s * 0.078, 0), turn=(0, angle, 0))
            star(p, 0.036, 0.014, (long - 0.095, s * 0.081, 0), turn=(0, angle, 0))
    tilted(g, foot, (0, -angle, 0), tube)
    mid = foot + up * 0.2 + down * 0.07

    def leg(s):
        g.rod(mid + Vector((0, s * 0.02, 0)), (0.36, s * 0.082, low - 0.012), 0.012, mat="steel", seg=8)
        g.lathe([(0, -0.024), (0.036, -0.024), (0.036, -0.008), (0.021, 0.016), (0, 0.018)], (0.36, s * 0.082, low - 0.01), mat="gold", seg=12, bevel=0.003)
        g.cyl(0.03, 0.02, (x, s * 0.112, low + 0.065), axis="y", mat="gold", seg=12)
    both(leg)
    g.cyl(0.02, 0.06, mid, axis="y", mat="steel_dark", seg=10)
    # The fuse.
    fuse = g.part("fuse", foot + up * 0.115 - down * 0.078)
    fuse.sways("x", 8, 0.9)
    fuse.pipe([(0, 0, 0), (-0.01, -0.02, 0.02), (-0.004, -0.05, 0.02), (0.012, -0.07, 0.035)], 0.007, "rope", 5, 3)
    fuse.ball(0.013, (0.012, -0.072, 0.038), mat="glow_amber", seg=8)
    for t in range(3):
        b = math.radians(120 * t + 20)
        fuse.rod((0.012, -0.072, 0.038), (0.012 + math.cos(b) * 0.03, -0.074, 0.038 + math.sin(b) * 0.03), 0.004, mat="glow_orange", r2=0.001, seg=4)
    m.joint("muzzle", foot + up * (long + 0.01), (0, -angle, 0), on=g)
    m.joint("feed", (-0.06, -0.02, low - 0.01), on=g)
    m.joint("bolt", (0.06, 0, low - 0.037), on=g)


# ---- Things that run on electricity ----

@model("arm_arc_coil", ground=False)
def arc_coil(m):
    # Far too much copper wire, with lightning going round and round between two china insulators.
    shoulder(m, side="cross", top="ridges")
    g = m.part("gun", GUN)
    z = -0.022
    g.box((0.1, 0.12, 0.125), (-0.11, 0, z + 0.002), mat="gunmetal")
    grille(g, (0.075, 0.07), 3, (-0.16, 0, z), (0, 0, 180), "steel_dark", "steel")
    g.cyl(0.052, 0.4, (0.13, 0, z), axis="x", mat="glow_cyan", seg=14, bevel=0)
    windings(g, -0.06, 0.045, 0.075, 3, (0, 0, z))
    windings(g, 0.075, 0.175, 0.086, 4, (0, 0, z))
    windings(g, 0.205, 0.29, 0.077, 3, (0, 0, z))
    for x, r in ((-0.062, 0.08), (0.05, 0.07), (0.071, 0.07), (0.18, 0.07), (0.2, 0.07), (0.297, 0.084)):
        g.cyl(r, 0.012, (x, 0, z), axis="x", mat="black", seg=16, bevel=0)
    # Bars that hold it together.
    both(lambda s: g.box((0.37, 0.016, 0.022), (0.125, s * 0.085, z - 0.035), mat="steel_dark"))
    g.box((0.36, 0.07, 0.03), (0.12, 0, z - 0.083), mat="steel_dark")
    collar(g, 0.37, MEDIUM, z=z, long=0.075)
    stud_ring(g, 0.304, 0.07, 6, 0.008, z=z)
    tips = []
    for x in (0.17, 0.3):
        g.cyl(0.026, 0.03, (x, 0, z + 0.082), mat="steel_dark", seg=12)
        g.lathe([(0, 0), (0.024, 0), (0.032, 0.012), (0.017, 0.022), (0.03, 0.036), (0.016, 0.046), (0.027, 0.06), (0.011, 0.076), (0, 0.076)], (x, 0, z + 0.095), mat="white", seg=12)
        g.rod((x, 0, z + 0.16), (x, 0, z + 0.2), 0.007, mat="brass", seg=6)
        g.ball(0.016, (x, 0, z + 0.205), mat="brass", seg=10)
        tips.append(x)
    arc = g.part("arc", (tips[0], 0, z + 0.205))
    far = tips[1] - tips[0]
    arc.pipe([(0, 0, 0), (far * 0.18, 0.012, 0.02), (far * 0.34, -0.006, 0.006), (far * 0.52, 0.01, 0.03), (far * 0.68, -0.012, 0.008), (far * 0.84, 0.004, 0.018), (far, 0, 0)], 0.0055, "glow_cyan", 5, 1)
    arc.pipe([(0, 0, 0), (far * 0.25, -0.01, -0.02), (far * 0.45, 0.012, -0.006), (far * 0.7, -0.004, -0.026), (far, 0, 0)], 0.004, "glow_blue", 5, 1)
    arc.spins("x", 1.7)
    # The leads.
    g.pipe([(0.15, -0.02, z + 0.085), (0.13, -0.075, z + 0.06), (0.02, -0.098, z + 0.02), (-0.08, -0.075, z + 0.01)], 0.01, "rubber", 6, 3)
    g.pipe([(-0.1, -0.062, z - 0.02), (-0.05, -0.1, z - 0.03), (0.06, -0.105, z - 0.05), (0.13, -0.092, z - 0.035)], 0.009, "red", 6, 3)
    m.joint("socket", (0.355, 0, z), on=g)
    m.joint("feed", (-0.04, -0.03, z - 0.09), on=g)
    m.joint("bolt", (0.08, 0, z - 0.098), on=g)


@model("arm_laser", ground=False)
def laser(m):
    # A red and grey tin with a glowing rod in a window, held up by worn brown leather and copper.
    shoulder(m, side="vents", top="plate", planks=True)
    g = m.part("gun", GUN)
    g.box((0.13, 0.095, 0.1), (-0.085, 0, 0.0), mat="leather")
    for x in (-0.13, -0.04):
        g.box((0.022, 0.106, 0.11), (x, 0, 0.0), mat="iron")
    g.lathe([(0, -0.025), (0.05, -0.025), (0.058, -0.012), (0.058, 0.03), (0, 0.03)], axis="x", mat="red", seg=18, bevel=0.003)
    g.lathe([(0, 0.03), (0.05, 0.03), (0.05, 0.048), (0, 0.048)], axis="x", mat="steel", seg=18)
    g.lathe([(0, 0.048), (0.058, 0.048), (0.058, 0.074), (0, 0.074)], axis="x", mat="red", seg=18, bevel=0.003)
    # The window, with the rod in it.
    g.cyl(0.024, 0.13, (0.135, 0, 0), axis="x", mat="glow_red", seg=12, bevel=0)
    g.lathe([(0.046, 0.07), (0.046, 0.2)], axis="x", mat="glass_clear", seg=18)
    g.coil((0.08, 0, 0), (0.195, 0, 0), 0.034, 4, 0.0055, mat="copper", seg=5)
    for (y, z, _), a in ring_of(4, 0.05, 0):
        g.box((0.14, 0.013, 0.013), (0.137, y, z), (a, 0, 0), mat="steel_dark", bevel=0.002)
    g.lathe([(0, 0.197), (0.058, 0.197), (0.058, 0.225), (0.05, 0.226), (0.05, 0.24), (0.058, 0.241), (0.058, 0.267), (0.05, 0.27), (0, 0.27)], axis="x", mat="red", seg=18)
    g.lathe([(0.049, 0.2255), (0.0535, 0.227), (0.0535, 0.239), (0.049, 0.2405)], axis="x", mat="steel", seg=18)
    collar(g, 0.325, LIGHT * 1.12, mat="dark", lip="black", long=0.06)
    # Its eye along the top, and a heavy lead.
    g.box((0.07, 0.03, 0.03), (0.215, 0, 0.065), mat="steel_dark")
    g.cyl(0.011, 0.01, (0.252, 0, 0.068), axis="x", mat="glow_red", seg=8, bevel=0)
    g.pipe([(-0.13, -0.035, -0.02), (-0.1, -0.085, -0.03), (-0.02, -0.088, -0.02), (0.03, -0.05, -0.01)], 0.011, "copper", 7)
    g.cyl(0.03, 0.02, (-0.152, 0, 0.0), axis="x", mat="steel_dark", seg=12)
    g.cyl(0.018, 0.012, (-0.164, 0, 0.0), axis="x", mat="glow_red", seg=10, bevel=0)
    g.box((0.12, 0.06, 0.02), (0.02, 0, -0.055), mat="steel_dark")
    m.joint("socket", (0.31, 0, 0), on=g)
    m.joint("feed", (-0.085, -0.02, -0.052), on=g)
    m.joint("bolt", (0.03, 0, -0.065), on=g)


@model("arm_pulse_gun", ground=False)
def pulse_gun(m):
    # The clean white one out of the future, with violet lights along it and a grip no mech has the hand for.
    shoulder(m, side="hatch", top="vents", front="plate")
    g = m.part("gun", GUN)

    def ends(x, wide, high, cut, z=0.0):
        return [(x, y, z + h) for y, h in ((wide, high - cut), (wide - cut, high), (cut - wide, high), (-wide, high - cut), (-wide, cut - high), (cut - wide, -high), (wide - cut, -high), (wide, cut - high))]
    g.hull(ends(-0.13, 0.036, 0.04, 0.015, 0.004) + ends(0.03, 0.056, 0.062, 0.022), mat="white", bevel=0.005)
    g.hull(ends(0.03, 0.05, 0.056, 0.02) + ends(0.05, 0.05, 0.056, 0.02), mat="purple", bevel=0.002)
    g.hull(ends(0.045, 0.058, 0.064, 0.022) + ends(0.29, 0.062, 0.068, 0.024), mat="white", bevel=0.006)
    g.hull(ends(0.285, 0.055, 0.06, 0.022) + ends(0.32, 0.05, 0.055, 0.022), mat="gunmetal", bevel=0.004)
    collar(g, 0.355, MEDIUM * 0.95, mat="gunmetal", lip="chrome")

    def flank(s):
        g.box((0.2, 0.01, 0.05), (0.165, s * 0.059, 0.002), mat="dark", bevel=0.003)
        for i in range(5):
            g.box((0.02, 0.012, 0.036), (0.093 + i * 0.036, s * 0.062, 0.002), (0, 24, 0), mat="glow_violet", bevel=0)
        g.beam((-0.1, s * 0.044, 0.004), (0.02, s * 0.057, 0.004), (0.01, 0.012), mat="purple")
        studs(g, [(0.27, s * 0.061, 0.03), (0.27, s * 0.061, -0.03)], 0.008, "y" if s > 0 else "-y", "chrome")
    both(flank)
    # A fin of heat sinks on top, in front of the shoulder.
    for i in range(5):
        g.box((0.012, 0.05, 0.034), (0.165 + i * 0.024, 0, 0.076), mat="gunmetal", bevel=0.002)
    g.box((0.13, 0.016, 0.012), (0.212, 0, 0.094), mat="white", bevel=0.003)
    # The grip, and its guard.
    g.slab([(-0.135, 0.0), (-0.07, 0.0), (-0.09, -0.06), (-0.11, -0.13), (-0.165, -0.13), (-0.16, -0.07)], 0.042, plane="xz", mat="white", bevel=0.007)
    g.slab([(-0.128, -0.045), (-0.1, -0.045), (-0.122, -0.115), (-0.15, -0.115)], 0.05, plane="xz", mat="dark", bevel=0.004)
    g.pipe([(-0.09, 0, -0.095), (-0.05, 0, -0.092), (-0.03, 0, -0.07), (-0.032, 0, -0.045)], 0.007, "white", 6, 3)
    g.beam((-0.072, 0, -0.03), (-0.066, 0, -0.068), (0.012, 0.012), mat="gunmetal")
    g.cyl(0.026, 0.02, (-0.135, 0, 0.004), axis="x", mat="gunmetal", seg=12)
    g.cyl(0.016, 0.012, (-0.146, 0, 0.004), axis="x", mat="glow_violet", seg=10, bevel=0)
    m.joint("socket", (0.34, 0, 0), on=g)
    m.joint("feed", (0.02, -0.02, -0.06), on=g)
    m.joint("bolt", (0.13, 0, -0.066), on=g)


@model("arm_plasma_caster", ground=False)
def plasma_caster(m):
    # A bottled bit of the sun, turning over in a cage of black iron.
    shoulder(m, side="cross", top="plate", front="lamp", hose="rubber")
    g = m.part("gun", GUN)
    z = -0.02
    g.lathe([(0, -0.15), (0.04, -0.15), (0.055, -0.135), (0.06, -0.09), (0.08, -0.07), (0.084, -0.02), (0.078, -0.015), (0.078, -0.002), (0.088, 0.004), (0.088, 0.03), (0, 0.03)], (0, 0, z), axis="x", mat="gunmetal", seg=18, bevel=0.003)
    for i in range(3):
        g.lathe([(0.055, -0.13 + i * 0.02), (0.067 + i * 0.004, -0.127 + i * 0.02), (0.067 + i * 0.004, -0.117 + i * 0.02), (0.055, -0.114 + i * 0.02)], (0, 0, z), axis="x", mat="copper", seg=18)
    g.lathe([(0.07, 0.02), (0.075, 0.035), (0.075, 0.245), (0.07, 0.26)], (0, 0, z), axis="x", mat="glass_clear", seg=20)
    sun = g.part("sun", (0.14, 0, z))
    sun.lathe([(0, -0.115), (0.045, -0.115), (0.058, -0.075), (0.042, -0.035), (0.06, 0.01), (0.046, 0.055), (0.058, 0.09), (0.046, 0.12), (0, 0.12)], axis="x", mat="glow_violet", seg=14)
    for i in range(3):
        b = 120 * i
        line = [(-0.11 + 0.23 * t / 7, math.cos(math.radians(b + t * 48)) * 0.0615, math.sin(math.radians(b + t * 48)) * 0.0615) for t in range(8)]
        sun.pipe(line, 0.011, "purple", 5, 1)
    sun.spins("x", 0.45)
    for (y, h, _), a in ring_of(6, 0.081, 30):
        g.box((0.25, 0.015, 0.02), (0.145, y, z + h), (a, 0, 0), mat="gunmetal", bevel=0.003)
    g.lathe([(0.076, 0.135), (0.09, 0.135), (0.09, 0.158), (0.076, 0.158)], (0, 0, z), axis="x", mat="gunmetal", seg=20, bevel=0.003)
    g.lathe([(0, 0.25), (0.09, 0.25), (0.096, 0.262), (0.096, 0.3), (0.088, 0.315), (0, 0.315)], (0, 0, z), axis="x", mat="gunmetal", seg=20, bevel=0.003)
    g.lathe([(0.09, 0.274), (0.099, 0.275), (0.099, 0.288), (0.09, 0.289)], (0, 0, z), axis="x", mat="glow_violet", seg=20)
    collar(g, 0.37, HEAVY, z=z, mat="gunmetal", lip="steel_dark")
    # Up on top, the valve that stops it going off.
    g.cyl(0.02, 0.04, (0.28, 0, z + 0.105), mat="brass", seg=10, bevel=0.003)
    handwheel(g, (0.28, 0, z + 0.13), 0.03, "z")
    # A wooden grip.
    g.slab([(-0.13, -0.05), (-0.065, -0.05), (-0.075, -0.1), (-0.1, -0.155), (-0.15, -0.15), (-0.14, -0.1)], 0.046, plane="xz", mat="wood", bevel=0.009)
    g.box((0.1, 0.05, 0.03), (-0.09, 0, -0.06), mat="gunmetal")
    g.box((0.22, 0.09, 0.03), (0.09, 0, z - 0.093), mat="steel_dark")
    m.joint("socket", (0.355, 0, z), on=g)
    m.joint("feed", (-0.01, -0.02, z - 0.085), on=g)
    m.joint("bolt", (0.09, 0, z - 0.108), on=g)


@model("arm_microwave_dish", ground=False)
def microwave_dish(m):
    # Somebody's kitchen microwave, door and all, with the back taken off and a horn on the front.
    shoulder(m, side="dial", top="handle", front="studs", hose="steel")
    g = m.part("gun", GUN)
    g.box((0.23, 0.11, 0.11), (-0.035, 0, 0.0), mat="steel_dark")
    for i in range(4):
        g.box((0.014, 0.122, 0.122), (-0.12 + i * 0.032, 0, 0), mat="steel_dark", bevel=0.002)
    g.box((0.17, 0.155, 0.165), (0.135, 0, -0.022), mat="cream")
    # The door, its light on, with the knobs beside it.
    g.box((0.108, 0.012, 0.115), (0.115, -0.08, -0.02), mat="white")
    g.box((0.078, 0.012, 0.08), (0.112, -0.0835, -0.02), mat="black", bevel=0.003)
    g.box((0.06, 0.012, 0.06), (0.112, -0.086, -0.02), mat="glow_amber", bevel=0)
    for i in range(3):
        g.box((0.066, 0.008, 0.007), (0.112, -0.0915, -0.038 + i * 0.018), mat="black", bevel=0)
    g.box((0.008, 0.02, 0.085), (0.163, -0.09, -0.02), mat="steel", bevel=0.002)
    for h in (0.02, -0.012):
        g.cyl(0.014, 0.018, (0.194, -0.083, h), axis="-y", mat="steel_dark", seg=10, bevel=0.002)
        g.box((0.004, 0.006, 0.02), (0.194, -0.093, h), mat="red", bevel=0)
    g.box((0.026, 0.01, 0.012), (0.194, -0.08, -0.05), mat="glow_green", bevel=0)
    # The horn: four plates that open out, copper inside, with the feed in the middle of it.
    a, b, x0, x1 = 0.045, 0.098, 0.215, 0.33
    z = -0.01
    for turn in (0, 90, 180, 270):
        def plate(p):
            p.hull([(x0, -a, a), (x0, a, a), (x1, -b, b), (x1, b, b), (x0, -a, a - 0.012), (x0, a, a - 0.012), (x1, -b, b - 0.012), (x1, b, b - 0.012)], mat="cream", bevel=0.002)
            p.hull([(x0, -a + 0.012, a - 0.01), (x0, a - 0.012, a - 0.01), (x1 - 0.004, -b + 0.012, b - 0.01), (x1 - 0.004, b - 0.012, b - 0.01), (x0, -a + 0.016, a - 0.016), (x0, a - 0.016, a - 0.016), (x1 - 0.004, -b + 0.016, b - 0.016), (x1 - 0.004, b - 0.016, b - 0.016)], mat="copper", bevel=0)
            p.box((0.02, b * 2 + 0.012, 0.018), (x1, 0, b - 0.003), mat="steel", bevel=0.003)
        tilted(g, (0, 0, z), (turn, 0, 0), plate)
    g.box((0.03, 0.12, 0.12), (0.222, 0, z), mat="steel")
    collar(g, 0.362, MEDIUM, z=z, mat="steel", lip="copper", long=0.13)
    # A chimney for the steam, and a fan behind.
    g.cyl(0.026, 0.03, (0.185, 0, 0.066), mat="steel_dark", seg=12)
    g.pipe([(0.185, 0, 0.06), (0.186, 0, 0.11), (0.2, 0, 0.142), (0.236, 0, 0.152)], 0.018, "steel", 10)
    g.tube(0.024, 0.02, 0.006, (0.242, 0, 0.152), axis="x", mat="steel_dark", seg=12)
    g.lathe([(0.052, -0.17), (0.056, -0.17), (0.056, -0.14), (0.044, -0.14), (0.044, -0.17), (0.052, -0.17)], axis="x", mat="steel", seg=18)
    g.cyl(0.045, 0.012, (-0.148, 0, 0), axis="x", mat="dark", seg=16, bevel=0)
    fan = g.part("fan", (-0.16, 0, 0))
    fan.cyl(0.012, 0.02, axis="x", mat="steel", seg=8, bevel=0)
    for i in range(5):
        fan.box((0.006, 0.018, 0.034), (0, math.sin(math.radians(72 * i)) * -0.024, math.cos(math.radians(72 * i)) * 0.024), (72 * i, 0, 25), mat="white", bevel=0)
    fan.spins("x", 1.4)
    # A warning nobody reads.
    g.slab([(-0.024, -0.02), (0.024, -0.02), (0, 0.024)], 0.008, (-0.05, -0.064, 0.0), plane="xz", mat="yellow", bevel=0.001)
    g.box((0.006, 0.01, 0.02), (-0.05, -0.066, -0.0), mat="black", bevel=0)
    m.joint("socket", (0.347, 0, z), on=g)
    m.joint("feed", (-0.05, -0.02, -0.055), on=g)
    m.joint("bolt", (0.12, 0, -0.104), on=g)


@model("arm_rail_driver", ground=False)
def rail_driver(m):
    # Two white frames with a stack of glowing coils bolted between them, and cables as thick as your arm.
    shoulder(m, side="bands", top="ridges", front="plate")
    g = m.part("gun", GUN)
    z = -0.02
    g.box((0.13, 0.13, 0.14), (-0.09, 0, z), mat="steel_dark")
    grille(g, (0.09, 0.09), 4, (-0.155, 0, z), (0, 0, 180), "steel", "steel_dark")

    def frame(x, wide, half, mat="white"):
        # Eight sides, like the pixel one.
        cut = half * 0.34
        line = [(half, cut - half), (half, half - cut), (half - cut, half), (cut - half, half), (-half, half - cut), (-half, cut - half), (cut - half, -half), (half - cut, -half)]
        g.slab(line, wide, (x, 0, z), plane="yz", mat=mat, bevel=0.007)
    frame(0.0, 0.07, 0.084)
    frame(0.315, 0.075, 0.103)
    frame(0.363, 0.03, 0.09, "steel")
    g.cyl(0.05, 0.27, (0.16, 0, z), axis="x", mat="glow_cyan", seg=14, bevel=0)
    for i in range(5):
        r = 0.079 + i * 0.002
        g.lathe([(0.045, -0.016), (r - 0.006, -0.015), (r, -0.008), (r, 0.008), (r - 0.006, 0.015), (0.045, 0.016)], (0.064 + i * 0.0475, 0, z), axis="x", mat="glass", seg=16)
    # Rails and copper bars run the length of it.
    for s in (-1, 1):
        g.box((0.27, 0.022, 0.028), (0.16, s * 0.082, z), mat="white", bevel=0.004)
        g.rod((0.02, s * 0.052, z + 0.066), (0.3, s * 0.07, z + 0.077), 0.011, mat="copper", seg=8)
        g.rod((0.02, s * 0.052, z - 0.066), (0.3, s * 0.07, z - 0.077), 0.011, mat="copper", seg=8)
        g.box((0.05, 0.012, 0.05), (0.315, s * 0.105, z), mat="glass", bevel=0.003)
        g.box((0.045, 0.012, 0.045), (0.0, s * 0.086, z), mat="glass", bevel=0.003)
        g.pipe([(-0.1, s * 0.06, z - 0.03), (-0.07, s * 0.105, z - 0.06), (0.02, s * 0.115, z - 0.085), (0.1, s * 0.1, z - 0.085), (0.15, s * 0.05, z - 0.075)], 0.014, "rubber", 7)
        g.pipe([(-0.1, s * 0.06, z + 0.0), (-0.07, s * 0.1, z - 0.02), (0.02, s * 0.108, z - 0.05), (0.13, s * 0.088, z - 0.05)], 0.008, "copper", 6)
    g.box((0.05, 0.08, 0.012), (0.315, 0, z + 0.104), mat="glass", bevel=0.003)
    studs(g, [(0.356, y, h + z) for y in (-0.078, 0.078) for h in (-0.045, 0.045)], 0.01, "x", "steel_dark")
    collar(g, 0.425, HEAVY, z=z, mat="gunmetal", lip="steel", long=0.06)
    g.box((0.2, 0.09, 0.03), (0.12, 0, z - 0.09), mat="steel_dark")
    m.joint("socket", (0.41, 0, z), on=g)
    m.joint("feed", (-0.09, -0.02, z - 0.07), on=g)
    m.joint("bolt", (0.12, 0, z - 0.105), on=g)


# ---- Guns ----

def wooden_stock(g, thick, big=1.0):
    """The butt of a rifle, out behind the shoulder."""
    g.slab([(-0.1, 0.032), (-0.17, 0.024), (-0.235, 0.034), (-0.33 * big, 0.044), (-0.345 * big, -0.09 * big), (-0.26, -0.068 * big), (-0.19, -0.035), (-0.1, -0.036)], thick, plane="xz", mat="wood", bevel=0.011)
    g.slab([(-0.328 * big, 0.047), (-0.35 * big, 0.045), (-0.366 * big, -0.092 * big), (-0.342 * big, -0.094 * big)], thick * 1.08, plane="xz", mat="rubber", bevel=0.004)


@model("arm_long_rifle", ground=False)
def long_rifle(m):
    # A hunting rifle that grew: walnut, blued steel, a telescope, and its spare rounds in loops on the stock.
    shoulder(m, side="plate", top="ridges")
    g = m.part("gun", GUN)
    wooden_stock(g, 0.055)
    for i in range(4):
        x = -0.225 - i * 0.023
        g.lathe([(0, -0.026), (0.0095, -0.026), (0.0095, 0.012), (0.004, 0.028), (0, 0.03)], (x, -0.034, -0.012), mat="brass", seg=8)
    g.box((0.1, 0.012, 0.022), (-0.26, -0.033, -0.016), mat="leather", bevel=0.003)
    g.box((0.27, 0.068, 0.092), (-0.005, 0, 0.004), mat="gunmetal")
    g.box((0.2, 0.052, 0.024), (-0.01, 0, 0.05), mat="steel_dark")
    g.box((0.08, 0.012, 0.03), (0.0, -0.035, 0.022), mat="dark", bevel=0.002)
    g.box((0.07, 0.01, 0.022), (-0.0, -0.036, -0.024), mat="brass", bevel=0.002)
    # The bolt, with its knob.
    g.rod((-0.065, -0.03, 0.02), (-0.08, -0.085, 0.0), 0.008, mat="chrome", seg=8)
    g.ball(0.016, (-0.082, -0.09, -0.002), mat="chrome", seg=10)
    # The fore-end.
    g.hull([(0.12, y, z) for y, z in ((-0.036, -0.01), (0.036, -0.01), (-0.03, -0.062), (0.03, -0.062))] + [(0.3, y, z) for y, z in ((-0.028, -0.01), (0.028, -0.01), (-0.022, -0.046), (0.022, -0.046))], mat="wood", bevel=0.01)
    g.lathe([(0, 0.1), (0.05, 0.1), (0.05, 0.15), (0.041, 0.165), (0.038, 0.32), (0, 0.32)], axis="x", mat="gunmetal", seg=16, bevel=0.003)
    for x in (0.175, 0.265):
        g.box((0.018, 0.074, 0.08), (x, 0, -0.012), mat="steel_dark", bevel=0.006)
    collar(g, 0.352, MEDIUM * 0.92, mat="gunmetal", long=0.05)
    # The telescope.
    g.lathe([(0, 0.142), (0.027, 0.142), (0.027, 0.17), (0.019, 0.182), (0.019, 0.262), (0.032, 0.29), (0.032, 0.345), (0.026, 0.345), (0.026, 0.335)], (0, 0, 0.098), axis="x", mat="black", seg=16, bevel=0.002)
    g.dome(0.0265, (0.334, 0, 0.098), mat="glow_cyan", squash=(1, 1, 0.28), seg=14, axis="x")
    for x in (0.195, 0.25):
        g.box((0.018, 0.032, 0.06), (x, 0, 0.068), mat="steel", bevel=0.004)
    g.cyl(0.011, 0.02, (0.222, 0, 0.12), mat="steel", seg=8, bevel=0.002)
    g.cyl(0.011, 0.02, (0.222, -0.022, 0.098), axis="-y", mat="steel", seg=8, bevel=0.002)
    # Trigger guard, for nobody.
    g.pipe([(-0.05, 0, -0.04), (-0.06, 0, -0.075), (-0.1, 0, -0.078), (-0.12, 0, -0.04)], 0.006, "steel_dark", 6, 3)
    g.box((0.16, 0.06, 0.02), (0.06, 0, -0.05), mat="steel_dark")
    m.joint("socket", (0.337, 0, 0), on=g)
    m.joint("feed", (0.0, -0.015, -0.05), on=g)
    m.joint("bolt", (0.06, 0, -0.06), on=g)


@model("arm_scattergun", ground=False)
def scattergun(m):
    # A pump-action from behind the bar: a fat blued receiver, a worn wooden pump, and red shells down its side.
    shoulder(m, side="vents", top="cap", front="plate")
    g = m.part("gun", GUN)
    wooden_stock(g, 0.075, 1.02)
    g.hull([(x, y, z) for x, h, w in ((-0.12, 0.042, 0.036), (-0.08, 0.06, 0.052), (0.13, 0.062, 0.056)) for y in (-w, w) for z in (-h, h)], mat="gunmetal", bevel=0.012)
    # The mouth end is as wide as a drainpipe.
    g.lathe([(0, 0.11), (0.062, 0.11), (0.062, 0.14), (0.054, 0.152), (0.054, 0.3), (0, 0.3)], axis="x", mat="gunmetal", seg=18, bevel=0.003)
    collar(g, 0.355, MEDIUM * 1.08, mat="gunmetal", lip="steel", long=0.06)
    g.box((0.17, 0.02, 0.014), (0.225, 0, 0.06), mat="steel_dark", bevel=0.003)
    g.ball(0.01, (0.29, 0, 0.074), mat="brass", seg=8)
    g.cyl(0.027, 0.19, (0.21, 0, -0.068), axis="x", mat="steel_dark", seg=12, bevel=0.003)
    g.cyl(0.031, 0.016, (0.305, 0, -0.068), axis="x", mat="steel", seg=12, bevel=0.003)
    g.lathe([(0, 0.148), (0.038, 0.148)] + [(r, 0.152 + i * 0.0165 + d) for i in range(7) for r, d in ((0.046, 0.0), (0.046, 0.009), (0.039, 0.0125))] + [(0.036, 0.27), (0, 0.27)], (0, 0, -0.07), axis="x", mat="wood", seg=14)
    # Shells, brass end back.
    for i in range(4):
        x = -0.052 + i * 0.034
        g.cyl(0.0135, 0.05, (x, -0.063, 0.008), mat="red", seg=10, bevel=0.002)
        g.cyl(0.0145, 0.02, (x, -0.063, -0.024), mat="brass", seg=10, bevel=0.002)
    g.box((0.144, 0.026, 0.016), (-0.001, -0.06, -0.003), mat="leather", bevel=0.003)
    g.box((0.075, 0.012, 0.032), (0.04, 0.053, 0.02), mat="dark", bevel=0.002)
    # The hammer and the trigger.
    g.beam((-0.112, 0, 0.03), (-0.14, 0, 0.058), (0.018, 0.016), mat="steel")
    g.pipe([(-0.045, 0, -0.055), (-0.055, 0, -0.09), (-0.095, 0, -0.092), (-0.118, 0, -0.045)], 0.007, "steel_dark", 6, 3)
    m.joint("socket", (0.34, 0, 0), on=g)
    m.joint("feed", (0.05, -0.015, -0.058), on=g)
    m.joint("bolt", (0.05, 0, -0.062), on=g)


@model("arm_rotary_gun", ground=False)
def rotary_gun(m):
    # An electric motor on top, geared to a drum that never quite stops turning.
    shoulder(m, side="plate", top="handle", front="studs", hose="rubber")
    g = m.part("gun", GUN)
    z = -0.008
    g.box((0.16, 0.09, 0.09), (-0.07, 0, z), mat="gunmetal")
    # A drum of rounds at the back, behind mesh.
    g.lathe([(0, -0.036), (0.05, -0.036), (0.056, -0.028), (0.056, 0.028), (0.05, 0.036), (0, 0.036)], (-0.075, -0.035, z - 0.006), axis="y", mat="slate", seg=18)
    g.cyl(0.04, 0.012, (-0.075, -0.071, z - 0.006), axis="y", mat="dark", seg=16, bevel=0)
    for t in (0, 45, 90, 135):
        g.box((0.084, 0.008, 0.007), (-0.075, -0.077, z - 0.006), (0, t, 0), mat="steel", bevel=0)
    g.cyl(0.013, 0.02, (-0.075, -0.076, z - 0.006), axis="y", mat="brass", seg=8, bevel=0)
    g.lathe([(0, 0.0), (0.052, 0.0), (0.06, 0.01), (0.06, 0.045), (0.052, 0.055), (0, 0.055)], (0, 0, z), axis="x", mat="slate", seg=18)
    stud_ring(g, 0.053, 0.05, 6, 0.007, z=z)
    # The turning part: six tubes, and the cog that drives them.
    drum = g.part("drum", (0.15, 0, z))
    drum.gear(0.064, 0.026, 12, (0.01, 0, 0), axis="x", mat="steel", deep=0.012)
    for (y, h, _), a in ring_of(6, 0.036):
        drum.cyl(0.0165, 0.18, (0.0, y, h), axis="x", mat="gunmetal", seg=8, bevel=0)
        drum.cyl(0.0105, 0.004, (0.09, y, h), axis="x", mat="black", seg=6, bevel=0)
    for x in (-0.062, -0.03, 0.045, 0.078):
        drum.cyl(0.056, 0.014, (x, 0, 0), axis="x", mat="slate", seg=16, bevel=0.003)
    drum.spins("x", 0.5)
    # What holds the front of it, and the motor.
    g.box((0.22, 0.034, 0.016), (0.145, 0, z - 0.073), mat="gunmetal", bevel=0.004)
    g.box((0.02, 0.05, 0.07), (0.05, 0, z - 0.045), mat="gunmetal", bevel=0.004)
    g.box((0.018, 0.062, 0.2), (0.254, 0, z + 0.024), mat="gunmetal", bevel=0.005)
    collar(g, 0.306, LIGHT * 1.05, z=z, mat="gunmetal", lip="steel", long=0.055)
    top = z + 0.103
    g.lathe([(0, 0), (0.026, 0), (0.032, 0.008), (0.032, 0.062), (0.026, 0.07), (0, 0.07)], (0.18, 0, top), axis="x", mat="slate", seg=12)
    for (y, h, _), a in ring_of(6, 0.032, 30):
        g.box((0.044, 0.008, 0.006), (0.215, y, top + h), (a + 90, 0, 0), mat="steel_dark", bevel=0)
    g.cyl(0.015, 0.02, (0.268, 0, top), axis="x", mat="brass", seg=8, bevel=0.002)
    pinion = g.part("pinion", (0.16, 0, top))
    pinion.gear(0.046, 0.022, 9, axis="x", mat="brass", deep=0.012, turn=(8, 0, 0))
    pinion.cyl(0.012, 0.05, (0.005, 0, 0), axis="x", mat="steel", seg=8, bevel=0)
    pinion.spins("x", -0.667)
    m.joint("socket", (0.291, 0, z), on=g)
    m.joint("feed", (-0.02, -0.015, z - 0.045), on=g)
    m.joint("bolt", (0.1, 0, z - 0.08), on=g)


@model("arm_grenade_thrower", ground=False)
def grenade_thrower(m):
    # A fat green revolver: six holes with a grenade asleep in each, a ladder sight, and a grip in front.
    shoulder(m, side="ribs", top="handle")
    g = m.part("gun", GUN)
    z = -0.014
    g.box((0.16, 0.075, 0.095), (-0.075, 0, 0.0), mat="olive")
    g.box((0.13, 0.088, 0.03), (-0.075, 0, 0.0), mat="gunmetal")
    g.cyl(0.07, 0.022, (0.005, 0, z), axis="x", mat="gunmetal", seg=18)
    # The drum: six lobes round a core.
    g.cyl(0.045, 0.12, (0.075, 0, z), axis="x", mat="gunmetal", seg=12, bevel=0)
    for (y, h, _), a in ring_of(6, 0.049, 30):
        g.cyl(0.0285, 0.115, (0.072, y, z + h), axis="x", mat="olive", seg=10, bevel=0.004)
        g.cyl(0.021, 0.006, (0.13, y, z + h), axis="x", mat="black", seg=10, bevel=0)
        g.dome(0.0165, (0.13, y, z + h), mat="brass", squash=(1, 1, 0.75), seg=8, axis="x")
    g.lathe([(0.05, 0.05), (0.079, 0.05), (0.079, 0.066), (0.05, 0.066)], (0, 0, z), axis="x", mat="steel_dark", seg=20, bevel=0.002)
    # The barrel's stub, out of the top hole's way, with a frame to it.
    g.box((0.05, 0.034, 0.03), (0.155, 0, z + 0.075), mat="gunmetal", bevel=0.005)
    g.beam((0.005, 0, z + 0.066), (0.16, 0, z + 0.082), (0.034, 0.016), mat="gunmetal")
    g.box((0.018, 0.05, 0.13), (0.166, 0, z + 0.02), mat="gunmetal", bevel=0.005)
    g.lathe([(0, 0.13), (0.038, 0.13), (0.038, 0.165), (0.046, 0.175), (0.046, 0.21), (0.04, 0.22), (0.04, 0.28), (0, 0.28)], (0, 0, 0), axis="x", mat="olive", seg=16, bevel=0.002)
    collar(g, 0.322, LIGHT, mat="gunmetal", lip="steel", long=0.05)
    # Rail and sight.
    g.box((0.13, 0.022, 0.012), (0.235, 0, 0.058), mat="gunmetal", bevel=0.002)
    for i in range(5):
        g.box((0.013, 0.028, 0.012), (0.185 + i * 0.025, 0, 0.066), mat="gunmetal", bevel=0.002)
    g.box((0.012, 0.012, 0.075), (0.294, 0, 0.085), mat="olive", bevel=0.003)
    g.ring(0.016, 0.0045, (0.294, 0, 0.13), axis="x", mat="steel", seg=12, sides=5)
    both(lambda s: g.box((0.008, 0.007, 0.07), (0.185, s * 0.0145, 0.1), mat="steel_dark", bevel=0))
    for i in range(3):
        g.box((0.007, 0.036, 0.006), (0.185, 0, 0.09 + i * 0.02), mat="steel_dark", bevel=0)
    # The grip in front.
    g.lathe([(0, -0.11), (0.02, -0.11), (0.024, -0.1), (0.018, -0.085), (0.022, -0.07), (0.018, -0.055), (0.022, -0.04), (0.02, 0), (0, 0)], (0.245, 0, -0.03), mat="olive", seg=12)
    g.cyl(0.03, 0.02, (-0.158, 0, 0), axis="x", mat="steel_dark", seg=12)
    m.joint("socket", (0.307, 0, 0), on=g)
    m.joint("feed", (-0.075, -0.015, -0.045), on=g)
    m.joint("bolt", (0.065, 0, z - 0.078), on=g)


@model("arm_howitzer", ground=False)
def howitzer(m):
    # Field artillery: a grey breech between two great plates, springs to catch the kick, and a wheel to wind it up.
    shoulder(m, side="cross", top="plate", front="none", hose="rubber")
    g = m.part("gun", GUN)
    z = -0.02
    g.box((0.31, 0.15, 0.165), (0.0, 0, z), mat="gunmetal")
    # The plates.
    both(lambda s: g.slab([(-0.12, -0.075), (-0.13, 0.05), (0.135, 0.05), (0.16, 0.115), (0.29, 0.115), (0.31, 0.09), (0.31, -0.07), (0.28, -0.095), (-0.09, -0.095)], 0.026, (0, s * 0.092, z + 0.004), plane="xz", mat="slate"))
    both(lambda s: g.box((0.035, 0.018, 0.17), (0.16, s * 0.106, z - 0.002), mat="steel_dark"))
    both(lambda s: g.box((0.035, 0.018, 0.19), (0.28, s * 0.106, z + 0.008), mat="steel_dark"))
    both(lambda s: studs(g, [(x, s * 0.104, z + h) for x in (-0.105, 0.115) for h in (-0.07, 0.03)] + [(x, s * 0.115, z + h) for x in (0.16, 0.28) for h in (-0.06, 0.075)], 0.012, "y" if s > 0 else "-y"))
    g.box((0.15, 0.16, 0.2), (0.225, 0, z + 0.006), mat="gunmetal")
    g.box((0.03, 0.2, 0.19), (0.31, 0, z), mat="slate")
    # What soaks up the kick, along the top.
    for y in (-0.052, 0.052):
        g.cyl(0.03, 0.18, (0.25, y, z + 0.128), axis="x", mat="steel_dark", seg=12)
        g.cyl(0.021, 0.07, (0.355, y, z + 0.128), axis="x", mat="chrome", seg=10, bevel=0)
        g.cyl(0.033, 0.016, (0.19, y, z + 0.128), axis="x", mat="brass", seg=12, bevel=0)
        g.cyl(0.033, 0.016, (0.31, y, z + 0.128), axis="x", mat="brass", seg=12, bevel=0)
    g.pipe([(0.165, -0.052, z + 0.128), (0.15, -0.03, z + 0.155), (0.15, 0.03, z + 0.155), (0.165, 0.052, z + 0.128)], 0.009, "rubber", 6, 3)
    g.box((0.026, 0.14, 0.07), (0.385, 0, z + 0.095), mat="slate")
    # The mouth.
    g.lathe([(0, 0.31), (0.1, 0.31), (0.1, 0.335), (0.09, 0.345), (0.084, 0.38), (0, 0.38)], (0, 0, z), axis="x", mat="gunmetal", seg=18)
    collar(g, 0.43, HEAVY, z=z, mat="slate", lip="steel", long=0.06)
    # The breech and its lever.
    g.cyl(0.064, 0.03, (-0.16, 0, z), axis="x", mat="steel_dark", seg=18)
    g.cyl(0.04, 0.02, (-0.18, 0, z), axis="x", mat="steel", seg=14)
    g.beam((-0.186, 0, z), (-0.19, -0.075, z - 0.02), (0.018, 0.014), mat="steel")
    g.ball(0.015, (-0.19, -0.08, z - 0.022), mat="red", seg=10)
    # The wheel, on its quadrant.
    g.gear(0.05, 0.02, 10, (0.035, -0.11, z - 0.02), axis="y", mat="brass")
    handwheel(g, (0.035, -0.135, z - 0.02), 0.04, mat="steel")
    g.rod((0.035, -0.1, z - 0.02), (0.035, -0.14, z - 0.02), 0.01, mat="steel")
    g.box((0.2, 0.1, 0.03), (0.07, 0, z - 0.09), mat="steel_dark")
    m.joint("socket", (0.415, 0, z), on=g)
    m.joint("feed", (-0.08, -0.02, z - 0.085), on=g)
    m.joint("bolt", (0.07, 0, z - 0.105), on=g)


# ---- Explosives that aren't in a tube ----

@model("arm_rocket_rack", ground=False)
def rocket_rack(m):
    # A green drum with seven red noses looking out of the front, and seven sooty holes at the back.
    shoulder(m, side="bands", top="cap", front="none")
    g = m.part("gun", GUN)
    z, r = -0.052, 0.122

    def eight(x0, x1, half, mat, bevel=0.006):
        # A box with its corners cut off.
        cut = half * 0.5
        g.slab([(half, cut - half), (half, half - cut), (half - cut, half), (cut - half, half), (-half, half - cut), (-half, cut - half), (cut - half, -half), (half - cut, -half)], x1 - x0, ((x0 + x1) / 2, 0, z), plane="yz", mat=mat, bevel=bevel)
    half = 0.112
    eight(-0.12, 0.3, half, "olive")
    for x0, x1 in ((-0.13, -0.1), (0.06, 0.085), (0.275, 0.318)):
        eight(x0, x1, half * 1.045, "olive" if x0 != 0.06 else "steel_dark", 0.004)
    eight(0.3, 0.324, half * 0.92, "dark", 0.002)
    eight(-0.136, -0.12, half * 0.9, "dark", 0.002)
    holes = [(0.0, 0.0)] + [(a, b) for (a, b, _), _t in ring_of(6, 0.0665, 30)]
    for y, h in holes:
        g.lathe([(0.03, -0.012), (0.03, 0.006), (0.024, 0.006), (0.024, -0.01)], (0.324, y, z + h), axis="x", mat="steel_dark", seg=12)
        g.cyl(0.025, 0.004, (0.3245, y, z + h), axis="x", mat="black", seg=12, bevel=0)
        g.lathe([(0.019, -0.01), (0.019, 0.004), (0.0135, 0.018), (0.006, 0.027), (0, 0.029)], (0.327, y, z + h), axis="x", mat="red", seg=10)
        g.lathe([(0, -0.004), (0.026, -0.004), (0.022, 0.012), (0.0165, 0.012), (0.012, -0.002), (0, -0.002)], (-0.138, y, z + h), axis="-x", mat="iron", seg=10)
    # Stencils, lugs to lift it by, and a flap that props open.
    both(lambda s: g.box((0.15, 0.006, 0.03), (0.18, s * 0.112, z), mat="cream", bevel=0.001))
    both(lambda s: [g.box((0.018, 0.008, 0.028), (0.13 + i * 0.05, s * 0.113, z), (0, 25, 0), mat="red", bevel=0) for i in range(3)])
    for x in (0.18, 0.245):
        g.box((0.022, 0.05, 0.02), (x, 0, z + 0.116), mat="steel_dark", bevel=0.004)
    g.pipe([(0.18, 0, z + 0.12), (0.186, 0, z + 0.142), (0.239, 0, z + 0.142), (0.245, 0, z + 0.12)], 0.007, "steel", 6, 2)
    both(lambda s: studs(g, [(x, s * 0.117, z + h) for x in (-0.115, 0.296) for h in (-0.035, 0.035)], 0.008, "y" if s > 0 else "-y"))
    g.box((0.2, 0.1, 0.022), (0.07, 0, z - 0.117), mat="steel_dark")
    m.joint("muzzle", (0.36, 0, z), on=g)
    m.joint("feed", (-0.06, -0.02, z - 0.11), on=g)
    m.joint("bolt", (0.07, 0, z - 0.128), on=g)


@model("arm_mine_layer", ground=False)
def mine_layer(m):
    # A coal chute with three spiky mines in it, waiting their turn at the lip.
    shoulder(m, side="stripes", top="plate", front="none")
    g = m.part("gun", GUN)
    g.box((0.28, 0.12, 0.1), (-0.01, 0, 0.005), mat="steel_dark")
    g.box((0.16, 0.132, 0.05), (-0.04, 0, 0.0), mat="slate")
    # The floor and sides of the chute, which runs down and forwards.
    angle = 38
    a = math.radians(angle)
    top = Vector((0.188, 0, 0.12))

    def chute(p):
        p.box((0.4, 0.17, 0.016), (0.165, 0, -0.012), mat="slate", bevel=0.003)
        for s in (-1, 1):
            p.slab([(-0.03, -0.035), (0.375, -0.035), (0.4, -0.01), (0.385, 0.045), (-0.03, 0.075)], 0.018, (0, s * 0.089, 0), plane="xz", mat="slate", bevel=0.005)
            p.slab([(-0.035, 0.068), (0.386, 0.038), (0.39, 0.052), (-0.035, 0.084)], 0.03, (0, s * 0.089, 0), plane="xz", mat="steel", bevel=0.004)
            for x in (0.06, 0.2, 0.33):
                p.box((0.02, 0.012, 0.082), (x, s * 0.1, 0.012), mat="steel_dark", bevel=0.003)
            p.box((0.36, 0.014, 0.012), (0.17, s * 0.035, -0.001), mat="steel", bevel=0.002)
        p.box((0.018, 0.18, 0.1), (-0.03, 0, 0.022), mat="slate", bevel=0.005)
        # The lip.
        p.box((0.03, 0.196, 0.03), (0.39, 0, -0.024), mat="yellow", bevel=0.004)
        for i in range(5):
            p.box((0.032, 0.018, 0.032), (0.39, -0.076 + i * 0.038, -0.024), (0, 0, 28), mat="black", bevel=0)
        for i in range(3):
            x = 0.055 + i * 0.121
            p.ball(0.057, (x, 0, 0.049), mat="black", seg=16)
            p.lathe([(0.053, -0.007), (0.0605, -0.005), (0.0605, 0.005), (0.053, 0.007)], (x, 0, 0.049), mat="gunmetal", seg=16)
            for t in range(6):
                b = math.radians(60 * t + 15)
                c = Vector((math.cos(b) * 0.72, math.sin(b) * 0.72, 0.69))
                p.cyl(0.011, 0.026, Vector((x, 0, 0.049)) + c * 0.063, axis=c, mat="steel", r2=0.006, seg=6, bevel=0)
            p.cyl(0.02, 0.012, (x, 0, 0.107), mat="steel_dark", seg=10, bevel=0.002)
            p.dome(0.013, (x, 0, 0.112), mat="glow_red", seg=8)
    tilted(g, top, (0, angle, 0), chute)
    # Struts under it.
    both(lambda s: g.beam((0.08, s * 0.05, -0.02), (0.3, s * 0.06, -0.01), (0.022, 0.034), mat="steel_dark"))
    both(lambda s: g.beam((0.12, s * 0.055, 0.0), (0.2, s * 0.06, 0.09), (0.022, 0.026), mat="steel_dark"))
    # The ram that pushes them.
    g.rod((0.1, 0, 0.03), (0.17, 0, 0.1), 0.014, mat="chrome", seg=8)
    m.joint("muzzle", top + Vector((math.cos(a), 0, -math.sin(a))) * 0.41 + Vector((math.sin(a), 0, math.cos(a))) * 0.05, on=g)
    m.joint("feed", (-0.05, -0.03, -0.044), on=g)
    m.joint("bolt", (0.07, 0, -0.045), on=g)


# ---- Things that hit ----

@model("arm_chainsaw", ground=False)
def chainsaw(m):
    # The engine half of a chainsaw: red casing, a pull cord, a black handle over the top and a guard for the knuckles.
    shoulder(m, side="none", top="handle", front="plate", planks=True)
    g = m.part("gun", GUN)
    g.slab([(-0.14, -0.05), (-0.155, 0.01), (-0.13, 0.058), (0.1, 0.06), (0.15, 0.085), (0.21, 0.085), (0.245, 0.03), (0.245, -0.045), (0.2, -0.062), (-0.1, -0.062)], 0.095, plane="xz", mat="red", bevel=0.01)
    g.slab([(-0.12, -0.05), (-0.13, -0.022), (0.24, -0.022), (0.235, -0.046), (0.2, -0.056), (-0.1, -0.056)], 0.108, plane="xz", mat="dark", bevel=0.004)
    # The pull cord.
    g.lathe([(0, 0), (0.05, 0), (0.05, 0.012), (0.042, 0.02), (0, 0.02)], (-0.055, -0.045, 0.012), axis="-y", mat="orange", seg=18, bevel=0.002)
    for (x, z, _), a in ring_of(8, 0.031):
        g.box((0.018, 0.006, 0.007), (-0.055 + x, -0.0655, 0.012 + z), (0, -a, 0), mat="black", bevel=0)
    g.cyl(0.012, 0.01, (-0.055, -0.067, 0.012), axis="-y", mat="steel", seg=8, bevel=0)
    g.limb((-0.128, -0.066, 0.036), (-0.128, -0.066, -0.004), 0.01, mat="black", seg=8)
    g.rod((-0.128, -0.06, 0.016), (-0.1, -0.05, 0.014), 0.005, mat="rope", seg=6)
    # The clutch cover, with the two nuts everybody loses.
    g.slab([(0.06, -0.03), (0.05, 0.03), (0.08, 0.05), (0.2, 0.05), (0.236, 0.02), (0.236, -0.03), (0.2, -0.045), (0.09, -0.045)], 0.02, (0, -0.054, 0), plane="xz", mat="red", bevel=0.005)
    g.cyl(0.026, 0.01, (0.105, -0.066, 0.004), axis="-y", mat="dark", seg=14, bevel=0.002)
    for x in (0.165, 0.2):
        g.cyl(0.011, 0.014, (x, -0.067, 0.0), axis="-y", mat="steel", seg=6, bevel=0)
    # The handle and the guard.
    g.pipe([(0.165, -0.05, -0.05), (0.168, -0.082, -0.02), (0.172, -0.082, 0.07), (0.178, -0.05, 0.138), (0.178, 0.05, 0.138), (0.172, 0.082, 0.07), (0.168, 0.082, -0.02), (0.165, 0.05, -0.05)], 0.0125, "black", 8)
    g.hull([(0.2, y, 0.06) for y in (-0.03, 0.03)] + [(0.215, y, 0.06) for y in (-0.03, 0.03)] + [(0.228, y, 0.15) for y in (-0.066, 0.066)] + [(0.24, y, 0.15) for y in (-0.066, 0.066)] + [(0.246, y, 0.185) for y in (-0.05, 0.05)] + [(0.256, y, 0.182) for y in (-0.05, 0.05)], mat="black", bevel=0.004)
    # Cooling fins, the exhaust and the filler cap.
    for i in range(4):
        g.box((0.05, 0.104, 0.006), (0.0, 0, 0.022 + i * 0.012), mat="gunmetal", bevel=0)
    g.box((0.07, 0.03, 0.05), (0.13, 0.055, 0.0), mat="steel_dark")
    g.tube(0.013, 0.04, 0.004, (0.175, 0.062, 0.004), axis="x", mat="iron", seg=8)
    g.cyl(0.02, 0.014, (-0.02, 0.052, -0.004), axis="y", mat="black", seg=8, bevel=0.002)
    # The back handle.
    g.pipe([(-0.13, 0, 0.04), (-0.185, 0, 0.044), (-0.225, 0, 0.01), (-0.205, 0, -0.045), (-0.13, 0, -0.045)], 0.0145, "black", 8)
    collar(g, 0.29, LIGHT, mat="gunmetal", lip="steel", long=0.06)
    m.joint("socket", (0.275, 0, 0), on=g)
    m.joint("feed", (-0.05, -0.02, -0.058), on=g)
    m.joint("bolt", (0.06, 0, -0.062), on=g)


@model("arm_drill", ground=False)
def drill(m):
    # A power drill for giants: orange, slotted down its sides, with the side handle on and a chuck in front.
    shoulder(m, side="hatch", top="plate")
    g = m.part("gun", GUN)
    # The motor.
    g.lathe([(0, -0.16), (0.04, -0.16), (0.056, -0.148), (0.06, -0.12), (0.06, 0.1), (0, 0.1)], axis="x", mat="iron", seg=18)
    for (y, z, _), a in ring_of(10, 0.06):
        g.box((0.12, 0.014, 0.012), (-0.03, y, z), (a, 0, 0), mat="steel_dark", bevel=0)
    g.lathe([(0.05, -0.125), (0.066, -0.123), (0.066, -0.103), (0.05, -0.1)], axis="x", mat="orange", seg=18, bevel=0.003)
    # The casing.
    g.hull([(x, y, z) for x, w, low, high in ((0.075, 0.058, -0.07, 0.056), (0.155, 0.076, -0.09, 0.085)) for y in (-w, w) for z in (low, high)] + [(0.27, y, z) for y in (-0.07, 0.07) for z in (-0.086, 0.105)] + [(0.18, y, 0.122) for y in (-0.045, 0.045)] + [(0.26, y, 0.13) for y in (-0.04, 0.04)], mat="orange", bevel=0.012)
    g.hull([(x, y, z) for x in (0.255, 0.305) for y, z in ((-0.05, 0.128), (0.05, 0.128), (-0.078, 0.1), (0.078, 0.1), (-0.05, 0.112), (0.05, 0.112))], mat="orange", bevel=0.005)

    def flank(s):
        for i in range(4):
            g.box((0.013, 0.02, 0.09), (0.125 + i * 0.03, s * (0.069 + i * 0.0005), 0.01), (0, 12, 0), mat="black", bevel=0)
        g.box((0.13, 0.012, 0.022), (0.175, s * 0.073, -0.064), mat="dark", bevel=0.003)
        studs(g, [(0.25, s * 0.074, 0.07), (0.25, s * 0.074, -0.03)], 0.01, "y" if s > 0 else "-y")
    both(flank)
    # Its nose, down to the chuck.
    g.lathe([(0, 0.265), (0.076, 0.265), (0.072, 0.29), (0.062, 0.305), (0, 0.305)], axis="x", mat="steel_dark", seg=18, bevel=0.002)
    collar(g, 0.362, MEDIUM, mat="steel", lip="steel_dark", long=0.062)
    for (y, z, _), a in ring_of(8, MEDIUM * 0.98):
        g.box((0.03, 0.009, 0.006), (0.318, y, z), (a + 90, 0, 0), mat="dark", bevel=0)
    # The side handle.
    g.lathe([(0.05, 0.268), (0.083, 0.268), (0.083, 0.292), (0.05, 0.292)], axis="x", mat="black", seg=18, bevel=0.003)
    g.rod((0.28, -0.07, -0.02), (0.28, -0.115, -0.036), 0.012, mat="steel", seg=8)
    g.limb((0.28, -0.115, -0.036), (0.28, -0.19, -0.062), 0.019, mat="black", r2=0.022, seg=10)
    # The flex.
    g.pipe([(-0.15, 0, -0.01), (-0.2, 0.0, -0.02), (-0.225, 0.0, -0.06)], 0.012, "rubber", 7, 3)
    g.lathe([(0, -0.185), (0.018, -0.185), (0.026, -0.155), (0, -0.155)], (0, 0, -0.01), axis="x", mat="black", seg=10)
    g.box((0.16, 0.08, 0.022), (0.06, 0, -0.068), mat="steel_dark")
    m.joint("socket", (0.347, 0, 0), on=g)
    m.joint("feed", (-0.05, -0.02, -0.062), on=g)
    m.joint("bolt", (0.07, 0, -0.079), on=g)


@model("arm_harpoon", ground=False)
def harpoon(m):
    # A blue-green air bottle with a cream band, fed from a reel of rope behind.
    shoulder(m, side="none", top="plate", front="studs", planks=True)
    g = m.part("gun", GUN)
    g.box((0.23, 0.07, 0.045), (0.0, 0, -0.045), mat="wood_dark")
    g.box((0.05, 0.12, 0.12), (0.065, 0, -0.002), mat="wood_dark")
    # The reel.
    g.lathe([(0, -0.045), (0.05, -0.045)] + [(r, -0.045 + i * 0.015 + d) for i in range(6) for r, d in ((0.0525, 0.003), (0.0525, 0.012), (0.047, 0.015))] + [(0, 0.045)], (-0.06, 0, 0), axis="y", mat="rope", seg=14)

    def cheek(s):
        g.cyl(0.063, 0.012, (-0.06, s * 0.05, 0.0), axis="y", mat="steel_dark", seg=16, bevel=0.003)
        g.cyl(0.02, 0.012, (-0.06, s * 0.058, 0.0), axis="y", mat="brass", seg=8, bevel=0.002)
        if s < 0:
            studs(g, [(-0.06 + a, -0.057, b) for (a, b, _), _t in ring_of(4, 0.043)], 0.009, "-y")
    both(cheek)
    g.rod((-0.06, -0.06, 0), (-0.06, -0.085, 0), 0.007, mat="steel", seg=6)
    g.beam((-0.06, -0.085, 0), (-0.095, -0.085, -0.035), (0.012, 0.01), mat="steel")
    g.limb((-0.095, -0.085, -0.035), (-0.095, -0.112, -0.035), 0.01, mat="wood", seg=8)
    # The bottle.
    g.lathe([(0, 0.06), (0.03, 0.062), (0.055, 0.074), (0.068, 0.1), (0.068, 0.3), (0.062, 0.31), (0, 0.31)], axis="x", mat="teal", seg=20)
    g.lathe([(0.06, 0.13), (0.0725, 0.132), (0.0725, 0.172), (0.06, 0.174)], axis="x", mat="cream", seg=22)
    g.lathe([(0.06, 0.146), (0.0735, 0.147), (0.0735, 0.157), (0.06, 0.158)], axis="x", mat="red", seg=22)
    g.lathe([(0.06, 0.276), (0.073, 0.278), (0.073, 0.298), (0.06, 0.3)], axis="x", mat="steel_dark", seg=22, bevel=0.002)
    stud_ring(g, 0.3, 0.063, 8, 0.007)
    collar(g, 0.35, MEDIUM * 0.95, mat="steel_dark", lip="steel", long=0.05)
    # A gauge and a valve on top.
    g.cyl(0.014, 0.04, (0.205, 0, 0.078), mat="brass", seg=8, bevel=0.002)
    gauge(g, (0.214, 0, 0.108), 0.028, "x")
    g.cyl(0.012, 0.03, (0.25, 0, 0.078), mat="brass", seg=8, bevel=0)
    handwheel(g, (0.25, 0, 0.097), 0.02, "z")
    # The rope goes along the side, through two eyes.
    g.pipe([(-0.05, -0.02, 0.052), (0.02, -0.06, 0.05), (0.1, -0.09, 0.028), (0.2, -0.087, 0.004), (0.29, -0.087, 0.0), (0.335, -0.075, 0.0), (0.345, -0.045, 0.0)], 0.009, "rope", 6, 3)
    for x in (0.115, 0.262):
        g.tube(0.018, 0.012, 0.006, (x, -0.087, 0.024 if x < 0.2 else 0.001), axis="x", mat="steel", seg=8, bevel=0)
    g.box((0.14, 0.07, 0.03), (0.12, 0, -0.062), mat="wood_dark")
    m.joint("socket", (0.335, 0, 0), on=g)
    m.joint("feed", (-0.03, -0.02, -0.062), on=g)
    m.joint("bolt", (0.11, 0, -0.077), on=g)


@model("arm_pile_driver", ground=False)
def pile_driver(m):
    # A steam hammer lying down: a steel cylinder behind a red-edged plate, with a spring each side to pull it back.
    shoulder(m, side="cross", top="ridges", front="none", hose="rubber")
    g = m.part("gun", GUN)
    z = -0.022
    g.box((0.32, 0.15, 0.165), (-0.005, 0, z), mat="iron")
    for x in (-0.12, -0.06, 0.0):
        g.box((0.026, 0.166, 0.172), (x, 0, z - 0.002), mat="steel_dark")
    g.box((0.018, 0.168, 0.168), (0.05, 0, z), mat="red")

    def plate(x0, x1, half, mat, bevel):
        cut = half * 0.4
        g.slab([(half, cut - half), (half, half - cut), (half - cut, half), (cut - half, half), (-half, half - cut), (-half, cut - half), (cut - half, -half), (half - cut, -half)], x1 - x0, ((x0 + x1) / 2, 0, z + 0.014), plane="yz", mat=mat, bevel=bevel)
    plate(0.142, 0.172, 0.118, "iron", 0.006)
    plate(0.168, 0.182, 0.121, "red", 0.004)
    plate(0.178, 0.2, 0.108, "steel_dark", 0.005)
    # The cylinder.
    g.lathe([(0, 0.19), (0.078, 0.19), (0.078, 0.3), (0.086, 0.306), (0.086, 0.322), (0.078, 0.326), (0.078, 0.345), (0, 0.345)], (0, 0, z), axis="x", mat="steel", seg=22)
    g.lathe([(0.07, 0.27), (0.088, 0.272), (0.088, 0.296), (0.07, 0.298)], (0, 0, z), axis="x", mat="orange", seg=22, bevel=0.002)
    g.lathe([(0.07, 0.232), (0.083, 0.233), (0.083, 0.243), (0.07, 0.244)], (0, 0, z), axis="x", mat="dark", seg=22)
    collar(g, 0.405, HEAVY, z=z, mat="steel_dark", lip="chrome", long=0.065)
    # Springs.
    def spring(s):
        g.rod((0.19, s * 0.1, z + 0.05), (0.35, s * 0.1, z + 0.05), 0.01, mat="chrome", seg=8)
        g.coil((0.2, s * 0.1, z + 0.05), (0.325, s * 0.1, z + 0.05), 0.02, 4, 0.006, mat="yellow", seg=4)
        g.box((0.022, 0.05, 0.045), (0.334, s * 0.092, z + 0.045), mat="iron", bevel=0.005)
        g.cyl(0.015, 0.014, (0.35, s * 0.1, z + 0.05), axis="x", mat="steel", seg=6, bevel=0)
    both(spring)
    studs(g, [(0.2, y, z + 0.014 + h) for y, h in ((-0.085, -0.045), (0.085, -0.045), (-0.045, 0.088), (0.045, 0.088), (-0.05, -0.088), (0.05, -0.088))], 0.011, "x")
    # The steam chest on top and its pipes.
    g.limb((0.225, 0, z + 0.112), (0.29, 0, z + 0.112), 0.028, mat="red", seg=12)
    g.cyl(0.014, 0.04, (0.27, 0, z + 0.085), mat="brass", seg=8, bevel=0)
    g.cyl(0.012, 0.03, (0.245, 0, z + 0.145), mat="brass", seg=8, bevel=0.002)
    g.pipe([(0.12, -0.075, z + 0.0), (0.135, -0.13, z - 0.02), (0.21, -0.132, z - 0.03), (0.25, -0.08, z - 0.03)], 0.012, "rubber", 7)
    grille(g, (0.09, 0.09), 4, (-0.164, 0, z), (0, 0, 180), "steel_dark", "steel")
    g.box((0.2, 0.11, 0.03), (0.05, 0, z - 0.09), mat="steel_dark")
    m.joint("socket", (0.39, 0, z), on=g)
    m.joint("feed", (-0.09, -0.02, z - 0.085), on=g)
    m.joint("bolt", (0.06, 0, z - 0.105), on=g)


@model("arm_grabber", ground=False)
def grabber(m):
    # Four blue rams that squeeze down on a ribbed neck, with a turning plate at the wrist.
    shoulder(m, side="plate", top="ridges", front="vents")
    g = m.part("gun", GUN)
    g.box((0.12, 0.09, 0.09), (-0.08, 0, 0.0), mat="iron")
    g.box((0.1, 0.1, 0.03), (-0.08, 0, 0.0), mat="copper")
    g.lathe([(0, -0.03), (0.055, -0.03), (0.064, -0.02), (0.064, 0.006), (0.055, 0.014), (0, 0.014)], axis="x", mat="blue", seg=18)
    # The rams.
    for (y, z, _), a in ring_of(4, 1.0, 45):
        one, two = Vector((0.0, y * 0.05, z * 0.05)), Vector((0.2, y * 0.034, z * 0.034))
        way = two - one
        g.rod(one, one + way * 0.62, 0.0195, mat="blue", seg=12, bevel=0.002)
        g.rod(one + way * 0.58, one + way * 0.66, 0.0225, mat="slate", seg=12, bevel=0.002)
        g.rod(one + way * 0.6, two, 0.011, mat="chrome", seg=8)
        g.rod(one + way * 0.1, one + way * 0.16, 0.0225, mat="slate", seg=12, bevel=0.002)
    g.cyl(0.016, 0.22, (0.1, 0, 0), axis="x", mat="steel_dark", seg=8, bevel=0)
    # The neck.
    line = [(0, 0.185)]
    for i in range(4):
        line += [(0.036, 0.19 + i * 0.016), (0.05, 0.196 + i * 0.016), (0.05, 0.2 + i * 0.016)]
    g.lathe(line + [(0.036, 0.256), (0, 0.256)], axis="x", mat="steel", seg=16)
    wrist = g.part("wrist", (0.266, 0, 0))
    wrist.lathe([(0, -0.012), (0.066, -0.012), (0.07, -0.006), (0.07, 0.008), (0.064, 0.014), (0, 0.014)], axis="x", mat="steel", seg=20)
    stud_ring(wrist, 0.015, 0.056, 8, 0.0075, mat="steel_dark")
    for i in range(2):
        wrist.box((0.022, 0.02, 0.012), (0, 0, 0.07 if i else -0.07), mat="blue", bevel=0.003)
    wrist.sways("x", 28, 3.2)
    collar(g, 0.31, LIGHT * 0.95, mat="steel_dark", lip="steel", long=0.05)
    # Hoses to work them.
    g.pipe([(-0.08, 0.045, 0.012), (-0.05, 0.085, 0.01), (0.03, 0.092, 0.0), (0.08, 0.05, 0.02)], 0.009, "orange", 6)
    g.pipe([(-0.1, -0.045, -0.02), (-0.06, -0.08, -0.035), (0.02, -0.08, -0.06), (0.08, -0.04, -0.042)], 0.008, "red", 6)
    g.cyl(0.03, 0.024, (-0.15, 0, 0), axis="x", mat="steel_dark", seg=12)
    g.box((0.13, 0.06, 0.02), (0.0, 0, -0.063), mat="steel_dark")
    g.box((0.03, 0.05, 0.05), (-0.03, 0, -0.045), mat="steel_dark")
    m.joint("socket", (0.296, 0, 0), on=g)
    m.joint("feed", (-0.09, -0.02, -0.043), on=g)
    m.joint("bolt", (0.02, 0, -0.073), on=g)


@model("arm_wrecking_ball", ground=False)
def wrecking_ball(m):
    # A winch off a breakdown truck: a drum of cable between two iron plates, a crank, and a fairlead in front.
    shoulder(m, side="stripes", top="handle", front="none")
    g = m.part("gun", GUN)
    x, z, r = 0.262, -0.002, 0.118
    g.box((0.3, 0.13, 0.12), (0.0, 0, -0.01), mat="iron")
    both(lambda s: g.box((0.24, 0.02, 0.06), (0.06, s * 0.07, -0.015), mat="steel_dark"))
    both(lambda s: studs(g, [(q, s * 0.081, -0.015) for q in (-0.03, 0.03, 0.09)], 0.011, "y" if s > 0 else "-y"))
    # The plates: round behind, and running out to a nose in front.
    outline = [(x + math.cos(math.radians(t)) * r, z + math.sin(math.radians(t)) * r) for t in range(60, 301, 20)]
    outline += [(x + 0.12, z - 0.075), (x + 0.135, z - 0.05), (x + 0.135, z + 0.05), (x + 0.11, z + 0.07)]
    both(lambda s: g.slab(outline, 0.018, (0, s * 0.085, 0), plane="xz", mat="iron", bevel=0.004))
    line = [(0, -0.078)]
    for i in range(6):
        a = -0.078 + i * 0.026
        line += [(0.083, a), (0.096, a + 0.008), (0.096, a + 0.018)]
    g.lathe(line + [(0.084, 0.078), (0, 0.078)], (x, 0, z), axis="y", mat="steel", seg=16)

    def hub(s):
        axis = "y" if s > 0 else "-y"
        g.cyl(0.04, 0.026, (x, s * 0.098, z), axis="y", mat="steel_dark", seg=14)
        studs(g, [(x + a, s * 0.095, z + b) for (a, b, _), _t in ring_of(4, 0.094, 65)], 0.011, axis)
    both(hub)
    # The gear and the crank.
    g.gear(0.066, 0.016, 12, (x, -0.108, z), axis="y", mat="steel_dark", deep=0.012)
    g.gear(0.03, 0.02, 7, (x - 0.05, -0.108, z - 0.07), axis="y", mat="brass", deep=0.009)
    g.cyl(0.012, 0.05, (x, -0.125, z), axis="y", mat="steel", seg=8, bevel=0)
    g.beam((x, -0.138, z), (x - 0.07, -0.138, z - 0.045), (0.02, 0.014), mat="steel")
    g.limb((x - 0.07, -0.145, z - 0.045), (x - 0.07, -0.19, z - 0.045), 0.014, mat="wood", seg=8)
    # The nose, with rollers for the cable.
    g.box((0.035, 0.19, 0.12), (x + 0.13, 0, z), mat="iron")
    both(lambda s: g.cyl(0.013, 0.105, (x + 0.15, s * 0.082, z), mat="chrome", seg=10, bevel=0.002))
    collar(g, 0.44, HEAVY * 0.95, z=z, mat="iron", lip="steel", long=0.05)
    g.pipe([(x + 0.02, 0.02, z + 0.096), (x + 0.07, 0.01, z + 0.085), (x + 0.125, 0, z + 0.052)], 0.01, "steel_dark", 7, 3)
    g.cyl(0.05, 0.02, (-0.155, 0, -0.01), axis="x", mat="steel_dark", seg=14)
    g.box((0.2, 0.1, 0.03), (0.08, 0, -0.08), mat="steel_dark")
    m.joint("socket", (0.425, 0, z), on=g)
    m.joint("feed", (-0.08, -0.02, -0.068), on=g)
    m.joint("bolt", (0.1, 0, -0.095), on=g)


# ---- For the roof ----

@model("mount_roof", ground=False)
def mount_roof(m):
    # A short pintle: a bolted plate, a swivel, and a cradle for the gun to sit in.
    m.lathe([(0, 0), (0.1, 0), (0.1, 0.012), (0.09, 0.02), (0.06, 0.022), (0.052, 0.034), (0, 0.034)], mat="steel_dark", seg=22, bevel=0.002)
    studs(m, [(a, b, 0.021) for (a, b, _), _t in ring_of(6, 0.077)], 0.011)
    m.lathe([(0, 0.03), (0.046, 0.03), (0.046, 0.05), (0.036, 0.056), (0.03, 0.09), (0, 0.09)], mat="steel", seg=16, bevel=0.002)
    m.ring(0.04, 0.007, (0, 0, 0.054), mat="paint", seg=16, sides=6)
    # The cradle.
    m.box((0.056, 0.09, 0.03), (0, 0, 0.09), mat="steel_dark")
    both(lambda s: m.slab([(-0.03, 0.07), (0.03, 0.07), (0.052, 0.126), (-0.052, 0.126)], 0.014, (0, s * 0.045, 0), plane="xz", mat="paint"))
    both(lambda s: m.cyl(0.013, 0.016, (0, s * 0.054, 0.092), axis="y", mat="steel", seg=8, bevel=0.002))
    m.box((0.12, 0.1, 0.018), (0, 0, 0.121), mat="steel_dark")
    m.rod((-0.03, -0.03, 0.05), (-0.075, -0.05, 0.075), 0.007, mat="steel", seg=6)
    m.ball(0.013, (-0.078, -0.052, 0.077), mat="red", seg=8)
    m.joint("top", (0, 0, 0.13))
