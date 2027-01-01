extends SceneTree
## Uses the menu, the garage and the map, and plays whole runs in one area after another, all
## through the real screens and without a window. The rules' own careful player picks the moves,
## and the screens make them. The game is closed and opened again on the way, and must come back
## exactly as it was.
##
##     <godot> --headless --path game --script res://tests/play_run.gd -- [garage|runs] [runs=3] [first=7]
##
## With `garage` it plays no runs, and with `runs` it does nothing else, so that they can go at once.
## The first run is in the first area with `first=7`, in the second with `first=8`, and so on.

const OwnFolder := preload("res://tests/own_folder.gd")
const Pointer := preload("res://tests/pointer.gd")

var app: App
var _own := OwnFolder.make("run")
var _folder := _own.path_join("saves")
var _pointer := Pointer.new(root)
var _wrong: Array[String] = []
var _where := ""
var _going_to := "overgrown_war"
var _driving := false      ## Home, from the next workshop.
var _count := {"won": 0, "lost": 0, "drove home": 0, "opened again": 0, "maps": 0, "taken": 0, "bought": 0, "sold": 0, "repaired": 0, "fitted": 0, "areas": 0}


func _initialize() -> void:
	var runs := 3
	var first := 7
	for word in OS.get_cmdline_user_args():
		if word.begins_with("runs="):
			runs = int(word.get_slice("=", 1))
		elif word.begins_with("first="):
			first = int(word.get_slice("=", 1))
	var words := OS.get_cmdline_user_args()
	Motion.speed = 0.0
	await _open()
	app.game.stock_up()
	app.save()
	(app.screen as GarageScreen).refresh()
	await _settle()
	if not words.has("runs"):
		await _use_everything_else(first)
	if not words.has("garage"):
		await _play_runs(runs, first)
	print(_count)
	for each in _wrong:
		printerr(each)
	OwnFolder.clear(_own)
	quit(1 if not _wrong.is_empty() else 0)


func _use_everything_else(first: int) -> void:
	_where = "In the garage"
	await _use_garage()
	_where = "Unlocking"
	await _unlock()
	_where = "Building"
	await _build_and_fight()
	seed(first)
	_where = "Losing"
	await _lose()
	_where = "Giving up"
	await _give_up()
	_where = "Upgrades"
	await _spend()
	_where = "The other saves"
	await _use_slots()
	_where = "Saves"
	await _break_saves()
	_check(_count.fitted > 0, "nothing was fitted.")


func _play_runs(runs: int, first: int) -> void:
	var areas: Array = app.game.catalogue().areas
	for i in runs:
		seed(first + i)
		_where = "Run %d" % (first + i)
		_going_to = areas[(first - 7 + i) % areas.size()].id      # From the first, unless told otherwise.
		await _play_run()
	_going_to = areas[0].id
	_where = "Driving home"
	seed(first)
	await _play_run(true)
	for what: String in ["drove home", "maps", "taken", "bought", "sold", "repaired"]:
		_check(runs < 2 or _count[what] > 0, "nothing was %s." % what)
	_check(runs < 3 or _count.won > 0, "nothing was won.")


func _check(ok: bool, what: String) -> void:
	if not ok:
		_wrong.append("%s: %s" % [_where, what])


## Starts the game, or closes it and starts it again. Either way it's opened from the menu.
func _open() -> void:
	if app != null:
		root.remove_child(app)
		app.free()
		_count["opened again"] += 1
	app = load("res://app/app.tscn").instantiate()
	app.saves.folder = _folder
	root.add_child(app)
	await _settle()
	_check(app.screen is MenuScreen, "it didn't open at the menu.")
	if Pointer.button(app, "Carry on") != null:
		await _press("Carry on")
	else:
		await _press("New game")
		await _press("Open the garage")


func _settle() -> void:
	await process_frame
	await process_frame


## Presses a button by its words, with the pointer.
func _press(words: String, inside: Node = null) -> bool:
	var button := Pointer.button(app if inside == null else inside, words)
	if button == null or button.disabled:
		_check(false, "there's no \"%s\" to press." % words)
		return false
	_pointer.press(button)
	await _settle()
	return true


