"""Two more things buried in the sides of the map, and the stones round them. See `shapes_buried_a.py`."""
from random import Random

from kit import model
from shapes_buried_a import dirt, disc, settle, tyre
from shapes_props import boulder, placed


@model("prop_stone")
def stone(m):
    # There are hundreds of these, so each is only a few faces. As wide as a tile, and always shown far smaller.
    boulder(m.root, (0, 0, 0.34), (0.5, 0.46, 0.4), Random(5), "rock", 14, 0.0)


@model("prop_buried_police_box", ground=False)
def police_box(m):
    # A blue police box. It's bigger on the inside, and the lamp is still going.
    p = m.root

    def box(q):
        q.box((0.86, 0.98, 0.1), (0, 0, -0.86), mat="blue", bevel=0.012)
        q.box((0.68, 0.8, 1.42), (0, 0, -0.12), mat="blue", bevel=0.01)
        for x in (-0.34, 0.34):
            for y in (-0.4, 0.4):
                q.box((0.11, 0.11, 1.46), (x, y, -0.1), mat="blue", bevel=0.01)
        # The sign above the doors, and the steps of the roof.
        q.box((0.84, 0.96, 0.15), (0, 0, 0.6), mat="blue", bevel=0.012)
        q.box((0.7, 0.82, 0.09), (0, 0, 0.71), mat="blue", bevel=0.012)
        q.box((0.56, 0.68, 0.07), (0, 0, 0.78), mat="blue", bevel=0.012)
        q.box((0.16, 0.16, 0.05), (0, 0, 0.83), mat="blue", bevel=0.01)
        q.cyl(0.055, 0.12, (0, 0, 0.91), mat="glow_white", seg=10, bevel=0)
        q.cyl(0.07, 0.03, (0, 0, 0.985), mat="blue", r2=0.03, seg=10, bevel=0)
        for turn in (0, 90, -90):
            half = 0.34 if turn == 0 else 0.4
            wide = 0.8 if turn == 0 else 0.68
            q._placed(lambda f: face(f, half, wide, turn == 0), placed((0, 0, 0), (0, 0, turn)))

    def face(f, out, wide, front):
        f.box((0.02, wide * 0.8, 0.09), (out + 0.08, 0, 0.6), mat="black", bevel=0)
        for i in range(9):
            if i != 4:
                f.box((0.012, wide * 0.05, 0.045), (out + 0.092, (i - 4) * wide * 0.082, 0.6), mat="glow_white", bevel=0)
        f.box((0.012, 0.018, 1.36), (out + 0.004, 0, -0.14), mat="black", bevel=0)
        each = wide * 0.5 - 0.085
        for side in (-1, 1):
            y = side * (each / 2 + 0.018)
            for row in range(4):
                z = 0.37 - row * 0.335
                f.box((0.014, each, 0.29), (out + 0.004, y, z), mat="black", bevel=0)
                if row == 0:
                    f.box((0.02, each - 0.035, 0.25), (out + 0.006, y, z), mat="glow_white", bevel=0)
                    for bar in (-1, 1):
                        f.box((0.026, 0.016, 0.25), (out + 0.008, y + bar * each / 6, z), mat="blue", bevel=0)
                    f.box((0.026, each - 0.03, 0.016), (out + 0.008, y, z), mat="blue", bevel=0)
                elif row == 1 and front and side < 0:
                    # The notice about the telephone.
                    f.box((0.024, each - 0.05, 0.23), (out + 0.006, y, z), mat="white", bevel=0)
                    for line in range(4):
                        f.box((0.028, each - 0.12, 0.014), (out + 0.006, y, z + 0.06 - line * 0.04), mat="black", bevel=0)
                else:
                    f.box((0.022, each - 0.03, 0.26), (out + 0.004, y, z), mat="blue", bevel=0.006)
        if front:
            f.box((0.04, 0.025, 0.1), (out + 0.02, 0.05, -0.1), mat="chrome", bevel=0.005)

    p._placed(box, placed((0, 0, 0), (6, 0, 0)))
    dirt(p, [(0.3, -0.5, -0.92, 0.15), (0.34, 0.42, -0.86, 0.12), (-0.05, 0.3, 0.84, 0.1)], 5)
    settle(p, 0.9)


