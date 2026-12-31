"""What stands on the map of the world. It's all seen from +X, from a long way off, so it's simple and bold."""
import math
from random import Random

from kit import both, model
from mathutils import Matrix, Vector, noise
from shapes_foes_a import _closed, bead
from shapes_props import UP, boulder, cog_line, facet, ground, leaves, overgrow, placed, skin


# ---- Land ----

def peak(p, at, r, high, luck, mat, seg=12, rows=5, ridges=4, sharp=1.35, rough=0.12, lean=(0, 0), cap=None, squash=1.0):
    """A mountain with ridges down it. `sharp` is how much steeper it gets towards the top, and `lean` moves its top.
    `cap` is (material, how far up, how ragged), for snow or for bare rock."""
    phase, off = luck.random() * math.tau, luck.random() * 40
    points = []
    for i in range(rows):
        t = i / rows
        for k in range(seg):
            a = math.tau * (k + 0.5 * (i % 2)) / seg
            far = r * (1 - t) ** sharp * (1 + 0.2 * math.cos(ridges * a + phase) * (1 - 0.4 * t) + rough * 2 * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, off + t * 2))))
            z = high * t + (high * rough * 0.5 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, off + 9 + t * 3))) if i else -0.03)
            points.append((at[0] + math.cos(a) * far + lean[0] * t, at[1] + math.sin(a) * far * squash + lean[1] * t, z))
    points.append((at[0] + lean[0], at[1] + lean[1], high))
    faces = [tuple(reversed(range(seg)))]
    for i in range(rows - 1):
        for k in range(seg):
            a, b, c, d = i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k
            faces += [(a, b, c), (a, c, d)] if i % 2 else [(a, b, d), (b, c, d)]
    faces += [((rows - 1) * seg + k, (rows - 1) * seg + (k + 1) % seg, len(points) - 1) for k in range(seg)]
    first = len(p.faces)
    p._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)
    crisp(p, first, luck)
    if cap:
        for i in range(first, len(p.faces)):
            middle = sum((p.verts[v] for v in p.faces[i]), Vector()) / len(p.faces[i])
            a = math.atan2(middle.y - at[1], middle.x - at[0])
            if middle.z > high * (cap[1] - cap[2] * math.cos(ridges * a + phase) + luck.uniform(-0.04, 0.04)):
                p.mats[i] = cap[0]


def crisp(p, first, luck, share=1.0):
    """Flat faces, each a shade of its own."""
    facet(p, first, share)
    for i in range(first, len(p.faces)):
        p.tone[i] = luck.random()


def pane(p, at, out, wide, high, mat, up=UP):
    """A flat patch, such as a window. `out` is the way it faces."""
    at, out = Vector(at), Vector(out).normalized()
    side = up.cross(out).normalized()
    over = out.cross(side)
    skin(p, [at + side * a * wide / 2 + over * b * high / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], [[out] * 4], [mat], [p.whole.luck.random()])


def gem(p, at, way, r, long, mat="crystal"):
    """One crystal with a point."""
    p.lathe([(0, 0), (r * 0.8, 0), (r, long * 0.6), (0, long)], at, axis=Vector(way), mat=mat, seg=5)


@model("prop_map_volcano")
def volcano(m):
    # The one place on the map that nobody has to look up.
    p = m.root
    luck = Random(5)
    seg = 30
    profile = [(1.0, -0.03), (0.86, 0.09), (0.69, 0.24), (0.55, 0.43), (0.43, 0.65), (0.335, 0.88), (0.265, 1.1), (0.225, 1.27), (0.175, 1.26), (0.13, 1.12)]
    streams = ((14, 0.5), (-58, 0.42), (82, 0.45))
    points = []
    for i, (r, z) in enumerate(profile):
        for k in range(seg):
            a = math.tau * (k + 0.5 * (i % 2)) / seg
            down = max(0, 1 - i / 7)
            far = r * (1 + 0.09 * math.cos(7 * a + 1) * (0.3 + down) + 0.16 * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, i * 0.35))) * (0.35 + down))
            up = z + 0.09 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, 7 + i * 0.6))) * (1 if i else 0)
            if i in (7, 8):      # The rim is broken where the lava goes over it.
                up -= sum(0.085 * max(0, 1 - abs((math.degrees(a) - s + 180) % 360 - 180) / 26) for s, _ in streams)
            points.append((math.cos(a) * far, math.sin(a) * far, up))
    faces = [tuple(reversed(range(seg)))]
    rows = len(profile)
    for i in range(rows - 1):
        for k in range(seg):
            a, b, c, d = i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k
            faces += [(a, b, c), (a, c, d)] if i % 2 else [(a, b, d), (b, c, d)]
    faces.append(tuple(range((rows - 1) * seg, rows * seg)))
    first = len(p.faces)
    p._solid(points, faces, (0, 0, 0), (0, 0, 0), "basalt", 0)
    crisp(p, first, luck)
    for i in range(first, len(p.faces)):
        middle = sum((p.verts[v] for v in p.faces[i]), Vector()) / len(p.faces[i])
        if middle.z > 1.0 + luck.uniform(-0.12, 0.12):
            p.mats[i] = "char"
    high = ground(p)
    p.lathe([(0, 0.02), (0.19, 0.0), (0, 0.022)][:2] + [(0.1, 0.03), (0, 0.035)], (0, 0, 1.165), mat="glow_lava", seg=16)
    bead(p, 0.05, (0.03, -0.04, 1.19), "glow_amber", (1.3, 1, 0.35))

    def stream(a0, bend, wide, start, stop, seed, count=15):
        # A strip that lies on the slope, and is thicker down its middle.
        rows = []
        for i in range(count + 1):
            t = i / count
            far = start + (stop - start) * t
            a = math.radians(a0) + bend * 0.5 * math.sin(t * 3.1 + seed) * t + 0.35 * noise.noise(Vector((t * 4, seed * 3.7, 0))) * t
            w = wide * (0.75 + 0.75 * t) * (1 + 0.35 * noise.noise(Vector((t * 7, seed, 4)))) * (0.35 if i == count else 1)
            middle, side = Vector((math.cos(a) * far, math.sin(a) * far, 0)), Vector((-math.sin(a), math.cos(a), 0))
            rows.append([Vector((q.x, q.y, high(q.x, q.y) + lift)) for q, lift in ((middle - side * w, -0.012), (middle - side * w * 0.45, 0.022), (middle + side * w * 0.45, 0.022), (middle + side * w, -0.012))])
        faces = [(i * 4 + k, i * 4 + 4 + k, i * 4 + 5 + k, i * 4 + 1 + k) for i in range(count) for k in range(3)]
        flat = [(v - Vector((0, 0, 0.3))).normalized() * 0.4 + UP for row in rows for v in row]
        skin(p, [v for row in rows for v in row], faces, [[flat[i] for i in f] for f in faces], ["glow_lava"] * len(faces), [0.5] * len(faces))
        return rows[-1][1]
    for i, (a, bend) in enumerate(streams):
        stream(a, bend, 0.042, 0.15, (0.99, 0.9, 0.93)[i], i + 1)
        stream(a + (11, -13, 12)[i], (0.9, -1.0, 0.9)[i], 0.022, 0.42, (0.86, 0.8, 0.78)[i], i + 5, 8)
    for x, y, r in ((0.9, -0.34, 0.09), (0.72, 0.62, 0.1), (-0.2, 0.95, 0.09), (0.1, -0.94, 0.1), (-0.85, 0.35, 0.1), (-0.7, -0.62, 0.11)):
        first = len(p.faces)
        boulder(p, (x, y, 0.0), (r, r * 0.85, r * 0.75), luck, "basalt", 9, 0)


