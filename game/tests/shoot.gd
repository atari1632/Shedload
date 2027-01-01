extends SceneTree
## Saves pictures of the screens, to look over. It needs a display, but not yours:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://tests/shoot.gd -- <folder> [seed=3]
##
## With `menu`, it shows the menu, the saves and the world map, and with `areas` a battle in
## each area, or only in `area=<id>`. With `twists`, or `twists area=<id>`, it shows what each area
## does that no other does, before, as it's due and as it happens. With `run`, or `run in=<id>` for somewhere else, it shows the garage and a whole run, with `bench` only the bench, the montage
## and the test range, with `effects` one of each kind of shot, with `rare` whatever is too
## daft to be sold in a shop, with `gadgets` bodies, chassis and what gadgets do, and without
## any of them, one battle.

const OwnFolder := preload("res://tests/own_folder.gd")

var _folder := ""
var _count := 0


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	_folder = words[0]
	root.size = Vector2i(1280, 800)
	var app: App = load("res://app/app.tscn").instantiate()
	app.saves.folder = OwnFolder.make("shoot").path_join("saves")
	root.add_child(app)
	await process_frame
	if words.has("menu"):
		await _shoot_menu(app)
		OwnFolder.clear(app.saves.folder.get_base_dir())
		quit()
		return
	app.play(1)
	await process_frame
	var only := Array(words).filter(func(w: String) -> bool: return w.begins_with("area="))
	if words.has("areas") or words.has("twists") or not only.is_empty():
		app.game.stock_up()
		for area: Dictionary in app.game.catalogue().areas:
			if only.is_empty() or only.has("area=" + area.id):
				if words.has("twists"):
					await _shoot_twist(app, area)
				else:
					await _shoot_area(app, area)
		OwnFolder.clear(app.saves.folder.get_base_dir())
		quit()
		return
	if words.has("run"):
		Motion.speed = 0.0
		seed(5)
		for word in words:
			if word.begins_with("luck="):
				seed(int(word))
		await _shoot_run(app)
		OwnFolder.clear(app.saves.folder.get_base_dir())
		quit()
		return
	app.game.stock_up()
	if app.screen is GarageScreen:
		(app.screen as GarageScreen).refresh()
	if words.has("bench"):
		await _shoot_bench(app)
		OwnFolder.clear(app.saves.folder.get_base_dir())
		quit()
		return
	if words.has("rare"):
		await _shoot_rare(app)
		OwnFolder.clear(app.saves.folder.get_base_dir())
		quit()
		return
	if words.has("gadgets"):
		await _shoot_gadgets(app)
		OwnFolder.clear(app.saves.folder.get_base_dir())
		quit()
		return
	if words.has("effects"):
		await _shoot_effects(app)
		OwnFolder.clear(app.saves.folder.get_base_dir())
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
	OwnFolder.clear(app.saves.folder.get_base_dir())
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


## Fits a list of components to one part.
func _fit(tinker: TinkerBench, part: String, pieces: Array[String]) -> void:
	tinker.pick(part)
	for id in pieces:
		tinker.fit(id)


func _shoot_bench(app: App) -> void:
	var garage: GarageScreen = app.screen
	var tinker := garage.tinker
	await _shoot("garage")
	_fit(tinker, "left", ["autocannon", "twin_barrel", "30_mm", "drum", "hollow_point", "gimbal", "heat_fins"])
	tinker.drawing.place_picked.emit("barrel")
	tinker.look_at_piece("triple_barrel")
	garage.bins.point_at("triple_barrel")
	await _shoot("barrels")
	tinker.look_at_piece("")
	garage.bins.point_at("")
	_fit(tinker, "right", ["acid_lobber"])
	await _shoot("lobber")
	# Half way through dragging something onto the drawing.
	garage.bins.only("")
	await process_frame
	var pointer := preload("res://tests/pointer.gd").new(root)
	var from: Vector2 = garage.bins.cells[3].get_global_rect().get_center()
	pointer.move(from)
	pointer.click(MOUSE_BUTTON_LEFT, true)
	for step: float in [0.2, 0.6, 1.0]:
		pointer.move(from.lerp(Vector2(560, 300), step))
	await _shoot("drag")
	pointer.click(MOUSE_BUTTON_LEFT, false)
	for part: String in ["chassis", "body"]:
		tinker.pick(part)
		await _shoot(part)
	tinker.pick("left")
	garage.ready_to_go()
	for i in 6:
		await create_timer(0.55).timeout
		await _shoot("montage")
	for child in garage.get_children():
		if child is Montage:
			child.end()
	await _shoot("ready")
	garage.test_fire()
	await _shoot("range")
	var screen: BattleScreen = app.screen
	for turn in 4:
		for side in 2:
			await _fire(screen, side)
		screen._guard = PressGuard.new()
		await screen.end_turn()
	await _shoot("range")