# ---- The garage ----

func _use_garage() -> void:
	var screen := app.screen as GarageScreen
	if screen == null:
		_check(false, "it didn't open.")
		return
	var tinker := screen.tinker
	for part: String in tinker.parts():
		_pointer.press(tinker._tabs[part])
		await _settle()
		_check(tinker.part == part, "its tab didn't show the %s." % part)
		_check(tinker.drawing.sockets.size() == tinker.bench.parts[part].places.size(), "the %s has %d places on the drawing." % [part, tinker.drawing.sockets.size()])
	_pointer.press(tinker._tabs.left)
	await _settle()
	# Every place in turn, with whatever goes there.
	seed(1)
	for round in 2:
		for place: String in ["type", "barrel", "calibre", "feed", "load", "mount", "extra"]:
			if tinker.drawing.sockets.has(place):
				await _fit_something(screen, place)
	_check(app.game.bench(true).facts == _facts_after_reopening(), "the mech wasn't saved as it's shown.")

	await _press("Swap")
	var first: String = tinker.bench.parts.right.plain_name
	await _press("Strip")
	_check(app.game.bench(true).parts.left.is_empty() and app.game.bench(true).parts.right.plain_name == first, "Strip took the wrong thing.")
	_check(await _fit(screen, "type", "chainsaw"), "a weapon couldn't be started on a bare side.")
	var kept: Dictionary = app.game.bench(true).facts
	await _press("Blueprints")
	screen.name_box.text = "Saw"
	await _press("Keep this mech")
	_check(app.game.garage().blueprints.size() == 1, "the blueprint wasn't kept.")
	await _press("Swap")
	await _press("Saw")
	await _press("Rebuild")
	_check(app.game.bench(true).facts == kept, "the blueprint gave back something else.")
	await _press("Throw away")
	await _press("Throw it away")
	_check(app.game.garage().blueprints.is_empty(), "the blueprint is still there.")
	await _press("Your bins")

	await _press("Test drive")
	await _press("Clear", screen.find_children("*", "AskBox", true, false)[0])
	_check(app.screen is BattleScreen and app.screen.view.mission == "Clear", "the test drive didn't start.")
	await _press("Leave")
	_check(app.screen is GarageScreen and app.game.run().is_empty(), "the test drive didn't come back.")


## The garage with everything in it is another one, and the real one waits as it was.
func _unlock() -> void:
	var before := app.game.garage_text()
	await _press("Unlock everything")
	var bins: Dictionary = app.game.bench(true).bins
	for id in Kit.order:
		_check(Kit.one(id).plain or bins.get(id, 0) >= 1, "%s isn't unlocked." % id)
	_check(app.game.garage().cores >= 50, "there are too few cores to try the upgrades.")
	var screen := app.screen as GarageScreen
	_pointer.press(Pointer.button(screen.bins, "Everything"))
	await _settle()
	_check(bins.keys().all(func(id: String) -> bool: return screen.bins.cells.any(func(c: PieceCell) -> bool: return c.id == id)), "not everything is shown.")
	await _press("Everything unlocked")
	_check(app.game.garage_text() == before, "the real garage was changed.")
	_check(app.saves.setting("debug", "everything", true) == false, "it would still be unlocked next time.")


## Right-clicks on something in the bins.
func _second(screen: BenchScreen, id: String) -> void:
	var cell := _cell(screen, id)
	await process_frame
	if cell == null:
		_check(false, "%s isn't shown." % id)
		return
	_pointer.move(cell.get_global_rect().get_center())
	_pointer.click(MOUSE_BUTTON_RIGHT, true)
	_pointer.click(MOUSE_BUTTON_RIGHT, false)
	await _settle()


func _facts_after_reopening() -> Dictionary:
	var other := Game.new()
	other.load("res://content")
	other.load_garage(FileAccess.get_file_as_string(_folder.path_join(Saves.GARAGE)))
	return other.bench(true).facts


