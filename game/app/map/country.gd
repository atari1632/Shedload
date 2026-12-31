class_name Country
extends Node3D
## The whole country in small, on a slab of its own like every other map, with its roads, its flags
## and the lorry. Places in it are in the pixels of `country.png`, as `at` in an area's script is.
##
##     country.show_roads(areas, roads)
##     await country.drive(["overgrown_war", "low_tide"], 2.6)
##     country.spot(Vector2(118, 292))       ## that place, in the world

const SIZE := Vector2i(14, 8)
const PIXELS := Vector2(688, 384)
## How the lie of the land is kept: see `models/country.py`.
const EACH := 4
const SEA := 64
const STEP := 0.01
const ROAD := 0.052
## The way each road winds, where it isn't straight.
const WAYS := {
	"overgrown_war>the_long_dry": [Vector2(170, 310), Vector2(222, 312)],
	"overgrown_war>low_tide": [Vector2(131, 262), Vector2(120, 226)],
	"low_tide>whiteout": [Vector2(116, 154), Vector2(134, 112)],
	"the_long_dry>rush_hour": [Vector2(292, 284), Vector2(286, 240), Vector2(298, 214)],
	"low_tide>rush_hour": [Vector2(168, 200), Vector2(212, 188), Vector2(252, 194)],
	"the_long_dry>bad_water": [Vector2(328, 332), Vector2(388, 326)],
	"whiteout>high_wires": [Vector2(180, 86), Vector2(226, 70), Vector2(268, 62)],
	"rush_hour>high_wires": [Vector2(334, 158), Vector2(346, 120), Vector2(330, 94)],
	"rush_hour>lights_out": [Vector2(346, 190), Vector2(388, 182)],
	"bad_water>lights_out": [Vector2(424, 288), Vector2(404, 246), Vector2(416, 204)],
	"bad_water>cinder_peak": [Vector2(480, 300), Vector2(526, 244)],
	"high_wires>the_works": [Vector2(362, 58), Vector2(408, 76), Vector2(456, 70)],
	"lights_out>the_works": [Vector2(446, 136), Vector2(474, 100)],
	"cinder_peak>the_works": [Vector2(536, 140), Vector2(520, 100)],
}
## The big things: what, where, how big, and which way round, in quarter turns.
const SIGHTS := [
	["map_town", 292, 160, 1.0, 0.0], ["map_town", 322, 204, 0.62, 1.4], ["map_town", 262, 196, 0.55, 2.7],
	["map_works", 506, 34, 1.1, 3.0], ["map_works", 556, 60, 0.6, 3.4],
	["map_volcano", 578, 140, 1.12, 3.0],
	["map_mountains", 424, 128, 0.86, 3.0], ["map_mountains", 474, 176, 0.8, 2.8], ["map_mountains", 392, 206, 0.6, 3.4],
	["map_mountain_snow", 62, 34, 1.0, 3.0], ["map_mountain_snow", 160, 24, 0.75, 3.3], ["map_mountain_snow", 30, 74, 0.6, 2.8],
	["map_mesa", 236, 290, 1.0, 3.2], ["map_mesa", 322, 358, 0.9, 2.6], ["map_mesa", 228, 358, 0.6, 1.0],
	["map_wreck", 104, 256, 0.9, 2.2],
	["map_tank", 66, 312, 1.0, 2.6], ["map_tank", 160, 340, 0.9, 0.4], ["map_tank", 196, 250, 0.8, 3.5],
]
const PYLONS := [Vector2(252, 38), Vector2(286, 28), Vector2(326, 32), Vector2(366, 22), Vector2(404, 30)]
## Where wires hang on a pylon.
const WIRES := [Vector3(0, 0.38, 0.167), Vector3(0, 0.38, -0.167), Vector3(0, 0.5, 0.196), Vector3(0, 0.5, -0.196)]
## What grows where: the models, so many, about how tall, and circles as [x, y, how far].
const WOODS := [
	[["map_oak", "map_oak", "map_autumn"], 170, 0.18, [[34, 338, 46], [96, 360, 40], [196, 214, 24], [168, 262, 24], [150, 372, 26]]],
	[["map_fir"], 130, 0.17, [[90, 96, 34], [196, 40, 28], [36, 62, 28], [110, 24, 34], [170, 104, 22]]],
	[["tree_palm", "tree_palm_bent"], 18, 0.2, [[128, 158, 14], [104, 216, 9], [132, 222, 14], [86, 268, 14]]],
	[["tree_saguaro", "tree_barrel_cactus"], 26, 0.14, [[210, 326, 24], [300, 300, 20], [330, 330, 14], [262, 366, 26]]],
	[["scrub_heather", "scrub_gorse", "tree_wind_tree"], 60, 0.16, [[262, 82, 22], [340, 104, 20], [352, 48, 22], [296, 100, 20]]],
	[["tree_giant_toadstool", "tree_pale_toadstools", "tree_hung_tree"], 44, 0.17, [[396, 344, 26], [486, 346, 26], [404, 300, 16], [480, 296, 20]]],
	[["tree_crystals", "tree_crystals_violet"], 24, 0.15, [[446, 206, 20], [400, 164, 14], [470, 142, 14]]],
	[["tree_burnt", "rock_obsidian", "tree_smoker"], 30, 0.15, [[540, 214, 18], [594, 220, 18], [534, 128, 14], [616, 176, 10]]],
	[["rock_boiler_tank", "rock_crates", "tree_valve_stack"], 20, 0.13, [[450, 36, 22], [540, 90, 14], [470, 84, 14]]],
]
## Pools of acid in the marsh, as [x, y, how far].
const POOLS := [[462, 336, 15], [410, 318, 8], [474, 358, 9], [430, 292, 7]]

