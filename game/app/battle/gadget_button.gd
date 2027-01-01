class_name GadgetButton
extends Button
## One of the mech's gadgets: what it is, and whether it's ready.

## Its number among everything that can be aimed. The gadgets come after the weapons.
var which := 0
var gadget := {}
## There are no actions left to use it with.
var spent := false

var _thumb := Thumb.new()


func _init(slot: int) -> void:
	which = WeaponButton.SIDES.size() + slot
	toggle_mode = true
	focus_mode = Control.FOCUS_NONE
	theme_type_variation = "PlateButton"
	add_child(_thumb)


func show_gadget(new: Dictionary) -> void:
	gadget = new
	visible = not gadget.is_empty()
	if not visible:
		return
	disabled = not gadget.ready
	tooltip_text = "%s. %s" % [gadget.name, Kit.trick(gadget)]
	_thumb.show_picture(Kit.icon(gadget.id), 1)
	_thumb.position = Vector2(8, 5)
	_thumb.modulate = Color(0.5, 0.52, 0.5) if disabled else Color.WHITE
	queue_redraw()


func _draw() -> void:
	if gadget.is_empty():
		return
	var title: String = gadget.name.to_upper()
	Look.stencil(self, Vector2(46, 18), title, Look.fit(title, size.x - 54, 14, 9, Look.BLOCK), Look.FAINT if disabled else Look.HAZARD)
	var state := "Ready"
	if gadget.wait > 0:
		state = "%d more turns" % gadget.wait if gadget.wait > 1 else "Ready next turn"
	elif spent:
		state = "No actions left"
	elif gadget.heat > 0:
		state = "+%d heat" % gadget.heat
	var colour := Look.FAINT if disabled else (Look.HEAT if gadget.heat > 0 else Look.BONE)
	Look.text(self, Vector2(46, 35), state, 12, colour)
	Look.text(self, Vector2(size.x - 10, 35), str(which + 1), 12, Look.FAINT, 2, Look.BOLD)
