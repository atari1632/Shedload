"""Enemies from the Works: the machines that make the others, and the ones who tell them how."""
import math
import random

from kit import both, model, ring_of, stride
from mathutils import Euler, Matrix, Vector
from shapes_foes_a import bead, crawler, grille, studs, sweep
from shapes_foes_b import arc, eye, scuttle, sheet
from shapes_props import skin


# ---- What they have in common ----

def _clipped(line, wide):
    """An outline, cut off at -wide and wide along its first axis."""
    for s in (-1, 1):
        out = []
        for (a, b), (c, d) in zip(line, line[1:] + line[:1]):
            inside, after = a * s <= wide, c * s <= wide
            if inside:
                out.append((a, b))
            if inside != after:
                t = (s * wide - a) / (c - a)
                out.append((s * wide, b + (d - b) * t))
        line = out
    return line


def hazard(part, wide, high, at, turn=(0, 0, 0), stripes=5, thick=0.012, lean=1.0, bevel=0.003):
    """A yellow board that faces +X, with black stripes slanting across it. `turn` it as you would a grille."""
    base = Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4()

    def put(p):
        p.box((thick, wide, high), mat="yellow", bevel=bevel)
        slant = high * lean
        step = (wide + slant) / stripes
        w, h = wide / 2 - bevel, high / 2 - bevel
        for i in range(stripes):
            a = -wide / 2 - slant + (i + 0.3) * step
            line = _clipped([(a, -h), (a + step / 2, -h), (a + step / 2 + slant, h), (a + slant, h)], w)
            if len(line) > 2:
                skin(p, [(thick / 2 + 0.0025, y, z) for y, z in line], [tuple(range(len(line)))], [[Vector((1, 0, 0))] * len(line)], ["black"], [0.3])
    part._placed(put, base)


def lamp(part, at, r, mat="glow_red", rim="steel_dark"):
    """An eye that faces +X, with a third of the triangles."""
    x, y, z = at
    part.lathe([(r * 1.35, -r * 0.8), (r * 1.35, r * 0.4), (r * 1.08, r * 0.7), (r * 0.95, r * 0.3)], at, axis="x", mat=rim, seg=14)
    part.dome(r, (x + r * 0.25, y, z), axis="x", mat=mat, squash=(1, 1, 0.6), seg=12)


def hose(part, points, r=0.012, mat="rubber", seg=6, smooth=3):
    """A rubber hose through these points."""
    part.pipe(points, r, mat, seg, smooth)


def wires(part, at, ends, r=0.0065, seg=4):
    """Loose wires that come out of a hole and flop over. Each end is (x, y, z, colour), seen from the hole."""
    at = Vector(at)
    for i, (x, y, z, mat) in enumerate(ends):
        up = 0.03 + 0.012 * (i % 3)
        part.pipe([at + Vector((x * 0.08, y * 0.08, -0.012)), at + Vector((x * 0.35, y * 0.35, up)), at + Vector((x * 0.85, y * 0.85, up * 0.6 + z * 0.3)), at + Vector((x, y, z))], r, mat, seg, 2)
        part.cyl(r * 0.6, 0.016, at + Vector((x, y, z - 0.004)), mat="copper", seg=4, bevel=0)


def works_leg(hips, s, y, low, stout=1.0, by=22):
    """A worker's leg: grey, with a red knee, a red greave and a boot with a steel toe. The hip is `low` above the ground."""
    side = "left" if s > 0 else "right"
    g, w = low / 0.33, stout
    hip = hips.part("hip_" + side, (0, s * y, -0.03))
    bead(hip, 0.052 * w, (0, 0, 0), "iron", seg=10, rows=6)
    bend, ankle = Vector((0.04, s * 0.012, -0.135)) * g, Vector((-0.045, 0, -0.13)) * g
    sweep(hip, [(0, 0, 0.0, 0.042 * w), (0.022, s * 0.007, -0.075 * g, 0.049 * w), (*bend, 0.034 * w)], "works_grey", seg=10, smooth=2, square=2.5, ends=(0, 0))
    hip.hull([(x, s * q * w, z * g) for x, q, z in ((-0.045, 0.03, 0.03), (0.05, 0.03, 0.035), (0.075, 0.03, -0.085), (-0.018, 0.03, -0.095), (-0.034, 0.064, 0.018), (0.042, 0.064, 0.02), (0.062, 0.06, -0.07), (-0.008, 0.06, -0.08))], mat="works_red", bevel=0.006)
    studs(hip, [(0.004, s * 0.063 * w, 0.0), (0.03, s * 0.061 * w, -0.052 * g)], 0.009, "y" if s > 0 else "-y", "steel")
    knee = hip.part("knee_" + side, bend)
    knee.cyl(0.034 * w, 0.086 * w, axis="y", mat="iron", seg=12, bevel=0)
    knee.hull([(0.014, q * 0.046 * w, 0.032) for q in (-1, 1)] + [(0.01, q * 0.046 * w, -0.034) for q in (-1, 1)] + [(0.05 * w, q * 0.032 * w, z) for q in (-1, 1) for z in (0.02, -0.022)], mat="works_red", bevel=0.007)
    sweep(knee, [(0, 0, -0.01, 0.033 * w), (-0.024, 0, -0.06 * g, 0.041 * w), (*ankle, 0.028 * w)], "works_grey", seg=10, smooth=2, square=2.5, ends=(0, 0))
    knee.hull([(x, q * d * w, z * g) for q in (-1, 1) for x, d, z in ((0.026, 0.04, -0.036), (0.05, 0.018, -0.042), (-0.012, 0.0475, -0.04), (-0.034, 0.045, -0.078), (0.004, 0.036, -0.116), (0.018, 0.014, -0.118), (-0.036, 0.038, -0.112))], mat="works_red", bevel=0.005)
    foot = knee.part("foot_" + side, ankle)
    deep = low - (0.135 + 0.13) * g
    foot.cyl(0.027 * w, 0.075 * w, axis="y", mat="iron", seg=10, bevel=0)
    foot.box((0.2 * w, 0.112 * w, 0.02), (0.026 * w, 0, 0.01 - deep), mat="rubber", bevel=0.005)
    foot.hull([(x * w, q * d * w, z) for q in (-1, 1) for x, d, z in ((-0.064, 0.046, 0.016 - deep), (0.1, 0.05, 0.016 - deep), (-0.06, 0.036, 0.008), (0.034, 0.036, 0.004), (0.07, 0.044, 0.045 - deep), (-0.068, 0.042, 0.04 - deep))], mat="works_grey", bevel=0.007)
    foot.dome(0.052 * w, (0.076 * w, 0, 0.016 - deep), mat="steel", squash=(0.95, 1.02, 0.95), seg=12)
    stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=by, lift=36)
    return foot


def fist(part, at, s, mat="leather", r=1.0):
    """A glove, closed round something that points along X."""
    x, y, z = at
    part.box((0.066 * r, 0.05 * r, 0.062 * r), at, mat=mat, bevel=0.012)
    for i in range(3):
        part.box((0.018 * r, 0.026 * r, 0.05 * r), (x + (i - 1) * 0.0215 * r, y + s * 0.022 * r, z - 0.004), mat=mat, bevel=0.005)
    part.box((0.045 * r, 0.02 * r, 0.02 * r), (x + 0.012, y - s * 0.02 * r, z + 0.03 * r), mat=mat, bevel=0.005)


# ---- Workers ----

@model("foe_arc_welder")
def arc_welder(m):
    # A man-sized welder in a leather apron, with both his bottles on his back and the torch already lit.
    hips = m.part("hips", (0, 0, 0.36))
    hips.bobs(0.016)
    hips.box((0.17, 0.23, 0.075), (0, 0, -0.012), mat="works_red", bevel=0.014, taper=(1.05, 1.05))
    hips.box((0.1, 0.12, 0.07), (0, 0, -0.06), mat="works_red", bevel=0.012, taper=(1.2, 1.2))
    torso = hips.part("torso", (0, 0, 0.035))
    torso.sways("x", 1.4, 2.6)
    line = [(0, 0, -0.01, 0.112, 0.088), (0.004, 0, 0.08, 0.142, 0.108), (0.004, 0, 0.18, 0.172, 0.122), (0, 0, 0.245, 0.15, 0.108), (0, 0, 0.275, 0.09, 0.075)]
    sweep(torso, line, "works_grey", seg=14, smooth=2, square=2.9, ends=(0, 0))
    torso.box((0.2, 0.25, 0.035), (0, 0, 0.0), mat="leather", bevel=0.006)
    # The apron, with a burn for every mistake.
    apron = torso.part("apron", (0.1, 0, 0.17))
    apron.sways("y", 1.6, 1.9)

    def front(y, z):
        return 0.03 + (0.012 if z < -0.15 else 0) + (0.0 if z > -0.15 else (-0.15 - z) * 0.1) - 3.2 * y * y - max(0, -z - 0.05) * max(0, 0.15 + z) * 0.6
    apron_rows = ((0.03, 0.062), (-0.03, 0.078), (-0.1, 0.108), (-0.16, 0.118), (-0.25, 0.122), (-0.335, 0.108))
    grid = [[(front(wide * k / 3, z), wide * k / 3, z) for k in range(-3, 4)] for z, wide in reversed(apron_rows)]
    sheet(apron, grid, 0.012, "leather", 0.003)
    for y, z, r in ((-0.05, -0.22, 0.02), (0.062, -0.13, 0.014), (0.03, -0.29, 0.016), (-0.03, -0.06, 0.011)):
        apron.cyl(r, 0.006, (front(y, z) + 0.001, y, z), (0, 0, -y * 340), axis="x", mat="char", seg=8, bevel=0)
    apron.box((0.02, 0.11, 0.075), (front(0, -0.2) + 0.008, 0.045, -0.2), mat="wood_dark", bevel=0.006)
    for i, y in enumerate((0.02, 0.045, 0.066)):
        apron.rod((front(0, -0.2) + 0.008, y, -0.2), (front(0, -0.2) + 0.022, y - 0.012 + i * 0.008, -0.115 + 0.012 * (i % 2)), 0.0055, "copper" if i == 1 else "steel", seg=5)

    def side(s):
        name = "left" if s > 0 else "right"
        torso.pipe([(0.128, s * 0.052, 0.19), (0.07, s * 0.075, 0.272), (-0.05, s * 0.07, 0.27), (-0.115, s * 0.04, 0.17)], 0.012, "leather", 5, 2)
        torso.cyl(0.05, 0.05, (0, s * 0.172, 0.195), axis="y", mat="iron", seg=12, bevel=0)
        arm = torso.part("arm_" + name, (0, s * 0.205, 0.195))
        # A round red shoulder with a rim to it.
        arm.dome(0.088, (0, -s * 0.012, -0.012), (-s * 38, 0, 0), "works_red", (1.05, 0.95, 1), 16)
        arm.ring(0.087, 0.0105, (0, -s * 0.012, -0.012), (-s * 38, 0, 0), mat="steel_dark", seg=18, sides=5)
        bead(arm, 0.045, (0, 0, -0.02), "iron", seg=10)
        if s > 0:
            elbow_at, hand_at = Vector((0.045, 0.03, -0.13)), Vector((0.135, -0.03, 0.055))
        else:
            elbow_at, hand_at = Vector((-0.02, -0.035, -0.135)), Vector((0.065, 0.012, -0.115))
        sweep(arm, [(0, 0, -0.02, 0.036), (*(elbow_at * 0.55), 0.042), (*elbow_at, 0.032)], "works_grey", seg=9, smooth=2, square=2.4, ends=(0, 0))
        elbow = arm.part("elbow_" + name, elbow_at)
        elbow.cyl(0.036, 0.075, axis="y", mat="iron", seg=12, bevel=0)
        elbow.cyl(0.015, 0.088, axis="y", mat="steel", seg=6, bevel=0)
        sweep(elbow, [(*(hand_at * 0.1), 0.034), (*(hand_at * 0.5), 0.042), (*(hand_at * 0.86), 0.036)], "leather", seg=10, smooth=2, square=2.6, ends=(0, 0))
        way = hand_at.normalized()
        elbow.cyl(0.046, 0.018, hand_at * 0.28, axis=way, mat="wood_dark", seg=12, bevel=0)
        elbow.hull([hand_at * t + Vector((0, s * q, 0)) + way.cross(Vector((0, s, 0))) * h for t in (0.36, 0.84) for q, h in ((0.03, 0.026), (0.03, -0.026), (0.05, 0.016), (0.05, -0.016))], mat="works_red", bevel=0.005)
        return arm, elbow, hand_at
    arm, hand, at = side(1)
    arm.sways("y", 3, 2.3)
    # The torch. The flame is as long as his arm.
    torch = hand.part("torch", at + Vector((0.008, 0, 0)), (0, -16, 0))
    fist(torch, (0, 0, 0), 1)
    torch.cyl(0.017, 0.15, (0.005, 0, 0), axis="x", mat="brass", seg=10, bevel=0)
    torch.cyl(0.024, 0.03, (0.058, 0, 0), axis="x", mat="brass", seg=8, bevel=0)
    both(lambda s: torch.cyl(0.013, 0.018, (0.058, s * 0.026, 0), axis="y", mat="red" if s > 0 else "blue", seg=8, bevel=0))
    torch.pipe([(0.06, 0, 0), (0.12, 0, 0.002), (0.158, 0, 0.016), (0.18, 0, 0.045)], 0.0105, "copper", 7, 2)
    torch.cyl(0.017, 0.032, (0.1885, 0, 0.06), axis=(0.5, 0, 0.87), mat="copper", r2=0.012, seg=10, bevel=0)
    flame = torch.part("flame", (0.196, 0, 0.074), (0, 22, 0))
    flame.sways("y", 5, 0.23)
    sweep(flame, [(0, 0, -0.006, 0.013), (0.0, 0, 0.03, 0.033), (0.004, 0, 0.082, 0.03), (0.0, 0, 0.14, 0.014), (0.008, 0, 0.2, 0.002)], "glow_blue", seg=8, smooth=2, ends=(0.4, 0.4))
    sweep(flame, [(0.012, -0.012, 0.0, 0.01), (0.02, -0.018, 0.034, 0.026), (0.018, -0.015, 0.085, 0.02), (0.008, -0.006, 0.142, 0.004)], "glow_cyan", seg=8, smooth=2, ends=(0.5, 0.5))
    sweep(flame, [(0.022, -0.022, 0.004, 0.01), (0.03, -0.028, 0.034, 0.022), (0.027, -0.023, 0.078, 0.016), (0.017, -0.014, 0.125, 0.002)], "glow_white", seg=8, smooth=2, ends=(0.5, 0.5))
    m.joint("muzzle", (0.0, 0, 0.08), on=flame)
    hose(torch, [(-0.065, 0.006, 0), (-0.095, 0.016, -0.055), (-0.135, 0.034, -0.082), (-0.158, 0.036, -0.02)], 0.0085, "red", 5, 2)
    hose(torch, [(-0.065, -0.006, 0), (-0.09, 0.0, -0.075), (-0.135, 0.014, -0.105), (-0.158, 0.022, -0.02)], 0.0085, "cloth_blue", 5, 2)
    arm, hand, at = side(-1)
    arm.swings("y", 12, 0.0)
    fist(hand, at, -1)
    # In the other hand, a chipping hammer.
    hand.cyl(0.011, 0.17, at + Vector((0.035, 0, 0)), axis="x", mat="wood", seg=7, bevel=0)
    hand.hull([at + Vector(p) for p in ((0.1, -0.014, -0.016), (0.1, 0.014, -0.016), (0.132, -0.014, -0.016), (0.132, 0.014, -0.016), (0.1, -0.014, 0.02), (0.1, 0.014, 0.02), (0.132, -0.014, 0.02), (0.132, 0.014, 0.02), (0.112, -0.003, 0.075), (0.118, 0.003, 0.075), (0.116, -0.016, -0.05), (0.116, 0.016, -0.05))], mat="steel", bevel=0.003)
    # Two bottles in a frame, one of each.
    for y, mat, top in ((0.062, "works_red", "works_red"), (-0.062, "black", "white")):
        torso.lathe([(0, -0.085), (0.05, -0.085), (0.056, -0.075), (0.056, 0.17), (0.0545, 0.172)], (-0.185, y, 0.03), mat=mat, seg=14)
        torso.lathe([(0.0545, 0.168), (0.055, 0.19), (0.046, 0.215), (0.028, 0.233), (0, 0.238)], (-0.185, y, 0.03), mat=top, seg=14)
        torso.cyl(0.015, 0.045, (-0.185, y, 0.28), mat="brass", seg=8, bevel=0)
        torso.cyl(0.022, 0.012, (-0.185, y, 0.306), mat="brass", seg=8, bevel=0.002)
        torso.cyl(0.021, 0.02, (-0.215, y * 1.15, 0.283), axis=(-1, 0.3 if y > 0 else -0.3, 0.3), mat="brass", seg=10, bevel=0)
        torso.cyl(0.016, 0.006, (-0.226, y * 1.2, 0.286), axis=(-1, 0.3 if y > 0 else -0.3, 0.3), mat="white", seg=10, bevel=0)
    for z in (0.0, 0.15):
        torso.box((0.128, 0.25, 0.026), (-0.18, 0, z), mat="steel_dark", bevel=0.01)
    torso.box((0.13, 0.25, 0.018), (-0.18, 0, -0.062), mat="steel_dark", bevel=0.005)
    torso.box((0.05, 0.16, 0.2), (-0.12, 0, 0.09), mat="iron", bevel=0.006)
    for y, mat, up in ((0.062, "red", 0.0), (-0.062, "cloth_blue", 0.02)):
        hose(torso, [(-0.185, y, 0.285), (-0.14, y + 0.045, 0.34 + up), (-0.05, 0.13 + y * 0.2, 0.33 + up), (0.0, 0.175 + y * 0.15, 0.275 + up * 0.5), (0.01, 0.2 + y * 0.1, 0.22)], 0.0095, mat, 5, 2)
    # The mask. Behind the slot, something that never blinks.
    head = torso.part("head", (0.012, 0, 0.275))
    head.sways("z", 7, 3.4)
    head.cyl(0.05, 0.06, (0, 0, 0.0), mat="iron", seg=12, bevel=0)
    head.ball(0.096, (-0.004, 0, 0.092), mat="works_red", squash=(1.0, 0.98, 1.06), seg=16)
    head.slab([(math.cos(a) * 0.112 - 0.004, math.sin(a) * 0.114 + 0.094) for a in (math.radians(d) for d in range(60, 201, 20))] + [(math.cos(a) * 0.09 - 0.004, math.sin(a) * 0.09 + 0.094) for a in (math.radians(d) for d in range(200, 59, -20))], 0.022, plane="xz", mat="steel_dark", bevel=0.003)
    grid = []
    for r, z in ((0.066, -0.062), (0.096, -0.04), (0.112, 0.02), (0.122, 0.09), (0.12, 0.15), (0.102, 0.19), (0.07, 0.212)):
        rows_ = []
        for k in range(9):
            a = math.radians(-86 + 172 * k / 8)
            rows_.append((abs(math.cos(a)) ** 0.75 * r * 1.06, math.copysign(abs(math.sin(a)) ** 0.8, a) * max(r, 0.092) * 0.98, z - (max(z - 0.1, 0) * 0.75 * math.sin(a) ** 2)))
        grid.append(rows_)
    sheet(head, grid, 0.014, "works_grey", 0.004)
    head.box((0.034, 0.142, 0.082), (0.122, 0, 0.108), mat="steel_dark", bevel=0.007)
    head.box((0.016, 0.116, 0.056), (0.136, 0, 0.108), mat="black", bevel=0.003)
    head.box((0.012, 0.096, 0.024), (0.141, 0, 0.108), mat="glow_red", bevel=0.003)
    studs(head, [(0.137, y, z) for y in (-0.06, 0.06) for z in (0.076, 0.14)], 0.007, "x", "steel")
    for z in (0.03, 0.008, -0.014):
        head.box((0.014, 0.05 + z * 0.5, 0.009), (0.114 + (z - 0.02) * 0.14, 0, z), mat="black", bevel=0)
    for s in (-1, 1):
        head.cyl(0.03, 0.03, (0.0, s * 0.104, 0.1), axis="y", mat="iron", seg=8, bevel=0)
        head.cyl(0.014, 0.044, (0.0, s * 0.104, 0.1), axis="y", mat="brass", seg=6, bevel=0)
    both(lambda s: works_leg(hips, s, 0.09, 0.33))


