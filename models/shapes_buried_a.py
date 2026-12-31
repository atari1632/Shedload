"""What's buried in the sides of the map, for whoever looks closely. All of it is seen from +X, and a little from above.
0 is the middle of each, and `settle` sees to that."""
import math
from random import Random

from kit import both, model, ring_of
from mathutils import Vector
from shapes_props import boulder, placed


def settle(p, by=1.0):
    """Moves everything on a part so that the middle of its box is at 0, and makes it bigger or smaller."""
    low = Vector([min(v[i] for v in p.verts) for i in range(3)])
    high = Vector([max(v[i] for v in p.verts) for i in range(3)])
    p.verts = [(v - (low + high) / 2) * by for v in p.verts]


def arc(r, a, b, count, at=(0, 0)):
    """Points along part of a circle, from one angle to another."""
    return [(at[0] + math.cos(math.radians(a + (b - a) * i / (count - 1))) * r, at[1] + math.sin(math.radians(a + (b - a) * i / (count - 1))) * r) for i in range(count)]


def disc(q, r, thick, at, mat, seg=16):
    """A flat round thing that faces +X."""
    q.cyl(r, thick, at, axis="x", mat=mat, seg=seg, bevel=0)


def dirt(p, spots, seed):
    """Lumps of earth, each an (x, y, z, radius)."""
    luck = Random(seed)
    for x, y, z, r in spots:
        boulder(p, (x, y, z), (r, r * 1.5, r * 0.6), luck, "earth", 12, 0)


def tyre(q, r, wide, at, hub, wall=None):
    """A wheel that's seen from its side."""
    q.lathe([(r * 0.5, -wide / 2), (r * 0.9, -wide / 2), (r, -wide * 0.3), (r, wide * 0.3), (r * 0.9, wide / 2), (r * 0.5, wide / 2)], at, axis="x", mat="rubber", seg=18)
    x, y, z = at
    if wall:
        q.cyl(r * 0.8, wide * 1.04, at, axis="x", mat=wall, seg=18, bevel=0)
        q.cyl(r * 0.62, wide * 1.08, at, axis="x", mat="rubber", seg=18, bevel=0)
    q.cyl(r * 0.54, wide * 1.12, at, axis="x", mat=hub, seg=14, bevel=0.008)
    q.cyl(r * 0.2, wide * 1.3, at, axis="x", mat="chrome", seg=8, bevel=0)


@model("prop_buried_time_shed", ground=False)
def time_shed(m):
    # Somebody's garden privy, with a clock, two coils and a lamp on it. It has been to places.
    p = m.root

    def shed(q):
        q.box((0.78, 0.94, 0.09), (0, 0, -0.82), mat="concrete")
        q.box((0.7, 0.8, 0.06), (0, 0, -0.75), mat="stone")
        q.box((0.62, 0.68, 1.06), (0, 0, -0.22), mat="red")
        for y in (-0.27, 0.27):
            q.box((0.02, 0.012, 1.04), (0.308, y, -0.22), mat="rust_dark", bevel=0)
        for y in (-0.33, 0.33):
            q.box((0.06, 0.06, 1.06), (0.3, y, -0.22), mat="cream", bevel=0.008)
        # The door, with the moon cut out of it.
        q.box((0.04, 0.47, 0.92), (0.315, 0, -0.27), mat="cream", bevel=0.01)
        for y in (-0.115, 0.0, 0.115):
            q.box((0.01, 0.012, 0.88), (0.334, y, -0.27), mat="wood_dark", bevel=0)
        for z in (-0.6, -0.27):
            q.box((0.02, 0.45, 0.07), (0.34, 0, z), mat="red", bevel=0.005)
        q.beam((0.34, -0.18, -0.57), (0.34, 0.18, -0.3), (0.06, 0.018), "red", 0.005)
        q.ball(0.032, (0.36, 0.18, -0.17), mat="brass", seg=8)
        moon = arc(0.135, 60, 300, 11) + arc(0.114, 262, 98, 9, (0.083, 0))
        q.slab([(a * 1.18 - 0.012, b * 1.18) for a, b in moon], 0.02, (0.336, -0.02, 0.02), plane="yz", mat="wood_dark", bevel=0)
        q.slab(moon, 0.03, (0.342, -0.02, 0.02), plane="yz", mat="glow_amber", bevel=0)
        # The roof, and the clock under it.
        q.slab([(-0.4, 0.3), (0.4, 0.3), (0, 0.66)], 0.6, plane="yz", mat="red", bevel=0.01)
        for s in (-1, 1):
            q.box((0.8, 0.62, 0.05), (0.02, s * 0.235, 0.485), (s * -42, 0, 0), mat="slate", bevel=0.01)
            for x in (-0.24, 0.02, 0.28):
                q.box((0.04, 0.6, 0.03), (x, s * 0.255, 0.515), (s * -42, 0, 0), mat="steel_dark", bevel=0)
        disc(q, 0.175, 0.06, (0.33, 0, 0.42), "brass", 18)
        disc(q, 0.145, 0.07, (0.335, 0, 0.42), "white", 18)
        for (y, z, _), a in ring_of(4, 0.115):
            q.box((0.012, 0.035, 0.016), (0.372, y, 0.42 + z), (a, 0, 0), "black", 0)
        q.beam((0.376, 0, 0.42), (0.376, -0.055, 0.49), (0.02, 0.01), "black", 0)
        q.beam((0.376, 0, 0.42), (0.376, 0.095, 0.455), (0.016, 0.01), "red", 0)
        # The lamp.
        q.cyl(0.075, 0.06, (0, 0, 0.7), mat="brass", seg=10)
        q.cyl(0.05, 0.1, (0, 0, 0.77), mat="glow_cyan", seg=10, bevel=0)
        q.cyl(0.075, 0.05, (0, 0, 0.84), mat="brass", r2=0.02, seg=10)
        # The coils.
        for s in (-1, 1):
            q.cyl(0.022, 0.84, (0.12, s * 0.405, -0.3), mat="glow_cyan" if s > 0 else "steel_dark", seg=6, bevel=0)
            for i in range(6):
                q.cyl(0.062, 0.07, (0.12, s * 0.405, -0.66 + i * 0.145), mat="copper", seg=10, bevel=0.01)
            q.pipe([(0.12, s * 0.405, 0.1), (0.12, s * 0.42, 0.2), (0.15, s * 0.32, 0.26)], 0.018, "copper", 6, 2)
    p._placed(shed, placed((0, 0, 0), (-5, 0, 0)))
    dirt(p, [(0.24, -0.42, -0.84, 0.13), (0.3, 0.36, -0.86, 0.1), (0.02, 0.32, 0.5, 0.1)], 1)
    settle(p, 0.95)


