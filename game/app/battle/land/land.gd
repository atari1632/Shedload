class_name Land
extends Node3D
## The ground of one map: a slab cut out of the country, with ledges that have real sides, ramps
## and river beds on top. `Cut` is the sides of the slab, and `Growth` puts the trees on it.
##
##     land.build(field)                 ## a new map
##     land.mark(field)                  ## after changing what's marked
##     land.lie(Vector2(3.5, 2.5))       ## how high the ground is there
##
## The top is a grid of points, closest together along the edges of tiles, where the ledges are.
## How it looks is up to `ground.gdshader`.

## How far the slab goes on past the outermost tiles.
const RIM := 0.35
## How many tiles beyond the map are kept, all like their neighbours on it. It's for whatever
## looks one tile further.
const ROUND := 2
## Where the lines of the grid are in a tile.
const LINES: Array[float] = [0.0, 0.06, 0.14, 0.3, 0.5, 0.7, 0.86, 0.94]
## The marks, as `marks.gdshaderinc` has them.
enum { REACH = 1, DANGER = 2, PICKED = 4, AIMS = 8, COVERED = 16, PATH = 32, HOVER = 64, FAR_EDGE = 128, SAFE = 256, CLOUD = 512, COMING = 1024 }
## How far down a gap goes, in ledges.
const GAP := -4.4

var growth := Growth.new()
var cut := Cut.new()

var _field: Field
var _size := Vector2i.ZERO
var _wide := 0
## For each tile, and those round the map: how high it is, whether it's under water, and its kind.
var _tops := PackedFloat32Array()
var _wet := PackedFloat32Array()
var _kinds := PackedByteArray()
## Tiles that are as high as all their neighbours, and dry.
var _plain := PackedByteArray()
var _ramps := {}
var _wobble := FastNoiseLite.new()
var _ground := MeshInstance3D.new()
var _water := MeshInstance3D.new()
var _earth := ShaderMaterial.new()
var _river := ShaderMaterial.new()
var _marked: ImageTexture


func _init() -> void:
	_earth.shader = preload("res://app/battle/land/ground.gdshader")
	for each: String in ["grass", "road", "mud", "cliff", "grain"]:
		_earth.set_shader_parameter(each, load("res://land/%s.png" % each))
	_river.shader = preload("res://app/battle/land/water.gdshader")
	_river.set_shader_parameter("ripples", preload("res://land/ripples.png"))
	for material: ShaderMaterial in [_earth, _river]:
		material.set_shader_parameter("harm", Field.THREAT)
		material.set_shader_parameter("hazard", Look.HAZARD)
		material.set_shader_parameter("lamp", Look.LAMP)
		material.set_shader_parameter("bone", Look.BONE)
		material.set_shader_parameter("mend", Look.MEND)
	_ground.material_override = _earth
	_water.material_override = _river
	_water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_water.position.y = Compass.WET
	_wobble.frequency = 1.0
	_wobble.fractal_type = FastNoiseLite.FRACTAL_NONE
	add_child(_ground)
	add_child(_water)
	add_child(cut)
	add_child(growth)


func build(field: Field) -> void:
	_field = field
	_size = field.size_in_tiles
	var look := Biome.of(field.biome)
	Biome.paint(_earth, look.get("land", {}))
	Biome.paint(_river, look.get("water", {}))
	for material: ShaderMaterial in [_earth, _river]:
		material.set_shader_parameter("guard", look.get("reach", Look.GUARD))
		material.set_shader_parameter("storm_tint", look.cloud.mark)
	_survey()
	_ground.mesh = skin(_size, lie)
	_water.mesh = _sheet()
	_water.visible = _water.mesh != null
	var picture := Image.create_empty(_size.x, _size.y, false, Image.FORMAT_RG8)
	_marked = ImageTexture.create_from_image(picture)
	for material: ShaderMaterial in [_earth, _river]:
		material.set_shader_parameter("marked", _marked)
		material.set_shader_parameter("map_size", Vector2(_size))
	growth.build(field, self)
	cut.stone = growth.stone
	cut.build(_size, field.salt(), look, field.ground, lie)


# ---- The lie of it ----

func _index(cell: Vector2i) -> int:
	return (cell.y + ROUND) * _wide + cell.x + ROUND


func _on_it(cell: Vector2i) -> bool:
	return cell.x >= -ROUND and cell.y >= -ROUND and cell.x < _size.x + ROUND and cell.y < _size.y + ROUND


## What kind of ground is anywhere, as `Field.ground` has it.
func kind(cell: Vector2i) -> int:
	return _kinds[_index(cell)] if _on_it(cell) else 0


## What the water here is painted with.
func water_paint() -> Material:
	return _river


## 1 on a ledge, 0 below one, and -1 on a ramp. A gap is a long way below either.
func top_of(cell: Vector2i) -> float:
	return -1.0 if _ramps.has(cell) else (_tops[_index(cell)] if _on_it(cell) else 0.0)


