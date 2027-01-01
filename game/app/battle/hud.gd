class_name Hud
extends Control
## The panels around the battle.

## 0 to 2 are the weapons, and 3 to 5 the gadgets.
signal weapon_picked(side: int)
signal end_turn_pressed
signal undo_pressed
signal flip_pressed
signal help_pressed
signal settings_pressed
signal leave_pressed

var mech := MechPanel.new()
var weapons: Array[WeaponButton] = [WeaponButton.new(0), WeaponButton.new(1), WeaponButton.new(2)]
var gadgets: Array[GadgetButton] = [GadgetButton.new(0), GadgetButton.new(1), GadgetButton.new(2)]
var end_turn := Button.new()
var undo := Button.new()
var pips := ActionPips.new()

## Where in the run this is.
var place := ""
## What's unusual about the area, if anything is.
var weather := ""
var weather_colour := Look.GUARD
## What the area does next: see `Biome.next`.
var _coming := Label.new()
## Which biome it is, for what the storm behind is called, and what it's doing: see `Biome.brewing`.
var biome := Biome.PLAIN
var _storm := Label.new()

const EDGE := 16.0
## The room under the weapons for the action pips.
const UNDER := 32.0

var _place := PanelContainer.new()
var _buttons := HBoxContainer.new()
var _title := Label.new()
var _goal := Label.new()
var _turn := Label.new()
var _weather := Label.new()
var _forecast := Label.new()
var _about := PanelContainer.new()
var _about_title := Label.new()
var _about_words := Label.new()
var _note := Label.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for button in weapons:
		button.pressed.connect(func() -> void: weapon_picked.emit(button.side))
	for button in gadgets:
		button.pressed.connect(func() -> void: weapon_picked.emit(button.which))
		button.hide()

	end_turn.text = "End turn"
	end_turn.theme_type_variation = "PrimaryButton"
	end_turn.focus_mode = Control.FOCUS_NONE
	end_turn.tooltip_text = "Space"
	end_turn.pressed.connect(end_turn_pressed.emit)
	undo.text = "Undo"
	undo.focus_mode = Control.FOCUS_NONE
	undo.tooltip_text = "Z. Takes back a move, if nothing has been fired since."
	undo.pressed.connect(undo_pressed.emit)
	_forecast.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_forecast.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_forecast.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_shadowed(_forecast, 17)

	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 2)
	_title.theme_type_variation = "HeadingLabel"
	_turn.theme_type_variation = "FaintLabel"
	_coming.add_theme_font_override("font", Look.BOLD)
	_storm.add_theme_font_override("font", Look.BOLD)
	for label: Label in [_title, _goal, _turn, _storm, _coming, _weather]:
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		label.custom_minimum_size.x = 268
		column.add_child(label)
	_place.add_child(column)

	for each: Array in [["Turn view", "V. A quarter of the way round. Drag with the middle button to go as far as you like.", flip_pressed], ["Controls", "H", help_pressed], ["Settings", "The sound and the picture.", settings_pressed], ["Leave", "Back to the garage. A run waits where you left it.", leave_pressed]]:
		var button := Button.new()
		button.text = each[0]
		button.tooltip_text = each[1]
		button.theme_type_variation = "TagButton"
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect((each[2] as Signal).emit)
		_buttons.add_child(button)
	_buttons.alignment = BoxContainer.ALIGNMENT_END

	var words := VBoxContainer.new()
	words.add_theme_constant_override("separation", 4)
	_about_title.theme_type_variation = "StencilLabel"
	_about_words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_about_words.custom_minimum_size.x = 264
	words.add_child(_about_title)
	words.add_child(_about_words)
	_about.add_child(words)
	_about.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_about.hide()

	_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_shadowed(_note, 19)
	for each: Control in [mech, _forecast, end_turn, undo, pips, _place, _buttons, _about, _note] + weapons + gadgets:
		add_child(each)
	resized.connect(_arrange)
	_arrange()


## Everything keeps to its own corner of the window. The weapons are in the middle.
func _arrange() -> void:
	var right := size.x - EDGE
	var low := size.y - EDGE
	_put(mech, Vector2(EDGE, low - 172), Vector2(376, 172))
	_put(end_turn, Vector2(right - 200, low - 62), Vector2(200, 62))
	_put(undo, Vector2(right - 308, low - 62), Vector2(98, 62))
	_put(_forecast, Vector2(right - 340, low - 118), Vector2(340, 50))
	_put(_place, Vector2(EDGE, EDGE), Vector2(300, 0))
	_put(_buttons, Vector2(right - 400, EDGE), Vector2(400, 0))
	_put(pips, Vector2(size.x / 2 - 60, low - 28), Vector2(120, 34))
	_put(_about, Vector2(right - 300, 68), Vector2(300, 0))
	_put_weapons()


