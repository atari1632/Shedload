class_name Ground
extends RefCounted
## The painted ground, from the pictures in `res://art/ground` and `res://art/props`.
## `Field` asks for it a tile at a time, and draws it in shapes itself if there are none.
##
## Each biome has a folder of its own, `ground/<biome>`. In it, every kind of ground has a
## strip of tiles, `<kind>.png`. `<kind>_edge.png` is its ragged edge, which is laid over a
## lower kind next to it, and `<kind>_lip.png` hangs over a drop.

const SIZE := Vector2(64, 40)
## The middle of a tile, in its picture.
const MIDDLE := Vector2(32, 24)
const FACE := Vector2(32, 32)
const EDGE := -32.0
const KINDS := ["grass", "road", "mud", "water"]
## Which kind lies over which.
const RANK := {"water": 0, "road": 1, "mud": 2, "grass": 3, "lush": 3}
## Where each picture stands on its tile, from the bottom of its middle. art/pack.py puts
## every biome's pictures at the same place but the first's.
const FEET := {"tree": Vector2(40, 66), "scrub": Vector2(40, 60), "rock": Vector2(40, 60), "cache": Vector2(32, 44)}
const FIRST_FEET := {"tree": Vector2(40, 72), "scrub": Vector2(32, 44), "rock": Vector2(32, 47), "cache": Vector2(32, 44)}


static func painted() -> bool:
	return Art.has("ground/%s/grass" % Biome.PLAIN)


static func kind(field: Field, cell: Vector2i) -> String:
	return "lush" if field.ground(cell) == 0 and field.high(cell) else KINDS[field.ground(cell)]


static func _sheet(field: Field, name: String) -> String:
	return "ground/%s/%s" % [field.biome, name]


static func draw(row: CanvasItem, field: Field, cell: Vector2i) -> void:
	var up := 0.0 if field.ramp(cell) else field.height(cell)
	var middle := Iso.middle(cell, up)
	var here := kind(field, cell)
	var hanging: Array[bool] = []
	for side: Vector2i in [Vector2i(1 if Iso.down else -1, 0), Vector2i(0, 1)]:
		var left := Iso.at(Vector2(side)).x < 0
		var next := cell + side
		var low := EDGE if not field.has(next) else (0.0 if field.ramp(next) else field.height(next))
		if low < up:
			_drop(row, field, cell, middle, left, up - low)
			hanging.append(left)
	_frame(row, _sheet(field, here), SIZE, middle - MIDDLE, Field._luck(cell, 70))
	_edges(row, field, cell, here)
	for left in hanging:
		if here != "water":
			var which := (0 if left else 1) + (2 if Field._luck(cell, 72) < 0.5 else 0)
			_piece(row, _sheet(field, here + "_lip"), FACE, middle - Vector2(32 if left else 0, 0), which)
	_foot_shade(row, field, cell, middle)
	if field.ramp(cell):
		_ramp(row, field, cell, here)


## The side of a drop, 16 pixels at a time.
static func _drop(row: CanvasItem, field: Field, cell: Vector2i, middle: Vector2, left: bool, tall: float) -> void:
	var done := 0.0
	while done < tall:
		var sheet := _sheet(field, "wall" if done == 0.0 else "deep_wall")
		var h := minf(16.0, tall - done)
		var at := middle + Vector2(-32 if left else 0, done)
		var slope := Vector2(32, 16) if left else Vector2(32, -16)
		var start := Vector2(0, 0 if left else 16)
		# A pixel more all round, so that no gap shows between two. It's clear in the picture.
		var over := Vector2(0, 1)
		var bottom := Vector2(0, h + (1.0 if h == 16.0 else 0.0))
		_quad(row, sheet, FACE, _side(sheet, cell, left, int(done)), [at + start - over, at + start + slope - over, at + start + slope + bottom, at + start + bottom], at)
		done += h


static func _side(sheet: String, cell: Vector2i, left: bool, more := 0) -> int:
	var count := Art.picture(sheet).get_width() / int(FACE.x) / 2
	return int(Field._luck(cell, 80 + more + (1 if left else 0)) * count) * 2 + (0 if left else 1)


## Where a higher kind of ground creeps over this one.
static func _edges(row: CanvasItem, field: Field, cell: Vector2i, here: String) -> void:
	var up := maxf(field.height(cell), 0.0) if not field.ramp(cell) else 0.0
	for way in 4:
		var next := cell + Iso.ahead(way)
		if not field.has(next) or field.high(next) != field.high(cell) or field.ramp(next):
			continue
		var over := kind(field, next)
		var side := Iso.at(Vector2(Iso.ahead(way)))
		# The bank on the far side of water has its own drop.
		if RANK[over] <= RANK[here] or (here == "water" and side.y < 0):
			continue
		var corner := (0 if side.x > 0 else 1) if side.y > 0 else (2 if side.x < 0 else 3)
		_piece(row, _sheet(field, over + "_edge"), SIZE, Iso.middle(cell, up) - MIDDLE, corner + (4 if Field._luck(cell, 90 + way) < 0.5 else 0))


