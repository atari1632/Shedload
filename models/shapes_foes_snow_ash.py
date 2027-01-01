"""Enemies of Whiteout and Cinder Peak: machines that froze, and machines that didn't."""
import math
import random
from itertools import combinations

from kit import both, model, ring_of, stride
from mathutils import Matrix, Vector
from shapes_foes_a import _closed, bead, crawler, grille, row, studs, sweep
from shapes_foes_b import Spine, arc, scuttle, sheet
from shapes_props import facet


# ---- Helpers for these ----

def icicles(part, points, long=(0.05, 0.12), r=0.015, mat="ice", seed=1, way=(0, 0, -1), seg=5):
    """A fringe of icicles, one from each point. `way` is down, for a part that's tilted."""
    luck = random.Random(seed)
    way = Vector(way).normalized()
    for p in points:
        far = luck.uniform(*long)
        part.cyl(r * (0.65 + 0.5 * far / long[1]), far + 0.008, Vector(p) + way * (far / 2 - 0.004), axis=way, mat=mat, r2=0.001, seg=seg, bevel=0)


def lamp(part, at, r, axis="x", rim="steel_dark", glow="glow_red"):
    """An eye: a lamp in a rim."""
    part.lathe([(0, -r * 0.4), (r * 1.4, -r * 0.4), (r * 1.4, r * 0.3), (r * 1.2, r * 0.5), (r * 0.95, r * 0.5), (0, r * 0.35)], at, axis=axis, mat=rim, seg=12)
    way = Vector({"x": (1, 0, 0), "y": (0, 1, 0), "-y": (0, -1, 0)}[axis] if isinstance(axis, str) else axis).normalized()
    part._shaped([(r, 0), (r * 0.8, r * 0.36), (0, r * 0.6)], 12, Vector(at) + way * r * 0.3, (0, 0, 0), glow, (1, 1, 1), axis)


def flat(x0, x1, y0, y1, z):
    """A level place for `lying`."""
    return lambda u, v, up: Vector((x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z + up))


def round_x(x0, x1, r, a0, a1, z=0.0):
    """The top of a drum along X, for `lying`. 90 is straight up."""
    def spot(u, v, up):
        a = math.radians(a0 + (a1 - a0) * v)
        return Vector((x0 + (x1 - x0) * u, math.cos(a) * (r + up), z + math.sin(a) * (r + up)))
    return spot


def lying(part, place, high, seed=1, along=8, across=6, mat="snow", ragged=0.1):
    """Snow on top of something. `place(u, v, up)` is a point so far above it, and u and v run from 0 to 1."""
    luck = random.Random(seed)
    points = []
    n, w = along + 1, across + 1
    rim = [(i, 0) for i in range(along)] + [(along, j) for j in range(across)] + [(i, across) for i in range(along, 0, -1)] + [(0, j) for j in range(across, 0, -1)]
    spots = {}
    for i in range(n):
        for j in range(w):
            a, b = 2 * i / along - 1, 2 * j / across - 1
            edge = abs(a) == 1 or abs(b) == 1
            pull = 1 - (luck.uniform(0, ragged * 2) if edge else 0)
            a, b = a * math.sqrt(1 - b * b * 0.3) * pull, b * math.sqrt(1 - a * a * 0.3) * pull
            spots[i, j] = ((a + 1) / 2, (b + 1) / 2)
            points.append(place(*spots[i, j], high * (0.4 if edge else luck.uniform(0.75, 1.15)) + 0.006))
    points += [place(*spots[p], -0.005) for p in rim]
    faces = [(i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1) for i in range(along) for j in range(across)]
    count = len(rim)
    for k in range(count):
        (a, b), (c, d) = rim[k], rim[(k + 1) % count]
        faces.append((a * w + b, n * w + k, n * w + (k + 1) % count, c * w + d))
    out = place(0.5, 0.5, 1) - place(0.5, 0.5, 0)
    if (place(0.6, 0.5, 0) - place(0.4, 0.5, 0)).cross(place(0.5, 0.6, 0) - place(0.5, 0.4, 0)).dot(out) < 0:
        faces = [tuple(reversed(f)) for f in faces]
    part._solid(points, faces, (0, 0, 0), (0, 0, 0), mat, 0)


def flare(part, spine, t0, t1, a0, a1, mat, back=0.03, front=0.008, thick=0.016, steps=3, across=10, bevel=0.005):
    """An armour plate that lies on a `Spine`, and stands off it by `back` at t0 and by `front` at t1."""
    grid = []
    for i in range(steps + 1):
        f = i / steps
        grid.append([spine.spot(t0 + (t1 - t0) * f, a0 + (a1 - a0) * j / across, back + (front - back) * f) for j in range(across + 1)])
    return sheet(part, grid, thick, mat, bevel)


def leg_of(body, at, name, hip, knee, foot):
    """The three parts of a leg, from where its joints are in the whole machine, and the way down each bone. `at` is
    where the body is."""
    at, hip, knee, foot = Vector(at), Vector(hip), Vector(knee), Vector(foot)
    a = body.part("hip_" + name, hip - at)
    b = a.part("knee_" + name, knee - hip)
    return a, b, b.part("foot_" + name, foot - knee), knee - hip, foot - knee


def cog(part, r, h, teeth, at, axis, mat="brass"):
    """A gear with hardly any triangles in it."""
    line = []
    for i in range(teeth):
        for step, out in ((-0.3, 0.8), (-0.16, 1.0), (0.16, 1.0), (0.3, 0.8)):
            a = math.tau * (i + step) / teeth
            line.append((math.cos(a) * r * out, math.sin(a) * r * out))
    part.slab(line, h, at, plane={"x": "yz", "y": "xz", "z": "xy"}[axis], mat=mat, bevel=0)


def tongue(part, root, tip, r, mat="glow_orange", seg=7, wave=0.25):
    """A flame, fat near its root and thin at its tip."""
    root, tip = Vector(root), Vector(tip)
    way = tip - root
    side = way.cross(Vector((0, 1, 0)))
    side = side.normalized() if side.length > 1e-5 else Vector((1, 0, 0))
    line = [(*(root + way * f + side * r * wave * k), r * w) for f, k, w in ((0, 0, 0.55), (0.2, 0.6, 1.0), (0.5, 0.2, 0.74), (0.78, -0.7, 0.36), (1, 0.1, 0.03))]
    sweep(part, line, mat, seg=seg, smooth=2, ends=(0.5, 0.4))


def grown(part, by):
    """Makes a part so many times as big, with everything on it. Joints aren't moved."""
    for each in part.whole.parts:
        above = each
        while above and above is not part:
            above = above.parent
        if above:
            each.verts = [v * by for v in each.verts]
            if each is not part:
                each.local.translation = each.local.translation * by


def crust(part, seeds, place, gap, mats, luck, low=-0.02, high=0.03, peaks=None, limits=(), bevel=0.005, skip=()):
    """Broken plates of rock, with cracks between them `gap` wide on each side. `seeds` are the ways each plate looks, and
    `place(way, up)` is where that is, so far off the surface. `peaks` says how much some stick out, by their number, and
    the numbers in `skip` have come off."""
    seeds = [Vector(s).normalized() for s in seeds]
    for i, a in enumerate(seeds):
        if i in skip:
            continue
        planes = [((a - b).normalized(), gap) for j, b in enumerate(seeds) if j != i and a.dot(b) > -0.3] + [(Vector(n).normalized(), d) for n, d in limits]
        corners = []
        for (n1, g1), (n2, g2) in combinations(planes, 2):
            w = n1.cross(n2)
            if w.length_squared < 1e-6:
                continue
            c = (n2.cross(w) * g1 + w.cross(n1) * g2) / w.length_squared
            if c.length_squared >= 1:
                continue
            far = math.sqrt((1 - c.length_squared) / w.length_squared)
            for d in (c + w * far, c - w * far):
                if d.dot(a) > 0 and all(d.dot(n) >= g - 1e-6 for n, g in planes):
                    corners.append(d)
        if len(corners) < 3:
            continue
        middle = sum(corners, Vector()) / len(corners)
        up = high * luck.uniform(0.75, 1.3)
        points = [place(d, low) for d in corners] + [place(d.lerp(middle, 0.16).normalized(), up) for d in corners]
        points.append(place(middle.normalized(), up + (peaks or {}).get(i, high * luck.uniform(0.2, 0.7))))
        part.hull(points, mat=mats[i % len(mats)], bevel=bevel)


def spread(count, top, luck, wobble=0.12):
    """Ways spread evenly over the top of a ball, down to a height of `top`, and none of them quite in line."""
    out = []
    for i in range(count):
        z = 1 - (1 - top) * (i + 0.5) / count
        a = i * math.pi * (3 - math.sqrt(5))
        r = math.sqrt(max(0.0, 1 - z * z))
        out.append(Vector((math.cos(a) * r + luck.uniform(-wobble, wobble), math.sin(a) * r + luck.uniform(-wobble, wobble), z)))
    return out


def shingle(part, root, way, out, wide, long, thick, mat, bevel=0.0):
    """A pointed plate, for manes. It lies along `way` with its face to `out`."""
    root, way = Vector(root), Vector(way).normalized()
    side = way.cross(Vector(out)).normalized()
    up = side.cross(way).normalized()
    points = []
    for f, w, h in ((0, 0.42, 1), (0.45, 0.5, 1), (0.8, 0.24, 0.8), (1, 0.03, 0.4)):
        points += [root + way * long * f + side * wide * w * k - up * thick * j * h for k in (-1, 1) for j in (0, 1)]
    points += [root + way * long * f + up * thick * 0.8 for f in (0.05, 0.6)]
    part.hull(points, mat=mat, bevel=bevel)


def packed(part, at, r, luck, mat="snow", seg=14, rough=0.17, floor=None):
    """A lump of something that was rolled along the ground. `r` is its radius along x, y and z, and nothing of it goes
    below `floor`."""
    bumps = [(Vector((luck.uniform(-1, 1), luck.uniform(-1, 1), luck.uniform(-1, 1))).normalized(), luck.uniform(-rough, rough)) for _ in range(12)]
    rows = seg // 2 + 1

    def spot(way):
        far = 1 + sum(up * max(0.0, way.dot(b)) ** 6 for b, up in bumps) + luck.uniform(-rough, rough) * 0.16
        z = way.z * far * r[2]
        return (way.x * far * r[0], way.y * far * r[1], z if floor is None else max(z, floor - at[2]))
    points = [spot(Vector((0, 0, -1)))]
    for i in range(1, rows):
        a = math.pi * i / rows
        points += [spot(Vector((math.cos(math.tau * k / seg) * math.sin(a), math.sin(math.tau * k / seg) * math.sin(a), -math.cos(a)))) for k in range(seg)]
    points.append(spot(Vector((0, 0, 1))))
    top = 1 + (rows - 2) * seg
    faces = [(0, 1 + k, 1 + (k + 1) % seg) for k in range(seg)] + [(len(points) - 1, top + k, top + (k + 1) % seg) for k in range(seg)]
    for i in range(rows - 2):
        faces += [(1 + i * seg + k, 1 + i * seg + (k + 1) % seg, 1 + (i + 1) * seg + (k + 1) % seg, 1 + (i + 1) * seg + k) for k in range(seg)]
    first = len(part.faces)
    _closed(part, points, faces, mat, 0, at)
    facet(part, first, 0.4)


# ---- Whiteout ----

@model("foe_snowplough")
def snowplough(m):
    # A plough for the ski runs. It has met a snowman, and won.
    def side(s):
        crawler(m, s, 0.285, (-0.345, 0.09), (0.13, 0.09), 0.17, 3, 0.115, hub="frost_dark")
        m.box((0.62, 0.19, 0.026), (-0.13, s * 0.285, 0.284), mat="frost_dark")
        m.box((0.1, 0.19, 0.024), (0.212, s * 0.285, 0.258), (0, 34, 0), mat="frost_dark")
        # The arm that carries the blade, and the ram that lifts it.
        m.beam((-0.06, s * 0.393, 0.13), (0.37, s * 0.393, 0.11), (0.034, 0.055), mat="steel_dark")
        m.cyl(0.042, 0.05, (-0.06, s * 0.39, 0.13), axis="y", mat="steel", seg=12, bevel=0)
        m.rod((0.17, s * 0.12, 0.2), (0.27, s * 0.13, 0.225), 0.028, mat="dark", seg=10)
        m.rod((0.26, s * 0.13, 0.222), (0.375, s * 0.14, 0.25), 0.015, mat="chrome", seg=8)
        icicles(m, row((-0.4, s * 0.378, 0.274), (0.12, s * 0.378, 0.274), 9), (0.02, 0.07), 0.011, seed=5 + s, seg=4)
    both(side)
    m.box((0.66, 0.42, 0.18), (-0.12, 0, 0.21), mat="dark")
    # The engine behind, in a box with a round top.
    m.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.47, 0.33, 0.29), (-0.485, 0.33, 0.44), (-0.46, 0.27, 0.51), (-0.11, 0.33, 0.29), (-0.11, 0.33, 0.45), (-0.11, 0.27, 0.51))], mat="frost", bevel=0.014)
    m.box((0.4, 0.69, 0.03), (-0.29, 0, 0.305), mat="frost_dark", bevel=0.006)
    for x in (-0.42, -0.15):
        m.box((0.03, 0.685, 0.13), (x, 0, 0.375), mat="frost_dark", bevel=0.006)
    both(lambda s: grille(m, (0.2, 0.1), 4, (-0.285, s * 0.332, 0.378), (0, 0, 90 * s), frame="frost_dark", slat="steel_dark"))
    grille(m, (0.36, 0.12), 4, (-0.485, 0, 0.385), (0, 0, 180), frame="frost_dark", slat="steel_dark")
    both(lambda s: lamp(m, (-0.475, s * 0.265, 0.385), 0.024, (-1, 0, 0)))
    m.box((0.05, 0.12, 0.05), (-0.47, 0, 0.22), mat="steel_dark")
    m.ring(0.026, 0.009, (-0.488, 0, 0.21), mat="steel", seg=8, sides=4)
    lying(m, flat(-0.5, -0.1, -0.315, 0.315, 0.505), 0.055, 3, 8, 8)
    icicles(m, [(-0.478, y, 0.452) for y in (-0.29, -0.22, -0.16, -0.05, 0.08, 0.17, 0.27)] + [(x, s * 0.325, 0.45) for s in (-1, 1) for x in (-0.45, -0.38, -0.33, -0.24, -0.17)], (0.03, 0.085), 0.013, seed=2, seg=4)
    # The cab, across the whole of it.
    cab = m.part("cab", (0, 0, 0.29))
    cab.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.1, 0.315, 0), (-0.1, 0.315, 0.16), (0.2, 0.315, 0), (0.215, 0.3, 0.05), (0.2, 0.3, 0.16))], mat="frost", bevel=0.012)
    cab.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.085, 0.29, 0.14), (-0.085, 0.265, 0.35), (0.19, 0.28, 0.14), (0.135, 0.255, 0.35))], mat="glass_dark", bevel=0.004)
    for s in (-1, 1):
        for a, b in (((-0.088, 0.302, 0.14), (-0.088, 0.276, 0.36)), ((0.03, 0.302, 0.14), (0.02, 0.276, 0.36)), ((0.192, 0.284, 0.15), (0.137, 0.262, 0.36))):
            cab.beam((a[0], s * a[1], a[2]), (b[0], s * b[1], b[2]), (0.034, 0.034), mat="frost")
        cab.box((0.11, 0.012, 0.09), (0.11, s * 0.314, 0.08), mat="frost_dark", bevel=0.004)
        cab.box((0.035, 0.02, 0.012), (0.082, s * 0.323, 0.1), mat="dark", bevel=0)
        # A mirror on a stalk.
        cab.rod((0.17, s * 0.285, 0.3), (0.22, s * 0.36, 0.29), 0.007, mat="dark", seg=6)
        cab.box((0.014, 0.045, 0.075), (0.222, s * 0.372, 0.27), mat="steel_dark", bevel=0.004)
        # A wiper, and a lamp over it.
        cab.rod((0.2, s * 0.06, 0.155), (0.166, s * 0.16, 0.28), 0.006, mat="black", seg=5)
        lamp(cab, (0.168, s * 0.19, 0.385), 0.034)
    cab.beam((0.196, 0, 0.14), (0.14, 0, 0.36), (0.022, 0.022), mat="frost")
    cab.box((0.026, 0.58, 0.03), (0.2, 0, 0.155), mat="frost_dark")
    cab.box((0.3, 0.6, 0.045), (0.025, 0, 0.37), mat="frost", bevel=0.012)
    lying(cab, flat(-0.13, 0.14, -0.285, 0.285, 0.388), 0.05, 7, 6, 8)
    icicles(cab, [(0.178, y, 0.355) for y in (-0.265, -0.13, -0.08, 0.04, 0.09, 0.25)] + [(x, s * 0.297, 0.355) for s in (-1, 1) for x in (-0.09, -0.03, 0.06, 0.12)], (0.025, 0.065), 0.011, seed=8, seg=4)
    # The amber lamp, going round.
    cab.cyl(0.05, 0.07, (0.0, 0, 0.42), mat="steel_dark", seg=14)
    beacon = cab.part("beacon", (0.0, 0, 0.45))
    beacon.spins("z", 0.8)
    beacon.lathe([(0, 0), (0.042, 0), (0.04, 0.05), (0.024, 0.068), (0, 0.072)], mat="glow_amber", seg=14)
    arc(beacon, [(0.049, 0.0), (0.047, 0.06)], 110, 250, 0.006, mat="steel_dark", steps=5, bevel=0)
    # An exhaust, on the side that gets the wind.
    m.cyl(0.024, 0.2, (-0.14, -0.24, 0.6), mat="steel_dark", seg=10, bevel=0)
    m.tube(0.031, 0.09, 0.008, (-0.14, -0.24, 0.7), mat="dark", seg=9, bevel=0)

    # The blade, curled over at the top and forwards at its ends.
    def face(y, z):
        return 0.348 + 0.055 * ((z - 0.17) / 0.22) ** 2 + 0.032 * (y / 0.46) ** 4
    levels = [0.43 - 0.385 * i / 7 for i in range(8)]
    sheet(m, [[(face(y, z), y, z) for y in (-0.46 + 0.92 * j / 8 for j in range(9))] for z in levels], 0.03, "frost", 0.006)
    m.pipe([(face(y, 0.43) - 0.012, y, 0.434) for y in (-0.46, -0.3, -0.1, 0.1, 0.3, 0.46)], 0.021, mat="frost_dark", seg=7, smooth=2)
    for i in range(4):
        y = -0.345 + i * 0.23
        m.box((0.036, 0.222, 0.075), (face(y, 0.03) + 0.004, y, 0.042), (0, 8, 0), mat="steel_dark", bevel=0.005)
        studs(m, [(face(y, 0.03) + 0.024, y + d, 0.048) for d in (0.0,)], 0.015, "x", "steel")
    for y in (-0.33, -0.12, 0.12, 0.33):
        m.slab([(face(y, z) - 0.02, z) for z in (0.06, 0.17, 0.3, 0.41)] + [(0.35, 0.41), (0.305, 0.3), (0.3, 0.1)], 0.026, (0, y, 0), plane="xz", mat="frost_dark", bevel=0)
    for z in (0.13, 0.3):
        m.box((0.04, 0.84, 0.045), (0.308, 0, z), mat="steel_dark")
    # Sticks at its corners, so that the driver knew where it ended.
    for s in (-1, 1):
        pole = m.part("pole_" + ("left" if s > 0 else "right"), (0.425, s * 0.44, 0.42))
        pole.sways("y", 4, 0.7, 0.0 if s > 0 else 0.3)
        pole.rod((0, 0, -0.03), (0, 0, 0.19), 0.009, mat="orange", seg=6)
        bead(pole, 0.021, (0, 0, 0.2), "orange", seg=6)
    # What it's pushing: snow, with most of a snowman in it.
    for x, y, r, high in ((0.395, -0.31, 0.1, 0.8), (0.4, -0.17, 0.125, 0.95), (0.4, 0.0, 0.12, 1.15), (0.395, 0.15, 0.125, 0.9), (0.405, 0.29, 0.1, 0.75), (0.435, 0.08, 0.075, 0.7), (0.435, -0.24, 0.07, 0.6)):
        m.dome(r, (x, y, 0), mat="snow", squash=(0.75, 1.1, high), seg=8)
    head = Vector((0.415, 0.0, 0.185))
    bead(m, 0.082, head, "snow", (0.95, 1, 0.95), seg=12, rows=7)
    m.cyl(0.018, 0.08, head + Vector((0.085, -0.03, 0.0)), axis=(1, -0.45, 0.1), mat="orange", r2=0.003, seg=8, bevel=0)
    for y, z in ((-0.053, 0.032), (0.018, 0.038)):
        bead(m, 0.013, head + Vector((0.066, y, z)), "coal", seg=6, rows=4)
    for i in range(4):
        m.cyl(0.008, 0.012, head + Vector((0.07, -0.052 + i * 0.022, -0.036 + abs(i - 1.5) * -0.006)), axis="x", mat="coal", seg=5, bevel=0)
    m.lathe([(0, 0), (0.074, 0), (0.074, 0.011), (0.047, 0.013), (0.05, 0.075), (0, 0.075)], head + Vector((-0.016, 0.016, 0.062)), (-14, -14, 0), mat="black", seg=14)
    m.lathe([(0.0485, 0.0), (0.0535, 0.002), (0.0535, 0.018), (0.049, 0.02)], head + Vector((-0.02, 0.019, 0.074)), (-14, -14, 0), mat="red", seg=14)
    arm = [(0.405, 0.2, 0.09), (0.425, 0.25, 0.17), (0.43, 0.27, 0.245)]
    m.pipe(arm, 0.009, mat="wood_dark", seg=5, smooth=2, r2=0.006)
    for tip in ((0.435, 0.31, 0.275), (0.44, 0.262, 0.295), (0.435, 0.228, 0.27)):
        m.rod(arm[2], tip, 0.0055, mat="wood_dark", seg=5)
    m.joint("muzzle", (0.46, 0, 0.22))


