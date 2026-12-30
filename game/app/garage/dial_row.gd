class_name DialRow
extends Control
## One dial: a step down, how far it's turned, a step up, and what it comes to.

signal turned(dial: String, by: int)
## The pointer or the focus came to a button, or left it (`by` is 0).
signal looked(dial: String, by: int)

var dial := {}
var less := Button.new()
var more := Button.new()


func _init() -> void:
	custom_minimum_size = Vector2(484, 34)
	for each: Array in [[less, "-", 124.0, -1], [more, "+", 288.0, 1]]:
		var button: Button = each[0]
		var by: int = each[3]
		button.text = each[1]
		button.position = Vector2(each[2], 1)
		button.size = Vector2(40, 32)
		button.theme_type_variation = "TagButton"
		button.add_theme_font_size_override("font_size", 13)
		button.pressed.connect(func() -> void: turned.emit(dial.id, by))
		for enter: Signal in [button.mouse_entered, button.focus_entered]:
			enter.connect(func() -> void: looked.emit(dial.id, by))
		for leave: Signal in [button.mouse_exited, button.focus_exited]:
			leave.connect(func() -> void: looked.emit(dial.id, 0))
		add_child(button)


func show_dial(new_dial: Dictionary) -> void:
	dial = new_dial
	less.disabled = dial.why_not_down != ""
	more.disabled = dial.why_not_up != ""
	var points := Words.count(dial.price, "point")
	less.tooltip_text = dial.why_not_down if less.disabled else "Gives %s to spend." % points
	more.tooltip_text = dial.why_not_up if more.disabled else "Costs %s." % points
	queue_redraw()


func _draw() -> void:
	if dial.is_empty():
		return
	Look.text(self, Vector2(0, 22), Words.DIALS[dial.id], 16, Look.BONE)
	for step in range(-3, 4):
		var box := Rect2(226 + step * 16 - 6, 9 if step != 0 else 6, 12, 16 if step != 0 else 22)
		var allowed: bool = step >= -dial.down and step <= dial.up
		var lit: bool = step != 0 and (step > 0 and step <= dial.at or step < 0 and step >= dial.at)
		draw_rect(box, (Look.MEND if step > 0 else Look.HEAT) if lit else (Look.STEEL if step == 0 else Color("12150e")))
		draw_rect(box, Color(Look.STEEL, 1.0 if allowed else 0.25), false, 1)
	Look.text(self, Vector2(340, 22), Words.dial(dial), 15, Look.BONE, 0, Look.BOLD)
	Look.text(self, Vector2(size.x, 22), "%d a step" % dial.price, 13, Look.FAINT, 2)
