#!/usr/bin/env bash
# Packs the game into one file that runs on most 64-bit Linux computers, with nothing to install:
# target/Shedload-<version>-x86_64.AppImage. The version is the one in bridge/Cargo.toml.
set -euo pipefail
cd "$(dirname "$0")"
godot=$PWD/tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64
version=$(sed -n 's/^version = "\(.*\)"/\1/p' bridge/Cargo.toml)
made=$PWD/target/Shedload-$version-x86_64.AppImage
# A program only runs where the C library is at least as new as the one it was built with, so the
# rules are built on Debian 12. Any picture of it will do that has a C++ compiler in it.
debian=docker.io/library/node:22
newest=2.36

./prepare.sh
mkdir -p target/appimage
# What's fetched from the internet is fetched here, so that the build needs none of it.
cargo fetch --quiet --locked
podman run --rm --network=none --security-opt label=disable \
  -v "$PWD":/src:ro -v "$PWD/target/appimage":/out -w /src \
  -v "${CARGO_HOME:-$HOME/.cargo}/registry":/cargo/registry:O -v "$(rustc --print sysroot)":/rust:ro \
  -e CARGO_HOME=/cargo -e CARGO_TARGET_DIR=/out -e PATH=/rust/bin:/usr/bin:/bin \
  --entrypoint cargo "$debian" build --quiet --release --locked --offline -p bridge
needs=$(objdump -T target/appimage/release/libbridge.so | grep -oP 'GLIBC_\K[0-9.]+' | sort -V | tail -1)
if [ "$(printf '%s\n' "$needs" "$newest" | sort -V | tail -1)" != "$newest" ]; then
  echo "The rules need version $needs of the C library, and many computers only have $newest." >&2
  exit 1
fi

folder=target/appimage/folder
rm -rf "$folder"
mkdir -p "$folder/usr/bin" "$folder/usr/share/doc/shedload"
"$godot" --headless --path game --export-release Linux "$PWD/$folder/usr/bin/shedload" >target/appimage/export.log 2>&1 || true
# Godot can crash as it closes, after it has done its work, and can also carry on after a mistake.
if grep -E '^(SCRIPT )?ERROR' target/appimage/export.log || [ ! -f "$folder/usr/bin/shedload.pck" ] || [ ! -f "$folder/usr/bin/libbridge.so" ]; then
  echo "Godot couldn't export the game. See target/appimage/export.log." >&2
  exit 1
fi
strip "$folder/usr/bin/libbridge.so"
cp package/AppRun package/shedload.desktop "$folder"
cp game/icon.png "$folder/shedload.png"
python3 package/licences.py "$godot" >"$folder/usr/share/doc/shedload/licences.txt"
ARCH=x86_64 appimagetool --no-appstream --runtime-file tools/appimage/runtime-x86_64 "$folder" "$made" >target/appimage/pack.log 2>&1 || { cat target/appimage/pack.log >&2; exit 1; }
echo "$made"
