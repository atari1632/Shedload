extends SceneTree
## Uses the garage and plays whole runs through the real screens, without a window. The
## rules' own careful player picks the moves, and the screens make them. The game is
## closed and opened again on the way, and must come back exactly as it was.
##
##     <godot> --headless --path game --script res://tests/play_run.gd -- [runs=3] [first=1]

const OwnFolder := preload("res://tests/own_folder.gd")
const Pointer := preload("res://tests/pointer.gd")

var app: App
var _folder := OwnFolder.make("run")
var _pointer := Pointer.new(root)
var _wrong: Array[String] = []
var _where := ""
var _count := {"won": 0, "lost": 0, "opened again": 0, "maps": 0, "taken": 0, "bought": 0, "sold": 0, "repaired": 0, "honed": 0, "fitted": 0, "dials": 0, "mods": 0}


func _initialize() -> void:
	var runs := 3
	var first := 1
	for word in OS.get_cmdline_user_args():
		if word.begins_with("runs="):
			runs = int(word.get_slice("=", 1))
		elif word.begins_with("first="):
			first = int(word.get_slice("=", 1))
	Motion.speed = 0.0
	await _open()
	_where = "In the garage"
	await _use_garage()
	for i in runs:
		seed(first + i)
		_where = "Run %d" % (first + i)
		await _play_run()
	_where = "Losing"
	await _lose()
	_where = "Giving up"
	await _give_up()
	_where = "Upgrades"
	await _spend()
	_where = "Saves"
	await _break_saves()
	print(_count)
	for what: String in ["won", "maps", "taken", "bought", "sold", "repaired", "honed", "fitted", "dials", "mods"]:
		_check(runs < 3 or _count[what] > 0, "nothing was %s." % what)
	for each in _wrong:
		printerr(each)
	OwnFolder.clear(_folder)
	quit(1 if not _wrong.is_empty() else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_wrong.append("%s: %s" % [_where, what])


## Starts the game, or closes it and starts it again.
func _open() -> void:
	if app != null:
		root.remove_child(app)
		app.free()
		_count["opened again"] += 1
	app = load("res://app/app.tscn").instantiate()
	app.saves.folder = _folder
	root.add_child(app)
	await _settle()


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
	for part: String in TinkerBench.PARTS:
		_pointer.press(tinker._tabs[part])
		await _settle()
		_check(tinker.part == part, "its tab didn't show the %s." % part)
		_check(tinker.dials.size() == tinker.bench.parts[part].dials.size() and tinker.dials.size() >= 3, "the %s has %d dials." % [part, tinker.dials.size()])
		for id: String in tinker.dials:
			await _turn_and_back(tinker, id)
	_check(app.game.bench(true).facts == _facts_after_reopening(), "the mech wasn't saved as it's shown.")

	# Unlocking takes cores, and there are none yet.
	await _press("Legs", tinker)
	await _press("Wheels")
	_check(screen._note.text.contains("cores"), "it didn't say that Wheels cost cores.")
	_check(app.game.garage().cores == 0 and app.game.bench(true).parts.chassis.id == "legs", "a locked part was fitted.")

	# The other weapons.
	await _press("Shotgun", tinker)
	await _press("Chainsaw")
	_check(app.game.bench(true).parts.left.id == "chainsaw", "the chainsaw didn't go on.")
	await _press("Swap")
	_check(app.game.bench(true).parts.right.id == "chainsaw", "the sides didn't swap.")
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
	await _press("Swap")
	await _press("Weapons to fit")
	await _press("Shotgun")

	await _press("Test drive")
	await _press("Clear")
	_check(app.screen is BattleScreen and app.screen.view.mission == "Clear", "the test drive didn't start.")
	await _press("Leave")
	_check(app.screen is GarageScreen and app.game.run().is_empty(), "the test drive didn't come back.")


func _facts_after_reopening() -> Dictionary:
	var other := Game.new()
	other.load("res://content")
	other.load_garage(FileAccess.get_file_as_string(_folder.path_join(Saves.GARAGE)))
	return other.bench(true).facts


## What's shown before a step must be what the step then does.
func _turn_and_back(tinker: TinkerBench, id: String) -> void:
	var before: Dictionary = tinker.bench.facts
	for by: int in [-1, 1]:
		var row: DialRow = tinker.dials[id]
		var button := row.more if by > 0 else row.less
		var back := row.less if by > 0 else row.more
		if button.disabled:
			_check(button.tooltip_text != "", "a dial that can't turn doesn't say why.")
			if button.tooltip_text.contains("point"):
				_pointer.move(button.get_global_rect().get_center())
				await process_frame
				_check(tinker.facts.after.has("short"), "%s can't be looked at before there are points for it." % id)
			continue
		_pointer.move(button.get_global_rect().get_center())
		await process_frame
		var promised: Dictionary = tinker.facts.after
		_check(not promised.is_empty(), "pointing at %s showed no comparison." % id)
		_pointer.press(button)
		await _settle()
		_check(tinker.bench.facts == promised, "turning %s by %d did something other than what was shown." % [id, by])
		_check(tinker.bench.facts != before, "turning %s by %d changed nothing." % [id, by])
		_count.dials += 1
		_pointer.press(back)
		await _settle()
		_check(tinker.bench.facts == before, "turning %s back didn't put it back." % id)


# ---- A run ----

func _play_run() -> void:
	var cores: int = app.game.garage().cores
	await _press("Set out")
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
		_check(app.game.run().is_empty() and not FileAccess.file_exists(_folder.path_join(Saves.RUN)), "the run is still there.")
		await _press("Back to the garage")
		_check(app.game.garage().cores >= cores and app.screen is GarageScreen, "the garage didn't open.")


## Closes the game in the middle of a run, and carries on from the save.
func _reopen() -> void:
	var run := app.game.run()
	var bench := app.game.bench(false)
	var view: Dictionary = app.game.view() if run.stage == "battle" else {}
	await _open()
	_check(app.screen is GarageScreen, "it didn't open in the garage.")
	_check(app.game.run() == run and app.game.bench(false) == bench, "the run came back different.")
	if run.stage == "battle":
		_check(app.game.view() == view, "the battle came back different.")
	await _press("Carry on with the run")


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
					_check(screen.view.ended != "" or screen._mech().cell == step.to and screen._mech().facing == step.facing, "the mech didn't go where it was sent.")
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
	for i: int in run.offers.size():
		if run.offers[i].type == "part":
			_pointer.move(screen.cards[i].get_global_rect().get_center())
			await process_frame
			_check(not screen.facts.after.is_empty(), "pointing at a part showed no comparison.")
	# Mods first, because they're worth the most, and then whatever comes.
	var which := 0
	for i: int in run.offers.size():
		if run.offers[i].type == "mod":
			which = i
	_pointer.press(screen.cards[which])
	await _settle()
	_count.taken += 1
	if run.picks > 1:
		_check(app.game.run().stage == "salvage" and app.game.run().picks == run.picks - 1, "taking one thing didn't leave the rest.")


func _use_workshop() -> void:
	var screen := app.screen as WorkshopScreen
	for part: String in TinkerBench.PARTS:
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
		# Any mod that fits.
		for loose in screen.tinker._loose.get_children():
			if loose is Button and not loose.disabled:
				_pointer.move((loose as Button).get_global_rect().get_center())
				await process_frame
				_check(not screen.tinker.facts.after.is_empty(), "pointing at a mod showed no comparison.")
				_pointer.press(loose)
				await _settle()
				_count.mods += 1
				break
		var hone := Pointer.button(screen, "Add a point")
		if part == "body" and hone != null and not hone.disabled:
			_pointer.press(hone)
			await _settle()
			_count.honed += 1
		var up: Dictionary = screen.tinker.bench.parts[part]
		for dial: Dictionary in up.get("dials", []):
			if dial.why_not_up == "" and dial.id in ["armour", "firepower", "speed"]:
				_pointer.press((screen.tinker.dials[dial.id] as DialRow).more)
				await _settle()
				_count.dials += 1
	# Buys something if there's money, looks at it on the mech, and sells what came off.
	await _press("For sale")
	for ware: Dictionary in app.game.run().stock:
		if ware.price <= app.game.run().scrap and _count.bought <= _count.maps:
			var held: Array = app.game.shelf(false, "left" if ware.item.kind == "weapon" else ware.item.kind)
			await _press(ware.item.name, screen._cards)
			_count.bought += 1
			_check(app.game.shelf(false, screen.tinker.part).size() == held.size() + 1, "what was bought isn't in the stash.")
			_check(screen.tab == "stash", "the spares weren't shown.")
			await _press(ware.item.name, screen._cards)
			_check(app.game.bench(false).parts[screen.tinker.part].name == ware.item.name, "what was bought didn't go on.")
			_count.fitted += 1
			# Back as it was, and the new one's money back.
			var old: Array = app.game.shelf(false, screen.tinker.part)
			await _press(old[-1].name, screen._cards)
			await _press("Sell for", screen._cards)
			_count.sold += 1
			break
	await _press("On to the next map")
	if app.screen == screen:
		await _press("Go on")
	_check(app.screen is BattleScreen, "the next map didn't start.")


# ---- The rest ----

## Walks up to the first enemies and stands there.
func _lose() -> void:
	seed(7)
	await _press("Set out")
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
	await _press("Carry on")
	_check(app.screen is ResultScreen, "it didn't say how the run ended.")
	await _press("Back to the garage")


func _give_up() -> void:
	await _press("Set out")
	await _play_turn(app.screen)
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
	await _press("Stores")
	await _press("Build")
	_check(app.game.garage().cores == before.cores - 3 and app.game.garage().upgrades[0].level == 1, "Stores wasn't built.")
	if app.game.garage().cores >= 4:
		_pointer.press((app.screen as GarageScreen).tinker._tabs.chassis)
		await _settle()
		await _press("Chassis to fit")
		await _press("Wheels", (app.screen as GarageScreen)._cards)
		await _press("Unlock")
		_check(app.game.bench(true).parts.chassis.id == "wheels", "the wheels weren't unlocked and fitted.")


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
