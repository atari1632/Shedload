extends SceneTree
## Saves one picture with every painted mech on one body, in all four directions, to look
## over. Each row has the same weapon on both sides, or with `mixed`, every pair of them:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://tests/parade.gd -- <file.png> <body> [mixed]

const CELL := Vector2(110, 100)
## Something for each gun's socket, so that it isn't shown without its barrel.
const ENDS := {"autocannon": "standard_barrel", "scattergun": "long_barrel", "acid": "fan_nozzle", "fire": "jet_nozzle", "foam": "fogger", "laser": "plain_lens", "chainsaw": "carbide_chain", "harpoon": "barbed_hook"}


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	var joints: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Painted.JOINTS))
	var chassis: Array = joints.keys().filter(func(n: String) -> bool: return n.begins_with("chassis_"))
	var arms: Array = joints.keys().filter(func(n: String) -> bool: return n.begins_with("arm_"))
	var pairs: Array = []
	for left: String in arms:
		for right: String in arms if words.has("mixed") else [left]:
			pairs.append([left.trim_prefix("arm_"), right.trim_prefix("arm_")])
	var paper := SubViewport.new()
	paper.size = Vector2i(CELL * Vector2(4 * chassis.size(), pairs.size()))
	paper.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	paper.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	root.add_child(paper)
	var back := ColorRect.new()
	back.color = Color("66793c")
	back.size = paper.size
	paper.add_child(back)
	for row in pairs.size():
		for column in 4 * chassis.size():
			var shown := UnitView.new()
			paper.add_child(shown)
			var rig := {"chassis": {"drive": chassis[column / 4].trim_prefix("chassis_")}, "body": {"id": words[1]}, "left": _gun(pairs[row][0]), "right": _gun(pairs[row][1])}
			shown.show_as({"id": 0, "kind": "mech", "cell": Vector2i.ZERO, "facing": column % 4, "awake": true, "rig": rig, "armour": {}, "full": {}}, 0)
			shown.set_process(false)
			shown.position = CELL * (Vector2(column, row) + Vector2(0.5, 0.78))
	for i in 5:
		await process_frame
	await RenderingServer.frame_post_draw
	paper.get_texture().get_image().save_png(words[0])
	quit()


func _gun(id: String) -> Dictionary:
	return {"id": id, "pieces": [ENDS.get(id, ""), "box_magazine"]}
