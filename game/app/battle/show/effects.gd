class_name Effects
extends Node3D
## Shots, blasts and splashes: whatever is on the field for only a moment.
##
##     effects.play("line", 0.24, [from, to], colour)
##
## `what` is "line", "beam", "lob", "tiles", "flash", "spark", "glow", "burst", "blast",
## "splash" or "piano". A blast is a burst with a fireball in it, a spark is metal being hit,
## a glow is where a laser lands, and a piano is what it sounds like.

## Those that change as they go: {node, age, life, step}. `step` is given how far it's got, 0 to 1.
var _going: Array[Dictionary] = []
var _lights := {}
var _stars := {}
var _tube := CylinderMesh.new()
var _ball := SphereMesh.new()
var _sheet := PlaneMesh.new()
var _quad := QuadMesh.new()


func _init() -> void:
	_tube.top_radius = 1.0
	_tube.bottom_radius = 1.0
	_tube.height = 1.0
	_tube.radial_segments = 10
	_tube.rings = 1
	_ball.radius = 1.0
	_ball.height = 2.0
	_ball.radial_segments = 24
	_ball.rings = 14
	_sheet.size = Vector2.ONE


func clear() -> void:
	for each in _going:
		each.node.queue_free()
	_going.clear()


func _process(delta: float) -> void:
	for each in _going:
		each.age += delta
		var t := clampf(each.age / each.life, 0.0, 1.0)
		each.step.call(t)
		if t >= 1.0:
			each.node.queue_free()
	_going = _going.filter(func(e: Dictionary) -> bool: return e.age < e.life)


func play(what: String, seconds: float, points: Array, colour := Look.LAMP, land: Callable = Callable()) -> void:
	if Motion.off() or not is_inside_tree():
		return
	var life := Motion.time(seconds)
	var at: Vector3 = points[0] if not points.is_empty() and points[0] is Vector3 else Vector3.ZERO
	match what:
		"line": _line(at, points[1], life, colour)
		"beam": _beam(at, points[1], life, colour)
		"lob": _lob(at, points[1], life, colour)
		"tiles":
			for cell: Vector2i in points:
				_tile(land.call(cell), life, colour)
		"flash":
			_star(at, life, colour, 0.34)
			_shine(at, life * 1.3, colour, 2.5, 2.4)
			Puffs.burst(self, at, Puffs.WISP)
		"spark":
			Puffs.burst(self, at, Puffs.SPARKS)
			_star(at, life * 0.7, Look.LAMP, 0.2)
		"glow":
			Puffs.burst(self, at, Puffs.SPARKS, colour)
			_star(at, life, colour, 0.36)
			_shine(at, life, colour, 2.0, 1.6)
		"burst":
			Puffs.burst(self, at, Puffs.DUST, Color.WHITE.lerp(colour, 0.35))
			if colour != Look.BONE:
				Puffs.burst(self, at, Puffs.STARS, colour)
		"blast": _blast(at, life, colour)
		"piano": _piano(at, life)
		"splash":
			Puffs.burst(self, at, Puffs.DROPS, Color.WHITE.lerp(colour, 0.4), 1.2)
			_ring(at, life, colour)


## Adds something that changes until it's done.
func _add(node: Node3D, life: float, step: Callable) -> void:
	add_child(node)
	step.call(0.0)
	_going.append({"node": node, "age": 0.0, "life": maxf(life, 0.02), "step": step})


func _light(colour: Color) -> ShaderMaterial:
	if not _lights.has(colour):
		var made := ShaderMaterial.new()
		made.shader = preload("res://app/battle/show/light.gdshader")
		made.set_shader_parameter("colour", colour)
		_lights[colour] = made
	return _lights[colour]


func _shape(mesh: Mesh, material: Material) -> MeshInstance3D:
	var made := MeshInstance3D.new()
	made.mesh = mesh
	made.material_override = material
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return made


## A piano comes down out of the sky, and that's the end of it.
func _piano(at: Vector3, life: float) -> void:
	var piano := Piano.new()
	piano.position = at
	var eye := get_viewport().get_camera_3d()
	if eye != null:
		# Keys towards whoever's watching.
		var way := eye.global_position - at
		piano.rotation.y = atan2(way.x, way.z)
	var landed := [false]
	_add(piano, life, func(t: float) -> void:
		var since := t * Piano.LASTS
		piano.stage(since)
		if since >= Piano.FALLS and not landed[0]:
			landed[0] = true
			Puffs.burst(self, at + Vector3(0, 0.1, 0), Puffs.DUST, Color.WHITE, 1.7)
			Puffs.burst(self, at + Vector3(0, 0.35, 0), Puffs.STARS, Look.BONE))


## Lays a tube from one point to another.
static func _lay(tube: Node3D, from: Vector3, to: Vector3, wide: float) -> void:
	var way := to - from
	var long := way.length()
	tube.visible = long > 0.001
	if not tube.visible:
		return
	var up := way / long
	var side := up.cross(Vector3.UP if absf(up.y) < 0.95 else Vector3.RIGHT).normalized()
	tube.transform = Transform3D(Basis(side * wide, up * long, side.cross(up) * wide), (from + to) / 2)


