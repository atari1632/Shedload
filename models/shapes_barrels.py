"""Everything that goes on the front of a weapon: barrels, lenses, nozzles and heads.

They all start at x 0, inside the weapon's collar, and run along X.
"""
import math

from kit import both, model, ring_of

LIGHT, MEDIUM, HEAVY = 0.035, 0.05, 0.075


def muzzle(m, r, long, wall, front, mat="steel_dark", y=0.0, z=0.0, deep=None, seg=None):
    """The open end of a barrel, with its front at `front`. The bore is black, and goes nearly all the way back, so
    whatever is behind has to stop there. If it's `deep` enough to go on through the back, whatever is behind has to be hollow."""
    deep = deep or long - 0.005
    bevel = min(wall * 0.24, 0.006)
    m.lathe([(0 if deep < long else r - wall * 0.5, -long), (r, -long), (r, 0), (r - wall, 0), (r - wall, -wall * 0.8)], (front, y, z), axis="x", mat=mat, seg=seg, bevel=bevel)
    m.lathe([(r - wall, -wall * 0.8), (r - wall, -deep - 0.003)], (front, y, z), axis="x", mat="black", seg=seg)
    # The far end is wider than the bore, so that its corners are buried and it's shaded as dark as can be.
    m.lathe([(r - wall * 0.6, -deep), (0, -deep)], (front, y, z), axis="x", mat="black", seg=seg)


def shaft(m, r, a, b, mat, r2=None, y=0.0, z=0.0, rows=None, seg=None):
    """A bar along X from `a` to `b`, with both its ends inside something else. A `cyl` would come out black: it's shaded
    at its corners only, and all of those are buried. This has more corners along its length."""
    r2 = r if r2 is None else r2
    rows = rows or max(3, round((b - a) / 0.03))
    m.lathe([(0, a)] + [(r + (r2 - r) * i / rows, a + (b - a) * i / rows) for i in range(rows + 1)] + [(0, b)], (0, y, z), axis="x", mat=mat, seg=seg)


def collar(m, r, long=0.05, mat="gunmetal", at=0.0):
    """What goes into the socket."""
    m.cyl(r, long, (at + long / 2, 0, 0), axis="x", mat=mat)


def band(m, x, r, wide=0.016, mat="steel", y=0.0, z=0.0, bevel=0.004):
    """A hoop round a barrel."""
    m.cyl(r, wide, (x, y, z), axis="x", mat=mat, bevel=bevel)


def around(count, r, x, start=0.0):
    """Points round the X axis: (x, y, z), and the way each faces."""
    return [((x, py, pz), (0, py / r, pz / r)) for (py, pz, _), _a in ring_of(count, r, start)]


def hole(m, at, way, r, rim="steel"):
    """A drilled hole, with a bright edge."""
    m.cyl(r * 1.45, 0.006, at, axis=way, mat=rim, seg=8, bevel=0)
    m.cyl(r, 0.010, at, axis=way, mat="black", seg=8, bevel=0)


def bowl(m, profile, mat, seg=None, at=(0, 0, 0)):
    """The inside of a horn. `profile` is (radius, x) from its mouth inwards."""
    m.lathe(profile, at, axis="x", mat=mat, seg=seg)


def eye(m, x, r, mat="glow_red", y=0.0, z=0.0, rim="steel", deep=0.5, seg=None):
    """A lens in a rim, bulging out in front, with a glint on it."""
    m.ring(r * 1.08, r * 0.2, (x, y, z), axis="x", mat=rim, sides=6)
    m.dome(r, (x - 0.002, y, z), mat=mat, squash=(1, 1, deep), axis="x", seg=seg or 16)
    m.ball(r * 0.17, (x + r * deep * 0.82, y - r * 0.34, z + r * 0.40), mat="glow_white", squash=(0.5, 1, 1), seg=6)


# ---- Light barrels ----

@model("barrel_carbine_barrel", ground=False)
def carbine_barrel(m):
    # Slim and plain, with a gas tube on top and a foresight.
    collar(m, 0.04, 0.05)
    shaft(m, 0.026, 0.03, 0.212, "steel")
    band(m, 0.066, 0.034, 0.014, "steel_dark")
    m.cyl(0.011, 0.1, (0.09, 0, 0.034), axis="x", mat="steel_dark", seg=8)
    m.box((0.03, 0.03, 0.05), (0.145, 0, 0.018), mat="gunmetal", bevel=0.005)
    muzzle(m, 0.036, 0.05, 0.013, 0.26, "steel_dark")
    m.box((0.024, 0.012, 0.036), (0.232, 0, 0.046), mat="gunmetal", bevel=0.003, taper=(0.4, 1), shift=(-0.005, 0))
    m.joint("muzzle", (0.26, 0, 0))


@model("barrel_snub_barrel", ground=False)
def snub_barrel(m):
    # Sawn off, not quite straight, with the bare metal showing.
    collar(m, 0.043, 0.055)
    shaft(m, 0.033, 0.04, 0.12, "steel_dark")
    band(m, 0.075, 0.039, 0.02, "steel")
    muzzle(m, 0.037, 0.05, 0.010, 0.166, "gunmetal")
    m.lathe([(0.026, -0.008), (0.041, -0.008), (0.041, 0.007), (0.026, 0.007), (0.026, -0.008)], (0.169, 0, 0), (0, -13, 5), axis="x", mat="chrome", bevel=0.002)
    m.joint("muzzle", (0.18, 0, 0))


@model("barrel_long_light_barrel", ground=False)
def long_light_barrel(m):
    # Thin, in three steps, with a slotted end.
    collar(m, 0.038, 0.05)
    shaft(m, 0.029, 0.04, 0.16, "steel_dark")
    shaft(m, 0.023, 0.13, 0.29, "steel")
    shaft(m, 0.018, 0.271, 0.363, "steel_dark")
    band(m, 0.16, 0.034, 0.018, "gunmetal")
    band(m, 0.275, 0.028, 0.016, "gunmetal")
    m.box((0.02, 0.01, 0.034), (0.275, 0, 0.036), mat="gunmetal", bevel=0.003, taper=(0.4, 1))
    muzzle(m, 0.029, 0.06, 0.010, 0.42, "steel")
    for x in (0.376, 0.396):
        for at, way in around(4, 0.0285, x, 45):
            m.cyl(0.008, 0.006, at, axis=way, mat="black", seg=6, bevel=0)
    m.joint("muzzle", (0.42, 0, 0))


@model("barrel_twin_light_barrel", ground=False)
def twin_light_barrel(m):
    pair(m, 0.026, 0.032, 0.28, "steel_dark", "steel")


def pair(m, r, apart, long, mat, end, straps=1, strap="gunmetal"):
    """Two barrels side by side, strapped together."""
    m.cyl(r * 1.45, 0.05, (0.025, 0, 0), axis="x", mat="gunmetal")
    yoke = [(math.cos(math.radians(a)) * r * 1.3 + s * apart, math.sin(math.radians(a)) * r * 1.3) for s, a0 in ((1, -90), (-1, 90)) for a in range(a0, a0 + 181, 30)]
    m.slab(yoke, 0.04, (0.055, 0, 0), plane="yz", mat="gunmetal", bevel=0.006)
    for i in range(straps):
        x = 0.075 + (long - 0.13) * (i + 1) / (straps + 1)
        m.slab([(y, z * 0.94) for y, z in yoke], 0.022, (x, 0, 0), plane="yz", mat=strap, bevel=0.004)
        m.rivets([(x, 0, r * 1.18)], r * 0.36)

    def one(s):
        shaft(m, r, 0.045, long - 0.053, mat, y=s * apart, rows=7)
        muzzle(m, r * 1.24, 0.055, r * 0.46, long, end, y=s * apart)
    both(one)
    m.joint("muzzle", (long, 0, 0))


