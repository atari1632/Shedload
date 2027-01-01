extends SceneTree
## Plays whole battles through the real screen, without a window, by pointing and
## pressing as a player would. After every choice, what's shown must match the rules.
##
##     <godot> --headless --path game --script res://tests/play_battle_screen.gd -- [battles=12] [first=1]

## How many turns to give one battle. Some mechs can't finish, and that's fine here.
const LONGEST := 40
## And with everything moving, which takes longer.
const SHORTER := 9

const OwnFolder := preload("res://tests/own_folder.gd")
const Pointer := preload("res://tests/pointer.gd")

var _rng := RandomNumberGenerator.new()
var _pointer := Pointer.new(root)
var _shots := 0
var _moves := 0
var _undone := 0
var _ends := {"won": 0, "lost": 0, "": 0}


func _initialize() -> void:
	var battles := 12
	var first := 1
	for word in OS.get_cmdline_user_args():
		if word.begins_with("battles="):
			battles = int(word.get_slice("=", 1))
		elif word.begins_with("first="):
			first = int(word.get_slice("=", 1))
	# The app reads these words too, but neither is one it knows.
	var app: App = load("res://app/app.tscn").instantiate()
	app.saves.folder = OwnFolder.make("battles")
	root.add_child(app)
	await process_frame
	var wrong: Array[String] = []
	if not app.screen is MenuScreen:
		wrong.append("The menu didn't open.")
	app.play(1)
	if not app.screen is GarageScreen:
		wrong.append("The garage didn't open.")
	else:
		wrong.append_array(await _use_mouse_and_keys(app))
		await _come_and_go(app.screen)
		# A new garage has next to nothing to build a mech out of.
		app.game.stock_up()
		var catalogue := app.game.catalogue()
		for i in battles:
			_rng.seed = first + i
			# A few at a watchable pace, so that the moving itself is checked as well.
			Motion.speed = 60.0 if i % 3 == 0 else 0.0
			app.picked = _any_mech(app.game)
			app.picked.mission = catalogue.missions[_rng.randi() % catalogue.missions.size()].id
			# Some just run for it, because a player who acts at random never wins.
			var runs := i % 4 == 1
			if runs:
				app.picked.merge({"mission": "cross", "chassis": "four_wheeler", "body": "scout", "left": "chainsaw", "right": "laser"}, true)
			app.picked.seed = first + i
			app.fight(true)
			var screen: BattleScreen = app.screen
			await _play(screen, runs)
			var cut := screen.field._land.cut
			if cut.found.size() != 1 or cut.sunk.size() < 6:
				wrong.append("Battle %d: %s is buried, and there are %s." % [first + i, cut.found, cut.sunk])
			for each in screen.mistakes:
				wrong.append("Battle %d %s, turn %d: %s" % [first + i, app.picked, screen.view.turn, each])
	print("%d battles: %s. %d moves, %d taken back, %d shots." % [battles, _ends, _moves, _undone, _shots])
	if battles >= 12 and (_ends.won == 0 or _ends.lost == 0):
		wrong.append("Only one way for a battle to end was tried.")
	if _shots < battles * 2 or _moves < battles * 3:
		wrong.append("Hardly anything was played.")
	for each in wrong:
		printerr(each)
	OwnFolder.clear(app.saves.folder)
	quit(1 if not wrong.is_empty() else 0)


