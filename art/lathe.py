"""Draws barrels, nozzles, lenses and blades as solid shapes, at exactly the angle of the ground.

    picture, end = drawn(shape, "front")

A shape is a list of parts made with `tube`, `ball` and `blade`. Places are (forward,
right, up) from where it joins on, in pixels of the solid thing: one forward is 0.7 across
the screen and half that down. The same shape is drawn for both views, `front`, coming
towards you, and `back`, going away, so the two always agree.

Colours are a ramp of five, from the shaded side to the lit one. The light comes from
above and the left, as it does on everything that's painted.
"""
import math
import random

from PIL import Image

RAMPS = {
    "steel": [(52, 51, 55), (76, 75, 78), (102, 100, 101), (131, 128, 126), (168, 164, 159)],
    "gun": [(42, 43, 49), (62, 64, 71), (84, 86, 93), (108, 111, 116), (142, 145, 147)],
    "iron": [(47, 44, 43), (68, 63, 60), (90, 84, 79), (115, 108, 101), (148, 140, 131)],
    "rust": [(74, 36, 24), (109, 51, 28), (143, 70, 34), (171, 93, 46), (194, 124, 74)],
    "brass": [(108, 62, 20), (156, 96, 26), (201, 137, 36), (232, 177, 58), (252, 219, 122)],
    "dark": [(30, 30, 34), (44, 44, 48), (62, 62, 66), (86, 86, 88), (120, 120, 118)],
    "red": [(86, 18, 24), (128, 26, 32), (176, 38, 42), (214, 58, 58), (240, 112, 100)],
    "teal": [(18, 46, 56), (28, 68, 80), (42, 94, 108), (66, 122, 134), (106, 160, 168)],
    "cream": [(92, 86, 66), (128, 121, 94), (166, 160, 128), (198, 193, 162), (226, 222, 196)],
    "bright": [(96, 102, 112), (128, 135, 145), (162, 170, 180), (196, 203, 210), (232, 236, 238)],
    "glow": [(150, 20, 30), (200, 30, 40), (238, 56, 60), (255, 112, 100), (255, 196, 180)],
    "glass": [(38, 84, 110), (58, 122, 150), (92, 164, 190), (142, 204, 220), (214, 244, 248)],
    "hot": [(150, 44, 16), (204, 78, 20), (240, 124, 34), (252, 176, 70), (255, 232, 160)],
    "copper": [(82, 38, 22), (124, 60, 34), (168, 88, 50), (204, 122, 74), (236, 170, 120)],
}
EDGE, HOLE = (12, 11, 15), (22, 21, 26)
WIDE, TALL = 72, 60
# Where the joint goes on the picture, seen from each side.
JOINT = {"front": (14, 18), "back": (14, 42)}
ACROSS, DOWN, UP = math.sqrt(0.5), math.sqrt(0.125), math.sqrt(0.75)
# Towards the eye, and towards the light, as (forward, right, up).
EYE = {"front": (0.6124, 0.6124, 0.5), "back": (-0.6124, 0.6124, 0.5)}
LIGHT = {"front": (0.12, 0.52, 0.846), "back": (-0.52, 0.12, 0.846)}


def tube(start, end, r0, r1=None, paint="steel", bore=0.0, marks=None):
    """A round bar, or a cone, between two places. `bore` is the hole in its far end."""
    return {"kind": "tube", "start": start, "end": end, "r0": r0, "r1": r0 if r1 is None else r1, "paint": paint, "bore": bore, "marks": marks}


def ball(middle, r, paint="steel"):
    return {"kind": "ball", "middle": middle, "r": r, "paint": paint}


def blade(start, long, high, paint="bright", teeth=None):
    """A flat bar that stands on its edge, with a round end."""
    return {"kind": "blade", "start": start, "long": long, "high": high, "paint": paint, "teeth": teeth}


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def screen(p, view):
    f, r, u = p
    if view == "front":
        return (f - r) * ACROSS, (f + r) * DOWN - u * UP
    return (f + r) * ACROSS, (r - f) * DOWN - u * UP


def behind(x, y, view):
    """A place that's drawn at this point of the screen. The others are towards the eye from it."""
    a, b = x / ACROSS, y / DOWN
    return ((a + b) / 2, (b - a) / 2, 0.0) if view == "front" else ((a - b) / 2, (a + b) / 2, 0.0)


def reach(part):
    if part["kind"] == "tube":
        r = max(part["r0"], part["r1"])
        return [(part["start"], r), (part["end"], r)]
    if part["kind"] == "ball":
        return [(part["middle"], part["r"])]
    f, r, u = part["start"]
    return [(part["start"], part["high"] + 2), ((f + part["long"], r, u), part["high"] + 2)]


