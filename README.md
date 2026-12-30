# MechGame

A turn-based, isometric mech game for tinkerers. You cross a strip of hostile country a tile at a time, beat the machines in the way, and rebuild your mech between maps.

It's a working title, and an early build. You can put a mech together on a test bench and play one map with it, in plain drawn shapes. The run, the garage and the pixel art come next.

## Play it

This runs on 64-bit Linux. You need [Rust](https://rustup.rs) 1.95 or later, a C++ compiler, and two downloads that aren't in the repository:

| Download | Put it in | Needed for |
|---|---|---|
| [Godot 4.7.2](https://godotengine.org/download/archive/), the standard Linux x86_64 version | `tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64` | Everything |
| [Luau 0.751](https://github.com/luau-lang/luau/releases/tag/0.751), the Linux tools | `tools/luau-0.751/luau-analyze` | `./check.sh` only |

Both files must be executable. Then run one of these:

```bash
./play.sh          # the game
./check.sh         # every test, in a few seconds
```

The first start takes a few minutes, because it builds the rules.

To go straight to a battle, name any of its parts. The same seed always gives the same map:

```bash
./play.sh mission=warden chassis=tracks body=bulwark left=mortar right=harpoon seed=4
```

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
| `game/content/` | One Luau script for each chassis, body, weapon, enemy and mission |
| [docs/writing-content.md](docs/writing-content.md) | How to write them |
| [docs/bridge.md](docs/bridge.md) | Everything a screen can ask the rules |

## Try things out

These play automatic battles and print what happened. Add `--release`, or they're slow.

```bash
cargo run --release --example battles -- 600                # many random mechs: how each part does
cargo run --release --example battles -- 600 clumsy         # the same, by a player who ignores threats
cargo run --release --example show -- cross 3 legs hauler shotgun laser   # one battle, turn by turn
```

To save pictures of a battle without opening a window, use `game/tests/shoot.gd`. The command is at the top of the file.
