class_name MechModel
extends SubViewportContainer
## The mech by itself, in big pixels.

var _mech := UnitView.new()


func _init() -> void:
	stretch = true
	stretch_shrink = 3
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var inside := SubViewport.new()
	inside.transparent_bg = true
	add_child(inside)
	var middle := Node2D.new()
	middle.position = Vector2(50, 53)
	_mech.posed = true
	middle.add_child(_mech)
	inside.add_child(middle)


## `bench` is what `game.bench` gives.
func show_bench(bench: Dictionary) -> void:
	var armour := {}
	var full := {}
	for part: String in bench.parts:
		armour[part] = bench.parts[part].get("armour", 0)
		full[part] = bench.parts[part].get("full", 0)
	_mech.show_as({"id": 0, "kind": "mech", "cell": Vector2i.ZERO, "facing": 0, "awake": true, "rig": bench.rig, "armour": armour, "full": full}, 0)
	_mech.position = Vector2.ZERO