@model("prop_buried_van", ground=False)
def van(m):
    # A camper with a sunset painted on it, a surfboard on top, and somebody still dancing in the back.
    p = m.root

    def camper(q):
        side = 0.4
        q.slab([(-1.05, -0.36), (-1.1, 0.0), (-1.06, 0.32), (-0.98, 0.38), (0.42, 0.38), (0.52, 0.34), (0.78, 0.02), (1.04, -0.04), (1.1, -0.12), (1.1, -0.36)], 0.8, plane="yz", mat="cream", bevel=0.035)
        q.slab([(-1.075, -0.38), (-1.115, -0.1), (1.115, -0.1), (1.115, -0.38)], 0.83, plane="yz", mat="orange", bevel=0.02)
        q.box((0.845, 2.2, 0.03), (0, 0, -0.09), mat="chrome", bevel=0)
        # The sunset, and what's left of the sea.
        for i, (r, mat) in enumerate(((0.4, "red"), (0.29, "orange"), (0.18, "yellow"))):
            q.slab(arc(r, 0, 180, 13), 0.012, (side + 0.006 + i * 0.008, -0.2, -0.078), plane="yz", mat=mat, bevel=0)
        for i, mat in enumerate(("red", "orange", "yellow")):
            q.box((0.012, 0.62 - i * 0.04, 0.04), (side + 0.008, 0.45, -0.05 + i * 0.045), mat=mat, bevel=0)
        # The round window at the back, the curtain, and the driver's window.
        disc(q, 0.17, 0.04, (side, -0.82, 0.16), "chrome", 18)
        disc(q, 0.135, 0.05, (side + 0.003, -0.82, 0.16), "glow_violet", 16)
        q.box((0.02, 0.012, 0.27), (side + 0.025, -0.82, 0.16), mat="chrome", bevel=0)
        q.slab([(0.2, 0.12), (0.2, 0.33), (0.42, 0.33), (0.6, 0.12)], 0.03, (side, 0, 0), plane="yz", mat="black", bevel=0)
        q.slab([(0.225, 0.14), (0.225, 0.31), (0.41, 0.31), (0.555, 0.14)], 0.04, (side, 0, 0), plane="yz", mat="glass", bevel=0)
        for y in (0.16, 0.64):
            q.box((0.01, 0.012, 0.4), (side + 0.004, y, 0.12 if y < 0.5 else -0.02), mat="wood_dark", bevel=0)
        q.box((0.03, 0.09, 0.025), (side + 0.01, 0.25, 0.06), mat="chrome", bevel=0.005)
        q.box((0.72, 0.33, 0.02), (0, 0.665, 0.19), (-51, 0, 0), mat="glass_dark", bevel=0)
        q.box((0.1, 0.03, 0.09), (side + 0.05, 0.66, 0.14), mat="chrome")
        # The ends: bumpers, and the lamp that still works.
        q.box((0.86, 0.09, 0.08), (0, 1.14, -0.34), mat="chrome", bevel=0.015)
        q.box((0.86, 0.09, 0.08), (0, -1.13, -0.34), (6, 0, 0), mat="chrome", bevel=0.015)
        for x in (-0.28, 0.28):
            q.cyl(0.085, 0.07, (x, 1.1, -0.16), axis="y", mat="chrome", seg=12)
            q.cyl(0.066, 0.08, (x, 1.11, -0.16), axis="y", mat="glow_amber" if x > 0 else "glass_dark", seg=12, bevel=0)
        q.box((0.02, 0.05, 0.1), (side + 0.012, -1.06, -0.2), mat="red", bevel=0)
        # One wheel has gone, and there's a drum where it was.
        for y in (-0.68, 0.68):
            disc(q, 0.25, 0.03, (side + 0.005, y, -0.34), "black", 18)
        tyre(q, 0.215, 0.16, (side - 0.03, 0.68, -0.36), "chrome", "white")
        disc(q, 0.11, 0.14, (side - 0.03, -0.68, -0.36), "rust", 12)
        disc(q, 0.04, 0.2, (side - 0.03, -0.68, -0.36), "iron", 8)
        # The board.
        for y in (-0.6, 0.15):
            q.box((0.7, 0.04, 0.05), (0, y, 0.41), mat="steel_dark", bevel=0)
        board = [(math.sin(t) * 0.19, -math.cos(t) * 0.92 * (1.0 if math.cos(t) > 0 else 1.05)) for t in (math.tau * i / 22 for i in range(22))]
        q.slab(board, 0.055, (0.14, -0.2, 0.47), (0, 20, 2), mat="teal", bevel=0.015)
        q.box((0.05, 1.72, 0.012), (0.15, -0.2, 0.502), (0, 20, 2), mat="white", bevel=0)
        q.box((0.3, 0.09, 0.012), (0.15, 0.34, 0.502), (0, 20, 2), mat="yellow", bevel=0)
    p._placed(camper, placed((0, 0, 0), (4, 0, 0)))
    dirt(p, [(0.3, -0.72, -0.56, 0.15), (0.34, -0.98, -0.52, 0.13), (0.3, 0.95, -0.42, 0.11), (-0.2, 0.3, 0.42, 0.1)], 2)
    settle(p, 0.95)


@model("prop_buried_saucer", ground=False)
def saucer(m):
    # It came a very long way to miss the landing.
    p = m.root
    flat = (0.31, 1, 1)

    def ship(q):
        q._shaped([(0, -0.3), (0.42, -0.28), (0.95, -0.12), (1.5, -0.01), (1.56, 0.04), (1.5, 0.09), (1.05, 0.17), (0.62, 0.29), (0, 0.31)], 28, (0, 0, 0), (0, 0, 0), "chrome", flat)
        q._shaped([(1.54, 0.0), (1.6, 0.04), (1.54, 0.08)], 28, (0, 0, 0), (0, 0, 0), "steel_dark", flat)
        q._shaped([(1.02, 0.165), (1.0, 0.2), (0.93, 0.2)], 28, (0, 0, 0), (0, 0, 0), "steel_dark", flat)
        q._shaped([(0.66, 0.26), (0.64, 0.34), (0.5, 0.34)], 24, (0, 0, 0), (0, 0, 0), "gunmetal", (0.5, 1, 1))
        # The lamps round the edge. Most of them have had enough.
        for i, ((x, y, _), a) in enumerate(ring_of(18, 1.27)):
            if x < -0.5:
                continue
            q.ball(0.082, (x * 0.31, y, 0.13), mat="glow_green" if i in (0, 2, 3, 15, 5) else "glass_dark", squash=(0.8, 1, 0.75), seg=8)
        # A hole in the hull, a patch, and a leg that did come out.
        q.hull([(0.33, -0.98, 0.0), (0.4, -0.7, 0.03), (0.41, -0.62, -0.1), (0.3, -0.8, -0.17), (0.2, -0.8, -0.1), (0.2, -0.9, 0.0)], (0.07, 0, -0.03), mat="black", bevel=0)
        q.box((0.02, 0.26, 0.13), (0.36, 0.55, -0.11), (0, 38, 0), mat="copper", bevel=0.005)
        q.rod((0.1, 0.75, -0.12), (0.2, 0.98, -0.42), 0.035, "steel_dark", seg=7)
        q.cyl(0.13, 0.05, (0.2, 0.99, -0.43), (18, 0, 0), mat="steel", seg=10)
        # The glass, most of it still there, with a rim of splinters where the front was.
        q.dome(0.56, (-0.1, 0, 0.31), mat="glass_clear", squash=(0.38, 1, 0.95), seg=18)
        q._shaped([(0.61, 0.0), (0.6, 0.06), (0.56, 0.06)], 24, (0, 0, 0.31), (0, 0, 0), "brass", (0.5, 1, 1))
        for y, long, lean in ((-0.5, 0.26, 8), (-0.38, 0.17, -6), (-0.27, 0.22, 5), (0.33, 0.13, -8), (0.43, 0.24, 4), (0.53, 0.16, -10)):
            x = 0.29 * math.sqrt(1 - (y / 0.6) ** 2)
            q.hull([(x, y - 0.06, 0.33), (x, y + 0.06, 0.33), (x - 0.02, y - 0.05, 0.33), (x - 0.02, y + 0.05, 0.33), (x - 0.03, y + lean * 0.006, 0.36 + long)], mat="glass", bevel=0)

        # The pilot, who has had a long day.
        def head(h):
            h.hull([(math.cos(a) * r * 0.85, math.sin(a) * r, z) for r, z in ((0.05, -0.24), (0.13, -0.15), (0.245, 0.03), (0.24, 0.13), (0.15, 0.22)) for a in (math.tau * i / 12 for i in range(12))], mat="concrete", bevel=0)
            for s in (-1, 1):
                h.ball(0.115, (0.142, s * 0.108, -0.01), (s * 34, 0, s * 32), mat="black", squash=(0.5, 0.68, 1.1), seg=10)
                h.ball(0.02, (0.2, s * 0.105 + 0.022, 0.04), mat="white", seg=6)
        q.ball(0.17, (0.06, 0.0, 0.36), mat="teal", squash=(0.8, 1, 0.9), seg=10)
        q._placed(head, placed((0.13, 0.03, 0.62), (-20, -38, 0)))
        for s, hand in ((-1, (0.3, -0.24, 0.36)), (1, (0.32, 0.27, 0.37))):
            q.limb((0.12, s * 0.13, 0.4), hand, 0.028, "concrete", seg=6)
            q.ball(0.045, hand, mat="concrete", squash=(1, 1.2, 0.8), seg=6)
    p._placed(ship, placed((0, 0, 0), (-11, 8, 0)))
    dirt(p, [(0.2, 1.28, -0.36, 0.17), (0.28, 1.0, -0.5, 0.15), (0.1, -1.3, 0.42, 0.1)], 3)
    settle(p)