## Opens a place on the drawing, and fits something from the bins. What's shown before
## must be what then happens.
func _fit_something(screen: BenchScreen, place: String) -> void:
	await _open_place(screen, place)
	var there := _on_show(screen).filter(func(c: PieceCell) -> bool: return c.why == "")
	_check(not there.is_empty(), "there's nothing to go in %s." % place)
	if there.is_empty():
		return
	var cell: PieceCell = there[randi() % there.size()]
	var id := cell.id
	_check(Kit.one(id).place == place, "%s was among the things for %s." % [id, place])
	_pointer.move(cell.get_global_rect().get_center())
	await process_frame
	var promised: Dictionary = screen.tinker.facts.after
	_check(not promised.is_empty(), "pointing at %s showed no comparison." % id)
	_pointer.press(cell)
	await _settle()
	_check(screen.tinker.bench.facts == promised, "fitting %s did something other than what was shown." % id)
	_check(_piece_in(screen, place) == id, "%s didn't go on." % id)
	_count.fitted += 1


func _open_place(screen: BenchScreen, place: String) -> void:
	if screen.tab != BenchScreen.BINS or screen.bins.place != place:
		_pointer.press(screen.tinker.drawing.sockets[place])
		await _settle()
	_check(screen.tab == BenchScreen.BINS and screen.bins.place == place, "a click on %s didn't show what goes there." % place)


## The cells that can be pointed at without scrolling.
func _on_show(screen: BenchScreen) -> Array:
	var area := screen.bins._scroll.get_global_rect()
	return screen.bins.cells.filter(func(c: PieceCell) -> bool: return area.has_point(c.get_global_rect().get_center()))


func _cell(screen: BenchScreen, id: String) -> PieceCell:
	for cell in screen.bins.cells:
		if cell.id == id:
			screen.bins._scroll.ensure_control_visible(cell)
			return cell
	return null


## Clicks on one component in the bins. False if it isn't there.
func _fit(screen: BenchScreen, place: String, id: String) -> bool:
	await _open_place(screen, place)
	var cell := _cell(screen, id)
	if cell == null:
		return false
	await process_frame
	_pointer.press(cell)
	await _settle()
	return _piece_in(screen, place) == id


func _piece_in(screen: BenchScreen, place: String) -> String:
	for each: Dictionary in app.game.bench(screen.tinker.home).parts[screen.tinker.part].places:
		if each.place == place:
			return each.piece
	return ""


