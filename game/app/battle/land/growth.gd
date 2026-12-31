class_name Growth
extends Node3D
## What grows and lies about on the land: trees, scrub and ruins where the rules have them, and
## grass and flowers for show.
##
##     growth.build(field, land)
##     growth.change(field)              ## something was felled or crushed
##     growth.clear_view([cell], way)    ## what stands between these tiles and the viewer fades

## What was left behind is shown smaller than it was made, or it would look like something to pick up.
const SMALLER := {"shell_cases": 0.42, "bones": 0.6, "mushrooms": 0.8}
## The grass is in patches this many tiles across, so that what's out of sight costs nothing.
const PATCH := 5
## How see-through something in the way is.
const FADED := 0.3
## The tree that years of wind have bent, and which way: the way the rain goes in `Weather`.
const BENT := "prop_tree_wind_tree"
const WIND := -2.82

## What loose stones are made of, or null for what they came with.
var stone: Material

var _land: Land
var _look := {}
var _standing := {}       ## Tile to the node of its tree, scrub or ruin.
var _was := {}            ## Tile to what the rules had there.
## Trees that could be in the way: {node, at, fade, to}.
var _tall: Array[Dictionary] = []
var _salt := 0
## The grass, which there can be less of.
var _grass: Array[MultiMesh] = []


func build(field: Field, land: Land) -> void:
	_land = land
	for child in get_children():
		child.queue_free()
		remove_child(child)
	_standing.clear()
	_was.clear()
	_tall.clear()
	_grass.clear()
	_salt = field.salt() % 1000
	_look = Biome.of(field.biome)
	stone = null
	if _look.has("stone"):
		var grit := StandardMaterial3D.new()
		grit.albedo_color = _look.stone
		grit.roughness = 0.95
		stone = grit
	for y in field.size_in_tiles.y:
		for x in field.size_in_tiles.x:
			_was[Vector2i(x, y)] = field.feature(Vector2i(x, y))
			_plant(field, Vector2i(x, y))
	_sow(field)
	thin_out()


func _ready() -> void:
	if Picture.now != null:
		Picture.now.suited.connect(thin_out)


## Shows only as much of the grass as the picture allows.
func thin_out() -> void:
	for many in _grass:
		many.visible_instance_count = ceili(many.instance_count * float(Picture.what("grass")))


func _luck(cell: Vector2i, which: int) -> float:
	return Compass.luck(cell + Vector2i(_salt, 0), which)


func _pick(from: Array, cell: Vector2i, which: int) -> String:
	return "prop_" + from[int(_luck(cell, which) * from.size())]


func _put(name: String, at: Vector2, turn: float, size := 1.0, sink := 0.0) -> Model:
	var made := Model.make(name, Paints.SCENERY)
	if made == null:
		return null
	made.position = Compass.at(at, _land.lie(at) - sink)
	made.rotation.y = turn
	made.scale = Vector3.ONE * size
	add_child(made)
	return made


# ---- On the map ----

func _plant(field: Field, cell: Vector2i) -> void:
	var middle := Vector2(cell) + Vector2(0.5, 0.5)
	var made: Model = null
	match field.feature(cell):
		1: made = _put(_pick(_look.scrub, cell, 2), middle, _luck(cell, 3) * TAU, 0.95 + _luck(cell, 4) * 0.2)
		2:
			var tree := _pick(_look.trees, cell, 2)
			var turn := _luck(cell, 3) * TAU
			if tree == BENT:
				turn = WIND + (_luck(cell, 3) - 0.5) * 0.5
			made = _put(tree, middle, turn, 0.9 + _luck(cell, 4) * 0.22)
		3: made = _put(_pick(_look.walls, cell, 2), middle, int(_luck(cell, 3) * 4) * PI / 2)
	if made != null:
		_standing[cell] = made
		if field.feature(cell) != 1:
			_tall.append({"node": made, "at": middle, "fade": 1.0, "to": 1.0})


## Puts right whatever has changed: a tree falls over, and scrub is trodden flat.
func change(field: Field) -> void:
	for cell: Vector2i in _was:
		var now := field.feature(cell)
		if now == _was[cell]:
			continue
		var before: int = _was[cell]
		_was[cell] = now
		var old: Model = _standing.get(cell)
		_standing.erase(cell)
		_tall = _tall.filter(func(t: Dictionary) -> bool: return t.node != old)
		if old != null:
			_fell(old, before == 2)
		_plant(field, cell)


func _fell(old: Model, tree: bool) -> void:
	if Motion.off() or not is_inside_tree():
		old.queue_free()
		return
	var fall := old.create_tween()
	if tree:
		var way := old.basis.inverse() * Vector3(1, 0, 0.4).normalized()
		var upright := old.basis
		fall.tween_method(func(t: float) -> void: old.basis = upright * Basis(way.cross(Vector3.UP).normalized(), -t * 1.45), 0.0, 1.0, Motion.time(0.55)).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
		fall.tween_property(old, "position:y", old.position.y - 0.7, Motion.time(0.9)).set_delay(Motion.time(0.4))
	else:
		fall.tween_property(old, "scale:y", 0.06, Motion.time(0.16))
		fall.tween_property(old, "position:y", old.position.y - 0.1, Motion.time(0.6))
	fall.tween_callback(old.queue_free)


## Trees between any of these tiles and the viewer turn see-through. `way` points at the viewer.
func clear_view(cells: Array, way: Vector2) -> void:
	var side := way.orthogonal()
	for each in _tall:
		each.to = 1.0
		for cell: Vector2i in cells:
			var apart: Vector2 = each.at - Vector2(cell) - Vector2(0.5, 0.5)
			var towards := apart.dot(way)
			if towards > 0.25 and towards < 2.3 and absf(apart.dot(side)) < 0.95:
				each.to = FADED
				break