@model("barrel_rotary_cluster", ground=False)
def rotary_cluster(m):
    # Three tubes in a cage, and the crank that turns them.
    m.cyl(0.05, 0.06, (0.03, 0, 0), axis="x", mat="gunmetal")
    m.beam((0.035, -0.04, 0), (0.035, -0.078, 0), (0.026, 0.026), mat="steel_dark")
    m.beam((0.035, -0.078, 0.008), (0.035, -0.078, -0.055), (0.014, 0.022), mat="steel")
    m.limb((0.035, -0.078, -0.05), (0.035, -0.115, -0.05), 0.012, mat="red")
    cluster = m.part("cluster")
    cluster.cyl(0.012, 0.2, (0.15, 0, 0), axis="x", mat="steel_dark", seg=8)
    for x, r in ((0.075, 0.056), (0.165, 0.054)):
        cluster.cyl(r, 0.02, (x, 0, 0), axis="x", mat="steel_dark", seg=18)
    cluster.cyl(0.056, 0.026, (0.232, 0, 0), axis="x", mat="gunmetal", seg=18)
    for (x, y, z), _way in around(3, 0.031, 0, 90):
        shaft(cluster, 0.0205, 0.07, 0.252, "steel", y=y, z=z, seg=12)
        muzzle(cluster, 0.0235, 0.03, 0.008, 0.28, "steel", y=y, z=z, seg=12)
    m.joint("muzzle", (0.28, 0, 0))


@model("barrel_drainpipe", ground=False)
def drainpipe(m):
    # A length of downpipe with its bend still in it, and half a bracket off the wall.
    collar(m, 0.045, 0.045)
    m.cyl(0.05, 0.03, (0.05, 0, 0), axis="x", mat="copper")
    m.pipe([(0.04, 0, 0), (0.09, 0, 0), (0.115, 0, -0.008), (0.15, 0, -0.037), (0.175, 0, -0.045), (0.22, 0, -0.045)], 0.040, mat="copper", seg=14, smooth=3)
    m.cyl(0.049, 0.026, (0.197, 0, -0.045), axis="x", mat="copper")
    muzzle(m, 0.045, 0.09, 0.008, 0.29, "copper", z=-0.045, deep=0.066)
    # The bracket, with its screws.
    m.cyl(0.0475, 0.022, (0.25, 0, -0.045), axis="x", mat="iron", bevel=0.003)
    m.box((0.022, 0.09, 0.012), (0.25, 0, 0.005), mat="iron", bevel=0.003)
    m.rivets([(0.25, -0.035, 0.011), (0.25, 0.035, 0.011)], 0.009, mat="brass")
    m.joint("muzzle", (0.29, 0, -0.045))


# ---- Medium barrels ----

@model("barrel_short_barrel", ground=False)
def short_barrel(m):
    # Stubby, with a copper band and a fat lip.
    collar(m, 0.06, 0.05)
    shaft(m, 0.047, 0.037, 0.137, "steel")
    band(m, 0.078, 0.054, 0.02, "copper")
    band(m, 0.108, 0.053, 0.014, "steel_dark")
    muzzle(m, 0.063, 0.065, 0.021, 0.2, "steel_dark")
    m.rivets([p for p, _ in around(1, 0.053, 0.078, 90)], 0.012)
    m.joint("muzzle", (0.2, 0, 0))


@model("barrel_long_barrel", ground=False)
def long_barrel(m):
    # Reaches right down the valley: a thick start, a sleeve half way and a heavy end.
    collar(m, 0.06, 0.05)
    shaft(m, 0.049, 0.035, 0.145, "steel_dark")
    shaft(m, 0.039, 0.09, 0.352, "steel")
    m.lathe([(0.036, 0), (0.052, 0.018), (0.052, 0.072), (0.036, 0.09)], (0.195, 0, 0), axis="x", mat="gunmetal", bevel=0.003)
    band(m, 0.15, 0.054, 0.016, "steel")
    band(m, 0.325, 0.045, 0.014, "steel_dark")
    muzzle(m, 0.052, 0.07, 0.018, 0.42, "steel_dark")
    band(m, 0.363, 0.056, 0.012, "steel")
    m.joint("muzzle", (0.42, 0, 0))


@model("barrel_twin_barrel", ground=False)
def twin_barrel(m):
    pair(m, 0.036, 0.044, 0.32, "steel", "steel_dark", straps=2)


@model("barrel_triple_barrel", ground=False)
def triple_barrel(m):
    # Two underneath and one on top.
    m.cyl(0.062, 0.05, (0.025, 0, 0), axis="x", mat="gunmetal")
    spots = [(-0.041, -0.024), (0.041, -0.024), (0, 0.046)]
    for x, wide, grow, mat in ((0.06, 0.04, 1.28, "gunmetal"), (0.185, 0.024, 1.18, "steel_dark")):
        m.hull([(x + s * wide / 2, y + math.cos(math.radians(a)) * 0.034 * grow, z + math.sin(math.radians(a)) * 0.034 * grow) for y, z in spots for a in range(0, 360, 30) for s in (-1, 1)], mat=mat, bevel=0.005)
    for y, z in spots:
        shaft(m, 0.033, 0.04, 0.268, "steel", y=y, z=z)
        muzzle(m, 0.040, 0.055, 0.015, 0.32, "steel_dark", y=y, z=z)
    m.joint("muzzle", (0.32, 0, 0))


@model("barrel_ported_barrel", ground=False)
def ported_barrel(m):
    # A jacket full of holes.
    collar(m, 0.06, 0.05)
    shaft(m, 0.046, 0.04, 0.292, "steel")
    for i in range(5):
        for at, way in around(6, 0.0455, 0.085 + i * 0.043, 30 * (i % 2)):
            hole(m, at, way, 0.012, "steel_dark")
    muzzle(m, 0.054, 0.05, 0.018, 0.34, "steel_dark")
    band(m, 0.057, 0.055, 0.014, "steel_dark")
    m.joint("muzzle", (0.34, 0, 0))


@model("barrel_choked_barrel", ground=False)
def choked_barrel(m):
    # Fat, and squeezed in at the end, with a ring to turn.
    collar(m, 0.062, 0.05)
    shaft(m, 0.052, 0.04, 0.2, "steel")
    band(m, 0.075, 0.058, 0.018, "steel_dark")
    m.gear(0.064, 0.036, 16, (0.185, 0, 0), axis="x", mat="brass", deep=0.007)
    m.lathe([(0.053, 0), (0.053, 0.012), (0.034, 0.072), (0.034, 0.08)], (0.2, 0, 0), axis="x", mat="steel_dark", bevel=0.003)
    muzzle(m, 0.037, 0.03, 0.012, 0.3, "steel", deep=0.027)
    m.joint("muzzle", (0.3, 0, 0))


@model("barrel_flared_bell", ground=False)
def flared_bell(m):
    # The big end of a tuba.
    collar(m, 0.046, 0.05)
    m.cyl(0.033, 0.06, (0.07, 0, 0), axis="x", mat="steel_dark")
    m.lathe([(0.030, 0.0), (0.033, 0.07), (0.042, 0.13), (0.06, 0.18), (0.088, 0.215), (0.122, 0.235)], (0.085, 0, 0), axis="x", mat="brass", seg=24)
    bowl(m, [(0.120, 0.234), (0.085, 0.212), (0.056, 0.176)], "copper", 24, (0.085, 0, 0))
    bowl(m, [(0.056, 0.176), (0.038, 0.13), (0.028, 0.07), (0, 0.07)], "dark", 24, (0.085, 0, 0))
    m.ring(0.121, 0.008, (0.32, 0, 0), axis="x", mat="gold", seg=24, sides=6)
    band(m, 0.1, 0.039, 0.02, "brass")
    band(m, 0.165, 0.042, 0.014, "gold")
    m.joint("muzzle", (0.32, 0, 0))


