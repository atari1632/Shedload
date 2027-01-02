class_name Model
extends Node3D
## One of the models in `res://models`, which Blender makes from the scripts in `models/`.
##
##     var cart := Model.make("foe_mortar_cart")
##     add_child(cart)
##     cart.go(0.02, 1.0, delta)          ## it has moved this far, and is walking
##     cart.joint("muzzle")               ## the node where its shots leave from, or null
##
## Its materials are only names, which `Paints` turns into the real ones. What moves by itself
## says how in the notes it came with: see docs/making-models.md.

## Blender's axes in the world.
const AXES := {"x": Vector3.RIGHT, "y": Vector3.FORWARD, "z": Vector3.UP}

## How everything is until it's shaded.
const AS_MADE := {"tint": Color(1, 1, 1, 0), "burnt": 0.0, "fade": 1.0}

static var _files := {}
static var _painted := {}
## The meshes that have been painted without copying them.
static var _bare := {}
## Those being loaded in the background.
static var _coming := {}
static var _land: Array[String] = []
## Those to load one at a time, where nothing can be done in the background.
static var _waiting: Array[String] = []
static var _kept: Array[Resource] = []

var named := ""
## Every mesh in it.
var meshes: Array[MeshInstance3D] = []
## The box round it, from its own middle, standing still.
var box := AABB()

## What's mixed into it in a browser, leaving out whatever is as usual.
var _shaded := {}
var _joints := {}
var _movers: Array[Dictionary] = []
var _steps := 0.0
var _time := randf() * 20.0
var _stride := 0.0


## foe_mite is in foe/mite.glb.
static func file(name: String) -> String:
	return "res://models/%s/%s.glb" % [name.get_slice("_", 0), name.substr(name.find("_") + 1)]


static func has(name: String) -> bool:
	return ResourceLoader.exists(file(name))


## Starts loading everything a battle might need, in the background, so that one opens quickly.
## A browser has no background to do it in, so there `warm_one` has to be called every frame.
static func warm() -> void:
	for folder: String in ["prop", "foe"]:
		for each in DirAccess.get_files_at("res://models/" + folder):
			var name := "%s_%s" % [folder, each.trim_suffix(".import").trim_suffix(".glb")]
			if each.ends_with(".glb.import") and not _files.has(name) and not _coming.has(name):
				if OS.has_feature("nothreads"):
					_waiting.append(file(name))
				elif ResourceLoader.load_threaded_request(file(name)) == OK:
					_coming[name] = true
	if _land.is_empty():
		_warm_land()


## The pictures of the land come the same way.
static func _warm_land() -> void:
	for each in DirAccess.get_files_at("res://land"):
		var path := "res://land/" + each.trim_suffix(".import")
		if each.ends_with(".png.import"):
			if OS.has_feature("nothreads"):
				_waiting.append(path)
			elif ResourceLoader.load_threaded_request(path) == OK:
				_land.append(path)


## Loads the next one of those that are waiting. False if none are.
static func warm_one() -> bool:
	if _waiting.is_empty():
		return false
	# Once it's loaded and kept, loading it again costs nothing.
	_kept.append(load(_waiting.pop_back()))
	return true


static func warming() -> bool:
	return not _waiting.is_empty()


static func _load(name: String) -> PackedScene:
	if _coming.erase(name):
		return ResourceLoader.load_threaded_get(file(name))
	return load(file(name)) if has(name) else null


static func forget() -> void:
	for path: String in _coming.keys().map(file) + _land:
		ResourceLoader.load_threaded_get(path)
	_coming.clear()
	_files.clear()
	_painted.clear()
	_bare.clear()
	_land.clear()
	_waiting.clear()
	_kept.clear()


## One of them, or null if nobody has made it.
static func make(name: String, livery := "") -> Model:
	if not _files.has(name):
		_files[name] = _load(name)
	if _files[name] == null:
		return null
	var made := Model.new()
	made.named = name
	made.add_child((_files[name] as PackedScene).instantiate())
	made._read(made, Transform3D.IDENTITY, livery, true)
	return made


## Where a stand-in's joints are.
const PLAIN := {
	"chassis": [Vector3(0.6, 0.5, 0.6), Vector3(0, 0.25, 0), {"top": Vector3(0, 0.5, 0)}],
	"body": [Vector3(0.5, 0.4, 0.44), Vector3(0, 0.2, 0), {"shoulder_left": Vector3(0, 0.19, -0.235), "shoulder_right": Vector3(0, 0.19, 0.235), "roof": Vector3(0, 0.4, 0)}],
	"arm": [Vector3(0.5, 0.16, 0.16), Vector3(0.1, -0.1, 0.155), {"muzzle": Vector3(0.36, -0.1, 0.155), "bolt": Vector3(0, -0.18, 0.155)}],
	"foe": [Vector3(0.6, 0.6, 0.6), Vector3(0, 0.3, 0), {"muzzle": Vector3(0.32, 0.4, 0)}],
}