@model("prop_buried_black_van", ground=False)
def black_van(m):
    # A black van with a red stripe. If you have a problem, and nobody else can help, start digging.
    p = m.root

    def van(q):
        side = 0.42
        body = [(-1.08, -0.34), (-1.1, 0.4), (-1.0, 0.45), (0.38, 0.45), (0.5, 0.41), (0.76, 0.1), (1.06, 0.03), (1.12, -0.05), (1.12, -0.34)]
        q.slab(body, 0.84, plane="yz", mat="black", bevel=0.03)
        q.slab([(-1.1, -0.36), (-1.115, -0.13), (1.135, -0.13), (1.135, -0.36)], 0.865, plane="yz", mat="steel_dark", bevel=0.015)
        # The stripe runs along the side, and kicks up over the back wheel to the spoiler.
        q.slab([(1.1, -0.12), (1.1, -0.04), (-0.32, -0.04), (-0.62, 0.45), (-0.86, 0.45), (-0.5, -0.12)], 0.02, (side + 0.006, 0, 0), plane="yz", mat="red", bevel=0)
        q.box((0.012, 1.6, 0.022), (side + 0.012, 0.32, -0.148), mat="red", bevel=0)
        # A big window, a door, and a mirror.
        q.slab([(0.0, 0.1), (0.0, 0.36), (0.38, 0.36), (0.6, 0.1)], 0.02, (side + 0.003, 0, 0), plane="yz", mat="steel", bevel=0)
        q.slab([(0.025, 0.12), (0.025, 0.34), (0.365, 0.34), (0.555, 0.12)], 0.03, (side + 0.003, 0, 0), plane="yz", mat="glass_dark", bevel=0)
        for y in (-0.04, 0.62):
            q.box((0.01, 0.012, 0.46), (side + 0.006, y, 0.1 if y < 0.5 else -0.1), mat="steel_dark", bevel=0)
        q.box((0.03, 0.1, 0.025), (side + 0.012, 0.06, 0.03), mat="chrome", bevel=0.004)
        q.box((0.09, 0.03, 0.1), (side + 0.05, 0.62, 0.17), mat="black")
        q.box((0.74, 0.37, 0.02), (0, 0.635, 0.268), (-50, 0, 0), mat="glass", bevel=0)
        # The spoiler on the roof, and the pipe along the side.
        q.box((0.86, 0.2, 0.035), (0, -0.98, 0.56), (-14, 0, 0), mat="red", bevel=0.01)
        for x in (-0.34, 0.34):
            q.box((0.04, 0.12, 0.12), (x, -0.98, 0.5), mat="black", bevel=0)
        q.rod((side + 0.03, -0.38, -0.36), (side + 0.03, 0.4, -0.36), 0.035, "chrome", seg=8)
        # Bars and lamps at the front. One still works.
        for x in (-0.3, 0.3):
            q.pipe([(x, 1.1, -0.34), (x, 1.24, -0.28), (x, 1.24, 0.02), (x, 1.12, 0.06)], 0.022, "chrome", 6, 2)
        for z in (-0.24, -0.02):
            q.rod((-0.34, 1.24, z), (0.34, 1.24, z), 0.022, "chrome", seg=6)
        for x in (-0.24, 0.24):
            q.cyl(0.08, 0.06, (x, 1.24, -0.12), axis="y", mat="black", seg=12)
            q.cyl(0.066, 0.07, (x, 1.245, -0.12), axis="y", mat="glow_amber" if x > 0 else "glass_dark", seg=12, bevel=0)
        # Red wheels, and one of them flat.
        for y in (-0.7, 0.72):
            disc(q, 0.27, 0.03, (side + 0.008, y, -0.34), "dark", 18)
            tyre(q, 0.235, 0.18, (side - 0.01, y, -0.36), "red")

    p._placed(van, placed((0, 0, 0), (-5, 0, 0)))
    dirt(p, [(0.34, -1.05, -0.5, 0.14), (0.34, 1.0, -0.62, 0.15), (0.3, 0.1, -0.56, 0.12), (-0.1, -0.3, 0.5, 0.12)], 6)
    settle(p, 0.95)
