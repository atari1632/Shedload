extends SceneTree
## Takes the picture of a mech that stands for the whole game, in the window and on the desktop.
## It needs a display, but not yours:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://art/make_icon.gd
##
## It goes to `res://icon.png`.

const SIDE := 256
## Drawn larger and made smaller, so that edges are smooth.
const LARGER := 4


func _initialize() -> void:
	var game := Game.new()
	if not game.load("res://content"):
		printerr(game.last_problem())
		quit(1)
		return
	Kit.fill(game.catalogue())
	root.size = Vector2i(SIDE, SIDE)
	var stand := Stand.new()
	stand.size = Vector2(SIDE, SIDE)
	root.add_child(stand)
	var mech := Machine.new()
	stand.put(mech)
	mech.build({"kind": "mech", "rig": game.bench(true).rig}, "")
	mech.go(0.0, false, 0.02)
	stand.frame(mech.box, 1.02)
	stand._inside.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stand._inside.size = Vector2i(SIDE, SIDE) * LARGER
	for i in 12:
		await process_frame
	await RenderingServer.frame_post_draw
	var picture := stand._inside.get_texture().get_image()
	picture.convert(Image.FORMAT_RGBA8)
	picture.resize(SIDE, SIDE, Image.INTERPOLATE_LANCZOS)
	picture.fix_alpha_edges()
	picture.save_png("res://icon.png")
	quit()