@model("foe_snow_cannon")
def snow_cannon(m):
    # A fan in a drum, for making snow where there wasn't any. There's plenty now.
    def side(s):
        crawler(m, s, 0.305, (-0.3, 0.098), (0.26, 0.098), 0.17, 3, 0.12, hub="frost_dark")
        m.box((0.62, 0.19, 0.03), (-0.02, s * 0.305, 0.302), mat="frost", bevel=0.008)
        for x, turn in ((-0.365, -36), (0.325, 36)):
            m.box((0.1, 0.19, 0.028), (x, s * 0.305, 0.274), (0, turn, 0), mat="frost", bevel=0.006)
        lying(m, flat(-0.32, 0.27, s * 0.255, s * 0.395, 0.315), 0.022, 11 + s, 8, 3)
        icicles(m, row((-0.33, s * 0.395, 0.29), (0.28, s * 0.395, 0.29), 10), (0.02, 0.075), 0.011, seed=20 + s, seg=4)
        # The fork that the drum hangs in, with an eye on the pin.
        m.slab([(-0.17, 0.0), (0.17, 0.0), (0.085, 0.27), (0.05, 0.31), (-0.05, 0.31), (-0.085, 0.27)], 0.04, (-0.02, s * 0.285, 0.3), plane="xz", mat="frost_dark", bevel=0.008)
        m.slab([(-0.1, 0.05), (0.1, 0.05), (0.05, 0.2), (-0.05, 0.2)], 0.012, (-0.02, s * 0.308, 0.29), plane="xz", mat="steel_dark", bevel=0.004)
        studs(m, [(x, s * 0.306, z) for x, z in ((-0.145, 0.335), (0.105, 0.335))], 0.013, "y" if s > 0 else "-y", "steel")
        m.box((0.13, 0.06, 0.13), (-0.02, s * 0.315, 0.575), mat="frost", bevel=0.012)
        lamp(m, (-0.02, s * 0.345, 0.575), 0.036, "y" if s > 0 else "-y")
        lamp(m, (0.335, s * 0.135, 0.255), 0.03)
    both(side)
    m.box((0.62, 0.44, 0.13), (-0.02, 0, 0.2), mat="dark")
    m.box((0.66, 0.42, 0.05), (-0.02, 0, 0.29), mat="frost_dark")
    m.hull([(x, y, z) for y in (-0.2, 0.2) for x, z in ((0.28, 0.31), (0.33, 0.3), (0.34, 0.17), (0.28, 0.15))], mat="frost", bevel=0.01)
    grille(m, (0.12, 0.08), 3, (0.341, 0, 0.225), (0, 5, 0), slat="steel_dark", frame="frost_dark")
    icicles(m, [(0.33, y, 0.17) for y in (-0.18, -0.13, -0.05, 0.02, 0.09, 0.15, 0.19)], (0.03, 0.12), 0.014, seed=4)
    # The pump behind, and its hose.
    m.box((0.14, 0.3, 0.14), (-0.31, 0, 0.36), mat="steel_dark", bevel=0.012)
    grille(m, (0.22, 0.09), 4, (-0.381, 0, 0.36), (0, 0, 180), frame="frost_dark", slat="steel_dark")
    lying(m, flat(-0.385, -0.235, -0.15, 0.15, 0.427), 0.03, 6, 4, 5)

    drum = m.part("drum", (-0.02, 0, 0.6), (0, -11, 0))
    drum.sways("y", 2.5, 4.2)
    down = (-0.19, 0, -0.98)
    drum.lathe([(0, -0.33), (0.18, -0.33), (0.215, -0.31), (0.23, -0.27), (0.23, -0.21), (0.248, -0.2), (0.248, 0.13), (0.236, 0.14), (0.236, 0.17), (0.268, 0.2), (0.285, 0.24), (0.285, 0.33), (0.272, 0.345), (0.252, 0.345), (0.244, 0.32)], axis="x", mat="frost", seg=24)
    drum.lathe([(0.244, 0.32), (0.236, 0.18), (0.06, 0.17), (0, 0.17)], axis="x", mat="dark", seg=24)
    for x in (-0.15, 0.08):
        drum.lathe([(0.24, -0.022), (0.259, -0.018), (0.259, 0.018), (0.24, 0.022)], (x, 0, 0), axis="x", mat="frost_dark", seg=24)
        for (y, z, _), a in ring_of(6, 0.257, 30):
            studs(drum, [(x, y, z)], 0.013, (0, y, z), "steel")
    # The way in for the air, at the back.
    drum.cyl(0.165, 0.012, (-0.332, 0, 0), axis="x", mat="dark", seg=20, bevel=0)
    for r in (0.085, 0.165):
        drum.ring(r, 0.011, (-0.342, 0, 0), axis="x", mat="steel", seg=16, sides=4)
    for a in (0, 60, 120):
        w = math.radians(a)
        drum.rod((-0.345, math.cos(w) * 0.17, math.sin(w) * 0.17), (-0.345, -math.cos(w) * 0.17, -math.sin(w) * 0.17), 0.008, mat="steel", seg=5)
    # The fan.
    for a in (45, 135):
        w = math.radians(a)
        drum.beam((0.19, math.cos(w) * 0.24, math.sin(w) * 0.24), (0.19, -math.cos(w) * 0.24, -math.sin(w) * 0.24), (0.03, 0.02), mat="steel_dark", bevel=0)
    fan = drum.part("fan", (0.25, 0, 0))
    fan.spins("x", 1.1)
    fan.cyl(0.062, 0.07, (-0.02, 0, 0), axis="x", mat="steel_dark", seg=14)
    fan.dome(0.062, (0.012, 0, 0), axis="x", mat="frost", squash=(1, 1, 0.8), seg=14)
    for i in range(7):
        fan._placed(lambda p: p.box((0.013, 0.075, 0.185), (0, 0, 0.138), (0, 0, 34), "steel", 0.003, (1, 1.35)), Matrix.Rotation(math.tau * i / 7, 4, "X"))
    # A ring of little jets that spit water into the wind.
    drum.ring(0.27, 0.012, (0.35, 0, 0), axis="x", mat="copper", seg=22, sides=5)
    for (y, z, _), a in ring_of(10, 0.268, 18):
        drum.cyl(0.013, 0.035, (0.366, y, z), axis=(1, -y * 0.9, -z * 0.9), mat="brass", r2=0.007, seg=6, bevel=0)
    drum.pipe([(-0.27, 0.1, -0.19), (-0.18, 0.2, -0.17), (0.0, 0.225, -0.14), (0.16, 0.225, -0.13), (0.3, 0.235, -0.15), (0.35, 0.225, -0.14)], 0.014, mat="copper", seg=6, smooth=2)
    # Snow on it, and ice under it.
    lying(drum, round_x(-0.2, 0.15, 0.25, 38, 142), 0.04, 9, 8, 9)
    lying(drum, round_x(0.215, 0.335, 0.283, 48, 132), 0.034, 12, 3, 8)
    points = []
    for x in (-0.24, -0.1, 0.02, 0.13, 0.26, 0.33):
        for a in (232, 250, 270, 292, 308):
            r = 0.28 if x > 0.2 else 0.245
            w = math.radians(a + x * 40)
            points.append((x, math.cos(w) * r, math.sin(w) * r))
    icicles(drum, points[::2] + points[-5:], (0.04, 0.13), 0.016, seed=3, way=down, seg=4)
    m.pipe([(-0.3, 0.09, 0.42), (-0.36, 0.16, 0.44), (-0.34, 0.2, 0.52), (-0.28, 0.15, 0.55)], 0.02, seg=7, smooth=3)
    # Two skis that somebody never came back for.
    for y, lean in ((-0.115, -5), (-0.055, 4)):
        m.slab([(-0.026, -0.27), (0.026, -0.27), (0.027, 0.2), (0.022, 0.26), (0.0, 0.29), (-0.022, 0.26), (-0.027, 0.2)], 0.013, (-0.405, y, 0.57), (lean, 4, 0), plane="yz", mat="red", bevel=0.003)
        m.box((0.03, 0.045, 0.09), (-0.415, y, 0.55), (lean, 4, 0), mat="dark", bevel=0.005)
    m.box((0.05, 0.17, 0.025), (-0.4, -0.085, 0.46), mat="leather", bevel=0.004)
    m.joint("muzzle", (0.4, 0, 0), on=drum)


@model("foe_frost_hound")
def frost_hound(m):
    # A wolf as big as a pony, in plates that have frozen on.
    at = Vector((-0.04, 0, 0.475))
    body = m.part("body", at)
    body.bobs(0.02)
    skin = Spine([(-0.25, 0.02, 0.055, 0.06), (-0.18, 0.03, 0.105, 0.108), (-0.06, 0.03, 0.092, 0.1), (0.05, 0.025, 0.122, 0.145), (0.14, 0.045, 0.132, 0.165), (0.21, 0.1, 0.1, 0.12), (0.26, 0.14, 0.078, 0.09)])
    skin.fill(body, "dark", 14, 2)
    # Plates that overlap from its neck to its tail.
    for t0, t1, a0, a1, back, mat in ((0.1, 1.1, -15, 195, 0.026, "frost"), (0.95, 1.9, 0, 180, 0.034, "frost"), (1.75, 2.65, 2, 178, 0.036, "frost"), (2.5, 3.4, -25, 205, 0.036, "frost"), (3.25, 4.2, -42, 222, 0.034, "frost")):
        flare(body, skin, t0, t1, a0, a1, mat, back, 0.004, 0.015, 2, 10, 0.004)
    flare(body, skin, 2.7, 4.2, 234, 306, "frost_dark", 0.014, 0.012, 0.014, 3, 4, 0.004)
    for s in (-1, 1):
        body.rod((-0.15, s * 0.072, -0.03), (0.02, s * 0.095, -0.075), 0.014, mat="steel", seg=6)
    # A ruff of stiff fur, frozen into plates.
    luck = random.Random(6)
    for t, count, long, grow in ((4.35, 14, 0.15, 0.012), (5.0, 12, 0.15, 0.008), (5.7, 10, 0.13, 0.004)):
        for i in range(count):
            a = 90 + (i + (0.5 if t == 5.0 else 0)) * 360 / count
            root = skin.spot(t, a, grow)
            out = (skin.spot(t, a, 0.1) - skin.spot(t, a, 0)).normalized()
            down = 0.5 if math.sin(math.radians(a)) < 0.2 else 0.12
            shingle(body, root, Vector((-1, 0, -down)) + out * 0.42, out, 0.088, long * luck.uniform(0.9, 1.2), 0.016, "frost_dark" if (i + int(t)) % 3 == 1 else "frost")
    icicles(body, [skin.spot(t, a, 0.01) for t, a in ((1.0, 200), (1.0, 338), (1.4, 255), (1.6, 290), (1.8, 205), (1.9, 330), (2.2, 262), (2.4, 282), (2.6, 222), (2.7, 312), (3.0, 262), (3.2, 278), (3.5, 250), (3.6, 292))], (0.05, 0.13), 0.017, seed=3)

    head = body.part("head", (0.27, 0, 0.175))
    head.sways("y", 4, 2.3)
    k = 1.3

    def shape(points, mat, bevel=0.006, sides=(-1, 1), on=head):
        on.hull([(x * k, y * s * k, z * k) for s in sides for x, y, z in points], mat=mat, bevel=bevel)
    shape(((-0.05, 0.05, -0.045), (-0.055, 0.052, 0.03), (-0.02, 0.056, 0.06), (0.045, 0.042, 0.052), (0.06, 0.048, -0.03), (0.0, 0.07, -0.035), (0.0, 0.07, 0.02)), "frost", 0.008)
    shape(((0.03, 0.045, -0.03), (0.03, 0.034, 0.034), (0.075, 0.034, 0.02), (0.148, 0.03, 0.008), (0.16, 0.026, -0.03), (0.11, 0.039, -0.033)), "frost")
    shape(((0.05, 0.016, 0.034), (0.145, 0.013, 0.016), (0.05, 0.012, 0.0), (0.145, 0.012, 0.0)), "frost_dark", 0.003)
    head.box((0.036, 0.052, 0.038), (0.206, 0, 0.002), mat="black", bevel=0.008)
    for s in (-1, 1):
        shape(((0.04, 0.034, 0.03), (0.094, 0.037, 0.004), (0.05, 0.036, 0.004), (0.042, 0.064, 0.024), (0.09, 0.042, 0.004), (0.048, 0.061, 0.004)), "glow_red", 0, (s,))
        shape(((-0.01, 0.03, 0.058), (0.1, 0.012, 0.03), (0.1, 0.041, 0.021), (0.0, 0.076, 0.046), (0.0, 0.03, 0.072), (0.09, 0.016, 0.044), (0.04, 0.069, 0.042)), "frost_dark", 0.004, (s,))
        # Whiskers of ice behind its jaw.
        for z, long, mat in ((0.015, 0.13, "frost"), (-0.025, 0.13, "frost_dark"), (-0.06, 0.1, "frost")):
            shingle(head, (0.01, s * 0.086, z), (-1, s * 0.5, -0.3), (0.3, s, 0), 0.055, long, 0.014, mat)
        ear = head.part("ear_" + ("left" if s > 0 else "right"), (-0.025, s * 0.045, 0.06), (s * -14, -10, 0))
        ear.sways("x", 5, 1.1, 0.0 if s > 0 else 0.4)
        ear.hull([(-0.02, -0.04, -0.012), (-0.02, 0.04, -0.012), (0.024, -0.03, -0.012), (0.024, 0.03, -0.012), (-0.012, -0.03, 0.06), (-0.012, 0.03, 0.06), (-0.018, 0, 0.125), (-0.002, 0, 0.115)], mat="frost", bevel=0.004)
        ear.hull([(0.025, -0.02, 0.012), (0.025, 0.02, 0.012), (0.006, 0, 0.088), (0.0, -0.02, 0.012), (0.0, 0.02, 0.012)], mat="dark", bevel=0)
        for x, long in ((0.192, 0.052), (0.166, 0.026), (0.142, 0.03), (0.118, 0.024)):
            head.cyl(0.0095, long, (x, s * (0.034 + (0.22 - x) * 0.12), -0.034 - long / 2), axis="-z", mat="ice", r2=0.001, seg=5, bevel=0)
    jaw = head.part("jaw", (0.02, 0, -0.05), (0, 20, 0))
    jaw.sways("y", 6, 1.3)
    shape(((-0.02, 0.042, 0.008), (-0.01, 0.04, -0.03), (0.06, 0.036, -0.034), (0.118, 0.026, -0.024), (0.128, 0.022, 0.0), (0.06, 0.038, 0.002)), "frost_dark", 0.005, on=jaw)
    for s in (-1, 1):
        for x, long in ((0.158, 0.045), (0.13, 0.024), (0.105, 0.022)):
            jaw.cyl(0.009, long, (x, s * (0.024 + (0.18 - x) * 0.13), long / 2 - 0.004), mat="ice", r2=0.001, seg=5, bevel=0)
    lean = (-0.34, 0, -0.94)
    icicles(jaw, [(0.155, 0.0, -0.024), (0.13, 0.022, -0.028), (0.12, -0.02, -0.03), (0.1, 0.012, -0.034), (0.09, -0.026, -0.03), (0.05, 0.03, -0.03), (0.04, -0.01, -0.034)], (0.05, 0.105), 0.014, seed=9, way=lean)
    m.joint("muzzle", (0.22, 0, -0.04), on=head)

    def paw(foot, x, low):
        # `low` is how far the ground is below the ankle.
        foot.box((0.12, 0.108, 0.054), (x + 0.012, 0, 0.028 - low), mat="frost", taper=(0.7, 0.75), shift=(-0.01, 0), bevel=0.008)
        for y in (-0.037, 0, 0.037):
            tip = x + 0.078 - abs(y) * 0.35
            foot.box((0.056, 0.032, 0.036), (tip, y, 0.0175 - low), mat="frost_dark", taper=(0.7, 0.8), bevel=0.003)
            foot.cyl(0.011, 0.036, (tip + 0.038, y, 0.013 - low), axis=(1, 0, -0.28), mat="ice", r2=0.001, seg=5, bevel=0)

    def leg(front, s):
        name = ("front_" if front else "back_") + ("left" if s > 0 else "right")
        out = "y" if s > 0 else "-y"
        if front:
            hip, knee, foot, a, b = leg_of(body, at, name, (0.085, s * 0.135, 0.47), (0.045, s * 0.162, 0.27), (0.08, s * 0.162, 0.09))
            # A big round plate over the shoulder.
            hip.beam((0, 0, 0), a, (0.05, 0.06), mat="steel_dark")
            bead(hip, 0.118, (0.0, s * 0.026, -0.012), "frost", (0.84, 0.44, 1.08), seg=14, rows=8)
            hip.cyl(0.038, 0.03, (0.0, s * 0.071, 0.01), axis=out, mat="steel_dark", seg=12)
            hip.cyl(0.018, 0.016, (0.0, s * 0.089, 0.01), axis=out, mat="steel", seg=6, bevel=0)
            hip.hull([(x, s * y, z) for x, y, z in ((-0.06, 0.0, -0.1), (0.03, 0.0, -0.1), (-0.075, 0.0, -0.18), (-0.01, 0.0, -0.19), (-0.055, 0.052, -0.1), (0.025, 0.052, -0.1), (-0.068, 0.054, -0.17), (-0.012, 0.054, -0.18))], mat="frost", bevel=0.007)
            knee.cyl(0.04, 0.095, axis="y", mat="steel_dark", seg=12)
            knee.beam((0, 0, 0), b, (0.04, 0.045), mat="steel_dark")
            knee.beam(b * 0.16, b * 0.92, (0.088, 0.092), mat="frost", taper=(0.78, 0.75), bevel=0.008)
            knee.beam(b * 0.68, b * 0.94, (0.085, 0.088), mat="frost_dark", taper=(0.95, 0.95), bevel=0.005)
            icicles(knee, [(-0.03, s * 0.02, -0.05), (-0.028, -s * 0.015, -0.06)], (0.04, 0.07), 0.012, seed=2)
            low = 0.09
            foot.cyl(0.034, 0.08, axis="y", mat="steel_dark", seg=10, bevel=0)
            paw(foot, 0.0, low)
            stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=23, lift=34, fold=-1)
        else:
            hip, knee, foot, a, b = leg_of(body, at, name, (-0.205, s * 0.11, 0.5), (-0.145, s * 0.145, 0.31), (-0.27, s * 0.145, 0.195))
            hip.beam((0, 0, 0), a, (0.05, 0.06), mat="steel_dark")
            bead(hip, 0.116, (0.012, s * 0.026, -0.05), "frost", (0.86, 0.46, 1.16), (0, -14, 0), seg=14, rows=8)
            hip.cyl(0.037, 0.03, (0.005, s * 0.072, -0.02), axis=out, mat="steel_dark", seg=12)
            hip.cyl(0.017, 0.016, (0.005, s * 0.09, -0.02), axis=out, mat="steel", seg=6, bevel=0)
            icicles(hip, [(-0.06, s * 0.03, -0.09), (-0.03, s * 0.045, -0.13)], (0.05, 0.08), 0.013, seed=5)
            knee.cyl(0.042, 0.088, axis="y", mat="steel_dark", seg=12)
            knee.beam(b * -0.05, b, (0.074, 0.092), mat="frost", taper=(0.75, 0.62), bevel=0.007)
            foot.cyl(0.036, 0.078, axis="y", mat="steel_dark", seg=10, bevel=0)
            foot.beam((-0.004, 0, 0.0), (0.03, 0, -0.16), (0.064, 0.068), mat="frost", taper=(0.95, 0.95), bevel=0.006)
            foot.beam((0.016, 0, -0.09), (0.03, 0, -0.16), (0.076, 0.08), mat="frost_dark", taper=(0.95, 0.95), bevel=0.004)
            paw(foot, 0.035, 0.195)
            stride(hip, knee, foot, 0.5 if s > 0 else 0.0, by=23, lift=34)
    for front in (True, False):
        both(lambda s: leg(front, s))
    # A brush of a tail, frozen stiff in the middle and not at its root.
    tail = body.part("tail", (-0.25, 0, 0.03))
    tail.sways("z", 12, 1.1)
    tail.rod((0.05, 0, -0.01), (-0.05, 0, 0.02), 0.032, mat="steel_dark", r2=0.028, seg=8)
    brush = tail.part("brush", (-0.045, 0, 0.018))
    brush.sways("z", 10, 1.1, 0.2)
    sweep(brush, [(0.01, 0, 0, 0.034), (-0.05, 0, 0.0, 0.056), (-0.12, 0, -0.045, 0.048), (-0.17, 0, -0.1, 0.006)], "frost", seg=9, smooth=2)
    for i, (x, z, a) in enumerate((x, z, a) for x, z, turn in ((-0.0, 0.0, 0), (-0.06, -0.008, 36), (-0.105, -0.036, 0)) for a in range(turn, turn + 360, 72)):
        out = Vector((0.15, math.cos(math.radians(a)), math.sin(math.radians(a))))
        shingle(brush, Vector((x, 0, z)) + out * 0.036, Vector((-1, 0, -0.45)) + out * 0.45, out, 0.066, 0.13, 0.014, "frost_dark" if i % 3 == 1 else "frost")
    icicles(brush, [(-0.05, 0.01, -0.05), (-0.09, -0.015, -0.07), (-0.12, 0.01, -0.085)], (0.05, 0.1), 0.013, seed=7)