@model("prop_map_mountains")
def mountains(m):
    # Blue hills with a hole in the front of them, and what they were digging for sticking out of the top.
    p = m.root
    luck = Random(12)
    cap = ("slate", 0.62, 0.16)
    for x, y, r, high, lean in ((-0.12, 0.06, 0.52, 1.1, (0.0, -0.03)), (-0.05, -0.42, 0.42, 0.8, (0, 0.02)), (-0.1, 0.5, 0.42, 0.88, (-0.02, 0.0)), (0.24, 0.24, 0.32, 0.52, (0, 0)), (0.22, -0.26, 0.32, 0.56, (0.0, 0.03)), (-0.42, -0.2, 0.34, 0.66, (0, 0)), (-0.4, 0.3, 0.34, 0.6, (0, 0)), (0.12, -0.68, 0.24, 0.36, (0, 0)), (0.12, 0.72, 0.22, 0.34, (0, 0))):
        peak(p, (x, y), r, high, luck, "mine_rock", 11, 5, 4, 1.25, 0.14, lean, cap)
    # The way in: a mound with timber round a black hole, a lamp, and rails that come out of it.
    peak(p, (0.24, 0.0), 0.34, 0.5, luck, "mine_rock", 10, 3, 3, 0.7, 0.08)

    def adit(q):
        q.box((0.2, 0.2, 0.23), (-0.1, 0, 0.115), mat="wood_dark", bevel=0)
        pane(q, (0.004, 0, 0.105), (1, 0, 0), 0.19, 0.22, "black")
        for s in (-1, 1):
            q.beam((0.01, s * 0.115, -0.02), (0.005, s * 0.095, 0.225), (0.044, 0.048), "wood", 0.004)
            q.beam((0.0, s * 0.055, 0.215), (0.0, s * 0.105, 0.15), (0.022, 0.028), "wood_dark", 0)
        q.box((0.06, 0.3, 0.048), (0.012, 0, 0.24), (1.5, 0, 0), mat="wood", bevel=0.005)
        q.box((0.12, 0.26, 0.018), (-0.03, 0, 0.27), (0, 10, 0), mat="wood_dark", bevel=0)
        q.rod((0.045, 0.0, 0.225), (0.045, 0.0, 0.19), 0.006, "iron", seg=4)
        q.cyl(0.03, 0.014, (0.045, 0, 0.19), mat="iron", r2=0.012, seg=8, bevel=0)
        bead(q, 0.027, (0.045, 0, 0.166), "glow_amber", seg=8)
        for s in (-1, 1):
            q.box((0.24, 0.012, 0.014), (0.09, s * 0.042, 0.022), mat="steel", bevel=0)
        for i in range(4):
            q.box((0.026, 0.13, 0.014), (-0.0 + i * 0.056, 0, 0.01), (0, 0, luck.uniform(-5, 5)), mat="wood_dark", bevel=0)
    p._placed(adit, placed((0.62, 0, 0)) @ Matrix.Scale(1.35, 4))
    for x, y, r in ((0.66, 0.24, 0.06), (0.69, -0.23, 0.065), (0.6, -0.34, 0.05)):
        boulder(p, (x, y, 0.005), (r, r * 0.9, r * 0.75), luck, "mine_rock", 8, 0)
    high = ground(p)
    for x, y, r, long, lean in ((0.32, 0.46, 0.036, 0.2, (0.5, 0.35)), (0.36, -0.52, 0.036, 0.19, (0.5, -0.3)), (0.08, 0.13, 0.04, 0.22, (0.75, 0.3)), (0.15, -0.44, 0.03, 0.16, (0.7, -0.1)), (-0.42, 0.02, 0.036, 0.19, (-0.6, 0.1)), (0.42, 0.2, 0.026, 0.13, (0.5, 0.4))):
        for k, (dx, dy, size) in enumerate(((0, 0, 1), (0.035, 0.045, 0.68), (0.03, -0.05, 0.55))):
            spot = Vector((x + dx, y + dy, high(x + dx, y + dy) - 0.035))
            gem(p, spot, (lean[0] + dx * 9, lean[1] + dy * 11, 1), r * (0.6 + 0.4 * size), long * size)


@model("prop_map_mountain_snow")
def mountain_snow(m):
    # Two and a half peaks, and nobody has been up any of them.
    p = m.root
    luck = Random(23)
    for x, y, r, high, lean, at in ((-0.05, 0.1, 0.52, 0.9, (0.02, 0.03), 0.4), (0.02, -0.34, 0.4, 0.66, (0.0, -0.02), 0.42), (-0.12, 0.48, 0.3, 0.46, (0, 0), 0.4), (0.27, -0.03, 0.26, 0.32, (0, 0), 0.5), (-0.36, -0.14, 0.32, 0.46, (0, 0), 0.4)):
        peak(p, (x, y), r, high, luck, "mine_rock", 14, 7, 4, 1.3, 0.14, lean, ("snow", at, 0.2))
    # Drifts against the foot of it.
    for x, y, r in ((0.42, 0.27, 0.17), (0.38, -0.36, 0.19), (-0.02, -0.63, 0.14), (0.12, 0.62, 0.15), (-0.5, 0.2, 0.17), (-0.42, -0.42, 0.16)):
        p.dome(r * 1.35, (x * 0.88, y * 0.9, -0.012), (0, 0, math.degrees(math.atan2(y, x)) + 90 + luck.uniform(-15, 15)), "snow", (1.25, 0.72, 0.2), 14)


