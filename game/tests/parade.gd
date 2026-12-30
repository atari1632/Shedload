extends SceneTree
## Saves one picture of painted machines in all four directions, to look over. With `foes`
## it shows the enemies. Otherwise each row has the same weapon on both sides, or with
## `mixed`, every pair of them. It shows everything unless some are named:
##
##     WLR_BACKENDS=headless cage -- <godot> --path game --script res://tests/parade.gd -- \
##         <file.png> <body, or foes> [mixed] [roof=laser] [chassis=legs,spider] [arms=laser,drill] [only=mite]

const CELL := Vector2(110, 104)
## Something for each gun's socket, so that it isn't shown without its barrel.
const ENDS := {
	"autocannon": "standard_barrel", "scattergun": "long_barrel", "rotary_gun": "rotary_cluster", "long_rifle": "long_barrel",
	"rail_driver": "siege_barrel", "grenade_thrower": "short_barrel", "acid": "fan_nozzle", "fire": "jet_nozzle", "foam": "fogger",
	"laser": "plain_lens", "pulse_gun": "plain_lens", "arc_coil": "ring_coil", "microwave_dish": "fork", "plasma_caster": "twin_emitter",
	"chainsaw": "carbide_chain", "harpoon": "barbed_hook", "drill": "diamond_bit", "pile_driver": "tungsten_spike",
	"wrecking_ball": "spiked_ball", "grabber": "magnet_claw",
}

var _joints := {}
var _words := {}


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	for word in words:
		_words[word.get_slice("=", 0)] = word.get_slice("=", 1)
	_joints = JSON.parse_string(FileAccess.get_file_as_string(Painted.JOINTS))
	var units: Array = []      # Rows of machines.
	if words[1] == "foes":
		for foe: String in _named("foe_", "only"):
			units.append([{"kind": foe, "rig": {}}])
	else:
		var arms := _named("arm_", "arms")
		for left: String in arms:
			for right: String in arms if _words.has("mixed") else [left]:
				units.append(_named("chassis_", "chassis").map(func(look: String) -> Dictionary:
					return {"kind": "mech", "rig": {"chassis": {"look": look}, "body": {"id": words[1]}, "left": _gun(left), "right": _gun(right), "roof": _gun(_words.roof) if _words.has("roof") else {}}}))
	# Enemies are four to a row.
	if words[1] == "foes":
		var rows: Array = []
		for i in units.size():
			if i % 4 == 0:
				rows.append([])
			rows[-1].append(units[i][0])
		units = rows
	var paper := SubViewport.new()
	paper.size = Vector2i(CELL * Vector2(4 * units[0].size(), units.size()))
	paper.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	paper.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	root.add_child(paper)
	var back := ColorRect.new()
	back.color = Color("66793c")
	back.size = paper.size
	paper.add_child(back)
	for row in units.size():
		for column in 4 * units[row].size():
			var shown := UnitView.new()
			paper.add_child(shown)
			var facts := {"id": 0, "cell": Vector2i.ZERO, "facing": column % 4, "awake": true, "armour": {}, "full": {}}
			facts.merge(units[row][column / 4])
			shown.show_as(facts, 0)
			shown.set_process(false)
			shown.position = CELL * (Vector2(column, row) + Vector2(0.5, 0.78))
	for i in 5:
		await process_frame
	await RenderingServer.frame_post_draw
	paper.get_texture().get_image().save_png(words[0])
	quit()


## Those asked for, or all of them.
func _named(start: String, word: String) -> Array:
	var all: Array = _joints.keys().filter(func(n: String) -> bool: return n.begins_with(start)).map(func(n: String) -> String: return n.trim_prefix(start))
	return Array(_words[word].split(",")) if _words.has(word) else all


func _gun(id: String) -> Dictionary:
	return {"id": id, "pieces": [ENDS.get(id, ""), "box_magazine"]}
