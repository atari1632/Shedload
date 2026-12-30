class_name Blocks
extends RefCounted
## A pen for solid boxes, seen from the game's one angle. It gathers everything into a
## single mesh with hard edges.
##
##     var pen := Blocks.new()
##     pen.box(Vector3(-0.2, -0.2, 0), Vector3(0.2, 0.2, 20), Models.PAINT)
##     pen.flush(self)
##
## A corner is a place on the map (x, y, in tiles) and a height (z, in pixels).

var _points := PackedVector2Array()
var _colours := PackedColorArray()
var _indices := PackedInt32Array()
## Mixed into every colour. The alpha is how much.
var tint := Color(1, 1, 1, 0)
## Makes everything from now on see-through.
var fade := 1.0


func flush(item: CanvasItem) -> void:
	if not _indices.is_empty():
		RenderingServer.canvas_item_add_triangle_array(item.get_canvas_item(), _indices, _points, _colours)
	_points.clear()
	_colours.clear()
	_indices.clear()


func quad(a: Vector2, b: Vector2, c: Vector2, d: Vector2, colour: Color) -> void:
	var first := _points.size()
	_points.append_array([a, b, c, d])
	var mixed := colour.lerp(Color(tint, colour.a), tint.a)
	mixed.a *= fade
	for i in 4:
		_colours.append(mixed)
	_indices.append_array([first, first + 1, first + 2, first, first + 2, first + 3])


## A flat piece of ground, from one corner to the other.
func floor_piece(lo: Vector2, hi: Vector2, up: float, colour: Color) -> void:
	quad(Iso.at(lo, up), Iso.at(Vector2(hi.x, lo.y), up), Iso.at(hi, up), Iso.at(Vector2(lo.x, hi.y), up), colour)


func box(lo: Vector3, hi: Vector3, colour: Color) -> void:
	wall_x(lo, hi, colour)
	wall_y(lo, hi, colour)
	floor_piece(Vector2(lo.x, lo.y), Vector2(hi.x, hi.y), hi.z, colour.lightened(0.14))


## The side that crosses the strip. It's lit when it faces the left of the screen.
func wall_x(lo: Vector3, hi: Vector3, colour: Color) -> void:
	var x := hi.x if Iso.down else lo.x
	var shade := colour.darkened(0.42) if Iso.down else colour.darkened(0.16)
	quad(Iso.at(Vector2(x, lo.y), hi.z), Iso.at(Vector2(x, hi.y), hi.z), Iso.at(Vector2(x, hi.y), lo.z), Iso.at(Vector2(x, lo.y), lo.z), shade)


## The side that runs along the strip.
func wall_y(lo: Vector3, hi: Vector3, colour: Color) -> void:
	var shade := colour.darkened(0.16) if Iso.down else colour.darkened(0.42)
	quad(Iso.at(Vector2(lo.x, hi.y), hi.z), Iso.at(Vector2(hi.x, hi.y), hi.z), Iso.at(Vector2(hi.x, hi.y), lo.z), Iso.at(Vector2(lo.x, hi.y), lo.z), shade)


## A pixel or a few, measured on screen.
func speck(at: Vector2, size: Vector2, colour: Color) -> void:
	var p := at.round()
	quad(p, p + Vector2(size.x, 0), p + size, p + Vector2(0, size.y), colour)


## Puts boxes in the order that draws the far ones first. Each has a `lo` and a `hi`.
static func sorted(boxes: Array) -> Array:
	var left := boxes.duplicate()
	var done: Array = []
	while not left.is_empty():
		var next := 0
		for i in left.size():
			var free := true
			for j in left.size():
				if i != j and _behind(left[j], left[i]):
					free = false
					break
			if free:
				next = i
				break
		done.append(left.pop_at(next))
	return done


static func _behind(a: Models.Block, b: Models.Block) -> bool:
	return _any(a, b) and not _any(b, a)


static func _any(a: Models.Block, b: Models.Block) -> bool:
	const NEAR := 0.0001
	var along := a.hi.x <= b.lo.x + NEAR if Iso.down else a.lo.x >= b.hi.x - NEAR
	return along or a.hi.y <= b.lo.y + NEAR or a.hi.z <= b.lo.z + NEAR
