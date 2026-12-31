"""Trees for the map of the world. There are hundreds of them and each is a few pixels tall, so they're
as simple as they can be: about 150 triangles, where a real one has 5,000."""
import math

from kit import model


def round_tree(m, main, light):
    """A trunk with a heap of round clumps on it, the top ones in `light`."""
    p = m.root
    p.cyl(0.09, 0.5, (0, 0, 0.22), mat="bark", r2=0.06, seg=5, bevel=0)
    for x, y, z, r, mat in ((0.2, 0.08, 0.66, 0.3, main), (-0.17, 0.2, 0.7, 0.28, main), (-0.08, -0.22, 0.68, 0.29, main), (0.03, 0.02, 1.0, 0.31, light)):
        p.ball(r, (x, y, z), (0, 0, x * 400), mat=mat, squash=(1, 1, 0.82), seg=6)


@model("prop_map_oak")
def map_oak(m):
    round_tree(m, "leaf", "leaf_light")


@model("prop_map_autumn")
def map_autumn(m):
    round_tree(m, "leaf_autumn", "leaf_light")


@model("prop_map_fir")
def map_fir(m):
    # Three skirts, each with snow lying on it.
    p = m.root
    p.cyl(0.07, 0.3, (0, 0, 0.13), mat="bark", seg=5, bevel=0)
    for i, (z, r, high) in enumerate(((0.24, 0.36, 0.5), (0.56, 0.29, 0.48), (0.88, 0.21, 0.5))):
        p.cyl(r, high, (0, 0, z + high / 2), (0, 0, i * 25), mat="leaf_dark", r2=0.02, seg=7, bevel=0)
        p.cyl(r * 0.8, high * 0.8, (0, 0, z + high * 0.64), (0, 0, i * 25 + 20), mat="snow", r2=0.012, seg=7, bevel=0)
