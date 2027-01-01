class_name Litter
extends Node3D
## What's lying on the tiles: caches, components that were dropped, and fire, acid, oil, smoke,
## webs and mines.
##
##     litter.lay(cell, "fire", where)       ## `where` is the middle of the tile, leaning as it does
##     litter.put_cache(cell, where)
##     litter.clear(cell, "fire")

var _here := {}           ## [tile, what] to its node.
var _turning: Array[Node3D] = []
## Which way round the viewer is. Components are made to be seen from the front.
var seen_from := Compass.QUARTER
var _time := 0.0


func empty() -> void:
	for node: Node3D in _here.values():
		node.queue_free()
	_here.clear()
	_turning.clear()


func _process(delta: float) -> void:
	if Motion.idles():
		_time += delta
	for i in _turning.size():
		_turning[i].rotation.y = seen_from - Compass.QUARTER + sin(_time * 1.3 + i) * 0.45
		_turning[i].position.y = 0.36 + sin(_time * 1.9 + i * 2.0) * 0.02


func has(cell: Vector2i, what: String) -> bool:
	return _here.has([cell, what])


func clear(cell: Vector2i, what: String) -> void:
	var node: Node3D = _here.get([cell, what])
	if node == null:
		return
	_here.erase([cell, what])
	_turning = _turning.filter(func(n: Node3D) -> bool: return not node.is_ancestor_of(n))
	node.queue_free()


func _add(cell: Vector2i, what: String, where: Transform3D) -> Node3D:
	clear(cell, what)
	var made := Node3D.new()
	made.transform = where
	add_child(made)
	_here[[cell, what]] = made
	return made


## "fire", "acid", "oil", "smoke", "web" or "mine". A mine has a ring round it: red, unless it's `ours`.
func lay(cell: Vector2i, what: String, where: Transform3D, ours := false) -> void:
	if has(cell, what):
		return
	var on := _add(cell, what, where)
	match what:
		"fire":
			_spill(on, Color(0.008, 0.006, 0.005), 0.0, 1.0)
			Puffs.steady(on, Vector3(0, 0.08, 0), Puffs.FLAMES)
			Puffs.steady(on, Vector3(0, 0.5, 0), Puffs.BLACK)
			var lamp := OmniLight3D.new()
			lamp.light_color = Color("ff8a33")
			lamp.light_energy = 1.6
			lamp.omni_range = 2.0
			lamp.position.y = 0.4
			on.add_child(lamp)
		"acid":
			_spill(on, Color(0.30, 0.55, 0.04), 0.28, 0.08, 1.0)
			Puffs.steady(on, Vector3(0, 0.05, 0), Puffs.FUMES)
		"oil": _spill(on, Color(0.022, 0.018, 0.026), 0.0, 0.04)
		"smoke": Puffs.steady(on, Vector3(0, 0.25, 0), Puffs.SCREEN)
		"web":
			var paint := ShaderMaterial.new()
			paint.shader = preload("res://app/battle/show/web.gdshader")
			var made := _sheet(on, paint)
			made.position.y = 0.045
			made.rotation.y = Compass.luck(cell, 31) * TAU
		"mine":
			var mine := Model.make("prop_mine", Paints.SCENERY)
			if mine != null:
				on.add_child(mine)
			_ring(on, Look.GUARD if ours else Field.THREAT)


## A plain ring that shows up on any ground.
static func _ring(on: Node3D, colour: Color) -> void:
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_color = colour
	var hoop := TorusMesh.new()
	hoop.inner_radius = 0.37
	hoop.outer_radius = 0.43
	hoop.rings = 32
	hoop.ring_segments = 4
	var made := MeshInstance3D.new()
	made.mesh = hoop
	made.material_override = paint
	made.position.y = 0.035
	made.scale.y = 0.4
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	on.add_child(made)


static func _spill(on: Node3D, colour: Color, glow: float, rough: float, bubbles := 0.0) -> void:
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://app/battle/show/puddle.gdshader")
	paint.set_shader_parameter("grain", preload("res://land/grain.png"))
	paint.set_shader_parameter("colour", colour)
	paint.set_shader_parameter("glow", glow)
	paint.set_shader_parameter("rough", rough)
	paint.set_shader_parameter("bubbles", bubbles)
	_sheet(on, paint)


## Something flat that covers the whole tile.
static func _sheet(on: Node3D, paint: Material) -> MeshInstance3D:
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(1.04, 1.04)
	var made := MeshInstance3D.new()
	made.mesh = sheet
	made.material_override = paint
	made.position.y = 0.02
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	on.add_child(made)
	return made


func put_cache(cell: Vector2i, where: Transform3D) -> void:
	if has(cell, "cache"):
		return
	var on := _add(cell, "cache", where)
	var chest := Model.make("prop_cache", Paints.SCENERY)
	if chest != null:
		chest.rotation.y = -0.5 + Compass.luck(cell, 9)
		on.add_child(chest)
	_halo(on, Look.HAZARD, 0.42)


## Components, floating over a ring of light so that they stand out from the grass.
func put_drops(cell: Vector2i, ids: Array, where: Transform3D) -> void:
	clear(cell, "drops")
	if ids.is_empty():
		return
	var on := _add(cell, "drops", where)
	var rare := false
	for i in ids.size():
		rare = rare or Kit.one(ids[i]).rare
		var made := Model.make(Machine.model_of(ids[i]))
		if made == null:
			continue
		var turning := Node3D.new()
		var size := 0.52 / maxf(made.box.size[made.box.size.max_axis_index()], 0.01)
		made.scale = Vector3.ONE * size
		made.position = -made.box.get_center() * size
		turning.position = Vector3((i - (ids.size() - 1) / 2.0) * 0.34, 0.36, 0)
		turning.add_child(made)
		on.add_child(turning)
		_turning.append(turning)
	_halo(on, Look.HAZARD, 0.4, 1.5 if rare else 0.7)


## A ring on the ground, and a faint pillar of light if there's `tall`.
static func _halo(on: Node3D, colour: Color, wide: float, tall := 0.0) -> void:
	var glow := ShaderMaterial.new()
	glow.shader = preload("res://app/battle/show/light.gdshader")
	glow.set_shader_parameter("colour", colour)
	glow.set_shader_parameter("boost", 1.3)
	var hoop := TorusMesh.new()
	hoop.inner_radius = wide - 0.025
	hoop.outer_radius = wide
	hoop.rings = 40
	hoop.ring_segments = 5
	var ring := MeshInstance3D.new()
	ring.mesh = hoop
	ring.material_override = glow
	ring.position.y = 0.03
	ring.scale.y = 0.4
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	on.add_child(ring)
	if tall > 0.0:
		var pillar := CylinderMesh.new()
		pillar.top_radius = wide * 0.75
		pillar.bottom_radius = wide * 0.9
		pillar.height = tall
		pillar.cap_top = false
		pillar.cap_bottom = false
		var shaft := MeshInstance3D.new()
		var haze := ShaderMaterial.new()
		haze.shader = preload("res://app/battle/show/shaft.gdshader")
		haze.set_shader_parameter("colour", colour)
		shaft.mesh = pillar
		shaft.material_override = haze
		shaft.position.y = tall / 2
		shaft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		on.add_child(shaft)
