class_name Machine
extends Node3D
## A whole machine: an enemy, which is one model, or a mech, put together from the models of
## its parts wherever their joints are.
##
##     var mech := Machine.new()
##     add_child(mech)
##     mech.build({"kind": "mech", "rig": rig}, Coats.on)
##     mech.go(0.02, true, delta)            ## it walks
##     mech.muzzle("left")                   ## where that weapon's shots leave from, in the world
##
## An arm is up to three models: the gun, its barrel, nozzle, lens or head, and what feeds
## it. Arms are made as the right-hand one, and mirrored for the left. On the roof, a gun
## stands on a mount and leaves its shoulder off.

## Where an arm turns about, from its shoulder: the middle of its box.
const PIVOT := Vector3(0, 0, 0.155)
## The layer that only machines are on, for the lamp in `Daylight`.
const LAMPLIT := 2
const ARMS: Array[String] = ["left", "right", "roof"]

var models: Array[Model] = []
## The parts by the rules' names: "chassis", "body", "left", "right" and "roof". Each is a list
## of models. An enemy is all "body".
var slots := {}
## The box round it, standing still and facing along x.
var box := AABB()
## What it was built from. The same again changes nothing.
var made_of := ""

var _holds := {}          ## What turns each arm.
var _turns := {}          ## Where each arm is being turned to.
var _kicks := {}
var _droops := {}


## Something for the end of each type that takes a barrel, nozzle, lens or head, for showing it
## when it hasn't got one.
const ENDS := {
	"autocannon": "standard_barrel", "scattergun": "short_barrel", "rotary_gun": "rotary_cluster", "long_rifle": "long_barrel",
	"rail_driver": "siege_barrel", "grenade_thrower": "short_barrel", "acid_sprayer": "fan_nozzle", "flamethrower": "jet_nozzle",
	"foam_gun": "fogger", "laser": "plain_lens", "pulse_gun": "plain_lens", "howitzer": "siege_barrel",
}

static var _names := {}

## Which model a component is, or "" if nobody has made one. `type` is the weapon it's on, as a
## chainsaw has blades where a drill has bits.
static func model_of(id: String, type := "") -> String:
	var key := [id, type]
	if not _names.has(key):
		_names[key] = _find(id, type)
	return _names[key]


static func _find(id: String, type: String) -> String:
	var look: String = Kit.one(id).get("look", "")
	for name: String in ["barrel_%s_%s" % [type, id], "barrel_" + id, "feed_" + id, "arm_" + id, "chassis_" + look, "body_" + look, "piece_" + id]:
		if not name.ends_with("_") and Model.has(name):
			return name
	if type == "":
		for file in ResourceLoader.list_directory("res://models/barrel"):
			if file.ends_with("_%s.glb" % id):
				return "barrel_" + file.get_basename()
	return ""


## `unit` is as the rules give it, and only its `kind`, `hidden` and `rig` matter here.
func build(unit: Dictionary, livery := "") -> void:
	var rig: Dictionary = unit.rig
	var plan := str([unit.kind, unit.get("hidden", false), rig, livery])
	if plan == made_of:
		return
	made_of = plan
	for each in models:
		each.get_parent().remove_child(each)
		each.queue_free()
	for hold: Node3D in _holds.values():
		hold.queue_free()
	models.clear()
	slots.clear()
	_holds.clear()
	_turns.clear()
	_kicks.clear()
	_droops.clear()
	if rig.is_empty():
		_add("body", "foe_mound" if unit.get("hidden", false) else "foe_" + unit.kind, self, livery)
	else:
		_build_mech(rig, livery)
	box = AABB()
	for each in models:
		for mesh in each.meshes:
			mesh.layers |= LAMPLIT
		var from := _from_here(each)
		box = from * each.box if box.size == Vector3.ZERO else box.merge(from * each.box)


func _build_mech(rig: Dictionary, livery: String) -> void:
	var base := _add("chassis", "chassis_" + rig.chassis.look, self, livery)
	var body := _add("body", "body_" + rig.body.id, _joint(base, "top"), livery)
	for slot in ARMS:
		var weapon: Dictionary = rig.get(slot, {})
		if weapon.is_empty() or body == null:
			continue
		if slot == "roof":
			var mount := _add(slot, "mount_roof", _joint(body, "roof"), livery)
			arm(slot, weapon, _joint(mount, "top") if mount != null else _joint(body, "roof"), livery)
		else:
			arm(slot, weapon, _joint(body, "shoulder_" + slot), livery)