@model("prop_buried_time_car", ground=False)
def time_car(m):
    # A record-breaker with a clock for a door and a hoop to go through. It arrived before it left.
    p = m.root

    def car(q):
        # A long teardrop, its nose to the right.
        q._shaped([(0, -1.0), (0.16, -0.98), (0.25, -0.7), (0.31, -0.2), (0.32, 0.2), (0.27, 0.6), (0.17, 0.9), (0.07, 1.03), (0, 1.05)], 18, (0, 0, 0), (0, 0, 0), "red", (1.15, 0.8, 1), "y")
        q._shaped([(0.176, 0.88), (0.18, 0.92), (0.15, 0.97)], 18, (0, 0, 0), (0, 0, 0), "chrome", (1.15, 0.8, 1), "y")
        q.box((0.74, 1.5, 0.05), (0, 0, -0.1), mat="cream", bevel=0.015)
        # Pods over the wheels.
        for y, long in ((0.58, 0.31), (-0.6, 0.36)):
            q.ball(0.3, (0.27, y, -0.1), mat="red", squash=(0.42, long / 0.3, 0.72), seg=14)
            q.box((0.02, long * 1.5, 0.03), (0.395, y, -0.07), mat="chrome", bevel=0)
            tyre(q, 0.19, 0.13, (0.31, y, -0.2), "chrome", "white")
        # The clock.
        disc(q, 0.215, 0.1, (0.35, 0.0, 0.0), "brass", 20)
        disc(q, 0.18, 0.11, (0.355, 0.0, 0.0), "white", 20)
        for (y, z, _), a in ring_of(8, 0.15):
            q.box((0.01, 0.04, 0.018), (0.412, y, z), (a, 0, 0), "black", 0)
        q.beam((0.418, 0, 0), (0.418, 0.0, 0.13), (0.024, 0.012), "black", 0)
        q.beam((0.418, 0, 0), (0.418, -0.085, 0.05), (0.028, 0.012), "black", 0)
        # The seat, and the bubble tipped up behind it.
        q.cyl(0.21, 0.05, (0, 0.12, 0.25), mat="chrome", seg=16)
        q.cyl(0.18, 0.06, (0, 0.12, 0.255), mat="black", seg=16, bevel=0)
        q.box((0.26, 0.07, 0.2), (0, -0.0, 0.3), (12, 0, 0), mat="cream", bevel=0.025)
        q.ring(0.075, 0.012, (0, 0.24, 0.32), (0, 0, 0), axis=(0, -1, 0.7), mat="black", seg=12, sides=5)
        q.dome(0.23, (0, -0.16, 0.42), (62, 0, 0), mat="glass_clear", squash=(1, 1, 1.05), seg=16)
        q.ring(0.23, 0.018, (0, -0.16, 0.42), (62, 0, 0), mat="chrome", seg=18, sides=5)
        # The hoop, with a few lamps lit, and what's behind it.
        def hoop(h):
            h.ring(0.42, 0.042, axis="y", mat="brass", seg=20, sides=6)
            for i, ((x, z, _), a) in enumerate(ring_of(10, 0.42, 18)):
                h.ball(0.062, (x, 0, z), mat="glow_cyan" if i in (0, 1, 2, 4, 9) else "glass_dark", seg=8)
        q._placed(hoop, placed((0.02, -0.66, 0.08), (0, 0, -34)))
        for s in (-1, 1):
            q.slab([(-0.72, 0.1), (-1.2, 0.42), (-1.08, 0.12), (-1.02, 0.0)], 0.035, (s * 0.2, 0, 0.02), (0, s * 14, 0), plane="yz", mat="cream", bevel=0.01)
        q.tube(0.15, 0.2, 0.03, (0, -1.04, 0), axis="-y", mat="steel_dark", r2=0.18, seg=14, inside="black")
    p._placed(car, placed((0, 0, 0), (-5, 0, 0)))
    dirt(p, [(0.28, 0.85, -0.4, 0.14), (0.3, 0.55, -0.42, 0.11), (0.3, -0.9, -0.24, 0.1)], 4)
    settle(p)


