"""A box of shapes for building the game's models out of, in Blender.

    from kit import model, both

    @model("foe_mite")
    def mite(m):
        body = m.part("body", at=(0, 0, 0.2))
        body.box((0.4, 0.3, 0.16), mat="rust")
        body.ball(0.05, at=(0.2, 0, 0.05), mat="glow_red")
        m.joint("muzzle", (0.3, 0, 0.25))

One unit is one tile of the map. X is forwards, Y is to the machine's LEFT, and Z is up.
Angles are in degrees. `mat` is a name from palette.json, and nothing else is allowed.

Every shape is put down by its middle, `at`, in the space of the part it's added to, and
`turn` turns it about its middle, X first, then Y, then Z. Edges are bevelled by themselves,
and the bevels are where paint chips. Shapes may push into each other: that's how nearly
everything is joined, and it's shaded where they meet.
"""
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import normal as face_normal

HERE = os.path.dirname(os.path.abspath(__file__))
PALETTE = json.load(open(os.path.join(HERE, "palette.json")))
MODELS = {}
AXES = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}
# Corners that bend less than this are smooth.
SMOOTH = math.cos(math.radians(50))


def model(name, ground=True):
    """Adds a model to the list. `ground` shades it as if it stood on the ground at 0."""
    def add(make):
        assert name not in MODELS, "there are two models called " + name
        MODELS[name] = (make, ground)
        return make
    return add


def both(make):
    """Calls make(1) for the left and make(-1) for the right. Multiply every Y by it."""
    make(1)
    make(-1)


def stride(hip, knee, foot=None, phase=0.0, by=24, lift=38, fold=1):
    """Makes a leg walk: the hip swings `by` degrees, the knee folds by `lift` as the foot comes forwards, and the foot
    stays level. `phase` is where in the step it is: legs that are 0.5 apart take turns. `fold` is -1 for a knee that
    points backwards. All three have to turn about y, and be each on the last."""
    hip.swings("y", by, phase)
    knee.swings("y", lift * fold, phase + 0.75, "lift")
    if foot:
        foot.swings("y", -by, phase)
        foot.swings("y", -lift * fold, phase + 0.75, "lift")


def ring_of(count, radius, start=0.0, z=0.0):
    """Points round a circle: a list of (x, y, z), and the angle of each in degrees."""
    out = []
    for i in range(count):
        a = start + 360.0 * i / count
        out.append(((math.cos(math.radians(a)) * radius, math.sin(math.radians(a)) * radius, z), a))
    return out


def _turned(turn):
    return Euler([math.radians(a) for a in turn], "XYZ").to_matrix().to_4x4()


def _onto(axis):
    """Turns +Z onto an axis: "x", "-y" or any vector."""
    if isinstance(axis, str):
        way = AXES[axis[-1]] * (-1 if axis[0] == "-" else 1)
    else:
        way = Vector(axis).normalized()
    if way.z < -0.9999:
        return Matrix.Rotation(math.pi, 4, "X")
    return Vector((0, 0, 1)).rotation_difference(way).to_matrix().to_4x4()


