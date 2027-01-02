# Developing Shedload

How to build, release and poke at the game. To just play it, see the [README](../README.md).

It began as a pixel-art game, which is finished with. That version is still in this repository's history, up to commit `b038566`. This is the one that's carried on.

## Build it yourself

This needs 64-bit Linux. You need [Rust](https://rustup.rs) 1.95 or later, a C++ compiler, and two downloads that aren't in the repository:

| Download | Put it in | Needed for |
|---|---|---|
| [Godot 4.7.2](https://godotengine.org/download/archive/), the standard Linux x86_64 version | `tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64` | Everything |
| [Luau 0.751](https://github.com/luau-lang/luau/releases/tag/0.751), the Linux tools | `tools/luau-0.751/luau-analyze` | `./check.sh` only |

Both files must be executable. The models come ready-made, so you don't need Blender to play. Then run one of these:

```bash
./play.sh          # the game
./play.sh unlocked # the same, in a separate garage with three of every component and every road open
./check.sh         # every test, in under a minute
```

The first start takes a few minutes, because it builds the rules and reads in the models.

To go straight to a practice battle, name any of its parts, each as a list of components. Something plain goes wherever you name nothing. The same seed always gives the same map. The released game takes the same words:

```bash
./play.sh mission=warden chassis=crawler body=bulwark left=autocannon,twin_barrel,belt right=harpoon seed=4
```

Saves are where the [README](../README.md#saving) says. Each has its own unlocked garage, in `unlocked` inside it. In a debug build, such as `./play.sh`, you can also open it with "Unlock everything" in the garage. A release only has that button if you start it with `unlocked`. A file that can't be read is renamed, never deleted. The volumes, the picture, and which save you last played are in `settings.cfg`.

## Make a release

```bash
./package.sh
```

This makes `target/Shedload-<version>-x86_64.AppImage`. The version comes from `bridge/Cargo.toml`. It takes about two minutes the first time and ten seconds after that, and needs a few more things:

| What | Where it goes |
|---|---|
| Godot 4.7.2's export templates, from the same page as Godot. Only `version.txt` and `linux_release.x86_64` are used, and `windows_release_x86_64.exe` for Windows. The web has two of its own, below | `~/.local/share/godot/export_templates/4.7.2.stable/` |
| [The AppImage runtime](https://github.com/AppImage/type2-runtime/releases/tag/20251108), `runtime-x86_64` | `tools/appimage/` |
| [appimagetool](https://github.com/AppImage/appimagetool) and Podman | Anywhere your shell finds programs |

The rules are built inside Debian 12, so that the game also runs on systems older than yours.

For Windows, run this:

```bash
./package-windows.sh
```

This makes `target/Shedload-<version>-windows-x86_64.zip`, for 64-bit Windows 10 or later. It needs Godot and its templates as above, Podman, and Rust's Windows library, which `rustup target add x86_64-pc-windows-gnu` adds. The first run also fetches the MinGW compiler from Debian into a Podman image of its own.

## Make the web version

```bash
./package-web.sh
```

This makes `target/Shedload-<version>-web.zip`, and the same unpacked in `target/web/site`. It needs Godot and Podman as above, and:

| What | Where it goes |
|---|---|
| From the same export templates, `web_dlink_nothreads_release.zip` and `web_dlink_nothreads_debug.zip` | `~/.local/share/godot/export_templates/4.7.2.stable/` |
| The nightly Rust named in `package-web.sh`, with its source | `rustup toolchain install nightly-2026-04-15 --profile minimal -c rust-src` |

The first run also fetches Emscripten, about 2 GB, as a Podman image. It has to be the version that Godot's own templates were built with, so look it up again with every new Godot. [ADR 0004](adr/0004-the-web-version-is-the-same-game.md) says what's different in a browser, and why.

`package/godot-rust-web.patch` mends godot-rust 0.5.6, which can't be built for browsers. The next version won't need it.

To try it, serve the folder and open <http://localhost:8060>:

```bash
python3 -m http.server 8060 --bind 127.0.0.1 --directory target/web/site
```

The words that `./play.sh` takes go in the address: `http://localhost:8060/?mission=warden&seed=4`, or `?unlocked`.

To see what a browser will show without making any of this, start the game or `shoot.gd` with `--rendering-method gl_compatibility`.

### Put it on the web

1. Once only: in the repository's **Settings**, under **Pages**, set **Source** to **GitHub Actions**.
2. Add the web zip to a release.
3. In the **Actions** tab, run **Put it on the web**, or run `gh workflow run pages.yml`.

It's then at <https://atari1632.github.io/Shedload/>. Nothing puts it there by itself. GitHub asks that Pages stay under about 100 GB a month, which is roughly 1,000 first visits.

## Find your way around

| Path | What it is |
|---|---|
| [core-gameplay.md](../core-gameplay.md) | The design, and the reasons for it |
| [CONTEXT.md](../CONTEXT.md) | What each term means |
| [docs/decisions.md](decisions.md) | Choices made along the way, and how hard each is to undo |
| [docs/adr](adr) | Technical decisions |
| `rules/` | All the rules, in Rust, with automatic players in `rules/examples` |
| `bridge/` | Connects the rules to Godot |
| `game/` | The Godot project, which only draws and takes clicks. Screens are in `game/app`, and what they share is in `game/ui` |
| `package/` | What the three release scripts use beside the game, such as the script that gathers other people's licences |
| `models/` | Every model, as a short Python script that Blender builds |
| `sound/` | The sounds as they came from PixelLab, and the scripts that turn them into the game's |
| `game/content/` | The components, enemies, missions and areas, as Luau scripts |
| [docs/writing-content.md](writing-content.md) | How to write them |
| [docs/making-models.md](making-models.md) | How to make a model, the ground and the icons |
| [docs/adding-sound.md](adding-sound.md) | How to make a sound, and where it's played |
| [docs/bridge.md](bridge.md) | Everything a screen can ask the rules |

## Try things out

These play automatic battles and print what happened. Keep `--release`, or they're slow.

```bash
cargo run --release --example runs -- 400                   # whole runs, by an ordinary player
cargo run --release --example runs -- 400 clumsy            # the same, by one who ignores threats
cargo run --release --example runs -- 400 area=whiteout     # the same, somewhere else
cargo run --release --example campaign -- 100               # whole games, from the first area to the last
cargo run --release --example strong -- 12                  # seven good mechs in every area: who walks through, and who can't
cargo run --release --example battles -- 2000 plain         # single battles: how each frame and weapon does
cargo run --release --example builds -- 4000                # what each component is worth
cargo run --release --example list -- barrel                # every component for one place
cargo run --release --example list -- autocannon,twin_barrel,belt         # what a weapon comes to
cargo run --release --example hand -- cross 4 strider hauler scattergun laser "m3,6e end"   # play one yourself, in text
cargo run --release --example show -- cross 3 strider hauler scattergun laser   # one battle, turn by turn
```

To save pictures without opening a window, use `game/tests/shoot.gd` for the screens and `game/tests/parade.gd` for machines side by side. The command is at the top of each file.