@model("prop_buried_mammoth", ground=False)
def mammoth(m):
    # A walker for the snow, made by people who had seen a mammoth. It knelt down when the snow went.
    p = m.root

    def beast(q):
        # The body, dark, with white plates over it.
        q.slab([(-1.25, -0.05), (-1.24, 0.3), (-0.95, 0.56), (-0.2, 0.62), (0.3, 0.84), (0.66, 0.72), (0.74, 0.1), (0.4, -0.2), (-0.9, -0.26)], 0.58, plane="yz", mat="steel_dark", bevel=0.05)
        q.slab([(-1.29, 0.02), (-1.28, 0.32), (-0.98, 0.6), (-0.66, 0.63), (-0.66, -0.08), (-1.1, -0.08)], 0.7, plane="yz", mat="white", bevel=0.03)
        q.slab([(-0.61, -0.08), (-0.61, 0.64), (-0.16, 0.68), (-0.05, 0.72), (-0.05, -0.08)], 0.74, plane="yz", mat="white", bevel=0.03)
        q.slab([(0.0, -0.08), (0.0, 0.76), (0.3, 0.9), (0.62, 0.8), (0.7, 0.3), (0.62, -0.05)], 0.78, plane="yz", mat="white", bevel=0.03)
        q.slab([(0.1, 0.32), (0.1, 0.46), (0.66, 0.46), (0.68, 0.32)], 0.8, plane="yz", mat="orange", bevel=0)
        q.box((0.76, 0.45, 0.13), (0, -0.33, 0.39), mat="orange", bevel=0)
        q.vents((0.34, 0.2), 4, (0.375, -0.33, 0.12), mat="dark")
        q.rivets([(0.35, y, z) for y in (-1.18, -0.74) for z in (0.02, 0.28)] + [(0.39, y, z) for y in (0.08, 0.56) for z in (0.02, 0.2)], 0.022, "x", "steel")
        # Its wool: what hangs under the plates, and what stands up on top.
        luck = Random(5)
        for i in range(15):
            y = -1.16 + i * 0.125
            q.box((0.08, 0.15, 0.3), (0.31 if i % 2 else 0.335, y, -0.18), (180 + luck.uniform(-7, 7), 0, 0), "mane" if i % 3 else "fur", 0, taper=(0.5, 0.2))
        for y, z, a in ((0.12, 0.86, 28), (0.27, 0.94, 14), (0.42, 0.92, -8), (0.56, 0.86, -24)):
            q.box((0.3, 0.16, 0.24), (0, y, z), (a, 0, 0), "mane", 0, taper=(0.5, 0.2))

        # The head, down on its trunk.
        def head(h):
            h.slab([(-0.24, -0.2), (-0.26, 0.25), (-0.1, 0.5), (0.14, 0.52), (0.27, 0.3), (0.3, -0.02), (0.18, -0.24)], 0.5, plane="yz", mat="white", bevel=0.045)
            h.slab([(0.04, 0.28), (0.04, 0.4), (0.255, 0.4), (0.3, 0.28)], 0.515, plane="yz", mat="orange", bevel=0)
            disc(h, 0.095, 0.05, (0.25, 0.1, 0.12), "black", 14)
            disc(h, 0.062, 0.07, (0.255, 0.1, 0.12), "glow_amber", 12)
            for y, z, a in ((-0.08, 0.54, 20), (0.04, 0.58, 0), (0.15, 0.55, -20)):
                h.box((0.24, 0.14, 0.24), (0, y, z), (a, 0, 0), "mane", 0, taper=(0.5, 0.2))
            for s in (-1, 1):
                h.slab([(-0.03, 0.22), (-0.12, 0.36), (-0.36, 0.3), (-0.46, 0.02), (-0.33, -0.27), (-0.13, -0.1)], 0.05, (s * 0.35, 0, 0), (0, s * -7, 0), plane="yz", mat="slate", bevel=0.015)
                h.cyl(0.1, 0.12, (s * 0.2, 0.2, -0.16), (0, 0, 0), axis=(s * 0.3, 0.6, -1), mat="steel_dark", seg=10)
                h.pipe([(s * 0.2, 0.2, -0.14), (s * 0.27, 0.36, -0.46), (s * 0.31, 0.62, -0.56), (s * 0.28, 0.84, -0.36), (s * 0.2, 0.87, -0.06)], 0.078, "bone", 8, 3, r2=0.018)
            line = [(0, 0.24, -0.08), (0, 0.36, -0.34), (0.02, 0.36, -0.6), (0.06, 0.46, -0.8), (0.1, 0.62, -0.78)]
            h.pipe(line, 0.125, "slate", 8, 3, r2=0.07)
            for (x, y, z), way, r in ((line[1], (0, 0.25, -1), 0.118), (line[2], (0.03, 0.2, -1), 0.104), ((0, 0.31, -0.2), (0, 0.45, -1), 0.126), ((0.01, 0.355, -0.47), (0, 0, -1), 0.112)):
                h.cyl(r, 0.055, (x, y, z), axis=way, mat="steel", seg=10, bevel=0)
        q._placed(head, placed((0, 0.96, 0.22), (-6, 0, 0)))
        q.cyl(0.24, 0.3, (0, 0.76, 0.28), axis="y", mat="gunmetal", seg=14)

        # Its legs. The front ones are folded under it.
        for s in (-1, 1):
            x = s * 0.28
            q.cyl(0.17, 0.16, (x * 1.08, 0.36, -0.06), axis="x", mat="steel", seg=14)
            q.beam((x, 0.36, -0.06), (x, 0.66, -0.62), (0.2, 0.2), "white", 0.02)
            q.cyl(0.13, 0.24, (x, 0.67, -0.65), axis="x", mat="steel_dark", seg=12)
            q.beam((x, 0.66, -0.66), (x, 0.2, -0.82), (0.17, 0.17), "steel", 0.02)
            q.cyl(0.16, 0.12, (x, 0.12, -0.84), axis=(0, -1, -0.35), mat="slate", seg=12)
            q.cyl(0.17, 0.16, (x * 1.08, -0.98, -0.1), axis="x", mat="steel", seg=14)
            q.beam((x, -0.98, -0.1), (x, -0.8, -0.52), (0.22, 0.22), "white", 0.02)
            q.cyl(0.12, 0.23, (x, -0.8, -0.53), axis="x", mat="steel_dark", seg=12)
            q.beam((x, -0.8, -0.53), (x, -0.95, -0.86), (0.17, 0.17), "steel", 0.02)
            q.cyl(0.19, 0.15, (x, -0.95, -0.9), mat="slate", r2=0.15, seg=12)
    p._placed(beast, placed((0, 0, 0), (-5, 0, 0)))
    dirt(p, [(0.25, 0.25, -0.94, 0.2), (0.3, 0.75, -0.9, 0.17), (0.25, -0.85, -0.9, 0.17), (0, -0.7, 0.68, 0.13)], 6)
    settle(p, 0.97)


@model("prop_buried_cartridges", ground=False)
def cartridges(m):
    # A lorry-load of a game nobody wanted, and the console it was for, which is still on.
    p = m.root
    luck = Random(82)
    face = ("X.X", "XXX", ".X.")
    colours = (("purple", "yellow", "purple"), ("black", "orange", "black"), ("teal", "cream", "red"), ("black", "yellow", "red"))

    def cartridge(q, kind, picture=True):
        # Flat on its back: its label faces up, and its open end is towards -y.
        shell, label, ink = colours[kind]
        q.box((0.24, 0.27, 0.06), (0, 0, 0), mat=shell, bevel=0.01)
        q.box((0.13, 0.03, 0.04), (0, -0.145, 0), mat="gold", bevel=0)
        q.box((0.19, 0.17, 0.012), (0, -0.02, 0.03), mat=label, bevel=0)
        q.box((0.2, 0.025, 0.012), (0, 0.1, 0.031), mat="steel_dark", bevel=0)
        if picture:
            for j, row in enumerate(face):
                for i, spot in enumerate(row):
                    if spot == "X":
                        q.box((0.04, 0.036, 0.01), ((i - 1) * 0.042, 0.018 - j * 0.038, 0.036), mat=ink, bevel=0)
    # The heap: the ones underneath first, and the ones whose labels show last.
    heap = [(y, z) for z, count in ((-0.34, 6), (-0.2, 5), (-0.06, 4), (0.08, 2)) for y in ((i - (count - 1) / 2) * 0.215 for i in range(count))]
    for n, (y, z) in enumerate(heap):
        kind = luck.randrange(4)
        turn = (luck.uniform(-14, 14), luck.uniform(35, 62), 0)
        p._placed(lambda q: q._placed(lambda r: cartridge(r, kind, n % 3 != 1), placed((0, 0, 0), (0, 0, 90 + luck.uniform(-40, 40)))), placed((0.24 - z * 0.42 + luck.uniform(-0.03, 0.03), y - 0.12 + luck.uniform(-0.03, 0.03), z), turn))
    dirt(p, [(-0.05, -0.15, -0.28, 0.34), (-0.12, -0.1, -0.05, 0.25), (0.3, -0.72, -0.38, 0.1), (0.35, 0.1, -0.42, 0.12)], 7)

    def console(q):
        q.box((0.34, 0.56, 0.12), (0, 0, 0), mat="cream", bevel=0.02)
        q.box((0.3, 0.52, 0.05), (-0.01, 0, 0.075), mat="wood", bevel=0.012)
        q.box((0.07, 0.24, 0.03), (-0.05, 0, 0.1), mat="black", bevel=0)
        for y in (-0.19, 0.19):
            q.cyl(0.05, 0.04, (0.05, y, 0.11), mat="orange", seg=12)
            q.box((0.05, 0.012, 0.012), (0.05, y, 0.134), (0, 0, 30 + y * 200), mat="black", bevel=0)
        q.box((0.012, 0.05, 0.03), (0.172, 0.2, 0.0), mat="glow_red", bevel=0)
        for y in (-0.16, -0.06):
            q.box((0.012, 0.06, 0.045), (0.172, y, 0), mat="black", bevel=0)
        q._placed(lambda r: cartridge(r, 1, False), placed((-0.05, 0, 0.19), (90, 0, 90)))
    p._placed(console, placed((0.12, 0.42, 0.12), (-16, 24, 0)))
    dirt(p, [(0.0, 0.46, -0.12, 0.24), (0.12, 0.62, -0.3, 0.16)], 8)

    def pad(q):
        q.box((0.15, 0.32, 0.05), (0, 0, 0), mat="cream", bevel=0.018)
        q.box((0.032, 0.1, 0.03), (0, -0.09, 0.03), mat="black", bevel=0)
        q.box((0.1, 0.032, 0.03), (0, -0.09, 0.03), mat="black", bevel=0)
        for x, y in ((0.025, 0.06), (-0.025, 0.115)):
            q.cyl(0.027, 0.03, (x, y, 0.03), mat="orange", seg=10, bevel=0)
    p._placed(pad, placed((0.42, 0.47, -0.24), (8, 48, 0)))
    p.pipe([(0.3, 0.56, 0.1), (0.42, 0.68, 0.0), (0.44, 0.66, -0.16), (0.38, 0.6, -0.22)], 0.013, "rubber", 5, 3)
    settle(p, 0.86)