## The same things done with a real pointer and real keys, on the way through the window.
func _use_mouse_and_keys(app: App) -> Array[String]:
	var wrong: Array[String] = []
	Motion.speed = 0.0
	app.picked = {"mission": "cross", "chassis": "strider", "body": "hauler", "left": "scattergun", "right": "laser", "seed": 3}
	app.fight(true)
	var screen: BattleScreen = app.screen
	await process_frame
	await process_frame
	var check := func(ok: bool, what: String) -> void:
		if not ok:
			wrong.append("With the mouse and keys: " + what)
	var start: Dictionary = screen._mech().duplicate(true)
	var to: Vector2i = start.cell + Vector2i(1, 1)

	_pointer.move(_over(screen, to))
	check.call(screen._hover == to, "pointing at %s found %s." % [to, screen._hover])
	check.call(screen.field.ghost.visible, "no ghost shows where the mech would go.")
	_pointer.click(MOUSE_BUTTON_LEFT, true)
	_pointer.move(_over(screen, to + Vector2i(0, 2)))
	check.call(screen._going == 1, "dragging south faced %d." % screen._going)
	_pointer.click(MOUSE_BUTTON_LEFT, false)
	await process_frame
	check.call(screen._mech().cell == to and screen._mech().facing == 1, "the drag ended at %s facing %d." % [screen._mech().cell, screen._mech().facing])
	_pointer.type(KEY_Z)
	check.call(screen._mech() == start, "Z didn't take the move back.")

	# What's under a panel can't be clicked by accident.
	_pointer.move(screen.hud.mech.get_global_rect().get_center())
	_pointer.click(MOUSE_BUTTON_LEFT, true)
	_pointer.click(MOUSE_BUTTON_LEFT, false)
	await process_frame
	check.call(screen._mech() == start, "a click on a panel moved the mech.")

	_pointer.type(KEY_1)
	check.call(screen.arm == 0 and not screen.field.aims.is_empty(), "1 didn't aim the left weapon.")
	_pointer.move(_over(screen, to))
	_pointer.click(MOUSE_BUTTON_RIGHT, true)
	_pointer.click(MOUSE_BUTTON_RIGHT, false)
	check.call(screen.arm == -1, "a right-click didn't stop aiming.")
	_pointer.press(screen.hud.weapons[1])
	check.call(screen.arm == 1, "its button didn't aim the right weapon.")
	_pointer.type(KEY_ESCAPE)
	_pointer.click(MOUSE_BUTTON_WHEEL_DOWN, true)
	_pointer.click(MOUSE_BUTTON_WHEEL_DOWN, false)
	check.call(screen.field.far_goal > Field.USUAL, "the wheel didn't zoom out.")
	await process_frame
	await process_frame
	_pointer.move(_over(screen, to))
	check.call(screen._hover == to, "zoomed out, pointing at %s found %s." % [to, screen._hover])
	_pointer.click(MOUSE_BUTTON_WHEEL_UP, true)
	_pointer.click(MOUSE_BUTTON_WHEEL_UP, false)
	_pointer.type(KEY_V)
	check.call(absf(screen.field.round_goal - Compass.QUARTER) > 1.0 and screen._mech() == start, "V didn't turn the view.")
	await process_frame
	await process_frame
	_pointer.move(_over(screen, to))
	check.call(screen._hover == to, "turned, pointing at %s found %s." % [to, screen._hover])
	wrong.append_array(_point_at_all(screen))
	_pointer.type(KEY_SPACE)
	await process_frame
	check.call(screen.view.turn == 2, "Space didn't end the turn.")
	_pointer.press(screen.hud.end_turn)
	await process_frame
	check.call(screen.view.turn == 2, "a press straight after a turn ended another.")
	await create_timer(0.7).timeout
	_pointer.press(screen.hud.end_turn)
	await process_frame
	check.call(screen.view.turn == 3, "End turn didn't end the turn.")
	_pointer.type(KEY_H)
	check.call(screen._over != null, "H didn't show the controls.")
	_pointer.type(KEY_SPACE)
	await process_frame
	check.call(screen._over == null, "Space didn't close the controls.")

	# Pointing has to feel instant, even in this unoptimised build.
	var began := Time.get_ticks_usec()
	var looks := 0
	for cell: Vector2i in screen._places:
		screen.point_at(cell)
		looks += 1
	var each := (Time.get_ticks_usec() - began) / 1000.0 / maxi(looks, 1)
	print("Pointing at a tile takes %.1f ms." % each)
	check.call(each < 16.0, "pointing at a tile takes %.1f ms." % each)
	return wrong