@model("foe_icicle_gun")
def icicle_gun(m):
    # A harpoon gun with nothing left to shoot but what grows on it.
    m.box((0.66, 0.66, 0.1), (0, 0, 0.05), mat="steel_dark", bevel=0.012)
    m.box((0.82, 0.82, 0.1), (0, 0, 0.145), mat="frost", bevel=0.018)
    for k in range(4):
        w = math.radians(90 * k)
        way, side = Vector((math.cos(w), math.sin(w), 0)), Vector((-math.sin(w), math.cos(w), 0))
        studs(m, [way * 0.408 + side * d + Vector((0, 0, 0.145)) for d in (-0.3, -0.1, 0.1, 0.3)], 0.018, way, "steel_dark")
        icicles(m, [way * 0.4 + side * d + Vector((0, 0, 0.1)) for d in (-0.37, -0.3, -0.24, -0.15, -0.05, 0.03, 0.13, 0.2, 0.31, 0.36)], (0.025, 0.09), 0.014, seed=k)
        corner = (way + side) * 0.33
        m.cyl(0.036, 0.03, (corner.x, corner.y, 0.2), mat="steel", seg=6)
    lying(m, flat(-0.4, 0.2, 0.17, 0.4, 0.193), 0.04, 2, 8, 4)
    lying(m, flat(-0.4, -0.17, -0.39, 0.12, 0.193), 0.035, 5, 4, 7)
    lying(m, flat(0.16, 0.4, -0.38, -0.05, 0.193), 0.03, 8, 4, 5)
    m.box((0.6, 0.6, 0.02), (0, 0, 0.2), mat="frost_dark", bevel=0.006)
    m.cyl(0.255, 0.07, (0, 0, 0.225), mat="frost_dark", seg=8, bevel=0.012)
    # A rack of the next ones.
    for x in (-0.02, 0.2):
        m.box((0.03, 0.12, 0.06), (x - 0.05, -0.33, 0.215), mat="steel_dark", bevel=0.005)
    for y, z, r, far in ((-0.355, 0.262, 0.03, 0.2), (-0.3, 0.262, 0.028, 0.23), (-0.328, 0.305, 0.027, 0.17)):
        m.lathe([(0, -0.2), (r * 0.8, -0.2), (r, -0.12), (r * 0.8, 0.0), (r * 0.5, far * 0.55), (0, far)], (0.0, y, z), axis="x", mat="ice", seg=7)

    mount = m.part("mount", (0, 0, 0.255))
    mount.sways("z", 7, 5.5)
    mount.cyl(0.215, 0.1, (0, 0, 0.05), mat="frost", seg=8, bevel=0.012)
    for k in range(8):
        w = math.radians(22.5 + 45 * k)
        if k not in (0, 7):
            studs(mount, [(math.cos(w) * 0.2, math.sin(w) * 0.2, 0.05)], 0.016, (math.cos(w), math.sin(w), 0), "steel_dark")
    mount.cyl(0.18, 0.02, (0, 0, 0.105), mat="steel_dark", seg=16)
    mount.box((0.06, 0.13, 0.09), (0.19, 0, 0.06), mat="frost_dark", bevel=0.01)
    lamp(mount, (0.215, 0, 0.062), 0.036)
    for s in (-1, 1):
        out = "y" if s > 0 else "-y"
        mount.slab([(-0.15, 0.1), (0.13, 0.1), (0.07, 0.33), (0.035, 0.375), (-0.045, 0.375), (-0.08, 0.33)], 0.036, (0, s * 0.125, 0), plane="xz", mat="frost", bevel=0.008)
        mount.slab([(-0.105, 0.125), (0.085, 0.125), (0.045, 0.25), (-0.06, 0.25)], 0.012, (0, s * 0.146, 0), plane="xz", mat="frost_dark", bevel=0.004)
        lamp(mount, (-0.01, s * 0.15, 0.195), 0.029, out)
        mount.cyl(0.045, 0.03, (-0.005, s * 0.15, 0.315), axis="y", mat="steel_dark", seg=14)
        mount.cyl(0.022, 0.02, (-0.005, s * 0.17, 0.315), axis="y", mat="steel", seg=6, bevel=0)
        icicles(mount, [(-0.1, s * 0.14, 0.3), (0.075, s * 0.14, 0.3)], (0.05, 0.09), 0.013, seed=3)
    gun = mount.part("gun", (-0.005, 0, 0.315), (0, -5, 0))
    gun.sways("y", 2, 4.1)
    gun.cyl(0.024, 0.28, axis="y", mat="steel_dark", seg=10)
    # A trough, with a sledge that the springs pull along it.
    gun.box((0.6, 0.15, 0.03), (-0.1, 0, -0.065), mat="steel_dark", bevel=0.006)
    both(lambda s: gun.box((0.6, 0.03, 0.09), (-0.1, s * 0.078, -0.032), mat="frost", bevel=0.008))
    both(lambda s: studs(gun, row((-0.35, s * 0.092, -0.03), (0.15, s * 0.092, -0.03), 5), 0.013, "y" if s > 0 else "-y", "steel_dark"))
    gun.lathe([(0.075, -0.035), (0.108, -0.035), (0.118, -0.02), (0.118, 0.02), (0.108, 0.035), (0.075, 0.035)], (0.2, 0, 0.0), axis="x", mat="frost_dark", seg=16, bevel=0.004)
    for (y, z, _), a in ring_of(3, 0.1, 90):
        gun.beam((0.22, y, z), (0.32, y * 0.72, z * 0.72), (0.03, 0.024), mat="steel", taper=(0.7, 0.6), bevel=0.004)
    gun.box((0.07, 0.17, 0.14), (-0.25, 0, 0.005), mat="steel_dark", bevel=0.01)
    for s in (-1, 1):
        gun.coil((-0.24, s * 0.112, 0.035), (0.18, s * 0.112, 0.035), 0.024, 9, 0.0065, mat="steel", seg=4)
        gun.rod((-0.27, s * 0.112, 0.035), (0.19, s * 0.112, 0.035), 0.009, mat="chrome", seg=6)
    # The wheel that winds it back.
    gun.box((0.09, 0.13, 0.13), (-0.375, 0, -0.01), mat="frost", bevel=0.012)
    both(lambda s: gun.beam((-0.37, s * 0.045, 0.04), (-0.355, s * 0.045, 0.125), (0.02, 0.04), mat="frost_dark"))
    wheel = gun.part("wheel", (-0.355, 0, 0.12))
    wheel.sways("y", 14, 4.1)
    wheel.ring(0.082, 0.015, axis="y", mat="frost_dark", seg=18, sides=6)
    wheel.cyl(0.022, 0.12, axis="y", mat="steel_dark", seg=8)
    for a in (0, 60, 120):
        w = math.radians(a)
        wheel.rod((math.cos(w) * 0.08, 0, math.sin(w) * 0.08), (-math.cos(w) * 0.08, 0, -math.sin(w) * 0.08), 0.009, mat="steel_dark", seg=5)
    icicles(gun, [(-0.41, 0.05, -0.06), (-0.4, -0.04, -0.06), (-0.33, 0.07, -0.07), (-0.2, -0.08, -0.07), (0.1, 0.08, -0.07), (0.16, -0.08, -0.07), (0.2, 0.02, -0.11), (0.195, -0.05, -0.1), (0.2, 0.06, -0.095)], (0.05, 0.13), 0.015, seed=12)
    # The icicle: ridged, crooked and as long as the gun.
    gun.lathe([(0, -0.22), (0.058, -0.22), (0.068, -0.14), (0.058, -0.06), (0.068, 0.02), (0.057, 0.1), (0.062, 0.17), (0.048, 0.25), (0.05, 0.31), (0.034, 0.39), (0.033, 0.43), (0.015, 0.5), (0, 0.565)], (0, 0, 0.0), axis="x", mat="ice", seg=9)
    for a in (90, 210, 330):
        w = math.radians(a)
        y, z = math.cos(w), math.sin(w)
        gun.hull([(0.44, y * 0.012, z * 0.012), (0.37, y * 0.03, z * 0.03), (0.33, y * 0.098, z * 0.098), (0.4, y * 0.028 + z * 0.013, z * 0.028 - y * 0.013), (0.4, y * 0.028 - z * 0.013, z * 0.028 + y * 0.013), (0.35, y * 0.07, z * 0.07)], mat="ice", bevel=0)
    m.joint("muzzle", (0.56, 0, 0), on=gun)


