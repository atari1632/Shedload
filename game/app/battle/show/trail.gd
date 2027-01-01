class_name Trail
extends Node3D
## The way the mech would go, as a ribbon of arrows over the ground. It's red if something on the
## way would hurt. It has no head, so that the only arrow where the mech would end up is the one
## for which way it'd face.
##
##     trail.lay(cells, land.lie, false)      ## `lie` says how high the ground is at a place
##     trail.clear()

const WIDE := 0.15
## How far it starts and stops from the middles of the end tiles, so that it isn't under the mech.
const CLEAR := 0.34
const OVER := 0.055

var _shown: Array[MeshInstance3D] = []


func _init() -> void:
	for shader: Shader in [preload("res://app/battle/show/trail_behind.gdshader"), preload("res://app/battle/show/trail.gdshader")]:
		var paint := ShaderMaterial.new()
		paint.shader = shader
		paint.render_priority = 2 + _shown.size()
		var made := MeshInstance3D.new()
		made.material_override = paint
		made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_shown.append(made)
		add_child(made)
	(_shown[0].material_override as ShaderMaterial).set_shader_parameter("much", 0.4)
	hide()


func clear() -> void:
	hide()


func lay(cells: Array, lie: Callable, harmful: bool) -> void:
	visible = cells.size() > 1
	if not visible:
		return
	var way := _bends(cells)
	var points := PackedVector3Array()
	var across := PackedVector2Array()
	var far := 0.0
	var last := way.size() - 1
	for i in way.size():
		var p := way[i]
		if i > 0:
			far += p.distance_to(way[i - 1])
		if p.distance_to(way[0]) < CLEAR or p.distance_to(way[last]) < CLEAR:
			continue
		var along := (way[mini(i + 1, last)] - way[maxi(i - 1, 0)]).normalized()
		var side := along.orthogonal() * WIDE
		var up := maxf(maxf(lie.call(p), lie.call(p + side)), maxf(lie.call(p - side), Compass.WET)) + OVER
		for s: float in [1.0, -1.0]:
			points.append(Compass.at(p + side * s, up))
			across.append(Vector2(far, s))
	var indices := PackedInt32Array()
	for i in range(0, points.size() - 2, 2):
		indices.append_array([i, i + 1, i + 2, i + 2, i + 1, i + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = across
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	for each in _shown:
		each.mesh = mesh
		(each.material_override as ShaderMaterial).set_shader_parameter("colour", Field.THREAT if harmful else Look.HAZARD)


## The middles of the tiles, joined up, with round corners.
static func _bends(cells: Array) -> PackedVector2Array:
	var middle := func(i: int) -> Vector2: return Vector2(cells[i]) + Vector2(0.5, 0.5)
	var way := PackedVector2Array()
	const STEPS := 7
	for i in cells.size():
		var here: Vector2 = middle.call(i)
		var from: Vector2 = here if i == 0 else (here + middle.call(i - 1)) / 2
		var to: Vector2 = here if i == cells.size() - 1 else (here + middle.call(i + 1)) / 2
		for n in STEPS:
			var t := float(n) / STEPS
			way.append(from.lerp(here, t).lerp(here.lerp(to, t), t))
	way.append(middle.call(cells.size() - 1))
	return way
