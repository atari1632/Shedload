class_name MechModel
extends Stand
## The mech by itself. Drag across it to look at the back.

var _mech := UnitView.new()


func _init() -> void:
	super()
	turns = true
	mouse_filter = Control.MOUSE_FILTER_PASS
	_mech.posed = true
	put(_mech)


## `bench` is what `game.bench` gives.
func show_bench(bench: Dictionary) -> void:
	var armour := {}
	var full := {}
	for part: String in bench.parts:
		armour[part] = bench.parts[part].get("armour", 0)
		full[part] = bench.parts[part].get("full", 0)
	_mech.show_as({"id": 0, "kind": "mech", "cell": Vector2i.ZERO, "facing": 0, "awake": true, "rig": bench.rig, "armour": armour, "full": full}, 0)
	_mech.position = Vector3.ZERO
	frame(_mech.machine.box, 1.04)