@model("prop_map_mesa")
def mesa(m):
    # Two tables of sandstone that the wind hasn't cleared away yet.
    p = m.root
    luck = Random(31)

    def butte(x, y, r, high, long, turn, seed):
        seg = 16
        # A skirt of fallen stones, then a cliff in bands.
        profile = [(1.55, -0.02, "sand"), (1.22, 0.13, "sandstone"), (1.02, 0.27, "sandstone"), (1.05, 0.44, "sand"), (0.97, 0.5, "sandstone"), (0.99, 0.72, "sand"), (0.92, 0.77, "sandstone"), (0.95, 0.98, "sandstone"), (0.86, 1.0, "sandstone")]
        points = []
        for i, (far, z, _) in enumerate(profile):
            for k in range(seg):
                a = math.tau * k / seg
                rough = 1 + 0.42 * noise.noise(Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, seed))) + 0.12 * math.cos(5 * a + seed) + 0.06 * noise.noise(Vector((math.cos(a) * 4, math.sin(a) * 4, seed + i)))
                points.append(Vector((math.cos(a) * r * far * rough * long, math.sin(a) * r * far * rough, high * z + (0.012 * noise.noise(Vector((k * 0.9, i, seed))) if i else 0))))
        base = placed((x, y, 0), (0, 0, turn))
        faces, mats = [tuple(reversed(range(seg)))], ["sand"]
        for i in range(len(profile) - 1):
            for k in range(seg):
                a, b, c, d = i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k
                faces += [(a, b, c), (a, c, d)]
                mats += [profile[i][2]] * 2
        rim = (len(profile) - 1) * seg
        points.append(Vector((0, 0, high * 1.01)))
        faces += [(rim + k, rim + (k + 1) % seg, len(points) - 1) for k in range(seg)]
        mats += ["sandstone"] * seg
        first = len(p.faces)
        p._solid([base @ q for q in points], faces, (0, 0, 0), (0, 0, 0), "sandstone", 0)
        crisp(p, first, luck, 0.85)
        for i, mat in enumerate(mats):
            p.mats[first + i] = mat
    butte(-0.04, 0.14, 0.18, 0.5, 1.0, 20, 3.1)
    butte(0.05, -0.25, 0.122, 0.33, 1.1, -30, 8.4)
    # A needle that used to be part of the big one.
    p.hull([(0.235 + x * w, -0.05 + y * w, z) for w, z in ((0.05, -0.02), (0.032, 0.12), (0.04, 0.17), (0.024, 0.23)) for x, y in ((1, 0.2), (0.1, 1), (-1, 0.3), (-0.3, -1))], mat="sandstone", bevel=0)
    for x, y, r in ((0.3, 0.18, 0.04), (0.29, -0.2, 0.034), (-0.12, -0.38, 0.034), (0.17, 0.4, 0.03), (-0.31, 0.0, 0.04)):
        boulder(p, (x, y, 0.004), (r, r * 0.85, r * 0.75), luck, "sandstone", 8, 0)


# ---- What people built ----

@model("prop_map_town")
def town(m):
    # The city, or the parts of it that are still standing up.
    p = m.root
    luck = Random(41)

    step = 0.066

    def tower(x, y, wide, deep, high, turn, mat, how, tilt=(0, 0), bite=0.0):
        """`how` is its windows: "bands" or "panes". `bite` is how much of its top is only partly there."""
        base = placed((x, y, 0), (tilt[0], tilt[1], turn))
        turned = base.to_3x3()
        w, d = deep / 2, wide / 2
        whole = round(high * (1 - bite) / step) * step + 0.025

        def windows(out, half, middle, across, low, top):
            # Those in one wall, between two heights.
            out = Vector(out)
            side = UP.cross(out)
            for i in range(200):
                z = 0.07 + i * step
                if z > top - 0.025:
                    break
                if z < low:
                    continue
                count = 1 if how == "bands" else max(1, round(across / 0.062))
                for k in range(count):
                    chance = luck.random()
                    if chance < (0.04 if how == "bands" else 0.1):
                        continue
                    lit = chance > 0.96 and out.x > 0 and how == "panes"
                    spot = out * (half + 0.004) + side * (middle + ((k + 0.5) / count - 0.5) * across * 0.92) + UP * z
                    pane(p, base @ spot, turned @ out, across * (0.86 if how == "bands" else 0.62 / count), 0.034, "glow_amber" if lit else "black" if how == "panes" else "glass_dark", turned @ UP)

        def put(q):
            q.box((deep, wide, whole + 0.04), (0, 0, whole / 2 - 0.02), mat=mat, bevel=0)
            if not bite:
                q.box((deep + 0.012, wide + 0.012, 0.016), (0, 0, whole), mat=mat, bevel=0)
                q.box((deep * 0.45, wide * 0.4, 0.05), (-w * 0.25, d * 0.2, whole + 0.03), mat="stone", bevel=0)
                return
            # Up here each quarter of it stopped somewhere else. One of them is only floors and posts.
            left = [0.0, luck.uniform(0.3, 0.45), luck.uniform(0.6, 0.75), 1.0]
            spots = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
            luck.shuffle(spots)
            for (sx, sy), share in zip(spots, left):
                up = high * bite * share
                if up < 0.03:
                    q.box((deep * 0.42, wide * 0.42, 0.006), (sx * w / 2, sy * d / 2, whole), mat="rock_dark", bevel=0)
                elif share < 0.5:
                    for i in range(max(1, round(up / step))):
                        z = whole + (i + 1) * step
                        q.box((w * 1.0, d * 1.0, 0.011), (sx * w * 0.5, sy * d * 0.5, z), mat=mat, bevel=0)
                        for a, b in ((0.93, 0.93), (0.1, 0.93), (0.93, 0.1)):
                            q.box((0.011, 0.011, step), (sx * w * a, sy * d * b, z - step / 2), mat="rock_dark", bevel=0)
                else:
                    drop = [up * luck.uniform(0.72, 1.0) for _ in range(4)]
                    q.hull([(sx * w * a, sy * d * b, z) for (a, b), t in zip(((0, 0), (1, 0), (1, 1), (0, 1)), drop) for z in (whole - 0.02, whole + t)], mat=mat, bevel=0)
        p._placed(put, base)
        for out, across, half in (((1, 0, 0), wide, w), ((-1, 0, 0), wide, w), ((0, 1, 0), deep, d), ((0, -1, 0), deep, d)):
            windows(out, half, 0, across, 0, whole)
    tower(-0.08, 0.02, 0.23, 0.2, 0.9, 6, "stone", "panes", bite=0.3)
    tower(-0.2, 0.33, 0.19, 0.18, 0.7, -8, "rock_dark", "bands", bite=0.3)
    tower(-0.16, -0.3, 0.21, 0.18, 0.72, 4, "works_grey", "bands")
    tower(0.18, -0.16, 0.18, 0.17, 0.52, 14, "stone", "panes", bite=0.4)
    tower(0.2, 0.19, 0.2, 0.17, 0.55, -5, "works_grey", "bands", (-15, 0))
    tower(-0.42, -0.06, 0.2, 0.17, 0.62, 0, "rock", "bands", bite=0.3)
    tower(0.05, -0.53, 0.17, 0.17, 0.44, -12, "rock_dark", "bands", bite=0.4)
    tower(0.02, 0.55, 0.16, 0.18, 0.36, 10, "stone", "bands")
    tower(0.43, 0.02, 0.2, 0.15, 0.28, 3, "rock", "bands", bite=0.5)
    tower(-0.36, -0.44, 0.16, 0.16, 0.36, 20, "stone", "bands", bite=0.4)
    tower(0.4, -0.36, 0.16, 0.14, 0.24, -18, "works_grey", "bands", bite=0.5)
    tower(0.38, 0.4, 0.15, 0.14, 0.26, 24, "rock_dark", "bands", bite=0.5)
    # What used to be the rest of it.
    for i in range(17):
        a, far = math.tau * (i + luck.random() * 0.7) / 17, luck.uniform(0.44, 0.62)
        r = luck.uniform(0.035, 0.07)
        boulder(p, (math.cos(a) * far, math.sin(a) * far, 0.0), (r * 1.2, r, r * 0.8), luck, luck.choice(("rock", "stone", "rock_dark")), 9, 0)


