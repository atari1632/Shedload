# What a screen can ask the rules

`Game` is the only class Rust gives to Godot. It's in `bridge/src/game.rs`. A call that can't be done gives back something empty, and `last_problem()` says why, in words that can be shown.

- **Tiles** are `Vector2i(x, y)`: x along the strip, y across it.
- **Directions** are 0 east (towards the far edge), 1 south, 2 west and 3 north.
- **Sides** are 0 left and 1 right.
- **An aim** is a `way` (a direction) and a `spot` (a tile). A lob has a `way` of -1 and uses the `spot`.

## Setting up

| Call | Gives |
|---|---|
| `load(folder)` | Whether every script was good. Call it first. It also starts a new garage |
| `catalogue()` | `chassis`, `bodies`, `weapons`, `mods`, `missions` and `chapters`, each a list |
| `load_garage(text)`, then `load_run(text)` | Whether each could be read back |
| `garage_text()`, `run_text()` | What to save. The second is `""` if there's no run |

`game/app/saves.gd` looks after the files. No other script should.

## The garage

| Call | Does |
|---|---|
| `garage()` | Gives `cores`, `runs`, `won`, `upgrades`, `blueprints`, and how many mods the `rack` holds and are `fitted` |
| `unlock(kind, id)`, `build(upgrade)` | Spends cores |
| `keep(name)`, `follow(which)`, `discard(which)` | Saves, rebuilds or throws away a blueprint |
| `set_out(chapter, seed)` | Starts a run |

## Tinkering

These work on the mech at home if `home` is true, and on the one in the run if not.

| Call | Gives or does |
|---|---|
| `bench(home)` | The mech in pieces: its `parts`, loose `mods`, `rig` for drawing, and `facts`, which are all its numbers |
| `shelf(home, part)` | What else could go in one place, each with the `change` that puts it there |
| `tinker(home, change)` | Makes a change |
| `try_out(home, change)` | What `bench(home).facts` would be after a change, without making it |

A **change** is a dictionary:

| Change | Does |
|---|---|
| `{"do": "turn", "part": "left", "dial": "range", "by": 1}` | Turns a dial one step |
| `{"do": "reset", "part": "left"}` | Puts every dial back in the middle |
| `{"do": "fit", "part": "left", "id": "laser"}` | Fits a part, at home. An `id` of `""` leaves the side bare |
| `{"do": "fit", "part": "left", "from": 0}` | Fits a part from the stash, on a run |
| `{"do": "strip", "part": "left"}`, `{"do": "swap"}` | Takes a weapon off, or swaps the two |
| `{"do": "add_mod", "part": "left", "from": 0}`, `{"do": "take_mod", "part": "left", "at": 0}` | Fits a loose mod, or takes one off |

## A run

`run()` says how it stands, and its `stage` says what can be done:

| `stage` | Calls |
|---|---|
| `battle` | Everything under Looking and Doing, then `finish()` once it's `ended` |
| `salvage` | `take(which)`, or `go_on()` to leave the rest |
| `workshop` | `repair(part)`, `hone(part)`, `buy(which)`, `sell(which)`, `tinker(false, change)`, then `go_on()` |
| `over` | `come_home()`, which gives what the run earned and forgets it |

`give_up()` works in any of the first three. `App.follow()` shows the screen for the stage, so call it after anything that may change the stage.

## Practice

`start(mission, chassis, body, left, right, seed)` begins a battle outside any run, and `test_drive(mission, seed)` does it with the mech in the garage. While there is one, everything under Looking and Doing is about it. `stop_practice()` leaves it.

## Looking

None of these change anything.

| Call | Gives |
|---|---|
| `map_size()` | Length and width, in tiles |
| `tiles()` | One number a tile, row by row: ground in bits 0–1, feature in bits 2–3, high in bit 4, ramp in bit 5 |
| `view()` | Everything else: the turn, moves, heat, both `arms`, and `units`. Your mech is unit 0, and comes first |
| `reach()` | Every tile the mech can get to, with the cheapest `facing` and its `cost` |
| `look_at_move(to, facing)` | `cost`, `path`, what `happens` on the way, and `losses` if the turn ended there |
| `forecast()` | What ending the turn now would take from each part, and whether the mech `dies` |
| `aims(side)` | Every aim, with the `cells` it covers |
| `look_at_shot(side, way, spot)` | The events the shot would cause |

Each unit's `danger` lists the tiles it threatens and the `damage`. For a gun that follows the mech, `danger` is empty, and `watched` lists every tile it could hit the mech on.

## Doing

`move_to(to, facing)`, `fire(side, way, spot)` and `end_turn()` give back a list of events, in order. Each is a dictionary with a `type`. They're listed in `bridge/src/events.rs`. `undo()` takes back the last move, if nothing has been fired since.

Play the events, then call `view()` and show that. The events are for the eye, and the view is the truth. `game/tests/play_battle_screen.gd` checks that the two agree.

`suggest(nerve)` is for tests only. It gives what a careful automatic player would do with the rest of the turn.
