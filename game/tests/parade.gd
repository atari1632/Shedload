extends SceneTree
## Saves one picture with every painted mech in all four directions, to look over:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://tests/parade.gd -- <file.png>

const CELL := Vector2(78, 92)


func _initialize() -> void:
	var joints: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Painted.JOINTS))
	var chassis: Array = joints.keys().filter(func(n: String) -> bool: return n.begins_with("chassis_"))
	var arms: Array = joints.keys().filter(func(n: String) -> bool: return n.begins_with("arm_"))
	var paper := SubViewport.new()
	paper.size = Vector2i(CELL * Vector2(4 * chassis.size(), arms.size() * arms.size()))
	paper.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	paper.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	root.add_child(paper)
	var back := ColorRect.new()
	back.color = Color("66793c")
	back.size = paper.size
	paper.add_child(back)
	for row in arms.size() * arms.size():
		for column in 4 * chassis.size():
			var shown := UnitView.new()
			paper.add_child(shown)
			var rig := {"chassis": {"drive": chassis[column / 4].trim_prefix("chassis_")}, "body": {"id": "hauler"}, "left": {"id": arms[row / arms.size()].trim_prefix("arm_")}, "right": {"id": arms[row % arms.size()].trim_prefix("arm_")}}
			shown.show_as({"id": 0, "kind": "mech", "cell": Vector2i.ZERO, "facing": column % 4, "awake": true, "rig": rig, "armour": {}, "full": {}}, 0)
			shown.set_process(false)
			shown.position = CELL * (Vector2(column, row) + Vector2(0.5, 0.78))
	for i in 5:
		await process_frame
	await RenderingServer.frame_post_draw
	paper.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
	quit()