@model("prop_map_works")
def works(m):
    # The factory. It has been on the night shift since the war.
    p = m.root
    p.hull([(x, y, z) for x, y in ((0.52, -0.7), (0.56, 0.5), (0.42, 0.74), (-0.5, 0.72), (-0.54, -0.6), (-0.4, -0.74)) for z in (-0.03, 0.014)], mat="char", bevel=0)

    def shed(x, y, deep, wide, high, teeth, tall, mat="coal"):
        # A long hall with a roof like a saw, all its windows lit.
        step = wide / teeth
        line = [(-wide / 2, 0), (wide / 2, 0), (wide / 2, high)]
        for i in range(teeth):
            a = wide / 2 - i * step
            line += [(a - step * 0.12, high + tall), (a - step, high)] if i < teeth - 1 else [(a - step * 0.12, high + tall), (-wide / 2, high)]
        p.slab(line, deep, (x, y, 0), plane="yz", mat=mat, bevel=0)
        for i in range(teeth):
            a = y + wide / 2 - i * step
            # The slope of each tooth is glass, and the front of each has a tall window.
            mid, across = Vector((x, a - step * 0.56, high + tall * 0.5)), Vector((0, step * 0.88, tall))
            out = Vector((1, 0, 0)).cross(across).normalized()
            for k in (-1, 1):
                pane(p, mid + out * 0.005 + Vector((k * deep * 0.235, 0, 0)), out, step * 0.62, deep * 0.4, "glow_orange", Vector((1, 0, 0)))
            for f in (-1, 1):
                pane(p, (x + f * (deep / 2 + 0.004), a - step * 0.5, high * 0.56), (f, 0, 0), step * 0.52, high * 0.46, "glow_orange" if (i + f) % 4 else "glass_dark")
                p.box((0.02, step * 0.1, high), (x + f * deep / 2, a, high / 2), mat="black", bevel=0)
    shed(0.27, -0.28, 0.42, 0.78, 0.2, 5, 0.12)
    shed(0.2, 0.42, 0.36, 0.48, 0.27, 3, 0.13, "black")
    # The furnace house, with a door that's too hot to shut.
    p.box((0.4, 0.44, 0.52), (-0.2, 0.02, 0.24), mat="char", bevel=0.012)
    p.box((0.3, 0.34, 0.09), (-0.2, 0.02, 0.54), mat="coal", bevel=0.01, taper=(0.75, 0.75))
    for y in (-0.12, 0.02, 0.16):
        for f in (-1, 1):
            pane(p, (-0.2 + f * 0.204, y, 0.41), (f, 0, 0), 0.075, 0.12, "glow_orange")
    for s in (-1, 1):
        for x in (-0.3, -0.2, -0.1):
            pane(p, (x, 0.02 + s * 0.224, 0.41), (0, s, 0), 0.05, 0.12, "glow_orange")
    pane(p, (-0.404, 0.02, 0.13), (-1, 0, 0), 0.2, 0.2, "glow_lava")
    p.box((0.32, 0.3, 0.3), (-0.26, -0.44, 0.13), mat="coal", bevel=0.01)
    for f in (-1, 1):
        for y in (-0.52, -0.44, -0.36):
            pane(p, (-0.26 + f * 0.164, y, 0.2), (f, 0, 0), 0.045, 0.09, "glow_orange" if y != -0.44 else "glass_dark")
    # Four chimneys, each with a red lamp for the sake of the birds.
    for x, y, r, high in ((-0.33, 0.33, 0.056, 1.0), (-0.12, 0.33, 0.05, 0.86), (-0.38, -0.2, 0.054, 0.94), (-0.2, -0.58, 0.05, 0.78)):
        p.lathe([(0, 0), (r * 1.5, 0), (r * 1.4, 0.1), (r * 1.08, 0.13), (r * 0.8, high - 0.06), (r * 1.02, high - 0.05), (r * 1.02, high), (r * 0.72, high), (r * 0.72, high - 0.03), (0, high - 0.03)], (x, y, 0), mat="black", seg=12)
        p.lathe([(r * 0.97, 0), (r * 1.0, 0), (r * 0.965, 0.05), (r * 0.93, 0.05)], (x, y, high * 0.6), mat="works_red", seg=12)
        p.cyl(r * 0.7, 0.006, (x, y, high - 0.024), mat="glow_orange", seg=10, bevel=0)
        for f in (-1, 1):
            bead(p, 0.019, (x + f * r * 0.95, y, high - 0.075), "glow_red", seg=6, rows=4)
    # Pipes, a tank and the chute the coal goes up.
    p.pipe([(-0.2, 0.24, 0.32), (-0.2, 0.32, 0.34), (-0.12, 0.44, 0.34), (0.05, 0.5, 0.32)], 0.024, "works_grey", 6, 2)
    p.pipe([(0.02, -0.1, 0.36), (0.08, -0.12, 0.42), (0.14, -0.16, 0.4), (0.17, -0.17, 0.27)], 0.026, "works_grey", 6, 2)
    p.cyl(0.095, 0.22, (-0.36, 0.57, 0.1), mat="works_grey", seg=14, bevel=0.008)
    p.dome(0.095, (-0.36, 0.57, 0.21), mat="works_red", squash=(1, 1, 0.45), seg=14)
    p.beam((0.1, -0.67, 0.03), (-0.2, -0.47, 0.36), (0.07, 0.05), "works_red", 0.004)
    p.rod((-0.02, -0.59, 0.0), (-0.02, -0.59, 0.15), 0.013, "iron", seg=5)
    first = len(p.faces)
    boulder(p, (0.2, -0.7, 0.0), (0.12, 0.085, 0.085), Random(3), "coal", 12, 0)
    boulder(p, (0.36, -0.71, 0.0), (0.08, 0.06, 0.05), Random(4), "coal", 10, 0)