@model("foe_nailer")
def nailer(m):
    # All shoulders and no neck, with an air bottle, a drum of nails and somewhere to put them.
    hips = m.part("hips", (0, 0, 0.35))
    hips.bobs(0.016)
    hips.box((0.18, 0.24, 0.08), (0, 0, -0.008), mat="works_red", bevel=0.014)
    hips.box((0.11, 0.12, 0.07), (0.005, 0, -0.06), mat="works_red", bevel=0.012, taper=(1.2, 1.2))
    torso = hips.part("torso", (0, 0, 0.04))
    torso.sways("x", 1.3, 2.9)
    # A waist of red hoops under a chest like a safe.
    for i in range(3):
        torso.lathe([(0, -0.016), (0.098 + i * 0.012, -0.016), (0.108 + i * 0.012, 0), (0.098 + i * 0.012, 0.016), (0, 0.016)], (0, 0, 0.012 + i * 0.028), mat="works_red" if i != 1 else "rust_dark", seg=16)
    torso.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.1, 0.1, 0.085), (0.145, 0.14, 0.16), (0.135, 0.165, 0.27), (0.075, 0.13, 0.325), (-0.09, 0.1, 0.085), (-0.13, 0.15, 0.17), (-0.125, 0.165, 0.28), (-0.07, 0.13, 0.33))], mat="works_grey", bevel=0.014)
    torso.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.14, 0.1, 0.13), (0.158, 0.118, 0.175), (0.15, 0.13, 0.245), (0.125, 0.1, 0.12), (0.12, 0.13, 0.25))], mat="steel", bevel=0.006)
    studs(torso, [(0.152, s * 0.105, z) for s in (-1, 1) for z in (0.17, 0.235)], 0.009, "x", "steel_dark")
    grille(torso, (0.1, 0.045), 3, (0.157, 0, 0.2), frame="steel_dark", slat="iron")
    # A head pulled in as far as it goes.
    head = torso.part("head", (0.045, 0, 0.3))
    head.sways("z", 9, 2.7)
    head.lathe([(0, 0), (0.1, 0), (0.108, 0.012), (0.1, 0.026), (0, 0.026)], (0, 0, -0.005), mat="works_red", seg=18, bevel=0.003)
    head.dome(0.09, (0, 0, 0.018), mat="works_grey", squash=(1.08, 1, 1.0), seg=16)
    head.slab([(-0.1, 0.02), (0.1, 0.02), (0.085, 0.066), (0.05, 0.1), (0.0, 0.116), (-0.05, 0.1), (-0.085, 0.066)], 0.026, plane="xz", mat="works_red", bevel=0.005)
    arc(head, [(0.099, 0.026), (0.092, 0.062)], -62, 62, 0.02, mat="black", steps=8, bevel=0)
    eye(head, (0.09, -0.028, 0.046), 0.02, axis=(1, -0.3, 0.1), rim="steel_dark")
    bead(head, 0.009, (0.094, 0.036, 0.047), "glow_red", seg=6, rows=4)

    def shoulder(s):
        torso.cyl(0.058, 0.05, (0, s * 0.172, 0.24), axis="y", mat="iron", seg=12, bevel=0)
        arm = torso.part("arm_" + ("left" if s > 0 else "right"), (0, s * 0.215, 0.24))
        arm.hull([(x, s * y, z) for x, y, z in ((-0.1, -0.03, 0.0), (0.1, -0.03, 0.0), (-0.1, -0.03, 0.075), (0.1, -0.03, 0.075), (-0.075, -0.02, 0.105), (0.075, -0.02, 0.105), (-0.095, 0.055, 0.05), (0.095, 0.055, 0.05), (-0.1, 0.075, -0.05), (0.1, 0.075, -0.05), (-0.09, 0.04, -0.05), (0.09, 0.04, -0.05))], mat="works_red", bevel=0.01)
        arm.box((0.13, 0.05, 0.016), (0, s * 0.0, 0.1), (-s * 18, 0, 0), mat="works_grey", bevel=0.005)
        studs(arm, [(x, s * 0.078, -0.03) for x in (-0.075, 0, 0.075)], 0.01, "y" if s > 0 else "-y", "steel")
        bead(arm, 0.05, (0, s * 0.012, -0.02), "iron", seg=10)
        return arm
    # The right arm holds a hammer, in case of a power cut.
    arm = shoulder(-1)
    arm.swings("y", 11, 0.0)
    sweep(arm, [(0, -0.015, -0.02, 0.042), (-0.012, -0.025, -0.09, 0.05), (-0.022, -0.032, -0.155, 0.036)], "works_grey", seg=10, smooth=2, square=2.5, ends=(0, 0))
    elbow = arm.part("elbow_right", (-0.022, -0.032, -0.16))
    elbow.cyl(0.04, 0.08, axis="y", mat="iron", seg=12, bevel=0)
    sweep(elbow, [(0.01, 0, -0.01, 0.036), (0.045, 0.008, -0.055, 0.046), (0.08, 0.014, -0.098, 0.036)], "works_red", seg=10, smooth=2, square=2.6, ends=(0, 0))
    at = Vector((0.1, 0.016, -0.12))
    fist(elbow, at, -1, "steel_dark", 1.15)
    elbow.cyl(0.0135, 0.21, at + Vector((0.045, 0, 0)), axis="x", mat="wood", seg=8, bevel=0)
    elbow.box((0.036, 0.034, 0.05), at + Vector((0.14, 0, 0.005)), mat="steel", bevel=0.004)
    elbow.cyl(0.023, 0.035, at + Vector((0.14, 0, -0.035)), mat="steel", seg=10, bevel=0.004)
    both(lambda s: elbow.pipe([at + Vector((0.14, s * 0.008, 0.02)), at + Vector((0.14, s * 0.012, 0.055)), at + Vector((0.122, s * 0.018, 0.082))], 0.0085, "steel", 5, 2, r2=0.004))
    # The left arm is the nail gun.
    arm = shoulder(1)
    arm.sways("y", 2.0, 2.2)
    sweep(arm, [(0, 0.01, -0.02, 0.044), (-0.02, 0.02, -0.09, 0.048), (-0.03, 0.025, -0.14, 0.038)], "works_grey", seg=10, smooth=2, square=2.5, ends=(0, 0))
    gun = arm.part("gun", (-0.03, 0.028, -0.15))
    gun.cyl(0.044, 0.1, axis="y", mat="iron", seg=12, bevel=0)
    gun.cyl(0.02, 0.114, axis="y", mat="steel", seg=6, bevel=0)
    gun.box((0.27, 0.1, 0.1), (0.115, 0, 0.012), mat="gunmetal", bevel=0.012)
    gun.box((0.2, 0.108, 0.034), (0.1, 0, 0.052), mat="works_red", bevel=0.008, taper=(0.9, 0.75))
    hazard(gun, 0.1, 0.034, (0.17, 0.052, 0.012), (0, 0, 90), 4, 0.008)
    hazard(gun, 0.1, 0.034, (0.17, -0.052, 0.012), (0, 0, -90), 4, 0.008)
    # Four nails, stacked on the slant.
    gun.hull([(x, y, z) for x in (0.24, 0.31) for y, z in ((-0.066, -0.036), (-0.066, 0.004), (-0.036, -0.045), (0.066, 0.054), (0.066, 0.014), (0.036, 0.062))], mat="steel_dark", bevel=0.006)
    for i in range(4):
        y, z = (i - 1.5) * 0.031, 0.008 + (i - 1.5) * 0.022
        gun.cyl(0.0175, 0.02, (0.314, y, z), axis="x", mat="black", seg=8, bevel=0)
        gun.cyl(0.011, 0.15, (0.385, y, z), axis="x", mat="chrome", seg=7, bevel=0)
        gun.cyl(0.011, 0.04, (0.48, y, z), axis="x", mat="chrome", r2=0.001, seg=7, bevel=0)
    m.joint("muzzle", (0.5, 0, 0.008), on=gun)
    # The drum under it, with the heads showing.
    drum = gun.part("drum", (0.075, 0.0, -0.118))
    drum.sways("y", 5, 0.8)
    drum.lathe([(0, -0.05), (0.098, -0.05), (0.106, -0.042), (0.106, -0.03), (0.098, -0.026), (0.098, 0.026), (0.106, 0.03), (0.106, 0.042), (0.098, 0.05), (0, 0.05)], axis="y", mat="works_grey", seg=22)
    for s in (-1, 1):
        drum.cyl(0.074, 0.01, (0, s * 0.05, 0), axis="y", mat="cardboard", seg=18, bevel=0)
        drum.cyl(0.024, 0.02, (0, s * 0.054, 0), axis="y", mat="iron", seg=8, bevel=0.003)
        for (x, z, _), _a in ring_of(9, 0.052):
            drum.cyl(0.0105, 0.009, (x, s * 0.057, z), axis="y", mat="steel", seg=6, bevel=0)
    for (x, z, _), a in ring_of(12, 0.1):
        drum.box((0.012, 0.05, 0.016), (x, 0, z), (0, -a, 0), "steel_dark", 0)
    gun.box((0.07, 0.07, 0.05), (0.075, 0, -0.03), mat="iron", bevel=0.006)
    # Its air, and a plank over the hole where the last lot went in.
    torso.cyl(0.058, 0.27, (-0.165, 0, 0.09), axis="y", mat="works_red", seg=16, bevel=0.014)
    for y in (-0.07, 0.07):
        torso.ring(0.059, 0.008, (-0.165, y, 0.09), axis="y", mat="steel_dark", seg=16, sides=5)
        torso.box((0.07, 0.03, 0.05), (-0.115, y, 0.1), mat="iron", bevel=0.004)
    torso.cyl(0.024, 0.02, (-0.215, 0.0, 0.118), axis=(-1, 0, 0.6), mat="brass", seg=12, bevel=0)
    torso.cyl(0.018, 0.008, (-0.224, 0.0, 0.1235), axis=(-1, 0, 0.6), mat="white", seg=10, bevel=0)
    hose(torso, [(-0.165, 0.135, 0.09), (-0.165, 0.185, 0.1), (-0.13, 0.23, 0.15), (-0.09, 0.235, 0.16)], 0.012, "rubber", 6, 3)
    hose(gun, [(-0.05, -0.012, 0.075), (-0.085, 0.0, 0.055), (-0.07, 0.01, 0.015), (-0.01, 0.0, 0.0)], 0.012, "rubber", 6, 2)
    for i, (y, z, tilt) in enumerate(((-0.055, 0.225, 2), (0.024, 0.23, -3), (0.082, 0.222, 1))):
        torso.box((0.018, 0.074 if i < 2 else 0.036, 0.19 - 0.02 * i), (-0.14, y, z), (tilt, 0, 0), mat="wood" if i != 1 else "wood_dark", bevel=0.004)
    luck = random.Random(6)
    for i in range(13):
        torso.cyl(0.0085, 0.007, (-0.151, luck.uniform(-0.085, 0.092), luck.choice((0.16, 0.175, 0.29, 0.3)) + luck.uniform(-0.01, 0.012)), axis="-x", mat="steel", seg=6, bevel=0)
    feet = []
    both(lambda s: feet.append(works_leg(hips, s, 0.1, 0.32, 1.12, 20)))
    # One of them went through its boot.
    feet[1].rod((0.055, -0.012, -0.03), (0.047, -0.02, 0.055), 0.0055, "chrome", seg=5)
    feet[1].cyl(0.0145, 0.007, (0.0468, -0.0202, 0.056), axis=(-0.1, -0.1, 1), mat="chrome", seg=7, bevel=0)


