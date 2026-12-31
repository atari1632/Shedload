"""The mech everybody starts with. Every other part is made to the same measurements."""
from kit import both, model, stride


@model("chassis_legs")
def legs(m):
    # Two stout legs under a turntable, with amber guards on the thighs and three toes to a foot.
    hips = m.part("hips", (0, 0, 0.5))
    hips.bobs(0.018)
    hips.box((0.24, 0.24, 0.13), (0, 0, 0), mat="steel_dark", taper=(0.9, 0.85))
    hips.box((0.1, 0.2, 0.1), (0.13, 0, -0.02), mat="steel")
    hips.vents((0.13, 0.06), 3, (0.185, 0, -0.02), mat="dark")
    hips.cyl(0.15, 0.03, (0, 0, 0.075), mat="steel_dark")
    hips.lathe([(0, 0), (0.185, 0), (0.185, 0.03), (0.165, 0.045), (0, 0.045)], (0, 0, 0.08), mat="steel", bevel=0.006)
    hips.rivets([(0.165 * x, 0.165 * y, 0.115) for x, y in ((0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7), (1, 0), (-1, 0), (0, 1), (0, -1))], 0.011)
    m.joint("top", (0, 0, 0.125), on=hips)

    def leg(s):
        side = "left" if s > 0 else "right"
        hip = hips.part("hip_" + side, (0, s * 0.17, -0.02))
        hip.cyl(0.075, 0.09, (0, 0, 0), axis="y", mat="steel_dark")
        hip.cyl(0.04, 0.11, (0, 0, 0), axis="y", mat="steel")
        hip.beam((0, s * 0.01, 0.0), (0.06, s * 0.01, -0.2), (0.075, 0.09), mat="steel")
        # The thigh guard.
        hip.hull([(x, s * y, z) for x, y, z in ((-0.08, 0.03, 0.06), (0.09, 0.03, 0.07), (0.15, 0.03, -0.13), (-0.0, 0.03, -0.17), (-0.06, 0.085, 0.045), (0.08, 0.085, 0.05), (0.13, 0.085, -0.11), (0.01, 0.085, -0.15))], mat="paint", bevel=0.012)
        hip.rivets([(0.06, s * 0.085, 0.02), (-0.03, s * 0.085, 0.015), (0.095, s * 0.085, -0.09)], 0.01, "y" if s > 0 else "-y")
        knee = hip.part("knee_" + side, (0.06, s * 0.01, -0.2))
        knee.cyl(0.052, 0.11, axis="y", mat="steel_dark")
        knee.beam((0, 0, 0), (-0.05, 0, -0.2), (0.08, 0.085), mat="steel", taper=(0.8, 0.8))
        knee.hull([(0.02, -0.045, 0.0), (0.02, 0.045, 0.0), (0.06, -0.035, -0.03), (0.06, 0.035, -0.03), (-0.01, -0.05, -0.16), (-0.01, 0.05, -0.16), (0.02, -0.035, -0.15), (0.02, 0.035, -0.15)], mat="steel", bevel=0.008)
        knee.rod((-0.055, 0.0, -0.02), (-0.085, 0, -0.16), 0.014, mat="chrome")
        foot = knee.part("foot_" + side, (-0.05, 0, -0.215))
        foot.cyl(0.036, 0.1, axis="y", mat="steel_dark")
        foot.box((0.13, 0.11, 0.045), (0.02, 0, -0.035), mat="steel", taper=(0.75, 0.8))
        for y, turn in ((0.045, 14), (0, 0), (-0.045, -14)):
            foot.box((0.12, 0.036, 0.04), (0.125, y * 1.35, -0.045), (0, 8, turn), mat="steel", taper=(1, 0.7))
            foot.box((0.035, 0.03, 0.03), (0.19, y * 1.75, -0.05), (0, 20, turn), mat="steel_dark")
        foot.box((0.07, 0.05, 0.035), (-0.075, 0, -0.047), (0, -8, 0), mat="steel_dark")
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5)
    both(leg)


