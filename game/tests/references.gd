extends SceneTree
## Saves a picture of each block model, by itself and see-through, for a painter to work
## from. It needs a display, but not yours:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://tests/references.gd -- <folder>
##
## Each is drawn from the two views that get painted: `front`, coming towards you, and
## `back`, going away. The other two directions are those, mirrored. Every part of the mech
## sits where it does on the whole mech, on a canvas of the same size, so parts painted
## over these line up with each other.

const SIZE := 128
## Where the middle of its tile is on the canvas.
const FOOT := Vector2(64, 92)
const VIEWS := {"front": 0, "back": 3}
const FOES := ["sentry_gun", "mine_crab", "husk_walker", "gun_hound", "mortar_cart", "shield_hauler"]


class Pose:
	extends Node2D
	var blocks: Array = []

	func _draw() -> void:
		var pen := Blocks.new()
		for b: Models.Block in blocks:
			pen.box(b.lo, b.hi, b.colour)
		pen.flush(self)


var _folder := ""
var _paper := SubViewport.new()
var _pose := Pose.new()


func _initialize() -> void:
	_folder = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(_folder)
	_paper.size = Vector2i(SIZE, SIZE)
	_paper.transparent_bg = true
	_paper.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_pose.position = FOOT
	_paper.add_child(_pose)
	root.add_child(_paper)
	await process_frame

	var none: Array[Models.Block] = []
	for drive: String in ["legs", "tracks", "wheels"]:
		var alone := none.duplicate()
		var base := Models._chassis(alone, drive, Models.PAINT)
		await _save("chassis_" + drive, alone)
		for body: String in ["scout", "hauler", "bulwark"]:
			var top := none.duplicate()
			var half := Models._body(top, body, base, Models.PAINT)
			if drive == "legs":
				await _save("body_" + body, top)
			if drive == "legs" and body == "hauler":
				for weapon: String in ["chainsaw", "scattergun", "laser", "autocannon", "mortar", "harpoon"]:
					var arm := none.duplicate()
					Models._arm(arm, weapon, 1.0, half, base, Models.PAINT, true)
					await _save("arm_%s_right" % weapon, arm)
					arm = none.duplicate()
					Models._arm(arm, weapon, -1.0, half, base, Models.PAINT, true)
					await _save("arm_%s_left" % weapon, arm)
			var whole: Array[Models.Block] = alone + top
			Models._arm(whole, "scattergun", 1.0, half, base, Models.PAINT, true)
			Models._arm(whole, "autocannon", -1.0, half, base, Models.PAINT, true)
			await _save("mech_%s_%s" % [drive, body], whole)
	for kind: String in FOES:
		await _save("foe_" + kind, Models.foe(kind))
	quit()


func _save(name: String, blocks: Array[Models.Block]) -> void:
	for view: String in VIEWS:
		_pose.blocks = Blocks.sorted(blocks.map(func(b: Models.Block) -> Models.Block: return b.turned(VIEWS[view])))
		_pose.queue_redraw()
		await process_frame
		await RenderingServer.frame_post_draw
		_paper.get_texture().get_image().save_png(_folder.path_join("%s_%s.png" % [name, view]))
