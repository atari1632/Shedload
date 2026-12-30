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
## What it looks like, or null. `times` is how much bigger it's shown than it was painted.
var picture: Texture2D
var times := 1
var tint := Color.WHITE
var tall := false

var _thumb := Thumb.new()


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
	_show_picture()
	resized.connect(_show_picture)


## Call this after changing any of it.
func refresh() -> void:
	_show_picture()
	queue_redraw()


func _show_picture() -> void:
	_thumb.show_picture(picture, times)
	_thumb.modulate = tint
	_thumb.position = (_frame().get_center() - _thumb.size / 2).round()


func _frame() -> Rect2:
	return Rect2(10, 36, size.x - 20, BETWEEN) if tall else Rect2(8, 8, BESIDE, size.y - 16)


func _draw() -> void:
	var ink := Look.FAINT if disabled else Look.BONE
	var left := 14.0
	var top := 32.0
	if picture != null:
		draw_rect(_frame(), Color(0, 0, 0, 0.24))
		if tall:
			top = _frame().end.y + 4
		else:
			left += BESIDE
	var wide := size.x - left - 14
	var room := wide - Look.width(corner, 13) - 8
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
