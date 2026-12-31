class_name PieceCell
extends Control
## One component in the bins: its icon and how many there are. Drag it to the drawing, or
## click it, to fit it.

signal looked(id: String)      ## "" once the pointer has gone.
signal chosen(id: String)
signal second(id: String)      ## Clicked with the right button.

var id := ""
var count := 0      ## Below 0 for one that never runs out.
var why := ""       ## Why it won't fit, or "".
## The part of the mech it's for, if that isn't the one that's picked.
var elsewhere := ""
var fresh := false  ## Whether it was found on this run, or came home from the last one.

var _hovered := false


static func make(what: String, how_many: int, reason: String, is_fresh := false) -> PieceCell:
	var cell := PieceCell.new()
	cell.id = what
	cell.count = how_many
	cell.why = reason
	cell.fresh = is_fresh
	cell.focus_mode = Control.FOCUS_ALL
	cell.mouse_filter = Control.MOUSE_FILTER_PASS      # So that the bins scroll, and take what's dropped.
	return cell


func _ready() -> void:
	for enter: Signal in [mouse_entered, focus_entered]:
		enter.connect(_look.bind(true))
	for leave: Signal in [mouse_exited, focus_exited]:
		leave.connect(_look.bind(false))


func _look(on: bool) -> void:
	_hovered = on
	looked.emit(id if on else "")
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and not event.pressed and Rect2(Vector2.ZERO, size).has_point(event.position):
		if event.button_index == MOUSE_BUTTON_LEFT:
			chosen.emit(id)
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			second.emit(id)
	elif event.is_action_pressed("ui_accept"):
		chosen.emit(id)


func _get_drag_data(_at: Vector2) -> Variant:
	if count == 0:
		return null
	set_drag_preview(preview(id))
	return {"piece": id, "from": ""}


## What hangs from the pointer while a component is dragged.
static func preview(what: String) -> Control:
	var holder := Control.new()
	var icon := Thumb.new(Kit.icon(what), 3)
	icon.position = -icon.size / 2
	holder.add_child(icon)
	return holder


func _draw() -> void:
	var fits := why == "" or elsewhere != ""
	var big := size.x >= 54
	var area := Rect2(Vector2.ONE, size - Vector2(2, 2))
	draw_rect(area, (Color("3a3318") if fresh else Color("20261b")) if fits else Color("15180f"))
	draw_rect(area, Look.HAZARD if _hovered or fresh and fits else (Color("5a6349") if fits else Color("2c3124")), false, 2.0 if _hovered else 1.0)
	var icon := Kit.icon(id)
	var side := size.x - 6
	if icon != null:
		draw_texture_rect(icon, Rect2((size - Vector2(side, side)) / 2, Vector2(side, side)), false, Color.WHITE if fits else Color(0.6, 0.62, 0.57, 0.45))
	if count > 1:
		Look.text_edged(self, Vector2(size.x - 5, size.y - 5), "x%d" % count, 14 if big else 12, Look.BONE if fits else Look.FAINT, 2, Look.BOLD)
	var part := Kit.one(id)
	if part.rare:
		Kit.star(self, Vector2(size.x - 11, 12), 8 if big else 6)
	if elsewhere != "" and count < 2:
		Look.text_edged(self, Vector2(size.x / 2 - 1, size.y - 5), elsewhere, 12 if big else 10, Look.LAMP, 1, Look.PLAIN, 4)
	if big and elsewhere == "" and part.sizes.size() < Kit.SIZES.size() and part.kind == "weapon":
		var letters := "".join(part.sizes.map(func(s: String) -> String: return s[0].to_upper()))
		Look.text_edged(self, Vector2(6, 16), letters, 12, Look.HAZARD if fits else Look.FAINT, 0, Look.BOLD)