@model("prop_buried_phone", ground=False)
def phone(m):
    # A phone from when phones were made of brick. The rock it fell on came off worse.
    p = m.root

    def brick(q):
        def outline(grow):
            return [(a * (1 + grow), b * (1 + grow * 0.6)) for a, b in ((-0.24, -0.62), (-0.3, -0.52), (-0.28, 0.0), (-0.31, 0.42), (-0.24, 0.56), (0.24, 0.56), (0.31, 0.42), (0.28, 0.0), (0.3, -0.52), (0.24, -0.62))]
        q.slab(outline(0), 0.26, plane="yz", mat="yellow", bevel=0.04)
        q.slab(outline(0.03), 0.13, (-0.03, 0, 0), plane="yz", mat="black", bevel=0.02)
        # A stub of an aerial, and what you hear out of.
        q.cyl(0.055, 0.13, (-0.03, 0.2, 0.61), mat="black", seg=10)
        q.cyl(0.036, 0.13, (-0.03, 0.2, 0.7), mat="black", seg=10)
        for y in (-0.06, 0, 0.06):
            q.box((0.012, 0.03, 0.014), (0.13, y, 0.49), mat="black", bevel=0)
        # The screen, with a game on it that nobody has lost yet, and a battery that's nearly full.
        q.box((0.03, 0.5, 0.36), (0.125, 0, 0.265), mat="black", bevel=0.01)
        q.box((0.02, 0.43, 0.29), (0.135, 0, 0.265), mat="acid", bevel=0)
        s = 0.034
        for i, j in ((0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (4, 2), (5, 2), (6, 2), (6, 1), (8, 1)):
            q.box((0.012, s * 0.94, s * 0.94), (0.144, -0.17 + i * s, 0.18 + j * s * 1.2), mat="black", bevel=0)
        for i in range(4):
            q.box((0.012, 0.026, 0.042), (0.144, 0.055 + i * 0.035, 0.365), mat="black", bevel=0)
        # The keys.
        q.box((0.05, 0.2, 0.075), (0.13, 0, 0.0), mat="orange", bevel=0.018)
        for y, mat in ((-0.185, "green"), (0.185, "red")):
            q.box((0.045, 0.1, 0.065), (0.13, y, 0.0), (y * 60, 0, 0), mat=mat, bevel=0.015)
        for j in range(4):
            for i in (-1, 0, 1):
                q.box((0.05, 0.13, 0.082), (0.13, i * 0.165, -0.13 - j * 0.118), (i * 7, 0, 0), mat="cream", bevel=0.018)
                q.box((0.01, 0.03, 0.03), (0.156, i * 0.165, -0.13 - j * 0.118), (i * 7, 0, 0), mat="black", bevel=0)
    p._placed(brick, placed((0.02, 0, 0.06), (-9, -8, 0)))
    p.wear = [0] * len(p.wear)      # Not one scratch.
    luck = Random(9)
    boulder(p, (0.02, -0.21, -0.62), (0.24, 0.17, 0.17), luck, "stone", 14)
    boulder(p, (0.05, 0.21, -0.66), (0.24, 0.16, 0.13), luck, "stone", 14)
    boulder(p, (0.24, 0.02, -0.72), (0.09, 0.08, 0.06), luck, "stone", 10)
    boulder(p, (0.27, -0.14, -0.74), (0.06, 0.05, 0.05), luck, "stone", 10)
    settle(p)


@model("prop_buried_cube", ground=False)
def cube(m):
    # Whoever threw this needed a six.
    p = m.root

    def die(q):
        half = 0.34
        q.box((half * 2,) * 3, mat="red", bevel=0.075)
        spots = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, -1), (-1, 1), (1, -1), (1, 1)], 6: [(a, b) for a in (-1, 1) for b in (-1, 0, 1)]}
        g = 0.165
        for a, b in spots[6]:
            q.cyl(0.066, 0.03, (half, a * g, b * g), axis="x", mat="glow_white" if (a, b) == (1, 1) else "white", seg=14, bevel=0)
        for a, b in spots[2]:
            q.cyl(0.066, 0.03, (a * g, b * g, half), mat="white", seg=14, bevel=0)
        for a, b in spots[3]:
            q.cyl(0.066, 0.03, (a * g, half, b * g), axis="y", mat="white", seg=14, bevel=0)
        for a, b in spots[4]:
            q.cyl(0.066, 0.03, (a * g, -half, b * g), axis="-y", mat="white", seg=14, bevel=0)
    p._placed(die, placed((0, 0, 0), (9, 0, -14)))
    # A smaller one with twenty sides, for smaller questions.
    gold = (1 + math.sqrt(5)) / 2
    corners = [(0, a, b * gold) for a in (-1, 1) for b in (-1, 1)]
    corners = [Vector(c) for x, y, z in corners for c in ((x, y, z), (y, z, x), (z, x, y))]
    p.hull([c * 0.075 for c in corners], (0.42, 0.3, -0.31), (20, 10, 5), "purple", 0.008)
    dirt(p, [(0.2, -0.28, -0.4, 0.12), (0.25, 0.14, -0.41, 0.12), (-0.1, 0.15, 0.36, 0.09)], 10)
    settle(p, 0.92)