@model("foe_mammoth")
def mammoth(m):
    # A clockwork mammoth. Somebody has found the switch.
    at = Vector((-0.12, 0, 0.72))
    body = m.part("body", at)
    body.bobs(0.026)
    skin = Spine([(-0.44, -0.11, 0.11, 0.12), (-0.385, -0.06, 0.21, 0.2), (-0.22, -0.01, 0.275, 0.25), (-0.02, 0.045, 0.3, 0.29), (0.14, 0.09, 0.285, 0.31), (0.26, 0.09, 0.21, 0.25)])
    skin.fill(body, "dark", 18, 2)
    for t0, t1, back in ((0.15, 1.3, 0.03), (1.12, 2.2, 0.036), (2.05, 3.1, 0.038), (2.95, 3.95, 0.036), (3.8, 4.85, 0.03)):
        flare(body, skin, t0, t1, -20, 200, "frost", back, 0.01, 0.018, 2, 13, 0)
    for t in (1.3, 2.2, 3.1, 3.95):      # Bolts along the front of each plate.
        for a in (12, 168):
            spot = skin.spot(t - 0.1, a, 0.014)
            studs(body, [spot], 0.015, skin.spot(t - 0.1, a, 0.1) - spot, "steel_dark")
    # Its works, going round behind a ring on each side.
    for s in (-1, 1):
        out = "y" if s > 0 else "-y"
        x, y, z = -0.115, s * 0.29, -0.01
        body.cyl(0.118, 0.09, (x, y, z), axis=out, mat="dark", seg=20, bevel=0)
        body.lathe([(0.1, 0), (0.128, 0), (0.135, 0.012), (0.128, 0.03), (0.1, 0.03), (0.1, 0)], (x, y + s * 0.032, z), axis=out, mat="frost_dark", seg=16)
        for a in range(0, 360, 90):
            w = math.radians(a)
            studs(body, [(x + math.cos(w) * 0.115, y + s * 0.061, z + math.sin(w) * 0.115)], 0.011, out, "steel")
        for name, dx, dz, r, teeth, speed, mat in (("big", -0.028, 0.02, 0.066, 10, 0.2, "brass"), ("small", 0.052, -0.035, 0.036, 5, -0.4, "copper")):
            wheel = body.part("cog_%s_%s" % (name, "left" if s > 0 else "right"), (x + dx, y + s * 0.052, z + dz))
            wheel.spins("y", speed)
            cog(wheel, r, 0.016, teeth, (0, 0, 0), "y", mat)
            wheel.cyl(r * 0.3, 0.03, axis="y", mat="steel", seg=8, bevel=0)
    # Its coat: two rows of icicles down each side, and more under it.
    for s in (-1, 1):
        side = 0 if s > 0 else 180
        for angle, grow, long, r, mat, seed in ((-19, 0.022, (0.12, 0.24), 0.028, "ice", 1), (-34, 0.0, (0.16, 0.3), 0.032, "frost", 2)):
            icicles(body, [skin.spot(0.75 + 3.9 * i / 19, side + s * angle, grow) for i in range(20)], long, r, mat, seed + s, seg=4)
    icicles(body, [skin.spot(t, a, -0.01) for t in (1.3, 1.8, 2.3, 2.8, 3.3) for a in (250, 270, 290)], (0.06, 0.13), 0.018, seed=4, seg=4)
    # A bib of it on its chest.
    for t, count, long in ((4.35, 9, 0.24), (4.75, 7, 0.2)):
        for i in range(count):
            a = 180 + 180 * (i + 0.5) / count
            out = (skin.spot(t, a, 0.1) - skin.spot(t, a, 0)).normalized()
            shingle(body, skin.spot(t, a, 0.005), Vector((-0.1, 0, -1)) + out * 0.2, out + Vector((0.7, 0, 0)), 0.115, long, 0.018, "frost_dark" if i % 2 else "frost")
    lying(body, lambda u, v, up: skin.spot(0.55 + 3.2 * u, 48 + 84 * v, 0.03 + up), 0.042, 6, 11, 7)
    # The switch, on its rump. It's down for off and up for on.
    body.box((0.05, 0.13, 0.17), (-0.47, -0.02, -0.05), (0, 12, 0), mat="steel_dark", bevel=0.01)
    for z in (-0.1, 0.0):
        body.box((0.03, 0.06, 0.02), (-0.505 + z * 0.2, -0.02, z), (0, 12, 0), mat="brass", bevel=0.003)
    body.rod((-0.5, -0.02, -0.07), (-0.545, -0.02, 0.03), 0.013, mat="copper", seg=8)
    body.rod((-0.54, -0.02, 0.018), (-0.558, -0.02, 0.062), 0.022, mat="red", seg=8, bevel=0.004)
    tail = body.part("tail", (-0.47, 0.03, 0.045))
    tail.sways("x", 9, 1.7)
    tail.pipe([(0.03, 0, 0.0), (-0.05, 0.01, -0.02), (-0.075, 0.015, -0.13), (-0.07, 0.015, -0.22)], 0.022, mat="steel_dark", seg=7, smooth=2, r2=0.014)
    icicles(tail, [(-0.07 + x, 0.015 + y, -0.2) for x, y in ((0, 0), (0.014, 0.01), (-0.014, 0.008), (0.0, -0.016))], (0.08, 0.14), 0.016, seed=3)

    # The head: a high dome with a knot of snow on it.
    head = body.part("head", (0.31, 0, 0.19))
    head.sways("y", 2.5, 3.4)
    head.cyl(0.17, 0.12, (-0.05, 0, -0.03), axis="x", mat="dark", seg=16, bevel=0)
    skull = Spine([(-0.02, 0.0, 0.12, 0.15), (0.03, 0.02, 0.165, 0.215), (0.11, 0.015, 0.165, 0.205), (0.17, -0.02, 0.125, 0.15), (0.2, -0.05, 0.07, 0.09)])
    skull.fill(head, "frost", 16, 2)
    head.ball(0.125, (0.045, 0, 0.18), mat="frost", squash=(1, 0.98, 0.95), seg=14)
    lying(head, lambda u, v, up: Vector((0.045 + math.sin((u - 0.5) * 2.2) * (0.125 + up), math.cos(math.radians(30 + 120 * v)) * (0.122 + up) * math.cos((u - 0.5) * 2.2) ** 0.5, 0.18 + math.sin(math.radians(30 + 120 * v)) * (0.118 + up) * math.cos((u - 0.5) * 2.2))), 0.035, 3, 5, 6)
    # A dark seam round it, and the plate down its forehead.
    skull.strap(head, 1.0, 0.012, "steel_dark", 0.0, count=18)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.13, 0.075, 0.18), (0.2, 0.07, 0.1), (0.225, 0.055, -0.04), (0.1, 0.07, 0.17), (0.17, 0.07, -0.05), (0.226, 0.02, 0.06), (0.165, 0.03, 0.18))], mat="frost_dark", bevel=0.009)
    studs(head, [(0.214, s * 0.052, 0.045) for s in (-1, 1)] + [(0.188, s * 0.056, 0.125) for s in (-1, 1)], 0.013, "x", "steel")
    m.joint("muzzle", (0.36, 0, -0.1), on=head)
    for s in (-1, 1):
        name = "left" if s > 0 else "right"
        lamp(head, (0.165, s * 0.115, 0.035), 0.031, (0.75, s * 0.66, 0.0), rim="dark")
        head.hull([(x, s * y, z) for x, y, z in ((0.1, 0.13, 0.095), (0.215, 0.06, 0.06), (0.1, 0.17, 0.075), (0.2, 0.125, 0.052), (0.1, 0.13, 0.12), (0.205, 0.07, 0.085), (0.19, 0.12, 0.075))], mat="frost", bevel=0.006)
        # Ears like doors.
        ear = head.part("ear_" + name, (0.02, s * 0.15, 0.06), (s * -8, 0, s * -52))
        ear.sways("z", 9, 2.2, 0.0 if s > 0 else 0.15)
        ear.cyl(0.02, 0.16, (0, 0, 0.0), mat="steel_dark", seg=8)
        line = [(0.01, 0.1), (-0.08, 0.15), (-0.2, 0.125), (-0.255, 0.03), (-0.235, -0.09), (-0.14, -0.18), (-0.04, -0.145), (0.01, -0.06)]
        ear.slab(line, 0.024, plane="xz", mat="frost", bevel=0.006)
        ear.slab([(x * 0.72 - 0.024, z * 0.7 - 0.005) for x, z in line], 0.04, plane="xz", mat="frost_dark", bevel=0.005)
        icicles(ear, [(x, 0, z) for x, z in ((-0.23, -0.085), (-0.19, -0.13), (-0.145, -0.17), (-0.1, -0.16), (-0.05, -0.145))], (0.05, 0.11), 0.016, seed=5)
        # A tusk of ice, in an iron cuff.
        way = Vector((0.75, s * 0.5, -0.6)).normalized()
        root = Vector((0.13, s * 0.095, -0.115))
        head.cyl(0.062, 0.1, root + way * 0.03, axis=way, mat="steel_dark", seg=12)
        head.ring(0.057, 0.014, root + way * 0.085, axis=way, mat="frost_dark", seg=12, sides=5)
        head.pipe([root + way * 0.05, (0.25, s * 0.205, -0.25), (0.35, s * 0.3, -0.345), (0.46, s * 0.325, -0.33), (0.535, s * 0.265, -0.22), (0.54, s * 0.165, -0.11)], 0.052, mat="ice", seg=7, smooth=3, r2=0.007)
        icicles(head, [(0.29, s * 0.245, -0.32), (0.37, s * 0.31, -0.375), (0.44, s * 0.322, -0.365)], (0.04, 0.09), 0.012, seed=6)
    icicles(head, [(x, y, -0.14) for x, y in ((0.03, 0.05), (0.03, -0.05), (0.07, 0.0), (0.08, 0.07), (0.09, -0.07), (0.02, 0.0))], (0.1, 0.18), 0.018, seed=8)
    # The trunk: rings that each hang off the last.
    holder, last = head, Vector((0.205, 0, -0.03))
    links = ((0.265, 0, -0.13), (0.285, 0, -0.245), (0.29, 0, -0.355), (0.32, 0, -0.45), (0.395, 0, -0.49), (0.465, 0, -0.455))
    r, base = 0.072, Vector((0, 0, 0))
    for i, spot in enumerate(links):
        spot = Vector(spot)
        piece = holder.part("trunk_%d" % i, last - base)
        piece.sways("yzyzyy"[i], (3, 5, 4, 7, 6, 8)[i], 3.1, 0.12 * i)
        way = spot - last
        thin = r * 0.86
        bead(piece, r * 0.9, (0, 0, 0), "steel_dark", seg=8, rows=4)
        n = way.normalized()
        for f in (0.08, 0.52):
            wide = r + (thin - r) * f
            piece.cyl(wide * 1.05, way.length * 0.42, way * (f + 0.21), axis=n, mat="frost" if f < 0.5 else "frost_dark", r2=wide * 0.92, seg=11, bevel=0)
        if i == len(links) - 1:
            piece.cyl(thin * 0.75, 0.02, way + n * 0.004, axis=n, mat="black", seg=10, bevel=0)
        holder, base, last, r = piece, last, spot, thin

    def leg(front, s):
        name = ("front_" if front else "back_") + ("left" if s > 0 else "right")
        out = "y" if s > 0 else "-y"
        fold = -1 if front else 1
        if front:
            hip, knee, foot, a, b = leg_of(body, at, name, (0.065, s * 0.265, 0.6), (0.055, s * 0.29, 0.335), (0.07, s * 0.29, 0.115))
        else:
            hip, knee, foot, a, b = leg_of(body, at, name, (-0.43, s * 0.225, 0.585), (-0.395, s * 0.27, 0.33), (-0.425, s * 0.27, 0.115))
        # A great round hinge, and pillars under it.
        hip.cyl(0.125, 0.09, (0, s * 0.02, 0), axis="y", mat="frost", seg=16, bevel=0.012)
        hip.lathe([(0.062, 0), (0.092, 0), (0.092, 0.014), (0.062, 0.014), (0.062, 0)], (0, s * 0.064, 0), axis=out, mat="frost_dark", seg=14)
        hip.cyl(0.062, 0.012, (0, s * 0.066, 0), axis=out, mat="dark", seg=12, bevel=0)
        hip.cyl(0.032, 0.03, (0, s * 0.072, 0), axis=out, mat="steel", seg=6, bevel=0)
        hip.rod((0, 0, 0), a, 0.07, mat="dark", seg=8)
        n = a.normalized()
        hip.cyl(0.115, 0.125, a * 0.58, axis=n, mat="frost", r2=0.1, seg=12, bevel=0.01)
        hip.cyl(0.103, 0.024, a * 0.84, axis=n, mat="steel_dark", seg=14, bevel=0)
        bead(knee, 0.082, (0, 0, 0), "dark", seg=9, rows=4)
        knee.cyl(0.05, 0.18, axis="y", mat="steel_dark", seg=12, bevel=0)
        # A knee cap, and a cuff under it.
        bead(knee, 0.062, (0.045 if front else 0.04, 0, 0.004), "frost_dark", (0.8, 1.1, 1.15), seg=8, rows=5)
        n = b.normalized()
        knee.rod((0, 0, 0), b, 0.058, mat="dark", seg=10)
        knee.cyl(0.088, 0.12, b * 0.52, axis=n, mat="frost", r2=0.106, seg=12, bevel=0.01)
        icicles(knee, [b * 0.76 + Vector((math.cos(w) * 0.095, math.sin(w) * 0.095, 0)) for w in (0.4, 1.5, 2.4, 3.3, 4.2, 5.2)], (0.03, 0.075), 0.015, seed=int(front) * 2 + s, seg=4)
        foot.lathe([(0, -0.115), (0.114, -0.115), (0.116, -0.085), (0.095, -0.02), (0.08, 0.02), (0, 0.02)], mat="frost_dark", seg=12)
        for w in (-38, 0, 38):
            c, d = math.cos(math.radians(w)), math.sin(math.radians(w))
            bead(foot, 0.033, (c * 0.105, d * 0.105, -0.087), "ice", (0.75, 1, 0.84), (0, 0, w), seg=7, rows=4)
        stride(hip, knee, foot, 0.0 if front == (s > 0) else 0.5, by=17, lift=26, fold=fold)
    for front in (True, False):
        both(lambda s: leg(front, s))


# ---- Cinder Peak ----

@model("foe_furnace")
def furnace(m):
    # A stove. It was put here to keep somebody warm, and has gone too far.
    m.box((0.84, 0.84, 0.05), (0, 0, 0.025), mat="rust_dark", bevel=0.01)
    m.box((0.72, 0.72, 0.035), (0, 0, 0.062), mat="iron", bevel=0.008)
    for x in (-1, 1):
        for y in (-1, 1):
            m.cyl(0.036, 0.026, (x * 0.375, y * 0.375, 0.06), mat="steel_dark", seg=6, bevel=0)
            m.box((0.13, 0.045, 0.012), (x * 0.32, y * 0.375, 0.054), mat="iron", bevel=0)
            # Its feet, like a bath's.
            m.pipe([(x * 0.13, y * 0.13, 0.19), (x * 0.2, y * 0.2, 0.17), (x * 0.215, y * 0.215, 0.115), (x * 0.25, y * 0.25, 0.1)], 0.036, mat="iron", seg=7, smooth=2, r2=0.026)
            bead(m, 0.036, (x * 0.245, y * 0.245, 0.106), "iron", (1, 1, 0.8), seg=7, rows=4)
    studs(m, [(x * 0.405, d, 0.05) for x in (-1, 1) for d in (-0.2, 0, 0.2)] + [(d, y * 0.405, 0.05) for y in (-1, 1) for d in (-0.2, 0, 0.2)], 0.014, "z", "steel_dark")

    # The belly. Its wall goes all the way round but for the door.
    def wide(z):
        return 0.302 - 0.115 * ((z - 0.34) / 0.2) ** 2 if z < 0.34 else 0.302 - 0.075 * ((z - 0.34) / 0.2) ** 2
    m.lathe([(0, 0.13), (0.1, 0.13), (wide(0.15) - 0.02, 0.14), (wide(0.17), 0.17), (wide(0.21), 0.21), (0, 0.21)], mat="char", seg=24)
    arc(m, [(wide(z), z) for z in (0.205, 0.25, 0.3, 0.35, 0.4, 0.45, 0.475)], 33, 327, 0.03, mat="char", steps=20, bevel=0)
    m.lathe([(0, 0.47), (wide(0.47), 0.47), (wide(0.5), 0.5), (wide(0.54), 0.54), (0.2, 0.575), (0, 0.575)], mat="char", seg=24)
    for z, r in ((0.2, wide(0.2)), (0.485, wide(0.485))):
        m.lathe([(r - 0.01, -0.02), (r + 0.016, -0.016), (r + 0.016, 0.016), (r - 0.01, 0.02)], (0, 0, z), mat="iron", seg=24)
    for a in range(60, 301, 40):      # Ribs down its sides.
        w = math.radians(a)
        m.pipe([(math.cos(w) * (wide(z) + 0.002), math.sin(w) * (wide(z) + 0.002), z) for z in (0.205, 0.27, 0.34, 0.41, 0.48)], 0.013, mat="iron", seg=5, smooth=1)
        c = math.radians(a + 20)
        if a < 300:
            studs(m, [(math.cos(c) * (wide(z) + 0.014), math.sin(c) * (wide(z) + 0.014), z) for z in (0.2, 0.485)], 0.013, (math.cos(c), math.sin(c), 0), "steel_dark")
    # The fire: coals, and flames that don't keep still.
    m.box((0.02, 0.32, 0.26), (-0.02, 0, 0.33), mat="glow_lava", bevel=0)
    luck = random.Random(5)
    for i in range(16):
        x, y = luck.uniform(0.05, 0.25), luck.uniform(-0.13, 0.13)
        bead(m, luck.uniform(0.028, 0.042), (x, y, 0.222), "coal" if i % 3 == 0 else "glow_lava", (1, 1, 0.8), (0, 0, i * 25), seg=6, rows=4)
    for i, (x, y, r, high, mat, by) in enumerate(((0.15, -0.095, 0.055, 0.2, "glow_orange", 9), (0.14, 0.1, 0.055, 0.21, "glow_orange", -8), (0.13, 0.02, 0.065, 0.25, "glow_orange", 7), (0.22, -0.045, 0.036, 0.15, "glow_amber", 11), (0.22, 0.045, 0.032, 0.12, "glow_amber", -11), (0.24, 0.0, 0.026, 0.08, "glow_orange", 13))):
        fire = m.part("fire_%d" % i, (x, y, 0.22))
        fire.sways("x", by, 0.5 + 0.09 * i, i * 0.27)
        tongue(fire, (0, 0, 0), (0.03, 0, high), r, mat)
    # A thick frame round the door, and a sill.
    arch = [(-0.19, 0.0), (-0.19, 0.17), (-0.135, 0.26), (0.0, 0.295), (0.135, 0.26), (0.19, 0.17), (0.19, 0.0)]
    m.slab(arch + [(y * 0.76, 0.225 * z / 0.295 + 0.0) for y, z in reversed(arch)], 0.13, (0.265, 0, 0.205), plane="yz", mat="iron", bevel=0.008)
    m.box((0.2, 0.42, 0.045), (0.275, 0, 0.195), mat="iron", bevel=0.01)
    studs(m, [(0.33, y, z) for y, z in ((-0.17, 0.27), (-0.166, 0.36), (-0.115, 0.443), (0, 0.472), (0.115, 0.443), (0.166, 0.36), (0.17, 0.27))], 0.013, "x", "steel_dark")
    # The door, wide open and creaking.
    door = m.part("door", (0.322, 0.215, 0.2))
    door.sways("z", 5, 3.7)
    door.cyl(0.019, 0.27, (0, 0.005, 0.135), mat="steel_dark", seg=8)
    leaf = [(0.02, 0.0), (0.02, 0.17), (0.07, 0.245), (0.19, 0.275), (0.31, 0.245), (0.36, 0.17), (0.36, 0.0)]
    door.slab(leaf, 0.03, (0, 0, 0), (0, 0, 46), plane="yz", mat="iron", bevel=0.006)
    door.slab([(0.19 + (y - 0.19) * 0.76, 0.02 + z * 0.8) for y, z in leaf], 0.042, (0, 0, 0), (0, 0, 46), plane="yz", mat="rust_dark", bevel=0.005)
    way = Matrix.Rotation(math.radians(46), 3, "Z") @ Vector((0, 1, 0))
    for z in (0.05, 0.19):
        door.beam((0, 0, z), way * 0.13 + Vector((0, 0, z)), (0.03, 0.055), mat="steel_dark", bevel=0.004)
    door.coil(way * 0.32 + Vector((0.025, 0.027, 0.09)), way * 0.32 + Vector((0.025, 0.027, 0.17)), 0.016, 4, 0.006, mat="steel", seg=4)
    # Two draught holes over it, which are its eyes, and a heavy brow.
    for s in (-1, 1):
        spot = Vector((0.262, s * 0.105, 0.535))
        n = Vector((0.86, s * 0.28, 0.42)).normalized()
        m.cyl(0.05, 0.05, spot - n * 0.016, axis=n, mat="iron", seg=12)
        lamp(m, spot + n * 0.012, 0.034, n)
        m.beam(spot + n * 0.03 + Vector((0, s * 0.055, 0.052)), spot + n * 0.03 + Vector((0.004, s * -0.065, 0.022)), (0.05, 0.02), mat="iron", bevel=0.004)
    # The hot plate, a rail round it, and the kettle.
    m.lathe([(0, 0.565), (0.235, 0.565), (0.25, 0.578), (0.25, 0.6), (0.24, 0.61), (0, 0.61)], mat="iron", seg=24, bevel=0)
    m.cyl(0.1, 0.012, (0.1, -0.06, 0.612), mat="glow_lava", seg=16, bevel=0)
    kettle = m.part("kettle", (0.1, -0.06, 0.616))
    kettle.sways("x", 2.5, 0.23)
    kettle.lathe([(0, 0), (0.078, 0), (0.092, 0.02), (0.088, 0.055), (0.06, 0.092), (0.036, 0.1), (0, 0.104)], mat="copper", seg=16)
    bead(kettle, 0.014, (0, 0, 0.112), "black", seg=7, rows=4)
    kettle.pipe([(0.07, -0.02, 0.035), (0.115, -0.034, 0.055), (0.128, -0.038, 0.095)], 0.018, mat="copper", seg=7, smooth=2, r2=0.011)
    kettle.pipe([(-0.06, 0.018, 0.075), (-0.05, 0.015, 0.15), (0.0, 0, 0.172), (0.05, -0.015, 0.15), (0.06, -0.018, 0.075)], 0.0085, mat="black", seg=5, smooth=2)
    # The chimney, in bits that nearly fit, and a cowl that turns with the wind.
    m.lathe([(0, 0.0), (0.085, 0.0), (0.09, 0.03), (0.07, 0.045), (0, 0.045)], (-0.12, 0.05, 0.6), mat="iron", seg=14)
    m.cyl(0.062, 0.17, (-0.12, 0.05, 0.71), mat="char", seg=14, bevel=0)
    m.cyl(0.071, 0.03, (-0.12, 0.05, 0.79), mat="iron", seg=14, bevel=0.004)
    m.cyl(0.058, 0.15, (-0.123, 0.052, 0.87), (0, -3, 0), mat="rust_dark", seg=14, bevel=0)
    m.cyl(0.068, 0.028, (-0.128, 0.054, 0.945), (0, -3, 0), mat="iron", seg=14, bevel=0.004)
    m.cyl(0.045, 0.012, (-0.128, 0.054, 0.956), mat="glow_lava", seg=12, bevel=0)
    cowl = m.part("cowl", (-0.128, 0.054, 0.955))
    cowl.sways("z", 40, 6.3)
    for a in (60, 180, 300):
        w = math.radians(a)
        cowl.rod((math.cos(w) * 0.052, math.sin(w) * 0.052, -0.01), (math.cos(w) * 0.06, math.sin(w) * 0.06, 0.075), 0.007, mat="steel_dark", seg=5)
    cowl.lathe([(0, 0.055), (0.098, 0.05), (0.1, 0.06), (0.03, 0.108), (0, 0.115)], mat="iron", seg=14)
    cowl.slab([(-0.03, 0.09), (-0.03, 0.15), (-0.12, 0.165), (-0.12, 0.1)], 0.01, plane="xz", mat="iron", bevel=0.003)
    m.joint("muzzle", (0.36, 0, 0.33))