@model("prop_map_pylon")
def pylon(m):
    # It still hums, though nobody has paid the bill.
    p = m.root

    def half(z):
        return 0.1 - 0.076 * min(z / 0.42, 1) - 0.01 * max(z - 0.42, 0) / 0.25
    levels = [-0.02, 0.14, 0.28, 0.39, 0.48, 0.57, 0.65]
    corners = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    for i, (low, high) in enumerate(zip(levels, levels[1:])):
        a, b = half(max(low, 0)), half(high)
        for x, y in corners:
            p.beam((x * a, y * a, low), (x * b, y * b, high), (0.015, 0.015), "iron", 0)
        for k in range(4):
            (x0, y0), (x1, y1) = corners[k], corners[(k + 1) % 4]
            if i < 4:
                p.beam((x0 * a, y0 * a, low), (x1 * b, y1 * b, high), (0.0085, 0.0085), "rust", 0)
                p.beam((x1 * a, y1 * a, low), (x0 * b, y0 * b, high), (0.0085, 0.0085), "rust", 0)
            p.beam((x0 * b, y0 * b, high), (x1 * b, y1 * b, high), (0.009, 0.009), "iron", 0)
    p.hull([(x * 0.018, y * 0.018, 0.64) for x, y in corners] + [(0, 0, 0.7)], mat="iron", bevel=0)
    for z, far in ((0.42, 0.17), (0.54, 0.2)):
        w = half(z)
        for s in (-1, 1):
            for x in (-1, 1):
                p.beam((x * w, s * w * 0.8, z), (0, s * far, z + 0.012), (0.011, 0.011), "iron", 0)
                p.beam((x * w, s * w * 0.8, z + 0.055), (0, s * far, z + 0.012), (0.01, 0.01), "iron", 0)
            p.beam((0, s * far * 0.55, z + 0.005), (0, s * far * 0.55, z + 0.034), (0.008, 0.008), "rust", 0)
            p.cyl(0.014, 0.05, (0, s * far * 0.98, z - 0.018), mat="teal", r2=0.01, seg=6, bevel=0)
    for x, y in corners:
        p.box((0.045, 0.045, 0.03), (x * 0.1, y * 0.1, 0.006), mat="concrete", bevel=0, taper=(0.75, 0.75))
    bead(p, 0.012, (0, 0, 0.7), "glow_red", seg=6, rows=4)


# ---- What people left ----

@model("prop_map_wreck")
def wreck(m):
    # A coaster that came in too close to look at the beach.
    p = m.root
    luck = Random(61)
    # Along Y, with her deck turned to whoever is looking.
    base = placed((-0.02, 0, 0.075), (0, 0, 90)) @ placed((0, 0, 0), (52, 0, 0)) @ placed((0, 0, 0), (0, 4, 0))
    stations = [(-0.4, 0.06, 0.02), (-0.36, 0.092, 0.008), (-0.2, 0.108, 0.0), (0.0, 0.11, 0.0), (0.18, 0.104, 0.004), (0.3, 0.07, 0.02), (0.41, 0.006, 0.045)]

    def hull(q):
        points, faces, mats = [], [], []
        for x, b, z in stations:
            keel = -0.135 + (0.06 if x < -0.38 else 0.0) + (0.02 if x > 0.35 else 0)
            back = 0.035 if x > 0.35 else 0.0
            points += [(x, b, z), (x, b * 0.97, z - 0.055), (x - back * 0.6, b * 0.82, -0.1), (x - back, b * 0.3, keel), (x - back, -b * 0.3, keel), (x - back * 0.6, -b * 0.82, -0.1), (x, -b * 0.97, z - 0.055), (x, -b, z)]
        n = len(stations)
        for i in range(n - 1):
            for k in range(8):
                faces.append((i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k))
                mats.append("wood_dark" if k == 7 else "rust" if k in (0, 6) else "rust_dark")
        faces += [tuple(range(8)), tuple(range(n * 8 - 8, n * 8))]
        first = len(q.faces)
        _closed(q, points, faces, "rust")
        for i, mat in enumerate(mats + ["rust", "rust"]):
            q.mats[first + i] = mat
        crisp(q, first, luck, 0.6)
        for s in (-1, 1):      # The rail round the deck.
            for (x0, b0, z0), (x1, b1, z1) in zip(stations, stations[1:]):
                q.beam((x0, s * b0 * 0.985, z0 + 0.006), (x1, s * b1 * 0.985, z1 + 0.006), (0.012, 0.03), "rust", 0)
        # The bridge aft, a funnel, two holds and a mast that didn't take it well.
        q.box((0.13, 0.15, 0.075), (-0.26, 0, 0.035), mat="cream", bevel=0.005)
        q.box((0.085, 0.13, 0.055), (-0.25, 0, 0.098), mat="cream", bevel=0.005)
        q.box((0.1, 0.15, 0.01), (-0.25, 0, 0.128), mat="rust", bevel=0)
        for y in (-0.045, 0, 0.045):
            pane(q, (-0.206, y, 0.1), (1, 0, 0), 0.032, 0.026, "black")
        for s in (-1, 1):
            pane(q, (-0.25, s * 0.0665, 0.1), (0, s, 0), 0.05, 0.026, "black")
            for x in (-0.3, -0.265, -0.23):
                pane(q, (x, s * 0.0765, 0.04), (0, s, 0), 0.018, 0.02, "black")
        q.cyl(0.032, 0.12, (-0.335, 0, 0.09), (0, -8, 0), mat="works_red", seg=10, bevel=0)
        q.cyl(0.034, 0.03, (-0.34, 0, 0.13), (0, -8, 0), mat="black", seg=10, bevel=0)
        for x, mat in ((-0.08, "black"), (0.09, "rust_dark")):
            q.box((0.12, 0.12, 0.022), (x, 0, 0.012), mat="rust", bevel=0.003)
            q.box((0.1, 0.1, 0.024), (x, 0, 0.014), mat=mat, bevel=0)
        q.box((0.05, 0.06, 0.03), (0.005, 0, 0.018), mat="cream", bevel=0)
        q.rod((0.005, 0, 0.0), (0.02, 0.01, 0.2), 0.011, "driftwood", seg=6)
        q.rod((0.02, 0.01, 0.2), (0.11, 0.05, 0.14), 0.009, "driftwood", seg=5)
        q.rod((0.006, 0, 0.05), (0.1, -0.02, 0.1), 0.008, "driftwood", seg=5)
        # Her screw, and a hole to see her ribs through.
        q.rod((-0.38, 0, -0.09), (-0.425, 0, -0.092), 0.01, "iron", seg=6)
        for a in (0, 90, 180, 270):
            w = math.radians(a + 20)
            q.box((0.008, 0.045, 0.024), (-0.42, math.cos(w) * 0.026, -0.092 + math.sin(w) * 0.026), (a + 20, 25, 0), mat="brass", bevel=0)
        q.slab([(-0.07, -0.0), (0.0, 0.03), (0.07, 0.015), (0.085, -0.025), (0.02, -0.04), (-0.05, -0.035)], 0.012, (0.02, 0, -0.1345), plane="xy", mat="black", bevel=0)
        for x in (-0.02, 0.025, 0.07):
            q.box((0.01, 0.075, 0.01), (x, -0.003, -0.139), mat="rust", bevel=0)
    p._placed(hull, base)
    # Sand that has come up round her.
    for x, y, r, wide, high in ((0.05, 0.04, 0.17, 2.0, 0.2), (0.05, -0.27, 0.13, 1.4, 0.24), (-0.1, -0.05, 0.15, 2.2, 0.3), (0.0, 0.36, 0.09, 1.2, 0.4)):
        p.dome(r, (x, y, -0.014), mat="sand", squash=(0.95, wide, high), seg=14)
    p.box((0.05, 0.035, 0.03), (0.2, 0.1, 0.01), (10, 12, 30), mat="wood", bevel=0.003)
    p.box((0.045, 0.04, 0.035), (0.17, -0.12, 0.012), (-8, 6, -20), mat="wood_dark", bevel=0.003)


