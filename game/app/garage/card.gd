class_name Card
extends Button
## A button with a title, a few words, and a line at the bottom. For salvage, things for
## sale, and parts on the shelf.

var title := ""
var corner := ""
var words := ""
var foot := ""
var foot_colour := Look.FAINT


static func make(area: Vector2, facts: Dictionary) -> Card:
	var card := Card.new()
	card.custom_minimum_size = area
	card.theme_type_variation = "PlateButton"
	card.clip_contents = true
	for name: String in facts:
		card.set(name, facts[name])
	return card


func _draw() -> void:
	var ink := Look.FAINT if disabled else Look.BONE
	var wide := size.x - 28
	var room := wide - Look.width(corner, 13) - 8
	Look.stencil(self, Vector2(14, 25), title.to_upper(), Look.fit(title.to_upper(), room, 17, 12, Look.letters(17)), Look.FAINT if disabled else Look.HAZARD)
	Look.text(self, Vector2(size.x - 14, 24), corner, 13, Look.FAINT, 2)
	if words != "":
		Look.draw_flow(self, Vector2(14, 32), Look.flow(words, wide, 14), ink)
	if foot != "":
		Look.text(self, Vector2(14, size.y - 11), foot, Look.fit(foot, wide, 14, 11), foot_colour)