@model("barrel_bent_barrel", ground=False)
def bent_barrel(m):
    # An elbow. It points outwards, round the corner.
    collar(m, 0.06, 0.05)
    m.cyl(0.056, 0.03, (0.07, 0, 0), axis="x", mat="steel")
    m.pipe([(0.05, 0, 0), (0.1, 0, 0), (0.15, -0.012, 0), (0.183, -0.045, 0), (0.195, -0.095, 0), (0.195, -0.12, 0)], 0.044, mat="steel_dark", seg=14, smooth=4)
    m.ring(0.045, 0.007, (0.157, -0.017, 0), axis=(1, -0.55, 0), mat="steel", sides=6)
    m.ring(0.045, 0.007, (0.182, -0.045, 0), axis=(0.55, -1, 0), mat="steel", sides=6)
    m.cyl(0.056, 0.024, (0.195, -0.105, 0), axis="-y", mat="steel")
    m.tube(0.058, 0.05, 0.016, (0.195, -0.142, 0), axis="-y", mat="steel_dark", inside="black")
    m.joint("muzzle", (0.195, -0.167, 0), (0, 0, -90))


# ---- Heavy barrels ----

@model("barrel_siege_barrel", ground=False)
def siege_barrel(m):
    # As thick as a bin, with iron hoops round it.
    collar(m, 0.09, 0.05)
    shaft(m, 0.076, 0.03, 0.267, "iron", r2=0.071)
    for x, r in ((0.085, 0.086), (0.155, 0.084), (0.225, 0.082)):
        band(m, x, r, 0.028, "copper", bevel=0.006)
        m.rivets([p for p, _ in around(1, r, x, 90)], 0.012)
        m.rivets([(x, -r * 0.985, 0)], 0.012, "-y")
    muzzle(m, 0.092, 0.075, 0.032, 0.34, "steel_dark")
    band(m, 0.29, 0.096, 0.02, "iron")
    m.joint("muzzle", (0.34, 0, 0))


@model("barrel_stub_barrel", ground=False)
def stub_barrel(m):
    # Nearly all muzzle.
    m.cyl(0.088, 0.014, (0.007, 0, 0), axis="x", mat="gunmetal")
    m.lathe([(0.088, 0), (0.088, 0.045), (0.076, 0.048), (0.076, 0.085)], (0.007, 0, 0), axis="x", mat="gunmetal", bevel=0.003, seg=22)
    band(m, 0.063, 0.086, 0.018, "copper", bevel=0.005)
    muzzle(m, 0.095, 0.068, 0.030, 0.14, "steel_dark", seg=22, deep=0.122)
    band(m, 0.1, 0.0985, 0.02, "steel")
    for (x, y, z), way in around(4, 0.0975, 0.1, 45):
        m.bolt(0.013, 0.014, (x, y, z), way, "steel_dark")
    m.joint("muzzle", (0.14, 0, 0))


@model("barrel_extra_long_barrel", ground=False)
def extra_long_barrel(m):
    # Held up by a cable, over a mast.
    collar(m, 0.088, 0.05)
    shaft(m, 0.072, 0.035, 0.205, "steel_dark")
    shaft(m, 0.060, 0.19, 0.37, "steel")
    shaft(m, 0.050, 0.345, 0.482, "steel_dark")
    band(m, 0.2, 0.080, 0.028, "steel")
    band(m, 0.36, 0.067, 0.026, "steel_dark")
    muzzle(m, 0.068, 0.08, 0.025, 0.56, "steel")
    band(m, 0.495, 0.073, 0.018, "gunmetal")
    # The mast and its cable.
    m.beam((0.2, 0, 0.06), (0.2, 0, 0.142), (0.026, 0.026), mat="yellow", taper=(0.75, 0.75))
    m.cyl(0.017, 0.03, (0.2, 0, 0.143), axis="y", mat="steel_dark", seg=12)
    m.pipe([(0.035, 0, 0.082), (0.09, 0, 0.1073), (0.145, 0, 0.1327), (0.2, 0, 0.158), (0.27, 0, 0.1357), (0.34, 0, 0.1133), (0.41, 0, 0.091), (0.482, 0, 0.068)], 0.0075, mat="chrome", seg=6, smooth=1)
    for x, z in ((0.035, 0.085), (0.482, 0.07)):
        m.box((0.034, 0.024, 0.024), (x, 0, z), mat="yellow", bevel=0.004)
    m.joint("muzzle", (0.56, 0, 0))


@model("barrel_twin_heavy_barrel", ground=False)
def twin_heavy_barrel(m):
    # There's no good reason for this.
    r, apart = 0.062, 0.071
    m.cyl(0.09, 0.05, (0.025, 0, 0), axis="x", mat="gunmetal")
    m.box((0.055, 0.27, 0.13), (0.065, 0, 0), mat="gunmetal", bevel=0.018)
    m.rivets([(0.065, y, 0.064) for y in (-0.1, 0, 0.1)], 0.013)
    m.box((0.036, 0.2, 0.09), (0.235, 0, 0), mat="steel_dark", bevel=0.01)

    def one(s):
        shaft(m, r, 0.069, 0.302, "iron", y=s * apart, rows=8)
        band(m, 0.145, r * 1.12, 0.022, "copper", s * apart)
        band(m, 0.235, r * 1.12, 0.03, "steel", s * apart)
        muzzle(m, r * 1.17, 0.08, 0.026, 0.38, "steel_dark", y=s * apart, z=0)
    both(one)
    m.joint("muzzle", (0.38, 0, 0))


@model("barrel_fluted_barrel", ground=False)
def fluted_barrel(m):
    # Deep grooves all the way down.
    collar(m, 0.088, 0.05)
    band(m, 0.06, 0.08, 0.03, "steel_dark")
    m.cyl(0.059, 0.207, (0.163, 0, 0), axis="x", mat="black", seg=18, bevel=0)
    m.gear(0.076, 0.189, 9, (0.17, 0, 0), axis="x", mat="steel", deep=0.020)
    muzzle(m, 0.086, 0.075, 0.03, 0.34, "steel_dark")
    band(m, 0.282, 0.090, 0.018, "steel")
    m.joint("muzzle", (0.34, 0, 0))


# ---- Lenses ----

@model("barrel_plain_lens", ground=False)
def plain_lens(m):
    collar(m, 0.045, 0.04)
    m.cyl(0.052, 0.07, (0.07, 0, 0), axis="x", mat="steel_dark", r2=0.058)
    band(m, 0.055, 0.058, 0.012, "steel")
    m.tube(0.064, 0.034, 0.010, (0.118, 0, 0), axis="x", mat="gunmetal")
    eye(m, 0.124, 0.047, rim="steel_dark")
    m.joint("muzzle", (0.15, 0, 0))


@model("barrel_long_focus", ground=False)
def long_focus(m):
    # A brass telescope with a lighthouse's ridged glass in the end of it.
    collar(m, 0.045, 0.04)
    shaft(m, 0.036, 0.03, 0.09, "brass")
    band(m, 0.08, 0.043, 0.014, "gold")
    shaft(m, 0.047, 0.08, 0.15, "steel_dark")
    band(m, 0.14, 0.055, 0.014, "gold")
    shaft(m, 0.058, 0.14, 0.21, "brass", r2=0.066)
    m.ring(0.064, 0.012, (0.21, 0, 0), axis="x", mat="gold", sides=6)
    # The glass goes in steps.
    m.lathe([(0.058, 0), (0.058, 0.004), (0.045, 0.014), (0.045, 0.008), (0.031, 0.02), (0.031, 0.014), (0.02, 0.02), (0, 0.02)], (0.206, 0, 0), axis="x", mat="glass", seg=20)
    m.dome(0.019, (0.224, 0, 0), mat="glow_red", squash=(1, 1, 0.8), axis="x")
    m.joint("muzzle", (0.235, 0, 0))