@model("prop_map_tank")
def tank(m):
    # It stopped here in the war, and the moss hasn't.
    p = m.root
    luck = Random(71)

    def hull(q):
        q.hull([(x, y, z) for y in (-0.07, 0.07) for x, z in ((-0.185, 0.045), (-0.19, 0.095), (0.12, 0.1), (0.19, 0.068), (0.155, 0.025), (-0.165, 0.025))], mat="rust_dark", bevel=0.004)
        for s in (-1, 1):
            line = [(-0.195, 0.055), (-0.165, 0.012), (0.14, 0.012), (0.2, 0.055), (0.175, 0.085), (-0.175, 0.085)]
            q.slab(line, 0.055, (0, s * 0.095, 0), plane="xz", mat="iron", bevel=0.004)
            for x in (-0.13, -0.065, 0.0, 0.065, 0.13):
                q.cyl(0.027, 0.012, (x, s * 0.124, 0.042), axis="y", mat="rust_dark", seg=8, bevel=0)
            q.box((0.36, 0.062, 0.01), (-0.01, s * 0.095, 0.094), mat="rust_dark", bevel=0)
        for i in range(3):
            q.box((0.012, 0.09, 0.008), (-0.16 + i * 0.024, 0, 0.1), mat="black", bevel=0)
    p._placed(hull, placed((0, 0, -0.012), (3, 4, 0)))

    def turret(q):
        q.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.1, 0.045, 0), (-0.085, 0.035, 0.055), (0.03, 0.04, 0.06), (0.075, 0.03, 0.035), (0.075, 0.04, 0.0), (0.0, 0.075, 0.0), (-0.01, 0.06, 0.048))], mat="rust", bevel=0.005)
        q.rod((0.06, 0, 0.028), (0.24, 0, 0.018), 0.0125, "rust", seg=8)
        q.cyl(0.019, 0.034, (0.246, 0, 0.0176), axis=(1, 0, -0.055), mat="rust_dark", seg=8, bevel=0)
        q.cyl(0.026, 0.014, (-0.035, 0.022, 0.06), mat="rust_dark", seg=10, bevel=0)
        q.cyl(0.02, 0.004, (-0.035, 0.022, 0.068), mat="black", seg=10, bevel=0)
        q.cyl(0.024, 0.007, (-0.066, 0.022, 0.083), (0, -65, 0), mat="rust", seg=10, bevel=0)
    p._placed(turret, placed((-0.005, 0, 0.09), (4, 5, -15)))
    overgrow(p, 0, 1900, luck, (0.022, 0.036), 0.55, ("moss", "moss", "leaf"), 0.9, 11)
    spots = [(-0.13, 0.055, 0.098, 0.062, 0.055, 0.024), (-0.06, -0.012, 0.142, 0.055, 0.046, 0.02), (-0.15, -0.085, 0.09, 0.05, 0.045, 0.02), (0.08, 0.1, 0.092, 0.055, 0.035, 0.016), (0.2, 0.1, 0.0, 0.055, 0.055, 0.04), (-0.19, -0.13, 0.0, 0.075, 0.06, 0.05), (-0.03, 0.14, 0.0, 0.09, 0.04, 0.035), (0.09, -0.14, 0.0, 0.08, 0.035, 0.03)]
    leaves(p, spots, 330, long=(0.018, 0.03), wide=0.95, seed=72, light=0.05, mats=("moss", "leaf"), core=0.97, hang=0.7, lift=0.2, below=0.0)


# ---- Signs of the player ----

def small_wheel(m, name, at, r, wide, out):
    """A wheel for something this small. `out` is the side its hub is on."""
    w = m.part(name, at)
    w.rolls(r)
    w.lathe([(r * 0.55, -wide / 2), (r, -wide * 0.42), (r, wide * 0.42), (r * 0.55, wide / 2)], axis="y", mat="rubber", seg=14)
    w.cyl(r * 0.6, wide * 0.8, axis="y", mat="paint_dark", seg=10, bevel=0)
    w.cyl(r * 0.24, wide * 0.94, axis="y", mat="steel", seg=6, bevel=0)
    for a in (0, 180):      # Something to see it turn by.
        w.box((r * 0.3, wide * 0.86, r * 0.16), (math.cos(math.radians(a)) * r * 0.42, 0, 0), mat="steel", bevel=0)


