class_name Cut
extends Node3D
## The sides of the slab: what the ground is made of, layer by layer, as if somebody had cut it
## out with a spade. Rivers fall off the edge, and pipes and rocks stick out of it. Somewhere along
## the front is one thing that has no business being there: `BURIED` lists them, and each map
## always has the same one.
##
##     cut.build(size, salt, look, ground, height)
##
## Each side is a grid of points hanging from the edge of the land. Around something buried, the
## points are pushed in to make a hollow for it.

## How far down it goes, in tiles.
const DEEP := 3.5
## How far apart the rows of points are.
const ROW := 0.12
## The least earth there is over something buried, and under it.
const COVER := 0.34
## Everything there is to dig up. Each is a model whose front faces along x.
const BURIED: Array[String] = [
	"buried_police_box", "buried_black_van", "buried_ark", "buried_saucer", "buried_rex", "buried_horns",
	"buried_time_shed", "buried_van", "buried_time_car", "buried_mammoth", "buried_cartridges", "buried_phone", "buried_cube",
	"buried_arcade", "buried_submarine", "buried_robot", "buried_mine", "buried_sewer",
	"buried_moai", "buried_liberty", "buried_worm", "buried_sword", "buried_treasure",
	"buried_mummy", "buried_duck", "buried_house", "buried_church", "buried_astronaut",
]
## What there is besides, and more of the first than the second. In these, x = 0 is where the earth is.
const ROCKS: Array[String] = ["sunk_boulder", "sunk_rocks", "sunk_ledge"]
const PIPES: Array[String] = ["sunk_pipe", "sunk_valve", "sunk_drain", "sunk_cables", "sunk_broken"]
const PIPES_SHARE := 0.42
## Between one of those and the next, along a side: at least, and at most.
const APART := [1.1, 3.0]

## Each side: a corner of it, the way along it and the way out of it.
var _sides: Array[Dictionary] = []
var _luck := RandomNumberGenerator.new()
## What hasn't come up yet, of the pipes and of the rocks.
var _left := {}
var _wobble := FastNoiseLite.new()
var _earth := ShaderMaterial.new()
var _fall := ShaderMaterial.new()
## What's buried, for tests, and what sticks out of the earth.
var found: Array[String] = []
var sunk: Array[String] = []
## What the stones in it are made of, or null for what they came with.
var stone: Material


func _init() -> void:
	_earth.shader = preload("res://app/battle/land/cut.gdshader")
	for each: String in ["cliff", "grain"]:
		_earth.set_shader_parameter(each, load("res://land/%s.png" % each))
	_fall.shader = preload("res://app/battle/land/fall.gdshader")
	_fall.set_shader_parameter("ripples", preload("res://land/ripples.png"))
	_fall.set_shader_parameter("deep", DEEP)
	_wobble.frequency = 1.0
	_wobble.fractal_type = FastNoiseLite.FRACTAL_NONE


## `size` is in tiles, `salt` decides what's in it, and `look` is one of those in `Biome`.
## `ground` gives the kind of ground on a tile, and `height` how high it is at a place.
func build(size: Vector2i, salt: int, look: Dictionary, ground: Callable, height: Callable) -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	found.clear()
	sunk.clear()
	_left.clear()
	_luck.seed = salt
	Biome.paint(_earth, look.get("cut", {}))
	var water: Dictionary = look.get("water", {})
	if not water.is_empty():
		Biome.paint(_fall, {"water": (water.shallow as Color).lerp(water.deep, 0.35), "foam": water.foam, "glow": water.get("glow", 0.0)})
	var last := size - Vector2i.ONE
	_sides = [
		{"from": Vector2(0, size.y + Land.RIM), "along": Vector2(1, 0), "out": Vector2(0, 1), "long": size.x, "first": Vector2i(0, last.y), "step": Vector2i(1, 0)},
		{"from": Vector2(size.x + Land.RIM, 0), "along": Vector2(0, 1), "out": Vector2(1, 0), "long": size.y, "first": Vector2i(last.x, 0), "step": Vector2i(0, 1)},
		{"from": Vector2(0, -Land.RIM), "along": Vector2(1, 0), "out": Vector2(0, -1), "long": size.x, "first": Vector2i.ZERO, "step": Vector2i(1, 0)},
		{"from": Vector2(-Land.RIM, 0), "along": Vector2(0, 1), "out": Vector2(-1, 0), "long": size.y, "first": Vector2i.ZERO, "step": Vector2i(0, 1)},
	]
	for side in _sides:
		side.node = Node3D.new()
		add_child(side.node)
		_measure(side, ground, height)
	_bury()
	for side in _sides:
		var stones: Array[Transform3D] = []
		_sink(side)
		_strew(side, stones)
		var made := MeshInstance3D.new()
		made.mesh = _face(side)
		made.material_override = _earth
		made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		side.node.add_child(made)
		_falls(side)
		Growth.scatter("prop_stone", stones, side.node, stone)