func _survey() -> void:
	_wide = _size.x + ROUND * 2
	var count := _wide * (_size.y + ROUND * 2)
	_tops.resize(count)
	_wet.resize(count)
	_kinds.resize(count)
	_plain.resize(count)
	_plain.fill(0)
	_ramps.clear()
	var dots := PackedByteArray()
	dots.resize(count * 2)
	for y in range(-ROUND, _size.y + ROUND):
		for x in range(-ROUND, _size.x + ROUND):
			var cell := Vector2i(x, y)
			var at := _index(cell)
			var near := cell.clamp(Vector2i.ZERO, _size - Vector2i.ONE)
			var ground := _field.ground(near)
			var top := 1.0 if _field.high(near) else GAP if _field.gap(near) else 0.0
			if cell == near and _field.ramp(cell):
				for way in 4:
					if _field.high(cell + Compass.ahead(way)):
						_ramps[cell] = Vector2(Compass.ahead(way))
			_kinds[at] = ground
			_tops[at] = top
			_wet[at] = 1.0 if ground == 3 and top == 0.0 else 0.0
			dots[at * 2] = ground
			dots[at * 2 + 1] = 1 if top > 0.0 else 0
	# Everything is plain until a neighbour spoils it.
	_plain.fill(1)
	var high := _size.y + ROUND * 2
	for y in high:
		for x in _wide:
			var at := y * _wide + x
			var odd := _wet[at] > 0.0 or x + 1 < _wide and _tops[at] != _tops[at + 1] or y + 1 < high and _tops[at] != _tops[at + _wide]
			if odd or not _ramps.is_empty() and _ramps.has(Vector2i(x - ROUND, y - ROUND)):
				for dy in range(maxi(y - 1, 0), mini(y + 3, high)):
					for dx in range(maxi(x - 1, 0), mini(x + 3, _wide)):
						_plain[dy * _wide + dx] = 0
	var picture := Image.create_from_data(_wide, _size.y + ROUND * 2, false, Image.FORMAT_RG8, dots)
	_earth.set_shader_parameter("tiles", ImageTexture.create_from_image(picture))
	_earth.set_shader_parameter("corner", Vector2(-ROUND, -ROUND))


## How high one tile is at some place on it, in ledges, or on the way up a ramp.
func _top(cell: Vector2i, p: Vector2) -> float:
	if _ramps.has(cell):
		return clampf((p - Vector2(cell) - Vector2(0.5, 0.5)).dot(_ramps[cell]) + 0.5, 0.0, 1.0)
	return _tops[_index(cell)] if _on_it(cell) else 0.0


## How high the ground is at a place on the map.
func lie(p: Vector2) -> float:
	var own := Vector2i(p.floor())
	if not _on_it(own):
		return 0.0
	if _plain[_index(own)] == 1:
		return _tops[_index(own)] * Compass.LEDGE
	# Each tile runs into the next, within a short way for a ledge and a long way for a bank.
	var bent := p + Vector2(_wobble.get_noise_2d(p.x * 2.1, p.y * 2.1), _wobble.get_noise_2d(p.x * 2.1 + 71.0, p.y * 2.1)) * 0.09
	var u := bent - Vector2(0.5, 0.5)
	var i := Vector2i(u.floor())
	var f := u - Vector2(i)
	var sharp := Vector2(smoothstep(0.42, 0.56, f.x), smoothstep(0.42, 0.56, f.y))
	var soft := Vector2(smoothstep(0.2, 0.8, f.x), smoothstep(0.2, 0.8, f.y))
	var up := 0.0
	var wet := 0.0
	for k in 4:
		var o := Vector2i(k & 1, k >> 1)
		var cell := i + o
		up += _top(cell, bent) * (sharp.x if o.x == 1 else 1.0 - sharp.x) * (sharp.y if o.y == 1 else 1.0 - sharp.y)
		if _on_it(cell):
			wet += _wet[_index(cell)] * (soft.x if o.x == 1 else 1.0 - soft.x) * (soft.y if o.y == 1 else 1.0 - soft.y)
	return up * Compass.LEDGE + 2.0 * Compass.WET * wet - 0.2 * smoothstep(0.55, 1.0, wet)


## Whether something would hang in the air there, or stick out of a bank.
func steep(p: Vector2) -> bool:
	var own := Vector2i(p.floor())
	if _on_it(own) and _plain[_index(own)] == 1:
		return false
	return absf(lie(p + Vector2(0.07, 0)) - lie(p - Vector2(0.07, 0))) + absf(lie(p + Vector2(0, 0.07)) - lie(p - Vector2(0, 0.07))) > 0.05


## Where the lines of the grid are in one direction.
static func lines(long: int) -> PackedFloat32Array:
	var all := PackedFloat32Array([-RIM, -RIM / 2])
	for x in long:
		for each in LINES:
			all.append(x + each)
	all.append_array([float(long), long + RIM / 2, long + RIM])
	return all


