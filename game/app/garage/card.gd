class_name Card
extends Button
## A button with a picture, a title, a few words, and a line at the bottom. For salvage,
## things for sale, and parts on the shelf.

## The picture goes in the middle of a space this wide, beside the words. On a tall card
## it goes between the title and the words, in a space this high.
const BESIDE := 66.0
const BETWEEN := 96.0

var title := ""
var corner := ""
var words := ""
var foot := ""
var foot_colour := Look.FAINT
## What it looks like, or null. `times` is how big it's shown, in lots of 32 pixels.
var picture: Texture2D
var times := 1
var tint := Color.WHITE
var tall := false
## Small pictures along the foot, by component. "" is an empty place.
var minis: Array = []
## A model to show there instead of a picture, and the coat of paint it's in.
var model := ""
var coat := ""
## Or a whole mech, as the rules give its `rig`.
var rig := {}

var _thumb := Thumb.new()
var _stand: Stand


static func make(area: Vector2, facts: Dictionary) -> Card:
	var card := Card.new()
	card.custom_minimum_size = area
	card.theme_type_variation = "PlateButton"
	card.clip_contents = true
	for name: String in facts:
		card.set(name, facts[name])
	return card


func _ready() -> void:
	add_child(_thumb)
	if model != "" or not rig.is_empty():
		_stand = Stand.new()
		_stand.still = true
		add_child(_stand)
		var made: Node3D = Model.make(model, coat) if model != "" else Machine.new()
		if made is Machine:
			made.build({"kind": "mech", "rig": rig}, coat)
		if made != null:
			_stand.put(made)
			_stand.frame(made.box, 1.0)
	_show_picture()
	resized.connect(_show_picture)


## Call this after changing any of it.
func refresh() -> void:
	_show_picture()
	queue_redraw()


func _show_picture() -> void:
	_thumb.show_picture(picture, times)
	if not minis.is_empty() and picture != null:
		_thumb.size = Vector2(52, 52)
	_thumb.modulate = tint
	_thumb.position = (_frame().get_center() - _thumb.size / 2).round()
	if _stand != null:
		_stand.position = _frame().position
		_stand.size = _frame().size


func _frame() -> Rect2:
	return Rect2(10, 36, size.x - 20, BETWEEN) if tall else Rect2(8, 8, BESIDE, size.y - 16)


func _draw() -> void:
	var ink := Look.FAINT if disabled else Look.BONE
	var left := 14.0
	var top := 32.0
	if picture != null or _stand != null:
		draw_rect(_frame(), Color(0, 0, 0, 0.24))
		if tall:
			top = _frame().end.y + 4
		else:
			left += BESIDE
	var wide := size.x - left - 14
	var room := wide - Look.width(corner, 13) - 8
	if not minis.is_empty() or size.y < 66 and not tall and words == "" and corner == "":
		_draw_minis(left, wide)
		return
	if size.y < 44:
		# A line each, and nothing else.
		Look.stencil(self, Vector2(left, 17), title.to_upper(), Look.fit(title.to_upper(), wide, 14, 9, Look.BLOCK), Look.HAZARD)
		Look.text(self, Vector2(left, 32), foot, Look.fit(foot, wide, 12, 10), foot_colour)
		return
	# There's only just room for two lines of title and a foot on a low one.
	var low := size.y < 60 and Look.fit(title.to_upper(), room, 17, 9, Look.BLOCK) < 14
	top += Look.title(self, Vector2(left, 17 if low else 25), title.to_upper(), room, 17, Look.FAINT if disabled else Look.HAZARD)
	Look.text(self, Vector2(size.x - 14, 24), corner, 13, Look.FAINT, 2)
	if words != "":
		Look.draw_flow(self, Vector2(left, top), Look.flow_in(words, Vector2(wide, size.y - top - (8.0 if foot == "" else 26.0)), 14), ink)
	if foot != "":
		Look.text(self, Vector2(left, size.y - (5 if low else 11)), foot, Look.fit(foot, wide, 14, 11), foot_colour)


## A part of the mech: its name, how it's doing, and everything that's on it.
func _draw_minis(left: float, wide: float) -> void:
	Look.stencil(self, Vector2(left, 18), title.to_upper(), Look.fit(title.to_upper(), wide, 16, 9, Look.BLOCK), Look.HAZARD)
	Look.text(self, Vector2(left, 34), foot, Look.fit(foot, wide, 13, 10), foot_colour)
	var step := minf(21.0, wide / maxf(minis.size(), 1))
	for i in minis.size():
		var area := Rect2(left + i * step, 38, step - 1, step - 1)
		draw_rect(area, Color(0, 0, 0, 0.3))
		var icon := Kit.icon(minis[i]) if minis[i] != "" else null
		if icon != null:
			draw_texture_rect(icon, area, false, Color(1, 1, 1, 0.45) if Kit.one(minis[i]).plain else Color.WHITE)
		else:
			draw_rect(area, Look.STEEL, false, 1)
