class_name Drawing
extends Control
## One part of the mech pulled to pieces on the cutting mat, with a place for each
## component. Drop one anywhere on it, and it goes where it belongs.

signal looked(change: Dictionary)      ## {} once the pointer has gone.
signal placed(id: String)
signal taken(place: String)
signal place_picked(place: String)
signal named(words: String)
signal refused(words: String)

const MAT := Color("16302b")
const LINE := Color("7fa39a")
## Where the middle of each place goes. The part itself is underneath.
const SPOTS := {
	"mount": Vector2(72, 50), "load": Vector2(72, 169), "feed": Vector2(72, 288),
	"extra": Vector2(488, 50), "barrel": Vector2(488, 169), "lens": Vector2(488, 169), "nozzle": Vector2(488, 169), "head": Vector2(488, 169), "calibre": Vector2(488, 288),
	"type": Vector2(280, 288), "chassis": Vector2(280, 288), "body": Vector2(280, 288),
	"engine": Vector2(72, 50), "tread": Vector2(72, 169), "springs": Vector2(488, 50),
	"plating": Vector2(60, 50), "layer": Vector2(60, 169), "cooling": Vector2(500, 50), "power": Vector2(500, 169),
	"system": Vector2(60, 288), "nose": Vector2(500, 288), "back": Vector2(170, 288), "belly": Vector2(390, 288),
}
## How wide the places on a body are, because there are so many.
const NARROW := 108.0
## Where a chassis's and a body's own places are on their pictures, from 0 to 1 each way.
const LEADS := {
	"engine": Vector2(0.4, 0.3), "tread": Vector2(0.3, 0.9), "springs": Vector2(0.65, 0.5),
	"plating": Vector2(0.3, 0.4), "layer": Vector2(0.28, 0.65), "cooling": Vector2(0.6, 0.2), "power": Vector2(0.75, 0.5),
	"system": Vector2(0.45, 0.72), "nose": Vector2(0.8, 0.78), "back": Vector2(0.2, 0.3), "belly": Vector2(0.55, 0.92),
}
const VIEW := Rect2(142, 52, 276, 236)

var part := "left"
var item := {}
## Component to why it won't fit, or "".
var fits := {}
var sockets := {}
var jobs := HBoxContainer.new()
var name_box := LineEdit.new()

var _title := Button.new()
var _art := Node2D.new()
var _pieces: Array[Painted.Piece] = []
var _whole: Texture2D
## 1 pulled apart, and 0 joined up.
var _apart := 1.0:
	set(value):
		_apart = value
		_arrange()
var _knocking: Tween
var _dragging := false


func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	clip_contents = true


func _ready() -> void:
	_art.draw.connect(_draw_art)
	add_child(_art)
	_title.theme_type_variation = "QuietButton"
	_title.flat = true
	_title.icon = Thumb.icon("ui_tag")
	_title.tooltip_text = "Click to paint a name of your own on it."
	_title.position = Vector2(6, 4)
	_title.add_theme_font_override("font", Look.STENCIL)
	_title.add_theme_color_override("font_color", Look.BONE)
	_title.pressed.connect(_rename)
	add_child(_title)
	name_box.position = Vector2(10, 6)
	name_box.size = Vector2(330, 34)
	name_box.max_length = 24
	name_box.placeholder_text = "Its own name"
	name_box.hide()
	name_box.text_submitted.connect(func(_words: String) -> void: _named())
	name_box.focus_exited.connect(func() -> void: if name_box.visible: _named())
	add_child(name_box)
	jobs.alignment = BoxContainer.ALIGNMENT_END
	jobs.add_theme_constant_override("separation", 6)
	add_child(jobs)
	resized.connect(_place)
	_place()


func _place() -> void:
	jobs.position = Vector2(size.x - 210, 8)
	jobs.size = Vector2(200, 30)


