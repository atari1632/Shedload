class_name PlateStyle
extends StyleBox
## A cut metal plate, for panels and buttons: chamfered corners, an optional
## hazard edge, bolts, and wear. `Look.plate(...)` makes them. With a `picture` it's a
## painted panel from res://art/panels instead, if there is one by that name.

@export var fill := Color("1b262a")
@export var lower := Color("151e22")
@export var border := Color("46565a")
@export var border_width := 1.5
@export var corner := 9.0
@export var bolts := false
## Painted stripe: "" for none, or "left", "top" or "all".
@export var hazard := ""
@export var hazard_colour := Color("eda41f")
@export var shadow := 0.0
@export var wear := 0
## A bright line along the top edge.
@export var lip := Color(1, 1, 1, 0.07)
@export var picture := ""
@export var picture_edge := Vector2(16, 16)     ## How much of the picture is corner.
@export var picture_tint := Color.WHITE


func _draw(rid: RID, area: Rect2) -> void:
	if area.size.x < 4 or area.size.y < 4:
		return
	var pen := Ink.new()
	var c := minf(corner, minf(area.size.x, area.size.y) * 0.4)
	var shape := Ink.cuts(area, c, minf(3, c), c, minf(3, c))
	if shadow > 0.0:
		for i in 3:
			pen.poly(Ink.cut(Rect2(area.position + Vector2(0, shadow * 0.5), area.size).grow(shadow * (3 - i) / 3.0), c + 4), Color(0, 0, 0, 0.16))
	if picture != "" and Art.plate(pen, picture, area, picture_edge, picture_tint):
		pen.flush_to(rid)
		return
	pen.poly(shape, fill, lower)
	if wear > 0:
		pen.wear(area.grow(-6), Color(Look.BONE, 0.13), wear, int(area.size.x * 7 + area.size.y))
	if lip.a > 0.0:
		pen.line(area.position + Vector2(c, border_width + 0.8), Vector2(area.end.x - 4, area.position.y + border_width + 0.8), 1.2, lip)
	if hazard == "left":
		pen.stripes(Ink.cuts(Rect2(area.position, Vector2(9, area.size.y)), c * 0.9, 0, 0, 2), hazard_colour, 7)
	elif hazard == "top":
		pen.stripes(Ink.cuts(Rect2(area.position, Vector2(area.size.x, 7)), 6, 3, 0, 0), hazard_colour, 9)
	elif hazard == "all":
		var inner := Ink.rect(area.grow(-7))
		for part in Geometry2D.clip_polygons(Ink.rect(Rect2(area.position, Vector2(area.size.x, 7))), inner):
			pen.stripes(part, hazard_colour, 9)
		pen.stripes(Ink.rect(Rect2(area.position.x, area.end.y - 7, area.size.x, 7)), hazard_colour, 9)
	if border_width > 0.0 and border.a > 0.0:
		pen.stroke(shape, border_width, border, true)
	if bolts and area.size.x > 60 and area.size.y > 40:
		for p: Vector2 in [Vector2(area.position.x + 13, area.position.y + 13), Vector2(area.end.x - 11, area.position.y + 11), Vector2(area.end.x - 13, area.end.y - 13), Vector2(area.position.x + 11, area.end.y - 11)]:
			pen.dot(p, 3.4, Color(0, 0, 0, 0.45))
			pen.dot(p - Vector2(0.3, 0.5), 2.6, border)
			pen.line(p - Vector2(1.7, 0.6), p + Vector2(1.3, -0.4), 0.9, Color(0, 0, 0, 0.5))
	pen.flush_to(rid)
