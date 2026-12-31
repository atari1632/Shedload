class_name WeaponButton
extends Button
## One of the mech's weapons: what it does, what's left in it, and whether it's ready.

const SIDES: Array[String] = ["Left", "Right", "Roof"]

var side := 0
var arm := {}

var _thumb := Thumb.new()


func _init(which: int) -> void:
	side = which
	toggle_mode = true
	focus_mode = Control.FOCUS_NONE
	theme_type_variation = "PlateButton"
	add_child(_thumb)
	resized.connect(_place)


func show_arm(new_arm: Dictionary) -> void:
	arm = new_arm
	disabled = not arm.ready
	var about := Words.attack(arm.attack)
	tooltip_text = "%s\n%s" % [arm.weapon.name, about] if not arm.weapon.is_empty() else "With nothing working on this side, the mech can still ram."
	_thumb.show_picture(null if arm.weapon.is_empty() else Kit.icon(arm.weapon.id), 2)
	_place()
	_thumb.modulate = Color(0.5, 0.52, 0.5) if disabled else Color.WHITE
	queue_redraw()


func _place() -> void:
	_thumb.position = Vector2(size.x - 78, 10)


func _draw() -> void:
	if arm.is_empty():
		return
	var ink := Look.FAINT if disabled else Look.BONE
	var bare: bool = arm.weapon.is_empty()
	var wide := size.x - 32 - (0.0 if bare else 66.0)
	var title: String = ("Ram" if bare else arm.weapon.name).to_upper()
	var down := Look.title(self, Vector2(16, 28), title, wide, 18, Look.HAZARD if not disabled else Look.FAINT)
	var about := Look.flow_in(Words.attack_short(arm.attack), Vector2(wide, 40 - down), 14)
	Look.draw_flow(self, Vector2(16, 36 + down), about, ink)
	Look.text(self, Vector2(size.x - 12, size.y - 10), str(side + 1), 14, Look.FAINT, 2, Look.BOLD)
	var state := "%s side" % SIDES[side] if side < 2 else "Roof"
	var colour := Look.FAINT
	if arm.wrecked:
		state = "Wrecked"
		colour = Look.HARM
	elif not arm.ready:
		state = "Reloading, %d more" % arm.wait if arm.wait > 1 else ("Ready next turn" if arm.wait == 1 else arm.why)
	elif not bare and arm.weapon.pulls > 1:
		state = "%s this turn" % Words.count(arm.pulls, "shot")
	Look.text(self, Vector2(16, size.y - 10), state, Look.fit(state, size.x - 100, 14, 11), colour)
	if bare:
		return
	Look.text(self, Vector2(size.x - 28, size.y - 10), "+%d heat" % arm.weapon.heat, 13, Look.HEAT if not disabled else Look.FAINT, 2, Look.BOLD)
	_draw_shots()


## What's left in the feed, a light for each shot.
func _draw_shots() -> void:
	var weapon: Dictionary = arm.weapon
	var y := size.y - 33
	if weapon.holds == 0:
		Look.text(self, Vector2(16, y + 7), "Never runs out", 12, Look.FAINT)
		return
	var most := int(ceilf(float(weapon.holds) / weapon.uses))
	var left := int(ceilf(float(arm.shots) / weapon.uses))
	var step := minf(13.0, (size.x - 100) / most)
	for i in most:
		var area := Rect2(16 + i * step, y, step - 3, 9)
		draw_rect(area, Look.HAZARD if i < left else Color("12150e"))
		draw_rect(area, Look.STEEL, false, 1)