## `weapon` is how the rules see it once it's put together. Empty for a frame.
func show_item(which: String, new: Dictionary, weapon: Dictionary, new_fits: Dictionary) -> void:
	var before := {}
	if which == part:
		for place: Dictionary in item.get("places", []):
			before[place.place] = place.piece
	var same: bool = which == part and item.get("id", "") == new.get("id", "") and not item.is_empty()
	part = which
	item = new
	fits = new_fits
	var name: String = item.get("name", "Nothing fitted")
	_title.text = name.to_upper()
	_title.disabled = item.is_empty()
	_title.reset_size()
	_title.add_theme_font_size_override("font_size", Look.fit(_title.text, size.x - 270, 24, 13, Look.STENCIL))
	_title.reset_size()
	name_box.hide()
	_title.show()
	var places: Array = item.get("places", [{"place": "type", "name": "Type", "piece": "", "adapted": false, "drops": false}])
	for id: String in sockets.keys():
		if not places.any(func(p: Dictionary) -> bool: return p.place == id):
			sockets[id].queue_free()
			sockets.erase(id)
	var fresh := false
	for place: Dictionary in places:
		if not sockets.has(place.place):
			_add_socket(place.place)
		var socket: Socket = sockets[place.place]
		socket.show_place(place)
		if same and before.get(place.place, "") != place.piece:
			socket.knock()
			fresh = true
	_pieces.assign(Painted.gun(weapon) if not weapon.is_empty() else [])
	_whole = null
	if item.get("kind", "") in ["body", "chassis"]:
		_whole = Painted.portrait(Painted.frame(item.kind, Kit.one(item.id).look))
	if fresh:
		clunk()
	else:
		_arrange()
	queue_redraw()


func _add_socket(place: String) -> void:
	var socket := Socket.new()
	if part == "body":
		socket.size.x = NARROW
	socket.position = SPOTS[place] - Vector2(socket.size.x / 2, 0)
	socket.placed.connect(_drop)
	socket.taken.connect(taken.emit)
	socket.picked.connect(place_picked.emit)
	socket.looked.connect(func(id: String) -> void: looked.emit({"about": id} if id != "" else {}))
	sockets[place] = socket
	add_child(socket)


## Everything snaps together, and drifts apart again.
func clunk() -> void:
	if _knocking != null:
		_knocking.kill()
	if Motion.off() or Motion.reduced:
		_apart = 1.0
		return
	_knocking = create_tween()
	_knocking.tween_property(self, "_apart", 0.0, Motion.time(0.12)).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_BACK)
	_knocking.tween_interval(Motion.time(0.4))
	_knocking.tween_property(self, "_apart", 1.0, Motion.time(0.5)).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)


func _arrange() -> void:
	if not _pieces.is_empty():
		var all := Rect2()
		for piece in _pieces:
			piece.nudge = Vector2.ZERO
			if piece.extra == "barrel":
				piece.nudge = Vector2(10, 5) * _apart
			elif piece.extra == "feed":
				piece.nudge = Vector2(-3, 11) * _apart
			var shown := piece.shown()
			# Measured apart, so that nothing else moves while they join.
			shown.position += Vector2(10, 5) if piece.extra == "barrel" else (Vector2(-3, 11) if piece.extra == "feed" else Vector2.ZERO)
			all = shown if all.size == Vector2.ZERO else all.merge(shown)
		var times := clampf(floorf(minf(VIEW.size.x / all.size.x, VIEW.size.y / all.size.y)), 2, 5)
		_art.scale = Vector2(times, times)
		_art.position = (VIEW.get_center() - all.get_center() * times).round()
	elif _whole != null:
		var times := clampf(floorf(minf(VIEW.size.x / _whole.get_width(), VIEW.size.y / _whole.get_height())), 2, 5)
		_art.scale = Vector2(times, times)
		_art.position = (VIEW.get_center() - _whole.get_size() * times / 2).round()
	_art.queue_redraw()
	queue_redraw()


func _draw_art() -> void:
	if not _pieces.is_empty():
		Painted.draw(_art, _pieces, {_pieces[0].slot: UnitView.WRECKED} if item.get("wrecked", false) else {})
	elif _whole != null:
		_art.draw_texture(_whole, Vector2.ZERO, UnitView.WRECKED if item.get("wrecked", false) else Color.WHITE)


