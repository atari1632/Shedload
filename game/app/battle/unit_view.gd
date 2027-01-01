class_name UnitView
extends Node3D
## One machine on the field. It only shows what it's told: `show_as` puts it where the
## rules say, and the battle screen moves it there a tile at a time.

const ASLEEP := Color(0.05, 0.07, 0.04, 0.5)

var id := 0
var cell := Vector2i.ZERO
var facing := 0
## The rules' own view of it, kept up to date as hits land.
var unit := {}
## Where it's drawn, in tiles. It differs from `cell` while it moves.
var place := Vector2.ZERO:
	set(value):
		_gone += place.distance_to(value)
		place = value
		_put()
## How high the ground is under it, in tiles.
var up := 0.0:
	set(value):
		up = value
		_put()
var flash := 0.0:
	set(value):
		flash = value
		_tint()
## A see-through one shows where the mech would end up, with a big metal arrow for the way it'd face.
var ghost := false
## One that's only on show has nothing on the ground to say where it faces.
var posed := false
## What a shield dome will still take. There's a bubble round it while there's any.
var dome := 0:
	set(value):
		dome = value
		_show_dome()
## Some enemies blow a bubble of their own, which takes one shot.
var bubbled: bool:
	get:
		return unit.get("bubbled", false)
	set(value):
		unit.bubbled = value
		_show_dome()
## Pushes an arm back, as it fires: its slot to how far, in tiles.
var kick := {}:
	set(value):
		kick = value
		for slot: String in Machine.ARMS:
			machine.kick(slot, value.get(slot, 0.0))

var machine := Machine.new()

## A pointer on the ground, because which way it faces decides what gets hit.
var _pointer := MeshInstance3D.new()
var _bubble: MeshInstance3D
## Wrecked parts smoke: slot to its puffs.
var _smoke := {}
var _gone := 0.0
var _walking := false
var _bob := randf() * TAU


func _init() -> void:
	add_child(machine)
	add_child(_pointer)
	_pointer.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func show_as(from: Dictionary, height: float) -> void:
	unit = from.duplicate(true)
	id = unit.id
	cell = unit.cell
	facing = unit.facing
	machine.level_arms()
	place = Vector2(cell) + Vector2(0.5, 0.5)
	up = height
	_gone = 0.0
	rebuild()
	machine.rotation.y = Compass.turn(facing)
	_pointer.rotation.y = machine.rotation.y


func turn(way: int) -> void:
	facing = way
	_pointer.rotation.y = Compass.turn(facing)
	if Motion.off():
		machine.rotation.y = Compass.turn(facing)


## Points one arm somewhere else, to fire to its own side, until `level_arms`.
func turn_arm(slot: String, way: int) -> void:
	machine.turn_arm(slot, way - facing, Motion.off())


func level_arms() -> void:
	kick = {}
	machine.level_arms()


## Whether it's in the middle of a walk. It stands still otherwise, even when pushed.
func walk(on: bool) -> void:
	_walking = on


## Shows what it's made of now, and which parts of it are wrecked.
func rebuild() -> void:
	machine.build(unit, Coats.on if unit.get("ours", id == 0) or id == 0 else Paints.ENEMY)
	if ghost:
		machine.cover(preload("res://app/battle/show/ghost.tres"))
	else:
		machine.wreck(_broken())
		_show_smoke()
	_pointer.visible = not posed and not _is_target()
	if ghost:
		_pointer.mesh = _heading(Coats.on)
		_pointer.layers |= Machine.LAMPLIT
	elif _pointer.visible:
		_pointer.mesh = _arrow(Look.HAZARD if unit.get("ours", id == 0) else Look.HARM, machine.box.end.x)
	_show_dome()
	_tint()


## Where a shot leaves one part, in the world.
func muzzle(slot := "body") -> Vector3:
	return machine.muzzle(slot)


## The top of its head, for whatever is written over it.
func top() -> Vector3:
	return position + Vector3(0, machine.box.end.y + 0.12, 0)


## The middle of it, where hits land.
func middle() -> Vector3:
	return position + Vector3(0, machine.box.get_center().y, 0)


func _put() -> void:
	position = Compass.at(place, up)


func _process(delta: float) -> void:
	if unit.is_empty():
		return
	var way := Compass.turn(facing)
	machine.rotation.y = lerp_angle(machine.rotation.y, way, 1.0 - exp(-delta * 16.0 / maxf(Motion.time(1.0), 0.05))) if not Motion.off() else way
	var still: bool = not Motion.idles() or ghost or not unit.awake or _is_target()
	if not still:
		_bob += delta * 2.4
	machine.position.y = 0.0 if still or _walking else maxf(sin(_bob), 0.0) * 0.008
	machine.go(_gone, _walking, 0.0 if still and not _walking else delta)
	_gone = 0.0
	# The ghost's arrow nudges forwards, so that the eye goes to it.
	if ghost:
		var nudge := (sin(Time.get_ticks_msec() * 0.007) + 1.0) * 0.035 if Motion.idles() else 0.0
		_pointer.position = Compass.forwards(facing) * nudge


