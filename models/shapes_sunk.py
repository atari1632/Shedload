"""Pipes and rocks that stick out of the sides of the map. They're seen from +X, and x = 0 is where the earth is: whatever
is behind that is out of sight."""
from random import Random

from kit import model, ring_of
from shapes_props import boulder, placed


def flange(p, y, r, mat="iron", z=0.0, x=0.0):
    """Where two lengths of pipe that run along y are bolted together."""
    for s in (-1, 1):
        p.cyl(r, 0.045, (x, y + s * 0.026, z), axis="y", mat=mat, seg=14, bevel=0.006)
    for (a, b, _), _turn in ring_of(6, r * 0.8, 15):
        p.cyl(0.02, 0.13, (x + a, y, z + b), axis="y", mat="steel_dark", seg=6, bevel=0)


@model("prop_sunk_pipe", ground=False)
def pipe(m):
    # A rusty main that comes out of the earth, and goes back in.
    p = m.root
    p.pipe([(-0.55, -1.32, 0.02), (-0.2, -1.2, 0.01), (0.0, -0.95, 0), (0.02, -0.4, 0), (0.02, 0.4, 0), (0.0, 0.95, 0), (-0.2, 1.2, -0.02), (-0.55, 1.32, -0.03)], 0.135, "rust", 12, 3)
    flange(p, -0.62, 0.2, "rust_dark", x=0.015)
    flange(p, 0.7, 0.2, "rust_dark", x=0.015)
    # Somebody mended it once, with a strap.
    p.cyl(0.148, 0.24, (0.02, 0.1, 0), axis="y", mat="steel", seg=12, bevel=0.006)
    for y in (0.02, 0.18):
        p.cyl(0.156, 0.03, (0.02, y, 0), axis="y", mat="steel_dark", seg=12, bevel=0)
        p.box((0.05, 0.035, 0.07), (0.165, y, 0.05), mat="steel_dark", bevel=0.006)


@model("prop_sunk_broken", ground=False)
def broken(m):
    # An iron pipe that snapped, and nobody came.
    p = m.root

    def length(q):
        # From -0.8 to 0, where it's open.
        q.cyl(0.17, 0.52, (0, -0.54, 0), axis="y", mat="iron", seg=14, bevel=0)
        q.tube(0.17, 0.3, 0.03, (0, -0.15, 0), axis="y", mat="iron", seg=14)
        flange(q, -0.45, 0.225, "rust_dark")

    p._placed(length, placed((0.02, -0.07, 0.06), (0, 0, -6)))
    p._placed(length, placed((0.03, 0.2, -0.13), (-13, 0, 187)))
    luck = Random(4)
    for y, z, r in ((0.08, -0.2, 0.09), (0.2, -0.27, 0.06), (0.04, -0.27, 0.055)):
        boulder(p, (0.02, y, z), (r, r * 1.2, r * 0.8), luck, "earth", 10, 0)


@model("prop_sunk_drain", ground=False)
def drain(m):
    # The end of a concrete drain, with a little of what it's for.
    p = m.root
    p.tube(0.36, 0.7, 0.06, (-0.16, 0, 0), axis="x", mat="concrete", seg=22)
    p.tube(0.41, 0.14, 0.06, (0.12, 0, 0), axis="x", mat="concrete", seg=22)
    # Two bars are left of the grille.
    for y, lean in ((-0.13, 0), (0.12, 9)):
        p.rod((0.14, y, -0.3), (0.14, y + lean * 0.01, 0.3), 0.018, "rust", seg=6)
    p.pipe([(0.02, 0.02, -0.29), (0.17, 0.02, -0.3), (0.215, 0.02, -0.42), (0.2, 0.02, -0.75), (0.12, 0.02, -1.05)], 0.055, "moss", 7, 3, r2=0.012)
    p.pipe([(0.02, -0.09, -0.28), (0.175, -0.09, -0.29), (0.21, -0.09, -0.4), (0.17, -0.1, -0.62)], 0.035, "moss", 6, 3, r2=0.008)