def hit_tube(part, at, eye):
    start, end = part["start"], part["end"]
    along = tuple(e - s for s, e in zip(start, end))
    long = math.sqrt(dot(along, along))
    along = tuple(c / long for c in along)
    from_start = tuple(a - s for a, s in zip(at, start))
    u0, u1 = dot(from_start, along), dot(eye, along)
    q0 = tuple(c - u0 * a for c, a in zip(from_start, along))
    q1 = tuple(c - u1 * a for c, a in zip(eye, along))
    grows = (part["r1"] - part["r0"]) / long
    r = part["r0"] + grows * u0
    best = None
    a, b, c = dot(q1, q1) - (grows * u1) ** 2, dot(q0, q1) - grows * u1 * r, dot(q0, q0) - r * r
    if abs(a) > 1e-9 and b * b - a * c >= 0:
        root = math.sqrt(b * b - a * c)
        for t in ((-b + root) / a, (-b - root) / a):
            u = u0 + t * u1
            if 0 <= u <= long and part["r0"] + grows * u >= 0 and (best is None or t > best[0]):
                q = tuple(x + t * y for x, y in zip(q0, q1))
                size = math.sqrt(dot(q, q)) or 1
                best = (t, tuple(x / size - grows * y for x, y in zip(q, along)), u, q)
    if abs(u1) > 1e-9:
        for u, size, way in ((0.0, part["r0"], -1), (long, part["r1"], 1)):
            t = (u - u0) / u1
            q = tuple(x + t * y for x, y in zip(q0, q1))
            off = math.sqrt(dot(q, q))
            if off <= size and (best is None or t > best[0]):
                hole = way == 1 and off <= part["bore"]
                best = (t, None if hole else tuple(way * c for c in along), u, q)
    return best


def hit_ball(part, at, eye):
    from_middle = tuple(a - m for a, m in zip(at, part["middle"]))
    b, c = dot(from_middle, eye), dot(from_middle, from_middle) - part["r"] ** 2
    if b * b < c:
        return None
    t = -b + math.sqrt(b * b - c)
    q = tuple(x + t * y for x, y in zip(from_middle, eye))
    return t, tuple(x / part["r"] for x in q), 0.0, q


def hit_blade(part, at, eye):
    start, long, high = part["start"], part["long"], part["high"]
    best = None
    for side in (0.9, -0.9):
        t = (start[1] + side - at[1]) / eye[1]
        f, u = at[0] + t * eye[0] - start[0], at[2] + t * eye[2] - start[2]
        round_off = max(f - (long - high), 0)
        if 0 <= f and round_off <= high:
            half = math.sqrt(high * high - round_off * round_off)
            bite = part["teeth"] and int((f + (u > 0) * 1.6) // 1.9) % 2 == 0
            if abs(u) <= half + (1.1 if bite else 0) and (best is None or t > best[0]):
                rim = abs(u) > half - 0.9 or round_off > high - 1.2
                normal = (0, 0.4, 1 if u > 0 else -1) if side < 0 else (0, 1, 0)
                best = (t, normal, f, ("rim" if rim else "face", u))
    return best


def tone(part, found, light, luck):
    """Which of the ramp's five colours, or None for a hole."""
    _, normal, u, q = found
    if normal is None:
        return None
    if part["kind"] == "blade":
        if part["teeth"] and q[0] == "rim":
            return 0 if int(u // 1.9) % 2 else 3
        return 3 if q[1] > part["high"] * 0.35 else 2 if q[1] > -part["high"] * 0.4 else 1
    size = math.sqrt(dot(normal, normal)) or 1
    lit = max(dot(normal, light) / size, 0)
    step = 0 if lit < 0.18 else 1 if lit < 0.42 else 2 if lit < 0.68 else 3 if lit < 0.9 else 4
    marks = part.get("marks")
    if marks == "ports" and u % 5.6 > 2.4 and u > 2.5 and 0.35 < lit < 0.62:
        return None
    if marks == "flutes" and int((math.atan2(q[2], q[1]) + math.pi) / math.pi * 6 + 0.5) % 2 == 0:
        step -= 2
    if marks == "thread" and int((u + math.atan2(q[2], q[1]) / math.pi * 1.8) // 1.8) % 2 == 0:
        step -= 2
    if marks == "bands" and u % 5 < 1.6:
        step -= 1
    if luck.random() < 0.07:
        step += luck.choice((-1, 1))
    return max(0, min(4, step))


def drawn(shape, view):
    """The picture, and where on it the shape joins on."""
    nearest, luck = {}, random.Random(len(shape) * 7 + 3)
    x0, y0 = JOINT[view]
    for part in shape:
        ends = [(*screen(p, view), r + 1.5) for p, r in reach(part)]
        for x in range(max(0, math.floor(x0 + min(e[0] - e[2] for e in ends))), min(WIDE, math.ceil(x0 + max(e[0] + e[2] for e in ends)) + 1)):
            for y in range(max(0, math.floor(y0 + min(e[1] - e[2] for e in ends))), min(TALL, math.ceil(y0 + max(e[1] + e[2] for e in ends)) + 1)):
                found = {"tube": hit_tube, "ball": hit_ball, "blade": hit_blade}[part["kind"]](part, behind(x + 0.5 - x0, y + 0.5 - y0, view), EYE[view])
                if found and ((x, y) not in nearest or found[0] > nearest[x, y][0]):
                    nearest[x, y] = (found[0], part, found)
    out = Image.new("RGBA", (WIDE, TALL))
    for (x, y), (depth, part, found) in sorted(nearest.items()):
        step = tone(part, found, LIGHT[view], luck)
        # Darker where something nearer stands over it.
        over = [nearest[n] for n in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if n in nearest]
        if step is not None and any(o[0] > depth + 1.6 and o[1] is not part for o in over):
            step = max(step - 2, 0)
        out.putpixel((x, y), (*(HOLE if step is None else RAMPS[part["paint"]][step]), 255))
    for x in range(WIDE):
        for y in range(TALL):
            if (x, y) not in nearest and any(n in nearest for n in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                out.putpixel((x, y), (*EDGE, 255))
    return out


def spot(p, view):
    """Where a place on a shape is on its picture."""
    x, y = screen(p, view)
    return [round(JOINT[view][0] + x), round(JOINT[view][1] + y)]