## Drags pieces onto the drawing, names it, builds it, and checks that it's what fights.
func _build_and_fight() -> void:
	var screen := app.screen as GarageScreen
	var drawing := screen.tinker.drawing
	_pointer.press(screen.tinker._tabs.left)
	await _settle()
	await _fit(screen, "type", "autocannon")
	for each: Array in [["barrel", "twin_barrel"], ["feed", "drum"], ["mount", "gimbal"], ["extra", "heat_fins"]]:
		await _open_place(screen, each[0])
		var cell := _cell(screen, each[1])
		await process_frame
		if cell == null:
			_check(false, "%s isn't in the bins." % each[1])
			continue
		# Anywhere on the drawing will do.
		_pointer.drag(cell.get_global_rect().get_center(), drawing.get_global_rect().position + drawing.size * Vector2(0.5, 0.55))
		await _settle()
		_check(_piece_in(screen, each[0]) == each[1], "%s didn't go on when it was dropped." % each[1])
	# One of them goes back.
	var had: int = app.game.bench(true).bins.heat_fins
	_pointer.drag(drawing.sockets.extra.get_global_rect().get_center(), screen.bins._scroll.get_global_rect().get_center())
	await _settle()
	_check(_piece_in(screen, "extra") == "" and app.game.bench(true).bins.heat_fins == had + 1, "dragging the heat fins away didn't put them back.")
	# What doesn't fit says why.
	await _open_place(screen, "barrel")
	var small := _cell(screen, "drainpipe")
	await process_frame
	_pointer.press(small)
	await _settle()
	_check(_piece_in(screen, "barrel") == "twin_barrel" and screen._note.text != "", "a barrel of the wrong size went on, or nothing said why not.")
	_pointer.press(drawing._title)
	await _settle()
	drawing.name_box.text = "Old Faithful"
	drawing.name_box.text_submitted.emit(drawing.name_box.text)
	await _settle()
	_check(app.game.bench(true).parts.left.name == "Old Faithful", "it can't be named.")

	# The montage, skipped half way.
	Motion.speed = 1.0
	await _press("Build it")
	await create_timer(0.1).timeout
	var shows := screen.find_children("*", "Montage", true, false)
	_check(shows.size() == 1 and shows[0].pieces.has("twin_barrel"), "the montage didn't show what's new.")
	_pointer.move(Vector2(640, 400))
	_pointer.click(MOUSE_BUTTON_LEFT, true)
	_pointer.click(MOUSE_BUTTON_LEFT, false)
	await _settle()
	Motion.speed = 0.0
	_check(screen.find_children("*", "Montage", true, false).is_empty(), "a click didn't skip the montage.")
	var made: Array = app.game.bench(true).parts.left.places.map(func(p: Dictionary) -> String: return p.piece).filter(func(id: String) -> bool: return id != "")
	await _press("Test fire", screen.find_children("*", "AskBox", true, false)[0])
	var range := app.screen as BattleScreen
	_check(range != null, "the test range didn't open.")
	if range == null:
		return
	var fights: Array = range.view.units[0].rig.left.pieces.duplicate()
	fights.sort()
	made.sort()
	_check(fights == made and range.view.arms[0].weapon.name == "Old Faithful", "what was built isn't what fights: %s, not %s." % [fights, made])
	_check(range.view.arms[0].attack.rounds == 4, "a twin autocannon fires %d rounds." % range.view.arms[0].attack.rounds)
	range.aim(0)
	for unit: Dictionary in range.view.units:
		if unit.id != 0 and range.field.aims.has(unit.cell) and range.view.arms[0].ready:
			range.point_at(unit.cell)
			await range.press()
			var after: Array = range.view.units.filter(func(u: Dictionary) -> bool: return u.id == unit.id)
			_check(after.is_empty() or after[0].armour.body < unit.armour.body, "the target wasn't hurt.")
	range._guard = PressGuard.new()
	await range.end_turn()
	await _press("Leave")
	_check(app.screen is GarageScreen and app.game.bench(true).parts.left.armour == app.game.bench(true).parts.left.full, "the range didn't go back to the garage.")


# ---- A run ----

## `home` drives home from the first workshop.
func _play_run(home := false) -> void:
	var before := app.game.garage()
	var had: Dictionary = app.game.bench(true).bins
	_driving = home
	await _set_out()
	_check(app.game.bench(false).bins == had, "the bins didn't come on the run.")
	var steps := 0
	while steps < 400 and _wrong.size() < 20:
		steps += 1
		if app.screen is BattleScreen:
			await _play_turn(app.screen)
		elif app.screen is SalvageScreen:
			await _reopen()
			await _use_salvage()
		elif app.screen is WorkshopScreen:
			await _reopen()
			await _use_workshop()
		else:
			break
	_check(app.screen is ResultScreen, "it never ended.")
	if app.screen is ResultScreen:
		var after := app.game.garage()
		_check(after.cores >= before.cores, "cores were lost.")
		_check(app.game.run().is_empty() and not FileAccess.file_exists(_folder.path_join(Saves.RUN)), "the run is still there.")
		await _press("Back to the garage")
		_check(app.screen is GarageScreen, "the garage didn't open.")


func _set_out() -> void:
	if Pointer.button(app, "Build it") != null:
		await _press("Build it")
		await _press("Set out", app.screen.find_children("*", "AskBox", true, false)[0])
	else:
		await _press("Set out")
	var map := app.screen as MapScreen
	_check(map != null, "the map didn't open.")
	var was: String = app.game.garage().here
	map.pick(_going_to)
	await _settle()
	_check(app.game.garage().here == _going_to and map.land.lorry == Vector2(map._areas[_going_to].at), "the lorry didn't get to %s." % _going_to)
	_count.areas += int(was != _going_to)
	await _press("Start the run")
	_check(app.game.run().get("area_id", "") == _going_to, "the run isn't in %s." % _going_to)