## Where the lorry is, in pixels.
var lorry := Vector2.ZERO:
	set(value):
		lorry = value
		_place_lorry()

var _areas := {}
var _roads := {}
var _lie: PackedByteArray
var _across := 0
var _down := 0
var _van := Node3D.new()
var _wheels: Model
var _signs := Node3D.new()
var _network := MeshInstance3D.new()
var _road := PackedVector2Array()
var _gone := 0.0           ## Tiles along the road.
var _pace := 0.0
var _heading := Vector2(1, 0.4)
var _flags: Array[Model] = []


func _init() -> void:
	var lie: Image = load("res://land/country_lie.png").get_image()
	if lie.is_compressed():
		lie.decompress()
	lie.convert(Image.FORMAT_RGB8)
	_lie = lie.get_data()
	_across = lie.get_width()
	_down = lie.get_height()
	_lay_land()
	_stand_up()
	add_child(_network)
	add_child(_signs)
	add_child(_van)
	_wheels = Model.make("prop_map_lorry", Coats.on)
	if _wheels != null:
		_van.add_child(_wheels)


# ---- The land ----

func _dot(x: int, y: int) -> float:
	var at := (y * _across + x) * 3
	return (_lie[at] + _lie[at + 1] / 256.0 - SEA) * STEP


## How high it is at a place on the slab.
func lie(p: Vector2) -> float:
	var at := (p / Vector2(SIZE) * PIXELS / EACH).clamp(Vector2.ZERO, Vector2(_across - 1.001, _down - 1.001))
	var i := Vector2i(at)
	var f := at - Vector2(i)
	return lerpf(lerpf(_dot(i.x, i.y), _dot(i.x + 1, i.y), f.x), lerpf(_dot(i.x, i.y + 1), _dot(i.x + 1, i.y + 1), f.x), f.y)


## From pixels to a place on the slab, and to one in the world.
static func on_slab(pixel: Vector2) -> Vector2:
	return pixel / PIXELS * Vector2(SIZE)


func spot(pixel: Vector2, up := 0.0) -> Vector3:
	var p := on_slab(pixel)
	return Compass.at(p, maxf(lie(p), 0.0) + up)


func _lay_land() -> void:
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://app/map/country.gdshader")
	paint.set_shader_parameter("size", Vector2(SIZE))
	paint.set_shader_parameter("paint", load("res://land/country.png"))
	for each: String in ["grain", "cliff"]:
		paint.set_shader_parameter(each, load("res://land/%s.png" % each))
	_show(Land.skin(SIZE, lie), paint, true)

	var rim := Land.RIM
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(SIZE) + Vector2.ONE * rim * 2
	sheet.center_offset = Compass.at(Vector2(SIZE) / 2)
	_show(sheet, _water({"small": 2.6, "murk": 7.0, "shallow": Color("4fb0ac"), "deep": Color("0f4a62")}))
	for pool: Array in POOLS:
		var round := CylinderMesh.new()
		round.top_radius = pool[2] / PIXELS.x * SIZE.x
		round.bottom_radius = round.top_radius
		round.height = 0.012
		var at := spot(Vector2(pool[0], pool[1]), 0.02)
		var acid := StandardMaterial3D.new()
		acid.albedo_color = Color("9ac82c")
		acid.emission_enabled = true
		acid.emission = Color("86b81e")
		acid.emission_energy_multiplier = 0.7
		acid.roughness = 0.2
		var shown := _show(round, acid)
		shown.position = at
		shown.scale = Vector3(1, 1, 0.72)

	var cut := Cut.new()
	add_child(cut)
	cut.build(SIZE, 4, {}, func(cell: Vector2i) -> int: return 3 if lie(Vector2(cell) + Vector2(0.5, 0.5)) < -0.05 else 0, lie)


