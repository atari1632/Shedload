#!/usr/bin/env python3
"""Builds the game's 3D models, with Blender.

    python3 models/build.py                      every model
    python3 models/build.py foe_mite 'arm_*'     some of them
    python3 models/build.py --look foe_mite      builds it, and saves a picture of it from four sides
    python3 models/build.py --grid small.png 'piece_*'     builds them, and saves one picture of all of them, small
    python3 models/build.py --check              finds shapes that are inside out
    python3 models/build.py --names              what there is
    python3 models/build.py --textures           makes the ground's textures and the world map instead, in game/land

Models go in game/models, and pictures in models/looks. It needs Blender 5, as a program or
from Flathub.
"""
import argparse
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
LOOKS = os.path.join(HERE, "looks")
BLENDER = ["blender"] if shutil.which("blender") else ["flatpak", "run", "--filesystem=" + os.path.dirname(HERE), "org.blender.Blender"]


def blender(job):
    """Runs one Blender, once there's room for it. However many builds are going, only four run at a time."""
    os.makedirs(LOOKS, exist_ok=True)
    slot = None
    while slot is None:
        for i in range(4):
            trying = open(os.path.join(LOOKS, ".slot%d" % i), "w")
            try:
                fcntl.flock(trying, fcntl.LOCK_EX | fcntl.LOCK_NB)
                slot = trying
                break
            except OSError:
                trying.close()
        else:
            time.sleep(0.2)
    try:
        return run(job)
    finally:
        slot.close()


def run(job, script="inside_blender.py"):
    done = subprocess.run(BLENDER + ["--background", "--threads", "4", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, script), "--", json.dumps(job)], capture_output=True, text=True)
    return done.stdout + (done.stderr if done.returncode else "")


def pixels(name):
    """What it looked like in the first game, if that's in the folder beside this one, or wherever FIRST_GAME says."""
    from PIL import Image
    art = os.path.join(os.environ.get("FIRST_GAME") or os.path.join(HERE, "..", "..", "MechGame"), "game", "art")
    kind, own = name.split("_", 1)
    found = []
    for view in ("front", "back"):
        file = os.path.join(art, "machines", "%s_%s.png" % (name, view))
        if os.path.exists(file):
            facts = json.load(open(os.path.join(art, "machines", "joints.json")))[name][view]
            whole = Image.open(file).convert("RGBA")
            found.append(whole.crop((0, 0, facts["wide"], whole.height)))
    if not found and os.path.exists(os.path.join(art, "icons", own + ".png")):
        found.append(Image.open(os.path.join(art, "icons", own + ".png")).convert("RGBA"))
    return [f.crop(f.getbbox()) for f in found]


def sheet(name, size):
    """Puts the four pictures side by side, after the pixel art."""
    from PIL import Image, ImageDraw
    views = [os.path.join(LOOKS, "%s.%s.png" % (name, v)) for v in ("front", "back", "side", "far")]
    if not all(map(os.path.exists, views)):
        return None
    old = pixels(name)
    half = size // 2
    left = half if old else 0
    paper = Image.new("RGB", (left + size * len(views), size + 16), (88, 100, 78))
    for i, one in enumerate(old):
        times = max(1, min((half - 8) // one.width, (half - 8) // one.height))
        big = one.resize((one.width * times, one.height * times), Image.NEAREST)
        paper.paste(big, ((half - big.width) // 2, 16 + i * half + (half - big.height) // 2), big)
    for i, view in enumerate(views):
        paper.paste(Image.open(view).convert("RGB"), (left + i * size, 16))
        os.remove(view)
    ImageDraw.Draw(paper).text((6, 2), name, fill=(255, 240, 200))
    out = os.path.join(LOOKS, name + ".png")
    paper.save(out)
    return out


def grid(names, out, size):
    """One picture of many, each beside its pixel art."""
    from PIL import Image, ImageDraw
    wide, high = size + size // 2, size + 14
    columns = max(1, min(len(names), 1600 // wide))
    paper = Image.new("RGB", (columns * wide, -(-len(names) // columns) * high), (88, 100, 78))
    pen = ImageDraw.Draw(paper)
    for i, name in enumerate(names):
        x, y = i % columns * wide, i // columns * high
        for one in pixels(name)[:1]:
            times = max(1, min((size // 2 - 6) // one.width, size // one.height))
            big = one.resize((one.width * times, one.height * times), Image.NEAREST)
            paper.paste(big, (x + (size // 2 - big.width) // 2, y + 14 + (size - big.height) // 2), big)
        view = os.path.join(LOOKS, name + ".front.png")
        if os.path.exists(view):
            paper.paste(Image.open(view).convert("RGB"), (x + size // 2, y + 14))
            os.remove(view)
        pen.text((x + 3, y + 1), name.split("_", 1)[1][:28], fill=(255, 240, 200))
    paper.save(out)
    print("See %s, %dx%d" % (os.path.abspath(out), *paper.size))


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("names", nargs="*")
    ask.add_argument("--look", action="store_true")
    ask.add_argument("--grid")
    ask.add_argument("--names", dest="list", action="store_true")
    ask.add_argument("--size", type=int, default=0)
    ask.add_argument("--jobs", type=int, default=0)
    ask.add_argument("--textures", action="store_true")
    ask.add_argument("--check", action="store_true")
    asked = ask.parse_args()
    if asked.textures:
        print(run({}, "country.py"))
        return
    if asked.check:
        said = "\n".join(l for l in blender({"do": "check"}).splitlines() if l.startswith(("INSIDE", "SKIPPED")) or "checked" in l or "Error" in l)
        print(said)
        sys.exit(1 if "INSIDE" in said or "checked" not in said else 0)
    if asked.list:
        print(blender({"do": "list"}))
        return
    # The game reads the colours from its own folder.
    shutil.copy(os.path.join(HERE, "palette.json"), os.path.join(HERE, "..", "game", "app", "machines", "palette.json"))
    size = asked.size or (150 if asked.grid else 360)
    jobs = asked.jobs or (4 if not asked.names else 1 if len(asked.names) == 1 and "*" not in asked.names[0] else 2)
    views = ["front"] if asked.grid else ["front", "back", "side", "far"] if asked.look else []
    chunks = [{"do": "make", "ask": asked.names or ["*"], "chunk": i, "of": jobs, "looks": LOOKS, "views": views, "size": size} for i in range(jobs)]
    made, failed, skipped = [], 0, set()
    with ThreadPoolExecutor(jobs) as pool:
        for said in pool.map(blender, chunks):
            showing = "MADE" not in said
            for line in said.splitlines():
                if line.startswith("SKIPPED"):
                    skipped.add(line)
                elif line.startswith("MADE"):
                    showing = False
                    made.append(line.split()[1])
                    print(line)
                elif line.startswith("FAILED"):
                    showing = True
                    failed += 1
                    print(line)
                elif showing or "Error" in line:
                    print(line)
    for line in sorted(skipped):
        print(line)
    if asked.grid and made:
        grid(sorted(made), asked.grid, size)
    elif asked.look:
        for name in sorted(made):
            print("See " + str(sheet(name, size)))
    print("%d made, %d failed" % (len(made), failed))
    sys.exit(1 if failed or not made else 0)


main()
