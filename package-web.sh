#!/usr/bin/env bash
# Packs the game for browsers: target/Shedload-<version>-web.zip, and the same unpacked in
# target/web/site. The version is the one in bridge/Cargo.toml. See docs/adr/0004.
set -euo pipefail
cd "$(dirname "$0")"
godot=$PWD/tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64
version=$(sed -n 's/^version = "\(.*\)"/\1/p' bridge/Cargo.toml)
made=$PWD/target/Shedload-$version-web.zip
browser=wasm32-unknown-emscripten
# Has to be the very Emscripten that Godot's own web templates were built with. For Godot 4.7
# that's in https://github.com/godotengine/build-containers/blob/4.7/Dockerfile.web
emscripten=docker.io/emscripten/emsdk:4.0.20
# Rust can only build its own library for a browser in a nightly version, so it's always this one.
nightly=nightly-2026-04-15

if ! rust=$(rustc "+$nightly" --print sysroot 2>/dev/null) || [ ! -d "$rust/lib/rustlib/src/rust/library" ]; then
  echo "Rust can't build for browsers yet. Run: rustup toolchain install $nightly --profile minimal -c rust-src" >&2
  exit 1
fi
mkdir -p target/web
./prepare.sh
# There's no Luau in a browser, so the scripts are read now.
cargo run --quiet --locked -p rules --example bake -- game/content.baked
# What's fetched from the internet is fetched here, so that the build needs none of it.
cargo fetch --quiet --locked
cargo "+$nightly" fetch --quiet --locked --manifest-path "$rust/lib/rustlib/src/rust/library/Cargo.toml"
# The flags are from https://godot-rust.github.io/book/toolchain/export-web.html
podman run --rm --network=none --security-opt label=disable \
  -v "$PWD":/src:ro -v "$PWD/target/web":/out -w /src \
  -v "${CARGO_HOME:-$HOME/.cargo}/registry":/cargo/registry:O -v "$rust":/rust:ro \
  -e CARGO_HOME=/cargo -e CARGO_TARGET_DIR=/out -e CARGO_PROFILE_RELEASE_PANIC=abort -e CARGO_PROFILE_RELEASE_STRIP=true \
  -e CARGO_TARGET_WASM32_UNKNOWN_EMSCRIPTEN_RUSTFLAGS="-Clink-args=-sSIDE_MODULE=2 -Cllvm-args=-enable-emscripten-cxx-exceptions=0 -Zdefault-visibility=hidden -Zlink-native-libraries=no -Zemscripten-wasm-eh=false" \
  --entrypoint bash "$emscripten" -ec '
    # This only changes the copy of the library in here. See the top of the patch.
    git -C /cargo/registry/src/index.crates.io-* apply /src/package/godot-rust-web.patch
    PATH=/rust/bin:$PATH exec cargo "$@"' cargo \
  build --quiet --release --locked --offline -p bridge --no-default-features --features web -Zbuild-std=std,panic_abort --target "$browser"

site=target/web/site
rm -rf "$site" "$made"
mkdir -p "$site"
"$godot" --headless --path game --export-release Web "$PWD/$site/index.html" >target/web/export.log 2>&1 || true
# Godot can crash as it closes, after it has done its work, and can also carry on after a mistake.
if grep -E '^(SCRIPT )?ERROR' target/web/export.log || [ ! -f "$site/index.pck" ] || [ ! -f "$site/index.wasm" ] || [ ! -f "$site/bridge.wasm" ]; then
  echo "Godot couldn't export the game. See target/web/export.log." >&2
  exit 1
fi
{
  python3 package/licences.py "$godot" "$browser" web
  printf '==== The change made to godot-rust ====\n\nhttps://github.com/atari1632/Shedload/blob/main/package/godot-rust-web.patch\n\n'
  printf '==== Emscripten and its libraries, https://emscripten.org ====\n\n'
  podman run --rm --network=none --entrypoint bash "$emscripten" -ec '
    cd /emsdk/upstream/emscripten
    cat LICENSE system/lib/libc/musl/COPYRIGHT system/lib/{libcxx,libcxxabi,libunwind,compiler-rt}/LICENSE.TXT'
} >"$site/licences.txt"
(cd "$site" && python3 -m zipfile -c "$made" ./*)
echo "$made"