# ---- What isn't finished ----

def half_chest(p, at, g=1.0, lamp=True):
    """The top half of a robot that nobody has put the front, the arms or the head on yet. `at` is its waist."""
    def put(q):
        q.lathe([(0, 0), (0.05, 0), (0.056, 0.02), (0.05, 0.034), (0, 0.034)], mat="iron", seg=12)
        # Half a drum round the back, and its works showing in front.
        profile = [(0.062, 0.03), (0.088, 0.07), (0.1, 0.13), (0.094, 0.185), (0.066, 0.212)]
        arc(q, profile, 42, 318, 0.012, mat="works_grey", steps=10, bevel=0)
        arc(q, [(r + 0.006, z) for r, z in profile[1:3]], 300, 326, 0.018, mat="works_red", steps=2, bevel=0)
        arc(q, [(0.104, 0.125), (0.102, 0.143)], 42, 318, 0.014, mat="steel_dark", steps=10, bevel=0)
        q.cyl(0.05, 0.17, (-0.012, 0, 0.115), mat="dark", seg=10, bevel=0)
        for z in (0.07, 0.1, 0.16, 0.185):
            q.pipe([(0.052, -0.066, z), (0.086, -0.028, z - 0.004), (0.086, 0.028, z - 0.004), (0.052, 0.066, z)], 0.0075, "steel", 5, 2)
        q.lathe([(0.066, 0.2), (0.07, 0.212), (0.05, 0.226), (0.036, 0.226), (0.036, 0.205)], mat="steel_dark", seg=14)
        q.cyl(0.036, 0.008, (0, 0, 0.21), mat="dark", seg=12, bevel=0)
        if lamp:
            q.cyl(0.036, 0.04, (0.07, 0, 0.13), axis="x", mat="steel_dark", seg=12, bevel=0)
            q.dome(0.03, (0.088, 0, 0.13), axis="x", mat="glow_red", squash=(1, 1, 0.7), seg=12)
        for s in (-1, 1):
            q.ring(0.034, 0.012, (0, s * 0.096, 0.15), axis="y", mat="copper", seg=12, sides=5)
            q.cyl(0.032, 0.016, (0, s * 0.092, 0.15), axis="y", mat="dark", seg=12, bevel=0)
    p._placed(put, Matrix.Translation(Vector(at)) @ Matrix.Scale(g, 4))


@model("foe_half_made")
def half_made(m):
    # It got up before anybody had finished it. A job ticket hangs where its left arm should be.
    hips = m.part("hips", (0, 0, 0.29))
    hips.bobs(0.014)
    hips.cyl(0.036, 0.15, (0, 0, -0.012), axis="y", mat="steel_dark", seg=12, bevel=0)
    hips.box((0.075, 0.09, 0.05), (0, 0, 0.0), mat="works_grey", bevel=0.01)
    hips.rod((0, 0, 0), (0, 0, 0.09), 0.02, "steel", seg=8)
    for i in range(3):
        hips.ring(0.021, 0.009, (0, 0, 0.034 + i * 0.018), mat="iron", seg=10, sides=5)
    both(lambda s: hips.rod((-0.02, s * 0.03, 0.01), (-0.03, s * 0.036, 0.1), 0.0075, "chrome", seg=6))
    chest = hips.part("chest", (0, 0, 0.078), (0, 8, 0))
    chest.sways("x", 3.5, 1.7)
    half_chest(chest, (0, 0, 0))
    # Its neck, and everything that was going to go in its head.
    neck = chest.part("neck", (0, 0, 0.215))
    neck.sways("y", 9, 1.1)
    wires(neck, (0, 0, 0), ((0.1, 0.02, -0.035, "red"), (0.055, -0.085, -0.02, "yellow"), (-0.06, 0.07, -0.05, "cloth_blue"), (-0.085, -0.04, 0.0, "black"), (0.03, 0.06, 0.03, "green"), (-0.02, -0.035, 0.05, "red")))
    neck.coil((0.004, 0.006, -0.01), (0.03, 0.016, 0.05), 0.012, 4, 0.0035, "steel", 4)
    # No arm on the left: a socket, some wires and the ticket.
    stump = chest.part("stump", (0, 0.1, 0.15))
    stump.sways("x", 10, 0.9)
    for x, y, z, mat in ((0.03, 0.05, -0.1, "red"), (-0.02, 0.045, -0.075, "yellow"), (0.0, 0.06, -0.05, "black")):
        stump.pipe([(x * 0.3, -0.006, 0), (x * 0.5, y * 0.8, 0.01), (x, y * 1.1, z * 0.5), (x, y, z)], 0.0065, mat, 4, 2)
        stump.cyl(0.004, 0.014, (x, y, z - 0.005), mat="copper", seg=4, bevel=0)
    stump.pipe([(-0.028, 0.0, 0.03), (-0.034, 0.045, 0.01), (-0.034, 0.05, -0.05)], 0.003, "rope", 4, 2)
    stump.slab([(-0.03, 0.0), (0.03, 0.0), (0.03, -0.062), (0.0, -0.084), (-0.03, -0.062)], 0.006, (-0.034, 0.05, -0.04), (0, 0, 20), plane="xz", mat="cardboard", bevel=0)
    for z in (-0.03, -0.043, -0.056):
        stump.box((0.036, 0.0085, 0.005), (-0.034, 0.05, -0.04 + z), (0, 0, 20), mat="black", bevel=0)
    # One on the right, a size too big, with a claw.
    arm = chest.part("arm", (0, -0.106, 0.15))
    arm.swings("y", 16, 0.0)
    bead(arm, 0.034, (0, -0.006, 0), "iron", seg=10)
    arm.beam((0, -0.01, 0), (-0.02, -0.03, -0.12), (0.032, 0.036), mat="works_grey", bevel=0.006)
    arm.rod((0.02, -0.02, -0.02), (0.006, -0.032, -0.11), 0.008, "chrome", seg=6)
    fore = arm.part("fore", (-0.02, -0.03, -0.125))
    fore.sways("y", 5, 1.4)
    fore.cyl(0.027, 0.055, axis="y", mat="iron", seg=10, bevel=0)
    fore.rod((0, 0, 0), (0.095, 0.0, -0.045), 0.0165, "steel", seg=8)
    fore.cyl(0.031, 0.03, (0.092, 0, -0.043), axis=(0.9, 0, -0.42), mat="works_red", seg=10, bevel=0)
    for a in (90, 210, 330):
        w = math.radians(a)
        on, up = Vector((0.905, 0, -0.425)), Vector((0.425, 0, 0.905))
        out = Vector((0, math.cos(w), 0)) + up * math.sin(w)
        palm = Vector((0.1, 0, -0.047))
        fore.pipe([palm + out * 0.02, palm + out * 0.043 + on * 0.026, palm + out * 0.034 + on * 0.06, palm + out * 0.008 + on * 0.08], 0.0095, "steel", 5, 2, r2=0.004)
    m.joint("muzzle", (0.17, 0, -0.08), on=fore)

    def leg(s):
        side = "left" if s > 0 else "right"
        hip = hips.part("hip_" + side, (0, s * 0.082, -0.012))
        hip.cyl(0.036, 0.05, axis="y", mat="iron", seg=12, bevel=0)
        bend, ankle = Vector((0.032, s * 0.008, -0.115)), Vector((-0.045, 0, -0.112))
        if s > 0:      # Only this one got its cover.
            sweep(hip, [(0, 0, 0.0, 0.034), (0.014, 0.004, -0.06, 0.042), (*bend, 0.03)], "works_grey", seg=10, smooth=2, square=2.6)
            hip.box((0.05, 0.012, 0.055), (0.012, 0.04, -0.045), (0, -14, 0), mat="works_red", bevel=0.004)
        else:
            hip.rod((0, 0, 0), bend, 0.017, "steel", seg=8)
            hip.rod((0.026, -0.012, -0.004), bend + Vector((0.018, -0.006, 0.014)), 0.0085, "chrome", seg=6)
            hip.pipe([(-0.02, -0.01, 0.0), (-0.03, -0.018, -0.05), (0.0, -0.014, -0.11)], 0.007, "red", 5, 2)
        knee = hip.part("knee_" + side, bend)
        knee.cyl(0.027, 0.055, axis="y", mat="iron", seg=10, bevel=0)
        knee.cyl(0.011, 0.066, axis="y", mat="steel", seg=6, bevel=0)
        knee.beam((0, 0, 0), ankle, (0.026, 0.03), mat="works_grey", taper=(0.8, 0.8), bevel=0.005)
        knee.rod((-0.02, 0, -0.012), ankle + Vector((-0.012, 0, 0.03)), 0.007, "chrome", seg=6)
        foot = knee.part("foot_" + side, ankle)
        foot.cyl(0.021, 0.05, axis="y", mat="iron", seg=8, bevel=0)
        foot.hull([(x, q * y, z) for q in (-1, 1) for x, y, z in ((-0.045, 0.024, -0.051), (0.06, 0.034, -0.051), (0.066, 0.028, -0.038), (-0.04, 0.02, -0.03), (0.015, 0.018, -0.005), (-0.015, 0.018, -0.004))], mat="works_grey", bevel=0.005)
        both(lambda q: foot.box((0.045, 0.026, 0.024), (0.076, q * 0.019, -0.039), mat="steel_dark", taper=(0.7, 0.8), bevel=0.004))
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=25, lift=40)
    both(leg)


# ---- What isn't a worker ----

