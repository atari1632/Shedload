class_name WeaponButton
extends Button
## One of the mech's two weapons: what it does, and whether it's ready.

var side := 0
var arm := {}

var _thumb := Thumb.new()


func _init(which: int) -> void:
	side = which
	toggle_mode = true
	focus_mode = Control.FOCUS_NONE
	custom_minimum_size = Vector2(236, 104)
	theme_type_variation = "PlateButton"
	add_child(_thumb)


func show_arm(new_arm: Dictionary) -> void:
	arm = new_arm
	disabled = not arm.ready
	tooltip_text = arm.weapon.text if not arm.weapon.is_empty() else "With nothing working on this side, the mech can still ram."
	_thumb.show_picture(null if arm.weapon.is_empty() else Thumb.part("weapon", arm.weapon.id))
	_thumb.position = Vector2(size.x - 58 - _thumb.size.x / 2, 41 - _thumb.size.y).round()
	_thumb.modulate = Color(0.5, 0.52, 0.5) if disabled else Color.WHITE
	queue_redraw()


func _draw() -> void:
	if arm.is_empty():
		return
	var ink := Look.FAINT if disabled else Look.BONE
	var title: String = "Ram" if arm.weapon.is_empty() else arm.weapon.name
	Look.stencil(self, Vector2(16, 30), title.to_upper(), 19, Look.HAZARD if not disabled else Look.FAINT)
	Look.text(self, Vector2(size.x - 16, 28), str(side + 1), 15, Look.FAINT, 2, Look.BOLD)
	var about := Look.flow(Words.attack(arm.attack), size.x - 32, 14)
	Look.draw_flow(self, Vector2(16, 40), about, ink)
	var state := "Left side" if side == 0 else "Right side"
	var colour := Look.FAINT
	if arm.wrecked:
		state = "%s wrecked" % arm.fitted
		colour = Look.HARM
	elif arm.wait == 1:
		state = "Ready next turn"
	elif arm.wait > 1:
		state = "Ready in %d turns" % arm.wait
	Look.text(self, Vector2(16, size.y - 13), state, 14, colour)
	if not arm.weapon.is_empty():
		Look.text(self, Vector2(size.x - 16, size.y - 13), "+%d heat" % arm.weapon.heat, 14, Look.HEAT if not disabled else Look.FAINT, 2, Look.BOLD)