## Closes the game in the middle of a run, and carries on from the save.
func _reopen() -> void:
	var run := app.game.run()
	var bench := app.game.bench(false)
	var view: Dictionary = app.game.view() if run.stage == "battle" else {}
	await _open()
	_check(not app.screen is GarageScreen and not app.screen is MenuScreen, "it didn't go straight back to the run.")
	_check(app.game.run() == run and app.game.bench(false) == bench, "the run came back different.")
	if run.stage == "battle":
		_check(app.game.view() == view, "the battle came back different.")


func _play_turn(screen: BattleScreen) -> void:
	if screen.view.ended != "":
		_count.maps += 1
		var won: bool = screen.view.ended == "won"
		if screen.view.turn % 2 == 0:
			await _reopen()      # After the last shot, but before anything was pressed.
		var run := app.game.run()
		_count.won += int(won and run.finished + 1 == run.maps.size())
		_count.lost += int(not won)
		await _press("Carry on")
		return
	if screen.view.turn > 60:
		# Nothing left to fight with, and nobody left who can reach it. A player would stop too.
		_count.lost += 1
		await _press("Leave")
		await _press("Give up the run")
		await _press("Give up", app.screen.find_children("*", "AskBox", true, false)[0])
		return
	if screen.view.turn == 4 and screen.view.moves == screen.view.full_moves:
		await _reopen()
		screen = app.screen
	for step: Dictionary in app.game.suggest(1.0 / (1.0 + maxf(screen.view.turn - 14, 0) / 3.0)):
		match step.do:
			"move":
				screen.point_at(step.to)
				screen._wanted = step.facing
				screen._look()
				if not screen.field.path.is_empty():
					await screen.press()
					var off: Vector2i = (screen._mech().cell - step.to).abs()
					_check(screen.view.ended != "" or off.x + off.y <= (1 if screen.view.twist.slides else 0) and screen._mech().facing == step.facing, "the mech didn't go where it was sent.")
			"fire":
				screen.aim(step.side)
				for each: Dictionary in screen._aims:
					if each.way == step.way and (each.way >= 0 or each.spot == step.spot):
						screen.point_at(each.spot if each.way < 0 else each.cells[0])
				_check(screen._aim.get("way", -9) == step.way, "a shot couldn't be aimed.")
				await screen.press()
			"end":
				screen._guard = PressGuard.new()
				await screen.end_turn()
		if screen.view.ended != "":
			break
	for each in screen.mistakes:
		_check(false, each)
	screen.mistakes.clear()


func _use_salvage() -> void:
	var screen := app.screen as SalvageScreen
	var run := app.game.run()
	# The first that fits, or whatever comes.
	var which := 0
	for i: int in run.offers.size():
		if screen.cards[i].foot.begins_with("Fits"):
			_pointer.move(screen.cards[i].get_global_rect().get_center())
			await process_frame
			_check(not screen.facts.after.is_empty(), "pointing at a component showed no comparison.")
			which = i
	_pointer.press(screen.cards[which])
	await _settle()
	_count.taken += 1
	if run.picks > 1:
		_check(app.game.run().stage == "salvage" and app.game.run().picks == run.picks - 1, "taking one thing didn't leave the rest.")


func _use_workshop() -> void:
	var screen := app.screen as WorkshopScreen
	for part: String in screen.tinker.parts():
		_pointer.press(screen.tinker._tabs[part])
		await _settle()
		var mend := Pointer.button(screen, "Repair")
		if mend != null and not mend.disabled and app.game.run().scrap > 0:
			var before: int = app.game.bench(false).parts[part].armour
			_pointer.press(mend)
			await _settle()
			if app.game.bench(false).parts[part].armour > before:
				_count.repaired += 1
			else:
				_check(screen._note.text != "", "a repair did nothing and didn't say why.")
	# Buys something if there's money, and sells it again.
	await _press("For sale")
	for ware: Dictionary in app.game.run().stock:
		if ware.price > app.game.run().scrap or _count.bought > _count.maps:
			continue
		var had: int = app.game.bench(false).bins.get(ware.piece, 0)
		await _press(Kit.title(ware.piece), screen._cards)
		_count.bought += 1
		_check(app.game.bench(false).bins.get(ware.piece, 0) == had + 1, "what was bought isn't in the bins.")
		var kind: String = Kit.one(ware.piece).kind
		_pointer.press(screen.tinker._tabs["left" if kind == "weapon" else kind])
		await _settle()
		await _press("Your bins")
		var scrap: int = app.game.run().scrap
		await _second(screen, ware.piece)
		if Kit.one(ware.piece).rare:
			await _press("Sell it")
		_check(app.game.run().scrap == scrap + Kit.one(ware.piece).worth and app.game.bench(false).bins.get(ware.piece, 0) == had, "it wasn't sold.")
		_count.sold += 1
		break
	if _driving:
		await _drive_home()
		return
	await _press("On to the next map")
	if app.screen == screen:
		await _press("Go on")
	_check(app.screen is BattleScreen, "the next map didn't start.")


