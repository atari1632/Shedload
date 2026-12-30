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
	title.text = "The way is clear" if run.won else "The run ends here"
	var route := RouteStrip.new()
	route.custom_minimum_size = Vector2(590, 52)
	route.show_run(run)
	var words: Array[String] = []
	words.append("%s: all %d maps finished." % [run.chapter, run.maps.size()] if run.won else "%s: %d of %d maps finished." % [run.chapter, run.finished, run.maps.size()])
	words.append("%s brought home." % Words.count(got.cores, "core") if got.cores > 0 else "No cores this time. They come from finished maps.")
	if not got.weapons.is_empty():
		words.append("Unlocked, off the enemy's own arms: %s." % ", ".join(got.weapons))
	if not got.mods.is_empty():
		words.append("New to the mod rack: %s." % ", ".join(got.mods))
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
