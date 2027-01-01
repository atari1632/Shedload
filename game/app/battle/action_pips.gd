class_name ActionPips
extends Control
## The actions left this turn, a diamond for each, at the bottom of the screen.

## How far apart the diamonds sit, and how big they are from the middle to a point.
const STEP := 34.0
const HALF := 13.0

var full := 3
var left := 3
## How many of them what's being looked at would take.
var taking := 0:
	set(value):
		if value != taking:
			taking = value
			queue_redraw()


func _init() -> void:
	focus_mode = Control.FOCUS_NONE
	tooltip_text = "Actions. A move, a turn on the spot, a shot or a gadget takes one."


func show_actions(now: int, out_of: int) -> void:
	left = now
	full = out_of
	queue_redraw()


func _draw() -> void:
	var first := size / 2 - Vector2(STEP * (full - 1) / 2.0, 0)
	for i in full:
		var middle := first + Vector2(STEP * i, 0)
		var shape := _diamond(middle, HALF)
		draw_colored_polygon(_diamond(middle, HALF + 3), Look.OUTLINE)
		if i >= left:
			draw_colored_polygon(shape, Color("12150e"))
		elif i >= left - taking:
			# About to go.
			draw_colored_polygon(shape, Color(Look.LAMP, 0.35))
		else:
			draw_colored_polygon(shape, Look.HAZARD)
			draw_colored_polygon(PackedVector2Array([shape[0], shape[1], middle, shape[3]]), Look.LAMP)
		shape.append(shape[0])
		draw_polyline(shape, Look.HAZARD if i < left else Look.STEEL, 2.0, true)


static func _diamond(middle: Vector2, half: float) -> PackedVector2Array:
	return PackedVector2Array([middle + Vector2(0, -half), middle + Vector2(half, 0), middle + Vector2(0, half), middle + Vector2(-half, 0)])
