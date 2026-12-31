class_name Till
extends Control
## Where things are sold in a workshop: drop something from the bins on it.

signal sold(id: String)

const WIDE := 118.0

var _held := ""


func _init() -> void:
	tooltip_text = "Drag something here to sell it, or right-click it in your bins."


func _draw() -> void:
	draw_style_box(get_theme_stylebox("panel", "InsetPanel"), Rect2(Vector2.ZERO, size))
	var lit := _held != ""
	draw_rect(Rect2(Vector2(5, 5), size - Vector2(10, 10)), Look.HAZARD if lit else Look.STEEL, false, 2.0 if lit else 1.0)
	var icon := Thumb.icon("scrap")
	if icon != null:
		draw_texture_rect(icon, Rect2(size.x / 2 - 24, 14, 48, 48), false)
	var middle := size.x / 2
	Look.text(self, Vector2(middle, 82), "SELL", 17, Look.HAZARD, 1, Look.BLOCK)
	if lit:
		var worth := "for %d scrap" % Kit.one(_held).worth if not Kit.one(_held).plain else "worth nothing"
		Look.text(self, Vector2(middle, 102), worth, 14, Look.MEND if not Kit.one(_held).plain else Look.HARM, 1, Look.BOLD)
	else:
		Look.text(self, Vector2(middle, 100), "Drop it here", 13, Look.FAINT, 1)
		Look.text(self, Vector2(middle, 116), "or right-click it", 13, Look.FAINT, 1)


func _notification(what: int) -> void:
	if what == NOTIFICATION_DRAG_BEGIN:
		var data: Variant = get_viewport().gui_get_drag_data()
		if data is Dictionary and data.get("from", "-") == "":
			_held = data.piece
			queue_redraw()
	elif what == NOTIFICATION_DRAG_END and _held != "":
		_held = ""
		queue_redraw()


func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	return data is Dictionary and data.get("from", "-") == ""


func _drop_data(_at: Vector2, data: Variant) -> void:
	sold.emit(data.piece)