@model("foe_ember_bat")
def ember_bat(m):
    # An iron bat with a fire in it. It has to fly with its mouth open, or it would cook.
    body = m.part("body", (-0.03, 0, 0.52), (0, -14, 0))
    body.sways("y", 5, 1.3)
    skin = Spine([(-0.2, -0.035, 0.018, 0.018), (-0.145, -0.02, 0.05, 0.05), (-0.055, 0.0, 0.08, 0.082), (0.04, 0.015, 0.102, 0.105), (0.115, 0.03, 0.078, 0.082)])
    skin.fill(body, "char", 14, 2)
    # Iron ribs round it, with the glow between them.
    for t in (1.35, 1.95, 2.55, 3.15):
        skin.strap(body, t, 0.01, "char", 0.001, count=14)
    for t in (2.25, 2.85):
        skin.strap(body, t, 0.008, "glow_lava", -0.001, 238, 302, 5)
    for i in range(5):      # Fur along its back, or wire wool.
        for y in (-0.03, 0.03):
            t = 3.4 - i * 0.55
            shingle(body, skin.spot(t, 90 + y * 700, 0.0), (-1, y * 6, 0.35), (0, 0, 1), 0.05, 0.1, 0.012, "iron" if (i + (y > 0)) % 2 else "char")

    head = body.part("head", (0.15, 0, 0.06), (0, 14, 0))
    head.sways("z", 7, 2.9)
    head.ball(0.105, (0.015, 0, 0.02), mat="char", squash=(1, 0.98, 0.92), seg=16)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.03, 0.07, 0.085), (0.06, 0.08, 0.06), (0.112, 0.045, 0.035), (0.13, 0.03, 0.01), (0.0, 0.04, 0.12), (0.075, 0.03, 0.095))], mat="iron", bevel=0.007)
    # A squashed nose.
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.1, 0.034, 0.045), (0.145, 0.03, 0.02), (0.142, 0.022, -0.002), (0.1, 0.02, 0.0), (0.12, 0.014, 0.065))], mat="iron", bevel=0.005)
    both(lambda s: bead(head, 0.0085, (0.146, s * 0.012, 0.018), "black", seg=6, rows=4))
    # The mouth, as wide as its head, and what's in it.
    head.ball(0.075, (0.055, 0, -0.03), mat="glow_lava", squash=(0.95, 0.92, 0.7), seg=12)
    for s in (-1, 1):
        head.cyl(0.024, 0.022, (0.035, s * 0.085, -0.02), axis="y", mat="iron", seg=10, bevel=0)
        head.hull([(x, s * y, z) for x, y, z in ((0.06, 0.06, 0.05), (0.13, 0.03, 0.02), (0.06, 0.088, 0.04), (0.125, 0.062, 0.012), (0.06, 0.07, 0.0), (0.12, 0.05, -0.006))], mat="iron", bevel=0.004)
        lamp(head, (0.088, s * 0.062, 0.067), 0.021, (0.82, s * 0.5, 0.25), rim="char")
        for x, y, long in ((0.128, 0.034, 0.05), (0.112, 0.055, 0.03), (0.135, 0.012, 0.024)):
            head.cyl(0.011, long, (x, s * y, -long / 2 + 0.002), axis="-z", mat="bone", r2=0.001, seg=5, bevel=0)
        # Ears like coal scuttles.
        ear = head.part("ear_" + ("left" if s > 0 else "right"), (-0.012, s * 0.055, 0.085), (s * -24, -6, s * 14))
        ear.sways("x", 7, 0.7, 0.0 if s > 0 else 0.35)
        ear.hull([(-0.022, -0.045, -0.02), (-0.022, 0.05, -0.02), (0.02, -0.04, -0.02), (0.02, 0.045, -0.02), (-0.02, -0.05, 0.06), (-0.02, 0.055, 0.06), (0.004, -0.045, 0.06), (0.004, 0.05, 0.06), (-0.014, 0.012, 0.165), (-0.002, 0.012, 0.155)], mat="char", bevel=0.005)
        ear.hull([(0.014, -0.028, 0.0), (0.014, 0.032, 0.0), (0.012, -0.032, 0.055), (0.012, 0.036, 0.055), (0.004, 0.011, 0.128), (-0.01, -0.02, 0.0), (-0.01, 0.02, 0.05)], mat="leather", bevel=0)
    jaw = head.part("jaw", (0.03, 0, -0.045), (0, 27, 0))
    jaw.sways("y", 5, 0.9)
    jaw.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.02, 0.07, 0.01), (-0.01, 0.06, -0.034), (0.06, 0.05, -0.036), (0.108, 0.032, -0.014), (0.108, 0.034, 0.006), (0.04, 0.07, 0.008))], mat="iron", bevel=0.006)
    for s in (-1, 1):
        for x, y, long in ((0.098, 0.026, 0.04), (0.075, 0.044, 0.024), (0.102, 0.008, 0.02)):
            jaw.cyl(0.0095, long, (x, s * y, long / 2), mat="bone", r2=0.001, seg=5, bevel=0)
    fire = head.part("fire", (0.075, 0, -0.045))
    fire.sways("y", 11, 0.41)
    bead(fire, 0.046, (0.035, 0, 0.006), "glow_amber", (1.1, 1.1, 0.8), seg=9, rows=6)
    for y, z, dy, dz, long, r in ((0, 0.02, 0, 0.35, 0.15, 0.034), (0.032, 0.012, 0.5, 0.3, 0.11, 0.027), (-0.032, 0.012, -0.5, 0.35, 0.12, 0.027), (0.018, -0.012, 0.25, -0.15, 0.1, 0.024), (-0.02, -0.012, -0.3, -0.12, 0.09, 0.024)):
        root = Vector((0.035, y, z))
        tongue(fire, root, root + Vector((1, dy, dz)).normalized() * long, r, "glow_orange", 6, 0.4)
    m.joint("muzzle", (0.17, 0, -0.03), on=head)

    def wing(s):
        side = "left" if s > 0 else "right"
        # Points on it are (back, out, up), with the shoulder at 0.
        near = body.part("wing_" + side, (0.05, s * 0.075, 0.05), (s * 24, 14, 0))
        near.sways("x", 17 * s, 0.62)
        elbow = Vector((0.035, s * 0.15, 0.03))
        far = near.part("hand_" + side, elbow, (s * -14, 0, 0))
        far.sways("x", 15 * s, 0.62, 0.86)

        def at(x, y, z=0.0):
            return Vector((x, s * y, z))

        def skinned(p, a, b, sag, columns=4, rows=4):
            # Leather between two bones, each a list of points from its root, scalloped at the edge.
            grid = []
            for i in range(rows + 1):
                f = i / rows
                line = []
                for q in (a, b):
                    t = f * (len(q) - 1)
                    k = min(int(t), len(q) - 2)
                    line.append(q[k].lerp(q[k + 1], t - k))
                cells = []
                for j in range(columns + 1):
                    g = j / columns
                    dip = math.sin(math.pi * g)
                    spot = line[0].lerp(line[1], g)
                    root = a[0].lerp(b[0], g)
                    cells.append(spot + (root - spot) * dip * sag * f * f + Vector((0, 0, dip * 0.016)))
                grid.append(cells)
            for each in (grid if s < 0 else [r[::-1] for r in grid],):
                sheet(p, each, 0.007, "leather", 0)
        near.limb((0, 0, 0), elbow, 0.024, "iron", r2=0.018, seg=8)
        near.ball(0.036, mat="iron", seg=9)
        far.ball(0.026, mat="iron", seg=8)
        wrist = at(0.06, 0.1, 0.015)
        far.limb((0, 0, 0), wrist, 0.018, "iron", r2=0.014, seg=7)
        far.ball(0.02, wrist, mat="iron", seg=8)
        far.cyl(0.011, 0.065, wrist + at(0.03, 0.012, 0.018), axis=at(0.8, 0.3, 0.5), mat="bone", r2=0.001, seg=6, bevel=0)
        # Three fingers from the wrist, and the leather between them.
        tips = ((at(0.05, 0.22, 0.025), at(-0.07, 0.335, -0.005)), (at(-0.06, 0.19, 0.02), at(-0.235, 0.23, -0.02)), (at(-0.1, 0.1, 0.015), at(-0.275, 0.085, -0.025)))
        bones = [[wrist, *t] for t in tips]
        for bone in bones:
            far.pipe(bone, 0.011, mat="iron", seg=5, smooth=2, r2=0.005)
        skinned(far, bones[0], bones[1], 0.24)
        skinned(far, bones[1], bones[2], 0.2)
        inner = [at(0, 0, 0), at(-0.11, 0.0, 0.0), at(-0.255, -0.012, -0.025)]
        far.pipe(inner, 0.01, mat="iron", seg=5, smooth=2, r2=0.005)
        skinned(far, bones[2], inner, 0.2)
        skinned(near, [elbow + v for v in inner], [at(-0.02, 0.0, -0.01), at(-0.12, -0.012, -0.045), at(-0.215, -0.04, -0.085)], 0.2)
    both(wing)
    for s in (-1, 1):
        # Its feet, that it holds on to the ceiling with.
        foot = body.part("foot_" + ("left" if s > 0 else "right"), (-0.105, s * 0.038, -0.06), (0, 24, 0))
        foot.sways("y", 9, 0.95, 0.0 if s > 0 else 0.3)
        foot.limb((0, 0, 0.02), (-0.01, 0, -0.05), 0.017, "iron", r2=0.012, seg=7)
        for y in (-0.018, 0, 0.018):
            foot.pipe([(-0.01, y * 0.4, -0.055), (0.018, y, -0.075), (0.022, y * 1.2, -0.105)], 0.0085, mat="steel_dark", seg=5, smooth=2, r2=0.002)
    # A scrap of leather for a tail.
    sheet(body, [[(-0.12, y, -0.025 - abs(y) * 0.2) for y in (0.05, 0.02, -0.02, -0.05)], [(-0.21, y * 1.2, -0.05) for y in (0.05, 0.02, -0.02, -0.05)], [(-0.27 + abs(y) * 0.8, y * 1.1, -0.065) for y in (0.05, 0.012, -0.012, -0.05)]], 0.008, "leather", 0)


@model("foe_slag_beetle")
def slag_beetle(m):
    # A beetle that grew its shell out of what the volcano threw away.
    at = Vector((-0.07, 0, 0.23))
    body = m.part("body", at)
    body.bobs(0.012)
    size = Vector((0.325, 0.262, 0.215))
    body._shaped([(0, -0.02)] + [(math.cos(math.pi / 2 * i / 5), math.sin(math.pi / 2 * i / 5)) for i in range(5)] + [(0, 1)], 20, (0, 0, 0), (0, 0, 0), "glow_lava", size)
    body._shaped([(0, -0.1), (0.62, -0.1), (0.9, -0.06), (1.02, -0.012), (1.02, 0.012), (0, 0.012)], 18, (0, 0, 0), (0, 0, 0), "char", (size.x, size.y, 1))

    def out(way, up):
        return Vector((way.x * (size.x + up), way.y * (size.y + up), max(way.z, -0.02) * (size.z + up)))
    luck = random.Random(12)
    ways = spread(25, 0.02, luck, 0.1)
    peaks = {i: luck.uniform(0.055, 0.1) for i in range(1, 25) if i % 3 != 0}
    crust(body, ways, out, 0.034, ("basalt", "char", "basalt", "basalt"), luck, -0.02, 0.026, peaks, (((0, 0, 1), 0.02),), 0.005)
    # A rim of thick slabs, like a tortoise's.
    for i in range(12):
        a = 15 + 30 * i
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        if a < 30 or a > 330:
            continue
        spot = Vector((c * (size.x + 0.012), d * (size.y + 0.012), 0.004))
        body.box((0.075, 0.13, 0.05), spot, (0, 18, math.degrees(math.atan2(d * size.x, c * size.y))), mat="basalt" if i % 2 else "char", taper=(0.7, 0.86), bevel=0.008)

    # The head, under a hood of the same rock.
    head = body.part("head", (0.305, 0, -0.01))
    head.sways("y", 4, 2.7)
    bead(head, 0.1, (0.012, 0, 0.004), "glow_lava", (0.9, 1.12, 0.74), seg=12, rows=7)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.02, 0.13, -0.02), (-0.03, 0.12, 0.075), (0.0, 0.05, 0.125), (0.09, 0.05, 0.082), (0.09, 0.095, 0.035), (0.05, 0.128, -0.015), (0.03, 0.12, 0.06))], mat="basalt", bevel=0.009)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.07, 0.05, 0.03), (0.13, 0.045, 0.02), (0.14, 0.03, -0.035), (0.08, 0.06, -0.045), (0.075, 0.045, 0.045))], mat="char", bevel=0.007)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.02, 0.09, -0.03), (0.09, 0.07, -0.05), (0.02, 0.08, -0.085), (0.1, 0.045, -0.075))], mat="char", bevel=0.006)
    # A horn, broken off short.
    head.hull([(0.07, 0.034, 0.06), (0.07, -0.034, 0.06), (0.11, 0.0, 0.03), (0.03, 0.0, 0.1), (0.125, 0.02, 0.15), (0.125, -0.016, 0.158), (0.142, 0.0, 0.135)], mat="basalt", bevel=0.005)
    head.hull([(0.118, 0.014, 0.146), (0.118, -0.012, 0.15), (0.137, 0.0, 0.134), (0.128, 0.0, 0.157), (0.132, 0.012, 0.146), (0.133, -0.008, 0.15)], mat="glow_lava", bevel=0)
    m.joint("muzzle", (0.17, 0, -0.02), on=head)
    for s in (-1, 1):
        lamp(head, (0.102, s * 0.074, 0.034), 0.027, (0.8, s * 0.55, 0.22), rim="char")
        jaw = head.part("jaw_" + ("left" if s > 0 else "right"), (0.09, s * 0.05, -0.045))
        jaw.sways("z", 10 * s, 1.2)
        sweep(jaw, [(0, 0, 0, 0.026), (0.06, s * 0.035, -0.008, 0.028, 0.024), (0.115, s * 0.018, -0.01, 0.018, 0.017), (0.14, s * -0.028, -0.01, 0.003)], "iron", seg=7, smooth=2, square=2.5)
        for x, y in ((0.078, 0.012), (0.104, 0.0)):
            jaw.cyl(0.011, 0.034, (x, s * y, -0.008), axis=(0.1, -s, 0), mat="iron", r2=0.001, seg=5, bevel=0)
        feeler = head.part("feeler_" + ("left" if s > 0 else "right"), (0.08, s * 0.045, 0.07))
        feeler.sways("y", 8, 1.0, 0.0 if s > 0 else 0.4)
        feeler.pipe([(0, 0, 0), (0.05, s * 0.035, 0.05), (0.075, s * 0.095, 0.055)], 0.0085, mat="iron", seg=5, smooth=2)
        bead(feeler, 0.018, (0.075, s * 0.098, 0.055), "glow_lava", seg=7, rows=4)
        for i, angle in enumerate((52, 92, 132)):
            # Legs like fence posts: stone down to the ankle, and iron claws.
            side = "%d%s" % (i, "l" if s > 0 else "r")
            hip = body.part("hip_" + side, ((0.15, -0.02, -0.18)[i], s * 0.15, -0.045), (0, 0, s * angle))
            hip.beam((0, 0, 0), (0.135, 0, 0.05), (0.075, 0.065), mat="char", bevel=0.01)
            hip.hull([(x, y * k, z) for k in (-1, 1) for x, y, z in ((0.06, 0.034, 0.045), (0.15, 0.03, 0.09), (0.165, 0.026, 0.05), (0.07, 0.04, 0.02), (0.1, 0.012, 0.1))], mat="basalt", bevel=0.006)
            knee = hip.part("knee_" + side, (0.14, 0, 0.045))
            knee.cyl(0.04, 0.092, axis="y", mat="iron", seg=10, bevel=0)
            foot_down = -(0.23 - 0.045 + 0.045)
            knee.hull([(x, y * k, z) for k in (-1, 1) for x, y, z in ((-0.036, 0.034, 0.01), (0.04, 0.034, 0.028), (0.062, 0.042, -0.04), (-0.034, 0.042, -0.05), (0.05, 0.026, -0.128), (-0.012, 0.026, -0.13))], mat="basalt", bevel=0.007)
            knee.beam((0.018, 0, -0.1), (0.028, 0, -0.165), (0.042, 0.042), mat="glow_lava", bevel=0)
            knee.hull([(x, y * k, z) for k in (-1, 1) for x, y, z in ((-0.022, 0.034, -0.145), (0.068, 0.034, -0.14), (0.078, 0.044, foot_down + 0.012), (-0.03, 0.044, foot_down + 0.012), (0.07, 0.04, foot_down), (-0.024, 0.04, foot_down))], mat="char", bevel=0.007)
            for y in (-0.026, 0.026):
                knee.cyl(0.017, 0.06, (0.098, y, foot_down + 0.02), axis=(1, y * 5, -0.28), mat="iron", r2=0.002, seg=5, bevel=0)
            scuttle(hip, knee, s * angle, 0.5 * ((i + (s > 0)) % 2), 13, 12, -4)
    # Smoke holes at the back, where it's hottest.
    for y in (-0.07, 0.07):
        body.tube(0.026, 0.07, 0.008, (-0.33, y, 0.055), axis=(-1, y * 3, 0.5), mat="iron", seg=9, inside="glow_lava")