@model("barrel_wide_focus", ground=False)
def wide_focus(m):
    # A shallow dish of blue glass, wider than anything behind it.
    collar(m, 0.045, 0.04)
    m.cyl(0.04, 0.05, (0.055, 0, 0), axis="x", mat="steel_dark")
    m.lathe([(0.036, 0), (0.05, 0.02), (0.104, 0.068), (0.108, 0.078)], (0.062, 0, 0), axis="x", mat="gunmetal", seg=22, bevel=0.003)
    for (x, y, z), way in around(6, 0.066, 0.094, 30):
        m.beam((0.066, y * 0.55, z * 0.55), (0.133, y * 1.55, z * 1.55), (0.010, 0.02), mat="steel", bevel=0.002)
    m.dome(0.1, (0.134, 0, 0), mat="glass", squash=(1, 1, 0.3), axis="x", seg=20)
    m.ring(0.104, 0.011, (0.138, 0, 0), axis="x", mat="steel", sides=6, seg=24)
    m.ball(0.013, (0.156, -0.032, 0.045), mat="glow_white", squash=(0.4, 1.3, 1), seg=8)
    m.joint("muzzle", (0.165, 0, 0))


@model("barrel_splitter_prism", ground=False)
def splitter_prism(m):
    # A real prism, three-sided and as big as they come, with a red eye at each end and one in front.
    collar(m, 0.045, 0.04)
    m.cyl(0.045, 0.045, (0.055, 0, 0), axis="x", mat="steel_dark")
    m.box((0.03, 0.085, 0.09), (0.077, 0, -0.005), mat="gunmetal", bevel=0.008)
    side = [(0.068, -0.056), (0.198, -0.056), (0.133, 0.066)]
    middle = (0.133, -0.0153)
    m.slab([(middle[0] + (x - middle[0]) * 0.94, middle[1] + (z - middle[1]) * 0.94) for x, z in side], 0.112, plane="xz", mat="glass", bevel=0.006)
    m.slab([(middle[0] + (x - middle[0]) * 0.72, middle[1] + (z - middle[1]) * 0.72) for x, z in side], 0.119, plane="xz", mat="glass", bevel=0)
    for way in (1, -1):
        m.hull([(0.133 + way * (across + out), y, up) for across, up in ((0.0115, 0.0445), (0.0555, -0.038)) for y in (-0.044, 0.044) for out in (-0.012, 0.0005)], mat="glass", bevel=0)
    m.box((0.15, 0.13, 0.014), (0.133, 0, -0.06), mat="gunmetal", bevel=0.004)

    def end(s):
        for (x0, z0), (x1, z1) in zip(side, side[1:] + side[:1]):
            m.beam((x0, s * 0.057, z0), (x1, s * 0.057, z1), (0.016, 0.016), mat="steel_dark", bevel=0.003)
        for x, z in side:
            m.cyl(0.0115, 0.022, (x, s * 0.057, z), axis="y", mat="steel", seg=8)
        m.cyl(0.027, 0.014, (0.133, s * 0.06, -0.018), axis="y", mat="steel_dark", seg=14)
        m.dome(0.020, (0.133, s * 0.066, -0.018), mat="glow_red", squash=(1, 1, 0.6), axis="y" if s > 0 else "-y")
    both(end)
    # The light comes out of its front in colours.
    for i, mat in enumerate(("glow_orange", "glow_amber", "glow_green", "glow_violet")):
        y = (i - 1.5) * 0.0165
        m.beam((0.1475, y * 0.8, 0.042), (0.179, y * 1.5, -0.0175), (0.0135, 0.004), mat=mat, bevel=0, taper=(1.7, 1))
    m.cyl(0.024, 0.03, (0.19, 0, -0.034), axis="x", mat="steel_dark", seg=14)
    m.dome(0.019, (0.204, 0, -0.034), mat="glow_red", squash=(1, 1, 0.7), axis="x")
    m.joint("muzzle", (0.215, 0, -0.034))


@model("barrel_twin_emitter", ground=False)
def twin_emitter(m):
    # Two lamps on a bracket.
    collar(m, 0.045, 0.04)
    m.box((0.045, 0.15, 0.06), (0.055, 0, 0), mat="gunmetal", bevel=0.012)
    m.box((0.03, 0.06, 0.085), (0.06, 0, 0), mat="steel_dark")
    m.rivets([(0.06, 0, 0.042)], 0.012)

    def one(s):
        m.cyl(0.036, 0.09, (0.11, s * 0.047, 0), axis="x", mat="steel_dark")
        band(m, 0.105, 0.041, 0.012, "steel", s * 0.047)
        band(m, 0.125, 0.041, 0.012, "steel", s * 0.047)
        eye(m, 0.156, 0.033, y=s * 0.047, rim="gunmetal", deep=0.6)
    both(one)
    m.joint("muzzle", (0.18, 0, 0))


@model("barrel_mirror_head", ground=False)
def mirror_head(m):
    # A shaving mirror on a yoke, with the beam coming through the middle of it.
    collar(m, 0.045, 0.04)
    shaft(m, 0.034, 0.03, 0.09, "steel_dark")
    band(m, 0.082, 0.042, 0.018, "copper")
    both(lambda s: m.pipe([(0.08, s * 0.02, 0), (0.095, s * 0.075, 0), (0.12, s * 0.1, 0), (0.15, s * 0.1, 0)], 0.011, mat="copper", seg=8, smooth=3))
    both(lambda s: m.cyl(0.017, 0.022, (0.148, s * 0.1, 0), axis="y", mat="brass", seg=10))
    tilt = (0, -14, 0)
    m.cyl(0.085, 0.016, (0.138, 0, 0), tilt, axis="x", mat="copper", seg=24)
    m.ring(0.085, 0.012, (0.145, 0, 0.002), tilt, axis="x", mat="copper", seg=24, sides=6)
    m.dome(0.08, (0.143, 0, 0.001), tilt, mat="chrome", squash=(1, 1, 0.13), axis="x", seg=24)
    m.cyl(0.022, 0.02, (0.152, 0, 0.002), tilt, axis="x", mat="dark", seg=14)
    m.dome(0.016, (0.161, 0, 0.004), tilt, mat="glow_red", squash=(1, 1, 0.8), axis="x")
    m.joint("muzzle", (0.175, 0, 0))


@model("barrel_ring_coil", ground=False)
def ring_coil(m):
    # Copper rings on a core, with a spark on the end.
    collar(m, 0.045, 0.04)
    m.cyl(0.03, 0.13, (0.09, 0, 0), axis="x", mat="dark")
    for i, r in enumerate((0.05, 0.054, 0.054, 0.05)):
        m.ring(r, 0.0145, (0.058 + i * 0.029, 0, 0), axis="x", mat="copper", sides=8, seg=20)
    m.cyl(0.04, 0.016, (0.162, 0, 0), axis="x", mat="steel_dark")
    m.ball(0.034, (0.176, 0, 0), mat="glow_cyan", seg=14)
    for (x, y, z), way in around(4, 0.038, 0.172, 45):
        m.limb((0.158, y * 0.95, z * 0.95), (0.19, y * 0.95, z * 0.95), 0.008, mat="copper")
    m.joint("muzzle", (0.205, 0, 0))


@model("barrel_fork", ground=False)
def fork(m):
    # A garden fork, with copper wound round its handle.
    collar(m, 0.045, 0.04)
    m.cyl(0.025, 0.08, (0.07, 0, 0), axis="x", mat="wood")
    m.coil((0.045, 0, 0), (0.092, 0, 0), 0.027, 4, 0.007, mat="copper", seg=5)
    m.cyl(0.031, 0.04, (0.115, 0, 0), axis="x", mat="steel_dark", r2=0.022)
    m.pipe([(0.17, -0.078, 0), (0.148, -0.07, 0), (0.138, -0.03, 0), (0.138, 0.03, 0), (0.148, 0.07, 0), (0.17, 0.078, 0)], 0.014, mat="steel", seg=8, smooth=3)
    for y in (-0.078, -0.026, 0.026, 0.078):
        m.limb((0.145 if abs(y) < 0.05 else 0.165, y, 0), (0.262, y, 0.006), 0.013, mat="steel", r2=0.0085, seg=8)
        m.cyl(0.0135, 0.062, (0.275, y, 0.007), axis="x", mat="glow_cyan", r2=0.001, seg=8, bevel=0)
    m.joint("muzzle", (0.305, 0, 0))