func _shoot_rare(app: App) -> void:
	var garage: GarageScreen = app.screen
	_fit(garage.tinker, "chassis", ["the_lads"])
	await _shoot("chassis")
	_fit(garage.tinker, "body", ["ice_cream_van"])
	await _shoot("body")
	_fit(garage.tinker, "right", ["pile_driver", "boxing_glove"])
	garage.bins.point_at("boxing_glove")
	await _shoot("glove")
	_fit(garage.tinker, "left", ["lion_cannon", "twin_belt", "bagpipes"])
	garage.bins.point_at("lion_cannon")
	await _shoot("cannon")
	app.picked.merge({"chassis": "the_lads", "body": "ice_cream_van", "left": "lion_cannon,twin_belt", "right": "pile_driver,boxing_glove", "seed": 4}, true)
	app.fight()
	var screen: BattleScreen = app.screen
	await _shoot("start")
	for turn in 9:
		if screen.view.ended != "":
			break
		var foes: Array = screen.view.units.filter(func(u: Dictionary) -> bool: return not u.ours and u.awake)
		if screen.view.arms[0].ready and not foes.is_empty():
			screen.aim(0)
			var near := func(c: Vector2i) -> int: return foes.map(func(u: Dictionary) -> int: return absi(u.cell.x - c.x) + absi(u.cell.y - c.y)).min()
			var spots: Array = screen.field.aims.keys()
			spots.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return near.call(a) < near.call(b))
			screen.point_at(spots[0])
			await _shoot("aim")
			screen.press()
			await create_timer(0.45).timeout
			await _shoot("flight")
			await create_timer(0.4).timeout
			await _shoot("landed")
			while screen.busy:
				await process_frame
		var best: Vector2i = screen.view.units[0].cell
		for cell: Vector2i in screen._places:
			if cell.x > best.x and screen.field.danger.get(cell, 0) == 0 and turn < 5:
				best = cell
		screen.point_at(best)
		await screen.press()
		screen._guard = PressGuard.new()
		screen.end_turn()
		await create_timer(0.35).timeout
		await _shoot("turn-end")
		while screen.busy:
			await process_frame
		await _shoot("turn-%d" % screen.view.turn)
	print("mistakes: ", screen.mistakes)
	# Somebody who's carrying something rare.
	for each in range(1, 60):
		app.picked.seed = each
		app.fight()
		screen = app.screen
		var found: Array = screen.view.units.filter(func(u: Dictionary) -> bool: return not u.carries.is_empty())
		if not found.is_empty():
			screen.field.look(found[0].cell)
			await create_timer(0.6).timeout
			screen.point_at(found[0].cell)
			await _shoot("carrier")
			break


## One picture of each kind of effect, on the range.
func _shoot_effects(app: App) -> void:
	var garage: GarageScreen = app.screen
	Motion.speed = 1.0
	for build: Array in [["flamethrower"], ["napalm_lobber"], ["acid_sprayer"], ["foam_gun"], ["arc_coil"], ["mortar", "smoke"], ["mine_layer"], ["autocannon", "bent_barrel"], ["rotary_gun"], ["laser", "splitter_prism"], ["rocket_rack"], ["harpoon"]]:
		var pieces: Array[String] = []
		pieces.assign(build)
		_fit(garage.tinker, "right", pieces)
		print(garage.tinker.bench.parts.right.name, ": ", garage._note.text)
		garage.test_fire()
		var screen: BattleScreen = app.screen
		for tries in 3:
			if await _hit(screen, build[0]):
				break
		await _shoot("after-" + build[0])
		screen.stop_aiming()
		await screen.end_turn()
		await _shoot("later-" + build[0])
		screen._leave()
		garage = app.screen