@model("prop_buried_arcade", ground=False)
def arcade(m):
    # An arcade machine that's still switched on, and somebody who was only having one more go.
    p = m.root

    def cabinet(q):
        side = [(-0.28, -0.92), (0.26, -0.92), (0.26, -0.12), (0.4, -0.04), (0.4, 0.06), (0.2, 0.14), (0.08, 0.58), (0.2, 0.66), (0.17, 0.93), (-0.28, 0.93)]
        q.slab([(a - 0.035, b * 0.985) for a, b in side], 0.6, plane="xz", mat="black", bevel=0)
        for s in (-1, 1):
            q.slab(side, 0.05, (0, s * 0.32, 0), plane="xz", mat="purple", bevel=0.012)
            q.slab([(-0.2, -0.8), (0.0, -0.8), (0.2, -0.2), (0.0, -0.2)], 0.012, (0, s * 0.35, 0), plane="xz", mat="orange", bevel=0)
        # The sign on top, lit, with a bolt of lightning on it.
        q.box((0.04, 0.58, 0.21), (0.165, 0, 0.795), (0, -6, 0), mat="glow_amber", bevel=0)
        q.slab([(-0.03, -0.09), (0.05, 0.02), (0.005, 0.02), (0.03, 0.09), (-0.05, -0.015), (-0.005, -0.015)], 0.02, (0.187, 0, 0.795), (0, -6, 0), plane="yz", mat="red", bevel=0)
        for s in (-1, 1):
            q.box((0.02, 0.13, 0.05), (0.187, s * 0.18, 0.795), (0, -6, 0), mat="purple", bevel=0)

        # The screen: it's game over.
        def screen(r):
            r.box((0.03, 0.55, 0.43), mat="steel_dark", bevel=0.01)
            r.box((0.02, 0.47, 0.36), (0.012, 0, 0), mat="glass_dark", bevel=0)
            for j, row in enumerate((".XXXXX.", "XXXXXXX", "X..X..X", "XXX.XXX", ".XXXXX.", ".X.X.X.")):
                start = None
                for i, spot in enumerate(row + "."):      # Each run of them is one piece.
                    if spot == "X" and start is None:
                        start = i
                    elif spot == "." and start is not None:
                        r.box((0.012, 0.042 * (i - start), 0.042), (0.024, ((start + i) / 2 - 3.5) * 0.042, 0.11 - j * 0.043), mat="glow_green", bevel=0)
                        start = None
        q._placed(screen, placed((0.115, 0, 0.36), (0, -15.3, 0)))
        # The stick and the buttons, on a sloping shelf.
        q.box((0.26, 0.6, 0.04), (0.29, 0, 0.1), (0, 21, 0), mat="orange", bevel=0.01)
        q.rod((0.3, -0.15, 0.1), (0.33, -0.15, 0.22), 0.014, "chrome", seg=6)
        q.ball(0.042, (0.335, -0.15, 0.235), mat="red", seg=10)
        for x, y, mat in ((0.33, 0.06, "red"), (0.29, 0.14, "yellow"), (0.27, 0.23, "blue")):
            q.cyl(0.034, 0.05, (x, y, 0.115), (0, 21, 0), mat=mat, seg=10, bevel=0)
        # Where the money went.
        q.box((0.03, 0.34, 0.4), (0.235, 0, -0.5), mat="steel_dark", bevel=0.01)
        for y in (-0.08, 0.08):
            q.box((0.02, 0.09, 0.12), (0.255, y, -0.42), mat="black", bevel=0)
            q.box((0.02, 0.05, 0.06), (0.262, y, -0.41), mat="glow_red" if y < 0 else "rust_dark", bevel=0)
        q.box((0.02, 0.12, 0.07), (0.255, 0, -0.6), mat="black", bevel=0)
    p._placed(cabinet, placed((0, 0, 0), (-5, -4, 0)))

    # The last one to play: a skull, some ribs, and an arm that still has hold of the stick.
    def skull(q):
        q.ball(0.105, mat="bone", squash=(1.05, 0.92, 0.95), seg=12)
        q.box((0.1, 0.11, 0.08), (0.055, 0, -0.085), mat="bone", bevel=0.015)
        for s in (-1, 1):
            q.ball(0.034, (0.092, s * 0.04, 0.0), mat="black", squash=(0.6, 0.9, 1.1), seg=8)
        q.box((0.02, 0.02, 0.025), (0.108, 0, -0.045), mat="black", bevel=0)
        for y in (-0.03, 0, 0.03):
            q.box((0.01, 0.006, 0.04), (0.106, y, -0.1), mat="black", bevel=0)
    p._placed(skull, placed((0.36, -0.2, -0.42), (14, -34, -12)))
    p.rod((0.32, -0.19, -0.54), (0.3, -0.17, -0.88), 0.024, "bone", seg=6)
    for z, r in ((-0.6, 0.1), (-0.68, 0.12), (-0.76, 0.11)):
        both(lambda s: p.pipe([(0.31, -0.18, z), (0.33, -0.18 + s * r, z + 0.01), (0.43, -0.18 + s * r * 0.9, z - 0.02), (0.46, -0.18 + s * 0.03, z - 0.03)], 0.014, "bone", 5, 2))
    p.limb((0.32, -0.3, -0.56), (0.44, -0.37, -0.28), 0.02, "bone", seg=6)
    p.limb((0.44, -0.37, -0.27), (0.38, -0.2, 0.17), 0.018, "bone", seg=6)
    for t in (-0.03, 0, 0.03):
        p.limb((0.38, -0.2, 0.18), (0.34, -0.14 + t * 0.5, 0.25 + t), 0.011, "bone", seg=5)
    dirt(p, [(0.2, 0.32, -0.9, 0.13), (0.34, -0.02, -0.92, 0.12), (0.25, -0.4, -0.92, 0.11), (-0.05, 0.12, 0.93, 0.1)], 11)
    settle(p)


@model("prop_buried_submarine", ground=False)
def submarine(m):
    # A submarine built to look like the fish that lives where it was going.
    p = m.root
    fat = (0.86, 1, 1)

    def boat(q):
        q._shaped([(0, -1.0), (0.09, -0.98), (0.24, -0.72), (0.39, -0.35), (0.45, 0.05), (0.46, 0.4), (0.44, 0.52), (0, 0.52)], 18, (0, 0, 0), (0, 0, 0), "teal", fat, "y")
        for y, r in ((-0.38, 0.385), (0.12, 0.463)):
            q._shaped([(r - 0.02, y - 0.035), (r + 0.014, y - 0.025), (r + 0.014, y + 0.025), (r - 0.02, y + 0.035)], 18, (0, 0, 0), (0, 0, 0), "brass", fat, "y")

        # The jaws: half an egg each, one of them hanging open.
        def jaw(j, up, mat, long):
            j.hull([(math.cos(a) * 0.44 * 0.86 * r, y, up * math.sin(a) * 0.45 * r) for y, r in ((-0.06, 1.0), (long * 0.45, 0.88), (long * 0.8, 0.58), (long, 0.2)) for a in (math.pi * i / 8 for i in range(9))], mat=mat, bevel=0)
            j.hull([(math.cos(a) * 0.36 * r, y, up * z) for y, r in ((-0.05, 1.0), (long * 0.45, 0.87), (long * 0.78, 0.56), (long * 0.95, 0.2)) for a in (math.pi * i / 4 for i in range(5)) for z in (-0.012, 0.01)], mat="black", bevel=0)
            for i in range(9):
                a = math.radians(4 + i * 21.5)
                x, y = math.cos(a) * 0.335, max(0.0, math.sin(a)) * long * 0.86
                j.cyl(0.036, 0.15 if i % 2 else 0.11, (x, y, up * (-0.06 if i % 2 else -0.045)), axis="-z" if up > 0 else "z", mat="bone", r2=0.004, seg=5, bevel=0)
        q._placed(lambda j: jaw(j, 1, "teal", 0.44), placed((0, 0.52, 0.03), (6, 0, 0)))
        q._placed(lambda j: jaw(j, -1, "slate", 0.5), placed((0, 0.5, -0.05), (-24, 0, 0)))
        # An eye, and two more windows.
        q.cyl(0.155, 0.1, (0.36, 0.42, 0.17), axis=(1, 0, 0.35), mat="brass", seg=16)
        q.cyl(0.115, 0.115, (0.362, 0.42, 0.172), axis=(1, 0, 0.35), mat="glow_amber", seg=14, bevel=0)
        q.cyl(0.055, 0.13, (0.364, 0.435, 0.172), axis=(1, 0, 0.35), mat="black", seg=10, bevel=0)
        for y, r in ((-0.12, 0.36), (-0.55, 0.265)):
            q.cyl(0.092, 0.08, (r, y, 0.08), axis=(1, 0, 0.2), mat="brass", seg=14)
            q.cyl(0.064, 0.09, (r + 0.003, y, 0.081), axis=(1, 0, 0.2), mat="glass", seg=12, bevel=0)
        # The lamp it fishes with.
        q.pipe([(0, 0.4, 0.4), (0, 0.5, 0.66), (0.02, 0.8, 0.74), (0.04, 1.02, 0.6)], 0.028, "brass", 6, 3, r2=0.018)
        q.ball(0.088, (0.04, 1.04, 0.53), mat="glow_cyan", seg=10)
        # The tower, with a periscope that looks at you.
        q.slab([(-0.36, 0.36), (-0.26, 0.68), (0.1, 0.68), (0.2, 0.36)], 0.34, plane="yz", mat="orange", bevel=0.03)
        q.box((0.4, 0.42, 0.045), (0, -0.08, 0.69), mat="brass", bevel=0.01)
        q.cyl(0.032, 0.3, (0.05, -0.18, 0.82), mat="steel", seg=8, bevel=0)
        q.cyl(0.05, 0.15, (0.09, -0.18, 0.96), axis="x", mat="steel", seg=10)
        q.cyl(0.036, 0.02, (0.17, -0.18, 0.96), axis="x", mat="glass", seg=10, bevel=0)
        # Fins, and the screw, which has lost a blade.
        q.slab([(-0.55, 0.2), (-0.98, 0.52), (-0.92, 0.05), (-0.92, -0.05), (-0.98, -0.5), (-0.55, -0.2)], 0.05, plane="yz", mat="orange", bevel=0.012)
        q.slab([(0.3, 0.05), (0.52, -0.2), (0.48, -0.36), (0.3, -0.24)], 0.045, (0.0, 0, -0.18), (0, 22, 0), plane="xy", mat="orange", bevel=0.012)
        q.cyl(0.05, 0.16, (0, -1.04, 0), axis="y", mat="steel_dark", seg=8)
        for a in (20, 110, 200):
            b = math.radians(a)
            q.box((0.17, 0.03, 0.26), (math.sin(b) * 0.16, -1.08, math.cos(b) * 0.16), (0, a, 0), mat="brass", bevel=0.008, taper=(1.3, 1))
    p._placed(boat, placed((0, 0, 0), (6, 0, 0)))
    dirt(p, [(0.22, -0.2, -0.5, 0.16), (0.2, 0.25, -0.48, 0.17), (0.05, -0.62, 0.22, 0.1)], 12)
    settle(p, 0.92)