## A little shade at the bottom of a ledge.
static func _foot_shade(row: CanvasItem, field: Field, cell: Vector2i, middle: Vector2) -> void:
	if field.high(cell) or field.ramp(cell):
		return
	for way in 4:
		var side := Iso.at(Vector2(Iso.ahead(way)))
		if side.y < 0 and field.high(cell + Iso.ahead(way)):
			var to := Vector2(-32, 0) if side.x < 0 else Vector2(32, 0)
			var from := Vector2(0, -16)
			var inwards := -side * 0.16
			row.draw_colored_polygon(PackedVector2Array([middle + from, middle + to, middle + to + inwards, middle + from + inwards]), Color(0.05, 0.07, 0.02, 0.3))


## Four steps up to the ledge.
static func _ramp(row: CanvasItem, field: Field, cell: Vector2i, here: String) -> void:
	var to := 0
	for way in 4:
		if field.high(cell + Iso.ahead(way)):
			to = way
	var flat := Iso.middle(cell) - MIDDLE
	var tile := int(Field._luck(cell, 70) * _count(_sheet(field, here), SIZE))
	for i in 4:
		var block := Models.Block.new(Vector3(-0.5 + i * 0.25, -0.5, i * 4), Vector3(0.5, 0.5, i * 4 + 4), Color.WHITE).turned(to)
		var lo := Vector2(block.lo.x, block.lo.y)
		var hi := Vector2(block.hi.x, block.hi.y)
		var middle := Vector2(cell) + Vector2(0.5, 0.5)
		var top := block.hi.z
		for along_x: bool in [true, false]:
			# The near side that runs along x, and the one that runs along y.
			var x := hi.x if Iso.down else lo.x
			var a := Vector2(lo.x, hi.y) if along_x else Vector2(x, lo.y)
			var b := Vector2(hi.x, hi.y) if along_x else Vector2(x, hi.y)
			var p := Iso.at(middle + a, top)
			var q := Iso.at(middle + b, top)
			if p.x > q.x:
				var swap := p
				p = q
				q = swap
			var left := q.y > p.y
			var at := Vector2(p.x, p.y if left else q.y)
			_quad(row, _sheet(field, "wall"), FACE, 0 if left else 1, [p, q, q + Vector2(0, 4), p + Vector2(0, 4)], at - Vector2(0, 0 if left else 16 - (p.y - q.y)))
		var corners: Array[Vector2] = []
		for corner: Vector2 in [lo, Vector2(hi.x, lo.y), hi, Vector2(lo.x, hi.y)]:
			corners.append(Iso.at(middle + corner, top))
		_quad(row, _sheet(field, here), SIZE, tile, corners, flat - Vector2(0, top), Color(0.9, 0.9, 0.9).lerp(Color(1.08, 1.08, 1.08), i / 3.0))


## Something that stands on a tile. `luck` picks which.
static func prop(row: CanvasItem, field: Field, name: String, cell: Vector2i, up: float, fade := 1.0) -> void:
	var path := "props/cache" if name == "cache" else "props/%s/%s" % [field.biome, name]
	var foot: Vector2 = (FIRST_FEET if field.biome == Biome.PLAIN else FEET)[name]
	var sheet := Art.picture(path)
	var size := Vector2(sheet.get_height(), sheet.get_height())
	var which := int(Field._luck(cell, 73) * _count(path, size))
	var flip := -1 if Field._luck(cell, 74) < 0.5 and name != "cache" else 1
	row.draw_set_transform(Iso.middle(cell, up), 0, Vector2(flip, 1))
	row.draw_texture_rect_region(sheet, Rect2(-foot, size), Rect2(Vector2(which * size.x, 0), size), Color(1, 1, 1, fade))
	row.draw_set_transform(Vector2.ZERO)


static func _count(name: String, size: Vector2) -> int:
	return Art.picture(name).get_width() / int(size.x)


static func _frame(row: CanvasItem, name: String, size: Vector2, at: Vector2, luck: float) -> void:
	_piece(row, name, size, at, int(luck * _count(name, size)))


static func _piece(row: CanvasItem, name: String, size: Vector2, at: Vector2, which: int) -> void:
	row.draw_texture_rect_region(Art.picture(name), Rect2(at, size), Rect2(Vector2(which * size.x, 0), size))


## Part of one picture, as if the whole of it lay at `at`.
static func _quad(row: CanvasItem, name: String, size: Vector2, which: int, corners: Array, at: Vector2, tint := Color.WHITE) -> void:
	var sheet := Art.picture(name)
	var points := PackedVector2Array()
	var spots := PackedVector2Array()
	for corner: Vector2 in corners:
		points.append(corner)
		spots.append((corner - at + Vector2(which * size.x, 0)) / sheet.get_size())
	row.draw_polygon(points, PackedColorArray([tint]), spots, sheet)
