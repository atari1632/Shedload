class_name Upheaval
extends Node3D
## What an area does that no other does, where it has to be seen: the sea coming in, and wires with
## the power on. `Land` draws the gaps, because they're part of the ground, and `Weather` has
## the storms.
##
##     upheaval.build(field, water)        ## a new map, and what its water is painted with
##     upheaval.expect(view.twist)         ## as the rules have it now
##     await upheaval.sweep()              ## the sea comes in, and goes out again

## Where the sea is when nobody can see it, when it's about to come in, and when it has.
const LOW := -0.7
const LAPPING := 0.07
const FULL := 0.26
## How high the wires hang, and how far they sag in the middle.
const HANG := 1.32
const SAG := 0.24

var _sea := MeshInstance3D.new()
var _wires := MeshInstance3D.new()
var _metal := StandardMaterial3D.new()
var _posts := StandardMaterial3D.new()
## Places along the wires, for sparks.
var _along: Array[Vector3] = []
var _live := false
var _next := 0.0
var _size := Vector2i.ZERO


func _init() -> void:
	_sea.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_sea.visible = false
	_metal.albedo_color = Color("15171c")
	_metal.roughness = 0.5
	_metal.emission = Kit.COLOURS.energy
	_posts.albedo_color = Color("4a3a2c")
	_posts.roughness = 0.9
	add_child(_sea)
	add_child(_wires)


func build(field: Field, water: Material) -> void:
	_size = field.size_in_tiles
	_sea.mesh = Land.flat(_size)
	_sea.material_override = water
	_sea.position.y = LOW
	_sea.visible = false
	_live = false
	_along.clear()
	_string(field)


## Shows what's about to happen, so that nobody is caught out by it.
func expect(twist: Dictionary) -> void:
	var now: bool = twist.in == 0
	_live = twist.kind == "wires" and now
	_metal.emission_enabled = _live
	if twist.kind == "tide":
		_raise(LAPPING if now else LOW, 1.1)


## The sea comes right in, and goes out again.
func sweep() -> void:
	_raise(FULL, 0.7)
	await Motion.wait(self, 0.9)


func _raise(to: float, seconds: float) -> void:
	if is_equal_approx(_sea.position.y, to):
		return
	_sea.visible = true
	if Motion.off() or not is_inside_tree():
		_sea.position.y = to
		_sea.visible = to > LOW
		return
	var tide := create_tween().set_trans(Tween.TRANS_SINE)
	tide.tween_property(_sea, "position:y", to, Motion.time(seconds))
	tide.tween_callback(func() -> void: _sea.visible = _sea.position.y > LOW)


func _process(delta: float) -> void:
	if not _live:
		return
	_metal.emission_energy_multiplier = 2.2 + sin(Time.get_ticks_msec() * 0.05) * 0.9
	_next -= delta
	if _next < 0.0 and Motion.idles():
		_next = randf_range(0.05, 0.3)
		Puffs.burst(self, _along.pick_random(), Puffs.SPARKS)


# ---- The wires ----

func _high(cell: Vector2i) -> Vector3:
	return Compass.middle(cell, HANG - SAG * sin(PI * (cell.y + 0.5) / _size.y))


## One wire over each line of tiles that has one, and a pole at both ends of those that go right across.
func _string(field: Field) -> void:
	var pen := SurfaceTool.new()
	pen.begin(Mesh.PRIMITIVE_TRIANGLES)
	var poles := SurfaceTool.new()
	poles.begin(Mesh.PRIMITIVE_TRIANGLES)
	for y in _size.y:
		for x in _size.x:
			var cell := Vector2i(x, y)
			if not field.wire(cell):
				continue
			_along.append(_high(cell))
			for step: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				if field.wire(cell + step):
					_tube(pen, _high(cell), _high(cell + step), 0.017)
			# Only a line that goes right across gets to the edge with another behind it.
			for edge: Array in [[0, Vector2i(0, 1), -0.2], [_size.y - 1, Vector2i(0, -1), 1.2]]:
				if y == edge[0] and field.wire(cell + edge[1]):
					var foot := Vector3(x + 0.5, -0.1, y + edge[2])
					var top := foot + Vector3(0, HANG + 0.28, 0)
					_tube(poles, foot, top, 0.055)
					_tube(poles, top - Vector3(0.28, 0.16, 0), top - Vector3(-0.28, 0.16, 0), 0.035)
					_tube(pen, _high(cell), top - Vector3(0, 0.16, 0), 0.017)
	_wires.visible = not _along.is_empty()
	if _along.is_empty():
		_wires.mesh = null
		return
	var made := pen.commit()
	made.surface_set_material(0, _metal)
	poles.commit(made)
	made.surface_set_material(1, _posts)
	_wires.mesh = made


static func _tube(pen: SurfaceTool, from: Vector3, to: Vector3, r: float) -> void:
	const SIDES := 6
	var way := (to - from).normalized()
	var side := way.cross(Vector3.UP if absf(way.y) < 0.9 else Vector3.RIGHT).normalized()
	for i in SIDES:
		var a := side.rotated(way, TAU * i / SIDES)
		var b := side.rotated(way, TAU * (i + 1) / SIDES)
		for corner: Array in [[a, from], [a, to], [b, to], [a, from], [b, to], [b, from]]:
			pen.set_normal(corner[0])
			pen.add_vertex(corner[1] + (corner[0] as Vector3) * r)