@model("prop_buried_robot", ground=False)
def robot(m):
    # A clockwork robot off somebody's shelf, and nobody has told it to stop.
    p = m.root

    def toy(q):
        for s in (-1, 1):
            q.box((0.26, 0.17, 0.09), (0.03, s * 0.12, -0.5), mat="red", bevel=0.02)
            q.box((0.13, 0.12, 0.18), (0, s * 0.12, -0.38), mat="steel", bevel=0.01)
        q.box((0.3, 0.44, 0.4), (0, 0, -0.1), mat="teal", bevel=0.03)
        q.box((0.02, 0.32, 0.2), (0.152, 0, -0.08), mat="cream", bevel=0.006)
        # The dial, the buttons and a row of rivets.
        disc(q, 0.075, 0.02, (0.166, -0.07, -0.075), "black", 14)
        disc(q, 0.06, 0.025, (0.167, -0.07, -0.075), "white", 14)
        q.beam((0.183, -0.07, -0.09), (0.183, -0.035, -0.045), (0.014, 0.008), "red", 0)
        for z, mat in ((-0.02, "red"), (-0.08, "yellow"), (-0.14, "blue")):
            q.cyl(0.024, 0.03, (0.168, 0.09, z), axis="x", mat=mat, seg=8, bevel=0)
        q.rivets([(0.15, y, z) for y in (-0.19, 0.19) for z in (0.06, -0.26)], 0.018, "x")
        # The head. One eye has gone out.
        q.cyl(0.09, 0.06, (0, 0, 0.12), mat="steel_dark", seg=10)
        q.box((0.28, 0.36, 0.25), (0, 0, 0.26), mat="teal", bevel=0.03)
        for s in (-1, 1):
            disc(q, 0.075, 0.06, (0.14, s * 0.09, 0.3), "chrome", 14)
            disc(q, 0.052, 0.075, (0.142, s * 0.09, 0.3), "glow_red" if s > 0 else "glass_dark", 12)
            q.cyl(0.05, 0.05, (0, s * 0.2, 0.26), axis="y", mat="red", seg=10)
        q.box((0.02, 0.22, 0.055), (0.142, 0, 0.18), mat="black", bevel=0)
        for i in range(5):
            q.box((0.022, 0.014, 0.055), (0.146, -0.08 + i * 0.04, 0.18), mat="chrome", bevel=0)
        q.rod((0, 0, 0.38), (0, 0.03, 0.5), 0.012, "steel", seg=6)
        q.ball(0.038, (0, 0.032, 0.51), mat="red", seg=8)
        # Its arms: one up, one down, with a claw on each.
        for s, elbow, hand in ((-1, (0.04, -0.32, -0.12), (0.1, -0.34, -0.3)), (1, (0.03, 0.33, 0.06), (0.09, 0.34, 0.24))):
            q.cyl(0.065, 0.07, (0, s * 0.24, 0.0), axis="y", mat="red", seg=10)
            q.limb((0, s * 0.25, 0.0), elbow, 0.036, "steel", seg=7)
            q.limb(elbow, hand, 0.036, "steel", seg=7)
            up = 1 if hand[2] > elbow[2] else -1
            q.cyl(0.052, 0.05, hand, mat="red", seg=10)
            for t in (-1, 1):
                q.pipe([(hand[0], hand[1] + t * 0.02, hand[2]), (hand[0], hand[1] + t * 0.065, hand[2] + up * 0.055), (hand[0], hand[1] + t * 0.03, hand[2] + up * 0.12)], 0.019, "red", 5, 2)
    p._placed(toy, placed((0, 0, 0), (-12, -6, 0)))

    def key(q):
        q.rod((0, 0, 0), (0, 0, 0.12), 0.018, "brass", seg=6)
        for s in (-1, 1):
            q.ring(0.048, 0.017, (0, s * 0.05, 0.16), axis="x", mat="brass", seg=12, sides=5)
    p._placed(key, placed((-0.05, -0.2, -0.02), (62, 0, 0)))
    dirt(p, [(0.1, -0.16, -0.54, 0.12), (0.12, 0.1, -0.55, 0.11)], 13)
    settle(p, 0.88)


