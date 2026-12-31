#!/usr/bin/env bash
# Builds the Rust library, and has Godot look over the project if a script, model, picture or
# piece of music is new or changed, or how one is imported.
set -euo pipefail
cd "$(dirname "$0")"
# --locked: only ever the library versions in Cargo.lock.
cargo build --quiet --locked -p bridge
seen=game/.godot/looked_over
if [ ! -f "$seen" ] || [ -n "$(find game \( -name '*.gd' -o -name '*.png' -o -name '*.ogg' -o -name '*.glb' -o -name '*.gdshader' -o -name '*.gdshaderinc' -o -name '*.import' \) -newer "$seen" -print -quit)" ]; then
  # This can crash as it closes, after it has done its work.
  tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64 --headless --path game --import >/dev/null 2>&1 || true
  touch "$seen"
fi