@model("barrel_cooled_lens", ground=False)
def cooled_lens(m):
    # It has its own little fridge on top.
    collar(m, 0.045, 0.04)
    shaft(m, 0.05, 0.03, 0.15, "slate")
    for x in (0.056, 0.076, 0.096):
        band(m, x, 0.064, 0.009, "steel", bevel=0.002)
    m.box((0.085, 0.066, 0.052), (0.082, 0, 0.076), mat="white", bevel=0.009)
    m.box((0.05, 0.006, 0.034), (0.074, -0.033, 0.078), mat="teal", bevel=0.002)
    m.box((0.008, 0.012, 0.03), (0.111, -0.035, 0.078), mat="chrome", bevel=0.002)
    m.pipe([(0.12, -0.02, 0.08), (0.142, -0.03, 0.078), (0.146, -0.052, 0.045), (0.14, -0.06, 0.0)], 0.0085, mat="copper", seg=7, smooth=3)
    m.tube(0.064, 0.036, 0.010, (0.15, 0, 0), axis="x", mat="slate")
    eye(m, 0.158, 0.047, rim="white")
    m.joint("muzzle", (0.185, 0, 0))


@model("barrel_cracked_lens", ground=False)
def cracked_lens(m):
    # Glass that's had a knock, held in with tape, and too bright behind the cracks.
    collar(m, 0.045, 0.04)
    m.cyl(0.054, 0.08, (0.075, 0, 0), axis="x", mat="copper", r2=0.06)
    m.cyl(0.061, 0.026, (0.074, 0, 0), (0, 0, 5), axis="x", mat="cream", bevel=0.002)
    m.box((0.03, 0.004, 0.03), (0.078, -0.06, -0.006), (0, 25, 0), mat="cream", bevel=0.001)
    m.tube(0.07, 0.034, 0.011, (0.125, 0, 0), axis="x", mat="copper", bevel=0.004)
    m.cyl(0.06, 0.016, (0.134, 0, 0), axis="x", mat="glass", seg=20, bevel=0.003)
    # The cracks run out from where it was hit.
    hit = (-0.012, 0.012)
    m.cyl(0.013, 0.006, (0.1425, *hit), axis="x", mat="glow_orange", seg=7, bevel=0)
    for a, far in ((15, 0.066), (75, 0.046), (128, 0.05), (190, 0.044), (245, 0.062), (305, 0.07)):
        y, z = hit[0] + math.cos(math.radians(a)) * far * 0.55, hit[1] + math.sin(math.radians(a)) * far * 0.55
        y2, z2 = hit[0] + math.cos(math.radians(a + 13)) * far, hit[1] + math.sin(math.radians(a + 13)) * far
        out = math.hypot(y2, z2)
        if out > 0.056:
            y2, z2 = y2 * 0.056 / out, z2 * 0.056 / out
        m.beam((0.1425, *hit), (0.1425, y, z), (0.0075, 0.0045), mat="glow_orange", bevel=0)
        m.beam((0.1425, y, z), (0.1425, y2, z2), (0.0055, 0.0045), mat="glow_orange", bevel=0)
    m.joint("muzzle", (0.15, 0, 0))


# ---- Nozzles ----

@model("barrel_fan_nozzle", ground=False)
def fan_nozzle(m):
    # Flat and wide, with a slit along the front.
    collar(m, 0.042, 0.045)
    shaft(m, 0.028, 0.035, 0.085, "steel_dark")
    m.bolt(0.04, 0.024, (0.078, 0, 0), "x", "brass")
    ends = [(0.085, 0.026, 0.026), (0.12, 0.051, 0.024), (0.155, 0.077, 0.022), (0.195, 0.105, 0.02)]
    for (x0, y0, z0), (x1, y1, z1) in zip(ends, ends[1:]):
        m.hull([(x0, y * y0, z * z0) for y in (-1, 1) for z in (-1, 1)] + [(x1, y * y1, z * z1) for y in (-1, 1) for z in (-1, 1)], mat="brass", bevel=0)
    for y in (-0.05, 0, 0.05):
        m.beam((0.105, y * 0.45, 0.021), (0.188, y * 1.3, 0.019), (0.012, 0.01), mat="gold", bevel=0.003)
    m.box((0.03, 0.225, 0.052), (0.2, 0, 0), mat="steel_dark", bevel=0.008)
    m.box((0.012, 0.19, 0.022), (0.212, 0, 0), mat="black", bevel=0)
    m.joint("muzzle", (0.22, 0, 0))


@model("barrel_jet_nozzle", ground=False)
def jet_nozzle(m):
    # A long point with a tiny hole in it.
    collar(m, 0.045, 0.045)
    m.bolt(0.048, 0.026, (0.06, 0, 0), "x", "brass")
    m.lathe([(0.04, 0), (0.038, 0.02), (0.018, 0.1), (0.016, 0.11)], (0.07, 0, 0), axis="x", mat="steel")
    band(m, 0.105, 0.036, 0.012, "steel_dark")
    m.tube(0.021, 0.036, 0.0085, (0.19, 0, 0), axis="x", mat="brass", r2=0.019, seg=12)
    m.joint("muzzle", (0.21, 0, 0))


@model("barrel_fogger", ground=False)
def fogger(m):
    # A ball full of little holes, like the end of a watering can.
    collar(m, 0.042, 0.045)
    shaft(m, 0.024, 0.035, 0.115, "brass")
    m.bolt(0.036, 0.022, (0.07, 0, 0), "x", "brass")
    m.ball(0.066, (0.155, 0, 0), mat="steel")
    m.ring(0.067, 0.008, (0.15, 0, 0), axis="x", mat="steel_dark", sides=6)
    c = 0.155
    m.cyl(0.0095, 0.006, (c + 0.065, 0, 0), axis="x", mat="black", seg=7, bevel=0)
    for count, up, start in ((6, 58, 0), (10, 29, 18)):
        a = math.radians(up)
        for (y, z, _), _a in ring_of(count, math.cos(a), start):
            way = (math.sin(a), y, z)
            m.cyl(0.0095, 0.006, tuple(p + w * 0.0645 for p, w in zip((c, 0, 0), way)), axis=way, mat="black", seg=7, bevel=0)
    m.joint("muzzle", (0.225, 0, 0))


@model("barrel_dripper", ground=False)
def dripper(m):
    # A garden tap that nobody has turned off properly.
    collar(m, 0.042, 0.04)
    shaft(m, 0.026, 0.03, 0.12, "copper")
    m.bolt(0.036, 0.02, (0.055, 0, 0), "x", "brass")
    m.ball(0.036, (0.105, 0, 0), mat="copper", seg=14)
    m.pipe([(0.1, 0, 0), (0.14, 0, 0.002), (0.166, 0, -0.012), (0.174, 0, -0.045)], 0.025, mat="copper", seg=10, smooth=4)
    m.tube(0.031, 0.026, 0.009, (0.174, 0, -0.054), axis="-z", mat="brass")
    # The handle.
    m.cyl(0.013, 0.05, (0.105, 0, 0.045), mat="brass", seg=10)
    m.limb((0.105, -0.042, 0.072), (0.105, 0.042, 0.072), 0.0125, mat="red")
    m.limb((0.063, 0, 0.072), (0.147, 0, 0.072), 0.0125, mat="red")
    m.dome(0.013, (0.105, 0, 0.08), mat="brass")
    # The drip.
    m.lathe([(0, 0), (0.0145, 0.005), (0.021, 0.018), (0.0185, 0.033), (0.010, 0.05), (0.0045, 0.068), (0.004, 0.085)], (0.174, 0, -0.139), mat="oil", seg=12)
    m.ball(0.0045, (0.183, -0.0155, -0.116), mat="glow_white", seg=6)
    m.joint("muzzle", (0.174, 0, -0.07))