@model("foe_stamping_press")
def stamping_press(m):
    # A press that got tired of waiting for things to be put under it.
    frame = m.part("frame", (0, 0, 0.32))
    frame.bobs(0.01)
    frame.box((0.44, 0.6, 0.11), (0, 0, -0.01), mat="works_grey", bevel=0.012)
    frame.box((0.34, 0.5, 0.05), (0, 0, -0.08), mat="iron")
    for s in (-1, 1):
        hazard(frame, 0.56, 0.07, (s * 0.222, 0, -0.012), (0, 0, 0 if s > 0 else 180), 8, 0.012)
        for x in (-1, 1):
            frame.bolt(0.02, 0.02, (x * 0.185, s * 0.262, 0.05), mat="steel")
    # The die, and what was on it.
    frame.box((0.3, 0.32, 0.03), (0, 0, 0.055), mat="steel_dark", bevel=0.006)
    frame.box((0.24, 0.26, 0.02), (0, 0, 0.076), mat="steel", bevel=0.004)
    for z, r in ((0.09, 0.092), (0.097, 0.066)):
        frame.cyl(r, 0.009, (-0.012, 0, z), mat="yellow", seg=16, bevel=0.002)
    frame.box((0.07, 0.1, 0.007), (0.076, 0, 0.0895), (0, 0, 0), mat="yellow", bevel=0.002)
    frame.box((0.13, 0.016, 0.006), (-0.012, 0, 0.104), mat="yellow", bevel=0.002)

    def pillar(s):
        frame.box((0.17, 0.105, 0.5), (0, s * 0.252, 0.29), mat="works_red", bevel=0.012)
        frame.box((0.12, 0.012, 0.34), (0, s * 0.306, 0.29), mat="rust_dark", bevel=0.004)
        for x in (-1, 1):
            frame.box((0.014, 0.07, 0.4), (x * 0.088, s * 0.252, 0.29), mat="works_grey", bevel=0.004)
            studs(frame, [(x * 0.095, s * 0.252, z) for z in (0.12, 0.29, 0.46)], 0.011, "x" if x > 0 else "-x", "steel")
        frame.box((0.22, 0.135, 0.05), (0, s * 0.248, 0.06), mat="works_grey", bevel=0.008)
        for x in (-0.05, 0.05):
            frame.cyl(0.015, 0.44, (x, s * 0.196, 0.3), mat="chrome", seg=8, bevel=0)
    both(pillar)
    # The head, with its eye over the job.
    top = 0.585
    frame.box((0.25, 0.64, 0.14), (0, 0, top), mat="works_red", bevel=0.016)
    frame.box((0.27, 0.2, 0.155), (0, 0, top), mat="works_red", bevel=0.012)
    frame.box((0.21, 0.6, 0.025), (0, 0, top + 0.078), mat="rust_dark", bevel=0.006)
    for x in (-1, 1):
        studs(frame, [(x * 0.127, y, top + dz) for y in (-0.285, 0.285) for dz in (-0.045, 0.045)], 0.012, "x" if x > 0 else "-x", "steel")
    lamp(frame, (0.15, 0, top), 0.048)
    frame.box((0.07, 0.13, 0.014), (0.165, 0, top + 0.068), (0, 16, 0), mat="works_grey", bevel=0.004)
    hazard(frame, 0.1, 0.05, (0.128, 0.212, top), (0, 0, 0), 3, 0.008)
    hazard(frame, 0.1, 0.05, (0.128, -0.212, top), (0, 0, 0), 3, 0.008)
    frame.lathe([(0, 0), (0.095, 0), (0.095, 0.025), (0.076, 0.034), (0.076, 0.13), (0.084, 0.136), (0.084, 0.155), (0.03, 0.17), (0, 0.17)], (0, 0, top + 0.07), mat="works_grey", seg=20)
    studs(frame, [p for p, _ in ring_of(8, 0.084, 22, top + 0.094)], 0.01, "z", "steel")
    hose(frame, [(0.03, 0.05, top + 0.21), (0.03, 0.14, top + 0.25), (-0.01, 0.22, top + 0.2), (-0.03, 0.22, top + 0.08)], 0.015, "rubber", 7, 3)
    # A lamp that goes round while it's working. It's always working.
    frame.cyl(0.04, 0.03, (0.03, 0.262, top + 0.098), mat="iron", seg=12, bevel=0)
    beacon = frame.part("beacon", (0.03, 0.262, top + 0.112))
    beacon.spins("z", 0.8)
    beacon.dome(0.032, mat="glow_orange", squash=(1, 1, 1.35), seg=12)
    beacon.box((0.012, 0.066, 0.036), (-0.025, 0, 0.016), mat="steel_dark", bevel=0.003)
    # The ram hangs on two levers that nobody can see, so that it goes straight up and down.
    lever = frame.part("lever", (-1.2, 0, 0.32))
    lever.sways("y", 3.1, 2.1)
    ram = lever.part("ram", (1.2, 0, 0))
    ram.sways("y", -3.1, 2.1)
    ram.cyl(0.046, 0.33, (0, 0, 0.2), mat="chrome", seg=16, bevel=0)
    ram.lathe([(0, 0), (0.085, 0), (0.085, 0.014), (0.062, 0.03), (0, 0.03)], (0, 0, 0.068), mat="steel_dark", seg=18, bevel=0.003)
    ram.box((0.27, 0.35, 0.13), (0, 0, 0.005), mat="works_grey", bevel=0.014)
    ram.box((0.22, 0.38, 0.09), (0, 0, 0.01), mat="iron", bevel=0.008)
    ram.box((0.24, 0.28, 0.05), (0, 0, -0.075), mat="steel_dark", bevel=0.006, taper=(1.06, 1.06))
    ram.box((0.19, 0.22, 0.03), (0, 0, -0.105), mat="steel", bevel=0.006)
    for s in (-1, 1):
        hazard(ram, 0.31, 0.07, (s * 0.136, 0, -0.008), (0, 0, 0 if s > 0 else 180), 5, 0.01)
    m.joint("muzzle", (0, 0, -0.13), on=ram)
    # The flywheel, and the motor behind that turns it.
    frame.cyl(0.05, 0.06, (0, -0.33, 0.4), axis="y", mat="iron", seg=12, bevel=0)
    wheel = frame.part("flywheel", (0, -0.378, 0.4))
    wheel.spins("y", 0.7)
    wheel.lathe([(0.118, -0.026), (0.15, -0.026), (0.15, 0.026), (0.118, 0.026), (0.118, -0.026)], axis="y", mat="works_red", seg=26, bevel=0)
    wheel.lathe([(0.151, -0.012), (0.156, -0.012), (0.156, 0.012), (0.151, 0.012)], axis="y", mat="steel", seg=26)
    wheel.cyl(0.04, 0.062, axis="y", mat="works_grey", seg=12, bevel=0)
    wheel.cyl(0.02, 0.074, axis="y", mat="steel", seg=6, bevel=0)
    for (x, z, _), a in ring_of(5, 0.08):
        wheel.box((0.1, 0.022, 0.03), (x, 0, z), (0, -a, 0), "works_red", 0.004)
    wheel.box((0.03, 0.056, 0.03), (0.134, 0, 0), mat="yellow", bevel=0.003)
    frame.cyl(0.07, 0.2, (-0.19, -0.1, top + 0.01), axis="y", mat="works_grey", seg=16, bevel=0)
    for i in range(5):
        frame.cyl(0.076, 0.01, (-0.19, -0.17 + i * 0.03, top + 0.01), axis="y", mat="steel_dark", seg=16, bevel=0)
    frame.cyl(0.03, 0.12, (-0.19, -0.25, top + 0.01), axis="y", mat="iron", seg=10, bevel=0)
    frame.box((0.08, 0.14, 0.06), (-0.14, -0.1, top - 0.03), mat="iron", bevel=0.005)
    hose(frame, [(-0.19, 0.0, top), (-0.2, 0.09, top - 0.02), (-0.17, 0.2, top - 0.12), (-0.13, 0.25, 0.3)], 0.013, "rubber", 6, 3)
    # Two buttons. Both of them say yes.
    frame.box((0.05, 0.11, 0.15), (-0.11, 0.255, 0.24), mat="yellow", bevel=0.008)
    for z, mat in ((0.275, "glow_green"), (0.21, "glow_green")):
        frame.cyl(0.026, 0.012, (-0.138, 0.255, z), axis="x", mat="steel_dark", seg=12, bevel=0)
        frame.dome(0.019, (-0.143, 0.255, z), axis="-x", mat=mat, squash=(1, 1, 0.6), seg=10)

    def leg(front, s):
        f = 1 if front else -1
        name = ("front_" if front else "back_") + ("left" if s > 0 else "right")
        frame.cyl(0.056, 0.08, (f * 0.185, s * 0.315, -0.02), axis="y", mat="iron", seg=14, bevel=0)
        hip = frame.part("hip_" + name, (f * 0.185, s * 0.375, -0.02))
        hip.cyl(0.068, 0.06, axis="y", mat="works_grey", seg=16, bevel=0)
        hip.cyl(0.03, 0.078, axis="y", mat="steel", seg=6, bevel=0)
        bend, ankle = Vector((f * 0.085, 0, -0.095)), Vector((f * -0.02, 0, -0.125))
        hip.hull([(f * x, y, z) for y in (-0.03, 0.03) for x, z in ((-0.03, 0.05), (0.045, 0.055), (0.13, -0.06), (0.115, -0.115), (0.05, -0.12), (-0.035, -0.03))] + [(f * x, s * 0.05, z) for x, z in ((-0.01, 0.03), (0.04, 0.034), (0.105, -0.065), (0.06, -0.095))], mat="works_red", bevel=0.007)
        knee = hip.part("knee_" + name, bend)
        knee.cyl(0.042, 0.084, axis="y", mat="iron", seg=12, bevel=0)
        knee.cyl(0.018, 0.108, axis="y", mat="steel", seg=6, bevel=0)
        way = ankle.normalized()
        knee.rod((0, 0, 0), way * 0.075, 0.05, "works_red", seg=12, bevel=0.006)
        knee.cyl(0.054, 0.018, way * 0.07, axis=way, mat="steel_dark", seg=12, bevel=0)
        knee.rod(way * 0.06, ankle, 0.031, "chrome", seg=12)
        foot = knee.part("foot_" + name, ankle)
        bead(foot, 0.038, (0, 0, 0.002), "iron", seg=10)
        deep = 0.32 - 0.02 - 0.095 - 0.125
        foot.lathe([(0, 0.016 - deep), (0.082, 0.016 - deep), (0.08, 0.036 - deep), (0.045, 0.052 - deep), (0, 0.052 - deep)], mat="works_grey", seg=14)
        foot.cyl(0.088, 0.018, (0, 0, 0.009 - deep), mat="rubber", seg=14, bevel=0)
        stride(hip, knee, foot, 0.0 if front == (s > 0) else 0.5, by=17, lift=30, fold=f)
    for front in (True, False):
        both(lambda s: leg(front, s))


@model("foe_inspector")
def inspector(m):
    # A head, a hat and an opinion.
    body = m.part("body", (0, 0, 0.62))
    body.sways("x", 2.5, 3.1)
    body.lathe([(0, -0.17), (0.075, -0.17), (0.125, -0.13), (0.172, -0.06), (0.19, 0.02), (0.192, 0.1), (0.182, 0.18), (0.16, 0.22), (0, 0.23)], mat="works_grey", seg=24)
    body.lathe([(0.187, -0.012), (0.196, -0.008), (0.196, 0.008), (0.187, 0.012)], (0, 0, -0.022), mat="steel_dark", seg=26)
    studs(body, [p for p, a in ring_of(14, 0.176, 13, -0.052) if abs(p[1]) > 0.06 or p[0] < 0], 0.0085, "z", "steel")
    # The hat has never been hit by anything.
    hat = body.part("hat", (-0.014, 0, 0.182), (0, -3, 0))
    k = 0.93
    hat.lathe([(r * k, z * k) for r, z in ((0, 0.0), (0.208, 0.0), (0.222, 0.006), (0.222, 0.016), (0.202, 0.024), (0.196, 0.06), (0.176, 0.112), (0.135, 0.156), (0.075, 0.183), (0, 0.192))], mat="yellow", seg=24)
    hat.hull([(x * k, s * y * k, z * k) for s in (-1, 1) for x, y, z in ((0.15, 0.13, 0.0), (0.15, 0.13, 0.018), (0.232, 0.1, 0.0), (0.232, 0.1, 0.012), (0.258, 0.045, 0.0), (0.258, 0.045, 0.012))], mat="yellow", bevel=0.004)
    for y, wide, up in ((0, 0.04, 0.0135), (-0.07, 0.021, 0.0095), (0.07, 0.021, 0.0095)):
        line = [(r * k * math.sqrt(max(0, 1 - (y / 0.186) ** 2)), z * k * (0.93 if y else 1) + up) for r, z in ((0.199, 0.045), (0.18, 0.108), (0.138, 0.155), (0.076, 0.183), (0, 0.192))]
        top = line + [(-x, z) for x, z in reversed(line[:-1])]
        hat.slab(top + [(x * 0.86, z - 0.04) for x, z in reversed(top)], wide, (0, y, 0), plane="xz", mat="yellow", bevel=0.005)
    hat.box((0.014, 0.048, 0.042), (0.19, 0, 0.052), (0, -14, 0), mat="works_red", bevel=0.004)
    # One eye for seeing with, and one for finding fault.
    monocle = Vector((0.9, 0.42, 0.0)).normalized()
    at = Vector((0.158, 0.08, 0.052))
    body.cyl(0.068, 0.056, at, axis=monocle, mat="steel_dark", seg=18, bevel=0)
    body.ring(0.063, 0.014, at + monocle * 0.034, axis=monocle, mat="brass", seg=20, sides=6)
    body.dome(0.055, at + monocle * 0.026, axis=monocle, mat="glow_red", squash=(1, 1, 0.5), seg=16)
    body.dome(0.019, at + monocle * 0.0485, axis=monocle, mat="black", squash=(1, 1, 0.5), seg=8)
    chain = body.part("chain", at + Vector((0.024, 0.058, -0.032)))
    chain.sways("x", 5, 1.5)
    chain.pipe([(0, 0, 0), (0.006, 0.03, -0.09), (-0.03, 0.055, -0.13), (-0.075, 0.052, -0.09)], 0.005, "brass", 4, 3)
    small = Vector((0.93, -0.38, 0.0)).normalized()
    at = Vector((0.172, -0.075, 0.045))
    body.cyl(0.042, 0.034, at, axis=small, mat="steel_dark", seg=14, bevel=0)
    body.dome(0.033, at + small * 0.015, axis=small, mat="glow_red", squash=(1, 1, 0.5), seg=12)
    body.box((0.04, 0.084, 0.03), at + small * 0.02 + Vector((0, 0, 0.028)), (12, 0, -22), mat="works_grey", bevel=0.005)
    # A mouth that has just said no.
    body.box((0.03, 0.115, 0.03), (0.168, 0, -0.062), (0, 24, 0), mat="steel_dark", bevel=0.006)
    for i in range(5):
        body.box((0.012, 0.0085, 0.024), (0.186, -0.036 + i * 0.018, -0.063), (0, 24, 0), mat="glow_amber" if i == 2 else "black", bevel=0)
    # Behind: a pack with a bunch of keys on it, and an aerial.
    body.box((0.06, 0.19, 0.15), (-0.185, 0, 0.0), mat="works_red", bevel=0.012)
    grille(body, (0.12, 0.07), 4, (-0.218, 0, 0.025), (0, 0, 180), frame="steel_dark", slat="iron")
    body.cyl(0.014, 0.03, (-0.22, 0.06, -0.045), axis="x", mat="iron", seg=8, bevel=0)
    keys = body.part("keys", (-0.236, 0.06, -0.045))
    keys.sways("x", 9, 0.8)
    keys.ring(0.026, 0.004, (0, 0, -0.024), axis="x", mat="steel", seg=12, sides=4)
    for i, tilt in enumerate((-26, 0, 24)):
        w = math.radians(tilt)
        keys.slab([(-0.009, 0), (0.009, 0), (0.007, -0.018), (0.004, -0.02), (0.004, -0.055), (0.012, -0.055), (0.012, -0.063), (-0.004, -0.063), (-0.004, -0.02), (-0.007, -0.018)], 0.005, (-0.004 * i, math.sin(w) * 0.03, -0.024 - math.cos(w) * 0.022), (tilt, 0, 0), plane="yz", mat="brass" if i != 1 else "steel", bevel=0)
    whip = body.part("aerial", (-0.19, -0.07, 0.07))
    whip.sways("y", 5, 1.2)
    whip.cyl(0.012, 0.03, (0, 0, 0.01), mat="iron", seg=8, bevel=0)
    whip.rod((0, 0, 0), (-0.05, -0.01, 0.3), 0.005, "steel", r2=0.003, seg=5)
    bead(whip, 0.013, (-0.051, -0.01, 0.305), "glow_red", seg=7, rows=4)
    # What keeps it up.
    body.lathe([(0.075, -0.232), (0.052, -0.2), (0.07, -0.186), (0.082, -0.172), (0.09, -0.16)], mat="steel_dark", seg=18)
    body.lathe([(0, -0.215), (0.056, -0.215), (0.075, -0.234), (0.085, -0.234), (0.066, -0.196), (0, -0.196)], mat="works_red", seg=18)
    for z in (-0.17, -0.19):
        body.ring(0.07 + (z + 0.19) * 0.5, 0.008, (0, 0, z), mat="iron", seg=18, sides=5)
    jet = body.part("jet", (0, 0, -0.216))
    jet.sways("y", 7, 0.21)
    sweep(jet, [(0, 0, 0.0, 0.05), (0, 0, -0.035, 0.036), (0.004, 0, -0.07, 0.016), (0, 0, -0.1, 0.002)], "glow_blue", seg=10, smooth=2, ends=(0, 0.4))
    bead(jet, 0.03, (0, 0, -0.016), "glow_cyan", (1, 1, 1.1), seg=8)

    def arm(s, bend, hand):
        name = "left" if s > 0 else "right"
        body.cyl(0.056, 0.03, (0, s * 0.19, -0.005), axis="y", mat="steel_dark", seg=16, bevel=0)
        body.cyl(0.036, 0.05, (0, s * 0.196, -0.005), axis="y", mat="works_red", seg=12, bevel=0)
        upper = body.part("arm_" + name, (0, s * 0.225, -0.005))
        bead(upper, 0.027, (0, 0, 0), "iron", seg=8)
        upper.rod((0, 0, 0), bend, 0.0145, "steel", seg=8)
        fore = upper.part("fore_" + name, bend)
        bead(fore, 0.024, (0, 0, 0), "iron", seg=8)
        fore.rod((0, 0, 0), hand, 0.013, "steel", seg=8)
        return upper, fore
    # The clipboard. Everything on it is a cross.
    hand = Vector((0.16, 0.045, 0.02))
    upper, fore = arm(1, Vector((0.03, 0.055, -0.125)), hand)
    upper.sways("y", 3, 2.6)
    fore.box((0.03, 0.05, 0.03), hand, mat="works_grey", bevel=0.007)
    board = fore.part("board", hand + Vector((0.035, 0.03, 0.015)), (0, -14, 8))
    board.box((0.014, 0.19, 0.25), (0, 0, 0.02), mat="wood", bevel=0.005)
    board.box((0.004, 0.16, 0.205), (0.0085, 0, 0.008), mat="white", bevel=0)
    board.box((0.004, 0.16, 0.205), (-0.0085, 0, 0.008), mat="white", bevel=0)
    board.box((0.028, 0.075, 0.024), (0, 0, 0.132), mat="steel", bevel=0.004)
    for f in (-1, 1):
        x = f * 0.012
        for i in range(3):
            z = 0.075 - i * 0.035
            board.box((0.003, 0.075, 0.006), (x, -0.028 * f, z), mat="dark", bevel=0)
            for t in (-45, 45):
                board.box((0.003, 0.028, 0.0065), (x, 0.045 * f, z), (t, 0, 0), mat="red", bevel=0)
        for t in (-38, 38):
            board.box((0.004, 0.09, 0.013), (x, 0, -0.052), (t, 0, 0), mat="red", bevel=0)
    # The pencil never stops.
    hand = Vector((0.15, 0.035, 0.075))
    upper, fore = arm(-1, Vector((0.04, -0.06, -0.12)), hand)
    upper.sways("x", 3, 1.9)
    fore.sways("z", 6, 0.45)
    fore.box((0.036, 0.034, 0.036), hand, mat="works_grey", bevel=0.008)
    tip = Vector((0.55, 0.72, 0.42)).normalized()
    base = hand + Vector((0.022, 0, 0.012))
    fore.rod(base - tip * 0.075, base + tip * 0.07, 0.0115, "yellow", seg=6)
    fore.rod(base - tip * 0.1, base - tip * 0.075, 0.012, "pink", seg=6)
    fore.rod(base + tip * 0.07, base + tip * 0.096, 0.0115, "bone", r2=0.004, seg=6)
    fore.rod(base + tip * 0.092, base + tip * 0.106, 0.0045, "black", r2=0.001, seg=5)
    for a in (-1, 1):
        fore.pipe([hand + Vector((0.01, a * 0.012, 0.01)), hand + Vector((0.036, a * 0.016, 0.018)), hand + Vector((0.034, a * 0.004, 0.032))], 0.008, "steel", 5, 2)