## One shot can beat something and then what came out of it, which the screen never gets to
## see. Godot says so if the screen goes looking for it.
func _come_and_go(screen: BattleScreen) -> void:
	var who := {"unit": 9999, "cell": screen._mech().cell}
	var events: Array[Dictionary] = [{"type": "hatched"}, {"type": "hit", "part": 0, "amount": 10, "kind": "explosive"}, {"type": "destroyed", "scrap": 0}]
	for e in events:
		e.merge(who)
		screen._preview(e)
	for e in events:
		await screen._play_one(e)
	screen._missed.clear()
	screen.tags.previews.clear()


## Whichever way the view is turned, a point over a tile has to find that tile, on ledges and all.
func _point_at_all(screen: BattleScreen) -> Array[String]:
	var wrong: Array[String] = []
	var field := screen.field
	for quarter in 4:
		field.round_by = Compass.QUARTER + quarter * PI / 2
		for y in field.size_in_tiles.y:
			for x in field.size_in_tiles.x:
				var cell := Vector2i(x, y)
				field.look(cell, true)
				if field.tile_at(_over(screen, cell)) != cell and not _hidden(field, cell):
					wrong.append("Seen from quarter %d, pointing at %s found %s." % [quarter, cell, field.tile_at(_over(screen, cell))])
	# What's behind the viewer has to come out below the view, or an arrow to it would point the wrong way.
	field.round_by = Compass.QUARTER
	field.look(Vector2i.ZERO, true)
	var eye := field.camera.global_transform
	for along: float in [-6.0, 0.0, 6.0]:
		var there := eye * Vector3(along, -4.0, 8.0)
		var at := field.to_screen(there)
		if at.y < field.size.y or signf(at.x - field.size.x / 2) != signf(along) and along != 0.0:
			wrong.append("Something behind the viewer, %.0f to the right, came out at %s." % [along, at])
	field.look(screen._mech().cell, true)
	return wrong


## Whether a ledge between a tile and the viewer hides the middle of it.
func _hidden(field: Field, cell: Vector2i) -> bool:
	var towards := field._towards_viewer()
	return not field.high(cell) and field.high(Vector2i((Vector2(cell) + Vector2(0.5, 0.5) + towards * 0.75).floor()))


## Built at random out of whatever fits, on the garage's own bench.
func _any_mech(game: Game) -> Dictionary:
	var picked := {}
	for part: String in ["chassis", "body", "left", "right"]:
		for i in 1 if part in ["chassis", "body"] else 6:
			var fits := game.fits(true, part)
			var those := fits.keys().filter(func(id: String) -> bool: return fits[id] == "")
			# A type first, and then things to put on it.
			var types := those.filter(func(id: String) -> bool: return Kit.one(id).place == "type")
			if part in ["left", "right"]:
				those = types if i == 0 else those.filter(func(id: String) -> bool: return not types.has(id))
			game.tinker(true, {"do": "fit", "part": part, "piece": those[_rng.randi() % those.size()]})
		var pieces: Array = game.bench(true).parts[part].places.map(func(p: Dictionary) -> String: return p.piece)
		picked[part] = ",".join(pieces.filter(func(id: String) -> bool: return id != ""))
	return picked


func _over(screen: BattleScreen, cell: Vector2i) -> Vector2:
	return screen.field.to_screen(screen.field.over(cell))