@model("prop_sunk_valve", ground=False)
def valve(m):
    # A pipe that goes straight down, with a wheel on it. It's best left alone.
    p = m.root
    p.pipe([(-0.5, 0, 0.66), (-0.14, 0, 0.64), (0.0, 0, 0.5), (0.02, 0, 0.2), (0.02, 0, -0.25), (0.0, 0, -0.52), (-0.14, 0, -0.66), (-0.5, 0, -0.68)], 0.105, "teal", 12, 3)
    for z in (0.36, -0.38):
        for s in (-1, 1):
            p.cyl(0.165, 0.04, (0.015, 0, z + s * 0.023), mat="teal", seg=14, bevel=0.006)
    p.cyl(0.15, 0.26, (0.02, 0, 0.0), mat="iron", seg=12, bevel=0.02)
    p.cyl(0.045, 0.2, (0.2, 0, 0.0), axis="x", mat="steel", seg=8, bevel=0)
    p.ring(0.17, 0.022, (0.29, 0, 0.0), axis="x", mat="red", seg=20, sides=6)
    for (a, b, _), _turn in ring_of(5, 0.165, 20):
        p.rod((0.29, 0, 0), (0.29, a, b), 0.015, "red", seg=5)
    p.cyl(0.04, 0.05, (0.3, 0, 0), axis="x", mat="red", seg=8, bevel=0.006)
    # A gauge, in the red.
    p.cyl(0.085, 0.05, (0.13, 0.17, 0.2), (0, 0, 0), axis="x", mat="brass", seg=14, bevel=0.006)
    p.cyl(0.07, 0.056, (0.133, 0.17, 0.2), axis="x", mat="white", seg=14, bevel=0)
    p.beam((0.165, 0.17, 0.2), (0.165, 0.215, 0.225), (0.014, 0.008), "red", 0)
    p.rod((0.03, 0.05, 0.2), (0.11, 0.17, 0.2), 0.018, "brass", seg=6)


@model("prop_sunk_cables", ground=False)
def cables(m):
    # Three of them in a row. One has been dug through.
    p = m.root
    for i, (z, mat, r) in enumerate(((0.11, "black", 0.045), (0.0, "copper", 0.038))):
        p.pipe([(-0.4, -1.12, z + 0.05), (-0.06, -0.98, z + 0.02), (0.02, -0.7, z), (0.03, -0.1, z - 0.045), (0.03, 0.45, z - 0.02), (0.01, 0.85, z + 0.03), (-0.1, 1.05, z + 0.05), (-0.4, 1.14, z + 0.06)], r, mat, 8, 3)
    p.pipe([(-0.4, -1.1, -0.08), (-0.06, -0.96, -0.1), (0.02, -0.7, -0.12), (0.04, -0.3, -0.16), (0.13, -0.08, -0.26), (0.15, 0.0, -0.38)], 0.042, "orange", 8, 3)
    p.pipe([(-0.4, 1.12, -0.05), (-0.06, 0.98, -0.08), (0.02, 0.75, -0.12), (0.06, 0.45, -0.18), (0.14, 0.3, -0.3)], 0.042, "orange", 8, 3)
    for a, b in (((0.15, 0.0, -0.38), (0.16, 0.02, -0.46)), ((0.15, 0.0, -0.38), (0.19, -0.02, -0.45)), ((0.15, 0.0, -0.38), (0.13, -0.03, -0.45)), ((0.14, 0.3, -0.3), (0.17, 0.27, -0.37)), ((0.14, 0.3, -0.3), (0.14, 0.31, -0.38))):
        p.rod(a, b, 0.01, "copper", seg=4)
    for y in (-0.55, 0.62):
        p.box((0.1, 0.06, 0.36), (0.03, y, -0.01), mat="steel_dark", bevel=0.01)


@model("prop_sunk_boulder", ground=False)
def one_boulder(m):
    p = m.root
    luck = Random(12)
    boulder(p, (-0.08, 0, 0), (0.34, 0.56, 0.42), luck, "rock", 22, 0.02)
    boulder(p, (-0.05, 0.56, -0.24), (0.2, 0.22, 0.17), luck, "rock", 14, 0.014)


@model("prop_sunk_rocks", ground=False)
def rocks(m):
    p = m.root
    luck = Random(31)
    for y, z, r, mat in ((-0.42, 0.06, 0.29, "rock"), (0.08, -0.1, 0.36, "rock_dark"), (0.56, 0.1, 0.24, "rock"), (0.2, 0.32, 0.17, "rock_dark"), (-0.24, -0.34, 0.15, "rock_dark"), (0.78, -0.22, 0.13, "rock")):
        boulder(p, (-0.04, y, z), (r * 0.7, r * 1.1, r * 0.85), luck, mat, 16, 0.014)


@model("prop_sunk_ledge", ground=False)
def ledge(m):
    # Flat beds of rock, one on another, tipped a little. No two blocks are the same, or it would be a wall.
    p = m.root
    luck = Random(8)

    def beds(q):
        z = -0.3
        for wide, high, mat, at, count in ((1.35, 0.2, "rock", 0.1, 2), (1.95, 0.1, "rock_dark", -0.08, 3), (1.55, 0.24, "rock", 0.12, 2), (0.9, 0.1, "rock_dark", -0.2, 1)):
            y = at - wide / 2
            for i in range(count):
                long = wide / count * luck.uniform(0.75, 1.25)
                out = luck.uniform(0.02, 0.13)
                q.box((0.4, long - 0.02, high - 0.012), (out - 0.2, y + long / 2, z + high / 2), (0, 0, luck.uniform(-4, 4)), mat=mat, bevel=0.04)
                y += long
            z += high
    p._placed(beds, placed((0, 0, 0), (7, 0, 0)))