@model("foe_magma_mortar")
def magma_mortar(m):
    # A cooking pot on tracks. It throws the soup.
    def side(s):
        crawler(m, s, 0.31, (-0.29, 0.1), (0.26, 0.1), 0.18, 3, 0.12, hub="iron")
        m.box((0.6, 0.2, 0.028), (-0.02, s * 0.31, 0.306), mat="iron", bevel=0.007)
        m.box((0.1, 0.2, 0.026), (0.315, s * 0.31, 0.281), (0, 32, 0), mat="iron", bevel=0.006)
        studs(m, row((-0.29, s * 0.385, 0.32), (0.25, s * 0.385, 0.32), 4), 0.013, "z", "steel_dark")
        # The cheek that holds the pot, with a lamp on it.
        m.slab([(-0.2, 0.0), (0.18, 0.0), (0.09, 0.2), (0.045, 0.25), (-0.05, 0.25), (-0.1, 0.2)], 0.05, (0.0, s * 0.268, 0.3), plane="xz", mat="iron", bevel=0.009)
        m.slab([(-0.13, 0.03), (0.115, 0.03), (0.06, 0.13), (-0.07, 0.13)], 0.014, (0.0, s * 0.294, 0.3), plane="xz", mat="rust_dark", bevel=0.004)
        studs(m, [(x, s * 0.293, z) for x, z in ((-0.165, 0.325), (0.145, 0.325), (-0.08, 0.5), (0.075, 0.5))], 0.013, "y" if s > 0 else "-y", "steel_dark")
        m.cyl(0.06, 0.03, (0.0, s * 0.3, 0.49), axis="y", mat="steel_dark", seg=14)
        m.cyl(0.028, 0.03, (0.0, s * 0.318, 0.49), axis="y", mat="steel", seg=6, bevel=0)
        lamp(m, (-0.005, s * 0.3, 0.385), 0.032, "y" if s > 0 else "-y")
        lamp(m, (0.345, s * 0.1, 0.25), 0.032, (0.95, 0, 0.3))
    both(side)
    m.box((0.6, 0.44, 0.2), (-0.02, 0, 0.21), mat="char")
    m.hull([(x, y, z) for y in (-0.215, 0.215) for x, z in ((0.22, 0.34), (0.3, 0.33), (0.355, 0.2), (0.3, 0.1), (0.22, 0.1))], mat="iron", bevel=0.01)
    studs(m, [(0.332, y, 0.285) for y in (-0.18, 0, 0.18)] + [(0.332, y, 0.155) for y in (-0.18, -0.06, 0.06, 0.18)], 0.014, (0.95, 0, 0.3), "steel_dark")
    m.box((0.02, 0.1, 0.04), (0.348, 0, 0.225), (0, -20, 0), mat="rust_dark", bevel=0.004)
    # A coal bunker behind, that keeps the pot hot.
    m.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.42, 0.2, 0.2), (-0.44, 0.21, 0.44), (-0.2, 0.21, 0.5), (-0.2, 0.2, 0.2))], mat="iron", bevel=0.012)
    m.box((0.03, 0.44, 0.05), (-0.43, 0, 0.42), mat="rust_dark", bevel=0.006)
    m.box((0.02, 0.2, 0.13), (-0.437, 0, 0.3), (0, 5, 0), mat="dark", bevel=0)
    for y in (-0.066, 0.0, 0.066):
        m.box((0.018, 0.034, 0.1), (-0.442, y, 0.3), (0, 5, 0), mat="glow_lava", bevel=0)
    m.box((0.02, 0.24, 0.02), (-0.45, 0, 0.36), mat="iron", bevel=0.004)
    m.box((0.02, 0.24, 0.02), (-0.447, 0, 0.236), mat="iron", bevel=0.004)
    luck = random.Random(3)
    for i in range(13):
        x, y = luck.uniform(-0.4, -0.25), luck.uniform(-0.16, 0.16)
        bead(m, luck.uniform(0.035, 0.05), (x, y, 0.46 + (x + 0.42) * 0.22), "coal", (1, 0.9, 0.8), (i * 40, i * 25, 0), seg=6, rows=4)

    pot = m.part("pot", (0.0, 0, 0.49), (0, 36, 0))
    pot.sways("y", 1.6, 2.6)
    pot.cyl(0.036, 0.56, axis="y", mat="steel_dark", seg=10, bevel=0)
    pot.lathe([(0, -0.2), (0.09, -0.195), (0.16, -0.16), (0.205, -0.1), (0.225, -0.02), (0.222, 0.06), (0.2, 0.14), (0.198, 0.175), (0.235, 0.2), (0.25, 0.225), (0.25, 0.27), (0.236, 0.29), (0.205, 0.29), (0.198, 0.27)], mat="char", seg=26)
    pot.lathe([(0.2, 0.275), (0.196, 0.2), (0, 0.2)], mat="dark", seg=26)
    for z, r in ((-0.075, 0.214), (0.085, 0.215)):
        pot.lathe([(r - 0.02, -0.022), (r + 0.014, -0.018), (r + 0.014, 0.018), (r - 0.02, 0.022)], (0, 0, z), mat="iron", seg=26)
        for (x, y, _), a in ring_of(8, r + 0.012, 22):
            studs(pot, [(x, y, z)], 0.013, (x, y, 0), "steel_dark")
    for a in (150, 180, 210):      # Three stubby feet, from when it stood in a kitchen.
        w = math.radians(a)
        pot.cyl(0.03, 0.07, (math.cos(w) * 0.12, math.sin(w) * 0.12, -0.2), axis="-z", mat="iron", r2=0.02, seg=8, bevel=0)
    # The lava: a skin that breaks up as it turns over.
    pot.lathe([(0.2, 0.235), (0.13, 0.248), (0, 0.25)], mat="glow_lava", seg=22)
    stir = pot.part("stir", (0, 0, 0.247))
    stir.spins("z", 0.05)
    for a, b, inner, outer in ((4, 58, 0.115, 0.19), (66, 98, 0.135, 0.186), (150, 196, 0.105, 0.19), (204, 262, 0.128, 0.188), (270, 296, 0.098, 0.18)):
        # Black crust, round the edge where it's cooler.
        spots = [(b, inner * 1.1), ((a + b) / 2, inner), (a, inner * 1.16), (a + 2, outer), ((a + b) / 2, outer * 1.01), (b - 2, outer)]
        stir.hull([(math.cos(math.radians(k)) * r, math.sin(math.radians(k)) * r, z) for k, r in spots for z in (-0.02, 0.008)] + [(math.cos(math.radians((a + b) / 2)) * 0.155, math.sin(math.radians((a + b) / 2)) * 0.155, 0.02)], mat="basalt", bevel=0.005)
    # Brighter streaks where it's hottest, and bubbles.
    for line in (((-0.09, -0.05), (-0.045, -0.02), (-0.02, 0.03), (0.035, 0.035), (0.06, 0.075), (0.1, 0.07)), ((-0.05, 0.08), (-0.015, 0.085), (0.015, 0.11)), ((0.0, -0.045), (0.045, -0.03), (0.09, -0.05)), ((-0.07, -0.1), (-0.03, -0.085))):
        stir.pipe([(x, y, 0.0) for x, y in line], 0.014, mat="glow_amber", seg=5, smooth=2, r2=0.005)
    stir.dome(0.03, (0.03, -0.128, -0.006), mat="glow_orange", seg=9)
    stir.dome(0.02, (-0.075, 0.055, -0.004), mat="glow_orange", seg=8)
    # What boiled over, down its front in one sheet.
    path = [Vector(p) for p in ((0.19, 0.25), (0.205, 0.292), (0.232, 0.302), (0.257, 0.288), (0.262, 0.23), (0.236, 0.192), (0.214, 0.166), (0.23, 0.085), (0.24, 0.0), (0.225, -0.08))]
    longs = [0.0]
    for p, q in zip(path, path[1:]):
        longs.append(longs[-1] + (q - p).length)

    def down(far):
        k = max(i for i in range(len(path) - 1) if longs[i] <= far)
        return path[k].lerp(path[k + 1], min(1.0, (far - longs[k]) / (longs[k + 1] - longs[k])))
    ends = (0.13, 0.17, 0.33, 0.36, 0.23, 0.2, 0.27, 0.29, 0.17, 0.13)
    rows = [[], [], [], [], [], [], [], [], []]
    for k, far in enumerate(ends):
        w = math.radians(-34 + 6.8 * k)
        for i, one in enumerate(rows):
            p = down(far * (i / 8) ** 0.9)
            one.append((math.cos(w) * p.x, math.sin(w) * p.x, p.y))
    sheet(pot, rows, 0.018, "glow_lava", 0)
    for k in (3, 7):
        w = math.radians(-34 + 6.8 * k - 2)
        p = down(ends[k] - 0.01)
        bead(pot, 0.024, (math.cos(w) * p.x, math.sin(w) * p.x, p.y), "glow_lava", (0.8, 1, 1.3), seg=7, rows=5)
    m.joint("muzzle", (0, 0, 0.36), on=pot)
    # A ladle, on a hook.
    m.rod((-0.3, -0.235, 0.47), (-0.17, -0.25, 0.345), 0.011, mat="steel", seg=6)
    m.dome(0.042, (-0.155, -0.262, 0.345), (90, 0, 0), mat="steel", seg=10)
    m.box((0.03, 0.05, 0.03), (-0.28, -0.22, 0.45), mat="iron", bevel=0.004)


@model("foe_the_smelter")
def the_smelter(m):
    # A blast furnace that got up and went. It's cracked all over, and not one of the cracks has cooled.
    at = Vector((-0.09, 0, 0.6))
    body = m.part("body", at)
    body.bobs(0.024)
    skin = Spine([(-0.45, -0.05, 0.12, 0.12), (-0.38, -0.02, 0.215, 0.2), (-0.2, 0.03, 0.275, 0.25), (0.0, 0.055, 0.31, 0.285), (0.18, 0.06, 0.3, 0.285), (0.31, 0.02, 0.22, 0.23)])
    skin.fill(body, "glow_lava", 18, 2)

    def out(way, up):
        # The whole of a ball, wrapped round its body.
        t = 2.5 + 2.62 * max(-1.0, min(1.0, way.x * 1.02))
        return skin.spot(max(0.02, min(4.98, t)), math.degrees(math.atan2(way.z, way.y)), up)
    luck = random.Random(21)
    ways = [w for w in spread(44, -1.0, luck, 0.08) if w.z > -0.2]
    peaks = {i: luck.uniform(0.03, 0.05) for i in range(0, len(ways), 3)}
    crust(body, ways, out, 0.026, ("basalt", "char", "basalt", "iron"), luck, -0.012, 0.03, peaks, (((0, 0, 1), -0.2),), 0.005)
    # Iron underneath, in riveted bands.
    for t0, t1, mat in ((0.3, 1.45, "iron"), (1.35, 2.55, "char"), (2.45, 3.6, "iron"), (3.5, 4.7, "char")):
        flare(body, skin, t0, t1, 186, 354, mat, 0.024, 0.012, 0.016, 2, 9, 0)
        for a in (192, 214, 326, 348):
            spot = skin.spot(t0 + 0.12, a, 0.022)
            studs(body, [spot], 0.014, skin.spot(t0 + 0.12, a, 0.1) - spot, "steel_dark")
    # Chimneys, down its back like a dragon's.
    for i, (t, a, high, r) in enumerate(((3.95, 90, 0.16, 0.044), (3.35, 66, 0.23, 0.046), (3.2, 114, 0.21, 0.048), (2.6, 90, 0.27, 0.053), (2.05, 64, 0.24, 0.047), (1.95, 116, 0.22, 0.045), (1.35, 90, 0.21, 0.046), (0.75, 74, 0.14, 0.038), (0.75, 108, 0.155, 0.038))):
        root = skin.spot(t, a, -0.02)
        way = ((skin.spot(t, a, 0.1) - root).normalized() + Vector((-0.28, 0, 0.8))).normalized()
        far = high + 0.02
        body.cyl(r * 1.35, 0.06, root + way * 0.05, axis=way, mat="iron", r2=r * 1.15, seg=10, bevel=0)
        body.cyl(r, far, root + way * far / 2, axis=way, mat="char" if i % 2 else "rust_dark", r2=r * 0.86, seg=10, bevel=0)
        body.cyl(r * 1.12, 0.02, root + way * far * 0.6, axis=way, mat="iron", seg=10, bevel=0)
        body.lathe([(r * 0.8, -0.03), (r * 1.18, -0.022), (r * 1.18, 0.012), (r * 0.84, 0.012), (r * 0.8, 0.0)], root + way * far, axis=way, mat="iron", seg=10)
        body.dome(r * 0.84, root + way * (far - 0.002), axis=way, mat="glow_lava", squash=(1, 1, 0.6), seg=8)
        if i in (2, 3):
            fire = body.part("fire_%d" % i, root + way * far)
            fire.sways("y", 12, 0.55 + 0.07 * i, 0.2 * i)
            tongue(fire, (0, 0, -0.005), Vector((-0.02, 0, 0)) + way * r * 1.7, r * 0.55, "glow_orange", 6)
    # The hatch at the back, with a wheel to shut it.
    body.cyl(0.115, 0.05, (-0.475, 0, -0.045), axis="-x", mat="iron", seg=16, bevel=0.008)
    studs(body, [(-0.502, y, z - 0.045) for (y, z, _), a in ring_of(8, 0.093, 22)], 0.013, "-x", "steel_dark")
    body.cyl(0.02, 0.06, (-0.52, 0, -0.045), axis="-x", mat="steel_dark", seg=8, bevel=0)
    body.ring(0.056, 0.011, (-0.54, 0, -0.045), axis="x", mat="red", seg=14, sides=5)
    for a in (30, 150, 270):
        w = math.radians(a)
        body.rod((-0.54, 0, -0.045), (-0.54, math.cos(w) * 0.055, math.sin(w) * 0.055 - 0.045), 0.008, mat="red", seg=5)

    # Its head hangs low, and most of it is a furnace door.
    head = body.part("head", (0.3, 0, -0.02))
    head.sways("y", 3, 3.1)
    head.cyl(0.19, 0.14, (-0.02, 0, 0.0), axis="x", mat="char", seg=14, bevel=0)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.0, 0.2, 0.0), (0.0, 0.19, 0.12), (0.02, 0.1, 0.2), (0.12, 0.215, 0.02), (0.12, 0.2, 0.13), (0.15, 0.1, 0.2), (0.1, 0.16, 0.0))], mat="char", bevel=0.012)
    both(lambda s: head.hull([(x, s * y, z) for x, y, z in ((0.0, 0.165, 0.04), (0.0, 0.215, 0.04), (0.0, 0.165, -0.15), (0.0, 0.205, -0.15), (0.2, 0.17, 0.04), (0.2, 0.22, 0.04), (0.17, 0.17, -0.09), (0.17, 0.215, -0.09))], mat="iron", bevel=0.007))
    # The fire in there.
    head.box((0.02, 0.33, 0.24), (0.055, 0, -0.045), mat="glow_lava", bevel=0)
    for i, (x, y, r, high, mat, by) in enumerate(((0.09, -0.085, 0.062, 0.19, "glow_orange", 9), (0.09, 0.085, 0.062, 0.2, "glow_orange", -9), (0.09, 0.0, 0.07, 0.2, "glow_orange", 7), (0.15, -0.045, 0.043, 0.15, "glow_amber", 12), (0.15, 0.05, 0.045, 0.14, "glow_amber", -12))):
        flame = head.part("flame_%d" % i, (x, y, -0.13))
        flame.sways("x", by, 0.45 + 0.08 * i, 0.23 * i)
        tongue(flame, (0, 0, 0), (0.035, 0, high), r, mat, 7)
    # The arch over it, bolted on, with teeth.
    arch = [(-0.225, -0.05), (-0.225, 0.05), (-0.165, 0.125), (0.0, 0.15), (0.165, 0.125), (0.225, 0.05), (0.225, -0.05)]
    head.slab(arch + [(y * 0.78, z - 0.052 if abs(y) < 0.2 else z - (0.02 if z > 0 else 0)) for y, z in reversed(arch)], 0.09, (0.215, 0, 0.0), plane="yz", mat="iron", bevel=0.009)
    studs(head, [(0.26, y, z) for y, z in ((-0.198, -0.01), (-0.19, 0.055), (-0.085, 0.112), (0.0, 0.124), (0.085, 0.112), (0.19, 0.055), (0.198, -0.01))], 0.0145, "x", "steel")
    for y, long in ((-0.145, 0.095), (-0.09, 0.065), (-0.032, 0.085), (0.032, 0.065), (0.09, 0.085), (0.145, 0.1)):
        z = 0.1 - abs(y) * 0.33
        head.hull([(0.23, y - 0.027, z), (0.23, y + 0.027, z), (0.268, y - 0.024, z), (0.268, y + 0.024, z), (0.265, y, z - long)], mat="steel", bevel=0)
    # Rock over its brow, and two small eyes under that.
    for points, mat in ((((0.02, -0.21, 0.13), (0.02, -0.02, 0.21), (0.2, -0.02, 0.17), (0.24, -0.12, 0.13), (0.16, -0.23, 0.09), (0.05, -0.11, 0.25), (0.14, -0.1, 0.225)), "basalt"), (((0.02, 0.21, 0.13), (0.02, 0.015, 0.21), (0.21, 0.015, 0.17), (0.24, 0.12, 0.135), (0.15, 0.23, 0.09), (0.07, 0.12, 0.26), (0.15, 0.09, 0.22)), "basalt")):
        head.hull(points, mat=mat, bevel=0.009)
    head.hull([(0.02, y, z) for y, z in ((-0.03, 0.15), (0.03, 0.15), (0.0, 0.215))] + [(0.215, y, z) for y, z in ((-0.02, 0.13), (0.02, 0.13), (0.0, 0.172))], mat="glow_lava", bevel=0)
    for s in (-1, 1):
        lamp(head, (0.228, s * 0.135, 0.143), 0.031, (0.85, s * 0.35, 0.3), rim="char")
        head.hull([(x, s * y, z) for x, y, z in ((0.16, 0.07, 0.165), (0.275, 0.06, 0.15), (0.1, 0.205, 0.08), (0.235, 0.2, 0.15), (0.12, 0.07, 0.2), (0.262, 0.07, 0.178), (0.16, 0.2, 0.215), (0.235, 0.195, 0.212))], mat="iron", bevel=0.006)
    m.joint("muzzle", (0.33, 0, -0.03), on=head)
    # The jaw is the other half of the door. It drops open.
    jaw = head.part("jaw", (0.04, 0, -0.12), (0, 13, 0))
    jaw.sways("y", 5, 2.3)
    jaw.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.03, 0.205, 0.0), (-0.02, 0.18, -0.07), (0.2, 0.19, -0.075), (0.27, 0.13, -0.05), (0.285, 0.15, 0.0), (0.2, 0.215, 0.0), (0.12, 0.13, -0.095))], mat="char", bevel=0.01)
    jaw.box((0.24, 0.32, 0.02), (0.11, 0, 0.002), mat="glow_lava", bevel=0)
    jaw.pipe([(-0.02, -0.205, 0.008), (0.19, -0.21, 0.008), (0.272, -0.145, 0.008), (0.285, 0, 0.008), (0.272, 0.145, 0.008), (0.19, 0.21, 0.008), (-0.02, 0.205, 0.008)], 0.021, mat="iron", seg=6, smooth=2)
    for x, y, long in ((0.28, -0.055, 0.055), (0.28, 0.055, 0.06), (0.262, -0.125, 0.085), (0.262, 0.125, 0.085), (0.2, -0.195, 0.055), (0.2, 0.195, 0.055), (0.12, -0.2, 0.045), (0.12, 0.2, 0.045)):
        jaw.cyl(0.021, long, (x, y, long / 2 + 0.014), mat="steel", r2=0.002, seg=5, bevel=0)
    for s in (-1, 1):
        head.cyl(0.055, 0.05, (0.04, s * 0.215, -0.115), axis="y", mat="iron", seg=12)
        head.cyl(0.024, 0.065, (0.04, s * 0.215, -0.115), axis="y", mat="steel", seg=6, bevel=0)
    for x, y, long in ((0.27, 0.02, 0.09), (0.235, -0.16, 0.06)):      # It dribbles.
        jaw.pipe([(x - 0.01, y, 0.02), (x + 0.022, y, 0.012), (x + 0.024, y, -0.03), (x + 0.018, y, -long)], 0.013, mat="glow_lava", seg=6, smooth=2, r2=0.009)
        bead(jaw, 0.015, (x + 0.017, y, -long - 0.004), "glow_lava", (1, 1, 1.3), seg=6, rows=4)

    grown(head, 1.2)

    def leg(front, s):
        name = ("front_" if front else "back_") + ("left" if s > 0 else "right")
        way = "y" if s > 0 else "-y"
        if front:
            hip, knee, foot, a, b = leg_of(body, at, name, (0.1, s * 0.3, 0.6), (0.03, s * 0.375, 0.37), (0.12, s * 0.375, 0.125))
            big = 1.0
        else:
            hip, knee, foot, a, b = leg_of(body, at, name, (-0.4, s * 0.23, 0.58), (-0.31, s * 0.33, 0.36), (-0.43, s * 0.33, 0.125))
            big = 0.92
        # An iron hinge with the heat showing, and rock below it.
        hip.cyl(0.12 * big, 0.09, (0, s * 0.01, 0), axis="y", mat="iron", seg=16, bevel=0.01)
        hip.cyl(0.08 * big, 0.02, (0, s * 0.055, 0), axis=way, mat="glow_lava", seg=14, bevel=0)
        hip.cyl(0.058 * big, 0.04, (0, s * 0.058, 0), axis=way, mat="char", seg=10, bevel=0.006)
        hip.cyl(0.026, 0.02, (0, s * 0.084, 0), axis=way, mat="steel", seg=6, bevel=0)
        hip.beam(a * 0.15, a, (0.1 * big, 0.12 * big), mat="char", bevel=0.012)
        hip.beam(a * 0.42, a * 0.86, (0.135 * big, 0.155 * big), mat="basalt", taper=(0.88, 0.88), bevel=0.012)
        knee.cyl(0.066 * big, 0.155 * big, axis="y", mat="iron", seg=12)
        knee.cyl(0.028, 0.18 * big, axis="y", mat="steel", seg=6, bevel=0)
        knee.rod((0, 0, 0), b * 0.4, 0.045 * big, mat="iron", seg=9)
        knee.rod(b * 0.36, b, 0.062 * big, mat="glow_lava", r2=0.085 * big, seg=9)
        knee.rod((-0.05 if front else 0.05, s * 0.03, -0.03), b * 0.62 + Vector((-0.06 if front else 0.06, s * 0.03, 0)), 0.017, mat="steel", seg=6)
        # Boots of cracked rock, wider at the bottom.
        luck = random.Random(name)
        n = b.normalized()
        for k in range(5):
            w = math.radians(72 * k + 20)
            c, d = math.cos(w), math.sin(w)
            c0, d0, c1, d1 = math.cos(w - 0.6), math.sin(w - 0.6), math.cos(w + 0.6), math.sin(w + 0.6)
            top, low = b * luck.uniform(0.24, 0.36), b * luck.uniform(1.0, 1.1)
            knee.hull([top + Vector((c0, d0, 0)) * 0.082 * big, top + Vector((c1, d1, 0)) * 0.082 * big, low + Vector((c0, d0, 0)) * 0.108 * big, low + Vector((c1, d1, 0)) * 0.108 * big, top + Vector((c, d, 0)) * 0.04, low + Vector((c, d, 0)) * 0.05, (top + low) / 2 + Vector((c, d, 0)) * 0.118 * big], mat="basalt" if k % 2 else "char", bevel=0.007)
        foot.cyl(0.086 * big, 0.05, (0, 0, -0.03), mat="glow_lava", seg=10, bevel=0)
        foot.hull([(x * big, y * k * big, z) for k in (-1, 1) for x, y, z in ((-0.09, 0.07, -0.05), (0.07, 0.085, -0.05), (-0.11, 0.08, -0.125), (0.1, 0.1, -0.125), (0.1, 0.05, -0.065), (-0.05, 0.1, -0.12))], mat="char", bevel=0.01)
        for y in (-0.066, 0, 0.066):
            x = 0.105 - abs(y) * 0.3
            foot.hull([(x * big + dx, y * big + dy, z) for dx, dy, z in ((-0.03, -0.028, -0.07), (-0.03, 0.028, -0.07), (0.02, -0.026, -0.08), (0.02, 0.026, -0.08), (0.055, -0.014, -0.124), (0.055, 0.014, -0.124), (-0.03, -0.03, -0.125), (-0.03, 0.03, -0.125))], mat="iron", bevel=0.005)
        stride(hip, knee, foot, 0.0 if front == (s > 0) else 0.5, by=17, lift=27, fold=-1 if front else 1)
    for front in (True, False):
        both(lambda s: leg(front, s))