## Only the sides that can be seen from here are drawn.
func seen_from(eye: Vector3) -> void:
	for side in _sides:
		(side.node as Node3D).visible = (Vector2(eye.x, eye.z) - side.from).dot(side.out) > 0.0


## A place on a side: `s` along it, `y` up, and `out` of it.
func _place(side: Dictionary, s: float, y: float, out := 0.0) -> Vector3:
	return Compass.at(side.from + side.along * s + side.out * out, y)


## How high the edge is all the way along, and what kind of ground it is.
func _measure(side: Dictionary, ground: Callable, height: Callable) -> void:
	var at := Land.lines(side.long)
	var tops := PackedFloat32Array()
	for s in at:
		tops.append(height.call(side.from + side.along * s))
	var kinds: Array[int] = []
	for i: int in side.long:
		kinds.append(ground.call(side.first + side.step * i))
	side.merge({"at": at, "tops": tops, "kinds": kinds, "hollows": [], "taken": []}, true)
	# Nothing goes behind a waterfall, or so near that it hides it.
	for i: int in side.long:
		if _falls_at(side, i):
			side.taken.append(Rect2(i - 0.9, -DEEP - 1.0, 2.8, DEEP + 2.0))


# ---- What's buried ----

## One thing, on the first side that has room for it. That's nearly always the long one in front.
func _bury() -> void:
	var named := BURIED[_luck.randi() % BURIED.size()]
	var made := Model.make("prop_" + named, Paints.SCENERY)
	if made == null:
		return
	var wide := made.box.size.z
	var tall := made.box.size.y
	for side in _sides:
		for i in 40:
			var middle := _luck.randf_range(wide / 2 + 0.6, side.long - wide / 2 - 0.6)
			var low := _lowest(side, middle - wide / 2 - 0.2, middle + wide / 2 + 0.2)
			var room := low - COVER - tall - (-DEEP + 0.16)
			var y := low - COVER - tall / 2 - _luck.randf() * room
			var area := Rect2(middle - wide / 2, y - tall / 2, wide, tall)
			if room < 0.0 or _is_taken(side, area):
				continue
			var deep := made.box.size.x
			var hollow := clampf(deep * 0.72, 0.2, 0.8)
			made.basis = _facing(side)
			made.position = _place(side, middle, y, deep / 2 - hollow) - made.basis * made.box.get_center()
			side.node.add_child(made)
			found.append(named)
			side.hollows.append({"s": middle, "y": y, "w": wide / 2 + 0.16, "h": tall / 2 + 0.13, "deep": hollow})
			side.taken.append(area.grow(0.9))      # It has some room to itself.
			return
	made.free()


func _is_taken(side: Dictionary, area: Rect2) -> bool:
	return side.taken.any(func(r: Rect2) -> bool: return r.intersects(area))