@model("barrel_twin_nozzle", ground=False)
def twin_nozzle(m):
    # Off a fire engine: polished brass, red bands and a lever.
    collar(m, 0.045, 0.045)
    m.cyl(0.036, 0.04, (0.06, 0, 0), axis="x", mat="brass")
    m.box((0.05, 0.13, 0.058), (0.095, 0, 0), mat="brass", bevel=0.016)
    m.rod((0.095, 0, 0.02), (0.095, 0, 0.055), 0.012, mat="steel_dark")
    m.limb((0.095, 0, 0.055), (0.045, 0, 0.082), 0.010, mat="red")

    def one(s):
        y = s * 0.042
        m.cyl(0.033, 0.03, (0.125, y, 0), axis="x", mat="red")
        m.lathe([(0.030, 0), (0.028, 0.02), (0.019, 0.08), (0.019, 0.09)], (0.135, y, 0), axis="x", mat="brass")
        m.tube(0.027, 0.028, 0.0095, (0.226, y, 0), axis="x", mat="gold")
    both(one)
    m.joint("muzzle", (0.24, 0, 0))


@model("barrel_long_lance", ground=False)
def long_lance(m):
    # A long thin pipe with a grip, a feed beside it, and a tip.
    collar(m, 0.042, 0.045)
    m.cyl(0.029, 0.09, (0.085, 0, 0), axis="x", mat="rubber")
    for x in (0.06, 0.082, 0.104):
        band(m, x, 0.033, 0.010, "rubber", bevel=0.003)
    shaft(m, 0.0165, 0.12, 0.41, "copper")
    m.pipe([(0.11, 0, 0.018), (0.15, 0, 0.036), (0.19, 0, 0.038), (0.33, 0, 0.038), (0.365, 0, 0.03), (0.385, 0, 0.008)], 0.0095, mat="steel", seg=7, smooth=2)
    for x in (0.19, 0.31):
        m.box((0.02, 0.036, 0.066), (x, 0, 0.017), mat="steel_dark", bevel=0.005)
    m.bolt(0.029, 0.03, (0.39, 0, 0), "x", "brass")
    m.lathe([(0.024, 0), (0.032, 0.012), (0.018, 0.045)], (0.4, 0, 0), axis="x", mat="brass", bevel=0.002)
    m.tube(0.023, 0.026, 0.009, (0.45, 0, 0), axis="x", mat="gold", seg=12)
    m.joint("muzzle", (0.463, 0, 0))


@model("barrel_sprinkler", ground=False)
def sprinkler(m):
    # A lawn sprinkler with four bent arms, turning slowly.
    collar(m, 0.042, 0.045)
    shaft(m, 0.022, 0.035, 0.155, "copper")
    m.bolt(0.034, 0.02, (0.06, 0, 0), "x", "brass")
    band(m, 0.13, 0.031, 0.02, "steel_dark")
    head = m.part("head", (0.165, 0, 0))
    head.spins("x", 0.35)
    head.cyl(0.034, 0.045, (0, 0, 0), axis="x", mat="brass")
    head.dome(0.026, (0.02, 0, 0), mat="gold", axis="x")
    for a in range(4):
        c, s = math.cos(math.pi / 2 * a), math.sin(math.pi / 2 * a)

        def spot(out, side, x=0.0):
            return (x, out * c - side * s, out * s + side * c)
        head.pipe([spot(0.02, 0), spot(0.07, 0, 0.002), spot(0.098, 0.01, 0.006), spot(0.108, 0.036, 0.012)], 0.0165, mat="brass", seg=8, smooth=3)
        head.tube(0.023, 0.03, 0.007, spot(0.109, 0.044, 0.014), axis=tuple(b - a for a, b in zip(spot(0.104, 0.02, 0.008), spot(0.108, 0.036, 0.013))), mat="steel_dark", seg=10)
    m.joint("muzzle", (0.215, 0, 0))


@model("barrel_high_pressure_nozzle", ground=False)
def high_pressure_nozzle(m):
    # A valve with a red wheel, a gauge near the top of its dial, and a fat brass end.
    collar(m, 0.05, 0.045)
    shaft(m, 0.036, 0.04, 0.14, "steel_dark")
    band(m, 0.06, 0.05, 0.014, "steel")
    band(m, 0.13, 0.05, 0.014, "steel")
    m.cyl(0.013, 0.04, (0.096, 0, 0.05), mat="brass", seg=10)
    m.ring(0.036, 0.0085, (0.096, 0, 0.074), mat="red", seg=16, sides=6)
    m.box((0.066, 0.011, 0.009), (0.096, 0, 0.074), mat="red", bevel=0.002)
    m.box((0.011, 0.066, 0.009), (0.096, 0, 0.074), mat="red", bevel=0.002)
    m.cyl(0.011, 0.03, (0.096, -0.044, 0), axis="y", mat="brass", seg=8)
    m.cyl(0.032, 0.022, (0.096, -0.064, 0), axis="y", mat="brass", seg=16)
    m.cyl(0.026, 0.004, (0.096, -0.076, 0), axis="y", mat="white", seg=16, bevel=0)
    m.beam((0.092, -0.079, -0.005), (0.109, -0.079, 0.014), (0.0065, 0.004), mat="red", bevel=0)
    m.lathe([(0.042, 0), (0.042, 0.03), (0.026, 0.07), (0.026, 0.085)], (0.14, 0, 0), axis="x", mat="brass", bevel=0.003)
    m.tube(0.036, 0.035, 0.013, (0.2375, 0, 0), axis="x", mat="gold")
    m.joint("muzzle", (0.255, 0, 0))


# ---- Heads ----

@model("barrel_hollow_bit", ground=False)
def hollow_bit(m):
    # A cup with teeth round its rim, and a pilot drill down the middle.
    collar(m, 0.045, 0.045)
    m.bolt(0.04, 0.05, (0.06, 0, 0), "x", "steel_dark")
    m.cyl(0.066, 0.02, (0.088, 0, 0), axis="x", mat="steel_dark", seg=20)
    m.lathe([(0.066, 0), (0.066, 0.13), (0.055, 0.13), (0.055, 0.12)], (0.094, 0, 0), axis="x", mat="steel", seg=20, bevel=0.002)
    m.lathe([(0.055, 0.12), (0.055, 0.03), (0, 0.03)], (0.094, 0, 0), axis="x", mat="dark", seg=20)
    band(m, 0.125, 0.0685, 0.014, "steel_dark")
    for at, way in around(10, 0.0605, 0.222):
        y, z = way[1], way[2]
        # Each tooth leans the way it turns.
        m.hull([(-0.006, y * r + z * w, z * r - y * w) for r in (0.054, 0.068) for w in (-0.014, 0.014)] + [(0.028, y * r + z * 0.012, z * r - y * 0.012) for r in (0.055, 0.069)], (0.222, 0, 0), mat="chrome", bevel=0.001)
    for at, way in around(3, 0.0665, 0.17, 30):
        m.box((0.05, 0.02, 0.006), at, (math.degrees(math.atan2(way[2], way[1])) - 90, 0, 0), mat="black", bevel=0.001)
    m.cyl(0.015, 0.14, (0.18, 0, 0), axis="x", mat="steel", seg=8)
    m.cyl(0.015, 0.03, (0.263, 0, 0), axis="x", mat="chrome", r2=0.001, seg=8, bevel=0)
    m.joint("muzzle", (0.275, 0, 0))


@model("barrel_barbed_hook", ground=False)
def barbed_hook(m):
    # A harpoon's head: a point, and four barbs that lean back.
    collar(m, 0.04, 0.045)
    shaft(m, 0.018, 0.035, 0.205, "steel_dark")
    m.coil((0.05, 0, 0), (0.09, 0, 0), 0.022, 4, 0.0075, mat="rope", seg=6)
    m.cyl(0.027, 0.022, (0.13, 0, 0), axis="x", mat="steel_dark")
    wing = [(0.275, 0.0), (0.205, 0.05), (0.105, 0.098), (0.155, 0.034), (0.14, 0.0)]
    m.slab(wing + [(x, -y) for x, y in reversed(wing[1:-1])], 0.026, mat="steel", bevel=0.009)
    small = [(0.27, 0.0), (0.205, 0.04), (0.12, 0.076), (0.16, 0.026), (0.15, 0.0)]
    m.slab(small + [(x, -y) for x, y in reversed(small[1:-1])], 0.026, plane="xz", mat="steel", bevel=0.009)
    m.cyl(0.023, 0.1, (0.205, 0, 0), axis="x", mat="chrome", r2=0.018, seg=10)
    m.cyl(0.0185, 0.062, (0.283, 0, 0), axis="x", mat="chrome", r2=0.001, seg=10, bevel=0)
    m.joint("muzzle", (0.312, 0, 0))


