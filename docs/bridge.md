# What a screen can ask the rules

`Game` is the only class Rust gives to Godot. It's in `bridge/src/game.rs`. A call that can't be done gives back something empty, and `last_problem()` says why, in words that can be shown.

- **Tiles** are `Vector2i(x, y)`: x along the strip, y across it.
- **Directions** are 0 east (towards the far edge), 1 south, 2 west and 3 north.
- **Which** weapon or gadget is a number: 0 left, 1 right, 2 roof, 3 nose, 4 back and 5 belly.
- **Parts** are `body`, `chassis`, `left`, `right` and `roof`.
- **An aim** is a `way` (a direction) and a `spot` (a tile). A lob has a `way` of -1 and uses the `spot`.
- **Components** are named by id, such as `twin_barrel`. `Kit` in `game/app/kit.gd` keeps everything about each, from `catalogue()`.

## Setting up

| Call | Gives |
|---|---|
| `load(folder)` | Whether every script was good. Call it first. It also starts a new garage |
| `catalogue()` | `components`, `missions` and `areas`, each a list |
| `new_game()` | Forgets the garage and the run, and starts again from nothing. Do it before loading another save |
| `load_garage(text)`, then `load_run(text)` | Whether each could be read back |
| `peek(text)`, `peek_run(text)` | What's in a saved garage, for the list of saves and the menu: `cores`, `runs`, `won`, how many areas are `cleared`, the name of the one it's `here` in and its `biome`, the `paint`, and the whole mech as `rig`. The second gives the name of the area a saved run is in. Neither loads anything |
| `garage_text()`, `run_text()` | What to save. The second is `""` if there's no run |

`game/app/saves.gd` looks after the files. No other script should.

## The garage

| Call | Gives or does |
|---|---|
| `garage()` | `cores`, `runs`, `won`, `paint`, `upgrades`, `blueprints`, and `fresh`, which is how many of each component the last run brought home. `here` is the area the lorry is in. `areas` has every one by id: how often it's been `cleared`, whether it's `open`, and how many more are `left` to clear before it could be |
| `travel(area)` | Drives the lorry to another area, if it's open |
| `build(upgrade)` | Spends cores on `stores` or `lathe` |
| `copies()`, `copy(piece)` | What the lathe could copy and for how much, and copies it |
| `repaint(colour)` | Paints the mech in one of the coats in `game/app/machines/coats.gd` |
| `keep(name)`, `follow(which)`, `discard(which)` | Saves, rebuilds or throws away a blueprint |
| `set_out(area, seed)` | Starts a run |
| `stock_up()` | Fills the bins with three of everything, gives plenty of cores and opens every area. Only the unlocked garage uses it |

## Tinkering

These work on the mech at home if `home` is true, and on the one in the run if not.

| Call | Gives or does |
|---|---|
| `bench(home)` | The mech in pieces: its `parts` and their places, the `bins`, the plain components that are of `no_use` yet, the `rig` for drawing, and `facts`, which are all its numbers |
| `fits(home, part)` | For every component, `""` if it would go on that part, or why not |
| `tinker(home, change)` | Makes a change |
| `try_out(home, change)` | What `bench(home).facts` would be after a change, without making it. The component needn't be yours |
| `test_fire(home)` | Takes the mech to the test range, as practice |

A **change** is a dictionary:

| Change | Does |
|---|---|
| `{"do": "fit", "part": "left", "piece": "drum"}` | Fits a component in its place. A type or a frame replaces the whole part, and keeps whatever still fits |
| `{"do": "drop", "part": "left", "place": "feed"}` | Takes one off. Something plain takes its place, if there has to be something |
| `{"do": "strip", "part": "left"}` | Takes the whole weapon off |
| `{"do": "swap"}` | Swaps the left and right weapons |
| `{"do": "name", "part": "left", "name": "Bath Time"}` | Paints a name on. `""` goes back to its own |

## A run

