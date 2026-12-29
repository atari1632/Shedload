#!/usr/bin/env bash
# Builds and starts the game.
set -euo pipefail
cd "$(dirname "$0")"
./prepare.sh
exec tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64 --path game -- "$@"