## The top of a slab: a grid of points at the height that `height` gives for each place.
static func skin(size: Vector2i, height: Callable) -> ArrayMesh:
	var xs := lines(size.x)
	var ys := lines(size.y)
	var w := xs.size()
	var h := ys.size()
	var points := PackedVector3Array()
	points.resize(w * h)
	for j in h:
		for i in w:
			points[j * w + i] = Vector3(xs[i], height.call(Vector2(xs[i], ys[j])), ys[j])
	var normals := PackedVector3Array()
	normals.resize(w * h)
	for j in h:
		for i in w:
			var east := points[j * w + mini(i + 1, w - 1)] - points[j * w + maxi(i - 1, 0)]
			var south := points[mini(j + 1, h - 1) * w + i] - points[maxi(j - 1, 0) * w + i]
			normals[j * w + i] = south.cross(east).normalized()
	var indices := PackedInt32Array()
	indices.resize((w - 1) * (h - 1) * 6)
	var n := 0
	for j in h - 1:
		for i in w - 1:
			var a := j * w + i
			# Split across the shorter way, so that ledges have no teeth.
			var first := absf(points[a].y - points[a + w + 1].y) <= absf(points[a + 1].y - points[a + w].y)
			indices[n] = a
			indices[n + 1] = a + 1
			indices[n + 2] = a + w + 1 if first else a + w
			indices[n + 3] = a if first else a + 1
			indices[n + 4] = a + w + 1
			indices[n + 5] = a + w
			n += 6
	return _sheet_of(points, normals, indices)


## A flat sheet over all of it, with the map's own tiles under it.
static func flat(size: Vector2i) -> ArrayMesh:
	var points := PackedVector3Array([Vector3(-RIM, 0, -RIM), Vector3(size.x + RIM, 0, -RIM), Vector3(size.x + RIM, 0, size.y + RIM), Vector3(-RIM, 0, size.y + RIM)])
	var normals := PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP])
	return _sheet_of(points, normals, PackedInt32Array([0, 1, 2, 0, 2, 3]))


static func _sheet_of(points: PackedVector3Array, normals: PackedVector3Array, indices: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return made


## A flat sheet over the tiles that are under water, and those beside them for the banks. A river
## goes on to the very edge.
func _sheet() -> ArrayMesh:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	for y in _size.y:
		for x in _size.x:
			var cell := Vector2i(x, y)
			var near := false
			for k in 9:
				near = near or _wet[_index(cell + Vector2i(k % 3 - 1, k / 3 - 1))] > 0.0
			if not near:
				continue
			var from := Vector2(cell)
			var to := from + Vector2.ONE
			if _wet[_index(cell)] > 0.0:
				from -= Vector2(RIM if x == 0 else 0.0, RIM if y == 0 else 0.0)
				to += Vector2(RIM if x == _size.x - 1 else 0.0, RIM if y == _size.y - 1 else 0.0)
			var n := points.size()
			points.append_array([Vector3(from.x, 0, from.y), Vector3(to.x, 0, from.y), Vector3(to.x, 0, to.y), Vector3(from.x, 0, to.y)])
			indices.append_array([n, n + 1, n + 2, n, n + 2, n + 3])
	if points.is_empty():
		return null
	normals.resize(points.size())
	normals.fill(Vector3.UP)
	return _sheet_of(points, normals, indices)


# ---- What's marked on it ----

func mark(field: Field) -> void:
	var dots := PackedInt32Array()
	dots.resize(_size.x * _size.y)
	for each: Array in [[field.reach, REACH], [field.danger, DANGER], [field.picked_out, PICKED], [field.aims, AIMS], [field.covered, COVERED], [field.safe, SAFE]]:
		for cell: Vector2i in each[0]:
			if field.has(cell):
				dots[cell.y * _size.x + cell.x] |= each[1]
	for cell: Vector2i in field.path:
		dots[cell.y * _size.x + cell.x] |= PATH
	if field.has(field.hover):
		dots[field.hover.y * _size.x + field.hover.x] |= HOVER
	if field.far_edge:
		for y in _size.y:
			dots[y * _size.x + _size.x - 1] |= FAR_EDGE
	# Nothing stands on a wall.
	for y in _size.y:
		for x in _size.x:
			if dots[y * _size.x + x] != 0 and field.feature(Vector2i(x, y)) == 3:
				dots[y * _size.x + x] = 0
	# The storm is over everything, walls and all.
	for y in _size.y:
		for x in mini(maxi(field.clouded, field.clouding), _size.x):
			dots[y * _size.x + x] |= CLOUD if x < field.clouded else COMING
	var halves := PackedByteArray()
	halves.resize(dots.size() * 2)
	for i in dots.size():
		halves[i * 2] = dots[i] & 255
		halves[i * 2 + 1] = dots[i] >> 8
	_marked.update(Image.create_from_data(_size.x, _size.y, false, Image.FORMAT_RG8, halves))