## What's mixed into all of it: white when it's hit, and dark while it's asleep.
func _tint() -> void:
	if not ghost:
		machine.shade("tint", Color(1, 1, 1, flash) if flash > 0.0 or unit.get("awake", true) else ASLEEP)


## Something on the test range, which neither faces anywhere nor breathes.
func _is_target() -> bool:
	return unit.get("target", false)


## The parts that no longer work. A machine that's all one part is gone by then.
func _broken() -> Array[String]:
	var all: Array[String] = []
	for slot: String in unit.get("armour", {}):
		if unit.armour[slot] <= 0 and not unit.rig.is_empty():
			all.append(slot)
	return all


func _show_smoke() -> void:
	var broken := _broken().filter(func(slot: String) -> bool: return machine.slots.has(slot))
	for slot: String in _smoke.keys():
		if not broken.has(slot):
			_smoke[slot].queue_free()
			_smoke.erase(slot)
	for slot: String in broken:
		if not _smoke.has(slot) and Motion.idles():
			var at: Vector3 = machine.place_of(slot) - position if is_inside_tree() else machine.middle()
			_smoke[slot] = Puffs.steady(self, at + Vector3(0, 0.08, 0), Puffs.SMOKE)


func _show_dome() -> void:
	var there := not ghost and (dome > 0 or bubbled)
	if _bubble == null and there:
		var ball := SphereMesh.new()
		ball.radius = 0.5
		ball.height = 1.0
		_bubble = MeshInstance3D.new()
		_bubble.mesh = ball
		var paint := ShaderMaterial.new()
		paint.shader = preload("res://app/battle/show/bubble.gdshader")
		paint.set_shader_parameter("colour", Look.GUARD if dome > 0 else Color("ff9ad8"))
		_bubble.material_override = paint
		_bubble.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_bubble)
	if _bubble != null:
		_bubble.visible = there
		_bubble.position = Vector3(0, machine.box.get_center().y, 0)
		_bubble.scale = Vector3(1.32, machine.box.size.y + 0.4, 1.32)


static var _arrows := {}

## A flat arrowhead in front of it, `out` from its middle, with a dark edge.
static func _arrow(ink: Color, out: float) -> Mesh:
	var from := snappedf(clampf(out + 0.08, 0.42, 0.95), 0.04)
	var key := [ink, from]
	if not _arrows.has(key):
		var made := ArrayMesh.new()
		for layer: Array in [[0.028, 0.028, Look.OUTLINE], [0.0, 0.034, ink]]:
			var by: float = layer[0]
			var y: float = layer[1]
			var pen := SurfaceTool.new()
			pen.begin(Mesh.PRIMITIVE_TRIANGLES)
			var tip := Vector3(from + 0.24 + by * 1.6, y, 0)
			var notch := Vector3(from + 0.05 - by, y, 0)
			for side: float in [-1.0, 1.0]:
				var wing := Vector3(from - 0.05 - by, y, (0.19 + by * 1.6) * side)
				for corner: Vector3 in ([tip, wing, notch] if side > 0 else [tip, notch, wing]):
					pen.set_normal(Vector3.UP)
					pen.add_vertex(corner)
			pen.commit(made)
			var paint := StandardMaterial3D.new()
			paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			paint.albedo_color = layer[2]
			paint.cull_mode = BaseMaterial3D.CULL_DISABLED
			made.surface_set_material(made.get_surface_count() - 1, paint)
		_arrows[key] = made
	return _arrows[key]


static var _headings := {}

## The ghost's arrow: `prop_heading`, in the mech's own coat of paint, and drawn over
## everything, so that neither the ghost nor a tree can hide it.
static func _heading(coat: String) -> Mesh:
	if not _headings.has(coat):
		var made: Mesh = Model.mesh("prop_heading", coat).duplicate()
		for i in made.get_surface_count():
			var paint: ShaderMaterial = made.surface_get_material(i).duplicate()
			paint.shader = preload("res://app/battle/show/heading.gdshader")
			# After the ghost and the way there.
			paint.render_priority = 5
			made.surface_set_material(i, paint)
		_headings[coat] = made
	return _headings[coat]


static func forget() -> void:
	_arrows.clear()
	_headings.clear()
