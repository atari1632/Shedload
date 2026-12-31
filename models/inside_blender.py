"""What build.py runs inside Blender. Don't run it yourself."""
import fnmatch
import glob
import importlib
import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import kit  # noqa: E402

job = json.loads(sys.argv[sys.argv.index("--") + 1])


def path_of(name):
    """chassis_legs goes in chassis/legs.glb."""
    kind, own = name.split("_", 1)
    return os.path.join(HERE, "..", "game", "models", kind, own + ".glb")


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make(name):
    build, ground = kit.MODELS[name]
    whole = kit.Whole(name)
    build(whole)
    return whole, whole.make(ground)


def export(name):
    out = path_of(name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_extras=True, export_yup=True, export_normals=True, export_tangents=False, export_texcoords=False,
        export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False, export_materials="EXPORT", export_image_format="NONE", export_apply=False)


def measure(whole):
    low, high = Vector((9, 9, 9)), Vector((-9, -9, -9))
    faces = 0
    for part in whole.parts:
        if part.moves.get("belt", [0])[0] > 0:
            continue
        world = part.world()
        for v in part.verts:
            p = world @ v
            low = Vector(map(min, low, p))
            high = Vector(map(max, high, p))
        faces += sum(len(f) - 2 for f in part.faces)
    return low, high, faces


def look(name, whole, top):
    """Renders it from the front, the side, behind and above."""
    low, high, _ = measure(whole)
    for part in whole.parts:
        if part.moves.get("belt", [0])[0] > 0:
            bpy.data.objects[part.name].hide_render = True
    middle, size = (low + high) / 2, max((high - low).length, 0.01)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 20
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.resolution_x = scene.render.resolution_y = job["size"]
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.42, 0.47, 0.5, 1)
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.6, 0.1
    sun.rotation_euler = (math.radians(42), math.radians(8), math.radians(20))
    scene.collection.objects.link(sun)
    if kit.MODELS[name][1]:
        floor = bpy.data.meshes.new("floor")
        w = 40
        floor.from_pydata([(-w, -w, 0), (w, -w, 0), (w, w, 0), (-w, w, 0)], [], [(0, 1, 2, 3)])
        grass = bpy.data.materials.new("floor")
        grass.use_nodes = True
        next(n for n in grass.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.13, 0.17, 0.07, 1)
        floor.materials.append(grass)
        scene.collection.objects.link(bpy.data.objects.new("floor", floor))
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = size * 1.02
    scene.collection.objects.link(camera)
    scene.camera = camera
    # The first two are the angles of the pixel art: coming towards you to the right, and going away.
    for view, (around, up) in {"front": (-45, 30), "back": (-135, 30), "side": (-90, 8), "far": (35, 40)}.items():
        if view not in job["views"]:
            continue
        a, b = math.radians(around), math.radians(up)
        way = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
        camera.location = middle + way * 10
        camera.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(job["looks"], "%s.%s.png" % (name, view))
        bpy.ops.render.render(write_still=True)


for file in sorted(glob.glob(os.path.join(HERE, "shapes_*.py"))):
    try:
        importlib.import_module(os.path.basename(file)[:-3])
    except Exception as why:      # Somebody may be in the middle of writing another one.
        print("SKIPPED %s: %s: %s" % (os.path.basename(file), type(why).__name__, why))

def inside_out(whole):
    """The solids whose faces point inwards, all of them or some. The game would show holes there."""
    wrong = []
    for part in whole.parts:
        first = {}

        def top(i):
            while first.setdefault(i, i) != i:
                i = first[i]
            return i
        for face in part.faces:
            for i in face[1:]:
                first[top(i)] = top(face[0])
        solids = {}
        for face, mat in zip(part.faces, part.mats):
            solids.setdefault(top(face[0]), []).append((face, mat))
        for faces in solids.values():
            edges = [(a, b) for face, _ in faces for a, b in zip(face, face[1:] + face[:1])]
            if {(b, a) for a, b in edges} != set(edges):
                if len(edges) != len(set(edges)) and not faces[0][1].startswith("leaf"):      # Blades of grass have two fronts.
                    wrong.append("%s: some faces of a %s shape" % (part.name, faces[0][1]))
                continue      # It's open, like a leaf.
            middle = part.verts[faces[0][0][0]]
            volume = sum((part.verts[f[0]] - middle).dot((part.verts[f[i]] - middle).cross(part.verts[f[i + 1]] - middle)) for f, _ in faces for i in range(1, len(f) - 1))
            if volume < -1e-9:
                wrong.append("%s: a %s shape at %.2f, %.2f, %.2f" % (part.name, faces[0][1], *(sum((part.verts[i] for f, _ in faces for i in f), Vector()) / sum(len(f) for f, _ in faces))))
    return wrong


if job["do"] == "check":
    for name in sorted(kit.MODELS):
        whole = kit.Whole(name)
        kit.MODELS[name][0](whole)
        for each in inside_out(whole):
            print("INSIDE OUT %s, %s" % (name, each))
    print("%d models checked" % len(kit.MODELS))
elif job["do"] == "list":
    print("\n".join(sorted(kit.MODELS)))
else:
    names = [n for n in sorted(kit.MODELS) if any(fnmatch.fnmatch(n, a) for a in job["ask"])]
    for name in names[job["chunk"]::job["of"]]:
        began = time.time()
        clear()
        try:
            whole, top = make(name)
            low, high, faces = measure(whole)
            export(name)
            if job["views"]:
                look(name, whole, top)
            print("MADE %-28s %5d triangles  x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f  %.1fs" % (name, faces, low.x, high.x, low.y, high.y, low.z, high.z, time.time() - began))
        except Exception:
            import traceback
            print("FAILED %s\n%s" % (name, traceback.format_exc(limit=-4)))
