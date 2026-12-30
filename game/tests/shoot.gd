extends SceneTree
## Saves pictures of the screens, to look over. It needs a display, but not yours:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://tests/shoot.gd -- <folder> [seed=3] [up]
##
## With `run`, it shows the garage and a whole run. Without, one battle.

const OwnFolder := preload("res://tests/own_folder.gd")

var _folder := ""
var _count := 0


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	_folder = words[0]
	Iso.down = not words.has("up")
	root.size = Vector2i(1280, 800)
	var app: App = load("res://app/app.tscn").instantiate()
	app.saves.folder = OwnFolder.make("shoot")
	root.add_child(app)
	await process_frame
	if words.has("run"):
		Motion.speed = 0.0
		seed(5)
		await _shoot_run(app)
		OwnFolder.clear(app.saves.folder)
		quit()
		return
	if app.screen is GarageScreen:
		app.fight()
	var screen: BattleScreen = app.screen
	await _shoot("start")
	screen.point_at(screen.view.units[0].cell + Vector2i(2, 1))
	await _shoot("move")
	# Walks east until something is awake, taking the first shot that would hit.
	for turn in 30:
		if screen.view.ended != "":
			break
		if turn in [4, 6, 8, 10]:
			await _shoot("turn-%d" % screen.view.turn)
		for side in 2:
			if screen.view.ended == "" and await _fire(screen, side):
				pass
		if screen.view.ended == "":
			var best: Vector2i = screen.view.units[0].cell
			for cell: Vector2i in screen._places:
				if cell.x > best.x and screen.field.danger.get(cell, 0) == 0:
					best = cell
			screen.point_at(best)
			await screen.press()
			screen.end_turn()
			if turn == 5:
				await create_timer(0.5).timeout
				await _shoot("playing")
			while screen.busy:
				await process_frame
			screen._guard = PressGuard.new()
	await _shoot("end")
	print("mistakes: ", screen.mistakes)
	OwnFolder.clear(app.saves.folder)
	quit()


func _fire(screen: BattleScreen, side: int) -> bool:
	if not screen.view.arms[side].ready:
		return false
	screen.aim(side)
	for unit: Dictionary in screen.view.units:
		if unit.id == 0 or not screen.field.aims.has(unit.cell):
			continue
		screen.point_at(unit.cell)
		if screen.tags.previews.any(func(p: Dictionary) -> bool: return p.words.begins_with("-") or p.words == "Destroyed"):
			await _shoot("aim-%d" % screen.view.turn)
			await screen.press()
			return true
	screen.stop_aiming()
	return false


func _shoot(name: String) -> void:
	for i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	_count += 1
	root.get_texture().get_image().save_png("%s/%02d-%s.png" % [_folder, _count, name])


func _shoot_run(app: App) -> void:
	var garage: GarageScreen = app.screen
	await _shoot("garage")
	garage.tinker.look({"do": "turn", "part": "left", "dial": "firepower", "by": 1})
	await _shoot("dial")
	garage.tinker.alter({"do": "turn", "part": "left", "dial": "reload", "by": -1})
	garage.tinker.look({"do": "turn", "part": "left", "dial": "firepower", "by": 1})
	await _shoot("dial")
	garage.tinker.alter({"do": "reset", "part": "left"})
	garage.tinker.alter({"do": "fit", "part": "left", "id": "autocannon"})
	garage.tinker.alter({"do": "turn", "part": "left", "dial": "weight", "by": -3})
	garage.tinker.alter({"do": "turn", "part": "left", "dial": "weight", "by": -1})
	garage.tinker.look({"do": "fit", "part": "right", "id": "mortar"})
	await _shoot("heavy")
	garage.tinker.alter({"do": "fit", "part": "left", "id": "shotgun"})
	garage.tinker.pick("chassis")
	garage.tinker.look({"do": "fit", "part": "chassis", "id": "wheels"})
	await _shoot("chassis")
	garage.turn_to("upgrades")
	await _shoot("upgrades")
	garage.name_box.text = "First try"
	garage._keep()
	garage.turn_to("blueprints")
	await _shoot("blueprints")
	garage._ask_unlock({"kind": "chassis", "id": "wheels", "name": "Wheels", "cost": 0, "facts": []})
	await _shoot("ask")
	garage.set_out()
	var seen := {}
	for step in 400:
		if app.screen is BattleScreen:
			var screen: BattleScreen = app.screen
			if screen.view.ended != "":
				await _shoot("ended")
				app.game.finish()
				app.save()
				app.follow()
				continue
			if screen.view.turn in [1, 5] and not seen.has([screen.view.mission, screen.view.turn]):
				seen[[screen.view.mission, screen.view.turn]] = true
				await _shoot("%s-%d" % [screen.view.mission.to_lower(), screen.view.turn])
			for each: Dictionary in app.game.suggest(1.0 / (1.0 + maxf(screen.view.turn - 14, 0) / 3.0)):
				match each.do:
					"move": await screen._perform(app.game.move_to(each.to, each.facing))
					"fire": await screen._perform(app.game.fire(each.side, each.way, each.spot))
					"end": await screen._perform(app.game.end_turn())
				if screen.view.ended != "":
					break
		elif app.screen is SalvageScreen:
			var screen: SalvageScreen = app.screen
			for card in screen.cards:
				if card.corner == "Weapon":
					card.mouse_entered.emit()
			await _shoot("salvage")
			screen._then(app.game.take(app.game.run().offers.size() - 2))
		elif app.screen is WorkshopScreen:
			var screen: WorkshopScreen = app.screen
			await _shoot("workshop")
			screen.tinker.pick("right")
			screen.turn_to("stash")
			await _shoot("stash")
			for part: String in TinkerBench.PARTS:
				if app.game.repair(part):
					screen.done()
			screen.leave()
		else:
			await _shoot("result")
			return