## The next of some names. All of them come up once before any comes up again.
func _next(from: Array[String]) -> String:
	var left: Array = _left.get_or_add(from, [])
	if left.is_empty():
		left.append_array(from)
	return left.pop_at(_luck.randi() % left.size())


## The way something faces if its front is along x.
func _facing(side: Dictionary) -> Basis:
	var out := Compass.at(side.out)
	return Basis(out, Vector3.UP, out.cross(Vector3.UP))


## Pipes and rocks, half in the earth.
func _sink(side: Dictionary) -> void:
	var s := _luck.randf_range(0.3, 1.8)
	while s < side.long - 0.5:
		var pipe := _luck.randf() < PIPES_SHARE
		var named := _next(PIPES if pipe else ROCKS)
		var made := Model.make("prop_" + named, Paints.SCENERY)
		if made == null:
			return
		var size := _luck.randf_range(0.85, 1.05) if pipe else _luck.randf_range(0.6, 1.15)
		var wide := made.box.size.z * size
		var tall := made.box.size.y * size
		var middle := s + wide / 2
		var low := _lowest(side, s - 0.1, s + wide + 0.1) - 0.45 - tall
		var area := Rect2(s, -DEEP + 0.2 + _luck.randf() * maxf(low + DEEP - 0.2, 0.0), wide, tall)
		if s + wide > side.long - 0.4 or low < -DEEP + 0.2 or _is_taken(side, area):
			made.free()
			s += 0.8
			continue
		# A drain hangs straight. Anything else can lean a little.
		var lean := 0.0 if named == "sunk_drain" else _luck.randf_range(-0.1, 0.1)
		made.basis = (_facing(side) * Basis(Vector3.RIGHT, lean)).scaled_local(Vector3.ONE * size)
		var centre := made.box.get_center()
		made.position = _place(side, middle, area.get_center().y, -0.03) - made.basis * Vector3(0, centre.y, centre.z)
		side.node.add_child(made)
		side.taken.append(area)
		sunk.append(named)
		s += wide + _luck.randf_range(APART[0], APART[1])


func _lowest(side: Dictionary, from: float, to: float) -> float:
	var low := 9.0
	for i in side.at.size():
		if side.at[i] >= from and side.at[i] <= to:
			low = minf(low, side.tops[i])
	return low


## Stones, half out of the earth, wherever there's nothing else.
func _strew(side: Dictionary, stones: Array[Transform3D]) -> void:
	for i in int(side.long * 1.5):
		var s := _luck.randf_range(0.2, side.long - 0.2)
		var y := -_luck.randf_range(0.75, DEEP - 0.25)
		var size := _luck.randf_range(0.1, 0.34)
		if side.taken.any(func(r: Rect2) -> bool: return r.has_point(Vector2(s, y))):
			continue
		var turned := _facing(side) * Basis(Vector3.RIGHT, _luck.randf() * TAU)
		stones.append(Transform3D(turned.scaled_local(Vector3.ONE * size), _place(side, s, y, -0.12 * size)))


## How far in the side is pushed at a place, for what's buried there.
func _pushed(side: Dictionary, s: float, y: float, more := 0.0) -> float:
	var far := 0.0
	for hollow: Dictionary in side.hollows:
		var across: float = absf(s - hollow.s) / (hollow.w + more)
		var up: float = absf(y - hollow.y) / (hollow.h + more)
		if across < 1.3 and up < 1.3:
			var r := pow(across * across * across + up * up * up, 1.0 / 3.0) + _wobble.get_noise_2d(s * 2.3, y * 2.3) * 0.1
			far = maxf(far, hollow.deep * (1.0 - smoothstep(0.94, 1.14, r)))
	return far


# ---- The sides ----

