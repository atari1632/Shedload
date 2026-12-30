# What a screen can ask the rules

`Game` is the only class Rust gives to Godot. It's in `bridge/src/game.rs`. A call that can't be done gives back something empty, and `last_problem()` says why, in words that can be shown.

- **Tiles** are `Vector2i(x, y)`: x along the strip, y across it.
- **Directions** are 0 east (towards the far edge), 1 south, 2 west and 3 north.
- **Sides** are 0 left and 1 right.
- **An aim** is a `way` (a direction) and a `spot` (a tile). A lob has a `way` of -1 and uses the `spot`.

## Setting up

| Call | Gives |
|---|---|
| `load(folder)` | Whether every script was good. Call it first |
| `catalogue()` | `chassis`, `bodies`, `weapons` and `missions`, each a list |
| `sums(chassis, body, left, right)` | The parts by id, with `weight`, `capacity` and `speed`. `""` leaves a side bare |
| `start(mission, chassis, body, left, right, seed)` | Whether a battle began |

## Looking

None of these change anything.

| Call | Gives |
|---|---|
| `map_size()` | Length and width, in tiles |
| `tiles()` | One number a tile, row by row: ground in bits 0–1, feature in bits 2–3, high in bit 4, ramp in bit 5 |
| `view()` | Everything else: the turn, moves, heat, both `arms`, and `units`. Your mech is unit 0, and comes first |
| `reach()` | Every tile the mech can get to, with the cheapest `facing` and its `cost` |
| `look_at_move(to, facing)` | `cost`, `path`, and `losses` if the turn ended there |
| `forecast()` | What ending the turn now would take from each part, and whether the mech `dies` |
| `aims(side)` | Every aim, with the `cells` it covers |
| `look_at_shot(side, way, spot)` | The events the shot would cause |

Each unit's `danger` lists the tiles it threatens and the `damage`.

## Doing

`move_to(to, facing)`, `fire(side, way, spot)` and `end_turn()` give back a list of events, in order. Each is a dictionary with a `type`. They're listed in `bridge/src/events.rs`. `undo()` takes back the last move, if nothing has been fired since.

Play the events, then call `view()` and show that. The events are for the eye, and the view is the truth. `game/tests/play_battle_screen.gd` checks that the two agree.
