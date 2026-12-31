class_name AskBox
extends CenterContainer
## A panel in the middle with a choice of buttons, and nothing behind it can be clicked.
##
##     AskBox.put(self, "Give up?", "The run ends here.", [["Give up", _give_up], ["Carry on", func() -> void: pass]])
##
## The first button has the focus. Escape picks the last. `extra` goes between the words and
## the buttons.

var _buttons: Array[Button] = []


static func put(over: Control, title: String, words: String, choices: Array, extra: Control = null) -> AskBox:
	var box := AskBox.new()
	box.set_anchors_preset(Control.PRESET_FULL_RECT)
	box.mouse_filter = Control.MOUSE_FILTER_STOP
	box.z_index = 50
	var panel := PanelContainer.new()
	panel.theme_type_variation = "HazardPanel"
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 16)
	var heading := Label.new()
	heading.theme_type_variation = "TitleLabel"
	heading.text = title
	var body := Label.new()
	body.text = words
	body.custom_minimum_size.x = 520
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var row := HBoxContainer.new()
	for choice: Array in choices:
		var button := Button.new()
		button.text = choice[0]
		button.theme_type_variation = "PrimaryButton" if box._buttons.is_empty() else "Button"
		button.pressed.connect(func() -> void:
			box.hide()
			box.queue_free()
			(choice[1] as Callable).call())
		box._buttons.append(button)
		row.add_child(button)
	for each: Control in [heading, body, extra, row]:
		if each != null:
			column.add_child(each)
	panel.add_child(column)
	box.add_child(panel)
	over.add_child(box)
	box._buttons[0].grab_focus()
	return box


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.03, 0.02, 0.55))


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and visible:
		get_viewport().set_input_as_handled()
		_buttons.back().pressed.emit()
