class_name MechModel
extends SubViewportContainer
## The mech by itself, in big pixels.

var _mech := UnitView.new()
var _inside := SubViewport.new()
var _middle := Node2D.new()


func _init() -> void:
	stretch = true
	stretch_shrink = 3
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_inside.transparent_bg = true
	add_child(_inside)
	_mech.posed = true
	_middle.add_child(_mech)
	_inside.add_child(_middle)
	resized.connect(_centre)


## `bench` is what `game.bench` gives.
func show_bench(bench: Dictionary) -> void:
	var armour := {}
	var full := {}
	for part: String in bench.parts:
		armour[part] = bench.parts[part].get("armour", 0)
		full[part] = bench.parts[part].get("full", 0)
	_mech.show_as({"id": 0, "kind": "mech", "cell": Vector2i.ZERO, "facing": 0, "awake": true, "rig": bench.rig, "armour": armour, "full": full}, 0)
	_mech.position = Vector2.ZERO
	_centre()


func _centre() -> void:
	if not _mech.unit.is_empty():
		_middle.position = ((size / stretch_shrink) / 2 - _mech.bounds().get_center()).round()
