class_name ResultScreen
extends Screen
## The end of a run, and what it brought home.

var home := Button.new()


func _ready() -> void:
	var run := game.run()
	var got := game.come_home()
	app.save()
	var middle := CenterContainer.new()
	middle.set_anchors_preset(Control.PRESET_FULL_RECT)
	var panel := PanelContainer.new()
	panel.theme_type_variation = "HazardPanel"
	panel.custom_minimum_size.x = 640
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 18)
	var title := Label.new()
	title.theme_type_variation = "TitleLabel"
	title.text = {"won": "The way is clear", "home": "Home in one piece", "lost": "The run ends here"}[run.ending]
	var route := RouteStrip.new()
	route.custom_minimum_size = Vector2(590, 52)
	route.show_run(run)
	var words: Array[String] = []
	words.append("%s: all %d maps finished." % [run.area, run.maps.size()] if run.ending == "won" else "%s: %d of %d maps finished." % [run.area, run.finished, run.maps.size()])
	words.append("%s brought home." % Words.count(got.cores, "core") if got.cores > 0 else "No cores this time. They come from finished maps.")
	if not got.pieces.is_empty():
		words.append("New in the bins: %s." % _listed(got.pieces))
	if run.ending == "lost":
		words.append("Lost with the mech: %s." % _listed(got.lost) if not got.lost.is_empty() else "Nothing on the mech will be missed. It was all plain.")
	if not got.opened.is_empty():
		words.append("New roads on the map: %s." % " and ".join(got.opened.map(func(id: String) -> String: return _area(id).name)))
	# The last area of all, and for the first time.
	var end: String = game.catalogue().areas[-1].id
	if run.ending == "won" and run.area_id == end and game.garage().areas[end].cleared == 1:
		title.text = "The line has stopped"
		words.push_front("It's quiet in the Works. Somebody has pinned your name to the clocking-in board, under Foreman.\n")
		words.append("\nThat's the whole country cleared, or as much of it as needed to be. There's nothing to stop you going round again.")
	var body := Label.new()
	body.text = "\n".join(words)
	body.custom_minimum_size.x = 590
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	home.text = "Back to the garage"
	home.theme_type_variation = "PrimaryButton"
	home.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	home.pressed.connect(func() -> void: app.go(GarageScreen.new()))
	for each: Control in [title, route, body, home]:
		column.add_child(each)
	panel.add_child(column)
	middle.add_child(panel)
	add_child(middle)
	home.grab_focus()
	if run.ending != "lost":      # That was heard when it happened.
		SoundBox.cue("run_won" if run.ending == "won" else "drive_home")


func _area(id: String) -> Dictionary:
	return game.catalogue().areas.filter(func(a: Dictionary) -> bool: return a.id == id)[0]


## "Drum, Turbo and 2 of Tin Sheet".
static func _listed(ids: Array) -> String:
	var counts := {}
	for id: String in ids:
		counts[id] = counts.get(id, 0) + 1
	var names: Array = counts.keys().map(func(id: String) -> String: return Kit.title(id) if counts[id] == 1 else "%d of %s" % [counts[id], Kit.title(id)])
	return ", ".join(names) if names.size() < 2 else ", ".join(names.slice(0, -1)) + " and " + str(names[-1])
