extends SceneTree
## Saves pictures of the screens, to look over. It needs a display, but not yours:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://tests/shoot.gd -- <folder> [seed=3] [up]

var _folder := ""
var _count := 0


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	_folder = words[0]
	Iso.down = not words.has("up")
	root.size = Vector2i(1280, 800)
	var app: App = load("res://app/app.tscn").instantiate()
	root.add_child(app)
	await _shoot("bench" if app.screen is BenchScreen else "start")
	if app.screen is BenchScreen:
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