`run()` says how it stands. `found` is what the last map gave, and `fresh` is how many of each component this run has given so far. Its `stage` says what can be done:

| `stage` | Calls |
|---|---|
| `battle` | Everything under Looking and Doing, then `finish()` once it's `ended` |
| `salvage` | `take(which)`, or `go_on()` to leave the rest |
| `workshop` | `repair(part)`, `buy(which)`, `sell(piece)`, `tinker(false, change)`, then `go_on()` |
| `over` | `come_home()`, which gives the `cores` earned, the `pieces` brought home, those `lost` and the areas that have `opened`, and forgets the run |

`give_up()` drives home from the salvage or a workshop. In the middle of a battle, it leaves the mech behind.

`App.follow()` shows the screen for the stage, so call it after anything that may change the stage.

## Practice

`start(mission, chassis, body, left, right, seed)` begins a battle outside any run. Each part is a list of components, such as `"autocannon,twin_barrel,belt"`. `test_drive(mission, seed)` does it with the mech in the garage. While there is one, everything under Looking and Doing is about it. `stop_practice()` leaves it.

## Looking

None of these change anything.

| Call | Gives |
|---|---|
| `map_size()` | Length and width, in tiles |
| `tiles()` | One number a tile, row by row: ground in bits 0–1, feature in bits 2–3, then a bit each for high, a ramp, a gap and a wire overhead |
| `view()` | Everything else: the turn, moves, `actions` left out of `full_actions`, heat, the three `arms`, the three `gadgets`, `hazards`, `drops`, `caches` and `units`. Your mech is unit 0, and comes first. A unit's `drive` is `legs`, `wheels`, `tracks`, `hover` or `air`, and decides what it sounds like on the move. `area`, `biome` and `weather`, which is what the place adds to the mech's cooling, are for the look of it. `twist` is what the area does: its `kind`, its numbers, and `in`, the turns until it next happens. 0 is the end of this one, and -1 is never. It also has the tiles where `rocks` will land, those that are `safe`, what they've `learnt`, and whether the mech `leaps` or `slides`. `cloud` is the storm coming up the strip: `front`, the columns it holds now, `next`, what it will hold a turn later, `stops`, the most it ever will (0 where none comes), `from`, the turn it comes on, and `caught`, how many turns running the mech has ended in it |
| `reach()` | Every tile the mech can get to, with the cheapest `facing` and its `cost` |
| `look_at_move(to, facing)` | `cost`, `path`, what `happens` on the way, and `losses` if the turn ended there. On ice, `slides` lists every tile the mech might end up on, and the losses are for the worst of them |
| `forecast()` | What ending the turn now would take from each part, and whether the mech `dies` |
| `aims(which)` | Every aim, with the `cells` it covers |
| `look_at_shot(which, way, spot)` | The events the shot would cause |

Each unit's `danger` lists the tiles it threatens and the `damage`. For a gun that follows the mech, `danger` is empty, and `watched` lists every tile it could hit the mech on. `ours` marks an ally, `carries` lists what an enemy would drop if it were beaten now, `second` says what its other attack is and `hatches` names what it lets out. `bubbled`, `dodged`, `covered` and `grown` say how its tricks stand now. On the mech, `held_by` is who has it on a line, and `held` is how long that is.

## Doing

`move_to(to, facing)`, `fire(which, way, spot)` and `end_turn()` give back a list of events, in order. A gadget is used with `fire` as well. Each event is a dictionary with a `type`, and they're listed in `bridge/src/events.rs`. `undo()` takes back the last move, if nothing else has been done since and the mech didn't slide.

Play the events, then call `view()` and show that. The events are for the eye, and the view is the truth. Something can come and go within one shot, as when a blast beats a Slime and then what came out of it, so an event may name a unit that was never in a view. `game/tests/play_battle_screen.gd` checks that the two agree.

`suggest(nerve)` is for tests only. It gives what a careful automatic player would do with the rest of the turn.