def robot_arm(m, name, at, angle, up, over, down, tool):
    """An arm off the line, bolted down at `at` and turned to `angle`. `up` is its elbow, `over` its wrist seen from there,
    and `down` which way its hand points. `tool` puts something in the hand, which points along -Z."""
    base = m.part("base_" + name, at, (0, 0, angle))
    m.cyl(0.088, 0.02, Vector(at), mat="steel_dark", seg=14, bevel=0)
    base.sways("z", 14, 5.3, up[0] * 3 + angle / 90)
    base.lathe([(0, 0), (0.066, 0), (0.066, 0.04), (0.052, 0.052), (0, 0.052)], mat="works_grey", seg=12)
    for (x, y, _), a in ring_of(6, 0.0635, 0):
        base.box((0.012, 0.034, 0.026), (x, y, 0.022), (0, 0, a), mat="black" if round(a / 60) % 2 else "yellow", bevel=0)
    both(lambda s: base.slab([(-0.04, 0.03), (0.04, 0.03), (0.026, 0.115), (-0.026, 0.115)], 0.018, (0, s * 0.034, 0), plane="xz", mat="works_grey", bevel=0))
    base.cyl(0.03, 0.096, (0, 0, 0.09), axis="y", mat="iron", seg=12, bevel=0)
    upper = base.part("upper_" + name, (0, 0, 0.09))
    upper.sways("y", 5, 3.7, angle / 200)
    up, over = Vector(up), Vector(over)
    upper.cyl(0.036, 0.046, axis="y", mat="works_red", seg=12, bevel=0)
    upper.beam((0, 0, 0), up, (0.044, 0.05), mat="works_red", taper=(0.85, 0.8), bevel=0.007)
    upper.rod(Vector((-0.036, 0, 0.0)), up * 0.62 + Vector((-0.026, 0, 0)), 0.0125, "chrome", seg=7)
    elbow = upper.part("elbow_" + name, up)
    elbow.sways("y", 8, 2.9, angle / 130)
    elbow.cyl(0.034, 0.07, axis="y", mat="iron", seg=12, bevel=0)
    elbow.cyl(0.014, 0.084, axis="y", mat="yellow", seg=6, bevel=0)
    elbow.beam(over * -0.18, over, (0.036, 0.04), mat="works_grey", taper=(0.75, 0.75), bevel=0)
    elbow.box((0.05, 0.046, 0.044), over * -0.22, mat="works_red", bevel=0)
    elbow.pipe([over * -0.3 + Vector((0, 0.012, 0.01)), over * 0.1 + Vector((0, 0.024, 0.05)), over * 0.6 + Vector((0, 0.022, 0.045)), over + Vector((0, 0.0, 0.02))], 0.008, "rubber", 4, 2)
    wrist = elbow.part("wrist_" + name, over, (0, down, 0))
    wrist.cyl(0.024, 0.05, axis="y", mat="iron", seg=10, bevel=0)
    wrist.cyl(0.02, 0.05, (0, 0, -0.024), mat="yellow", seg=10, bevel=0)
    tool(wrist)


@model("foe_assembler")
def assembler(m):
    # A factory with everything it needs except patience.
    both(lambda s: crawler(m, s, 0.285, (-0.33, 0.077), (0.33, 0.077), 0.155, 2, 0.115, hub="works_red"))
    m.box((0.6, 0.42, 0.13), (0, 0, 0.15), mat="iron", bevel=0.01)
    m.box((0.86, 0.72, 0.035), (0, 0, 0.25), mat="works_grey", bevel=0.008)
    for x in (-0.285, 0, 0.285):
        for y in (-0.178, 0.178):
            m.box((0.27, 0.34, 0.014), (x, y, 0.27), mat="works_grey" if x else "steel_dark", bevel=0.004)
    for s in (-1, 1):
        hazard(m, 0.7, 0.045, (s * 0.434, 0, 0.247), (0, 0, 0 if s > 0 else 180), 11, 0.01)
        m.box((0.8, 0.012, 0.045), (0, s * 0.362, 0.245), mat="works_red", bevel=0)
    # Its face is under the edge, where it can see what it runs over.
    m.box((0.12, 0.3, 0.1), (0.36, 0, 0.165), mat="works_red", bevel=0.012)
    both(lambda s: lamp(m, (0.425, s * 0.06, 0.17), 0.032))
    grille(m, (0.16, 0.03), 2, (0.421, 0, 0.128), frame="iron", slat="iron")
    grille(m, (0.26, 0.08), 4, (-0.31, 0, 0.16), (0, 0, 180), frame="works_red", slat="steel_dark")
    # The jig in the middle, turning whatever this was going to be.
    m.lathe([(0, 0), (0.135, 0), (0.135, 0.012), (0.12, 0.02), (0, 0.02)], (0.02, 0, 0.274), mat="steel_dark", seg=22)
    jig = m.part("jig", (0.02, 0, 0.294))
    jig.sways("z", 35, 9.0)
    jig.cyl(0.105, 0.016, (0, 0, 0.006), mat="works_red", seg=20, bevel=0)
    studs(jig, [p for p, _ in ring_of(4, 0.088, 45, 0.013)], 0.01, "z", "steel")
    jig.rod((-0.035, 0, 0), (-0.035, 0, 0.13), 0.013, "iron", seg=8)
    jig.box((0.05, 0.1, 0.02), (-0.02, 0, 0.13), mat="iron", bevel=0.004)
    # One leg so far.
    jig.cyl(0.024, 0.1, (0, 0, 0.125), axis="y", mat="steel_dark", seg=10, bevel=0)
    jig.rod((0, 0.05, 0.125), (0.02, 0.054, 0.066), 0.015, "steel", seg=8)
    jig.cyl(0.02, 0.04, (0.02, 0.054, 0.066), axis="y", mat="iron", seg=8, bevel=0)
    jig.rod((0.02, 0.054, 0.066), (0.004, 0.054, 0.022), 0.013, "works_grey", seg=8)
    jig.box((0.075, 0.045, 0.018), (0.016, 0.054, 0.022), mat="works_grey", bevel=0.004)
    half_chest(jig, (0, 0, 0.14), 0.92)
    wires(jig, (0, 0, 0.335), ((0.075, 0.03, -0.03, "red"), (-0.05, 0.06, -0.03, "yellow"), (0.02, -0.075, -0.045, "cloth_blue")), 0.006)

    def welding(w):
        w.cyl(0.014, 0.06, (0, 0, -0.072), axis="-z", mat="copper", r2=0.009, seg=8, bevel=0)
        spark = w.part("spark", (0, 0, -0.106))
        spark.spins("z", 3.1)
        bead(spark, 0.015, (0, 0, 0), "glow_white", seg=6, rows=4)
        spark.slab([(math.cos(math.tau * i / 12) * (0.045 if i % 4 == 0 else 0.03 if i % 4 == 2 else 0.012), math.sin(math.tau * i / 12) * (0.045 if i % 4 == 0 else 0.03 if i % 4 == 2 else 0.012)) for i in range(12)], 0.006, plane="xz", mat="glow_cyan", bevel=0)
        spark.rod((0, -0.036, 0.0), (0, 0.036, 0.0), 0.004, "glow_cyan", seg=4)

    def holding(w):
        # The other arm of it, which nobody has found a place for.
        for s in (-1, 1):
            w.pipe([(0, s * 0.012, -0.045), (0, s * 0.036, -0.066), (0, s * 0.03, -0.1), (0, s * 0.016, -0.112)], 0.009, "steel", 6, 1)
        w.rod((-0.07, 0, -0.098), (0.045, 0, -0.1), 0.015, "steel", seg=8)
        bead(w, 0.026, (-0.075, 0, -0.098), "iron", seg=8)
        w.cyl(0.024, 0.026, (0.045, 0, -0.1), axis="x", mat="works_red", seg=10, bevel=0)
        for a in (0, 120, 240):
            y, z = math.cos(math.radians(a)), math.sin(math.radians(a))
            w.pipe([(0.055, y * 0.014, -0.1 + z * 0.014), (0.08, y * 0.03, -0.1 + z * 0.03), (0.11, y * 0.01, -0.1 + z * 0.01)], 0.007, "steel", 5, 1)

    def driving(w):
        bit = w.part("bit", (0, 0, -0.05))
        bit.spins("z", 2.3)
        bit.cyl(0.016, 0.03, (0, 0, -0.008), mat="iron", seg=8, bevel=0)
        bit.cyl(0.0075, 0.07, (0, 0, -0.05), mat="chrome", seg=6, bevel=0)
        bit.box((0.02, 0.005, 0.02), (0, 0, -0.092), mat="chrome", bevel=0)
    robot_arm(m, "back_left", (-0.32, 0.235, 0.275), -36, (-0.075, 0, 0.235), (0.235, 0, 0.055), -24, welding)
    robot_arm(m, "back_right", (-0.32, -0.235, 0.275), 36, (-0.03, 0, 0.3), (0.2, 0, 0.07), -16, holding)
    robot_arm(m, "front_left", (0.32, 0.235, 0.275), 218, (-0.06, 0, 0.21), (0.215, 0, 0.03), -34, driving)
    # The heads are all here. It never gets round to them.
    at = Vector((0.31, -0.225, 0.277))
    m.box((0.2, 0.2, 0.012), at + Vector((0, 0, 0.004)), mat="wood_dark", bevel=0)
    for s in (-1, 1):
        for z in (0.026, 0.06):
            m.box((0.2, 0.012, 0.028), at + Vector((0, s * 0.1, z)), mat="wood", bevel=0)
            m.box((0.012, 0.212, 0.028), at + Vector((s * 0.1, 0, z)), mat="wood", bevel=0)
        for x in (-1, 1):
            m.box((0.018, 0.018, 0.08), at + Vector((x * 0.087, s * 0.087, 0.04)), mat="wood_dark", bevel=0)
    for x, y, z, turn, mat in ((0.035, 0.035, 0.062, (0, 10, 20), "works_grey"), (0.03, -0.047, 0.055, (0, -20, -35), "steel"), (-0.045, 0.0, 0.06, (30, -30, 15), "works_grey")):
        base = Matrix.Translation(at + Vector((x, y, z))) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4()

        def face(p):
            bead(p, 0.043, (0, 0, 0), mat, (1, 0.95, 1.05), seg=10)
            p.box((0.02, 0.06, 0.02), (0.035, 0, 0.008), mat="black", bevel=0)
            both(lambda s: p.cyl(0.0075, 0.008, (0.045, s * 0.016, 0.008), axis="x", mat="glow_red" if (x, s) == (0.035, 1) else "iron", seg=6, bevel=0))
            p.cyl(0.012, 0.1, axis="y", mat="copper", seg=6, bevel=0)
        m._placed(face, base)


# ---- The boss ----