## A gun on the roof makes room for itself between the other two.
func _put_weapons() -> void:
	var from := 408.0
	var room := size.x - EDGE - 308 - 10 - from
	var shown := weapons.filter(func(b: WeaponButton) -> bool: return b.visible)
	var wide := minf((room - 10 * (shown.size() - 1)) / maxf(shown.size(), 1), 330.0)
	for i in shown.size():
		_put(shown[i], Vector2(from + i * (wide + 10), size.y - EDGE - UNDER - 114), Vector2(wide, 114))
	var fitted := 0
	for button in gadgets:
		if button.visible:
			_put(button, Vector2(from + fitted * 181, size.y - EDGE - UNDER - 164), Vector2(172, 42))
			fitted += 1
	_put(_note, Vector2(from, size.y - EDGE - UNDER - 114 - (84 if fitted > 0 else 34)), Vector2(shown.size() * (wide + 10) - 10, 28))


static func _put(what: Control, at: Vector2, area: Vector2) -> void:
	what.position = at
	what.size = area


static func _shadowed(label: Label, letters: int) -> void:
	label.add_theme_font_size_override("font_size", letters)
	label.add_theme_font_override("font", Look.BOLD)
	label.add_theme_color_override("font_outline_color", Look.OUTLINE)
	label.add_theme_constant_override("outline_size", 7)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE


func show_view(view: Dictionary, losses: Dictionary) -> void:
	_title.text = view.mission
	_weather.text = weather
	_weather.add_theme_color_override("font_color", weather_colour)
	_weather.visible = weather != ""
	_coming.text = Biome.next(view.twist) if view.ended == "" else ""
	_coming.visible = _coming.text != ""
	_coming.add_theme_color_override("font_color", Look.HARM if view.twist.in == 0 else Look.HAZARD)
	var storm: Array = Biome.brewing(biome, view.cloud, view.units[0].cell.x) if view.ended == "" else ["", false]
	_storm.text = storm[0]
	_storm.visible = _storm.text != ""
	_storm.add_theme_color_override("font_color", Look.HARM if storm[1] else Look.HAZARD)
	_goal.text = view.goal_text
	var turns: int = view.alarm - view.turn
	var quiet: bool = view.alarm > 9999
	var alarm := "more are coming" if turns <= 0 else "more come in %s" % Words.count(turns, "turn")
	_turn.text = "%s. Turn %d, %s" % [place, view.turn, alarm] if not quiet else "Turn %d" % view.turn
	if quiet:
		pass
	elif view.goal == "clear":
		_goal.text += " %d left." % view.enemies
	elif view.goal == "find":
		_goal.text = "Open every cache, %d left, then reach the far edge." % view.caches.size() if not view.caches.is_empty() else "All open. Reach the far edge."
	var roof: bool = not view.arms[2].is_empty() and view.arms[2].fitted != ""
	for button in weapons:
		button.visible = button.side < 2 or roof
		if not view.arms[button.side].is_empty():
			button.show_arm(view.arms[button.side])
	for i in gadgets.size():
		gadgets[i].spent = view.actions == 0
		gadgets[i].show_gadget(view.gadgets[i])
	pips.show_actions(view.actions, view.full_actions)
	_put_weapons()
	undo.disabled = not view.can_undo
	show_losses(view, losses)


## What ending the turn would cost, here or on the tile being looked at.
## `slides` is whether these are only the worst of several ways it could go.
func show_losses(view: Dictionary, losses: Dictionary, there := false, slides := false) -> void:
	mech.show_view(view, losses)
	var words := Words.losses(losses)
	var where := "there" if there else "here"
	if view.ended != "":
		_forecast.text = ""
	elif losses.get("dies", false):
		_forecast.text = "Ending %s %s finish you" % [where, "could" if slides else "would"]
	elif words != "":
		_forecast.text = "Ending %s %s %s" % [where, "could cost" if slides else "costs", words]
	else:
		_forecast.text = "Nothing will hit you %s" % where
	_forecast.add_theme_color_override("font_color", Look.MEND if words == "" else Look.HARM)


func show_arm(side: int) -> void:
	for button in weapons:
		button.set_pressed_no_signal(button.side == side)
	for button in gadgets:
		button.set_pressed_no_signal(button.which == side)


## A line above the weapons, for what to do or what went wrong.
func note(words: String, colour := Look.BONE) -> void:
	_note.text = words
	_note.add_theme_color_override("font_color", colour)


func about(title: String, words: String) -> void:
	_about.visible = title != ""
	_about_title.text = title.to_upper()
	_about_words.text = words
	_about.reset_size()
	_about.size.x = 300


func lock(on: bool) -> void:
	end_turn.disabled = on
	if on:
		_forecast.text = ""
		undo.disabled = true
		for button: Button in weapons + gadgets:
			button.disabled = true
