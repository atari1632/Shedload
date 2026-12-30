class_name Socket
extends Control
## One place on the drawing, and the component that's in it.

signal looked(id: String)
signal picked(place: String)
signal taken(place: String)
signal placed(id: String)

const HIGH := 112.0

var place := {}
## A component is being dragged that would go here.
var wanted := false:
	set(value):
		wanted = value
		queue_redraw()
## The bins are showing what goes here.
var open := false:
	set(value):
		open = value
		queue_redraw()

var _hovered := false
var _knock := 0.0


func _init() -> void:
	size = Vector2(128, HIGH)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	focus_mode = Control.FOCUS_ALL


## Where the component is shown, in the middle of its area.
func frame() -> Rect2:
	return Rect2(size.x / 2 - 36, 18, 72, 72)


func _ready() -> void:
	for enter: Signal in [mouse_entered, focus_entered]:
		enter.connect(_look.bind(true))
	for leave: Signal in [mouse_exited, focus_exited]:
		leave.connect(_look.bind(false))


func show_place(new: Dictionary) -> void:
	place = new
	tooltip_text = "" if not place.drops else "Right-click, or drag it back to the bins, to take it off."
	queue_redraw()


## A component has just gone in: it lands large and settles.
func knock() -> void:
	if Motion.off():
		return
	_knock = 1.0
	create_tween().set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BOUNCE).tween_method(func(t: float) -> void:
		_knock = t
		queue_redraw(), 1.0, 0.0, Motion.time(0.35))


func _look(on: bool) -> void:
	_hovered = on
	looked.emit(place.piece if on else "")
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and not event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT:
			picked.emit(place.place)
		elif event.button_index == MOUSE_BUTTON_RIGHT and place.drops:
			taken.emit(place.place)
	elif event.is_action_pressed("ui_accept"):
		picked.emit(place.place)


func _get_drag_data(_at: Vector2) -> Variant:
	if not place.drops:
		return null
	set_drag_preview(PieceCell.preview(place.piece))
	return {"piece": place.piece, "from": place.place}


func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	return data is Dictionary and data.has("piece") and data.from == ""


func _drop_data(_at: Vector2, data: Variant) -> void:
	placed.emit(data.piece)


func _draw() -> void:
	if place.is_empty():
		return
	var box := frame()
	var lit := Look.HAZARD if wanted or _hovered or open else Color("7fa39a")
	Look.text(self, Vector2(box.get_center().x, 13), place.name.to_upper(), 12, lit, 1, Look.BLOCK)
	draw_rect(box, Color("0d1613", 0.86))
	if wanted:
		draw_rect(box, Color(Look.HAZARD, 0.22))
	var empty: bool = place.piece == ""
	if empty:
		for i in 6:
			draw_dashed_line(box.position, Vector2(box.end.x, box.position.y), lit, 1.5, 6)
		draw_dashed_line(box.position, Vector2(box.position.x, box.end.y), lit, 1.5, 6)
		draw_dashed_line(box.end, Vector2(box.end.x, box.position.y), lit, 1.5, 6)
		draw_dashed_line(box.end, Vector2(box.position.x, box.end.y), lit, 1.5, 6)
		Look.text(self, box.get_center() + Vector2(0, 5), "Empty", 13, Color("7fa39a"), 1)
		return
	draw_rect(box, lit, false, 3.0 if wanted or open else 1.5)
	var icon := Kit.icon(place.piece)
	if icon != null:
		var side := 64.0 * (1.0 + _knock * 0.7)
		draw_texture_rect(icon, Rect2(box.get_center() - Vector2(side, side) / 2, Vector2(side, side)), false)
	var name := Kit.title(place.piece)
	Look.text(self, Vector2(box.get_center().x, box.end.y + 16), name, Look.fit(name, size.x, 14, 11), Look.FAINT if Kit.one(place.piece).plain else Look.BONE, 1, Look.PLAIN if Kit.one(place.piece).plain else Look.BOLD)
	if place.adapted:
		Look.text_edged(self, box.end - Vector2(4, 5), "adapted", 12, Look.HAZARD, 2, Look.BOLD)