func _drive_home() -> void:
	var fitted := _pieces_of(app.game.bench(false))
	await _press("Drive home")
	await _press("Drive home", app.screen.find_children("*", "AskBox", true, false)[0])
	_check(app.screen is ResultScreen, "it didn't say how the run ended.")
	_check(_pieces_of(app.game.bench(true)) == fitted, "the mech that came home isn't the one that was driven.")
	_count["drove home"] += 1


## Everything a mech is made of.
func _pieces_of(bench: Dictionary) -> Array:
	var all := []
	for part: String in bench.parts:
		for place: Dictionary in bench.parts[part].get("places", []):
			all.append([part, place.place, place.piece])
	return all


# ---- The rest ----

## Walks up to the first enemies and stands there.
func _lose() -> void:
	seed(7)
	await _set_out()
	var screen := app.screen as BattleScreen
	while screen.view.ended == "" and screen.view.turn < 80:
		if not screen.view.units.any(func(u: Dictionary) -> bool: return u.id != 0 and u.awake):
			var best: Vector2i = screen._mech().cell
			for cell: Vector2i in screen._places:
				if cell.x > best.x:
					best = cell
			screen.point_at(best)
			await screen.press()
		screen._guard = PressGuard.new()
		await screen.end_turn()
	_check(screen.view.ended == "lost", "standing still didn't lose.")
	_count.lost += 1
	var fitted := _pieces_of(app.game.bench(false)).map(func(p: Array) -> String: return p[2])
	var along: Dictionary = app.game.bench(false).bins
	var had: Dictionary = app.game.bench(true).bins
	await _press("Carry on")
	_check(app.screen is ResultScreen, "it didn't say how the run ended.")
	# The garage builds the last mech again from what's in the bins.
	var left: Dictionary = app.game.bench(true).bins
	for each: Array in _pieces_of(app.game.bench(true)):
		left[each[2]] = left.get(each[2], 0) + 1
	_check(along.keys().all(func(id: String) -> bool: return left.get(id, 0) >= along[id]), "what was in the bins is gone.")
	_check(not fitted.has("twin_barrel") or left.get("twin_barrel", 0) <= had.get("twin_barrel", 0), "what was on the mech came home.")
	await _press("Back to the garage")


func _give_up() -> void:
	await _set_out()
	await _play_turn(app.screen)
	await _press("Leave")
	await _press("Back to the run")
	_check(app.screen is BattleScreen, "the garage didn't lead back to the run.")
	await _press("Leave")
	await _press("Give up the run")
	await _press("Give up", app.screen.find_children("*", "AskBox", true, false)[0])
	_check(app.screen is ResultScreen, "it didn't say how the run ended.")
	await _press("Back to the garage")


func _spend() -> void:
	var before := app.game.garage()
	await _press("Upgrades")
	if before.cores < 3:
		_check(false, "there are only %d cores to spend." % before.cores)
		return
	await _press("Scrap heap")
	await _press("Build", app.screen.find_children("*", "AskBox", true, false)[0])
	_check(app.game.garage().cores == before.cores - 3 and app.game.garage().upgrades[0].level == 1, "Stores wasn't built.")