@model("foe_the_foreman")
def the_foreman(m):
    # Four legs, four arms, one waistcoat, and a watch that says you're late.
    base = m.part("base", (0, 0, 0.52))
    base.bobs(0.012)
    base.box((0.36, 0.36, 0.13), (0, 0, -0.01), mat="works_grey", bevel=0.02, taper=(0.9, 0.9))
    base.box((0.24, 0.24, 0.06), (0, 0, -0.09), mat="iron", bevel=0.01, taper=(1.3, 1.3))
    base.lathe([(0, 0), (0.205, 0), (0.21, 0.014), (0.195, 0.05), (0, 0.05)], (0, 0, 0.055), mat="steel_dark", seg=26, bevel=0.003)
    for s in (-1, 1):
        base.box((0.02, 0.2, 0.1), (s * 0.178, 0, -0.005), mat="works_red", bevel=0.006)
        base.box((0.2, 0.02, 0.1), (0, s * 0.178, -0.005), mat="works_red", bevel=0.006)
        studs(base, [(s * 0.188, y, 0.0) for y in (-0.075, 0.075)], 0.011, "x" if s > 0 else "-x", "steel")
    bead(base, 0.018, (0.19, 0, 0.0), "glow_amber", seg=8)

    def leg(i, angle):
        w = math.radians(angle)
        hip = base.part("hip_%d" % i, (math.cos(w) * 0.215, math.sin(w) * 0.215, -0.015), (0, 0, angle))
        bead(hip, 0.082, (0, 0, 0), "iron", seg=10)
        sweep(hip, [(0.02, 0, 0.0, 0.056), (0.09, 0, 0.045, 0.066), (0.185, 0, 0.055, 0.05)], "works_grey", seg=10, smooth=2, square=2.8, ends=(0, 0))
        hip.hull([(x, y, z) for y in (-0.072, 0.072) for x, z in ((0.03, 0.075), (0.16, 0.115), (0.175, 0.07), (0.035, 0.015))] + [(x, y, z) for y in (-0.036, 0.036) for x, z in ((0.045, 0.1), (0.15, 0.135))], mat="works_red", bevel=0.008)
        knee = hip.part("knee_%d" % i, (0.19, 0, 0.055))
        knee.cyl(0.062, 0.135, axis="y", mat="iron", seg=14, bevel=0)
        knee.cyl(0.034, 0.156, axis="y", mat="steel", seg=6, bevel=0)
        ankle = Vector((0.085, 0, -0.42))
        sweep(knee, [(0.005, 0, -0.03, 0.042), (0.05, 0, -0.2, 0.056), (*ankle, 0.04)], "works_grey", seg=10, smooth=2, square=2.6, ends=(0, 0))
        knee.hull([(x, y, z) for y in (-0.064, 0.064) for x, z in ((0.03, -0.05), (0.035, -0.14), (0.055, -0.33), (0.045, -0.3), (0.06, -0.06), (0.1, -0.32))] + [(x, y, z) for y in (-0.036, 0.036) for x, z in ((0.1, -0.06), (0.128, -0.15), (0.13, -0.31))], mat="works_red", bevel=0.009)
        hazard(knee, 0.07, 0.07, (0.1315, 0, -0.23), (0, -1, 0), 3, 0.01)
        both(lambda s: knee.rod((-0.035, s * 0.034, -0.03), (0.038, s * 0.034, -0.34), 0.0125, "chrome", seg=7))
        foot = knee.part("foot_%d" % i, ankle)
        deep = 0.52 - 0.015 + 0.055 - 0.42
        foot.cyl(0.043, 0.11, axis="y", mat="iron", seg=10, bevel=0)
        foot.box((0.22, 0.17, 0.024), (0.022, 0, 0.012 - deep), mat="rubber", bevel=0)
        foot.hull([(x, q * y, z) for q in (-1, 1) for x, y, z in ((-0.075, 0.07, 0.02 - deep), (0.11, 0.078, 0.02 - deep), (-0.065, 0.05, -0.02), (0.03, 0.05, -0.015), (0.075, 0.066, -0.08))], mat="works_grey", bevel=0.009)
        foot.dome(0.078, (0.072, 0, 0.02 - deep), mat="steel", squash=(0.9, 1.0, 0.85), seg=12)
        scuttle(hip, knee, angle, 0.5 * (i % 2), by=13, lift=11, fold=8)
    for i, angle in enumerate((42, 138, 222, 318)):
        leg(i, angle)

    torso = base.part("torso", (0, 0, 0.1))
    torso.sways("z", 4, 4.3)
    barrel = [(0.19, 0), (0.24, 0.05), (0.278, 0.15), (0.292, 0.26), (0.28, 0.36), (0.23, 0.44), (0.15, 0.485)]
    torso.lathe([(0, 0)] + barrel + [(0, 0.49)], mat="works_grey", seg=28)

    def out(z):
        for (r0, z0), (r1, z1) in zip(barrel, barrel[1:]):
            if z <= z1:
                return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        return barrel[-1][0]
    # A belt of stripes, and the waistcoat over it.
    torso.lathe([(0.2, 0.0), (out(0.02) + 0.012, 0.012), (out(0.075) + 0.012, 0.075), (0.23, 0.08)], mat="yellow", seg=28)
    for i in range(14):
        a = math.tau * i / 14
        points, normals = [], []
        for z, lean in ((0.016, 0.0), (0.071, 0.2)):
            for k in range(4):
                b, r = a + lean + 0.075 * k, out(z) + 0.0165
                points.append(Vector((math.cos(b) * r, math.sin(b) * r, z)))
                normals.append(Vector((math.cos(b), math.sin(b), -0.3)).normalized())
        faces = [(k, k + 1, k + 5, k + 4) for k in range(3)]
        skin(torso, points, faces, [[normals[q] for q in f] for f in faces], ["black"] * 3, [0.4] * 3)
    coat = [(out(z) + 0.013, z) for z in (0.085, 0.15, 0.21, 0.28, 0.35, 0.41)]
    for s in (-1, 1):
        arc(torso, coat, *((5, 112) if s > 0 else (-112, -5)), 0.022, mat="works_red", steps=8, bevel=0)
        # Lapels, and a pocket each side.
        torso.hull([(out(z) * math.cos(math.radians(a)) + g * 0.9, s * math.sin(math.radians(a)) * (out(z) + g * 0.4), z) for a, z in ((5, 0.255), (8, 0.41), (34, 0.42), (30, 0.36)) for g in (0.008, 0.03)], mat="rust_dark", bevel=0.003)
        w = math.radians(38)
        torso.box((0.02, 0.1, 0.022), (math.cos(w) * (out(0.175) + 0.014), s * math.sin(w) * (out(0.175) + 0.014), 0.175), (0, 0, s * 38), mat="rust_dark", bevel=0.004)
    for z in (0.115, 0.165, 0.215):
        torso.cyl(0.0125, 0.012, (out(z) + 0.012, 0.03, z), axis="x", mat="brass", seg=10, bevel=0)
    chain = []
    for k in range(7):
        a = math.radians(-34 + 68 * k / 6)
        z = 0.185 - 0.045 * math.cos(math.radians(-90 + 180 * k / 6))
        chain.append((math.cos(a) * (out(z) + 0.026), math.sin(a) * (out(z) + 0.026), z))
    torso.pipe(chain, 0.0085, "gold", 5, 2)
    torso.cyl(0.028, 0.014, Vector(chain[0]) + Vector((0, 0, -0.012)), axis=(0.83, -0.56, 0), mat="gold", seg=14, bevel=0.002)

    # His head is small, and still the hat only just goes on.
    head = torso.part("head", (0.065, 0, 0.475))
    head.sways("z", 11, 2.9)
    head.cyl(0.075, 0.06, (-0.01, 0, 0.0), mat="iron", seg=14, bevel=0)
    head.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.09, 0.062, 0.012), (0.112, 0.078, 0.07), (0.1, 0.082, 0.17), (-0.08, 0.07, 0.012), (-0.1, 0.082, 0.09), (-0.085, 0.078, 0.17), (0.0, 0.096, 0.085))], mat="works_grey", bevel=0.01)
    head.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.08, 0.068, -0.016), (0.14, 0.052, -0.008), (0.146, 0.052, 0.04), (0.08, 0.076, 0.048))], mat="steel", bevel=0.007)
    for i in range(5):
        head.box((0.008, 0.01, 0.028), (0.146, -0.034 + i * 0.017, 0.017), mat="black", bevel=0)
    for s in (-1, 1):
        head.cyl(0.036, 0.03, (0.108, s * 0.041, 0.097), axis="x", mat="black", seg=12, bevel=0)
        head.dome(0.03, (0.12, s * 0.041, 0.097), axis="x", mat="glow_red", squash=(1, 1, 0.55), seg=12)
        head.box((0.03, 0.08, 0.018), (0.127, s * 0.043, 0.131), (s * -17, 0, 0), mat="works_red", bevel=0.004)
        head.cyl(0.03, 0.026, (0, s * 0.098, 0.085), axis="y", mat="works_red", seg=10, bevel=0)
    hat = head.part("hat", (-0.02, 0, 0.172), (0, -7, 0))
    hat.lathe([(0, 0.0), (0.126, 0.0), (0.138, 0.006), (0.138, 0.014), (0.12, 0.02), (0.116, 0.05), (0.097, 0.086), (0.06, 0.11), (0, 0.118)], mat="yellow", seg=20)
    hat.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.09, 0.09, 0.0), (0.09, 0.09, 0.014), (0.148, 0.062, 0.0), (0.148, 0.062, 0.01), (0.162, 0.026, 0.0), (0.162, 0.026, 0.01))], mat="yellow", bevel=0.003)
    line = [(0.121, 0.04), (0.103, 0.084), (0.064, 0.113), (0, 0.127), (-0.064, 0.113), (-0.103, 0.084), (-0.121, 0.04)]
    hat.slab(line + [(x * 0.8, z - 0.03) for x, z in reversed(line)], 0.032, plane="xz", mat="yellow", bevel=0.004)
    hat.box((0.012, 0.038, 0.032), (0.123, 0, 0.042), (0, -16, 0), mat="works_red", bevel=0.003)

    # On his back: the boiler, two stacks, and a clock for everybody else.
    torso.box((0.17, 0.36, 0.33), (-0.28, 0, 0.25), mat="steel_dark", bevel=0.018)
    torso.box((0.15, 0.3, 0.05), (-0.28, 0, 0.435), mat="works_red", bevel=0.01, taper=(0.85, 0.9))
    for s in (-1, 1):
        torso.box((0.18, 0.03, 0.34), (-0.28, s * 0.14, 0.25), mat="works_red", bevel=0.005)
        torso.cyl(0.036, 0.36, (-0.29, s * 0.095, 0.59), mat="works_grey", seg=14, bevel=0)
        torso.tube(0.045, 0.07, 0.01, (-0.29, s * 0.095, 0.78), mat="steel_dark", seg=12, bevel=0)
        torso.cyl(0.042, 0.03, (-0.29, s * 0.095, 0.58), mat="works_red", seg=14, bevel=0)
        torso.cyl(0.033, 0.006, (-0.29, s * 0.095, 0.792), mat="glow_orange", seg=12, bevel=0)
    torso.cyl(0.098, 0.03, (-0.372, 0, 0.325), axis="x", mat="works_grey", seg=22, bevel=0)
    torso.ring(0.092, 0.011, (-0.388, 0, 0.325), axis="x", mat="brass", seg=20, sides=4)
    torso.cyl(0.084, 0.006, (-0.389, 0, 0.325), axis="x", mat="white", seg=20, bevel=0)
    for (y, z, _), a in ring_of(12, 0.07):
        torso.box((0.004, 0.02 if round(a) % 90 == 0 else 0.011, 0.007), (-0.393, y, 0.325 + z), (a, 0, 0), mat="black", bevel=0)
    torso.box((0.005, 0.01, 0.046), (-0.395, 0.013, 0.341), (40, 0, 0), mat="black", bevel=0)
    hand = torso.part("minute", (-0.398, 0, 0.325))
    hand.spins("x", -0.1)
    hand.box((0.004, 0.009, 0.066), (0, 0, 0.026), mat="black", bevel=0)
    hand.cyl(0.011, 0.008, axis="x", mat="red", seg=8, bevel=0)
    torso.box((0.03, 0.2, 0.09), (-0.372, 0, 0.16), mat="iron", bevel=0.004)
    luck = random.Random(9)
    for i in range(2):
        for k in range(6):
            up = luck.uniform(0, 0.016)
            torso.box((0.006, 0.024, 0.04), (-0.39 - 0.002 * i, -0.075 + k * 0.03, 0.185 - i * 0.042 + up), mat="cream" if luck.random() > 0.2 else "red", bevel=0)
        torso.box((0.008, 0.19, 0.018), (-0.394, 0, 0.171 - i * 0.042), mat="steel", bevel=0)

    # Shoulders, each with a lamp.
    for s in (-1, 1):
        torso.cyl(0.082, 0.08, (0, s * 0.285, 0.36), axis="y", mat="iron", seg=14, bevel=0)
        torso.dome(0.128, (0.0, s * 0.31, 0.352), (-s * 30, 0, 0), "works_red", (1.05, 0.95, 0.95), 16)
        torso.ring(0.127, 0.013, (0.0, s * 0.31, 0.352), (-s * 30, 0, 0), mat="steel_dark", seg=18, sides=4)
        torso.box((0.05, 0.06, 0.04), (0.02, s * 0.33, 0.478), mat="iron", bevel=0.005)
        torso.cyl(0.044, 0.07, (0.035, s * 0.33, 0.52), axis="x", mat="steel_dark", r2=0.052, seg=14, bevel=0)
        torso.dome(0.043, (0.068, s * 0.33, 0.52), axis="x", mat="glow_amber", squash=(1, 1, 0.45), seg=14)
        torso.cyl(0.068, 0.07, (0.03, s * 0.272, 0.15), axis="y", mat="iron", seg=14, bevel=0)

    def arm(name, at, bend, hand, wide, sway, seconds):
        # An arm of plate and rams, as far as the wrist.
        upper = torso.part("arm_" + name, at)
        upper.sways(sway[0], sway[1], seconds)
        bend, hand = Vector(bend), Vector(hand)
        bead(upper, wide * 1.45, (0, 0, 0), "iron", seg=9)
        sweep(upper, [(*(bend * 0.1), wide), (*(bend * 0.55), wide * 1.18), (*bend, wide * 0.86)], "works_grey", seg=10, smooth=2, square=2.6, ends=(0, 0))
        lower = upper.part("elbow_" + name, bend)
        lower.sways(sway[0], sway[1] * 0.8, seconds, 0.2)
        lower.cyl(wide * 1.05, wide * 2.3, axis="y", mat="iron", seg=12, bevel=0)
        lower.cyl(wide * 0.5, wide * 2.6, axis="y", mat="steel", seg=6, bevel=0)
        sweep(lower, [(*(hand * 0.08), wide * 0.85), (*(hand * 0.5), wide * 1.15), (*(hand * 0.9), wide * 0.85)], "works_red", seg=10, smooth=2, square=2.8, ends=(0, 0))
        lower.cyl(wide * 1.12, wide * 0.4, hand * 0.88, axis=hand, mat="steel_dark", seg=12, bevel=0)
        return lower, hand
    # A spanner, held up where everybody can see it.
    lower, at = arm("spanner", (0, 0.36, 0.33), (0.03, 0.09, -0.12), (0.12, 0.02, 0.15), 0.046, ("y", 5), 2.3)
    spanner = lower.part("spanner", at + Vector((0.01, 0.0, 0.035)), (-6, 14, 0))
    fist(spanner, (0, 0, 0), 1, "steel_dark", 1.7)
    jaws = [(-0.026, -0.1), (0.026, -0.1), (0.023, 0.2), (0.062, 0.245), (0.074, 0.3), (0.058, 0.345), (0.03, 0.358), (0.03, 0.298), (0.0, 0.28), (-0.03, 0.298), (-0.03, 0.358), (-0.058, 0.345), (-0.074, 0.3), (-0.062, 0.245), (-0.023, 0.2)]
    spanner.slab(jaws, 0.034, plane="yz", mat="steel", bevel=0.006)
    spanner.slab([(-0.011, 0.05), (0.011, 0.05), (0.01, 0.19), (-0.01, 0.19)], 0.041, plane="yz", mat="steel_dark", bevel=0.003)
    spanner.ring(0.03, 0.013, (0, 0, -0.118), axis="x", mat="steel", seg=12, sides=5)
    # A megaphone, though nobody has ever asked him to speak up.
    lower, at = arm("megaphone", (0, -0.36, 0.33), (0.07, -0.08, -0.12), (0.19, 0.095, 0.16), 0.046, ("y", 3.5), 3.1)
    horn = lower.part("horn", at + Vector((0.015, 0.01, 0.01)), (0, -8, 10))
    fist(horn, (0, 0, 0), -1, "steel_dark", 1.5)
    horn.cyl(0.017, 0.07, (0.0, 0, 0.05), mat="iron", seg=8, bevel=0)
    horn.lathe([(0, -0.1), (0.03, -0.1), (0.034, -0.08), (0.034, -0.02), (0.052, 0.05), (0.1, 0.145), (0.108, 0.148), (0.108, 0.158), (0.094, 0.156), (0.045, 0.06), (0, 0.05)], (0.01, 0, 0.09), axis="x", mat="works_red", seg=16)
    horn.lathe([(0.099, 0.1385), (0.112, 0.144), (0.112, 0.162), (0.098, 0.1595)], (0.01, 0, 0.09), axis="x", mat="white", seg=20)
    horn.cyl(0.03, 0.05, (0.075, 0, 0.09), axis="x", mat="dark", seg=12, bevel=0)
    horn.cyl(0.037, 0.02, (-0.085, 0, 0.09), axis="x", mat="black", seg=14, bevel=0)
    # The gun, one barrel for each round.
    lower, at = arm("gun", (0.03, 0.315, 0.15), (0.02, 0.095, -0.115), (0.13, 0.01, 0.01), 0.044, ("y", 2), 2.7)
    gun = lower.part("gun", at)
    gun.box((0.23, 0.115, 0.13), (0.07, 0, 0), mat="gunmetal", bevel=0.014)
    gun.box((0.18, 0.09, 0.03), (0.06, 0, 0.076), mat="works_red", bevel=0.007)
    hazard(gun, 0.13, 0.05, (0.075, 0.06, 0.0), (0, 0, 90), 4, 0.008)
    hazard(gun, 0.13, 0.05, (0.075, -0.06, 0.0), (0, 0, -90), 4, 0.008)
    for z in (-0.031, 0.031):
        gun.cyl(0.021, 0.22, (0.26, 0, z), axis="x", mat="steel_dark", seg=12, bevel=0)
        gun.tube(0.03, 0.06, 0.009, (0.36, 0, z), axis="x", mat="gunmetal", seg=12, bevel=0)
    gun.box((0.03, 0.06, 0.12), (0.29, 0, 0), mat="iron", bevel=0.005)
    gun.cyl(0.062, 0.1, (0.05, 0.0, -0.095), axis="y", mat="works_grey", seg=16, bevel=0)
    gun.cyl(0.03, 0.112, (0.05, 0.0, -0.095), axis="y", mat="brass", seg=8, bevel=0)
    m.joint("muzzle", (0.4, 0, 0), on=gun)
    # And a claw, for picking up whoever fell behind.
    lower, at = arm("claw", (0.03, -0.315, 0.15), (0.02, -0.085, -0.12), (0.19, -0.01, -0.015), 0.044, ("z", 5), 1.9)
    claw = lower.part("claw", at)
    claw.cyl(0.055, 0.045, (0.0, 0, 0), axis="x", mat="steel_dark", seg=14, bevel=0)
    claw.cyl(0.036, 0.03, (0.03, 0, 0), axis="x", mat="works_red", seg=12, bevel=0)
    for a in (90, 210, 330):
        y, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        claw.pipe([(0.0, y * 0.045, z * 0.045), (0.055, y * 0.098, z * 0.098), (0.125, y * 0.088, z * 0.088), (0.18, y * 0.022, z * 0.022)], 0.025, "steel", 5, 2, r2=0.009)
        claw.rod((0.01, y * 0.03, z * 0.03), (0.075, y * 0.088, z * 0.088), 0.009, "chrome", seg=6)