@model("barrel_tungsten_spike", ground=False)
def tungsten_spike(m):
    # A very big nail, square like the old ones, head and all.
    collar(m, 0.045, 0.045)
    m.cyl(0.058, 0.02, (0.058, 0, 0), axis="x", mat="iron", seg=10, bevel=0.006)
    m.cyl(0.042, 0.03, (0.08, 0, 0), axis="x", mat="steel_dark", r2=0.032)
    m.beam((0.08, 0, 0), (0.27, 0, 0), (0.054, 0.054), mat="steel", taper=(0.5, 0.5), roll=45, bevel=0.006)
    m.beam((0.268, 0, 0), (0.335, 0, 0), (0.027, 0.027), mat="chrome", taper=(0.06, 0.06), roll=45, bevel=0)
    for x in (0.115, 0.135, 0.155):
        m.beam((x - 0.005, 0, 0), (x + 0.005, 0, 0), (0.054, 0.054), mat="steel_dark", roll=45, bevel=0.002)
    m.joint("muzzle", (0.33, 0, 0))


@model("barrel_spiked_ball", ground=False)
def spiked_ball(m):
    # It used to be a buoy, and still has its stripe. It hangs from a short chain.
    collar(m, 0.045, 0.045)
    m.cyl(0.026, 0.06, (0.065, 0, 0), axis="x", mat="steel_dark")
    m.ring(0.025, 0.010, (0.108, 0, -0.002), axis="y", mat="steel", seg=14, sides=6)
    swing = m.part("swing", (0.108, 0, -0.02))
    swing.sways("y", 9, 2.6)
    swing.chain([(0, 0, 0.008), (0, 0, -0.066)], 0.042, mat="steel", wire=0.0078)
    ball = swing.part("ball", (0, 0, -0.06))
    ball.sways("x", 7, 3.4, 0.3)
    ball.cyl(0.028, 0.03, (0, 0, -0.01), mat="steel_dark", seg=12)
    ball.ball(0.078, (0, 0, -0.09), mat="iron", seg=18)
    ball.lathe([(0.0735, -0.026), (0.0805, -0.024), (0.0815, 0), (0.0805, 0.024), (0.0735, 0.026)], (0, 0, -0.09), mat="red", seg=18)
    spikes = [(math.cos(math.radians(a)), math.sin(math.radians(a)), 0) for a in range(0, 360, 60)]
    spikes += [(math.cos(math.radians(a)) * 0.72, math.sin(math.radians(a)) * 0.72, z) for z, first in ((0.69, 30), (-0.69, 30)) for a in range(first, 360, 90 if z > 0 else 90)] + [(0, 0, -1)]
    for x, y, z in spikes:
        ball.cyl(0.021, 0.05, (x * 0.096, y * 0.096, -0.09 + z * 0.096), axis=(x, y, z), mat="steel", r2=0.0015, seg=8, bevel=0)
    m.joint("muzzle", (0.09, 0, -0.09), on=ball)


@model("barrel_magnet_claw", ground=False)
def magnet_claw(m):
    # A horseshoe magnet, wound with copper.
    collar(m, 0.045, 0.045)
    m.cyl(0.03, 0.06, (0.065, 0, 0), axis="x", mat="steel_dark")
    m.cyl(0.034, 0.035, (0.075, 0, 0), axis="x", mat="dark")
    m.coil((0.056, 0, 0), (0.088, 0, 0), 0.036, 3, 0.0085, mat="copper", seg=6)
    middle, out, inside = 0.168, 0.088, 0.044
    arc = [(middle + math.cos(math.radians(a)) * out, math.sin(math.radians(a)) * out) for a in range(90, 271, 20)]
    arc += [(0.205, -out), (0.205, -inside)]
    arc += [(middle + math.cos(math.radians(a)) * inside, math.sin(math.radians(a)) * inside) for a in range(270, 89, -20)]
    arc += [(0.205, inside), (0.205, out)]
    m.slab(arc, 0.05, mat="red", bevel=0.007)
    both(lambda s: m.box((0.058, (out - inside) * 1.06, 0.053), (0.232, s * (out + inside) / 2, 0), mat="chrome", bevel=0.007))
    m.rivets([(0.103, 0, 0.025)], 0.012)
    m.joint("muzzle", (0.262, 0, 0))


@model("barrel_hydraulic_jaw", ground=False)
def hydraulic_jaw(m):
    # Two steel jaws with teeth in, and the rams that shut them.
    collar(m, 0.048, 0.045)
    m.box((0.06, 0.075, 0.09), (0.068, 0, 0), mat="yellow", bevel=0.012)
    m.cyl(0.026, 0.092, (0.102, 0, 0), axis="y", mat="steel_dark", seg=14)
    m.cyl(0.015, 0.104, (0.102, 0, 0), axis="y", mat="steel", seg=8)

    def jaw(s):
        line = [(0.088, 0.012), (0.09, 0.05), (0.135, 0.096), (0.2, 0.098), (0.262, 0.066), (0.29, 0.016), (0.262, 0.026), (0.246, 0.05), (0.232, 0.034), (0.214, 0.064), (0.196, 0.042), (0.178, 0.064), (0.158, 0.034), (0.13, 0.012)]
        m.slab([(x, s * z) for x, z in line], 0.04, plane="xz", mat="steel", bevel=0.005)
        m.slab([(x, s * z) for x, z in ((0.098, 0.03), (0.14, 0.078), (0.198, 0.082), (0.236, 0.064), (0.2, 0.072), (0.14, 0.058))], 0.05, plane="xz", mat="steel_dark", bevel=0.003)
        m.rod((0.05, 0, s * 0.052), (0.105, 0, s * 0.082), 0.015, mat="steel_dark")
        m.rod((0.1, 0, s * 0.079), (0.15, 0, s * 0.106), 0.009, mat="chrome")
        m.cyl(0.013, 0.05, (0.15, 0, s * 0.102), axis="y", mat="steel_dark", seg=10)
    both(jaw)
    m.joint("muzzle", (0.29, 0, 0))


@model("barrel_hot_blade", ground=False)
def hot_blade(m):
    # A carving knife, plugged in.
    collar(m, 0.045, 0.045)
    m.box((0.05, 0.05, 0.075), (0.065, 0, 0), mat="steel_dark", bevel=0.01)
    m.box((0.02, 0.066, 0.12), (0.094, 0, 0.0), mat="brass", bevel=0.006)
    m.slab([(0.1, -0.045), (0.1, 0.045), (0.3, 0.045), (0.32, 0.036), (0.35, -0.005), (0.3, -0.036), (0.22, -0.047)], 0.012, plane="xz", mat="glow_orange", bevel=0.003)
    m.slab([(0.1045, 0.012), (0.1045, 0.05), (0.2, 0.05), (0.297, 0.05), (0.318, 0.041), (0.29, 0.018)], 0.024, plane="xz", mat="steel_dark", bevel=0.004)
    m.slab([(0.1045, -0.052), (0.1045, -0.034), (0.22, -0.035), (0.3, -0.024), (0.344, 0.002), (0.357, -0.007), (0.302, -0.044), (0.22, -0.055)], 0.008, plane="xz", mat="glow_amber", bevel=0.002)
    m.pipe([(0.05, -0.02, 0.03), (0.055, -0.035, 0.07), (0.1, -0.02, 0.085), (0.14, 0, 0.05)], 0.0085, mat="copper", seg=6, smooth=3)
    for x in (0.16, 0.2, 0.24):
        m.box((0.012, 0.03, 0.02), (x, 0, 0.034), mat="copper", bevel=0.002)
    m.joint("muzzle", (0.355, 0, 0))