func _water(values: Dictionary) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	made.shader = preload("res://app/battle/land/water.gdshader")
	made.set_shader_parameter("ripples", preload("res://land/ripples.png"))
	# Nothing's ever marked on it.
	made.set_shader_parameter("map_size", Vector2.ZERO)
	Biome.paint(made, values)
	return made


func _show(mesh: Mesh, paint: Material, shadows := false) -> MeshInstance3D:
	var made := MeshInstance3D.new()
	made.mesh = mesh
	made.material_override = paint
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(made)
	return made


# ---- What stands on it ----

func _stand_up() -> void:
	for each: Array in SIGHTS:
		var made := Model.make("prop_" + each[0], Paints.SCENERY)
		if made == null:
			continue
		made.position = spot(Vector2(each[1], each[2]), -0.03)
		made.rotation.y = each[4] * PI / 2
		made.scale = Vector3.ONE * each[3]
		add_child(made)
	var line: Array[Transform3D] = []
	for at: Vector2 in PYLONS:
		var made := Model.make("prop_map_pylon", Paints.SCENERY)
		if made != null:
			made.position = spot(at)
			made.rotation.y = 0.2
			made.scale = Vector3.ONE * 0.8
			add_child(made)
			line.append(made.transform)
	_string(line)
	_plant()


## Wires between the pylons, which sag. `line` is where each of them stands.
func _string(line: Array[Transform3D]) -> void:
	if line.size() < 2:
		return
	var pen := SurfaceTool.new()
	pen.begin(Mesh.PRIMITIVE_LINES)
	for i in line.size() - 1:
		for arm: Vector3 in WIRES:
			var from := line[i] * arm
			var to := line[i + 1] * arm
			for n in 8:
				for t: float in [n / 8.0, (n + 1) / 8.0]:
					pen.add_vertex(from.lerp(to, t) + Vector3(0, -0.4 * t * (1 - t), 0))
	var ink := StandardMaterial3D.new()
	ink.albedo_color = Color("1c1c20")
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_show(pen.commit(), ink)


## Woods, in one go for each kind of tree. None of them stands on a road or in the sea.
func _plant() -> void:
	var luck := RandomNumberGenerator.new()
	luck.seed = 5
	var ways: Array[Vector2] = []
	for name: String in WAYS:
		for i: int in WAYS[name].size() - 1:
			for t in 6:
				ways.append((WAYS[name][i] as Vector2).lerp(WAYS[name][i + 1], t / 6.0))
	for wood: Array in WOODS:
		var kinds := {}
		var whole := 0.0
		for each: Array in wood[3]:
			whole += each[2] * each[2]
		for each: Array in wood[3]:
			for i in ceili(wood[1] * each[2] * each[2] / whole):
				var at: Vector2 = Vector2(each[0], each[1]) + Vector2.from_angle(luck.randf() * TAU) * sqrt(luck.randf()) * each[2]
				var size := luck.randf_range(0.8, 1.25)
				var turn := luck.randf() * TAU
				var name: String = wood[0][luck.randi() % wood[0].size()]
				if not Rect2(Vector2.ZERO, PIXELS).grow(-3).has_point(at) or lie(on_slab(at)) < 0.02 or ways.any(func(w: Vector2) -> bool: return w.distance_to(at) < 9.0):
					continue
				kinds.get_or_add(name, [] as Array[Transform3D]).append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size * wood[2]), spot(at, -0.01)))
		for name: String in kinds:
			var many := Growth.scatter("prop_" + name, kinds[name], self)
			if many == null:
				continue
			var shown := get_child(-1) as MultiMeshInstance3D
			shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			# Most of them were made to be seen from close by, and here they're tiny.
			shown.lod_bias = 0.12


# ---- Roads and flags ----

func show_roads(areas: Dictionary, roads: Dictionary) -> void:
	_areas = areas
	_roads = roads
	var pen := SurfaceTool.new()
	pen.begin(Mesh.PRIMITIVE_TRIANGLES)
	for to: String in areas:
		for from: String in areas[to].from:
			var open: bool = roads[to].open and roads[from].open
			var points := way(from, to)
			_strip(pen, points, ROAD + 0.022, 0.022, Color("3c342a"))
			_strip(pen, points, ROAD, 0.03, Color("e2cf9c") if open else Color("8a7c66"), 0.0 if open else 0.14)
	var paint := StandardMaterial3D.new()
	paint.vertex_color_use_as_albedo = true
	paint.vertex_color_is_srgb = true
	paint.roughness = 0.9
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	_network.mesh = pen.commit()
	_network.material_override = paint
	_network.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_put_flags()


