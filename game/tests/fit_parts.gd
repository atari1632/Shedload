extends SceneTree
## Looks at every model, and puts every part with every other that it goes on:
##
##     <godot> --headless --path game --script res://tests/fit_parts.gd [-- all]
##
## Every chassis, body, weapon, enemy and component needs a model with the right joints, in
## colours that are in the palette, and no bigger than its tile. Every component and sign
## needs a picture. And wherever two parts join, both have to have something solid there,
## so that no gap can show.

## How near a joint something solid has to be, in tiles.
const NEAR := 0.075
## Enemies that are mechs, put together from the same parts as yours.
const MECHS := ["rival", "warden"]
## The kinds of place whose components show on a weapon.
const ENDS := ["barrel", "lens", "nozzle", "head"]
const SIGNS := ["bins", "blueprint", "core", "ground_acid", "fx_foam", "fx_mark", "fx_shock", "kind_ballistic", "kind_chemical", "kind_energy", "kind_explosive", "lathe", "scrap", "ui_tag", "ui_weld"]
const PROPS := ["prop_cache", "prop_heading", "prop_mine", "prop_tuft_a", "prop_tuft_b", "prop_tuft_c", "mount_roof", "foe_mound"]
## The most each may measure, along and across, and up.
const LARGEST := {"chassis": Vector2(1.05, 0.8), "body": Vector2(0.95, 0.85), "arm": Vector2(1.0, 0.8), "foe": Vector2(1.12, 1.6), "piece": Vector2(1.3, 1.3)}
## A boss may stick out of its tile, but not so far that it's in the next one's middle.
const BOSS := Vector2(1.55, 1.6)

## What doesn't stand on the ground: most of them fly, and one has sunk into it.
const FLOATS := ["foe_repair_drone", "foe_depth_charge", "foe_cave_moth", "foe_ember_bat", "foe_gasbag", "foe_gull", "foe_inspector", "foe_jellyfish", "foe_phoenix", "foe_storm_kite", "prop_far_mech"]

var _bosses: Array[String] = []
var _wrong: Array[String] = []
var _seen := {}           ## Model to {solid: its triangles, joints}.
var _joined := 0


func _initialize() -> void:
	var game := Game.new()
	if not game.load("res://content"):
		printerr(game.last_problem())
		quit(1)
		return
	Kit.fill(game.catalogue())
	game.stock_up()
	var roofs: Array[String] = []
	var bodies: Array[String] = []
	var bases: Array[String] = []
	for id in Kit.order:
		var part := Kit.one(id)
		_picture(id)
		match part.place:
			"chassis":
				if not bases.has("chassis_" + part.look):
					bases.append("chassis_" + part.look)
					_needs("chassis_" + part.look, ["top"])
			"body":
				bodies.append("body_" + part.look)
				_needs("body_" + part.look, ["shoulder_left", "shoulder_right"])
			"type": _needs("arm_" + id, ["bolt"])
			_:
				if Machine.model_of(id) == "":
					_wrong.append("%s has no model" % id)
				else:
					_look(Machine.model_of(id))
	for area: Dictionary in game.catalogue().areas:
		_bosses.append("foe_" + area.boss.get("id", ""))
		if not Biome.ALL.has(area.biome):
			_wrong.append("%s is in a biome that nobody has made: %s" % [area.name, area.biome])
	for file in DirAccess.get_files_at("res://content/enemies") + DirAccess.get_files_at("res://content/allies"):
		if not file.get_basename() in MECHS:
			_needs("foe_" + file.get_basename(), [])
	for id: String in PROPS:
		_look(id)
	# What each biome is planted with, and what stands on the world map.
	for biome: Dictionary in Biome.ALL.values():
		for name: String in biome.trees + biome.scrub + biome.walls + biome.trifles.map(func(t: Array) -> String: return t[3]):
			_look("prop_" + name)
	for sight: Array in Country.SIGHTS + Country.WOODS.map(func(w: Array) -> Array: return w[0]).reduce(func(a: Array, b: Array) -> Array: return a + b.map(func(n: String) -> Array: return [n]), []):
		_look("prop_" + sight[0])
	for name: String in ["map_pylon", "map_lorry", "map_flag", "map_barrier", "map_skull"]:
		_look("prop_" + name)
	for id: String in SIGNS:
		_picture(id)
	# Each part with each it can meet.
	for base in bases:
		_join(base, "top", bodies)
	for body in bodies:
		var arms: Array[String] = []
		arms.assign(Kit.order.filter(func(id: String) -> bool: return Kit.one(id).place == "type").map(func(id: String) -> String: return "arm_" + id))
		_join(body, "shoulder_right", arms)
		_join(body, "shoulder_left", arms)
		if _look(body).get("joints", {}).has("roof"):
			roofs.append(body)
			_join(body, "roof", ["mount_roof"])
	if roofs.is_empty():
		_wrong.append("no body takes a gun on its roof")
	_try_weapons(game)
	for name: String in Cut.BURIED + Cut.ROCKS + Cut.PIPES:
		if not Model.has("prop_" + name):
			_wrong.append("there's no %s to bury" % name)
	print("Looked at %d models, and joined %d pairs of them." % [_seen.size(), _joined])
	for each in _wrong.slice(0, 25 if not OS.get_cmdline_user_args().has("all") else _wrong.size()):
		print("WRONG  ", each)
	quit(0 if _wrong.is_empty() and _joined > 0 else 1)