## Where a place's line leads: the piece it's for.
func _end_of(place: String) -> Vector2:
	if _pieces.is_empty():
		return _art.position + _whole.get_size() * _art.scale * LEADS[place] if _whole != null and LEADS.has(place) else VIEW.get_center()
	var gun: Painted.Piece
	var found := {}
	for piece in _pieces:
		found[piece.extra] = piece
		if piece.extra == "":
			gun = piece
	var area := gun.shown()
	var at := area.get_center()
	match place:
		"mount": at = area.position + area.size * Vector2(0.3, 0.12)
		"extra": at = area.position + area.size * Vector2(0.62, 0.3)
		"load": at = area.position + area.size * Vector2(0.3, 0.62)
		"calibre": at = gun.joint("muzzle") if gun.joints.has("muzzle") else at
		"feed": at = found.feed.shown().get_center() + found.feed.nudge if found.has("feed") else area.position + area.size * Vector2(0.4, 0.85)
		"barrel", "lens", "nozzle", "head": at = found.barrel.shown().get_center() + found.barrel.nudge if found.has("barrel") else area.position + area.size * Vector2(0.85, 0.75)
	return _art.position + at * _art.scale


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), MAT)
	for x in range(0, int(size.x), 20):
		draw_line(Vector2(x, 0), Vector2(x, size.y), Color(LINE, 0.16 if x % 100 == 0 else 0.06), 1)
	for y in range(0, int(size.y), 20):
		draw_line(Vector2(0, y), Vector2(size.x, y), Color(LINE, 0.16 if y % 100 == 0 else 0.06), 1)
	draw_rect(Rect2(Vector2.ZERO, size), Look.STEEL, false, 3)
	draw_rect(Rect2(0, 0, size.x, 44), Color(0, 0, 0, 0.3))
	if item.is_empty():
		Look.text(self, VIEW.get_center(), "Nothing on the roof. A light weapon goes here." if part == "roof" else "Nothing on this side. Drop a weapon here to start one.", 15, LINE, 1)
		return
	for place: String in sockets:
		if place in ["type", "chassis", "body"]:
			continue
		var box: Rect2 = sockets[place].frame()
		var from: Vector2 = sockets[place].position + box.get_center()
		var to := _end_of(place)
		var knee: Vector2
		if from.x > VIEW.position.x and from.x < VIEW.end.x:
			# From underneath, straight up.
			from.y -= box.size.y / 2 + 18
			knee = Vector2(from.x, from.y - 12)
		else:
			from.x += (box.size.x / 2) * (1 if from.x < to.x else -1)
			knee = Vector2(from.x + 22 * signf(to.x - from.x), from.y)
		var colour := Look.HAZARD if sockets[place].wanted or sockets[place].open else Color(LINE, 0.75)
		draw_polyline(PackedVector2Array([from, knee, to]), colour, 1.5, true)
		draw_circle(to, 3.5, colour)
	if not _pieces.is_empty() and _apart > 0.1:
		var gun: Painted.Piece = _pieces.filter(func(p: Painted.Piece) -> bool: return p.extra == "")[0]
		for piece in _pieces:
			if piece.extra != "":
				draw_dashed_line(_art.position + piece.at * _art.scale, _art.position + (piece.at + piece.nudge) * _art.scale, Color(Look.BONE, 0.7), 2, 5)
	var size_words: String = Kit.SIZES.get(item.size, "") if item.kind == "weapon" else ""
	if size_words != "":
		Look.stencil(self, Vector2(VIEW.position.x + 6, VIEW.position.y + 14), size_words.to_upper(), 14, Look.HAZARD)
	if item.plain_name != item.name:
		Look.text(self, Vector2(VIEW.get_center().x, VIEW.end.y + 2), item.plain_name, Look.fit(item.plain_name, VIEW.size.x, 13, 10), LINE, 1)


# ---- Dropping ----

func _notification(what: int) -> void:
	if what == NOTIFICATION_DRAG_BEGIN:
		var data: Variant = get_viewport().gui_get_drag_data()
		if data is Dictionary and data.has("piece"):
			_dragging = true
			var place: String = Kit.one(data.piece).place
			if sockets.has(place) and data.from == "":
				sockets[place].wanted = fits.get(data.piece, "no") == ""
			looked.emit({"piece": data.piece} if data.from == "" else {})
			queue_redraw()
	elif what == NOTIFICATION_DRAG_END and _dragging:
		_dragging = false
		for place: String in sockets:
			sockets[place].wanted = false
		looked.emit({})
		queue_redraw()


func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	return data is Dictionary and data.has("piece") and data.from == ""


func _drop_data(_at: Vector2, data: Variant) -> void:
	_drop(data.piece)


func _drop(id: String) -> void:
	var why: String = fits.get(id, "That goes on another part.")
	if why == "":
		placed.emit(id)
	else:
		refused.emit(why)


# ---- Its name ----

func _rename() -> void:
	name_box.text = item.painted
	name_box.placeholder_text = item.plain_name
	_title.hide()
	name_box.show()
	name_box.grab_focus()
	name_box.select_all()


func _named() -> void:
	name_box.hide()
	_title.show()
	if name_box.text.strip_edges() != item.painted:
		named.emit(name_box.text.strip_edges())