func _face(side: Dictionary) -> ArrayMesh:
	var at: PackedFloat32Array = side.at
	var w := at.size()
	var h := int(DEEP / ROW) + 1
	var points := PackedVector3Array()
	var along := PackedVector2Array()
	var shades := PackedColorArray()
	points.resize(w * h)
	along.resize(w * h)
	shades.resize(w * h)
	for i in w:
		var s := at[i]
		var top: float = side.tops[i]
		var kind: int = side.kinds[clampi(floori(s), 0, side.long - 1)]
		var end := minf(s + Land.RIM, side.long + Land.RIM - s)
		for j in h:
			var y := lerpf(top, -DEEP, float(j) / (h - 1))
			# It meets the land and the other sides in straight lines.
			var free := smoothstep(0.0, 0.25, top - y) * smoothstep(0.0, 0.3, end)
			var far := _pushed(side, s, y)
			var rough := (_wobble.get_noise_2d(s * 1.7 + 9.0, y * 3.1) * 0.5 + 0.5) * 0.09
			var n := j * w + i
			points[n] = _place(side, s, y, -(far + rough) * free)
			along[n] = Vector2(s, top - y)
			shades[n] = Color(1.0 if kind == 1 else 0.0, 1.0 - clampf(far * 1.5, 0.0, 1.0) * free, 1.0 if kind == 3 else 0.0)
	var normals := PackedVector3Array()
	normals.resize(w * h)
	var turned: bool = Compass.at(side.along).cross(Vector3.UP).dot(Compass.at(side.out)) < 0.0
	for j in h:
		for i in w:
			var right := points[j * w + mini(i + 1, w - 1)] - points[j * w + maxi(i - 1, 0)]
			var up := points[maxi(j - 1, 0) * w + i] - points[mini(j + 1, h - 1) * w + i]
			normals[j * w + i] = (up.cross(right) if turned else right.cross(up)).normalized()
	var indices := PackedInt32Array()
	indices.resize((w - 1) * (h - 1) * 6)
	var n := 0
	for j in h - 1:
		for i in w - 1:
			var a := j * w + i
			var order: Array = [a, a + 1, a + w + 1, a, a + w + 1, a + w] if not turned else [a, a + w + 1, a + 1, a, a + w, a + w + 1]
			for each: int in order:
				indices[n] = each
				n += 1
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = along
	arrays[Mesh.ARRAY_COLOR] = shades
	arrays[Mesh.ARRAY_INDEX] = indices
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return made


## Water over the edge, wherever a river gets to it.
func _falls(side: Dictionary) -> void:
	var i := 0
	while i < side.long:
		if not _falls_at(side, i):
			i += 1
			continue
		var from := i
		while i < side.long and side.kinds[i] == 3:
			i += 1
		_fall_between(side, from + 0.02, i - 0.02)


func _falls_at(side: Dictionary, i: int) -> bool:
	return side.kinds[i] == 3 and side.tops[_nearest(side, i + 0.5)] <= -0.05


func _nearest(side: Dictionary, s: float) -> int:
	return (side.at as PackedFloat32Array).bsearch(s)


func _fall_between(side: Dictionary, from: float, to: float) -> void:
	const DOWN := [0.0, 0.03, 0.12, 0.3, 0.7, 1.4, 2.4, 3.4, 4.6]
	const OUT := [0.0, 0.09, 0.17, 0.23, 0.28, 0.33, 0.37, 0.4, 0.42]
	var points := PackedVector3Array()
	var along := PackedVector2Array()
	var indices := PackedInt32Array()
	var steps := maxi(int((to - from) * 4), 2)
	for j in DOWN.size():
		for i in steps + 1:
			var s := lerpf(from, to, float(i) / steps)
			points.append(_place(side, s, Compass.WET - DOWN[j], OUT[j]))
			# How far from the nearer side of it, for a ragged edge.
			along.append(Vector2(minf(s - from, to - s), DOWN[j]))
	for j in DOWN.size() - 1:
		for i in steps:
			var a := j * (steps + 1) + i
			indices.append_array([a, a + 1, a + steps + 2, a, a + steps + 2, a + steps + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = along
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var made := MeshInstance3D.new()
	made.mesh = mesh
	made.material_override = _fall
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	side.node.add_child(made)