@model("foe_snow_golem")
def snow_golem(m):
    # Somebody rolled it across a scrapyard, and everything stuck. Its nose is a traffic cone.
    luck = random.Random(21)
    body = m.part("body", (-0.03, 0, 0.32))
    body.bobs(0.012)
    packed(body, (0, 0, 0.03), (0.225, 0.27, 0.19), luck, seg=18)
    packed(body, (-0.005, 0, 0.26), (0.25, 0.3, 0.21), luck, seg=18)
    # The girder that its arms hang from, and the grating it was built on.
    body.box((0.085, 0.76, 0.02), (0.0, 0, 0.375), mat="rust", bevel=0.004)
    body.box((0.085, 0.76, 0.02), (0.0, 0, 0.295), mat="rust", bevel=0.004)
    body.box((0.026, 0.74, 0.07), (0.0, 0, 0.335), mat="rust_dark", bevel=0)
    grille(body, (0.25, 0.14), 4, (0.222, 0, 0.13), (0, 9, 0), "dark", "rust", "rust_dark")
    studs(body, [(0.236, y, z) for y in (-0.125, 0.125) for z in (0.07, 0.19)], 0.014, "x", "steel")
    # What it picked up on the way.
    body.ring(0.105, 0.042, (-0.19, 0.13, 0.17), axis=(-0.9, 0.5, 0.2), mat="rubber", seg=18, sides=7)
    body.cyl(0.066, 0.05, (-0.19, 0.13, 0.17), axis=(-0.9, 0.5, 0.2), mat="rust", seg=12)
    cog(body, 0.085, 0.03, 9, (-0.16, -0.16, 0.05), "x", "iron")
    body.beam((-0.16, -0.1, 0.36), (-0.3, -0.19, 0.5), (0.03, 0.02), "steel", 0.003)
    body.ring(0.034, 0.012, (-0.315, -0.2, 0.515), axis=(0.5, -0.85, 0), mat="steel", seg=10, sides=5)
    for i, way in enumerate(spread(16, -0.5, luck, 0.3)):      # Gravel, mostly.
        low = i % 3 == 0
        way = way.normalized()
        far = Vector((0.215, 0.26, 0.17)) if low else Vector((0.245, 0.29, 0.2))
        bead(body, luck.uniform(0.012, 0.024), Vector((way.x * far.x, way.y * far.y, way.z * far.z + (0.03 if low else 0.26))), ("char", "rust_dark", "stone")[i % 3], seg=6, rows=4)
    icicles(body, [(0.03, s * y, 0.285) for s in (-1, 1) for y in (0.31, 0.345)] + [(0.2, y, 0.06) for y in (-0.1, -0.05, 0.03, 0.09)], (0.05, 0.11), 0.016, seed=8)

    head = body.part("head", (0.13, 0, 0.46))
    head.sways("z", 6, 3.3)
    packed(head, (0.01, 0, 0.055), (0.15, 0.155, 0.135), luck, seg=16)
    for s in (-1, 1):
        lamp(head, (0.13, s * 0.064, 0.085), 0.032, (1, s * 0.22, 0.05), rim="rust_dark")
        head.box((0.05, 0.1, 0.03), (0.125, s * 0.066, 0.137), (s * 20, 12, s * 12), "rust", 0.005)
    nose = (0.12, 0, 0.03)
    head.box((0.024, 0.1, 0.1), nose, mat="orange", bevel=0.005)
    head.lathe([(0, 0), (0.04, 0), (0.031, 0.06), (0, 0.06)], nose, axis="x", mat="orange", seg=12)
    head.lathe([(0, 0), (0.0315, 0), (0.0235, 0.05), (0, 0.05)], (nose[0] + 0.058, 0, nose[2]), axis="x", mat="white", seg=12)
    head.lathe([(0, 0), (0.024, 0), (0.011, 0.085), (0, 0.088)], (nose[0] + 0.106, 0, nose[2]), axis="x", mat="orange", seg=12)
    icicles(head, [(0.1, y, -0.045) for y in (-0.06, -0.025, 0.02, 0.065)], (0.03, 0.07), 0.012, seed=4)

    def side(s):
        name = "left" if s > 0 else "right"
        arm = body.part("arm_" + name, (0.0, s * 0.345, 0.325))
        arm.swings("y", 13, 0.5 if s > 0 else 0.0)
        packed(arm, (0, s * 0.01, 0.02), (0.125, 0.105, 0.12), luck, seg=12)
        arm.beam((0, s * 0.01, 0), (0.04, s * 0.03, -0.18), (0.05, 0.05), "rust_dark", 0.005)
        fore = arm.part("fore_" + name, (0.04, s * 0.03, -0.17))
        fore.sways("y", 4, 2.1, 0.0 if s > 0 else 0.5)
        fore.cyl(0.045, 0.1, axis="y", mat="rust", seg=12)
        fore.cyl(0.02, 0.115, axis="y", mat="steel", seg=6, bevel=0)
        fore.beam((0, 0, 0), (0.16, 0, -0.06), (0.05, 0.05), "rust_dark", 0.005)
        # A fist you could lose a car in.
        packed(fore, (0.14, 0, -0.055), (0.15, 0.115, 0.12), luck, seg=14)
        for i, y in enumerate((-0.055, 0.0, 0.055)):
            fore.cyl(0.019, 0.1, (0.28, y, -0.075 + 0.02 * (i == 1)), axis=(1, y * 2, -0.25), mat="ice", r2=0.002, seg=6, bevel=0)
        hip = body.part("hip_" + name, (0.01, s * 0.135, -0.05))
        hip.cyl(0.06, 0.1, axis="y", mat="rust_dark", seg=12)
        hip.beam((0, 0, 0), (0.02, 0, -0.11), (0.08, 0.08), "rust_dark", 0.006)
        knee = hip.part("knee_" + name, (0.02, 0, -0.12))
        knee.cyl(0.045, 0.1, axis="y", mat="rust", seg=12)
        knee.cyl(0.02, 0.115, axis="y", mat="steel", seg=6, bevel=0)
        knee.beam((0, 0, 0), (-0.015, 0, -0.08), (0.075, 0.075), "rust_dark", 0.005)
        foot = knee.part("foot_" + name, (-0.015, 0, -0.08))
        packed(foot, (0.03, s * 0.015, -0.005), (0.155, 0.12, 0.09), luck, seg=13, floor=-0.07)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=18, lift=28)
    both(side)
    m.joint("muzzle", (0.3, 0, 0.1), on=body)


@model("foe_igloo")
def igloo(m):
    # It got up and left, with whoever was inside still in there.
    luck = random.Random(5)
    body = m.part("body", (-0.06, 0, 0.2))
    body.bobs(0.01)
    big, tall = 0.37, 0.43
    body.lathe([(0, -0.05), (0.27, -0.05), (0.36, -0.02), (0.385, 0.0), (0.385, 0.025), (0, 0.025)], mat="rust", seg=24, bevel=0.005)
    studs(body, [p for p, _a in ring_of(16, 0.386, 11, 0.012)], 0.013, "z", "steel")
    body.dome(big - 0.02, (0, 0, 0.02), mat="frost_dark", squash=(1, 1, tall / big), seg=20)

    def spot(up, a, out):
        up, a = math.radians(up), math.radians(a)
        r, h = big + out, tall + out
        return (math.cos(up) * math.cos(a) * r, math.cos(up) * math.sin(a) * r, 0.02 + math.sin(up) * h)
    # Courses of blocks, each cut by hand and none of them quite the same.
    for i, count in enumerate((15, 14, 12, 9, 5)):
        low, high = 90 * i / 5.45, 90 * (i + 1) / 5.45
        wide = 360 / count
        for k in range(count):
            a = wide * (k + 0.5 * (i % 2))
            x, y, z = spot((low + high) / 2, a, 0)
            if x > 0 and abs(y) < 0.14 and i < 2:
                continue
            gap = 0.5 / math.cos(math.radians(low)) + 0.3
            push = luck.uniform(0.0, 0.016)
            corners = [spot(u, b, o) for u in (low + 0.55, high - 0.55) for b in (a - wide / 2 + gap, a + wide / 2 - gap) for o in (-0.03, 0.02 + push)]
            body.hull(corners, mat="frost" if luck.random() < 0.25 else "snow", bevel=0.007)
    body.dome(0.11, (0, 0, 0.02 + tall - 0.012), mat="snow", squash=(1, 1, 0.35), seg=14)
    # The way in, and what's looking out of it.
    for x0, x1, grow in ((0.24, 0.375, 0.0), (0.38, 0.5, 0.012)):
        for s in (-1, 1):
            body.box((x1 - x0 - 0.006, 0.062, 0.085), ((x0 + x1) / 2, s * (0.125 + grow), 0.068), mat="snow", bevel=0.008)
        for k in range(5):
            corners = []
            for a in (36 * k + 1.5, 36 * k + 34.5):
                c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
                corners += [(x, c * r, 0.112 + d * r) for x in (x0, x1 - 0.006) for r in (0.094 + grow, 0.158 + grow + luck.uniform(0, 0.01))]
            body.hull(corners, mat="frost" if k == 2 else "snow", bevel=0.007)
    body.box((0.02, 0.18, 0.17), (0.42, 0, 0.115), mat="black", bevel=0)
    body.box((0.26, 0.19, 0.02), (0.37, 0, 0.032), mat="frost_dark", bevel=0)
    for s in (-1, 1):
        lamp(body, (0.44, s * 0.044, 0.118), 0.031, rim="rust_dark")
    icicles(body, [(0.49, y, 0.11 + math.sqrt(0.0112 - y * y)) for y in (-0.088, -0.07, 0.0, 0.066, 0.086)], (0.02, 0.05), 0.01, seed=6)
    # A stove pipe. It's warm in there.
    pipe = body.part("stove", (-0.13, 0.13, 0.36))
    pipe.cyl(0.05, 0.03, (0, 0, 0.0), axis=(-0.3, 0.3, 1), mat="rust_dark", seg=12)
    pipe.cyl(0.032, 0.2, (0, 0, 0.08), mat="iron", seg=12, bevel=0)
    pipe.cyl(0.04, 0.02, (0, 0, 0.13), mat="rust", seg=12, bevel=0)
    pipe.lathe([(0, 0), (0.06, 0), (0.056, 0.012), (0, 0.045)], (0, 0, 0.2), mat="rust", seg=12)
    for (x, y, _z), _a in ring_of(3, 0.028):
        pipe.rod((x, y, 0.17), (x, y, 0.205), 0.005, "iron", seg=5)
    for i, a in enumerate((38, 142, -142, -38)):
        t = math.radians(a)
        hip = body.part("hip_%d" % i, (math.cos(t) * 0.26, math.sin(t) * 0.26, -0.035), (0, 0, a))
        hip.cyl(0.045, 0.09, axis="y", mat="rust_dark", seg=12)
        hip.beam((0, 0, 0), (0.13, 0, 0.0), (0.07, 0.06), "rust", 0.006)
        knee = hip.part("knee_%d" % i, (0.135, 0, 0.0))
        knee.cyl(0.04, 0.09, axis="y", mat="iron", seg=12)
        knee.cyl(0.018, 0.102, axis="y", mat="steel", seg=6, bevel=0)
        knee.beam((0, 0, 0), (0.012, 0, -0.12), (0.06, 0.055), "rust_dark", 0.005)
        packed(knee, (0.02, 0, -0.12), (0.085, 0.08, 0.05), luck, seg=10, floor=-0.165)
        scuttle(hip, knee, a, 0.5 * (i % 2), 13, 15)


@model("foe_snow_globe")
def snow_globe(m):
    # A present from somewhere colder, with legs.
    luck = random.Random(14)
    body = m.part("body", (0, 0, 0.25))
    body.bobs(0.01)
    body.lathe([(0, -0.06), (0.16, -0.06), (0.2, -0.03), (0.2, 0.0), (0, 0.0)], mat="rust_dark", seg=20, bevel=0.005)
    body.lathe([(0, 0.0), (0.29, 0.0), (0.3, 0.02), (0.285, 0.045), (0.25, 0.06), (0.235, 0.12), (0.245, 0.14), (0.25, 0.16), (0.2, 0.175), (0, 0.175)], mat="rust", seg=26, bevel=0.004)
    for z, r in ((0.022, 0.3), (0.145, 0.249)):
        body.ring(r, 0.009, (0, 0, z), mat="brass", seg=28, sides=5)
    # The plate says where it's from, and nobody can read it.
    body.box((0.02, 0.15, 0.05), (-0.246, 0, 0.09), (0, -8, 0), "brass", 0.004)
    lamp(body, (0.235, 0, 0.088), 0.046, rim="brass")
    for s in (-1, 1):
        lamp(body, (0.215, s * 0.105, 0.088), 0.02, (0.9, s * 0.45, 0), rim="brass")
    # The glass, and the weather in it.
    middle, r = 0.395, 0.27
    body.ball(r, (0, 0, middle), mat="glass_clear", seg=26)
    low = 0.215
    body._shaped([(0, 0), (0.19, 0), (0.205, 0.015), (0.17, 0.045), (0.09, 0.06), (0, 0.064)], 18, (0, 0, low - 0.04), (0, 0, 0), "snow", (1, 1, 1))
    for x, y, k in ((-0.05, 0.085, 1.0), (0.04, 0.12, 0.66), (-0.11, -0.02, 0.8)):
        body.cyl(0.012 * k, 0.07 * k, (x, y, low + 0.03), mat="bark", seg=6, bevel=0)
        for j, (wide, z) in enumerate(((0.07, 0.05), (0.056, 0.1), (0.04, 0.145))):
            body.cyl(wide * k, 0.085 * k, (x, y, low + (z + 0.035) * k), mat="green", r2=0.004, seg=9, bevel=0)
            body.cyl(wide * k * 0.62, 0.03 * k, (x, y, low + (z + 0.066) * k), mat="snow", r2=0.003, seg=9, bevel=0)
    body.box((0.1, 0.085, 0.07), (0.045, -0.065, low + 0.05), (0, 0, -18), "brick", 0.003)
    body.hull([(0.045 + x, -0.065 + y, low + z) for x, y, z in ((-0.066, -0.058, 0.083), (-0.066, 0.058, 0.083), (0.066, -0.058, 0.083), (0.066, 0.058, 0.083), (-0.06, 0, 0.142), (0.06, 0, 0.142))], turn=(0, 0, 0), mat="snow", bevel=0.006)
    body.box((0.006, 0.026, 0.028), (0.098, -0.08, low + 0.055), (0, 0, -18), "glow_amber", 0)
    flakes = body.part("flakes", (0, 0, middle))
    flakes.spins("z", 0.12)
    for way in spread(26, -0.55, luck, 0.3):
        far = luck.uniform(0.11, 0.235)
        bead(flakes, luck.uniform(0.006, 0.011), way.normalized() * far, "snow", seg=5, rows=3)
    # It fires out of the top.
    body.lathe([(0.0, 0), (0.07, 0), (0.06, 0.02), (0.035, 0.03), (0.035, 0.05), (0, 0.05)], (0, 0, middle + r - 0.012), mat="brass", seg=14)
    body.tube(0.032, 0.08, 0.009, (0, 0, middle + r + 0.065), mat="rust_dark", r2=0.044, seg=12)
    m.joint("muzzle", (0, 0, middle + r + 0.11), on=body)
    # A key in its side, still turning.
    key = body.part("key", (-0.16, 0.19, 0.09), (0, 0, 130))
    key.spins("x", 0.25)
    key.cyl(0.013, 0.1, (0.04, 0, 0), axis="x", mat="brass", seg=8, bevel=0)
    for y in (-0.034, 0.034):
        key.ring(0.03, 0.009, (0.095, y, 0), axis=(0.0, 0.0, 1), mat="brass", seg=12, sides=5)
    for i, a in enumerate((45, 135, -135, -45)):
        t = math.radians(a)
        hip = body.part("hip_%d" % i, (math.cos(t) * 0.17, math.sin(t) * 0.17, -0.025), (0, 0, a))
        hip.cyl(0.036, 0.07, axis="y", mat="steel_dark", seg=10)
        hip.beam((0, 0, 0), (0.13, 0, 0.035), (0.05, 0.05), "rust_dark", 0.005, (0.85, 0.85))
        knee = hip.part("knee_%d" % i, (0.135, 0, 0.037))
        knee.cyl(0.034, 0.07, axis="y", mat="brass", seg=10)
        knee.beam((0, 0, 0), (0.035, 0, -0.235), (0.045, 0.045), "rust", 0.005, (0.7, 0.7))
        knee.dome(0.046, (0.036, 0, -0.262), mat="steel_dark", squash=(1.2, 1, 0.9), seg=10)
        scuttle(hip, knee, a, 0.5 * (i % 2), 15, 16)


# ---- More of Cinder Peak ----

def plume(part, root, way, out, wide, long, mats, flame=0.55):
    """A feather that's on fire: a stiff one of iron, and a flame that goes on past its tip."""
    root, way = Vector(root), Vector(way).normalized()
    shingle(part, root, way, out, wide, long, 0.014, mats[0])
    shingle(part, root + way * long * 0.3 + Vector(out).normalized() * 0.008, way, out, wide * 0.56, long * 0.74, 0.012, mats[1])
    if flame:
        tip = root + way * long * (0.92 + flame)
        tongue(part, root + way * long * 0.72, tip, wide * 0.4, mats[2], 5, 0.5)