## Light on whatever is near, for as long as it lasts.
func _shine(at: Vector3, life: float, colour: Color, bright: float, reach: float) -> void:
	var lamp := OmniLight3D.new()
	lamp.light_color = colour
	lamp.omni_range = reach
	lamp.position = at + Vector3(0, 0.12, 0)
	_add(lamp, life, func(t: float) -> void: lamp.light_energy = bright * (1.0 - t) * (1.0 - t))


func _star(at: Vector3, life: float, colour: Color, size: float) -> void:
	var made := _shape(_quad, _rays(colour))
	made.position = at
	_add(made, life, func(t: float) -> void: made.scale = Vector3.ONE * (size * (0.7 + 0.6 * t) * (1.0 - t * t) + 0.001))


func _rays(colour: Color) -> ShaderMaterial:
	if not _stars.has(colour):
		var made := ShaderMaterial.new()
		made.shader = preload("res://app/battle/show/star.gdshader")
		made.set_shader_parameter("colour", colour)
		_stars[colour] = made
	return _stars[colour]


## A round on its way, with a tail of light.
func _line(from: Vector3, to: Vector3, life: float, colour: Color) -> void:
	var made := _shape(_tube, _light(colour))
	_add(made, life, func(t: float) -> void:
		var head := from.lerp(to, minf(t * 1.7, 1.0))
		var tail := from.lerp(to, clampf(t * 1.7 - 0.5, 0.0, 1.0))
		_lay(made, tail, head, 0.02))


func _beam(from: Vector3, to: Vector3, life: float, colour: Color) -> void:
	for wide: float in [0.022, 0.07]:
		var made := _shape(_tube, _light(colour if wide > 0.05 else colour.lerp(Color.WHITE, 0.6)))
		_add(made, life, func(t: float) -> void:
			_lay(made, from, to, wide * (1.15 - t * 0.8) * (1.0 + 0.2 * sin(t * 60.0)))
			made.set_instance_shader_parameter("much", (1.0 - t) * (0.4 if wide > 0.05 else 1.0)))
	_shine(from.lerp(to, 0.9), life, colour, 1.6, 1.8)


## Something thrown, high over whatever is between.
func _lob(from: Vector3, to: Vector3, life: float, colour: Color) -> void:
	var shell := _shape(_ball, Paints.of("gunmetal"))
	shell.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	shell.scale = Vector3.ONE * 0.065
	var tip := _shape(_ball, _light(colour))
	tip.scale = Vector3.ONE * 1.35
	shell.add_child(tip)
	var high := 0.9 + from.distance_to(to) * 0.24
	var last := [0.0]
	_add(shell, life, func(t: float) -> void:
		shell.position = from.lerp(to, t) + Vector3(0, sin(t * PI) * high, 0)
		if t - last[0] > 0.055:
			last[0] = t
			Puffs.burst(self, shell.position, Puffs.TRAIL))


func _tile(where: Transform3D, life: float, colour: Color) -> void:
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://app/battle/show/patch.gdshader")
	paint.set_shader_parameter("colour", colour)
	var made := _shape(_sheet, paint)
	made.transform = where.translated_local(Vector3(0, 0.035, 0))
	_add(made, life, func(t: float) -> void: made.set_instance_shader_parameter("much", 0.85 * (1.0 - t)))


## A ring that runs out over the ground or the water.
func _ring(at: Vector3, life: float, colour: Color) -> void:
	var hoop := TorusMesh.new()
	hoop.inner_radius = 0.92
	hoop.outer_radius = 1.0
	hoop.rings = 40
	hoop.ring_segments = 6
	var made := _shape(hoop, _light(colour))
	made.position = at + Vector3(0, 0.03, 0)
	_add(made, life, func(t: float) -> void:
		made.scale = Vector3(1, 0.25, 1) * (0.15 + 0.75 * sqrt(t))
		made.set_instance_shader_parameter("much", 0.7 * (1.0 - t)))


func _blast(at: Vector3, life: float, colour: Color) -> void:
	var fire := ShaderMaterial.new()
	fire.shader = preload("res://app/battle/show/fireball.gdshader")
	fire.set_shader_parameter("grain", preload("res://land/grain.png"))
	fire.set_shader_parameter("colour", colour.lerp(Color(1.0, 0.4, 0.08), 0.6))
	for i in 3:
		var made := _shape(_ball, fire)
		var out := Vector3(randf_range(-0.2, 0.2), randf_range(0.0, 0.2), randf_range(-0.2, 0.2)) if i > 0 else Vector3.ZERO
		var size := randf_range(0.2, 0.3) if i > 0 else 0.44
		made.position = at + out
		made.rotation = Vector3(randf(), randf(), randf()) * TAU
		made.set_instance_shader_parameter("luck", randf())
		_add(made, life * (1.5 + i * 0.25), func(t: float) -> void:
			made.scale = Vector3.ONE * size * (0.35 + 0.85 * pow(t, 0.35))
			made.position = at + out * (0.6 + t) + Vector3(0, t * 0.28, 0)
			made.set_instance_shader_parameter("age", t))
	_shine(at, life * 1.4, Color(1.0, 0.6, 0.25), 7.0, 4.0)
	_ring(at - Vector3(0, 0.08, 0), life * 0.7, Color(1.0, 0.75, 0.45))
	Puffs.burst(self, at, Puffs.EMBERS)
	Puffs.burst(self, at, Puffs.SOOT)
	Puffs.burst(self, at - Vector3(0, 0.1, 0), Puffs.DUST, Color(0.8, 0.75, 0.7), 1.2)
