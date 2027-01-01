# Shedload

A turn-based mech game for tinkerers, in 3D. You home-brew a war machine from barrels, engines, armour plate and whatever else you can find, cross a strip of hostile country in it a tile at a time, and take what you beat home to build with.

It's an early build. There are ten areas to drive to on the world map, each with its own country, weather and enemies, and something large at the far end of it. All but the first also do something to you that calls for a different mech, such as a tide, a road with a hole in it, or pitch darkness. An area is a run of four maps, with a workshop between them and a garage to come home to. A turn is three actions, and from the third turn a storm comes up behind you, so there's no standing still. There are 275 components to build with and 101 enemies to try them on, each with its own model. You can keep three games going at once. It makes all the right noises, but there's no music.

It began as a pixel-art game, which is finished with. That version is still in this repository's history, up to commit `b038566`. This is the one that's carried on.

## Play it

The quickest way is to download it from the [latest release](https://github.com/atari1632/Shedload/releases/latest). There's nothing to install.

On Linux, get the AppImage. It's one file, and runs on 64-bit Linux from about 2022 onwards, such as Ubuntu 22.04. Allow it to run, then open it:

```bash
chmod +x Shedload-*-x86_64.AppImage
./Shedload-*-x86_64.AppImage
```

It takes the same words after its name as `./play.sh` does below, and uses the same saves.

On Windows, get the zip. It runs on 64-bit Windows 10 or later: unpack it anywhere and start `Shedload.exe`. The program isn't signed, so Windows may warn about it the first time: choose "More info", then "Run anyway". The words that `./play.sh` takes go after `--`, as in `Shedload.exe -- unlocked`. Saves are in `%APPDATA%\Godot\app_userdata\Shedload`.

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

To go straight to a practice battle, name any of its parts, each as a list of components. Something plain goes wherever you name nothing. The same seed always gives the same map:

```bash
./play.sh mission=warden chassis=crawler body=bulwark left=autocannon,twin_barrel,belt right=harpoon seed=4
```

The game is saved after everything you do, in `~/.local/share/godot/app_userdata/Shedload`. Save 1 is in `saves`, and the others are in `saves_2` and `saves_3`. Each has its own unlocked garage, in `unlocked` inside it, which you can also open with "Unlock everything" in the garage. The AppImage only has that button if you start it with `unlocked`. A file that can't be read is renamed, never deleted, and so is a save you throw away: take `.thrown-away-` and the number off the end of its name to get it back. The volume, the picture, and which save you last played are in `settings.cfg`. If it runs slowly, choose Low under Settings.

## Make a release

```bash
./package.sh
```

This makes `target/Shedload-<version>-x86_64.AppImage`. The version comes from `bridge/Cargo.toml`. It takes about two minutes the first time and ten seconds after that, and needs a few more things:

| What | Where it goes |
|---|---|
| Godot 4.7.2's export templates, from the same page as Godot. Only `version.txt` and `linux_release.x86_64` are used, and `windows_release_x86_64.exe` for Windows | `~/.local/share/godot/export_templates/4.7.2.stable/` |
| [The AppImage runtime](https://github.com/AppImage/type2-runtime/releases/tag/20251108), `runtime-x86_64` | `tools/appimage/` |
| [appimagetool](https://github.com/AppImage/appimagetool) and Podman | Anywhere your shell finds programs |

The rules are built inside Debian 12, so that the game also runs on systems older than yours.

For Windows, run this:

```bash
./package-windows.sh
```

This makes `target/Shedload-<version>-windows-x86_64.zip`, for 64-bit Windows 10 or later. It needs Godot and its templates as above, Podman, and Rust's Windows library, which `rustup target add x86_64-pc-windows-gnu` adds. The first run also fetches the MinGW compiler from Debian into a Podman image of its own.

## Find your way around

| Path | What it is |
|---|---|
| [core-gameplay.md](core-gameplay.md) | The design, and the reasons for it |
| [CONTEXT.md](CONTEXT.md) | What each term means |
| [docs/decisions.md](docs/decisions.md) | Choices made along the way, and how hard each is to undo |
| [docs/adr](docs/adr) | Technical decisions |
| `rules/` | All the rules, in Rust, with automatic players in `rules/examples` |
| `bridge/` | Connects the rules to Godot |
| `game/` | The Godot project, which only draws and takes clicks. Screens are in `game/app`, and what they share is in `game/ui` |
| `package/` | What the two release scripts use beside the game, such as the script that gathers other people's licences |
| `models/` | Every model, as a short Python script that Blender builds |
| `sound/` | The sounds as they came from PixelLab, and the scripts that turn them into the game's |
| `game/content/` | The components, enemies, missions and areas, as Luau scripts |
| [docs/writing-content.md](docs/writing-content.md) | How to write them |
| [docs/making-models.md](docs/making-models.md) | How to make a model, the ground and the icons |
| [docs/adding-sound.md](docs/adding-sound.md) | How to make a sound, and where it's played |
| [docs/bridge.md](docs/bridge.md) | Everything a screen can ask the rules |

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