func _play(screen: BattleScreen, runs: bool) -> void:
	while screen.view.ended == "" and screen.view.turn < (LONGEST if Motion.off() else SHORTER) and screen.mistakes.is_empty():
		# Mostly out of the storm's way, or there'd be no battle to look at.
		if not runs and screen.view.cloud.next >= screen._mech().cell.x and _rng.randf() < 0.8:
			await _run(screen)
		for tries in 1 if runs else _rng.randi_range(1, 4):
			if screen.view.ended != "":
				break
			if runs:
				await _run(screen)
			elif _rng.randf() < 0.5:
				await _shoot(screen, _rng.randi() % 2)
			else:
				await _move(screen)
			if screen.view.ended == "" and screen.hud.pips.left != screen.view.actions:
				screen.mistakes.append("The diamonds showed %d actions, and there were %d." % [screen.hud.pips.left, screen.view.actions])
		if screen.view.ended == "":
			screen._guard = PressGuard.new()
			var turn: int = screen.view.turn
			await screen.end_turn()
			if screen.view.ended == "" and screen.view.turn != turn + 1:
				screen.mistakes.append("Ending the turn did nothing.")
	_ends[screen.view.ended] += 1


## As far east as it can get, out of the way of whatever is aimed there.
func _run(screen: BattleScreen) -> void:
	var best: Vector2i = screen._mech().cell
	var most := -INF
	for cell: Vector2i in screen._places:
		var worth: float = cell.x - 1.5 * screen.field.danger.get(cell, 0)
		if worth > most:
			most = worth
			best = cell
	screen.point_at(best)
	if not screen.field.path.is_empty():
		_moves += 1
		await screen.press()


func _shoot(screen: BattleScreen, side: int) -> void:
	if not screen.view.arms[side].ready:
		return
	screen.aim(side)
	if screen.arm != side:
		screen.mistakes.append("A ready weapon couldn't be aimed.")
		return
	var targets: Array = screen.view.units.filter(func(u: Dictionary) -> bool: return u.id != 0 and screen.field.aims.has(u.cell))
	if targets.is_empty() and _rng.randf() < 0.9 or screen.field.aims.is_empty():
		screen.stop_aiming()
		return
	var cells: Array = targets.map(func(u: Dictionary) -> Vector2i: return u.cell) if not targets.is_empty() else screen.field.aims.keys()
	screen.point_at(cells[_rng.randi() % cells.size()])
	if screen._aim.is_empty():
		screen.stop_aiming()
		return
	_shots += 1
	var pulls: int = screen.view.arms[side].pulls
	await screen.press()
	if screen.view.ended == "" and screen.view.arms[side].ready and screen.view.arms[side].pulls >= pulls:
		screen.mistakes.append("A shot didn't count.")


func _move(screen: BattleScreen) -> void:
	var cells: Array = screen._places.keys()
	if cells.is_empty():
		return
	# Mostly towards the far edge, or nothing would ever happen.
	cells.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.x > b.x)
	screen.point_at(cells[int(cells.size() * pow(_rng.randf(), 3))])
	if _rng.randf() < 0.5:
		screen.turn([-1, 1][_rng.randi() % 2])
	if screen.field.path.is_empty():
		return
	var before: Dictionary = screen._mech().duplicate(true)
	var cell: Vector2i = screen._hover
	var facing: int = screen._going
	var mines: Array = screen.view.hazards.filter(func(h: Dictionary) -> bool: return h.what == "mine").map(func(h: Dictionary) -> Vector2i: return h.cell)
	_moves += 1
	await screen.press()
	if screen.view.ended != "":
		return
	var slid: bool = screen._mech().cell != cell and screen.view.twist.slides
	if slid and screen.view.can_undo:
		screen.mistakes.append("A slide could be taken back.")
	var close: Vector2i = (screen._mech().cell - cell).abs()
	# A mine is as far as it gets.
	if not (screen._mech().cell == cell or screen._mech().cell in mines or slid and (close.x + close.y == 1 or not mines.is_empty())) or screen._mech().facing != facing:
		screen.mistakes.append("The mech didn't go where it was sent.")
	if _rng.randf() < 0.2 and not slid:
		_undone += 1
		screen.undo()
		if screen._mech() != before:
			screen.mistakes.append("Undo didn't put the mech back.")