# ---- More from the line ----

@model("foe_flat_pack")
def flat_pack(m):
    # A bulldozer, some assembly required. The box is the wrong way up.
    deep, wide, high, wall = 0.6, 0.66, 0.33, 0.016
    for s in (-1, 1):
        m.box((wall, wide, high), (s * deep / 2, 0, high / 2), mat="cardboard", bevel=0.004)
        m.box((deep, wall, high), (0, s * wide / 2, high / 2), mat="cardboard", bevel=0.004)
        # The flaps, and the tape that used to hold them together. The one in front has been torn off.
        for x, y, turn, size in ((s * deep / 2, 0, (0, s * 38, 0), (0.2, wide * 0.97, 0.014)), (0, s * wide / 2, (-s * 34, 0, 0), (deep * 0.97, 0.2, 0.014))):
            if x > 0:
                continue
            flap = m.part("flap_%d" % (len(m.parts)), (x, y, high - 0.004), turn)
            flap.sways("y" if x else "x", 2, 1.7, 0.2 * len(m.parts))
            flap.box(size, (size[0] / 2 * s if x else 0, size[1] / 2 * s if y else 0, 0), mat="cardboard", bevel=0.003)
            flap.box((0.2, 0.07, 0.018) if x else (0.07, 0.2, 0.018), (0.1 * s if x else 0, 0.1 * s if y else 0, 0), mat="canvas", bevel=0)
        m.box((wall + 0.006, 0.07, 0.16), (s * deep / 2, 0.24 * s, high - 0.08), mat="canvas", bevel=0)
        # Arrows that say which way is up.
        for y in (-0.215, -0.285):
            m.slab([(-0.011, 0.07), (0.011, 0.07), (0.011, 0.01), (0.032, 0.01), (0.0, -0.04), (-0.032, 0.01), (-0.011, 0.01)], 0.006, (s * (deep / 2 + wall / 2), s * y, 0.17), plane="yz", mat="black", bevel=0)
        m.box((0.006, 0.13, 0.012), (s * (deep / 2 + wall / 2), s * -0.25, 0.112), mat="black", bevel=0)
        m.box((0.16, 0.006, 0.12), (0.17, s * (wide / 2 + wall / 2), 0.17), mat="works_red", bevel=0)
        m.slab([(-0.05, -0.03), (0.035, -0.03), (0.035, 0.0), (0.012, 0.0), (0.012, 0.034), (-0.03, 0.034), (-0.03, 0.0), (-0.05, 0.0)], 0.007, (0.165, s * (wide / 2 + wall / 2 + 0.002), 0.165), plane="xz", mat="white", bevel=0)
        m.slab([(0.045, -0.035), (0.06, -0.035), (0.06, 0.02), (0.05, 0.02)], 0.007, (0.165, s * (wide / 2 + wall / 2 + 0.002), 0.165), plane="xz", mat="white", bevel=0)
    m.box((deep - 0.02, wide - 0.02, 0.2), (0, 0, 0.1), mat="dark", bevel=0)
    # The hole for lifting it by. Something is looking out.
    x = deep / 2 + wall / 2
    m.slab([(math.copysign(0.095, math.cos(a)) + math.cos(a) * 0.04, math.sin(a) * 0.04) for a in (math.tau * (i + 0.5) / 12 for i in range(12))], 0.008, (x, -0.02, 0.18), plane="yz", mat="black", bevel=0)
    for y in (-0.065, 0.025):
        lamp(m, (x - 0.004, y, 0.18), 0.024)
    # The blade, which is the only part with any paint on it.
    blade = m.part("blade", (0.16, -0.02, 0.2), (0, -13, 0))
    blade.sways("y", 2.5, 1.4)
    blade.box((0.03, 0.54, 0.34), (0, 0, 0.17), mat="rust", bevel=0.008)
    hazard(blade, 0.48, 0.2, (0.02, 0, 0.2), stripes=6, thick=0.014)
    blade.box((0.045, 0.54, 0.035), (0.01, 0, 0.335), mat="steel", bevel=0.006)
    for y in (-0.16, 0.16):
        blade.box((0.04, 0.05, 0.28), (-0.03, y, 0.16), mat="rust_dark", bevel=0.005)
    # A track, rolled up.
    roll = m.part("roll", (-0.13, 0.18, 0.34), (18, -12, 24))
    for i in range(15):
        a = math.tau * i / 15
        roll.box((0.052, 0.13, 0.024), (math.cos(a) * 0.135, 0, math.sin(a) * 0.135), (0, 90 - math.degrees(a), 0), "rubber", 0.003)
        roll.box((0.014, 0.12, 0.016), (math.cos(a) * 0.151, 0, math.sin(a) * 0.151), (0, 90 - math.degrees(a), 0), "iron", 0)
    roll.cyl(0.085, 0.1, axis="y", mat="rust", seg=16)
    roll.cyl(0.04, 0.12, axis="y", mat="steel_dark", seg=10)
    # Half a cab, with the glass still in its film.
    cab = m.part("cab", (-0.13, -0.15, 0.25), (9, -15, 16))
    cab.box((0.22, 0.24, 0.1), (0, 0, 0.05), mat="rust", bevel=0.008)
    cab.box((0.17, 0.19, 0.15), (0, 0, 0.17), mat="glass_dark", bevel=0.004)
    for x, y in ((-0.09, -0.1), (-0.09, 0.1), (0.09, -0.1), (0.09, 0.1)):
        cab.box((0.026, 0.026, 0.17), (x, y, 0.175), mat="rust", bevel=0.004)
    cab.box((0.26, 0.27, 0.025), (0.01, 0, 0.265), mat="rust_dark", bevel=0.007)
    studs(cab, [(x, y, 0.276) for x in (-0.09, 0.11) for y in (-0.11, 0.11)], 0.012, "z", "steel")
    both(lambda s: cab.box((0.05, 0.05, 0.012), (0.094, s * 0.03, 0.17), (45, 0, 0), "white", 0))
    m.rod((0.03, 0.27, 0.2), (0.0, 0.3, 0.53), 0.021, "iron", seg=9)
    m.tube(0.028, 0.1, 0.008, (-0.003, 0.303, 0.55), axis=(-0.09, 0.09, 1), mat="steel_dark", seg=10)
    # One arm of its own, and the key that comes with everything.
    arm = m.part("arm", (0.04, -0.27, 0.27))
    arm.sways("z", 5, 1.9)
    arm.cyl(0.045, 0.05, (0, 0, 0), mat="steel_dark", seg=12)
    arm.rod((0, 0, 0), (-0.02, -0.02, 0.24), 0.02, "works_red", seg=9)
    bead(arm, 0.032, (-0.02, -0.02, 0.24), "iron", seg=9)
    fore = arm.part("fore", (-0.02, -0.02, 0.24))
    fore.sways("y", 7, 1.1)
    fore.rod((0, 0, 0), (0.17, 0.05, 0.05), 0.016, "works_red", seg=8)
    key = fore.part("key", (0.18, 0.053, 0.053))
    key.sways("x", 55, 1.1)
    key.cyl(0.026, 0.03, axis="x", mat="iron", seg=10)
    key.pipe([(0, 0, -0.01), (0, 0, 0.11), (0.0, 0.002, 0.135), (0.02, 0.004, 0.145), (0.085, 0.006, 0.145)], 0.0115, "chrome", 6, 1)
    # The instructions. There are no words in them.
    paper = m.part("paper", (0.0, -0.4385, 0.272), (34, 0, -4))
    paper.box((0.15, 0.135, 0.006), mat="white", bevel=0)
    for x, y, w, h in ((-0.035, 0.03, 0.055, 0.045), (0.035, 0.03, 0.045, 0.02), (-0.035, -0.03, 0.03, 0.045), (0.03, -0.03, 0.06, 0.035)):
        paper.box((w, h, 0.01), (x, y, 0), mat="black", bevel=0)
    # And one screw, by itself.
    m.cyl(0.019, 0.014, (0.39, 0.2, 0.019), axis=(0.5, 0.86, 0), mat="steel", seg=6, bevel=0)
    m.rod((0.39, 0.2, 0.017), (0.427, 0.264, 0.01), 0.009, "steel", r2=0.005, seg=6)


