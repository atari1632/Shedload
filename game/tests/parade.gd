extends SceneTree
## Saves one picture of machines standing in rows, to look over. With `foes` it shows the
## enemies, with `props` the scenery, and otherwise mechs, a row for each body:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://tests/parade.gd -- \
##         <file.png> foes|props|mechs [only=mite,lion] [bodies=hauler] [chassis=legs,spider] [arms=laser,drill] [facing=0] [across=6] [enemy] [walk]
##
## With `walk` each machine is shown five times in a row, at five points in one stride.

var _words := {}


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	for word in words:
		_words[word.get_slice("=", 0)] = word.get_slice("=", 1)
	root.size = Vector2i(1440, 900)
	var units: Array = []
	if _words.has("foes"):
		for foe in _named("foe", "only"):
			units.append({"kind": foe, "rig": {}})
	elif _words.has("props"):
		for prop in _named("prop", "only"):
			units.append({"prop": prop})
	else:
		var arms := _named("arm", "arms")
		# As many as it takes to show every weapon asked for.
		var mechs := _named("body", "bodies").size() * _named("chassis", "chassis").size()
		var n := 0
		for one in maxi(mechs, ceili(arms.size() / 2.0) if _words.has("arms") else 0):
			var body: String = _named("body", "bodies")[one / _named("chassis", "chassis").size() % _named("body", "bodies").size()]
			var look: String = _named("chassis", "chassis")[one % _named("chassis", "chassis").size()]
			var rig := {"chassis": {"look": look}, "body": {"id": body}, "left": _gun(arms[n % arms.size()]), "right": _gun(arms[(n + 1) % arms.size()]), "roof": {}}
			if body in ["gunship", "dome", "bunker"]:
				rig.roof = _gun("laser")
			units.append({"kind": "mech", "rig": rig})
			n += 2
	if _words.has("walk"):
		var each := units
		units = []
		for unit: Dictionary in each:
			for i in 5:
				units.append(unit.merged({"far": i * 0.2}))
	var across := int(_words.get("across", ceili(sqrt(units.size() * 1.6))))
	var down := ceili(float(units.size()) / across)
	var world := Node3D.new()
	root.add_child(world)
	var light := Daylight.new()
	world.add_child(light)
	light.seen_from(40.0)
	var floor := MeshInstance3D.new()
	floor.mesh = PlaneMesh.new()
	(floor.mesh as PlaneMesh).size = Vector2(80, 80)
	var grass := StandardMaterial3D.new()
	grass.albedo_color = Color("4a5a2c")
	floor.material_override = grass
	world.add_child(floor)
	const APART := 1.7
	for i in units.size():
		var at := Vector3((i % across - (across - 1) / 2.0) * APART, 0, (i / across - (down - 1) / 2.0) * APART)
		var turned := Node3D.new()
		turned.position = at
		turned.rotation.y = Compass.turn(int(_words.get("facing", 0))) - PI / 4
		world.add_child(turned)
		if units[i].has("prop"):
			var prop := Model.make("prop_" + units[i].prop, Paints.SCENERY)
			turned.add_child(prop)
			continue
		var machine := Machine.new()
		turned.add_child(machine)
		machine.build(units[i], Paints.ENEMY if _words.has("enemy") else _words.get("coat", ""))
		machine.go(0.0, false, 0.02)
		if units[i].has("far"):
			# Long enough for it to be well into its stride.
			for n in 40:
				machine.go((1.0 + units[i].far) / 40.0, true, 0.05)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = maxf(down * APART * 0.72 + 1.2, across * APART / 1.75)
	camera.rotation_degrees = Vector3(-35, 0, 0)
	camera.position = camera.basis.z * 14 + Vector3(0, 0.4, 0)
	world.add_child(camera)
	camera.make_current()
	for i in 12:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(words[0])
	quit()


## Those asked for, or all of them.
func _named(kind: String, word: String) -> Array:
	if _words.has(word):
		return Array(_words[word].split(","))
	var all: Array = []
	for file in ResourceLoader.list_directory("res://models/" + kind):
		if file.ends_with(".glb"):
			all.append(file.get_basename())
	return all


func _gun(id: String) -> Dictionary:
	return {"id": id, "pieces": [Machine.ENDS.get(id, ""), "box_magazine"]}