## A ribbon over the land, or a row of dashes that are `gaps` apart.
func _strip(pen: SurfaceTool, pixels: PackedVector2Array, wide: float, up: float, colour: Color, gaps := 0.0) -> void:
	var along := 0.0
	for i in pixels.size() - 1:
		var a := on_slab(pixels[i])
		var b := on_slab(pixels[i + 1])
		along += a.distance_to(b)
		if gaps > 0.0 and fposmod(along, gaps * 2) > gaps:
			continue
		var before := on_slab(pixels[maxi(i - 1, 0)])
		var after := on_slab(pixels[mini(i + 2, pixels.size() - 1)])
		var from := (b - before).normalized().orthogonal() * wide
		var to := (after - a).normalized().orthogonal() * wide
		var corners: Array[Vector3] = []
		for p: Vector2 in [a - from, a + from, b - to, b + to]:
			# Clear of any lump on either side of it.
			corners.append(Compass.at(p, maxf(maxf(lie(p), lie(p.lerp((a + b) / 2, 0.5))), maxf(lie((a + b) / 2), 0.0)) + up))
		for n: int in [0, 1, 2, 1, 3, 2]:
			pen.set_color(colour)
			pen.set_normal(Vector3.UP)
			pen.add_vertex(corners[n])


func _put_flags() -> void:
	_flags.clear()
	for child in _signs.get_children():
		child.queue_free()
	for id: String in _areas:
		var road: Dictionary = _roads[id]
		var made := Model.make("prop_map_barrier" if not road.open else ("prop_map_flag" if road.cleared > 0 else "prop_map_skull"), Paints.SCENERY)
		if made == null:
			continue
		made.position = spot(Vector2(_areas[id].at) + Vector2(11, -8))
		made.rotation.y = -PI / 3
		made.scale = Vector3.ONE * 1.15
		_signs.add_child(made)
		_flags.append(made)


# ---- The lorry ----

## Takes the lorry along the roads between these areas, `pace` tiles a second, and comes back when
## it's there.
func drive(route: Array[String], pace: float) -> void:
	_road = PackedVector2Array([lorry])
	for i in range(1, route.size()):
		_road.append_array(way(route[i - 1], route[i]).slice(1))
	_gone = 0.0
	_pace = pace
	if Motion.off():
		arrive()
	while not _road.is_empty():
		await get_tree().process_frame
		if not is_inside_tree():
			return


## Puts it straight at the end of its road.
func arrive() -> void:
	if not _road.is_empty():
		_heading = _road[-1] - _road[-2]
		lorry = _road[-1]
		_road = PackedVector2Array()


static var _ways := {}

## The road from one area to the next, whichever way round, as places close together.
func way(from: String, to: String) -> PackedVector2Array:
	var key := "%s>%s" % [from, to]
	if not _ways.has(key):
		var between: Array = WAYS.get(key, [])
		if between.is_empty():
			between = WAYS.get("%s>%s" % [to, from], []).duplicate()
			between.reverse()
		var stops: Array = [Vector2(_areas[from].at)] + between + [Vector2(_areas[to].at)]
		var bent := Curve2D.new()
		for i in stops.size():
			var lean: Vector2 = (stops[mini(i + 1, stops.size() - 1)] - stops[maxi(i - 1, 0)]) / 6.0
			bent.add_point(stops[i], -lean, lean)
		bent.bake_interval = 4.0
		_ways[key] = bent.get_baked_points()
		var last: PackedVector2Array = _ways[key]
		last[-1] = Vector2(_areas[to].at)
		_ways[key] = last
	return _ways[key]


func _place_lorry() -> void:
	var p := on_slab(lorry)
	_van.position = Compass.at(p, maxf(lie(p), 0.0) + 0.02)
	var ahead := Vector2(_heading.x, _heading.y).normalized() * 0.12
	var pitch := atan2(maxf(lie(p + ahead), 0.0) - maxf(lie(p - ahead), 0.0), ahead.length() * 2)
	_van.basis = Basis(Vector3.UP, -_heading.angle()) * Basis(Vector3(0, 0, 1), pitch)


func _process(delta: float) -> void:
	var rolled := 0.0
	if not _road.is_empty():
		var before := int(_gone / 0.5)
		rolled = delta * _pace * maxf(Motion.speed, 0.01)
		_gone += rolled
		if int(_gone / 0.5) != before:
			SoundBox.cue("step_wheels", {"loud": 0.6, "long": 0.5})
		var left := _gone
		var there := true
		for i in range(1, _road.size()):
			var long := on_slab(_road[i - 1]).distance_to(on_slab(_road[i]))
			if left <= long:
				var new := (_road[i] - _road[i - 1]).normalized()
				_heading = _heading.normalized().slerp(new, 1.0 - exp(-delta * 9.0)) if _heading.dot(new) > -0.98 * _heading.length() else new
				lorry = _road[i - 1].lerp(_road[i], left / maxf(long, 0.0001))
				there = false
				break
			left -= long
		if there:
			arrive()
	if _wheels != null:
		_wheels.go(rolled / _wheels.scale.x, false, delta)
	if Motion.idles():
		for each in _flags:
			each.go(0.0, false, delta)