@model("prop_buried_mine", ground=False)
def mine(m):
    # The way into an old mine, and a cart of what they were after.
    p = m.root
    luck = Random(14)
    # The dark: a box with no front.
    p.box((0.04, 1.0, 0.95), (-0.45, 0, -0.05), mat="black", bevel=0)
    for s in (-1, 1):
        p.box((0.75, 0.04, 0.95), (-0.1, s * 0.5, -0.05), mat="black", bevel=0)
    p.box((0.75, 1.0, 0.04), (-0.1, 0, 0.42), mat="black", bevel=0)
    p.box((0.95, 1.4, 0.07), (0.02, 0, -0.55), mat="earth", bevel=0.015)
    # The frames, one behind the other.
    for x, lean, mat in ((0.28, 3, "wood"), (-0.15, 0, "wood_dark")):
        for s in (-1, 1):
            p.beam((x, s * 0.53, -0.54), (x, s * (0.46 - lean * 0.004), 0.4), (0.13, 0.13), mat, 0.018)
            p.beam((x, s * 0.47, 0.17), (x, s * 0.24, 0.41), (0.08, 0.08), mat, 0.01)
        p.beam((x, -0.7, 0.46 - lean * 0.008), (x, 0.7, 0.46 + lean * 0.008), (0.15, 0.15), mat, 0.02)
    for i in range(4):
        p.box((0.84, 0.31, 0.05), (-0.06, -0.49 + i * 0.326, 0.555), (luck.uniform(-3, 3), 0, luck.uniform(-4, 4)), "wood_dark" if i % 2 else "wood", 0.01)
    p.rivets([(0.352, s * 0.47 + t, 0.46 + t) for s in (-1, 1) for t in (-0.03, 0.03)], 0.018, "x", "iron")
    # The rails.
    for i in range(6):
        p.box((0.075, 0.62, 0.035), (-0.33 + i * 0.155, luck.uniform(-0.02, 0.02), -0.505), (0, 0, luck.uniform(-4, 4)), "wood_dark", 0.006)
    both(lambda s: p.box((0.95, 0.035, 0.05), (0.03, s * 0.2, -0.47), mat="steel", bevel=0.006))

    def cart(q):
        q.box((0.36, 0.42, 0.05), (0, 0, -0.14), mat="iron", bevel=0.01)
        q.box((0.36, 0.42, 0.27), (0, 0, 0.0), mat="rust", bevel=0.015, taper=(1.2, 1.24))
        q.box((0.46, 0.55, 0.04), (0, 0, 0.13), mat="iron", bevel=0.01)
        q.box((0.02, 0.05, 0.25), (0.202, 0, 0.0), (0, 8, 0), mat="iron", bevel=0)
        q.rivets([(0.203, y, -0.03) for y in (-0.17, -0.08, 0.08, 0.17)], 0.018, "x", "steel")
        for x in (-0.11, 0.11):
            for s in (-1, 1):
                q.cyl(0.075, 0.045, (x, s * 0.2, -0.18), axis="y", mat="steel_dark", seg=12)
        for i in range(17):
            a, r = i * 2.4, 0.2 * math.sqrt(i / 17)
            big = luck.uniform(0.05, 0.08)
            mat = ("glow_cyan", "glow_violet", "teal", "purple", "purple")[i % 5]
            gem = [(math.cos(k * math.tau / 5) * big, math.sin(k * math.tau / 5) * big, 0) for k in range(5)] + [(0, 0, big * 1.7), (0, 0, -big)]
            q.hull(gem, (math.cos(a) * r * 0.85, math.sin(a) * r * 1.05, 0.2 + 0.09 * (1 - r / 0.2)), (luck.uniform(-35, 35), luck.uniform(-20, 45), luck.uniform(0, 90)), mat, 0)
    p._placed(cart, placed((0.2, 0, -0.19), (0, 0, 0)))
    # A lantern that somebody should have put out.
    p.box((0.13, 0.03, 0.03), (0.38, -0.49, 0.28), mat="iron", bevel=0)
    p.cyl(0.05, 0.03, (0.42, -0.49, 0.23), mat="iron", seg=8, bevel=0)
    p.cyl(0.04, 0.1, (0.42, -0.49, 0.17), mat="glow_amber", seg=8, bevel=0)
    p.cyl(0.052, 0.03, (0.42, -0.49, 0.11), mat="iron", seg=8, bevel=0)
    dirt(p, [(0.33, 0.6, -0.5, 0.13), (0.35, -0.6, -0.5, 0.12), (0.0, -0.4, 0.6, 0.1), (0.1, 0.25, 0.6, 0.09)], 15)
    settle(p)


@model("prop_buried_sewer", ground=False)
def sewer(m):
    # Everybody knows somebody whose cousin flushed one of these.
    p = m.root
    luck = Random(16)
    z0 = 0.06
    p.lathe([(0.5, -0.45), (0.5, 0.2), (0.42, 0.2), (0.42, -0.4), (0, -0.4)], (0, 0, z0), axis="x", mat="black", seg=20)
    # Two rings of bricks, the nearer one with one gone.
    for x, inner, outer, start, gone, bevel in ((0.25, 0.415, 0.585, 0, 4, 0.012), (0.06, 0.43, 0.575, 10, None, 0)):
        for i in range(18):
            if i != gone:
                a, b = start + i * 20 - 9.1, start + i * 20 + 9.1
                p.slab(arc(inner, a, b, 2) + arc(outer, b, a, 2), 0.18, (x + luck.uniform(-0.014, 0.014), 0, z0), plane="yz", mat=("rust", "rust", "rust", "rust_dark", "copper")[luck.randrange(5)] if bevel else "rust_dark", bevel=bevel)
    p.tube(0.53, 0.5, 0.09, (-0.02, 0, z0), axis="x", mat="concrete", seg=20, inside="black")
    # The ledge, and what runs over it.
    p.box((0.55, 1.36, 0.14), (0.22, 0, -0.53), mat="concrete", bevel=0.02)
    p.box((0.4, 0.46, 0.03), (0.28, 0.0, -0.455), mat="acid", bevel=0)
    p.hull([(0.49, -0.21, -0.44), (0.49, 0.18, -0.44), (0.51, -0.21, -0.44), (0.51, 0.18, -0.44), (0.49, -0.12, -0.6), (0.51, -0.1, -0.6), (0.49, 0.03, -0.56), (0.51, 0.03, -0.56)], mat="acid", bevel=0)

    def gator(q):
        # It looks along +X. The top of its head, then its lower jaw.
        q.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.35, 0.2, 0.0), (-0.35, 0.17, 0.17), (0.0, 0.2, 0.0), (-0.02, 0.15, 0.15), (0.16, 0.13, 0.08), (0.45, 0.12, 0.0), (0.45, 0.09, 0.075), (0.54, 0.07, 0.01), (0.53, 0.05, 0.06))], (0, 0, 0.02), (0, -14, 0), "green", 0.018)
        q.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.35, 0.18, 0.0), (-0.35, 0.15, -0.1), (0.0, 0.17, 0.0), (0.45, 0.1, 0.0), (0.4, 0.08, -0.06), (0.52, 0.05, 0.0))], (0, 0, -0.06), (0, 7, 0), "olive", 0.012)
        q.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.2, 0.13, -0.05), (0.4, 0.07, -0.085), (-0.2, 0.13, -0.02), (0.4, 0.07, -0.075))], (0, 0, -0.01), mat="pink", bevel=0)
        for s in (-1, 1):
            for i in range(6):
                x, y = 0.08 + i * 0.078, 0.158 - i * 0.012
                q.cyl(0.022, 0.075, (x, s * y, 0.005 + x * 0.25), axis="-z", mat="bone", r2=0.003, seg=5, bevel=0)
                if i < 5:
                    q.cyl(0.02, 0.065, (x + 0.04, s * (y - 0.03), -0.035 - x * 0.12), mat="bone", r2=0.003, seg=5, bevel=0)
            q.ball(0.075, (0.02, s * 0.115, 0.19), mat="green", seg=10)
            q.ball(0.054, (0.062, s * 0.12, 0.205), mat="glow_amber", seg=10)
            q.box((0.02, 0.018, 0.075), (0.112, s * 0.12, 0.208), mat="black", bevel=0)
            q.ball(0.03, (0.46, s * 0.045, 0.2), mat="olive", seg=8)
            for i in range(3):
                q.box((0.06, 0.05, 0.05), (-0.1 - i * 0.09, s * 0.07, 0.17 - i * 0.02), mat="olive", bevel=0, taper=(0.3, 0.3))
    p._placed(gator, placed((0.02, -0.05, -0.27), (0, 0, -24)))
    # Others, further back, who are only here to watch.
    for y, z in ((0.22, 0.24), (-0.02, 0.33)):
        for t in (-0.035, 0.035):
            p.ball(0.025, (-0.12, y + t, z0 + z), mat="glow_white", seg=6)

    # Somebody's duck.
    def duck(q):
        q.ball(0.1, (0, 0, 0), mat="yellow", squash=(0.85, 1.2, 0.75), seg=12)
        q.ball(0.068, (0, 0.06, 0.105), mat="yellow", seg=10)
        q.box((0.05, 0.06, 0.025), (0, 0.135, 0.095), mat="orange", bevel=0.006)
        q.ball(0.014, (0.058, 0.085, 0.125), mat="black", seg=6)
        q.box((0.06, 0.09, 0.05), (0, -0.12, 0.04), (-35, 0, 0), mat="yellow", bevel=0.01, taper=(0.7, 0.7))
    p._placed(duck, placed((0.37, 0.42, -0.39), (0, 0, 14)))
    dirt(p, [(0.1, -0.56, -0.44, 0.12), (0.05, 0.3, 0.62, 0.1), (0.05, -0.2, 0.64, 0.09)], 17)
    settle(p, 0.98)