func _process(delta: float) -> void:
	for each in _tall:
		if each.fade != each.to:
			each.fade = move_toward(each.fade, each.to, delta * 5.0) if not Motion.off() else each.to
			(each.node as Model).shade("fade", each.fade)


# ---- For show ----

## Puts a great many of one small thing in `into`, all in one go.
static func scatter(name: String, places: Array[Transform3D], into: Node3D, material: Material = null) -> MultiMesh:
	var mesh := Model.mesh(name)
	if mesh == null or places.is_empty():
		return null
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = mesh
	many.instance_count = places.size()
	for i in places.size():
		many.set_instance_transform(i, places[i])
	var shown := MultiMeshInstance3D.new()
	shown.multimesh = many
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shown.material_override = material
	into.add_child(shown)
	return many


func _lying(at: Vector2, cell: Vector2i, which: int, size: float) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, _luck(cell, which) * TAU).scaled(Vector3.ONE * size), Compass.at(at, _land.lie(at) - 0.01))


func _sow(field: Field) -> void:
	var blades := ShaderMaterial.new()
	blades.shader = preload("res://app/battle/land/blades.gdshader")
	blades.set_shader_parameter("grain", preload("res://land/grain.png"))
	var three: Array = _look.get("blades", [])
	for i in three.size():
		blades.set_shader_parameter(["green", "green_dry", "green_high"][i], three[i])
	var sown := {}
	for y in field.size_in_tiles.y:
		for x in field.size_in_tiles.x:
			var cell := Vector2i(x, y)
			var ground := _land.kind(cell)
			if field.feature(cell) == 3:
				continue
			for i: int in _look.tufts[ground]:
				# Those on a road or in mud keep to the sides.
				var at := Vector2(_luck(cell, 100 + i), _luck(cell, 130 + i))
				if ground != 0:
					at.x = 0.04 if at.x < 0.5 else 0.96
				at += Vector2(cell)
				if _land.steep(at):
					continue
				sown.get_or_add("tuft_%s@%s" % [["a", "b", "c"][i % 3], cell / PATCH], [] as Array[Transform3D]).append(_lying(at, cell, 160 + i, 0.6 + _luck(cell, 190 + i) * 0.7))
			_trifles(sown, cell, ground, field.feature(cell) != 0)
			_rubble(sown, cell)
	for name: String in sown:
		if name.contains("@"):
			# In no order, so that any number of them is spread evenly.
			var places: Array[Transform3D] = sown[name]
			places.sort_custom(func(a: Transform3D, b: Transform3D) -> bool: return a.basis.x.x < b.basis.x.x)
			_grass.append(scatter("prop_" + name.get_slice("@", 0), places, self, blades))
		else:
			scatter("prop_" + name, sown[name], self, stone if name == "stone" else null)


## Stones along the foot of a ledge.
func _rubble(sown: Dictionary, cell: Vector2i) -> void:
	if _land.top_of(cell) != 0.0:
		return
	for way in 4:
		if _land.top_of(cell + Compass.ahead(way)) != 1.0:
			continue
		var step := Vector2(Compass.ahead(way))
		for i in 4:
			if _luck(cell, 320 + way * 8 + i) < 0.62:
				var at := Vector2(cell) + Vector2(0.5, 0.5) + step * (0.36 + _luck(cell, 360 + way * 8 + i) * 0.07) + step.orthogonal() * ((i + _luck(cell, 400 + way * 8 + i)) / 4.0 - 0.5)
				var size := 0.13 + _luck(cell, 440 + way * 8 + i) * 0.17
				sown.get_or_add("stone", [] as Array[Transform3D]).append(Transform3D(Basis(Vector3.UP, _luck(cell, 480 + i) * TAU).scaled(Vector3.ONE * size), Compass.at(at, _land.lie(at) - 0.02)))


## Flowers, shells and things that were left behind.
func _trifles(sown: Dictionary, cell: Vector2i, ground: int, full: bool) -> void:
	if ground == 3:
		_by_the_water(sown, cell)
	if full:
		return
	var some := _luck(cell, 220)
	for each: Array in _look.trifles:
		if each[0] != ground:
			continue
		some -= each[1]
		if some >= 0.0:
			continue
		for i: int in each[2]:
			var at := Vector2(cell) + Vector2(0.15 + _luck(cell, 250 + i) * 0.7, 0.15 + _luck(cell, 260 + i) * 0.7)
			if not _land.steep(at):
				sown.get_or_add(each[3], [] as Array[Transform3D]).append(_lying(at, cell, 270 + i, (0.8 + _luck(cell, 280 + i) * 0.4) * SMALLER.get(each[3], 1.0)))
		return


func _by_the_water(sown: Dictionary, cell: Vector2i) -> void:
	if _look.shore != "":
		for way in 4:
			if _land.kind(cell + Compass.ahead(way)) != 3 and _luck(cell, 225 + way) < 0.55:
				var step := Vector2(Compass.ahead(way))
				var at := Vector2(cell) + Vector2(0.5, 0.5) + step * 0.4 + step.orthogonal() * (_luck(cell, 230 + way) - 0.5) * 0.7
				if _land.lie(at) < 0.0:
					sown.get_or_add(_look.shore, [] as Array[Transform3D]).append(_lying(at, cell, 235 + way, 0.8 + _luck(cell, 240) * 0.4))
	var some := _luck(cell, 220)
	if _look.afloat != "" and some < 0.3:
		var afloat := _lying(Vector2(cell) + Vector2(0.3 + some, 0.35 + _luck(cell, 241) * 0.3), cell, 242, 0.9)
		afloat.origin.y = Compass.WET + 0.004
		sown.get_or_add(_look.afloat, [] as Array[Transform3D]).append(afloat)
