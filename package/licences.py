"""Prints the licences of everything the finished game contains that somebody else wrote.

    python3 package/licences.py <godot> [what Rust builds for, if not this computer] [its features, if not the usual]

Their authors ask for this to go wherever their work does.
"""

import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).parent


def run(*command):
    return subprocess.run(command, capture_output=True, text=True, check=True, cwd=HERE.parent).stdout


def libraries(how):
    """Every Rust library that ends up in the game, leaving out what only helps to build it."""
    used = set(run("cargo", "tree", "--locked", "-p", "bridge", "-e", "normal", "--prefix", "none", "-f", "{p}", *how).splitlines())
    used = {tuple(line.split()[:2]) for line in used if line}
    about = json.loads(run("cargo", "metadata", "--locked", "--format-version", "1"))
    # Luau itself is inside a library that only the build uses.
    luau = any(name == "mlua" for name, _ in used)
    return [each for each in sorted(about["packages"], key=lambda p: p["name"])
            if each["source"] and ((each["name"], "v" + each["version"]) in used or (luau and each["name"] == "luau0-src"))]


def main():
    print("Shedload contains work by other people. This is what it is, and the terms it comes under.\n")
    print("==== Godot Engine, https://godotengine.org ====\n")
    print(run(sys.argv[1], "--headless", "--script", str(HERE.resolve() / "godot_licences.gd")).split("LICENCES START HERE\n", 1)[1])
    print("==== The Rust standard library, https://github.com/rust-lang/rust ====\n\nMIT or Apache-2.0\n")
    how = ["--target", sys.argv[2]] if len(sys.argv) > 2 else []
    if len(sys.argv) > 3:
        how += ["--no-default-features", "--features", sys.argv[3]]
    for each in libraries(how):
        print(f"==== {each['name']} {each['version']}, {each['repository']} ====\n\n{each['license']}\n")
        folder = pathlib.Path(each["manifest_path"]).parent
        for file in sorted(f for f in folder.rglob("*") if f.is_file() and f.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "COPYRIGHT"))):
            print(file.read_text(errors="replace"))


main()
