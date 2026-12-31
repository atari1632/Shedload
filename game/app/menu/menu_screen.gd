class_name MenuScreen
extends Screen
## The front door: carry on, pick a save, see to the sound, or go.

const NAME := "MECHGAME"
const LINE := "Some assembly required."
const BRIEFING := "The war ended forty years ago. Nobody told the machines, and at the far end of the country the Works is still making more of them.\n\nYou have a garage, a van and a yard full of scrap. Build something, drive out, and bring back whatever still works. Clear an area and the roads beyond it open. The last of them leads to the Works."

var _middle := Control.new()


func _ready() -> void:
	add_child(Backdrop.new("title"))
	var sign := Control.new()
	sign.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sign.draw.connect(func() -> void:
		Look.text_edged(sign, Vector2(64, 168), NAME, 104, Look.HAZARD, 0, Look.STENCIL, 8)
		Look.text_edged(sign, Vector2(70, 208), LINE, 20, Look.BONE, 0, Look.BLOCK, 7))
	add_child(sign)
	_middle.set_anchors_preset(Control.PRESET_FULL_RECT)
	_middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_middle)
	show_menu()


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and _middle.get_child_count() > 1:
		get_viewport().set_input_as_handled()
		show_menu()


func show_menu() -> void:
	TinkerBench.empty(_middle)
	var column := VBoxContainer.new()
	column.position = Vector2(66, 262)
	column.custom_minimum_size.x = 300
	_middle.add_child(column)
	var last := app.saves.last()
	var any := range(1, Saves.SLOTS + 1).any(func(i: int) -> bool: return not app.saves.about(game, i).is_empty())
	if last > 0:
		_button(column, "Carry on", app.play.bind(last), "PrimaryButton").tooltip_text = _where(app.saves.about(game, last))
	if any:
		_button(column, "Saves", show_saves)
	else:
		_button(column, "New game", begin.bind(1), "PrimaryButton")
	_button(column, "Sound", ask_sound)
	_button(column, "Quit", func() -> void: get_tree().quit(), "TagButton")
	(column.get_child(0) as Button).grab_focus()


func show_saves() -> void:
	TinkerBench.empty(_middle)
	var column := VBoxContainer.new()
	column.position = Vector2(66, 250)
	column.add_theme_constant_override("separation", 12)
	_middle.add_child(column)
	# So that Escape knows there's somewhere to go back to.
	_middle.add_child(Control.new())
	for i in range(1, Saves.SLOTS + 1):
		var about := app.saves.about(game, i)
		var row := HBoxContainer.new()
		var card := Card.make(Vector2(520, 112), _facts(i, about))
		card.pressed.connect(begin.bind(i) if about.is_empty() else app.play.bind(i))
		row.add_child(card)
		if not about.is_empty():
			var bin := _button(row, "Throw away", _ask_to_empty.bind(i), "TagButton")
			bin.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			bin.custom_minimum_size = Vector2.ZERO
		column.add_child(row)
	var back := _button(column, "Back", show_menu, "TagButton")
	back.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	(column.get_child(maxi(app.saves.last(), 1) - 1).get_child(0) as Button).grab_focus()


## A save that's just been started, with a word on what it's all about.
func begin(slot: int) -> void:
	app.play(slot)
	app.save()
	if app.screen is GarageScreen:
		AskBox.put(app.screen, "Somebody has to", BRIEFING, [["Open the garage", func() -> void: pass]])


func _ask_to_empty(slot: int) -> void:
	AskBox.put(self, "Throw away save %d?" % slot, "%s\n\nThe garage, the mech and everything in the bins go with it." % _where(app.saves.about(game, slot)), [
		["Keep it", func() -> void: pass],
		["Throw it away", func() -> void:
			if app.saves.throw_away(slot):
				SoundBox.cue("strip")
			show_saves()],
		["Not now", func() -> void: pass]])


func _facts(slot: int, about: Dictionary) -> Dictionary:
	if about.is_empty():
		return {"title": "Save %d" % slot, "words": "Empty. Start a new game here.", "foot": "New game", "foot_colour": Look.MEND}
	if about.bad:
		return {"title": "Save %d" % slot, "words": "This one can't be read. Open it and its files are set aside, and a new garage is started.", "foot": "Damaged", "foot_colour": Look.HARM}
	return {
		"title": "Save %d" % slot, "corner": _ago(about.age), "words": _where(about),
		"foot": "Out on a run in %s" % about.run if about.run != "" else "In the garage", "foot_colour": Look.LAMP if about.run != "" else Look.FAINT,
		"picture": Painted.portrait(Painted.frame("body", Kit.one(about.body).look), about.paint) if about.body != "" else null,
	}


## "The Long Dry. 3 of 10 areas cleared, 12 runs, 9 cores."
func _where(about: Dictionary) -> String:
	if about.is_empty() or about.bad:
		return ""
	return "%s. %d of %d areas cleared, %s, %s." % [about.here, about.cleared, game.catalogue().areas.size(), Words.count(about.runs, "run"), Words.count(about.cores, "core")]


static func _ago(seconds: int) -> String:
	if seconds < 90:
		return "Just now"
	for each: Array in [[86400, "day"], [3600, "hour"], [60, "minute"]]:
		if seconds >= each[0]:
			return "%s ago" % Words.count(seconds / int(each[0]), each[1])
	return ""


func _button(into: Control, words: String, pressed: Callable, kind := "Button") -> Button:
	var button := Button.new()
	button.text = words
	button.theme_type_variation = kind
	button.custom_minimum_size = Vector2(300, 52 if kind == "PrimaryButton" else 44)
	button.pressed.connect(pressed)
	into.add_child(button)
	return button