@model("body_hauler", ground=False)
def hauler(m):
    # A tractor cab with a blunt nose, hazard stripes round its skirt, and an engine with two stacks behind.
    m.box((0.46, 0.4, 0.24), (0.0, 0, 0.17), mat="paint", taper=(0.94, 0.92))
    m.box((0.38, 0.36, 0.06), (-0.01, 0, 0.305), mat="paint", taper=(0.86, 0.86))
    m.box((0.48, 0.42, 0.05), (0, 0, 0.045), mat="paint_dark")
    m.box((0.36, 0.3, 0.04), (0, 0, 0.01), mat="steel_dark")
    m.hull([(0.2, -0.17, 0.05), (0.2, 0.17, 0.05), (0.2, -0.17, 0.2), (0.2, 0.17, 0.2), (0.33, -0.13, 0.06), (0.33, 0.13, 0.06), (0.31, -0.13, 0.17), (0.31, 0.13, 0.17)], mat="paint")
    # The window, in a dark frame under a brow.
    m.box((0.03, 0.25, 0.09), (0.318, 0, 0.125), (0, -10, 0), mat="dark")
    m.box((0.02, 0.21, 0.055), (0.332, 0, 0.128), (0, -10, 0), mat="glass")
    m.box((0.09, 0.3, 0.025), (0.285, 0, 0.195), (0, 14, 0), mat="paint_dark")
    for y in (-0.15, 0.15):
        m.cyl(0.024, 0.03, (0.328, y * 0.95, 0.065), axis="x", mat="steel_dark")
        m.cyl(0.017, 0.012, (0.345, y * 0.95, 0.065), axis="x", mat="glow_amber")
    # Stripes round the skirt.
    for i in range(7):
        both(lambda s: m.box((0.034, 0.012, 0.052), (-0.2 + i * 0.066, s * 0.213, 0.045), (0, 24, 0), mat="black", bevel=0))
    # The engine.
    m.box((0.15, 0.32, 0.26), (-0.27, 0, 0.17), mat="steel_dark")
    m.vents((0.24, 0.16), 5, (-0.35, 0, 0.17), (0, 0, 180), mat="dark", frame="steel")
    for y in (-0.09, 0.09):
        m.cyl(0.034, 0.2, (-0.27, y, 0.38), mat="steel")
        m.tube(0.04, 0.06, 0.01, (-0.27, y, 0.49), mat="steel_dark")
        m.ring(0.037, 0.008, (-0.27, y, 0.33), mat="steel_dark")
    m.cyl(0.05, 0.02, (0.06, 0.06, 0.345), mat="steel_dark")
    m.ring(0.05, 0.008, (0.06, 0.06, 0.352), mat="steel")
    m.rivet_line((0.17, -0.13, 0.336), (-0.16, -0.13, 0.336), 5)
    m.rivet_line((0.17, 0.14, 0.336), (-0.16, 0.14, 0.336), 5)

    def hub(s):
        m.cyl(0.085, 0.05, (0, s * 0.21, 0.19), axis="y", mat="steel_dark")
        m.ring(0.07, 0.014, (0, s * 0.235, 0.19), axis="y", mat="steel")
        m.joint("shoulder_left" if s > 0 else "shoulder_right", (0, s * 0.235, 0.19))
    both(hub)


@model("arm_autocannon", ground=False)
def autocannon(m):
    # An amber shoulder box with a ribbed grey receiver slung under it.
    block = m.part("shoulder")
    block.cyl(0.07, 0.06, (0, -0.02, 0), axis="y", mat="steel_dark")
    block.box((0.27, 0.23, 0.25), (0, -0.155, 0.04), mat="paint")
    block.box((0.2, 0.17, 0.03), (0, -0.155, 0.175), mat="paint_dark")
    block.box((0.18, 0.02, 0.15), (0, -0.272, 0.04), mat="paint_dark")
    block.rivets([(x, -0.27, z) for x in (-0.11, 0.11) for z in (-0.05, 0.13)], 0.012, "-y")
    gun = m.part("gun", (0, -0.155, -0.15))
    gun.box((0.36, 0.13, 0.13), (0.02, 0, 0), mat="gunmetal")
    gun.box((0.3, 0.09, 0.04), (0.0, 0, 0.075), mat="steel_dark")
    for i in range(5):
        gun.box((0.022, 0.145, 0.145), (0.05 + i * 0.036, 0, 0), mat="gunmetal")
    gun.box((0.09, 0.02, 0.05), (-0.08, -0.07, 0.01), mat="dark")
    gun.cyl(0.06, 0.06, (0.235, 0, 0), axis="x", mat="steel_dark")
    gun.ring(0.055, 0.013, (0.265, 0, 0), axis="x", mat="steel")
    gun.pipe([(-0.15, -0.05, 0.03), (-0.21, -0.08, 0.06), (-0.19, -0.1, 0.17), (-0.12, -0.08, 0.2)], 0.014)
    m.joint("socket", (0.24, 0, 0), on=gun)
    m.joint("feed", (-0.02, -0.03, -0.06), on=gun)
    m.joint("bolt", (0, 0, -0.065), on=gun)


@model("barrel_standard_barrel", ground=False)
def standard_barrel(m):
    m.cyl(0.043, 0.24, (0.12, 0, 0), axis="x", mat="steel_dark")
    m.cyl(0.052, 0.06, (0.03, 0, 0), axis="x", mat="gunmetal")
    m.tube(0.056, 0.07, 0.02, (0.255, 0, 0), axis="x", mat="steel_dark")
    m.joint("muzzle", (0.29, 0, 0))


@model("feed_box_magazine", ground=False)
def box_magazine(m):
    m.box((0.13, 0.08, 0.17), (0, 0, -0.09), mat="yellow")
    m.box((0.14, 0.09, 0.025), (0, 0, -0.17), mat="steel_dark")
    m.box((0.115, 0.07, 0.03), (0, 0, 0.0), mat="steel_dark")
    for x in (-0.035, 0, 0.035):
        m.box((0.012, 0.086, 0.12), (x, 0, -0.09), mat="paint_dark")
    for x in (-0.03, 0.03):
        m.cyl(0.014, 0.05, (x, 0, 0.02), mat="brass")