## Every type of weapon with every end and feed that the rules let go on it.
func _try_weapons(game: Game) -> void:
	for type in Kit.order:
		if Kit.one(type).place != "type":
			continue
		if not game.tinker(true, {"do": "fit", "part": "left", "piece": type}):
			_wrong.append("%s won't go on the bench" % type)
			continue
		var gun := _look("arm_" + type)
		if gun.is_empty():
			continue
		var fits := game.fits(true, "left")
		var ends := 0
		for id: String in fits:
			if fits[id] != "":
				continue
			var place: String = Kit.one(id).place
			var name := Machine.model_of(id, type)
			if place in ENDS:
				ends += 1
				if not name.begins_with("barrel_"):
					_wrong.append("%s has nothing to put on the end of %s" % [id, type])
				elif gun.joints.has("socket"):
					_join("arm_" + type, "socket", [name])
					_needs(name, ["muzzle"])
			elif place == "feed" and gun.joints.has("feed"):
				_join("arm_" + type, "feed", [name])
		if ends > 0 and not gun.joints.has("socket"):
			_wrong.append("arm_%s takes %d different ends, but has no socket" % [type, ends])
		if not gun.joints.has("socket") and not gun.joints.has("muzzle"):
			_wrong.append("arm_%s has nowhere for a shot to leave from" % type)


func _needs(name: String, joints: Array) -> void:
	var model := _look(name)
	for joint: String in joints:
		if not model.is_empty() and not model.joints.has(joint):
			_wrong.append("%s has no joint called %s" % [name, joint])


## Both have to have something solid where they join.
func _join(on: String, joint: String, parts: Array) -> void:
	var under := _look(on)
	if under.is_empty() or not under.joints.has(joint):
		return
	var at: Vector3 = under.joints[joint]
	if not under.near.has(joint):
		under.near[joint] = _gap(under.solid, at)
		if under.near[joint] > NEAR:
			_wrong.append("%s has nothing within %.2f of its %s" % [on, under.near[joint], joint])
	for part: String in parts:
		var over := _look(part)
		if over.is_empty():
			continue
		_joined += 1
		if not over.near.has(""):
			over.near[""] = _gap(over.solid, Vector3.ZERO)
			if over.near[""] > NEAR:
				_wrong.append("%s has nothing within %.2f of where it joins on" % [part, over.near[""]])


## The model, checked once: {solid, joints, near}, or {} if there isn't one.
func _look(name: String) -> Dictionary:
	if _seen.has(name):
		return _seen[name]
	_seen[name] = {}
	var model := Model.make(name)
	if model == null:
		_wrong.append("there's no model called %s" % name)
		return {}
	var solid := PackedVector3Array()
	for each in model.meshes:
		var at := Machine._up_to(each, model)
		for point in each.mesh.get_faces():
			solid.append(at * point)
		for i in each.mesh.get_surface_count():
			var bare := _bare(name, each.name)
			if bare != null and Paints.facts(bare.surface_get_material(i).resource_name).is_empty():
				_wrong.append("%s uses a colour called %s, which isn't in the palette" % [name, bare.surface_get_material(i).resource_name])
	var joints := {}
	for joint: String in model._joints:
		joints[joint] = Machine._up_to(model.joint(joint), model).origin
	for mover in model._movers:
		for what: String in mover.how:
			if not what in ["rolls", "spins", "swings", "bobs", "sways", "belt"]:
				_wrong.append("%s moves in a way nobody knows: %s" % [name, what])
	var kind := name.get_slice("_", 0)
	if LARGEST.has(kind):
		var most: Vector2 = BOSS if name in _bosses else LARGEST[kind]
		var size := model.box.size
		if maxf(size.x, size.z) > most.x or size.y > most.y:
			_wrong.append("%s is too big: %.2f long, %.2f wide and %.2f tall" % [name, size.x, size.z, size.y])
	# Scenery may be pressed into the ground a little, but nothing hangs over it.
	var low := model.box.position.y
	if kind in ["chassis", "foe", "prop"] and (low > 0.06 or low < (-0.1 if kind == "prop" else -0.06)) and name not in FLOATS:
		_wrong.append("%s stands at %.2f, not on the ground" % [name, low])
	_seen[name] = {"solid": solid, "joints": joints, "near": {}}
	model.free()
	return _seen[name]


## The mesh as it was made, with the names of its colours.
func _bare(model: String, part: String) -> Mesh:
	var scene: Node = (Model._files[model] as PackedScene).instantiate()
	var found := scene.find_child(part, true, false) as MeshInstance3D
	var mesh := found.mesh if found != null else null
	scene.free()
	return mesh


## How far it is from a point to the nearest triangle.
static func _gap(solid: PackedVector3Array, at: Vector3) -> float:
	var least := INF
	for i in range(0, solid.size(), 3):
		var a := solid[i]
		if a.distance_squared_to(at) > 0.6:
			continue
		var b := solid[i + 1]
		var c := solid[i + 2]
		var n := (b - a).cross(c - a)
		var long := n.length()
		if long < 0.0000001:
			continue
		n /= long
		var off := n.dot(at - a)
		if absf(off) >= least:
			continue
		var on := at - n * off
		if (b - a).cross(on - a).dot(n) >= 0 and (c - b).cross(on - b).dot(n) >= 0 and (a - c).cross(on - c).dot(n) >= 0:
			least = absf(off)
		else:
			for side: Array in [[a, b], [b, c], [c, a]]:
				least = minf(least, Geometry3D.get_closest_point_to_segment(at, side[0], side[1]).distance_to(at))
	return least


func _picture(name: String) -> void:
	if Thumb.icon(name) == null:
		_wrong.append("%s has no picture" % name)