@model("prop_map_lorry")
def lorry(m):
    # Everything you own, with one leg out of the roof.
    for x in (0.128, -0.075, -0.15):
        both(lambda s: small_wheel(m, "wheel_%d_%s" % (round(x * 1000), "l" if s > 0 else "r"), (x, s * 0.074, 0.036), 0.036, 0.028 if x > 0 else 0.034, s))
    m.box((0.4, 0.08, 0.022), (-0.005, 0, 0.046), mat="steel_dark", bevel=0)
    body = m.part("body", (0, 0, 0.05))
    body.sways("x", 0.9, 0.7)
    # The bonnet, the wings and the cab.
    body.hull([(x, s * y, z) for s in (-1, 1) for x, y, z in ((0.09, 0.058, 0.0), (0.09, 0.056, 0.066), (0.09, 0.04, 0.08), (0.2, 0.046, 0.0), (0.2, 0.044, 0.045), (0.19, 0.032, 0.062))], mat="paint", bevel=0.005)
    body.box((0.012, 0.066, 0.042), (0.2, 0, 0.024), mat="black", bevel=0)
    for i in range(5):
        body.box((0.014, 0.0055, 0.042), (0.203, -0.024 + i * 0.012, 0.024), mat="steel", bevel=0)
    body.box((0.018, 0.17, 0.018), (0.21, 0, -0.012), mat="steel", bevel=0)
    for s in (-1, 1):
        body.slab([(0.074, -0.012), (0.088, 0.018), (0.108, 0.032), (0.148, 0.032), (0.17, 0.018), (0.182, -0.012), (0.168, -0.012), (0.152, 0.012), (0.106, 0.012), (0.09, -0.012)], 0.038, (0, s * 0.07, 0), plane="xz", mat="paint_dark", bevel=0.003)
        body.cyl(0.0145, 0.02, (0.19, s * 0.062, 0.034), axis="x", mat="steel", seg=10, bevel=0)
        body.cyl(0.012, 0.006, (0.201, s * 0.062, 0.034), axis="x", mat="glow_white", seg=10, bevel=0)
    body.box((0.088, 0.146, 0.074), (0.05, 0, 0.032), mat="paint", bevel=0.006)
    body.box((0.078, 0.134, 0.05), (0.047, 0, 0.09), mat="glass_dark", bevel=0, taper=(0.86, 0.93))
    for s in (-1, 1):
        body.beam((0.086, s * 0.066, 0.066), (0.078, s * 0.062, 0.116), (0.012, 0.012), "paint", 0)
        body.beam((0.01, s * 0.066, 0.066), (0.012, s * 0.062, 0.116), (0.014, 0.018), "paint", 0)
        body.box((0.02, 0.003, 0.006), (0.036, s * 0.075, 0.05), mat="steel", bevel=0)
        body.box((0.006, 0.02, 0.026), (0.092, s * 0.09, 0.082), mat="dark", bevel=0)
    body.box((0.094, 0.142, 0.014), (0.043, 0, 0.12), mat="paint", bevel=0.005)
    # The bed, and a canvas back with hoops in it.
    body.box((0.21, 0.156, 0.03), (-0.1, 0, 0.018), mat="paint_dark", bevel=0.004)
    both(lambda s: body.box((0.2, 0.006, 0.01), (-0.1, s * 0.079, 0.02), mat="steel_dark", bevel=0))

    def arch(grow, sag=0.0):
        return [(math.copysign(min(abs(math.cos(a)) * 1.25, 1), math.cos(a)) * (0.075 + grow), 0.03 + (math.sin(a) ** 0.7) * (0.118 + grow - sag)) for a in (math.radians(d) for d in range(0, 181, 20))]
    for i in range(3):
        body.slab(arch(0.0, 0.004 * (i % 2)), 0.066, (-0.035 - i * 0.066, 0, 0), plane="yz", mat="canvas", bevel=0)
    for x in (-0.004, -0.068, -0.134, -0.2):
        body.slab(arch(0.0035), 0.01, (x, 0, 0), plane="yz", mat="canvas", bevel=0)
    body.slab([(y * 0.78, 0.034 + (z - 0.03) * 0.8) for y, z in arch(0)], 0.006, (-0.205, 0, 0), plane="yz", mat="black", bevel=0)
    body.box((0.008, 0.14, 0.03), (-0.206, 0, 0.034), mat="paint_dark", bevel=0)
    both(lambda s: body.cyl(0.008, 0.006, (-0.209, s * 0.062, 0.018), axis="x", mat="glow_red", seg=6, bevel=0))
    # The leg.
    leg = body.part("leg", (-0.115, 0.012, 0.125), (0, -20, 0))
    leg.sways("y", 4, 0.9)
    leg.cyl(0.03, 0.012, (0, 0, 0.022), mat="leather", seg=10, bevel=0)
    leg.beam((0, 0, 0), (0, 0, 0.082), (0.03, 0.034), "steel", 0.004)
    leg.hull([(x, y, z) for x, y, z in ((0.012, -0.02, 0.03), (0.012, 0.02, 0.03), (0.032, -0.015, 0.042), (0.032, 0.015, 0.042), (0.012, -0.018, 0.082), (0.012, 0.018, 0.082), (0.026, -0.012, 0.076), (0.026, 0.012, 0.076))], mat="paint", bevel=0.003)
    leg.cyl(0.018, 0.042, (0, 0, 0.09), axis="y", mat="steel_dark", seg=10, bevel=0)
    leg.box((0.05, 0.044, 0.018), (0.01, 0, 0.112), (0, 6, 0), mat="steel", bevel=0.003)
    for y, turn in ((0.017, 16), (0, 0), (-0.017, -16)):
        leg.box((0.05, 0.0135, 0.016), (0.052, y * 1.35, 0.107), (0, 8, turn), mat="steel", bevel=0.003)
    leg.box((0.026, 0.018, 0.014), (-0.026, 0, 0.114), mat="steel_dark", bevel=0)


def banner(m, high, line, wide, mat, seconds=1.3):
    """A flag in two halves, the second swinging further than the first. `line` gives its bottom and its top at 0, 0.5
    and 1 along it. It flies to +Y. Gives back both halves."""
    halves = []
    parent, begin = m, Vector((0, 0, high))
    for i in range(2):
        half = parent.part("flag_%d" % i, begin)
        half.sways("z", 9 if i == 0 else 15, seconds, 0.0 if i == 0 else -0.18)
        (low0, top0), (low1, top1) = line[i], line[i + 1]
        points = []
        for t in (0, 0.5, 1):
            for z in (0, 1):
                for d in (-0.0035, 0.0035):
                    x = math.sin((t + i) * math.pi) * 0.014
                    a, b = low0 + (low1 - low0) * t, top0 + (top1 - top0) * t
                    points.append((x + d, t * wide / 2, a + (b - a) * z))
        faces = [(k * 4 + q, k * 4 + r, k * 4 + 4 + r, k * 4 + 4 + q) for k in range(2) for q, r in ((0, 1), (1, 3), (3, 2), (2, 0))] + [(0, 1, 3, 2), (8, 9, 11, 10)]
        _closed(half, points, faces, mat)
        halves.append(half)
        parent, begin = half, Vector((0, wide / 2, 0))
    return halves