@model("foe_safety_officer")
def safety_officer(m):
    # Nobody under its umbrella has ever come to any harm. It's the only thing it's good at.
    both(lambda s: crawler(m, s, 0.185, (-0.17, 0.062), (0.17, 0.062), 0.12, 2, 0.085))
    m.box((0.34, 0.26, 0.09), (-0.01, 0, 0.16), mat="rust_dark", bevel=0.01)
    m.box((0.4, 0.3, 0.03), (-0.005, 0, 0.215), mat="rust", bevel=0.008)
    hazard(m, 0.3, 0.075, (0.198, 0, 0.165), stripes=5)
    m.cyl(0.095, 0.03, (-0.01, 0, 0.24), mat="steel_dark", seg=18)
    # A cone for every occasion.
    cone = m.part("cone", (-0.16, -0.1, 0.23))
    cone.sways("x", 3, 0.9)
    cone.box((0.1, 0.1, 0.012), (0, 0, 0.006), mat="orange", bevel=0.003)
    cone.lathe([(0, 0.01), (0.036, 0.01), (0.022, 0.07), (0, 0.07)], mat="orange", seg=12)
    cone.lathe([(0, 0.068), (0.0235, 0.068), (0.0165, 0.1), (0, 0.1)], mat="white", seg=12)
    cone.lathe([(0, 0.098), (0.0165, 0.098), (0.007, 0.145), (0, 0.146)], mat="orange", seg=12)
    torso = m.part("torso", (0.01, 0, 0.25))
    torso.sways("z", 5, 3.4)
    line = [(0, 0, 0.0, 0.1, 0.085), (0.0, 0, 0.09, 0.12, 0.1), (0.005, 0, 0.2, 0.145, 0.108), (0, 0, 0.255, 0.1, 0.08)]
    sweep(torso, line, "works_grey", seg=14, smooth=2, square=2.8, ends=(0, 0))
    # The waistcoat can be seen from the next county.
    vest = [(x, y, z, w + 0.011, h + 0.011) for x, y, z, w, h in line]
    vest[0] = (0, 0, 0.02, 0.112, 0.096)
    sweep(torso, vest[:3] + [(0.002, 0, 0.245, 0.118, 0.094)], "orange", seg=14, smooth=2, square=2.8, ends=(0, 0))
    for z, w, h in ((0.075, 0.13, 0.11), (0.135, 0.146, 0.12)):
        sweep(torso, [(0.002, 0, z - 0.012, w, h), (0.003, 0, z + 0.012, w + 0.004, h + 0.002)], "glow_pale", seg=14, smooth=1, square=2.8, ends=(0, 0))
    torso.box((0.012, 0.012, 0.2), (0.118, 0, 0.13), mat="black", bevel=0)
    torso.box((0.014, 0.05, 0.04), (0.118, 0.06, 0.195), (0, -6, 0), "white", 0.003)
    head = torso.part("head", (0.01, 0, 0.255))
    head.sways("z", 9, 2.3)
    head.cyl(0.04, 0.05, (0, 0, 0.005), mat="iron", seg=12)
    head.box((0.15, 0.16, 0.11), (0.005, 0, 0.075), mat="works_grey", bevel=0.02)
    head.box((0.02, 0.13, 0.05), (0.077, 0, 0.08), mat="black", bevel=0.004)
    for s in (-1, 1):
        lamp(head, (0.085, s * 0.034, 0.08), 0.024)
        head.cyl(0.036, 0.03, (0.0, s * 0.09, 0.075), axis="y", mat="yellow", seg=12)
    head.box((0.02, 0.07, 0.014), (0.078, 0, 0.036), mat="black", bevel=0)
    head.lathe([(0, 0), (0.1, 0), (0.105, 0.008), (0.092, 0.018), (0.082, 0.05), (0.05, 0.073), (0, 0.08)], (0, 0, 0.125), mat="white", seg=18)

    def arm(s, bend, hand):
        name = "left" if s > 0 else "right"
        bead(torso, 0.05, (0, s * 0.15, 0.2), "rust", seg=10)
        upper = torso.part("arm_" + name, (0, s * 0.165, 0.2))
        upper.beam((0, 0, 0), bend, (0.045, 0.045), "works_grey", 0.007)
        fore = upper.part("fore_" + name, bend)
        fore.cyl(0.032, 0.06, axis="y", mat="iron", seg=10)
        fore.beam((0, 0, 0), hand, (0.045, 0.045), "orange", 0.007)
        fist(fore, hand, s, "rubber", 0.95)
        return upper, fore
    upper, fore = arm(1, Vector((-0.06, 0.05, -0.1)), Vector((-0.02, -0.065, 0.14)))
    # The umbrella: yellow and black, and as wide as it could be and still get through the door.
    canopy = fore.part("canopy", (-0.02, -0.065, 0.14), (0, -9, 0))
    canopy.sways("x", 2, 2.7)
    canopy.rod((0, 0, -0.16), (0, 0, 0.305), 0.016, "steel", seg=8)
    canopy.pipe([(0, 0, -0.15), (0.0, 0, -0.19), (0.03, 0, -0.205), (0.05, 0, -0.18)], 0.018, "rubber", 7, 2)
    at, r = Vector((0.09, -0.135, 0.31)), 0.445
    canopy.rod((0, 0, 0.3), at + Vector((0, 0, 0.16)), 0.015, "steel", seg=8)
    gores = 12
    for i in range(gores):
        a = 360 * i / gores
        mat = "black" if i % 2 else "yellow"
        arc(canopy, [(r, 0.0), (r * 0.9, 0.055), (r * 0.7, 0.108), (r * 0.42, 0.15), (r * 0.06, 0.17)], a, a + 360 / gores, 0.012, at, mat, 3, 0)
        t = math.radians(a)
        way = Vector((math.cos(t), math.sin(t), 0))
        canopy.pipe([at + way * r * 0.99 + Vector((0, 0, -0.006)), at + way * r * 0.7 + Vector((0, 0, 0.094)), at + way * 0.03 + Vector((0, 0, 0.152))], 0.006, "steel", 4, 2)
        bead(canopy, 0.013, at + way * r + Vector((0, 0, -0.004)), "steel", seg=6, rows=4)
    canopy.cyl(0.05, 0.025, at + Vector((0, 0, 0.17)), mat="rust", seg=12)
    top = canopy.part("beacon", at + Vector((0, 0, 0.18)))
    top.spins("z", 0.9)
    top.cyl(0.034, 0.05, (0, 0, 0.03), mat="glow_orange", seg=12, bevel=0.004)
    top.box((0.072, 0.03, 0.045), (0, 0, 0.03), mat="steel_dark", bevel=0)
    top.cyl(0.037, 0.012, (0, 0, 0.06), mat="rust", seg=12)
    # No entry.
    upper, fore = arm(-1, Vector((0.0, -0.06, -0.1)), Vector((0.14, 0.0, 0.05)))
    upper.swings("y", 6, 0.0)
    fore.sways("y", 8, 1.3)
    sign = fore.part("sign", (0.15, 0.0, 0.05))
    sign.rod((0, 0, -0.07), (0, 0, 0.1), 0.012, "steel", seg=7)
    sign.cyl(0.095, 0.014, (0.004, 0, 0.17), axis="x", mat="white", seg=20, bevel=0)
    sign.cyl(0.086, 0.02, (0.004, 0, 0.17), axis="x", mat="red", seg=20, bevel=0)
    sign.box((0.026, 0.12, 0.034), (0.004, 0, 0.17), mat="white", bevel=0)


@model("foe_prototype")
def prototype(m):
    # Version 0.1. It blows its own bubbles, and the left leg is from a different drawing.
    hips = m.part("hips", (-0.02, 0, 0.36))
    hips.bobs(0.014)
    hips.box((0.16, 0.22, 0.07), (0, 0, -0.01), mat="works_grey", bevel=0.012)
    hips.cyl(0.05, 0.06, (0, 0, 0.035), mat="iron", seg=12)
    torso = hips.part("torso", (0, 0, 0.055))
    torso.sways("x", 1.8, 1.9)
    torso.box((0.19, 0.27, 0.24), (0, 0, 0.13), mat="dark", bevel=0.006)
    # One side has its panels on.
    torso.hull([(x, y, z) for x, y, z in ((-0.115, 0.0, 0.0), (0.12, 0.0, 0.0), (-0.115, 0.145, 0.01), (0.11, 0.145, 0.01), (-0.125, 0.0, 0.27), (0.135, 0.0, 0.27), (-0.12, 0.165, 0.25), (0.12, 0.165, 0.25), (0.15, 0.0, 0.18), (0.14, 0.15, 0.18))], mat="white", bevel=0.014)
    studs(torso, [(0.142, 0.035, 0.235), (0.132, 0.125, 0.225), (0.126, 0.03, 0.03), (0.118, 0.12, 0.04)], 0.01, "x", "steel")
    # The other has what was behind them.
    for x in (-0.1, 0.105):
        for y in (-0.145,):
            torso.box((0.02, 0.02, 0.27), (x, y, 0.13), mat="steel", bevel=0)
    for z in (0.005, 0.262):
        torso.box((0.22, 0.02, 0.02), (0, -0.145, z), mat="steel", bevel=0)
        torso.box((0.02, 0.15, 0.02), (0.105, -0.07, z), mat="steel", bevel=0)
        torso.box((0.02, 0.15, 0.02), (-0.1, -0.07, z), mat="steel", bevel=0)
    torso.box((0.01, 0.1, 0.13), (0.102, -0.075, 0.155), mat="green", bevel=0)
    for y, z, w, h, mat in ((-0.095, 0.185, 0.03, 0.03, "black"), (-0.05, 0.185, 0.025, 0.018, "black"), (-0.06, 0.13, 0.04, 0.025, "black"), (-0.105, 0.125, 0.014, 0.014, "glow_green"), (-0.105, 0.15, 0.014, 0.01, "gold")):
        torso.box((0.014, w, h), (0.108, y, z), mat=mat, bevel=0)
    wires(torso, (0.1, -0.06, 0.085), ((0.05, -0.05, -0.1, "red"), (0.055, 0.02, -0.11, "yellow"), (0.045, -0.02, -0.07, "cloth_blue")))
    torso.coil((-0.06, -0.155, 0.03), (-0.06, -0.155, 0.23), 0.03, 7, 0.007, "copper", 4)
    torso.cyl(0.024, 0.2, (0.03, -0.15, 0.13), mat="brass", seg=10)
    # Tape, where it's meant to stop.
    hazard(torso, 0.16, 0.04, (0.147, 0.075, 0.11), (0, 4, 0), 4, 0.008)
    # Somebody has been throwing it at a wall.
    for at, turn in (((0.0, 0.166, 0.13), (0, 0, 90)), ((-0.125, 0.085, 0.14), (0, 0, 180))):
        base = Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4()

        def target(p):
            p.cyl(0.05, 0.01, axis="x", mat="yellow", seg=16, bevel=0)
            for k in (0, 2):
                line = [(0, 0)] + [(math.cos(math.radians(90 * k + 15 * j)) * 0.05, math.sin(math.radians(90 * k + 15 * j)) * 0.05) for j in range(7)]
                p.slab(line, 0.013, plane="yz", mat="black", bevel=0)
        torso._placed(target, base)
    # Its head is a camera on a spring.
    head = torso.part("head", (0.03, 0.02, 0.27))
    head.sways("y", 6, 0.8)
    head.coil((0, 0, -0.005), (0.01, 0, 0.07), 0.026, 4, 0.0065, "steel", 5)
    head.box((0.15, 0.13, 0.11), (0.02, 0, 0.12), mat="white", bevel=0.016)
    head.box((0.152, 0.03, 0.114), (0.02, 0.03, 0.12), mat="works_red", bevel=0.014)
    head.cyl(0.05, 0.05, (0.105, 0, 0.12), axis="x", mat="steel_dark", seg=16)
    head.dome(0.041, (0.122, 0, 0.12), axis="x", mat="glow_red", squash=(1, 1, 0.5), seg=14)
    head.box((0.03, 0.03, 0.03), (0.07, -0.072, 0.15), mat="black", bevel=0.004)
    head.dome(0.011, (0.085, -0.072, 0.15), axis="x", mat="glow_green", seg=8)
    # Behind it, a tank of soap and a hoop to blow it through.
    torso.lathe([(0, 0), (0.062, 0), (0.062, 0.02), (0, 0.02)], (-0.18, 0.05, 0.02), mat="steel", seg=14)
    torso.cyl(0.05, 0.13, (-0.18, 0.05, 0.1), mat="pink", seg=14, bevel=0)
    torso.cyl(0.058, 0.18, (-0.18, 0.05, 0.13), mat="glass_clear", seg=14, bevel=0)
    torso.lathe([(0, 0), (0.062, 0), (0.062, 0.018), (0.03, 0.035), (0, 0.035)], (-0.18, 0.05, 0.22), mat="steel", seg=14)
    torso.box((0.06, 0.04, 0.1), (-0.12, 0.05, 0.12), mat="iron", bevel=0.005)
    hoop = torso.part("hoop", (-0.16, -0.06, 0.2))
    hoop.sways("z", 7, 1.6)
    hoop.rod((0.03, 0, -0.1), (0, 0, 0.16), 0.014, "steel_dark", seg=8)
    hoop.cyl(0.026, 0.03, (0, 0, 0.16), mat="works_red", seg=10)
    big = 0.145
    hoop.ring(big, 0.013, (0, 0, 0.17 + big), axis="x", mat="copper", seg=26, sides=6)
    for (y, z, _), _a in ring_of(8, big, 20):
        hoop.box((0.032, 0.022, 0.022), (0, y, 0.17 + big + z), (math.degrees(math.atan2(z, y)), 0, 0), "steel_dark", 0)
    hoop.dome(big - 0.008, (0.0, 0, 0.17 + big), axis="x", mat="glass_clear", squash=(1, 1, 0.75), seg=18)
    hose(torso, [(-0.18, 0.05, 0.25), (-0.2, 0.03, 0.31), (-0.21, -0.04, 0.3), (-0.165, -0.06, 0.25)], 0.012, "pink", 6, 3)

    # The gun, held on with a clamp and some tape.
    shoulder = torso.part("gun_arm", (0.0, -0.165, 0.2))
    shoulder.sways("y", 2.5, 2.2)
    bead(shoulder, 0.042, (0, 0, 0), "iron", seg=10)
    shoulder.beam((0, 0, 0), (0.02, -0.075, 0.02), (0.05, 0.05), "works_grey", 0.006)
    gun = shoulder.part("gun", (0.02, -0.085, 0.02))
    gun.box((0.2, 0.075, 0.085), (0.0, 0, 0), mat="works_red", bevel=0.01)
    gun.box((0.09, 0.08, 0.025), (-0.02, 0, 0.05), mat="steel_dark", bevel=0.004)
    gun.cyl(0.021, 0.3, (0.2, 0, 0), axis="x", mat="glow_cyan", seg=10, bevel=0)
    for i in range(5):
        gun.ring(0.034, 0.0105, (0.125 + i * 0.045, 0, 0), axis="x", mat="copper", seg=14, sides=5)
    both(lambda s: gun.rod((0.1, 0, s * 0.045), (0.34, 0, s * 0.045), 0.007, "steel", seg=5))
    gun.cyl(0.05, 0.03, (0.345, 0, 0), axis="x", mat="white", seg=14)
    gun.dome(0.026, (0.358, 0, 0), axis="x", mat="glow_cyan", squash=(1, 1, 0.7), seg=10)
    m.joint("muzzle", (0.39, 0, 0), on=gun)
    gun.box((0.03, 0.082, 0.092), (0.065, 0, 0), mat="yellow", bevel=0.004)
    hose(gun, [(-0.1, 0.0, 0.01), (-0.15, 0.03, -0.02), (-0.13, 0.08, -0.07), (-0.08, 0.1, -0.08)], 0.0105, "rubber", 6, 3)
    # An arm that hasn't got anything to hold yet.
    arm = torso.part("arm", (0.0, 0.18, 0.2))
    arm.swings("y", 14, 0.5)
    bead(arm, 0.042, (0, 0, 0), "iron", seg=10)
    arm.rod((0, 0.01, 0), (-0.015, 0.04, -0.13), 0.018, "steel", seg=8)
    arm.box((0.06, 0.02, 0.09), (-0.005, 0.045, -0.06), (-12, 0, 0), "white", 0.005)
    fore = arm.part("fore", (-0.015, 0.04, -0.135))
    fore.cyl(0.027, 0.055, axis="y", mat="iron", seg=10)
    fore.rod((0, 0, 0), (0.11, 0, -0.03), 0.016, "steel", seg=8)
    for a in (-1, 1):
        fore.pipe([(0.105, a * 0.012, -0.03), (0.135, a * 0.04, -0.035), (0.175, a * 0.03, -0.045), (0.195, a * 0.006, -0.05)], 0.0105, "chrome", 5, 2)
    works_leg(hips, -1, 0.09, 0.33)
    # The other leg is a spring and a prayer.
    hip = hips.part("hip_left", (0, 0.09, -0.03))
    hip.cyl(0.036, 0.06, axis="y", mat="iron", seg=12)
    bend, ankle = Vector((0.04, 0.012, -0.135)), Vector((-0.045, 0, -0.13))
    both(lambda s: hip.rod((0, s * 0.02, 0), bend + Vector((0, s * 0.02, 0)), 0.0115, "steel", seg=7))
    hip.coil((0.005, 0, -0.02), bend * 0.92, 0.021, 5, 0.006, "yellow", 5)
    knee = hip.part("knee_left", bend)
    knee.cyl(0.03, 0.07, axis="y", mat="brass", seg=12)
    knee.cyl(0.012, 0.082, axis="y", mat="steel", seg=6, bevel=0)
    knee.beam((0, 0, 0), ankle, (0.032, 0.036), "white", 0.006, (0.8, 0.8))
    knee.ring(0.027, 0.006, ankle * 0.55, axis=ankle, mat="works_red", seg=12, sides=5)
    foot = knee.part("foot_left", ankle)
    foot.cyl(0.022, 0.06, axis="y", mat="iron", seg=10)
    foot.box((0.18, 0.1, 0.02), (0.03, 0, -0.055), mat="steel", bevel=0.005)
    foot.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-0.03, 0.03, -0.045), (0.05, 0.03, -0.045), (-0.02, 0.022, 0.0), (0.02, 0.022, 0.0))], mat="works_grey", bevel=0.005)
    foot.box((0.05, 0.09, 0.022), (0.09, 0, -0.036), mat="yellow", bevel=0.004)
    stride(hip, knee, foot, 0.0, by=22, lift=36)