@model("foe_phoenix")
def phoenix(m):
    # A bird made of an old stove. It isn't bothered by fire, or by you.
    body = m.part("body", (-0.01, 0, 0.5), (0, -24, 0))
    body.sways("y", 4, 1.5)
    skin = Spine([(-0.2, -0.01, 0.02, 0.02), (-0.13, 0.0, 0.066, 0.062), (-0.03, 0.0, 0.1, 0.1), (0.07, 0.01, 0.098, 0.104), (0.15, 0.045, 0.062, 0.068), (0.2, 0.09, 0.045, 0.048), (0.225, 0.12, 0.04, 0.042)])
    skin.fill(body, "rust_dark", 14, 2)
    # Feathers down its breast, hotter towards the middle.
    for i, t in enumerate((4.2, 3.5, 2.8, 2.1)):
        for j, a in enumerate((206, 238, 270, 302, 334)):
            mat = "glow_lava" if j == 2 else "orange" if j in (1, 3) else "rust"
            out = skin.spot(t, a, 0.1) - skin.spot(t, a, 0)
            shingle(body, skin.spot(t, a, 0.003), Vector((-1, 0, 0)) + out * 2.5, out, 0.07, 0.1, 0.012, mat)
    for i, t in enumerate((4.5, 3.6, 2.7, 1.8)):
        for a in (62, 90, 118):
            out = skin.spot(t, a, 0.1) - skin.spot(t, a, 0)
            shingle(body, skin.spot(t, a, 0.003), Vector((-1, 0, 0)) + out * 2, out, 0.065, 0.1, 0.012, "red" if (i + (a == 90)) % 2 else "rust")

    head = body.part("head", (0.235, 0, 0.135), (0, 24, 0))
    head.sways("y", 5, 2.2)
    head.ball(0.075, (0.0, 0, 0.02), mat="rust", squash=(1.1, 0.92, 0.95), seg=14)
    # The beak, hooked like a tin opener.
    sweep(head, [(0.055, 0, 0.022, 0.036, 0.034), (0.105, 0, 0.02, 0.026, 0.027), (0.145, 0, 0.002, 0.013, 0.016), (0.155, 0, -0.035, 0.002)], "brass", seg=8, smooth=2)
    jaw = head.part("jaw", (0.05, 0, -0.012), (0, 16, 0))
    jaw.sways("y", 6, 0.8)
    sweep(jaw, [(0, 0, 0, 0.026, 0.014), (0.045, 0, -0.002, 0.018, 0.01), (0.08, 0, 0.004, 0.003)], "brass", seg=7, smooth=2)
    bead(head, 0.022, (0.075, 0, -0.008), "glow_orange", (1.4, 0.9, 0.7), seg=7)
    for s in (-1, 1):
        head.hull([(x, s * y, z) for x, y, z in ((-0.01, 0.06, 0.055), (0.075, 0.032, 0.045), (0.06, 0.055, 0.01), (-0.01, 0.07, 0.01), (0.03, 0.074, 0.03))], mat="char", bevel=0.003)
        lamp(head, (0.038, s * 0.062, 0.034), 0.019, (0.6, s * 0.8, 0.12), rim="brass")
    crest = head.part("crest", (-0.03, 0, 0.075))
    crest.sways("y", 8, 0.47)
    for x, lean, long, r, mat in ((0.03, -0.35, 0.13, 0.022, "glow_orange"), (0.0, -0.75, 0.19, 0.028, "glow_lava"), (-0.03, -1.25, 0.16, 0.026, "glow_orange")):
        tongue(crest, (x, 0, -0.012), Vector((x, 0, 0)) + Vector((lean, 0, 1)).normalized() * long, r, mat, 7, 0.5)
    m.joint("muzzle", (0.15, 0, -0.01), on=head)

    def wing(s):
        side = "left" if s > 0 else "right"
        # Points on it are (back, out, up), with the shoulder at 0.
        near = body.part("wing_" + side, (0.06, s * 0.075, 0.055), (s * 40, 16, 0))
        near.sways("x", 15 * s, 0.7)
        elbow = Vector((0.045, s * 0.17, 0.02))
        far = near.part("hand_" + side, elbow, (s * 10, 0, 0))
        far.sways("x", 13 * s, 0.7, 0.86)
        near.limb((0, 0, 0), elbow, 0.034, "rust", r2=0.026, seg=9)
        bead(near, 0.045, (0, 0, 0), "rust_dark", seg=10)
        bead(far, 0.033, (0, 0, 0), "rust_dark", seg=9)
        wrist = Vector((0.02, s * 0.13, 0.01))
        far.limb((0, 0, 0), wrist, 0.026, "rust", r2=0.016, seg=8)
        for i in range(4):
            t = (i + 0.4) / 4
            plume(near, elbow * t + Vector((-0.01, 0, -0.004 * i)), (-1, s * (0.0 + 0.16 * t), -0.08), (0, 0, 1), 0.08, 0.17 + 0.03 * t, ("rust", "orange", "glow_orange"), 0.42)
        for i in range(6):
            t = (i + 0.3) / 5.4
            a = math.radians(12 + 92 * t ** 1.15)
            plume(far, wrist * min(t * 1.25, 1) + Vector((0, 0, -0.004 * i)), (-math.cos(a), s * math.sin(a), 0.1 * t), (0, 0, 1), 0.088, 0.2 + 0.05 * math.sin(math.pi * t), ("red" if i % 2 else "rust", "orange", "glow_orange" if i % 2 else "glow_lava"), 0.5)
        # Small ones over the bone.
        for p, bone, n in ((near, elbow, 4), (far, wrist, 3)):
            for i in range(n):
                shingle(p, bone * ((i + 0.5) / n) + Vector((0.022, 0, 0.024)), (-1, s * 0.3, -0.12), (0, 0, 1), 0.062, 0.1, 0.012, "red" if i % 2 else "rust_dark")
    both(wing)
    # The tail is mostly flame.
    for i, (y, z, long, r) in enumerate(((0, 0.0, 0.34, 0.036), (0.05, -0.012, 0.28, 0.03), (-0.05, -0.012, 0.28, 0.03), (0.09, -0.02, 0.2, 0.024), (-0.09, -0.02, 0.2, 0.024))):
        tail = body.part("tail_%d" % i, (-0.15, y * 0.35, z))
        tail.sways("z", 7, 0.9, i * 0.17)
        way = Vector((-1, y * 3.4, -0.1))
        shingle(tail, (0.02, 0, 0.0), way, (0, 0, 1), 0.07, 0.19, 0.014, "red" if i else "orange")
        tongue(tail, way.normalized() * 0.1, way.normalized() * (0.1 + long), r, "glow_orange" if i % 2 else "glow_lava", 7, 0.5)
    for s in (-1, 1):
        foot = body.part("foot_" + ("left" if s > 0 else "right"), (-0.03, s * 0.045, -0.085), (0, 40, 0))
        foot.sways("y", 8, 1.1, 0.0 if s > 0 else 0.3)
        foot.limb((0, 0, 0.02), (-0.01, 0, -0.06), 0.016, "brass", r2=0.011, seg=7)
        for y, x in ((-0.03, 0.03), (0.0, 0.045), (0.03, 0.03), (0.0, -0.03)):
            foot.pipe([(-0.01, 0, -0.06), (x * 0.8, y, -0.07), (x * 1.2, y * 1.2, -0.105)], 0.009, "brass", 5, 2, r2=0.002)


@model("foe_ashes")
def ashes(m):
    # There's a beak in there somewhere.
    luck = random.Random(9)
    size = Vector((0.2, 0.2, 0.13))
    m._shaped([(0, 0)] + [(math.cos(math.pi / 2 * i / 4), math.sin(math.pi / 2 * i / 4)) for i in range(4)] + [(0, 1)], 16, (0, 0, 0), (0, 0, 0), "glow_lava", size)

    def out(way, up):
        return Vector((way.x * (size.x + up), way.y * (size.y + up), max(way.z, 0.0) * (size.z + up)))
    ways = spread(17, 0.05, luck, 0.14)
    crust(m, ways, out, 0.045, ("char", "stone", "coal", "char"), luck, -0.015, 0.02, {i: luck.uniform(0.02, 0.05) for i in range(0, 17, 3)}, (((0, 0, 1), 0.02),), 0.004)
    # A skirt of soft grey ash.
    for i in range(9):
        a = math.radians(40 * i + luck.uniform(-9, 9))
        far = luck.uniform(0.19, 0.25)
        wide = luck.uniform(0.07, 0.11)
        packed(m, (math.cos(a) * far, math.sin(a) * far, 0.0), (wide, wide, luck.uniform(0.035, 0.06)), luck, "concrete" if i % 3 else "stone", 9, 0.12, 0.0)
    for i in range(8):
        a = luck.random() * math.tau
        far = luck.uniform(0.27, 0.34)
        bead(m, luck.uniform(0.01, 0.02), (math.cos(a) * far, math.sin(a) * far, 0.008), "glow_lava" if i % 3 == 0 else "char", seg=6, rows=4)
    # An eye, keeping watch.
    m.ball(0.06, (0.145, 0.035, 0.085), mat="char", seg=12)
    lamp(m, (0.19, 0.045, 0.1), 0.028, (0.95, 0.15, 0.3), rim="brass")
    sweep(m, [(0.17, -0.045, 0.045, 0.034, 0.03), (0.225, -0.05, 0.05, 0.022, 0.022), (0.262, -0.052, 0.035, 0.01, 0.012), (0.27, -0.052, 0.01, 0.002)], "brass", seg=8, smooth=2)
    # Feathers that haven't finished burning.
    for x, y, lean, turn, mats in ((-0.05, 0.07, (-0.5, 0.35, 1), 0.27, ("char", "rust", "glow_orange")), (-0.09, -0.05, (-0.7, -0.4, 1), 0.23, ("rust", "orange", "glow_lava")), (0.03, -0.1, (0.1, -0.6, 1), 0.18, ("char", "rust_dark", None))):
        plume(m, (x, y, 0.07), lean, (1, 0, 0.5), 0.07, turn, mats, 0.35 if mats[2] else 0)
    flame = m.part("flame", (0.0, 0.02, 0.11))
    flame.sways("y", 9, 0.43)
    for x, y, long, r, mat in ((0.0, 0.0, 0.2, 0.036, "glow_orange"), (0.04, -0.035, 0.12, 0.024, "glow_amber"), (-0.045, 0.02, 0.13, 0.025, "glow_lava")):
        tongue(flame, (x, y, 0), (x * 1.4, y * 1.4, long), r, mat, 7, 0.5)


@model("foe_obsidian_guard")
def obsidian_guard(m):
    # It spends every evening polishing its front. Nobody has ever seen its back, and told.
    luck = random.Random(17)
    body = m.part("body", (-0.1, 0, 0.4))
    body.bobs(0.012)
    body.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.13, 0.13, -0.05), (0.1, 0.14, -0.05), (-0.18, 0.2, 0.18), (-0.14, 0.17, 0.33), (0.12, 0.2, 0.3), (0.13, 0.18, 0.05))], mat="basalt", bevel=0.014)
    body.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.21, 0.1, 0.06), (-0.235, 0.12, 0.2), (-0.19, 0.1, 0.31), (-0.1, 0.13, 0.05), (-0.1, 0.13, 0.34))], mat="char", bevel=0.01)
    for y, z, turn in ((0.0, 0.2, 0), (-0.06, 0.15, 35), (0.06, 0.16, -35)):
        body.box((0.02, 0.022, 0.15), (-0.226, y, z), (turn, 6, 0), "glow_lava", 0)
    for s in (-1, 1):
        body.beam((-0.15, s * 0.19, 0.1), (0.13, s * 0.205, 0.1), (0.02, 0.06), "rust", 0.004)
        studs(body, [(x, s * 0.212, 0.1) for x in (-0.08, 0.0, 0.08)], 0.013, "y" if s > 0 else "-y", "steel")

    # The front: one sheet of black glass, as tall as it is, with its edges ground down.
    def rim(grow, x):
        line = ((0.17, -0.3), (0.3, -0.13), (0.325, 0.2), (0.235, 0.375))
        return [(x, s * (y + grow), z + math.copysign(grow, z)) for s in (-1, 1) for y, z in line]
    plate = body.part("plate", (0.235, 0, 0.065), (0, -4, 0))
    plate.hull(rim(-0.05, 0.05) + rim(0.0, 0.0) + rim(-0.01, -0.03), mat="obsidian", bevel=0.005)
    # It's that shiny.
    for at, long, wide in (((0.05, 0.1, 0.2), 0.27, 0.036), ((0.05, 0.055, 0.155), 0.33, 0.014), ((0.05, -0.12, -0.17), 0.2, 0.022)):
        plate.box((0.006, wide, long), at, (-42, 0, 0), "chrome", 0)
    both(lambda s: plate.beam((0.047, s * 0.262, 0.135), (0.047, s * 0.24, -0.08), (0.007, 0.006), "frost_dark", 0))
    plate.hull(rim(0.02, -0.03) + rim(0.02, -0.052), mat="rust", bevel=0.006)
    for s in (-1, 1):
        for y, z, turn in ((0.262, -0.225, 52), (0.335, 0.03, 90), (0.295, 0.3, 117)):
            plate.box((0.06, 0.09, 0.038), (-0.018, s * y, z), (s * turn, 0, 0), "rust_dark", 0.005)
            plate.bolt(0.015, 0.014, (0.016, s * y, z), "x", "steel")
    for s in (-1, 1):
        plate.beam((-0.16, s * 0.12, 0.0), (-0.04, s * 0.15, 0.02), (0.06, 0.06), "iron", 0.005)

    head = body.part("head", (0.05, 0, 0.385))
    body.cyl(0.07, 0.08, (0.03, 0, 0.35), mat="iron", seg=12)
    head.sways("z", 5, 3.6)
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((-0.1, 0.085, 0.0), (0.1, 0.085, 0.0), (-0.12, 0.095, 0.1), (-0.07, 0.065, 0.18), (0.07, 0.07, 0.175), (0.125, 0.09, 0.1))], mat="basalt", bevel=0.01)
    head.box((0.03, 0.17, 0.05), (0.115, 0, 0.115), mat="black", bevel=0.004)
    for s in (-1, 1):
        lamp(head, (0.126, s * 0.043, 0.115), 0.021, rim="rust_dark")
    head.hull([(x, y * s, z) for s in (-1, 1) for x, y, z in ((0.0, 0.1, 0.14), (0.15, 0.09, 0.145), (0.02, 0.06, 0.195), (0.12, 0.05, 0.19), (0.15, 0.085, 0.16))], mat="rust", bevel=0.006)
    # A crest of splinters.
    for i, (x, long) in enumerate(((0.06, 0.06), (0.015, 0.09), (-0.03, 0.08), (-0.075, 0.06))):
        head.hull([(x - 0.02, -0.014, 0.16), (x - 0.02, 0.014, 0.16), (x + 0.024, 0, 0.16), (x - 0.045, 0, 0.17 + long), (x - 0.01, 0.006, 0.17 + long * 0.5)], mat="obsidian", bevel=0)

    def side(s):
        name = "left" if s > 0 else "right"
        arm = body.part("arm_" + name, (-0.02, s * 0.235, 0.25))
        packed(arm, (0, s * 0.02, 0.02), (0.11, 0.09, 0.1), luck, "basalt", 9, 0.16)
        arm.hull([(x, s * y, z) for x, y, z in ((-0.09, 0.0, 0.07), (0.09, 0.0, 0.07), (-0.11, 0.1, 0.03), (0.11, 0.1, 0.03), (-0.06, 0.03, 0.13), (0.06, 0.03, 0.13), (-0.08, 0.115, -0.03), (0.08, 0.115, -0.03))], mat="rust", bevel=0.007)
        if s > 0:      # This one holds the plate up.
            arm.beam((0, 0.03, 0), (0.0, 0.06, -0.17), (0.07, 0.07), "basalt", 0.008)
            bead(arm, 0.05, (0.0, 0.06, -0.17), "iron", seg=9)
            arm.beam((0.0, 0.06, -0.17), (0.2, 0.02, -0.14), (0.065, 0.065), "basalt", 0.008)
            return
        # And this one holds the sword.
        arm.swings("y", 9, 0.0)
        arm.sways("y", 3, 2.4)
        elbow = Vector((-0.03, -0.085, -0.16))
        arm.beam((0, -0.03, 0), elbow, (0.07, 0.07), "basalt", 0.008)
        fore = arm.part("fore", elbow)
        bead(fore, 0.05, (0, 0, 0), "iron", seg=9)
        hand = Vector((0.16, -0.065, 0.0))
        fore.beam((0, 0, 0), hand, (0.075, 0.07), "basalt", 0.008)
        fore.box((0.07, 0.07, 0.085), hand + Vector((0.02, 0, 0)), mat="rust_dark", bevel=0.01)
        sword = fore.part("sword", hand + Vector((0.03, 0, 0)), (0, 32, 0))
        sword.rod((0, 0, -0.09), (0, 0, 0.07), 0.018, "leather", seg=8)
        sword.box((0.15, 0.045, 0.03), (0, 0, 0.075), mat="rust", bevel=0.005)
        sword.hull([(x, y, z) for x, y, z in ((-0.045, 0, 0.085), (0.0, 0.016, 0.085), (0.0, -0.016, 0.085), (0.05, 0, 0.085), (-0.055, 0, 0.3), (0.005, 0.014, 0.33), (0.005, -0.014, 0.33), (0.062, 0, 0.38), (0.03, 0, 0.49))], mat="obsidian", bevel=0.002)
        sword.rod((0, 0, -0.1), (0, 0, -0.085), 0.026, "rust", seg=8)
    both(side)

    def leg(s):
        name = "left" if s > 0 else "right"
        hip = body.part("hip_" + name, (0.0, s * 0.11, -0.05))
        hip.cyl(0.055, 0.1, axis="y", mat="iron", seg=12)
        hip.beam((0, 0, 0.0), (0.035, 0, -0.145), (0.105, 0.11), "basalt", 0.012, (0.85, 0.85))
        knee = hip.part("knee_" + name, (0.035, 0, -0.155))
        knee.cyl(0.046, 0.11, axis="y", mat="iron", seg=12)
        knee.hull([(x, y, z) for y in (-0.05, 0.05) for x, z in ((0.02, 0.04), (0.065, 0.02), (0.07, -0.04), (0.02, -0.06))], mat="rust", bevel=0.006)
        knee.beam((0, 0, -0.01), (-0.035, 0, -0.13), (0.1, 0.1), "basalt", 0.012, (1.1, 1.1))
        foot = knee.part("foot_" + name, (-0.035, 0, -0.14))
        foot.hull([(x, y * k, z) for k in (-1, 1) for x, y, z in ((-0.08, 0.06, -0.055), (0.13, 0.065, -0.055), (0.13, 0.055, -0.02), (-0.075, 0.055, 0.02), (0.05, 0.05, 0.03))], mat="basalt", bevel=0.01)
        for y in (-0.035, 0.035):
            foot.cyl(0.02, 0.05, (0.14, y, -0.036), axis=(1, 0, -0.2), mat="obsidian", r2=0.004, seg=6, bevel=0)
        stride(hip, knee, foot, 0.0 if s > 0 else 0.5, by=18, lift=28)
    both(leg)
    m.joint("muzzle", (0.34, 0, 0.1), on=body)
