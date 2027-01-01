#!/usr/bin/env bash
# Packs the game for 64-bit Windows 10 or later, with nothing to install:
# target/Shedload-<version>-windows-x86_64.zip. The version is the one in bridge/Cargo.toml.
set -euo pipefail
cd "$(dirname "$0")"
godot=$PWD/tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64
version=$(sed -n 's/^version = "\(.*\)"/\1/p' bridge/Cargo.toml)
made=$PWD/target/Shedload-$version-windows-x86_64.zip
windows=x86_64-pc-windows-gnu
# The Debian that builds the Linux rules has no compiler for Windows, so a picture with one is made
# from it the first time. Delete it with podman rmi to make it afresh.
image=localhost/shedload-windows

./prepare.sh
mkdir -p target/windows
if ! rustup target list --installed | grep -qx "$windows"; then
  echo "Rust can't build for Windows yet. Run: rustup target add $windows" >&2
  exit 1
fi
podman image exists "$image" || podman build --quiet -t "$image" -f package/windows.Containerfile package
# What's fetched from the internet is fetched here, so that the build needs none of it.
cargo fetch --quiet --locked
in_image() {
  podman run --rm --network=none --security-opt label=disable \
    -v "$PWD":/src:ro -v "$PWD/target/windows":/out -w /src \
    -v "${CARGO_HOME:-$HOME/.cargo}/registry":/cargo/registry:O -v "$(rustc --print sysroot)":/rust:ro \
    -e CARGO_HOME=/cargo -e CARGO_TARGET_DIR=/out -e PATH=/rust/bin:/usr/bin:/bin \
    -e CARGO_PROFILE_RELEASE_STRIP=true \
    -e CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=x86_64-w64-mingw32-gcc \
    -e CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS=-Ctarget-feature=+crt-static \
    -e CXXSTDLIB_x86_64_pc_windows_gnu=static:-bundle=stdc++ \
    --entrypoint "$1" "$image" "${@:2}"
}
in_image cargo build --quiet --release --locked --offline -p bridge --target "$windows"
# Windows has none of the compiler's own libraries, so all of them have to be inside ours.
imports=$(in_image x86_64-w64-mingw32-objdump -p "/out/$windows/release/bridge.dll" | sed -n 's/.*DLL Name: //p')
if grep -i '^lib' <<<"$imports"; then
  echo "The rules need the libraries above, which Windows doesn't have." >&2
  exit 1
fi

folder=target/windows/Shedload
rm -rf "$folder" "$made"
mkdir -p "$folder"
"$godot" --headless --path game --export-release Windows "$PWD/$folder/Shedload.exe" >target/windows/export.log 2>&1 || true
# Godot can crash as it closes, after it has done its work, and can also carry on after a mistake.
if grep -E '^(SCRIPT )?ERROR' target/windows/export.log || [ ! -f "$folder/Shedload.exe" ] || [ ! -f "$folder/Shedload.pck" ] || [ ! -f "$folder/bridge.dll" ]; then
  echo "Godot couldn't export the game. See target/windows/export.log." >&2
  exit 1
fi
{
  python3 package/licences.py "$godot" "$windows"
  printf '==== The MinGW-w64 runtime and winpthreads, https://www.mingw-w64.org ====\n\n'
  in_image cat /usr/share/doc/mingw-w64-common/copyright
} >"$folder/licences.txt"
(cd target/windows && python3 -m zipfile -c "$made" Shedload/)
echo "$made"