@model("barrel_boxing_glove", ground=False)
def boxing_glove(m):
    # On a spring.
    collar(m, 0.045, 0.045)
    m.cyl(0.05, 0.014, (0.052, 0, 0), axis="x", mat="steel_dark")
    m.cyl(0.013, 0.14, (0.11, 0, 0), axis="x", mat="steel_dark", seg=8)
    m.coil((0.056, 0, 0), (0.17, 0, 0), 0.034, 4.5, 0.0088, mat="chrome", seg=6)
    m.lathe([(0, 0), (0.046, 0), (0.05, 0.02), (0.047, 0.052), (0, 0.052)], (0.162, 0, 0), axis="x", mat="white", bevel=0.005)
    band(m, 0.186, 0.0525, 0.012, "red", bevel=0.003)
    m.ball(0.075, (0.27, 0, 0.004), mat="red", squash=(1.05, 0.93, 1.05), seg=18)
    m.ball(0.056, (0.232, 0, -0.004), mat="red", squash=(1, 1.05, 1.1), seg=14)
    # The thumb, on the outside, and the laces.
    m.limb((0.235, -0.058, 0.012), (0.29, -0.072, 0.022), 0.026, mat="red", r2=0.022, seg=12)
    for x in (0.218, 0.236, 0.254):
        z = 0.004 + 0.062 + (x - 0.218) * 0.42
        m.beam((x, -0.022, z), (x + 0.004, 0.022, z), (0.008, 0.008), mat="white", bevel=0.002)
    m.joint("muzzle", (0.35, 0, 0))


@model("barrel_diamond_bit", ground=False)
def diamond_bit(m):
    # A cone of steps with stones set round them, and the ring's own diamond on the end.
    collar(m, 0.05, 0.045)
    m.cyl(0.058, 0.02, (0.054, 0, 0), axis="x", mat="gold", seg=16)
    steps = ((0.06, 0.066), (0.098, 0.054), (0.136, 0.042), (0.174, 0.031))
    for x, r in steps:
        m.lathe([(r * 0.86, 0), (r, 0.008), (r * 0.9, 0.036), (r * 0.66, 0.044)], (x, 0, 0), axis="x", mat="steel", bevel=0.002)
    for i, (x, r) in enumerate(steps[:3]):
        for at, way in around(6 - i, r * 0.93, x + 0.021, i * 25):
            m.cyl(0.0145, 0.02, at, axis=way, mat="glow_cyan", r2=0.004, seg=6, bevel=0)
    m.cyl(0.026, 0.02, (0.212, 0, 0), axis="x", mat="gold", r2=0.03, seg=12)
    m.lathe([(0, 0), (0.026, 0), (0.042, 0.018), (0.040, 0.024), (0, 0.088)], (0.215, 0, 0), axis="x", mat="glow_cyan", seg=8)
    for (x, y, z), way in around(8, 0.039, 0.239):      # Its edges, or it's all one white.
        m.rod((0.2365, y, z), (0.302, 0, 0), 0.0022, mat="teal", seg=5, r2=0.001)
    m.ring(0.0415, 0.0026, (0.2365, 0, 0), axis="x", mat="teal", seg=8, sides=5)
    m.joint("muzzle", (0.3, 0, 0))


# ---- Chainsaws ----

def saw(m, link, tooth, bar="steel", high=0.03, long=0.032, step=0.05, missing=(), wide=0.02, tooth_wide=None, bar_edge=None, lean=0.6):
    """A whole chainsaw bar. The chain runs round the outside of it, with a tooth on every link."""
    back, front, half = 0.03, 0.352, 0.042
    # The outline, clockwise from the back of the top, with a round nose.
    line = [(back, half), (front, half)] + [(front + math.sin(math.radians(a)) * half, math.cos(math.radians(a)) * half) for a in range(20, 180, 20)] + [(front, -half), (back, -half)]
    m.slab(line, 0.018, plane="xz", mat=bar, bevel=0)

    def face(size, thick, mat):
        # Clear of the chain and of the clamp, so that light gets to its corners.
        spots = [(max(x, 0.0905), z * size) if x <= front else (front + (x - front) * size, z * size) for x, z in line]
        m.slab(spots[:1] + [(0.2, half * size)] + spots[1:-1] + [(0.2, -half * size)] + spots[-1:], thick, plane="xz", mat=mat, bevel=0.002)
    face(0.78, 0.021, bar)
    if bar_edge:
        face(0.58, 0.024, bar_edge)
    for x in (0.13, 0.195, 0.26):
        m.slab([(x - 0.02, -0.004), (x - 0.013, 0.011), (x + 0.013, 0.011), (x + 0.02, 0.004), (x + 0.013, -0.011), (x - 0.013, -0.011)], 0.027 if bar_edge else 0.024, plane="xz", mat="black", bevel=0)
    m.cyl(0.024, 0.03, (front, 0, 0), axis="y", mat="steel_dark", seg=12)
    m.cyl(0.010, 0.036, (front, 0, 0), axis="y", mat="steel", seg=6)
    # The clamp that holds it.
    m.cyl(0.046, 0.05, (0.025, 0, 0), axis="x", mat="gunmetal")
    m.box((0.075, 0.05, 0.12), (0.052, 0, 0), mat="steel_dark", bevel=0.01)
    for z in (-0.028, 0.028):
        m.bolt(0.013, 0.062, (0.064, 0, z), "y", "steel")
    spots = [(back, half), (front, half)] + [(front + math.sin(math.radians(a)) * half, math.cos(math.radians(a)) * half) for a in range(6, 180, 6)] + [(front, -half), (back, -half)]
    lengths = [math.dist(a, b) for a, b in zip(spots, spots[1:])]
    count = round(sum(lengths) / step)
    step = sum(lengths) / count

    def spot(far):
        for i, one in enumerate(lengths):
            if far <= one or i == len(lengths) - 1:
                a, b = spots[i], spots[i + 1]
                return a[0] + (b[0] - a[0]) * far / one, a[1] + (b[1] - a[1]) * far / one
            far -= one
    for i in range(count):
        far = (i + 0.5) * step
        (x0, z0), (x1, z1) = spot(max(far - step * 0.4, 0)), spot(min(far + step * 0.4, sum(lengths)))
        x, z = (x0 + x1) / 2, (z0 + z1) / 2
        if x < 0.075:
            continue
        tx, tz = (x1 - x0), (z1 - z0)
        size = math.hypot(tx, tz)
        tx, tz = tx / size, tz / size
        nx, nz = -tz, tx
        m.box((step * 0.86, wide, 0.016), (x, 0, z), (0, -math.degrees(math.atan2(tz, tx)), 0), mat=link, bevel=0)
        if i in missing:
            continue
        w = (tooth_wide or wide * 1.1) / 2
        up = high
        points = [(-long / 2, 0), (long / 2, 0), (long * lean, up), (long * (lean - 0.32), up * 0.96)]
        m.hull([(x + tx * a + nx * (b + 0.005), y, z + tz * a + nz * (b + 0.005)) for a, b in points for y in (-w, w)], mat=tooth, bevel=0.0015)
    m.joint("muzzle", (front + half + 0.02, 0, 0))


@model("barrel_chainsaw_carbide_chain", ground=False)
def chainsaw_carbide_chain(m):
    saw(m, "steel_dark", "white", "chrome", high=0.027, long=0.029, step=0.043)


@model("barrel_chainsaw_diamond_bit", ground=False)
def chainsaw_diamond_bit(m):
    saw(m, "slate", "glow_cyan", "white", high=0.027, long=0.029, step=0.043, bar_edge="slate")


@model("barrel_chainsaw_hot_blade", ground=False)
def chainsaw_hot_blade(m):
    saw(m, "orange", "glow_orange", "dark", high=0.027, long=0.029, step=0.043, bar_edge="glow_orange")


@model("barrel_chainsaw_ripper_chain", ground=False)
def chainsaw_ripper_chain(m):
    saw(m, "black", "iron", "gunmetal", high=0.042, long=0.045, step=0.06, missing=(3, 9), wide=0.024, tooth_wide=0.022)