## Starts a second game beside the first, looks round the map in it, and throws it away.
func _use_slots() -> void:
	var first := app.game.garage()
	var mech := app.game.bench(true)
	await _press("Menu")
	await _press("Saves")
	_check(Pointer.button(app, "Throw away") != null, "the first save isn't shown.")
	await _press("Save 2")
	await _press("Open the garage")
	var fresh := app.game.garage()
	_check(fresh.runs == 0 and fresh.cores == 0 and fresh.here == "overgrown_war", "the second save didn't start from nothing.")
	_check(fresh.areas.values().filter(func(a: Dictionary) -> bool: return a.open).size() == 1, "a new game has more than one area open.")
	await _press("Build it")
	await _press("Set out", app.screen.find_children("*", "AskBox", true, false)[0])
	var map := app.screen as MapScreen
	_check(Pointer.button(map, "Start the run") != null, "there's no starting in the first area.")
	await _press("Low Tide")
	_check(map.picked == "low_tide" and Pointer.button(map, "Start the run") == null, "a run could be started down a closed road.")
	_check(app.game.garage().here == "overgrown_war", "the lorry went down a closed road.")
	await _press("Overgrown War")
	_check(Pointer.button(map, "Start the run") != null, "it couldn't go back to the first area.")
	await _press("Back to the garage")
	await _press("Menu")
	await _press("Carry on")
	_check(app.game.garage() == fresh, "carrying on didn't open the newest save.")
	await _press("Menu")
	await _press("Saves")
	await _press("Save 1")
	_check(app.game.garage() == first and app.game.bench(true) == mech, "the first save came back different.")

	# With everything moving, the lorry takes its time.
	Motion.speed = 8.0
	app.go(MapScreen.new())
	await _settle()
	map = app.screen
	map.pick("the_works")
	_check(map.busy, "the lorry didn't set off.")
	var waited := 0
	while map.busy and waited < 2000:
		waited += 1
		await process_frame
	Motion.speed = 0.0
	_check(map.land.lorry == Vector2(map._areas.the_works.at), "the lorry stopped short.")
	map.pick("overgrown_war")
	await _press("Back to the garage")

	await _press("Menu")
	await _press("Saves")
	var rows := app.screen.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.text == "Throw away")
	_check(rows.size() == 2, "there should be two saves to throw away, not %d." % rows.size())
	_pointer.press(rows[1])
	await _settle()
	await _press("Throw it away")
	_check(app.saves.about(app.game, 2).is_empty() and not app.saves.about(app.game, 1).is_empty(), "the wrong save was thrown away.")
	var kept := Array(DirAccess.get_files_at(_folder + "_2")).filter(func(name: String) -> bool: return name.contains(".thrown-away-"))
	_check(kept.size() == 1, "what was thrown away can't be got back.")
	await _press("Save 1")
	_check(app.game.garage() == first, "the first save went with it.")


func _break_saves() -> void:
	var garage := app.game.garage()
	var file := _folder.path_join(Saves.GARAGE)
	var good := FileAccess.get_file_as_string(file)
	# Another copy of the game saves something else.
	_write(file, good + " ")
	_pointer.press((app.screen as GarageScreen).tinker._tabs.left)
	await _settle()
	_check(FileAccess.get_file_as_string(file) == good + " ", "it wrote over another copy's save.")
	_check(Pointer.button(app, "Carry on") != null, "it didn't say that it had stopped saving.")
	# A damaged file is kept, not lost.
	_write(file, good.left(good.length() / 2))
	await _open()
	_check(not app.saves.notices.is_empty() and Pointer.button(app, "Carry on") != null, "it didn't say that the garage was damaged.")
	_check(app.game.garage().runs == 0, "half a garage was loaded.")
	var kept := Array(DirAccess.get_files_at(_folder)).filter(func(name: String) -> bool: return name.contains(".old-"))
	_check(kept.size() == 1, "the damaged file wasn't set aside.")
	_write(file, good)
	await _open()
	_check(app.game.garage() == garage, "the garage came back different.")


func _write(path: String, text: String) -> void:
	var out := FileAccess.open(path, FileAccess.WRITE)
	out.store_string(text)
	out.close()