@model("prop_map_flag")
def flag(m):
    # Yours, in what's left of theirs.
    p = m.root
    luck = Random(81)
    first = len(p.faces)
    boulder(p, (0, 0, -0.01), (0.13, 0.15, 0.06), luck, "earth", 14, 0)
    crisp(p, first, luck, 0.6)
    p.hull([(x, y, z) for x, y, z in ((-0.06, -0.05, 0), (0.05, -0.06, 0), (0.06, 0.04, 0), (-0.05, 0.05, 0), (-0.04, -0.035, 0.07), (0.03, -0.04, 0.075), (0.035, 0.025, 0.07), (-0.035, 0.03, 0.06))], (-0.015, 0.03, 0.03), (12, -14, 25), "rust", 0.006)
    p.slab(cog_line(0.052, 8, 0.013), 0.018, (0.07, -0.055, 0.055), (0, 0, 10), plane="yz", mat="steel", bevel=0)
    p.cyl(0.02, 0.024, (0.072, -0.055, 0.055), (0, 0, 10), axis="x", mat="black", seg=8, bevel=0)
    p.lathe([(0.02, -0.014), (0.042, -0.014), (0.046, 0), (0.042, 0.014), (0.02, 0.014)], (0.075, 0.075, 0.04), axis=(0.8, 0.25, 0.55), mat="rubber", seg=12)
    p.cyl(0.022, 0.024, (0.075, 0.075, 0.04), axis=(0.8, 0.25, 0.55), mat="rust_dark", seg=8, bevel=0)
    p.rod((-0.04, -0.08, 0.03), (0.0, -0.15, 0.11), 0.014, "gunmetal", seg=8)
    p.cyl(0.019, 0.024, (0.003, -0.155, 0.116), axis=(0.04, -0.07, 0.08), mat="steel_dark", seg=8, bevel=0)
    p.pipe([(-0.02, 0.1, 0.03), (-0.03, 0.14, 0.1), (0.0, 0.17, 0.09), (0.01, 0.17, 0.05)], 0.0085, "iron", 5, 2)
    p.box((0.075, 0.05, 0.01), (-0.09, -0.02, 0.05), (18, -35, 10), mat="rust_dark", bevel=0.002)
    # One eye, not looking at anything any more.
    p.cyl(0.018, 0.016, (0.042, 0.012, 0.09), axis=(0.8, -0.1, 0.5), mat="iron", seg=10, bevel=0)
    p.cyl(0.012, 0.004, (0.05, 0.011, 0.0955), axis=(0.8, -0.1, 0.5), mat="glass_dark", seg=8, bevel=0)
    p.rod((0, 0, 0.03), (0, 0, 0.44), 0.009, "steel", seg=8)
    bead(p, 0.0155, (0, 0, 0.443), "gold", seg=8, rows=5)
    banner(m, 0.0, ((0.285, 0.425), (0.29, 0.425), (0.28, 0.415)), 0.23, "yellow")


@model("prop_map_skull")
def skull(m):
    # What lives here put this up itself.
    p = m.root
    luck = Random(83)
    for x, y, r in ((0.0, 0.0, 0.06), (0.05, 0.04, 0.034), (0.03, -0.055, 0.038), (-0.055, 0.02, 0.036)):
        boulder(p, (x, y, 0.0), (r, r, r * 0.8), luck, "rock_dark", 9, 0)
    p.rod((0, 0, 0.0), (0, 0, 0.43), 0.0105, "iron", seg=8)
    p.cyl(0.024, 0.008, (0, 0, 0.43), mat="iron", seg=8, bevel=0)
    p.cyl(0.018, 0.05, (0, 0, 0.455), mat="iron", r2=0.001, seg=6, bevel=0)
    halves = banner(m, 0.0, ((0.215, 0.42), (0.245, 0.405), (0.31, 0.345)), 0.33, "red", 1.6)
    for z in (0.24, 0.4):
        p.cyl(0.016, 0.016, (0, 0, z), mat="steel_dark", seg=8, bevel=0)
    # A skull that comes through on both sides, on two crossed spanners.
    at = Vector((0.013, 0.088, 0.335))
    q = halves[0]
    half = [(0.0075, 0.0), (0.0075, 0.056), (0.0185, 0.068), (0.019, 0.086), (0.008, 0.09), (0.0065, 0.074), (-0.0065, 0.074), (-0.008, 0.09), (-0.019, 0.086), (-0.0185, 0.068), (-0.0075, 0.056)]
    for t in (-1, 1):
        q.slab([(y, z) for y, z in half] + [(-y, -z) for y, z in half], 0.026 + 0.002 * t, at + Vector((-0.002, 0, -0.012)), (40 * t, 0, 0), plane="yz", mat="steel", bevel=0)
    q.ball(0.046, at + Vector((0, 0, 0.008)), mat="bone", squash=(0.48, 1, 0.92), seg=14)
    q.box((0.036, 0.046, 0.034), at + Vector((0, 0, -0.036)), mat="bone", bevel=0.004)
    for f in (-1, 1):
        for s in (-1, 1):
            q.cyl(0.0135, 0.008, at + Vector((f * 0.02, s * 0.018, 0.0)), axis="x", mat="black", seg=8, bevel=0)
            q.box((0.004, 0.004, 0.018), at + Vector((f * 0.018, s * 0.008, -0.044)), mat="black", bevel=0)
        q.box((0.006, 0.009, 0.011), at + Vector((f * 0.0205, 0, -0.018)), mat="black", bevel=0)


@model("prop_map_barrier")
def barrier(m):
    # Shut. It doesn't say why.
    p = m.root
    for s in (-1, 1):
        for f in (-1, 1):
            p.beam((f * 0.055, s * 0.12, 0.0), (0.0, s * 0.12, 0.165), (0.016, 0.02), "wood", 0.002)
        p.beam((-0.04, s * 0.12, 0.045), (0.04, s * 0.12, 0.045), (0.012, 0.014), "wood_dark", 0)
    for z, x, count, way in ((0.142, 0.017, 6, 1), (0.078, 0.036, 6, -1)):
        lean = math.degrees(math.atan2(0.055, 0.165))

        def board(q):
            q.box((0.013, 0.35, 0.048), mat="white", bevel=0.002)
            for i in range(count):
                y = -0.175 + 0.35 * (i + 0.25) / count
                step, slant = 0.35 / count / 2, 0.03
                line = [(max(-0.174, min(0.174, y + a)), b) for a, b in ((0, -0.0235), (step, -0.0235), (step + slant, 0.0235), (slant, 0.0235))]
                q.slab(line, 0.018, plane="yz", mat="red", bevel=0)
        p._placed(board, placed((x + 0.004, 0, z), (0, -lean if way else 0, 0)))
    # The lamp, much brighter than it needs to be.
    p.box((0.03, 0.03, 0.02), (0, 0.12, 0.172), mat="steel_dark", bevel=0.003)
    p.cyl(0.026, 0.014, (0, 0.12, 0.187), mat="yellow", seg=12, bevel=0.002)
    p.lathe([(0, 0), (0.023, 0), (0.025, 0.02), (0.018, 0.038), (0, 0.045)], (0, 0.12, 0.193), mat="glow_red", seg=12)
    p.pipe([(0, 0.094, 0.186), (0, 0.09, 0.235), (0, 0.12, 0.252), (0, 0.15, 0.235), (0, 0.146, 0.186)], 0.0035, "steel_dark", 4, 2)
    for x, y in ((0.0, -0.12), (0.0, 0.12)):
        p.box((0.075, 0.035, 0.026), (x, y, 0.012), mat="canvas", bevel=0.008)