## Puts one weapon together on some node, with its shoulder there. The exploded drawing calls it
## by itself.
func arm(slot: String, weapon: Dictionary, on: Node3D, livery := "") -> void:
	var hold := Node3D.new()
	on.add_child(hold)
	_holds[slot] = hold
	var gun := _add(slot, "arm_" + weapon.id, hold, livery)
	if gun == null:
		return
	if slot == "roof":
		var bolt := gun.joint("bolt")
		if bolt != null:
			gun.position = -(_up_to(bolt, gun).origin)
		var shoulder := gun.find_child("shoulder", true, false) as Node3D
		if shoulder != null:
			shoulder.hide()
	else:
		var side := -1.0 if slot == "left" else 1.0
		hold.position = PIVOT * side
		hold.scale.z = side
		gun.position = -PIVOT
	for id: String in weapon.get("pieces", []):
		var name := model_of(id, weapon.id)
		if name.begins_with("barrel_") and gun.joint("socket") != null:
			_add(slot, name, gun.joint("socket"), livery)
		elif name.begins_with("feed_") and gun.joint("feed") != null:
			_add(slot, name, gun.joint("feed"), livery)


func _add(slot: String, name: String, on: Node3D, livery: String) -> Model:
	var made := Model.make(name, livery)
	if made == null:
		made = Model.stand_in(name, livery)
	if made == null:
		return null
	on.add_child(made)
	models.append(made)
	slots.get_or_add(slot, []).append(made)
	return made


func _joint(on: Model, name: String) -> Node3D:
	if on == null:
		return self
	var found := on.joint(name)
	if found == null:
		push_warning("%s has no joint called %s." % [on.named, name])
	return found if found != null else on


## Where something is, from here. It works before any of it is on screen.
func _from_here(node: Node3D) -> Transform3D:
	return _up_to(node, self)


static func _up_to(node: Node3D, top: Node3D) -> Transform3D:
	var at := Transform3D.IDENTITY
	while node != null and node != top:
		at = node.transform * at
		node = node.get_parent() as Node3D
	return at


# ---- Moving ----

## Call it every frame. `far` is how many tiles it went, and `walking` whether it stepped there.
func go(far: float, walking: bool, delta: float) -> void:
	for each in models:
		each.go(far, walking, delta)
	for slot: String in _holds:
		var hold: Node3D = _holds[slot]
		var way: float = _turns.get(slot, 0.0)
		var side := signf(hold.scale.z) if hold.scale.z != 0 else 1.0
		var now := lerp_angle(hold.rotation.y, way, 1.0 - exp(-delta * 22.0))
		hold.rotation = Vector3(0, now, lerpf(hold.rotation.z, -0.42 if _droops.get(slot, false) else 0.0, 1.0 - exp(-delta * 5.0)))
		var middle := Vector3.ZERO if slot == "roof" else PIVOT * side
		hold.position = middle + Vector3(-_kicks.get(slot, 0.0), 0, 0).rotated(Vector3.UP, now)
		hold.scale = Vector3(1, 1, side)


## Points one arm another way than the rest, by so many quarter turns to the right.
func turn_arm(slot: String, quarters: int, now := false) -> void:
	_turns[slot] = Compass.turn(posmod(quarters + 1, 4) - 1)
	if now and _holds.has(slot):
		_holds[slot].rotation.y = _turns[slot]


func level_arms() -> void:
	_turns.clear()
	_kicks.clear()


## Pushes an arm back as it fires, in tiles.
func kick(slot: String, by: float) -> void:
	_kicks[slot] = by


## Where a shot leaves from, in the world.
func muzzle(slot: String) -> Vector3:
	var found: Node3D = null
	for each: Model in slots.get(slot, []):
		if each.joint("muzzle") != null and (found == null or each.named.begins_with("barrel_")):
			found = each.joint("muzzle")
	if found != null and found.is_inside_tree():
		return found.global_position
	return to_global(middle())


## Where a part is, in the world, such as for its smoke.
func place_of(slot: String) -> Vector3:
	if not slots.has(slot):
		return to_global(middle())
	var first: Model = slots[slot][0]
	return first.global_transform * first.box.get_center()


func middle() -> Vector3:
	return box.get_center()


# ---- Looks ----

func shade(what: String, value: Variant) -> void:
	for each in models:
		each.shade(what, value)


## Marks parts that no longer work: dark, and arms hang down.
func wreck(broken: Array) -> void:
	for slot: String in slots:
		for each: Model in slots[slot]:
			each.shade("burnt", 1.0 if broken.has(slot) else 0.0)
	for slot in ARMS:
		_droops[slot] = broken.has(slot)


func cover(with: Material) -> void:
	for each in models:
		each.cover(with)