## Fires the right weapon at whatever it can hit, moving up if there's nothing. Takes a
## picture half way through the shot.
func _hit(screen: BattleScreen, name: String) -> bool:
	var near: Array = screen.view.units.filter(func(u: Dictionary) -> bool: return u.id != 0)
	if screen.view.arms[1].ready:
		screen.aim(1)
		var spots: Array = near.map(func(u: Dictionary) -> Vector2i: return u.cell)
		if name == "mine_layer":
			spots = [screen.view.units[0].cell + Vector2i(2, 1)]
		for spot: Vector2i in spots:
			if screen.field.aims.has(spot):
				screen.point_at(spot)
				if not screen.tags.previews.is_empty() or name == "mine_layer":
					await _shoot("aim-" + name)
					screen.press()
					await create_timer(0.3).timeout
					await _shoot("shot-" + name)
					while screen.busy:
						await process_frame
					return true
		screen.stop_aiming()
	var best: Vector2i = screen.view.units[0].cell
	for cell: Vector2i in screen._places:
		if cell.x > best.x or cell.x == best.x and cell.y > best.y:
			best = cell
	screen.point_at(best)
	await screen.press()
	await screen.end_turn()
	return false


func _shoot_run(app: App) -> void:
	var garage: GarageScreen = app.screen
	await _shoot("starter")
	garage.turn_to("upgrades")
	await _shoot("upgrades")
	garage.name_box.text = "First try"
	garage._keep()
	garage.turn_to("blueprints")
	await _shoot("blueprints")
	garage.turn_to("paint")
	garage._cards.get_child(4).pressed.emit()
	await _shoot("paint")
	(app.screen as GarageScreen).set_out()
	for word in OS.get_cmdline_user_args():
		if word.begins_with("in="):
			app.game.stock_up()
			app.go(MapScreen.new())
			(app.screen as MapScreen).pick(word.trim_prefix("in="))
	await _shoot("map")
	(app.screen as MapScreen).set_out()
	var seen := {}
	for step in 400:
		if app.screen is BattleScreen:
			var screen: BattleScreen = app.screen
			if screen.view.ended != "":
				await _shoot("ended")
				seen.erase("drops")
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
			if not screen.view.drops.is_empty() and not seen.has("drops"):
				seen.drops = true
				screen.field.look(screen.view.drops[0].cell, true)
				screen.point_at(screen.view.drops[0].cell)
				await _shoot("drops")
		elif app.screen is SalvageScreen:
			var screen: SalvageScreen = app.screen
			for card in screen.cards:
				if card.foot.begins_with("Fits"):
					card.mouse_entered.emit()
			await _shoot("salvage")
			screen._then(app.game.take(app.game.run().offers.size() - 2))
		elif app.screen is WorkshopScreen:
			var screen: WorkshopScreen = app.screen
			await _shoot("workshop")
			screen.tinker.pick("right")
			screen.turn_to("sale")
			await _shoot("sale")
			for part: String in screen.tinker.parts():
				if app.game.repair(part):
					screen.done()
			screen.leave()
		else:
			await _shoot("result")
			return


func _shoot_menu(app: App) -> void:
	var menu: MenuScreen = app.screen
	await _shoot("first")
	menu.begin(1)
	await _shoot("briefing")
	app.game.stock_up()
	app.save()
	app.go(MapScreen.new())
	var map: MapScreen = app.screen
	await _shoot("map")
	map.pick("bad_water")
	await create_timer(0.8).timeout
	await _shoot("driving")
	await create_timer(3.0).timeout
	for id: String in ["the_works", "cinder_peak"]:
		map.pick(id)
		await create_timer(2.5).timeout
		await _shoot(id)
	app.play(2)
	app.save()
	app.go(MapScreen.new())
	await _shoot("map-at-first")
	(app.screen as MapScreen).pick("the_works")
	await create_timer(1.5).timeout
	await _shoot("closed")
	app.go(MenuScreen.new())
	await _shoot("menu")
	(app.screen as MenuScreen).show_saves()
	await _shoot("saves")


