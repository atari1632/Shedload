# MechGame

> **Archived on 31 December 2026.** This is the pixel-art version. It works and it's complete, but nothing more will be added to it. The game carries on in 3D, as MechGame_3D.

A turn-based, isometric mech game for tinkerers. You home-brew a war machine from barrels, engines, armour plate and whatever else you can find, cross a strip of hostile country in it a tile at a time, and take what you beat home to build with.

It's a working title, and an early build. There are ten areas to drive to on the world map, each with its own country, its own enemies and something large at the far end of it. An area is a run of four maps, with a workshop between them and a garage to come home to. There are 275 components to build with and 73 enemies to try them on, all painted. You can keep three games going at once. It makes all the right noises, but there's no music.

## Play it

This runs on 64-bit Linux. You need [Rust](https://rustup.rs) 1.95 or later, a C++ compiler, and two downloads that aren't in the repository:

| Download | Put it in | Needed for |
|---|---|---|
| [Godot 4.7.2](https://godotengine.org/download/archive/), the standard Linux x86_64 version | `tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64` | Everything |
| [Luau 0.751](https://github.com/luau-lang/luau/releases/tag/0.751), the Linux tools | `tools/luau-0.751/luau-analyze` | `./check.sh` only |

Both files must be executable. Then run one of these:

```bash
./play.sh          # the game
./play.sh stocked  # the same, in a separate garage with two of every component and every area open
./check.sh         # every test, in about 20 seconds
```

The first start takes a few minutes, because it builds the rules.

To go straight to a practice battle, name any of its parts, each as a list of components. Something plain goes wherever you name nothing. The same seed always gives the same map:

```bash
./play.sh mission=warden chassis=crawler body=bulwark left=autocannon,twin_barrel,belt right=harpoon seed=4
```

The game is saved after everything you do, in `~/.local/share/godot/app_userdata/MechGame`. Save 1 is in `saves`, and the others are in `saves_2` and `saves_3`. The stocked garage is in `stocked`. A file that can't be read is renamed, never deleted, and so is a save you throw away: take `.thrown-away-` and the number off the end of its name to get it back. The volume, and which save you last played, are in `settings.cfg`.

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
| `art/` | The pictures as they came from PixelLab, and the scripts that turn them into the game's |
| `sound/` | The sounds as they came from PixelLab, and the scripts that turn them into the game's |
| `game/content/` | The components, enemies, missions and areas, as Luau scripts |
| [docs/writing-content.md](docs/writing-content.md) | How to write them |
| [docs/adding-art.md](docs/adding-art.md) | How to paint a part or an enemy |
| [docs/adding-sound.md](docs/adding-sound.md) | How to make a sound, and where it's played |
| [docs/bridge.md](docs/bridge.md) | Everything a screen can ask the rules |

## Try things out

These play automatic battles and print what happened. Keep `--release`, or they're slow.

```bash
cargo run --release --example runs -- 400                   # whole runs, by an ordinary player
cargo run --release --example runs -- 400 clumsy            # the same, by one who ignores threats
cargo run --release --example runs -- 400 area=whiteout     # the same, somewhere else
cargo run --release --example campaign -- 100               # whole games, from the first area to the last
cargo run --release --example battles -- 2000 plain         # single battles: how each frame and weapon does
cargo run --release --example builds -- 4000                # what each component is worth
cargo run --release --example list -- barrel                # every component for one place
cargo run --release --example list -- autocannon,twin_barrel,belt         # what a weapon comes to
cargo run --release --example hand -- cross 4 strider hauler scattergun laser "m3,6e end"   # play one yourself, in text
cargo run --release --example show -- cross 3 strider hauler scattergun laser   # one battle, turn by turn
```

To save pictures without opening a window, use `game/tests/shoot.gd` for the screens and `game/tests/parade.gd` for painted machines in all four directions. The command is at the top of each file.