## A plain box for a part or an enemy that nobody has made yet, so that new content can be
## played straight away. Null for anything smaller.
static func stand_in(name: String, livery := "") -> Model:
	var how: Array = PLAIN.get(name.get_slice("_", 0), [])
	if how.is_empty():
		return null
	var made := Model.new()
	made.named = name
	var block := MeshInstance3D.new()
	var shape := BoxMesh.new()
	shape.size = how[0]
	block.mesh = ArrayMesh.new()
	var arrays := shape.get_mesh_arrays()
	var shades := PackedColorArray()
	shades.resize(arrays[Mesh.ARRAY_VERTEX].size())
	shades.fill(Color(1, 0, 0.5))
	arrays[Mesh.ARRAY_COLOR] = shades
	(block.mesh as ArrayMesh).add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	block.mesh.surface_set_material(0, Paints.of("paint", livery))
	block.position = how[1]
	made.add_child(block)
	made.meshes.append(block)
	made.box = AABB(how[1] - how[0] / 2, how[0])
	for joint: String in how[2]:
		var node := Node3D.new()
		node.position = how[2][joint]
		made.add_child(node)
		made._joints[joint] = node
	return made


## Only its mesh, painted, for drawing a great many of them. For models that are all one part.
static func mesh(name: String, livery := Paints.SCENERY) -> Mesh:
	var whole := make(name, livery)
	if whole == null or whole.meshes.is_empty():
		return null
	var found := whole.meshes[0].mesh
	whole.free()
	return found


static func _paint(bare: Mesh, livery: String) -> Mesh:
	var key := [bare, livery]
	if not _painted.has(key):
		# A copy is slow to make, and most things only ever have one livery.
		var made: Mesh = bare
		if _bare.has(bare):
			made = bare.duplicate()
		_bare[bare] = true
		for i in made.get_surface_count():
			var was := made.surface_get_material(i)
			made.surface_set_material(i, Paints.of(was.resource_name if was != null else "steel", livery))
		_painted[key] = made
	return _painted[key]


func _read(node: Node, from: Transform3D, livery: String, top := false) -> void:
	var here := from
	if node is Node3D and not top:
		here = from * node.transform
		var extras: Dictionary = node.get_meta("extras", {})
		if extras.has("moves"):
			_movers.append(_mover(node, JSON.parse_string(extras.moves)))
		if node.name.begins_with("joint_"):
			_joints[node.name.trim_prefix("joint_")] = node
	if node is MeshInstance3D:
		node.mesh = _paint(node.mesh, livery)
		meshes.append(node)
		var around: AABB = here * node.mesh.get_aabb()
		box = around if box.size == Vector3.ZERO else box.merge(around)
	for child in node.get_children():
		_read(child, here, livery)


func _mover(node: Node3D, moves: Dictionary) -> Dictionary:
	if moves.has("belt"):
		node.visible = moves.belt[0] == 0
	return {"node": node, "at": node.position, "turned": node.basis, "how": moves}


## Where something joins on, or null.
func joint(name: String) -> Node3D:
	return _joints.get(name)



## How many times something with legs steps in one tile.
const STEPS := 0.72

## Moves everything that moves. `far` is how many tiles it went, and `walking` is whether
## it's stepping along, and not being shoved.
func go(far: float, walking: bool, delta: float) -> void:
	_time += delta
	_steps += far
	_stride = move_toward(_stride, 1.0 if walking else 0.0, delta * 7.0)
	for m in _movers:
		var node: Node3D = m.node
		var how: Dictionary = m.how
		if how.has("belt"):
			# Four of them take turns, each a quarter of a link further on.
			node.visible = int(fposmod(_steps / how.belt[2], 1.0) * how.belt[1]) == int(how.belt[0])
			continue
		var turn: Basis = m.turned
		if how.has("rolls"):
			turn = turn * Basis(AXES.y, fposmod(_steps / how.rolls, TAU))
		if how.has("spins"):
			turn = turn * Basis(AXES[how.spins[0]], fposmod(_time * how.spins[1], 1.0) * TAU)
		if how.has("sways"):
			turn = turn * Basis(AXES[how.sways[0]], deg_to_rad(how.sways[1]) * sin(TAU * (_time / how.sways[2] + how.sways[3])))
		if how.has("swings") and _stride > 0.0:
			var t := _steps * STEPS
			for each: Array in how.swings:
				var wave := sin(TAU * (t + each[2]))
				if each[3] == "lift":
					wave = maxf(wave, 0.0)
				turn = turn * Basis(AXES[each[0]], deg_to_rad(each[1]) * wave * _stride)
		node.basis = turn
		if how.has("bobs"):
			# Down as the legs go apart, or both feet would leave the ground.
			node.position = m.at - Vector3(0, absf(sin(TAU * (_steps * STEPS + how.bobs[1]))) * how.bobs[0] * _stride, 0)


## Something that's mixed into all of it, or "burnt" for a wreck.
func shade(what: String, value: Variant) -> void:
	if Picture.plain():
		_shade_plainly(what, value)
		return
	for each in meshes:
		each.set_instance_shader_parameter(what, value)


## The same where a mesh can't have values of its own, in steps too small to notice.
func _shade_plainly(what: String, value: Variant) -> void:
	var how := _shaded.duplicate()
	if value is Color:
		value.a = snappedf(value.a, 0.1)
		how[what] = value
	else:
		how[what] = snappedf(value, 0.1)
	if how[what] == AS_MADE[what] or (value is Color and value.a == 0.0):
		how.erase(what)
	if how == _shaded:
		return
	_shaded = how
	for each in meshes:
		for i in each.mesh.get_surface_count():
			each.set_surface_override_material(i, null if how.is_empty() else Paints.shaded(each.mesh.surface_get_material(i), how))


## Draws all of it in one material instead of its own, or puts its own back with null.
func cover(with: Material) -> void:
	for each in meshes:
		each.material_override = with
		each.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if with == null else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