## A battle in one area: the start, the whole map, and the boss.
func _shoot_area(app: App, area: Dictionary) -> void:
	app.go(BattleScreen.new(), {"mission": area.maps[-1].id, "drive": true, "seed": 3})
	var screen: BattleScreen = app.screen
	await create_timer(0.3).timeout
	await _shoot(area.id)
	var field := screen.field
	field.look(Vector2i(field.size_in_tiles.x / 2 + 1, field.size_in_tiles.y / 2), true)
	field.far = 19.0
	field.far_goal = 19.0
	await _shoot(area.id + "-all")
	field.far = Field.USUAL
	field.far_goal = Field.USUAL
	for unit: Dictionary in screen.view.units:
		if unit.kind == area.boss.id:
			screen.field.look(unit.cell, true)
			screen.point_at(unit.cell)
			await _shoot(area.id + "-boss")


func _shoot_twist(app: App, area: Dictionary) -> void:
	if area.twist.kind == "":
		return
	app.go(BattleScreen.new(), {"mission": area.maps[1].id, "drive": true, "seed": 5})
	var screen: BattleScreen = app.screen
	var field := screen.field
	field.far = 15.0
	field.far_goal = 15.0
	# Somewhere in the middle, where there's more of it.
	field.look(Vector2i(field.size_in_tiles.x / 2, field.size_in_tiles.y / 2), true)
	await create_timer(0.3).timeout
	await _shoot(area.id)
	field.look(screen._mech().cell, true)
	field.far = Field.USUAL
	field.far_goal = Field.USUAL
	if screen.view.twist.in < 0:
		return
	while screen.view.twist.in > 0 and screen.view.ended == "":
		await create_timer(0.8).timeout
		await screen.end_turn()
	await create_timer(1.3).timeout
	screen.point_at(screen._mech().cell + Vector2i(2, 1))
	await _shoot(area.id + "-due")
	screen.end_turn()
	for i in 9:
		await create_timer(0.3).timeout
		await _shoot("%s-%d" % [area.id, i])


func _shoot_gadgets(app: App) -> void:
	var garage: GarageScreen = app.screen
	var tinker := garage.tinker
	_fit(tinker, "body", ["van", "composite", "mirror_foil", "fan", "generator", "radar", "winch", "turbo", "jump_jets"])
	tinker.look_at_piece("sloped_plate")
	garage.bins.point_at("sloped_plate")
	await _shoot("van")
	tinker.drawing.place_picked.emit("nose")
	garage.bins.point_at("ram_plate")
	tinker.look_at_piece("ram_plate")
	await _shoot("nose")
	_fit(tinker, "body", ["gunship", "shock_plate", "oil_slick"])
	_fit(tinker, "chassis", ["six_wheeler", "balloon_tyres", "twin_diesel", "hydraulic_springs"])
	tinker.look_at_piece("paddle_tyres")
	garage.bins.point_at("paddle_tyres")
	await _shoot("chassis")
	tinker.pick("roof")
	await _shoot("no-roof-gun")
	_fit(tinker, "roof", ["acid_sprayer"])
	await _shoot("roof")
	for body: Array in [["van", "winch", "turbo", "jump_jets"], ["van", "smoke_launcher", "oil_slick", "shield_dome"], ["van", "shock_pulse", "mine_dropper", "decoy"], ["gunship", "oil_slick"]]:
		if not app.screen is GarageScreen:
			app.go(GarageScreen.new())
		await process_frame
		tinker = (app.screen as GarageScreen).tinker
		var pieces: Array[String] = []
		pieces.assign(body)
		_fit(tinker, "body", pieces)
		app.go(BattleScreen.new(), {"mission": "clear", "drive": true, "seed": 4})
		var screen: BattleScreen = app.screen
		await _shoot("fight-" + body[1])
		for which: int in [3, 4, 5]:
			if screen._gadget(which).is_empty():
				continue
			screen.aim(which)
			for each: Dictionary in screen._aims:
				if each.way < 0 and each.spot.x > screen._mech().cell.x:
					screen.point_at(each.spot)
			if screen._aims.size() == 1 and screen._aims[0].way >= 0:
				screen.point_at(screen._mech().cell)
			await _shoot("aim-" + screen._gadget(which).trick if screen.arm >= 0 else "no-aim")
			if screen.arm >= 0:
				screen.press()
				await create_timer(0.35).timeout
				await _shoot("doing")
				while screen.busy:
					await process_frame
				await _shoot("done")
		if not screen.mistakes.is_empty():
			print("mistakes: ", screen.mistakes)
