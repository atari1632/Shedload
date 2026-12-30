"""What every barrel, nozzle, lens and head looks like, for `lathe.py` to draw.

Each starts a little inside the gun, so that no gap can show, and points forward. They're
named after their component. One that only suits one type of weapon has that in front:
`chainsaw_diamond_bit`.
"""
from lathe import ball, blade, tube

IN = -3.0      # Where they all start.


def pipe(long, r, paint="steel", collar=1.1, brake=0.9, marks=None, side=0.0, up=0.0, bore=0.62):
    """A plain barrel, with a thicker collar where it joins and a ring round its end."""
    parts = [tube((IN, side, up), (long, side, up), r, None, paint, r * bore, marks)]
    if collar:
        parts.append(tube((IN, side, up), (2.5, side, up), r + collar, None, paint))
    if brake:
        parts.append(tube((long - 3.4, side, up), (long, side, up), r + brake, None, paint, r * bore))
    return parts


def ring(at, r, paint="steel", wide=1.8):
    return tube((at, 0, 0), (at + wide, 0, 0), r, None, paint)


def block(r=4.6, long=4.5, paint="gun"):
    """What two or more barrels are bolted to."""
    return tube((IN, 0, 0), (long, 0, 0), r, None, paint)


BARRELS = {
    # Light
    "carbine_barrel": pipe(21, 2.4),
    "snub_barrel": pipe(12, 2.7),
    "long_light_barrel": pipe(37, 2.2) + [ring(18, 3.1)],
    "twin_light_barrel": [block(4.0)] + pipe(20, 2.0, side=2.7, collar=0) + pipe(20, 2.0, side=-2.7, collar=0),
    "rotary_cluster": [tube((IN, 0, 0), (24, 0, 0), 1.6, None, "dark")]
        + [part for s, u in ((0, 3.1), (2.9, 1.0), (1.8, -2.5), (-1.8, -2.5), (-2.9, 1.0)) for part in pipe(25, 1.35, side=s, up=u, collar=0, brake=0)]
        + [ring(3, 5.0, "gun", 2.6), ring(18, 4.9, "gun", 2.2)],
    "drainpipe": pipe(19, 4.0, "rust", collar=1.0, brake=1.0, bore=0.78),
    # Medium
    "standard_barrel": pipe(20, 3.6),
    "short_barrel": pipe(13, 3.8),
    "long_barrel": pipe(35, 3.3) + [ring(16, 4.3)],
    "twin_barrel": [block(5.0)] + pipe(28, 2.6, side=3.3, collar=0) + pipe(28, 2.6, side=-3.3, collar=0) + [ring(15, 1.0)],
    "triple_barrel": [block(5.6)] + [part for s, u in ((-3.1, -1.6), (3.1, -1.6), (0, 3.0)) for part in pipe(28, 2.2, side=s, up=u, collar=0)],
    "ported_barrel": pipe(28, 3.5, marks="ports"),
    "choked_barrel": [tube((IN, 0, 0), (12, 0, 0), 4.0), tube((12, 0, 0), (19, 0, 0), 4.0, 2.5, "steel", 1.7), ring(1, 4.9)],
    "flared_bell": [tube((IN, 0, 0), (9, 0, 0), 3.2, None, "steel"), ring(8, 4.1, "brass"), tube((9, 0, 0), (17, 0, 0), 3.2, 4.8, "brass"),
        tube((17, 0, 0), (23, 0, 0), 4.8, 8.4, "brass", 7.2)],
    "bent_barrel": [tube((IN, 0, 0), (2.5, 0, 0), 4.7), tube((IN, 0, 0), (19, 0, 0), 3.5), ring(14, 4.3), ball((19, 0, 0), 3.9),
        tube((19, 0, 0), (19, 10, 0), 3.5), tube((19, 7, 0), (19, 10, 0), 4.4, None, "steel", 2.3)],
    # Heavy
    "siege_barrel": pipe(20, 5.6, "iron", 1.2, 1.2) + [ring(9, 6.5, "iron", 2.4)],
    "stub_barrel": pipe(12, 6.2, "iron", 1.1, 1.0),
    "extra_long_barrel": pipe(48, 5.0, "iron", 1.4, 1.5) + [ring(13, 6.2, "iron", 2.4), ring(29, 5.9, "iron", 2.4)],
    "twin_heavy_barrel": [block(7.0, 5.5)] + pipe(28, 3.9, "iron", side=4.9, collar=0) + pipe(28, 3.9, "iron", side=-4.9, collar=0),
    "fluted_barrel": pipe(28, 5.0, marks="flutes"),
    # Nozzles
    "fan_nozzle": [tube((IN, 0, 0), (8, 0, 0), 2.6), tube((8, 0, 0), (16, 0, 0), 2.6, 5.6, "brass", 4.6)],
    "jet_nozzle": [tube((IN, 0, 0), (5, 0, 0), 3.4, None, "gun"), tube((5, 0, 0), (15, 0, 0), 2.9, 1.5, "steel", 0.8)],
    "fogger": [tube((IN, 0, 0), (7, 0, 0), 2.4), ball((11, 0, 0), 5.0, "steel"), ring(3, 3.4, "brass")],
    "dripper": [tube((IN, 0, 0), (11, 0, 0), 2.8, None, "copper"), ball((11, 0, 0), 2.9, "copper"), tube((11, 0, 0), (11, 0, -6), 2.6, 1.6, "copper")],
    "twin_nozzle": [block(4.0)] + pipe(13, 1.9, side=2.6, collar=0, paint="brass") + pipe(13, 1.9, side=-2.6, collar=0, paint="brass"),
    "long_lance": [tube((IN, 0, 0), (5, 0, 0), 3.2, None, "gun"), tube((5, 0, 0), (36, 0, 0), 1.7, None, "copper"), tube((33, 0, 0), (37, 0, 0), 2.6, None, "brass", 1.2)],
    "sprinkler": [tube((IN, 0, 0), (10, 0, 0), 2.3, None, "copper"), tube((10, 0, 0), (13, 0, 0), 2.6, 6.2, "brass"), tube((13, 0, 0), (15, 0, 0), 6.2, None, "brass", 1.6)],
    "high_pressure_nozzle": [tube((IN, 0, 0), (8, 0, 0), 4.4, None, "gun", 0, "bands"), tube((8, 0, 0), (20, 0, 0), 2.6, 2.0, "brass", 1.1), ring(17, 3.0, "brass")],
    # Lenses and coils
    "plain_lens": [tube((IN, 0, 0), (7, 0, 0), 4.6, None, "dark"), tube((7, 0, 0), (8, 0, 0), 3.0, None, "glow")],
    "long_focus": [tube((IN, 0, 0), (9, 0, 0), 4.6, None, "dark"), tube((9, 0, 0), (21, 0, 0), 3.4, None, "gun"), ring(14, 4.1, "dark"), tube((21, 0, 0), (22, 0, 0), 2.4, None, "glow")],
    "wide_focus": [tube((IN, 0, 0), (4, 0, 0), 4.6, None, "dark"), tube((4, 0, 0), (9, 0, 0), 4.6, 7.2, "gun"), tube((9, 0, 0), (10, 0, 0), 5.6, None, "glass")],
    "splitter_prism": [tube((IN, 0, 0), (5, 0, 0), 4.6, None, "dark"), ball((8, 0, 0), 4.2, "glass"), tube((8, 0, 0), (8, 7, 0), 1.4, None, "glow"), tube((8, 0, 0), (8, -7, 0), 1.4, None, "glow"), tube((8, 0, 0), (15, 0, 0), 1.4, None, "glow")],
    "twin_emitter": [tube((IN, 0, 0), (3, 0, 0), 5.2, None, "dark")] + [part for s in (-3.1, 3.1) for part in (tube((3, s, 0), (12, s, 0), 2.4, None, "gun"), tube((12, s, 0), (13, s, 0), 1.6, None, "glow"))],
    "mirror_head": [tube((IN, 0, 0), (6, 0, 0), 4.6, None, "dark"), tube((6, 0, 0), (10, 0, 0), 3.6, 6.2, "bright"), tube((10, 0, 0), (11, 0, 0), 6.2, None, "bright", 1.4)],
    "ring_coil": [tube((IN, 0, 0), (17, 0, 0), 2.4, None, "dark")] + [ring(at, 5.4, "copper", 1.7) for at in (3, 7.5, 12)] + [ball((17, 0, 0), 2.8, "glass")],
    "fork": [tube((IN, 0, 0), (5, 0, 0), 4.6, None, "copper")] + [part for s in (-3.2, 3.2) for part in (tube((4, s, 0), (17, s, 0), 1.3, None, "copper"), ball((17, s, 0), 2.1, "glass"))],
    "cooled_lens": [tube((IN, 0, 0), (14, 0, 0), 3.4, None, "dark")] + [ring(at, 5.6, "bright", 1.1) for at in (1, 4, 7, 10)] + [tube((14, 0, 0), (15, 0, 0), 2.6, None, "glow")],
    "cracked_lens": [tube((IN, 0, 0), (7, 0, 0), 4.8, None, "rust"), tube((7, 0, 0), (8, 0, 0), 3.4, None, "glass", 1.2)],
    # Heads
    "chainsaw_carbide_chain": [blade((IN, 0, 0), 27, 4.4, "bright", True)],
    "chainsaw_ripper_chain": [blade((IN, 0, 0), 27, 5.4, "iron", True)],
    "chainsaw_diamond_bit": [blade((IN, 0, 0), 27, 4.4, "glass", True)],
    "chainsaw_hot_blade": [blade((IN, 0, 0), 27, 4.4, "hot", True)],
    "diamond_bit": [tube((IN, 0, 0), (4, 0, 0), 4.8, None, "gun"), tube((4, 0, 0), (21, 0, 0), 5.0, 0.2, "glass", 0, "thread")],
    "hollow_bit": [tube((IN, 0, 0), (4, 0, 0), 4.0, None, "gun"), tube((4, 0, 0), (18, 0, 0), 4.6, None, "bright", 3.4, "thread")],
    "barbed_hook": [tube((IN, 0, 0), (12, 0, 0), 1.3, None, "steel"), tube((10, 0, 0), (20, 0, 0), 3.0, 0.2, "bright"),
        tube((13, 0, 0), (7, 0, 5), 1.5, 0.4, "bright"), tube((13, 0, 0), (7, 4.6, -2), 1.5, 0.4, "bright"), tube((13, 0, 0), (7, -4.6, -2), 1.5, 0.4, "bright")],
    "tungsten_spike": [tube((IN, 0, 0), (5, 0, 0), 3.6, None, "gun"), tube((5, 0, 0), (24, 0, 0), 2.9, 0.2, "bright")],
    "spiked_ball": [tube((IN, 0, 0), (9, 0, 0), 1.2, None, "iron"), ball((3, 0, 0), 1.9, "iron"), ball((14, 0, 0), 5.4, "iron")]
        + [tube((14, 0, 0), (14 + 8.4 * f, 8.4 * r, 8.4 * u), 1.5, 0.2, "bright") for f, r, u in ((1, 0, 0), (0, 0, 1), (0, 1, 0), (0, -1, 0), (0.6, 0.6, 0.5), (0, 0, -1))],
    "magnet_claw": [tube((IN, 0, 0), (5, 0, 0), 3.0, None, "gun"), tube((5, -4.4, 0), (5, 4.4, 0), 2.6, None, "red")]
        + [part for s in (-4.4, 4.4) for part in (ball((5, s, 0), 2.6, "red"), tube((5, s, 0), (12, s, 0), 2.6, None, "red"), tube((12, s, 0), (15.5, s, 0), 2.6, None, "bright"))],
    "hydraulic_jaw": [tube((IN, 0, 0), (5, 0, 0), 4.0, None, "gun")]
        + [part for s in (-1, 1) for part in (tube((4, 1.5 * s, 0), (12, 6.0 * s, 0), 2.0, None, "iron"), ball((12, 6.0 * s, 0), 2.1, "iron"), tube((12, 6.0 * s, 0), (20, 1.6 * s, 0), 2.0, 0.6, "iron"))],
    "boxing_glove": [tube((IN, 0, 0), (3, 0, 0), 3.2, None, "gun"), tube((3, 0, 0), (12, 0, 0), 2.4, None, "bright", 0, "thread"),
        tube((12, 0, 0), (15, 0, 0), 3.3, None, "cream"), ball((19, 0, 0), 5.2, "red"), ball((17, -3.6, 1.5), 2.6, "red")],
    "hot_blade": [tube((IN, 0, 0), (5, 0, 0), 3.4, None, "gun"), blade((4, 0, 0), 19, 3.4, "hot")],
}

# Where the shot leaves, for any that doesn't end straight ahead.
MUZZLES = {"bent_barrel": (19, 10, 0), "dripper": (11, 0, -6)}


def furthest(shape):
    """How far forward a shape goes."""
    return max({"tube": lambda p: max(p["start"][0], p["end"][0]), "ball": lambda p: p["middle"][0] + p["r"], "blade": lambda p: p["start"][0] + p["long"]}[p["kind"]](p) for p in shape)


# What's part of the gun itself, but still has to lie along the ground: a laser's tube and a
# harpoon's launcher.
HOUSINGS = {
    "arm_laser": [tube((-4, 0, 0), (17, 0, 0), 5.0, None, "dark"), ring(4, 5.3, "red", 1.7), ring(8, 5.3, "red", 1.7), ring(12, 5.3, "red", 1.7)],
    "arm_harpoon": [tube((-4, 0, 0), (17, 0, 0), 5.2, None, "teal", 2.6), ring(6, 5.6, "cream", 2.6), ring(14, 5.9, "teal", 3)],
}