class Part:
    """Something that moves as one. Parts can be put on other parts."""

    def __init__(self, whole, name, at, turn, parent):
        self.whole, self.name, self.parent = whole, name, parent
        self.local = Matrix.Translation(Vector(at)) @ _turned(turn)
        self.verts, self.faces, self.mats, self.wear, self.tone, self.normals = [], [], [], [], [], []
        self.moves = {}

    def part(self, name, at=(0, 0, 0), turn=(0, 0, 0)):
        """A part that's carried by this one. `at` is its pivot. Names must differ within a model."""
        return self.whole._add(name, at, turn, self)

    def world(self):
        return (self.parent.world() if self.parent else Matrix.Identity(4)) @ self.local

    # ---- Solid shapes ----

    def box(self, size, at=(0, 0, 0), turn=(0, 0, 0), mat="steel", bevel=None, taper=(1, 1), shift=(0, 0)):
        """A block. `taper` is how big its top is beside its bottom, along x and y. `shift` moves the top."""
        x, y, z = (s / 2 for s in size)
        tx, ty = taper
        sx, sy = shift
        points = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
                  (-x * tx + sx, -y * ty + sy, z), (x * tx + sx, -y * ty + sy, z), (x * tx + sx, y * ty + sy, z), (-x * tx + sx, y * ty + sy, z)]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return self._solid(points, faces, at, turn, mat, self._bevel(bevel, min(size)))

    def cyl(self, r, h, at=(0, 0, 0), turn=(0, 0, 0), axis="z", mat="steel", r2=None, seg=None, bevel=None):
        """A cylinder along an axis, or a cone if `r2`, the radius at its far end, is another. `seg` is how many sides."""
        r2 = r if r2 is None else r2
        return self.lathe([(0, -h / 2), (r, -h / 2), (r2, h / 2), (0, h / 2)], at, turn, axis, mat, seg, self._bevel(bevel, min(h, 2 * max(r, r2))))

    def tube(self, r, h, wall=None, at=(0, 0, 0), turn=(0, 0, 0), axis="z", mat="steel", r2=None, seg=None, bevel=None, inside="dark"):
        """A pipe that's open at its far end, like a gun barrel, and dark inside. `r2` is its radius there."""
        r2 = r if r2 is None else r2
        wall = wall or r2 * 0.32
        deep = min(h * 0.8, r2 * 3)
        self.lathe([(0, -h / 2), (r, -h / 2), (r2, h / 2), (r2 - wall, h / 2), (r2 - wall, h / 2 - wall * 0.8)], at, turn, axis, mat, seg, self._bevel(bevel, wall * 1.6))
        return self.lathe([(r2 - wall, h / 2 - wall * 0.8), (r2 - wall, h / 2 - deep), (0, h / 2 - deep)], at, turn, axis, inside, seg, 0)

    def lathe(self, profile, at=(0, 0, 0), turn=(0, 0, 0), axis="z", mat="steel", seg=None, bevel=0.0):
        """Spins an outline round an axis. `profile` is (radius, height) from the bottom up on the outside.
        Start and end at radius 0 to close it."""
        widest = max(p[0] for p in profile)
        seg = seg or max(10, min(32, int(12 + widest * 80)))
        points, rows = [], []
        for r, z in profile:
            if r < 1e-6:
                rows.append([len(points)])
                points.append((0, 0, z))
            else:
                rows.append(list(range(len(points), len(points) + seg)))
                points += [(math.cos(math.tau * i / seg) * r, math.sin(math.tau * i / seg) * r, z) for i in range(seg)]
        faces = []
        for low, high in zip(rows, rows[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                if len(low) == 1 and len(high) == 1:
                    continue
                if len(low) == 1:
                    faces.append((low[0], high[j], high[i]))
                elif len(high) == 1:
                    faces.append((low[i], low[j], high[0]))
                else:
                    faces.append((low[i], low[j], high[j], high[i]))
        # Flat ends are one face each, so that they bevel cleanly.
        if len(rows[0]) == 1 and abs(profile[0][1] - profile[1][1]) < 1e-6:
            faces = [f for f in faces if rows[0][0] not in f] + [tuple(reversed(rows[1]))]
        if len(rows[-1]) == 1 and abs(profile[-1][1] - profile[-2][1]) < 1e-6:
            faces = [f for f in faces if rows[-1][0] not in f] + [tuple(rows[-2])]
        return self._solid(points, faces, at, turn, mat, bevel, _onto(axis), sharp=math.radians(40))

    def ball(self, r, at=(0, 0, 0), turn=(0, 0, 0), mat="steel", squash=(1, 1, 1), seg=None):
        """A sphere, or an egg if it's squashed along any axis."""
        seg = seg or max(10, min(28, int(12 + r * 50)))
        rows = max(6, seg // 2)
        profile = [(math.sin(math.pi * i / rows) * r, -math.cos(math.pi * i / rows) * r) for i in range(rows + 1)]
        profile[0], profile[-1] = (0, -r), (0, r)
        return self._shaped(profile, seg, at, turn, mat, squash)

    def dome(self, r, at=(0, 0, 0), turn=(0, 0, 0), mat="steel", squash=(1, 1, 1), seg=None, axis="z"):
        """The top half of a ball. `at` is the middle of its flat side."""
        seg = seg or max(10, min(28, int(12 + r * 50)))
        rows = max(4, seg // 4)
        profile = [(0, 0)] + [(math.cos(math.pi / 2 * i / rows) * r, math.sin(math.pi / 2 * i / rows) * r) for i in range(rows)] + [(0, r)]
        return self._shaped(profile, seg, at, turn, mat, squash, axis)

    def _shaped(self, profile, seg, at, turn, mat, squash, axis="z"):
        points, faces, rows = [], [], []
        for r, z in profile:
            if r < 1e-6:
                rows.append([len(points)])
                points.append((0, 0, z * squash[2]))
            else:
                rows.append(list(range(len(points), len(points) + seg)))
                points += [(math.cos(math.tau * i / seg) * r * squash[0], math.sin(math.tau * i / seg) * r * squash[1], z * squash[2]) for i in range(seg)]
        for low, high in zip(rows, rows[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                if len(low) == 1:
                    faces.append((low[0], high[j], high[i]))
                elif len(high) == 1:
                    faces.append((low[i], low[j], high[0]))
                else:
                    faces.append((low[i], low[j], high[j], high[i]))
        return self._solid(points, faces, at, turn, mat, 0, _onto(axis))

    def ring(self, r, thick, at=(0, 0, 0), turn=(0, 0, 0), axis="z", mat="steel", seg=None, sides=8, squash=1.0):
        """A hoop. `r` is to the middle of its rim, and `thick` is the radius of the rim. `squash` flattens it along the axis."""
        seg = seg or max(12, min(32, int(14 + r * 50)))
        points, faces = [], []
        for i in range(seg):
            a = math.tau * i / seg
            for j in range(sides):
                b = math.tau * j / sides
                out = r + math.cos(b) * thick
                points.append((math.cos(a) * out, math.sin(a) * out, math.sin(b) * thick * squash))
        for i in range(seg):
            for j in range(sides):
                a, b = i * sides + j, i * sides + (j + 1) % sides
                c, d = ((i + 1) % seg) * sides + (j + 1) % sides, ((i + 1) % seg) * sides + j
                faces.append((a, d, c, b))
        return self._solid(points, faces, at, turn, mat, 0, _onto(axis))

    def hull(self, points, at=(0, 0, 0), turn=(0, 0, 0), mat="steel", bevel=None):
        """The tightest solid round some points. The quickest way to make an armour plate, a cab or a snout."""
        bm = bmesh.new()
        for p in points:
            bm.verts.new(p)
        bm.verts.ensure_lookup_table()
        made = bmesh.ops.convex_hull(bm, input=bm.verts)
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(2), verts=bm.verts, edges=bm.edges)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.verts.index_update()
        spots = [tuple(v.co) for v in bm.verts]
        faces = [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
        least = min(max(p[i] for p in points) - min(p[i] for p in points) for i in range(3))
        return self._solid(spots, faces, at, turn, mat, self._bevel(bevel, least))

    def slab(self, outline, thick, at=(0, 0, 0), turn=(0, 0, 0), plane="xy", mat="steel", bevel=None):
        """A flat outline given a thickness, half to each side. The outline is a list of (a, b), any way round, and may
        have notches in it. `plane` says which axes a and b are: "xy" is lying flat, "xz" is a side view and "yz" a front view."""
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
        line = list(outline) if area > 0 else list(reversed(outline))
        n = len(line)
        points = [(a, b, -thick / 2) for a, b in line] + [(a, b, thick / 2) for a, b in line]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        base = {"xy": Matrix.Identity(4), "xz": Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))),
                "yz": Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))}[plane]
        return self._solid(points, faces, at, turn, mat, self._bevel(bevel, thick), base, split=True)

    # ---- Between two points ----

    def rod(self, a, b, r, mat="steel", r2=None, seg=None, bevel=0.0):
        """A round bar from one point to another."""
        a, b = Vector(a), Vector(b)
        return self.cyl(r, (b - a).length, (a + b) / 2, axis=b - a, mat=mat, r2=r2, seg=seg or max(6, min(16, int(6 + r * 120))), bevel=bevel)

    def limb(self, a, b, r, mat="steel", r2=None, seg=None):
        """The same with round ends, for arms, fingers and sausages."""
        a, b = Vector(a), Vector(b)
        r2 = r if r2 is None else r2
        far = (b - a).length
        profile = [(math.sin(i * math.pi / 8) * r, -math.cos(i * math.pi / 8) * r) for i in range(5)] + [(math.cos(i * math.pi / 8) * r2, far + math.sin(i * math.pi / 8) * r2) for i in range(5)]
        profile[0], profile[-1] = (0, -r), (0, far + r2)
        return self._shaped([(p, z - far / 2) for p, z in profile], seg or max(8, min(18, int(8 + r * 100))), (a + b) / 2, (0, 0, 0), mat, (1, 1, 1), b - a)

    def beam(self, a, b, size, mat="steel", bevel=None, taper=(1, 1), roll=0.0):
        """A square bar from one point to another. `size` is its width, sideways, and its depth. `roll` turns it about itself."""
        a, b = Vector(a), Vector(b)
        way = (b - a).normalized()
        side = way.cross(Vector((0, 0, 1)))
        side = Vector((0, 1, 0)) if side.length < 1e-4 else side.normalized()
        up = way.cross(side)
        base = Matrix((side, up, way)).transposed().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z")
        x, y, z = size[0] / 2, size[1] / 2, (b - a).length / 2
        points = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x * taper[0], -y * taper[1], z), (x * taper[0], -y * taper[1], z), (x * taper[0], y * taper[1], z), (-x * taper[0], y * taper[1], z)]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return self._solid(points, faces, (a + b) / 2, (0, 0, 0), mat, self._bevel(bevel, min(size)), base)

    def pipe(self, points, r, mat="rubber", seg=8, smooth=4, closed=False, r2=None):
        """A hose or cable through some points, curving gently. `smooth` is how many pieces between each two; 1 makes it
        bend sharply. `r2` thins it towards its end."""
        spots = [Vector(p) for p in points]
        line = []
        n = len(spots)
        for i in range(n if closed else n - 1):
            p0, p1 = spots[i - 1] if (i > 0 or closed) else spots[0], spots[i]
            p2, p3 = spots[(i + 1) % n], spots[(i + 2) % n] if (i + 2 < n or closed) else spots[-1]
            for s in range(smooth):
                t = s / smooth
                line.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3) if smooth > 1 else p1.copy())
        if not closed:
            line.append(spots[-1])
        count = len(line)
        verts, faces = [], []
        frame = None
        for i, p in enumerate(line):
            way = (line[(i + 1) % count] - line[i - 1]) if closed else (line[min(i + 1, count - 1)] - line[max(i - 1, 0)])
            way.normalize()
            if frame is None:
                frame = way.orthogonal().normalized()
            else:
                frame = (frame - way * frame.dot(way)).normalized()
            other = way.cross(frame)
            wide = r if r2 is None else r + (r2 - r) * i / max(count - 1, 1)
            verts += [tuple(p + (frame * math.cos(math.tau * k / seg) + other * math.sin(math.tau * k / seg)) * wide) for k in range(seg)]
        for i in range(count if closed else count - 1):
            for k in range(seg):
                a, b = i * seg + k, i * seg + (k + 1) % seg
                c, d = ((i + 1) % count) * seg + (k + 1) % seg, ((i + 1) % count) * seg + k
                faces.append((a, b, c, d))
        if not closed:
            faces += [tuple(reversed(range(seg))), tuple(range((count - 1) * seg, count * seg))]
        return self._solid(verts, faces, (0, 0, 0), (0, 0, 0), mat, 0)

    def coil(self, a, b, r, turns, wire, mat="steel", seg=6, r2=None):
        """A spring from one point to another."""
        a, b = Vector(a), Vector(b)
        base = _onto(b - a)
        steps = int(turns * 10)
        r2 = r if r2 is None else r2
        line = []
        for i in range(steps + 1):
            t = i / steps
            wide = r + (r2 - r) * t
            line.append(a + base @ Vector((math.cos(math.tau * turns * t) * wide, math.sin(math.tau * turns * t) * wide, (b - a).length * t)))
        return self.pipe(line, wire, mat, seg, smooth=1)

    def chain(self, points, size, mat="steel", wire=None):
        """Links along some points. `size` is how long each link is."""
        spots = [Vector(p) for p in points]
        wire = wire or size * 0.16
        n = 0
        for a, b in zip(spots, spots[1:]):
            count = max(1, round((b - a).length / (size * 0.72)))
            for i in range(count):
                mid = a + (b - a) * ((i + 0.5) / count)
                base = _onto(b - a) @ Matrix.Rotation(math.radians(90 * (n % 2)), 4, "Z")
                half, wide = size / 2 - wire, size * 0.3
                shape = [(wide, -half * 0.5), (wide, half * 0.5), (wide * 0.5, half), (-wide * 0.5, half), (-wide, half * 0.5), (-wide, -half * 0.5), (-wide * 0.5, -half), (wide * 0.5, -half)]
                self.pipe([mid + base @ Vector((x, 0, z)) for x, z in shape], wire, mat, 5, smooth=1, closed=True)
                n += 1

    # ---- Details ----

    def rivets(self, points, r=0.011, axis="z", mat="steel"):
        """Little round heads, sticking out along an axis."""
        for p in points:
            self._shaped([(r, 0), (r * 0.72, r * 0.5), (0, r * 0.7)], 6, p, (0, 0, 0), mat, (1, 1, 1), axis)

    def rivet_line(self, a, b, count, r=0.011, axis="z", mat="steel"):
        """A row of them from one point to another."""
        a, b = Vector(a), Vector(b)
        self.rivets([a + (b - a) * (i / max(count - 1, 1)) for i in range(count)], r, axis, mat)

    def bolt(self, r, h, at=(0, 0, 0), axis="z", mat="steel"):
        """A six-sided head."""
        self.cyl(r, h, at, axis=axis, mat=mat, seg=6)

    def vents(self, size, count, at=(0, 0, 0), turn=(0, 0, 0), mat="dark", frame=None):
        """Slats across a panel that faces +X. `size` is its width along y and its height along z. `turn` it to face elsewhere,
        such as (0, 0, 90) for the left side and (0, -90, 0) for the top."""
        base = Matrix.Translation(Vector(at)) @ _turned(turn)
        wide, high = size
        for i in range(count):
            z = -high / 2 + high * (i + 0.5) / count
            self._placed(lambda p: p.box((0.02, wide, high / count * 0.55), (0, 0, z), (0, 30, 0), mat, 0.003), base)
        if frame:
            t = 0.014
            for y in (-1, 1):
                self._placed(lambda p: p.box((0.024, t, high + t), (0, y * wide / 2, 0), mat=frame, bevel=0.003), base)
                self._placed(lambda p: p.box((0.024, wide + t, t), (0, 0, y * high / 2), mat=frame, bevel=0.003), base)

    def gear(self, r, h, teeth, at=(0, 0, 0), turn=(0, 0, 0), axis="z", mat="steel", deep=None):
        """A cog."""
        deep = deep or r * 0.2
        line = []
        for i in range(teeth):
            for part, out in ((-0.3, r - deep), (-0.17, r), (0.17, r), (0.3, r - deep)):
                a = math.tau * (i + part) / teeth
                line.append((math.cos(a) * out, math.sin(a) * out))
        n = len(line)
        points = [(x, y, -h / 2) for x, y in line] + [(x, y, h / 2) for x, y in line]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return self._solid(points, faces, at, turn, mat, min(h * 0.12, 0.006), _onto(axis), split=True)

    def wheel(self, r, wide, at=(0, 0, 0), kind="truck", hub="paint_dark", tyre="rubber", out=1):
        """A wheel whose axle runs along y. `kind` is "truck", "mud", "slick" or "cart". `out` is the side its hub shows
        on, 1 for the left and -1 for the right. Put each on a part of its own, and call that part's `rolls`."""
        def turned(p):
            p.lathe([(r * 0.55, -wide / 2), (r * 0.88, -wide / 2), (r * 0.98, -wide * 0.32), (r * 0.98, wide * 0.32), (r * 0.88, wide / 2), (r * 0.55, wide / 2)], axis="y", mat=tyre, seg=24)
            if kind in ("truck", "mud"):
                lugs = 12 if kind == "mud" else 16
                deep = r * (0.16 if kind == "mud" else 0.08)
                for i in range(lugs):
                    a = 360 * i / lugs
                    for s in (-1, 1):
                        b = math.radians(a + (180 / lugs if s > 0 else 0))
                        p.box((deep * 1.4, wide * 0.46, r * (0.2 if kind == "mud" else 0.16)), (math.cos(b) * r * 0.99, s * wide * 0.25, -math.sin(b) * r * 0.99), (0, math.degrees(b), 0), tyre, 0.004)
            elif kind == "slick":
                for s in (-0.18, 0.18):
                    p.ring(r * 0.975, r * 0.02, (0, s * wide, 0), axis="y", mat=tyre, sides=4)
            p.cyl(r * 0.57, wide * 0.72, axis="y", mat="dark", seg=20, bevel=0)
            p.lathe([(r * 0.58, 0), (r * 0.58, wide * 0.1), (r * 0.5, wide * 0.12), (r * 0.42, wide * 0.02), (0, wide * 0.02)], (0, out * wide * 0.36, 0), axis="y" if out > 0 else "-y", mat=hub, seg=20)
            p.cyl(r * 0.18, wide * 0.2, (0, out * wide * 0.44, 0), axis="y", mat="steel_dark", seg=10)
            for (x, z, _), _a in ring_of(6 if kind != "cart" else 4, r * 0.32):
                p.cyl(r * 0.05, wide * 0.1, (x, out * wide * 0.42, z), axis="y", mat="steel", seg=6, bevel=0)
        self._placed(turned, Matrix.Translation(Vector(at)))

    def track(self, wheels, wide, at=(0, 0, 0), link=0.06, thick=0.028, mat="rubber", grouser=0.5, wheel_mat="steel_dark", hub="paint_dark", out=1, fill=True):
        """A whole caterpillar track that runs. `wheels` is a list of (x, z, radius) for the wheels inside it, and the belt is
        pulled tight round them. `at` is its middle, and `out` is the side that shows, 1 for left and -1 for right."""
        name = "%s_track_%d" % (self.name, len([p for p in self.whole.parts if "_track_" in p.name]))
        holder = self.part(name, at)
        # The outline round the wheels.
        spots = []
        for x, z, r in wheels:
            spots += [(x + math.cos(math.tau * i / 40) * (r + thick / 2), z + math.sin(math.tau * i / 40) * (r + thick / 2)) for i in range(40)]
        line = _outline(spots)
        lengths = [math.dist(a, b) for a, b in zip(line, line[1:] + line[:1])]
        around = sum(lengths)
        count = max(8, round(around / link))
        step = around / count

        def spot(far):
            far %= around
            for i, long in enumerate(lengths):
                if far <= long:
                    a, b = line[i], line[(i + 1) % len(line)]
                    return a[0] + (b[0] - a[0]) * far / long, a[1] + (b[1] - a[1]) * far / long
                far -= long
            return line[0]
        for frame in range(4):
            belt = holder.part("%s_belt_%d" % (name, frame))
            belt.moves["belt"] = [frame, 4, step]
            for i in range(count):
                # The outline runs anticlockwise from the left side, so the bottom runs backwards as it drives forwards.
                far = (i - frame / 4) * step
                (x0, z0), (x1, z1) = spot(far - step * 0.42), spot(far + step * 0.42)
                mid, turn = ((x0 + x1) / 2, (z0 + z1) / 2), math.degrees(math.atan2(z1 - z0, x1 - x0))
                belt.box((step * 0.86, wide, thick), (mid[0], 0, mid[1]), (0, -turn, 0), mat, 0)
                if grouser:
                    nx, nz = math.sin(math.radians(turn)), -math.cos(math.radians(turn))
                    belt.box((step * 0.3, wide * 0.94, thick * grouser), (mid[0] + nx * thick * 0.6, 0, mid[1] + nz * thick * 0.6), (0, -turn, 0), mat, 0)
        for i, (x, z, r) in enumerate(wheels):
            w = holder.part("%s_wheel_%d" % (name, i), (x, 0, z))
            w.rolls(r)
            w.cyl(r * 0.96, wide * 0.8, axis="y", mat=wheel_mat, seg=20)
            w.cyl(r * 0.6, wide * 0.9, axis="y", mat=hub, seg=14)
            w.cyl(r * 0.25, wide * 1.0, axis="y", mat="steel", seg=8)
            if r > 0.05:
                for (px, pz, _), _a in ring_of(5, r * 0.43):
                    w.cyl(r * 0.07, wide * 0.94, (px, 0, pz), axis="y", mat="steel", seg=6, bevel=0)
        if fill and len(wheels) > 1:
            inner = _outline([(x + math.cos(math.tau * i / 16) * r * 0.72, z + math.sin(math.tau * i / 16) * r * 0.72) for x, z, r in wheels for i in range(16)])
            holder.slab(inner, wide * 0.5, plane="xz", mat="dark", bevel=0)
        return holder

    # ---- How it moves ----

    def rolls(self, r):
        """Turns about its own y as the machine goes along, like a wheel of this radius."""
        self.moves["rolls"] = r

    def spins(self, axis, per_second):
        """Turns all the time, this many times a second: a fan, a rotor, a radar dish."""
        self.moves["spins"] = [axis, per_second]

    def swings(self, axis, by, phase=0.0, how="wave"):
        """Swings while the machine walks, by so many degrees each way. `phase` is where in the step it starts, from 0 to 1.
        `how` is "wave", or "lift" to only go one way and rest in between. Call it more than once to add them up."""
        self.moves.setdefault("swings", []).append([axis, by, phase, how])

    def bobs(self, by, phase=0.0):
        """Sinks as the legs go apart and rises as they pass, so that the feet stay on the ground."""
        self.moves["bobs"] = [by, phase]

    def sways(self, axis, by, seconds, phase=0.0):
        """Rocks gently all the time, walking or not: a tail, an aerial, ears."""
        self.moves["sways"] = [axis, by, seconds, phase]

    # ---- Inside ----

    def _bevel(self, asked, least):
        return asked if asked is not None else min(least * 0.14, 0.014)

    def _placed(self, make, base):
        """Runs `make` on a spare part, and puts what it made here, moved."""
        spare = Part(self.whole, "spare", (0, 0, 0), (0, 0, 0), None)
        make(spare)
        first = len(self.verts)
        turn = base.to_3x3()
        self.verts += [base @ v for v in spare.verts]
        self.faces += [tuple(i + first for i in f) for f in spare.faces]
        self.normals += [[(turn @ n).normalized() for n in f] for f in spare.normals]
        self.mats += spare.mats
        self.wear += spare.wear
        self.tone += spare.tone

    def _solid(self, points, faces, at, turn, mat, bevel, base=None, sharp=math.radians(30), split=False):
        assert mat in PALETTE, "%s: there's no material called %s" % (self.whole.name, mat)
        bm = bmesh.new()
        spots = [bm.verts.new(p) for p in points]
        for f in faces:
            try:
                bm.faces.new([spots[i] for i in f])
            except ValueError:
                pass
        bm.normal_update()
        worn = bm.faces.layers.int.new("worn")
        if bevel > 0.0005:
            edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > sharp]
            if edges:
                least = min((e.calc_length() for e in edges), default=1)
                made = bmesh.ops.bevel(bm, geom=edges, offset=min(bevel, least * 0.4 if not split else least * 0.45), segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
                for f in made["faces"]:
                    f[worn] = 1
        bm.normal_update()
        if split:      # A face with notches in it has to be cut up before anything else can use it.
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
            bm.normal_update()
            # A bevel that's too wide for a thin, bent outline folds the flat sides over. Then a narrower one has to do.
            if bevel > 0 and any(f.normal.z * f.calc_center_median().z < 0 and abs(f.normal.z) > 0.9 and f.calc_area() > 1e-8 for f in bm.faces):
                bm.free()
                return self._solid(points, faces, at, turn, mat, bevel / 2 if bevel > 0.002 else 0, base, sharp, split)
        move = Matrix.Translation(Vector(at)) @ _turned(turn) @ (base or Matrix.Identity(4))
        spin = move.to_3x3()
        first = len(self.verts)
        bm.verts.index_update()
        self.verts += [move @ v.co for v in bm.verts]
        tone = self.whole.luck.random()
        area = {f: f.calc_area() for f in bm.faces}
        for f in bm.faces:
            self.faces.append(tuple(v.index + first for v in f.verts))
            self.mats.append(mat)
            self.wear.append(f[worn])
            self.tone.append(tone)
            corners = []
            for v in f.verts:
                total = Vector()
                for g in v.link_faces:
                    if g.normal.dot(f.normal) > SMOOTH:
                        total += g.normal * area[g]
                corners.append((spin @ (total if total.length > 1e-9 else f.normal)).normalized())
            self.normals.append(corners)
        bm.free()
        return self


def _outline(points):
    """The convex outline round some points, anticlockwise."""
    points = sorted(set((round(x, 5), round(y, 5)) for x, y in points))

    def half(line):
        out = []
        for p in line:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(points) + half(points[::-1])


class Whole:
    """One model: its parts, and its joints."""

    def __init__(self, name):
        self.name, self.parts, self.joints = name, [], []
        self.luck = random.Random(name)
        self.root = self._add("whole", (0, 0, 0), (0, 0, 0), None)

    def _add(self, name, at, turn, parent):
        assert all(p.name != name for p in self.parts), "%s has two parts called %s" % (self.name, name)
        made = Part(self, name, at, turn, parent)
        self.parts.append(made)
        return made

    def part(self, name, at=(0, 0, 0), turn=(0, 0, 0)):
        """A part that moves by itself."""
        return self.root.part(name, at, turn)

    def joint(self, name, at, turn=(0, 0, 0), on=None):
        """A place where something else joins on, or a shot leaves from. `on` is the part that carries it."""
        self.joints.append((name, at, turn, on or self.root))

    def __getattr__(self, name):
        # Shapes can be added to the model itself, where nothing has to move.
        return getattr(self.__dict__["root"], name)

    # ---- Into Blender ----

    def make(self, ground=True):
        """Makes Blender objects of it, shades them, and gives back the top one."""
        made = {}
        tree = self._tree()
        for part in self.parts:
            thing = bpy.data.objects.new(part.name, self._mesh(part, tree, ground) if part.faces else None)
            bpy.context.collection.objects.link(thing)
            thing.matrix_local = part.local
            if part.parent:
                thing.parent = made[part.parent]
            if part.moves:
                thing["moves"] = json.dumps(part.moves)
            made[part] = thing
        for name, at, turn, on in self.joints:
            thing = bpy.data.objects.new("joint_" + name, None)
            bpy.context.collection.objects.link(thing)
            thing.matrix_local = Matrix.Translation(Vector(at)) @ _turned(turn)
            thing.parent = made[on]
        return made[self.root]

    def _tree(self):
        spots, faces = [], []
        for part in self.parts:
            if part.moves.get("belt", [0])[0] > 0:
                continue
            world, first = part.world(), len(spots)
            spots += [world @ v for v in part.verts]
            for face, mat in zip(part.faces, part.mats):
                if "clear" not in PALETTE[mat]:
                    faces.append([i + first for i in face])
        return BVHTree.FromPolygons(spots, faces) if faces else None

    def _mesh(self, part, tree, ground):
        mesh = bpy.data.meshes.new(part.name)
        mesh.from_pydata([tuple(v) for v in part.verts], [], part.faces)
        names = sorted(set(part.mats))
        for name in names:
            mesh.materials.append(_material(name))
        for face, mat in zip(mesh.polygons, part.mats):
            face.material_index = names.index(mat)
            face.use_smooth = True
        mesh.normals_split_custom_set([tuple(n) for f in part.normals for n in f])
        paint = mesh.color_attributes.new("Shade", "FLOAT_COLOR", "CORNER")
        world = part.world()
        turn = world.to_3x3()
        seen, values = {}, []
        for face, corners, wear, tone in zip(part.faces, part.normals, part.wear, part.tone):
            middle = None
            for i, n in zip(face, corners):
                key = (i, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if key not in seen:
                    at, out = world @ part.verts[i], (turn @ n).normalized()
                    if _buried(at, out, tree):
                        # Dark would spread from here along the whole face, even where it shows.
                        if middle is None:
                            middle = world @ (sum((part.verts[j] for j in face), Vector()) / len(face))
                        nearest = next((p for p in (at.lerp(middle, step / 5) for step in range(1, 6)) if not _buried(p, out, tree)), None)
                        values += [_open_to_light(nearest, out, tree, ground) if nearest else 0.0, float(wear), tone, 1.0]
                        continue
                    seen[key] = _open_to_light(at, out, tree, ground)
                values += [seen[key], float(wear), tone, 1.0]
        paint.data.foreach_set("color", values)
        mesh.color_attributes.active_color = paint
        return mesh


RAYS = 20
FAR = 0.34


def _spray():
    """Directions spread over the top half of a ball, more of them near the middle."""
    out = []
    for i in range(RAYS):
        u = (i + 0.5) / RAYS
        a = math.pi * (3 - math.sqrt(5)) * i
        out.append(Vector((math.cos(a) * math.sqrt(u), math.sin(a) * math.sqrt(u), math.sqrt(1 - u))))
    return out


SPRAY = _spray()


def _buried(at, normal, tree):
    """Whether a point is inside another solid. From in there, most ways out go through the back of a face."""
    if not tree:
        return False
    turn = Vector((0, 0, 1)).rotation_difference(normal)
    backs = 0
    for ray in (SPRAY[0], SPRAY[5], SPRAY[9]):
        way = turn @ ray
        hit = tree.ray_cast(at + normal * 0.004, way, 10.0)
        backs += hit[0] is not None and hit[1].dot(way) > 0
    return backs >= 2


def _open_to_light(at, normal, tree, ground):
    """How much of the sky a point can see, from 0 to 1."""
    turn = Vector((0, 0, 1)).rotation_difference(normal)
    start = at + normal * 0.004
    shut = 0.0
    for ray in SPRAY:
        way = turn @ ray
        far = FAR
        if tree:
            hit = tree.ray_cast(start, way, FAR)
            if hit[0] is not None:
                far = hit[3]
        if ground and way.z < -0.01:
            far = min(far, max(start.z, 0) / -way.z)
        shut += (1 - far / FAR) ** 0.7 if far < FAR else 0
    return max(1.0 - shut / RAYS * 1.15, 0.0)


def _linear(text):
    out = []
    for i in (1, 3, 5):
        c = int(text[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def _material(name):
    """What it looks like in Blender. The game has its own version of each, by the same name."""
    found = bpy.data.materials.get(name)
    if found:
        return found
    facts = PALETTE[name]
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    nodes, links = made.node_tree.nodes, made.node_tree.links
    skin = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shade = nodes.new("ShaderNodeVertexColor")
    shade.layer_name = "Shade"
    split = nodes.new("ShaderNodeSeparateColor")
    links.new(shade.outputs["Color"], split.inputs[0])

    def maths(what, a, b, c=None):
        n = nodes.new("ShaderNodeMath")
        n.operation = what
        n.use_clamp = what in ("MULTIPLY_ADD",)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                links.new(v, n.inputs[i])
        return n.outputs[0]
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 26
    noise.inputs["Detail"].default_value = 4
    chips = maths("MULTIPLY_ADD", maths("SUBTRACT", noise.outputs[0], 0.62 - 0.32 * facts["wear"]), 9.0, 0.0)
    chips = maths("MULTIPLY", maths("MULTIPLY", chips, split.outputs[1]), 1.0 if facts["wear"] > 0 else 0.0)
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    colour = _linear(facts["colour"])
    mix.inputs[6].default_value = colour
    mix.inputs[7].default_value = _linear(facts["under"])
    links.new(chips, mix.inputs[0])
    # Darker where little light gets in, and each piece a shade of its own.
    level = maths("MULTIPLY", maths("ADD", maths("MULTIPLY", split.outputs[0], 0.72), 0.28), maths("ADD", maths("MULTIPLY", split.outputs[2], 0.16), 0.92))
    dim = nodes.new("ShaderNodeMix")
    dim.data_type = "RGBA"
    dim.blend_type = "MULTIPLY"
    dim.inputs[0].default_value = 1
    links.new(mix.outputs[2], dim.inputs[6])
    links.new(level, dim.inputs[7])
    links.new(dim.outputs[2], skin.inputs["Base Color"])
    skin.inputs["Metallic"].default_value = facts["metal"] * 0.8
    skin.inputs["Roughness"].default_value = facts["rough"]
    if "glow" in facts:
        skin.inputs["Emission Color"].default_value = colour
        skin.inputs["Emission Strength"].default_value = facts["glow"]
    if "clear" in facts:
        skin.inputs["Alpha"].default_value = facts["clear"]
    return made
