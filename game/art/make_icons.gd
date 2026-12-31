extends SceneTree
## Takes a picture of every component's model, and every sign, for the game's cards and buttons.
## Run it after changing a model that has one. It needs a display, but not yours:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://art/make_icons.gd [-- drum sign_scrap]
##
## A component's picture is the model that's on the mech, if it shows there, or its own
## `piece_` model. A type gets something plain on the end of it. They go to `res://art/icons`.

const SIDE := 192
## Drawn larger and made smaller, so that edges are smooth.
const LARGER := 2
## How long the largest calibre's model is.
const BIGGEST_ROUND := 1.14

var _stand := Stand.new()


func _initialize() -> void:
	var wanted := OS.get_cmdline_user_args()
	var game := Game.new()
	if not game.load("res://content"):
		printerr(game.last_problem())
		quit(1)
		return
	Kit.fill(game.catalogue())
	root.size = Vector2i(SIDE, SIDE)
	_stand.size = Vector2(SIDE, SIDE)
	root.add_child(_stand)
	_stand._inside.size = Vector2i(SIDE, SIDE) * LARGER
	_stand._inside.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://art/icons"))
	var missing: Array[String] = []
	var made := 0
	var signs: Array = Array(ResourceLoader.list_directory("res://models/sign")).filter(func(f: String) -> bool: return f.ends_with(".glb")).map(func(f: String) -> String: return "sign_" + f.get_basename())
	for id: String in Kit.order + signs:
		if not wanted.is_empty() and not wanted.has(id):
			continue
		if await _take(id):
			made += 1
		else:
			missing.append(id)
	print("%d pictures taken." % made)
	if not missing.is_empty():
		print("No model for: %s" % ", ".join(missing))
	quit(0 if missing.is_empty() else 1)


func _take(id: String) -> bool:
	_stand.clear()
	var box := AABB()
	if Kit.one(id).get("place", "") == "type":
		var gun := Machine.new()
		_stand.put(gun)
		var ends := Machine.ENDS.get(id, "") as String
		gun.arm("roof", {"id": id, "pieces": [ends]}, gun)
		if gun.models.is_empty():
			return false
		for each in gun.models:
			var around := gun._from_here(each) * each.box if each != gun.models[0] else gun._from_here(each) * _without_shoulder(each)
			box = around if box.size == Vector3.ZERO else box.merge(around)
	else:
		var name := id if id.begins_with("sign_") else Machine.model_of(id)
		var model := Model.make(name) if name != "" else null
		if model == null:
			return false
		_stand.put(model)
		box = model.box
		if Kit.one(id).get("place", "") == "calibre":
			# A bigger round has to look bigger beside the others, if not by as much as it is.
			box = box.grow(maxf(BIGGEST_ROUND - box.get_longest_axis_size(), 0.0) * 0.3)
	_stand.frame(box, 1.05)
	_stand._inside.size = Vector2i(SIDE, SIDE) * LARGER
	for i in 2:
		await process_frame
	await RenderingServer.frame_post_draw
	var picture := _stand._inside.get_texture().get_image()
	picture.convert(Image.FORMAT_RGBA8)
	picture.resize(SIDE, SIDE, Image.INTERPOLATE_LANCZOS)
	picture.fix_alpha_edges()
	picture.save_png("res://art/icons/%s.png" % id.trim_prefix("sign_"))
	return true


## The box round the parts of a gun that show.
static func _without_shoulder(gun: Model) -> AABB:
	var box := AABB()
	for each in gun.meshes:
		if each.name.begins_with("shoulder"):
			continue
		var around := Machine._up_to(each, gun) * each.mesh.get_aabb()
		box = around if box.size == Vector3.ZERO else box.merge(around)
	return box
