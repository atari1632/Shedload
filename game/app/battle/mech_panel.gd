class_name MechPanel
extends Control
## The player's mech from above, facing up: what's left of each part, and what the next
## enemy turn would take. Beside it, heat and moves.

const PLACES := {
	"chassis": Rect2(44, 118, 92, 40),
	"body": Rect2(56, 36, 68, 78),
	"left": Rect2(12, 28, 40, 86),
	"right": Rect2(128, 28, 40, 86),
	"roof": Rect2(70, 86, 40, 26),
}

var view := {}
## What ending the turn would cost, from the rules.
var losses := {}
## Heat that the weapon being aimed would add.
var adding := 0

## The last that was seen of it, for when there's nothing left.
var _mech := {}


func _init() -> void:
	custom_minimum_size = Vector2(376, 172)
	tooltip_text = "Hits from the front land on the body, from a side on that side's weapon, and from behind on the chassis. Lose the body and you lose the battle."


func show_view(new_view: Dictionary, new_losses: Dictionary) -> void:
	view = new_view
	losses = new_losses
	if not view.units.is_empty() and view.units[0].id == 0:
		_mech = view.units[0]
	elif not _mech.is_empty():
		_mech = _mech.duplicate(true)
		_mech.armour.body = 0
	queue_redraw()


func _draw() -> void:
	draw_style_box(get_theme_stylebox("panel", "PanelContainer"), Rect2(Vector2.ZERO, size))
	if _mech.is_empty():
		return
	var mech := _mech
	var pen := Ink.new()
	for part: String in PLACES:
		var full: int = mech.full[part]
		if part == "roof" and full == 0:
			continue
		var left: int = mech.armour[part]
		var colour := Color("42463a")
		if left > 0:
			colour = Color("8a6a2a").lerp(Color("6c7f44"), float(left) / maxf(full, 1))
		pen.poly(Ink.cut(PLACES[part], 8), colour.lightened(0.05), colour.darkened(0.2))
		pen.stroke(Ink.cut(PLACES[part], 8), 2, Look.HARM if losses.get(part, 0) > 0 else Look.STEEL, true)
	pen.poly([Vector2(90, 14), Vector2(99, 26), Vector2(81, 26)], Look.HAZARD)
	pen.flush(self)
	for part: String in PLACES:
		var middle: Vector2 = PLACES[part].get_center()
		var lost: int = losses.get(part, 0)
		var name_of: String = {"left": "L", "right": "R", "body": "BODY", "chassis": "BASE", "roof": "ROOF"}[part]
		if part == "roof":
			if mech.full.roof > 0:
				Look.text(self, middle + Vector2(0, 5), str(mech.armour.roof), 14, Look.BONE if mech.armour.roof > 0 else Look.HARM, 1, Look.BOLD)
			continue
		if mech.full[part] == 0:
			Look.stencil(self, middle + Vector2(0, 5), "NONE", 13, Look.FAINT, 1)
			continue
		if part != "chassis":
			Look.stencil(self, Vector2(middle.x, PLACES[part].position.y + 18), name_of, 13, Look.FAINT, 1)
		if mech.armour[part] == 0:
			Look.stencil(self, middle + Vector2(0, 8), "OUT", 16, Look.HARM, 1)
			continue
		Look.text(self, middle + Vector2(0, 9), str(mech.armour[part]), 19 if part in ["left", "right"] else 24, Look.BONE, 1, Look.BOLD)
		if lost > 0:
			var at := middle + (Vector2(32, 9) if part == "chassis" else Vector2(0, 30))
			Look.text_edged(self, at, "-%d" % lost, 17, Look.HARM, 1, Look.BOLD)
	_draw_gauges()


func _draw_gauges() -> void:
	const X := 190.0
	Look.stencil(self, Vector2(X, 34), "HEAT", 15, Look.FAINT)
	Look.text(self, Vector2(size.x - 18, 34), "%d of %d" % [view.heat, view.heat_limit], 16, Look.BONE, 2, Look.BOLD)
	var bar := Rect2(X, 42, size.x - 18 - X, 16)
	var most := float(maxi(maxi(view.heat + adding, view.heat_limit), 1))
	draw_rect(bar, Color("12150e"))
	draw_rect(Rect2(bar.position, Vector2(bar.size.x * view.heat / most, bar.size.y)), Look.HEAT)
	draw_rect(Rect2(bar.position + Vector2(bar.size.x * view.heat / most, 0), Vector2(bar.size.x * adding / most, bar.size.y)), Look.LAMP)
	# A notch for every ten, and a thick one where it gets too hot.
	for i in range(10, int(most), 10):
		draw_line(bar.position + Vector2(bar.size.x * i / most, 0), bar.position + Vector2(bar.size.x * i / most, bar.size.y), Look.OUTLINE, 1)
	draw_rect(bar, Look.STEEL, false, 1)
	var limit: float = bar.position.x + bar.size.x * view.heat_limit / most
	draw_line(Vector2(limit, 38), Vector2(limit, 62), Look.HARM, 3)
	var over: int = view.heat + adding - view.heat_limit
	if adding > 0 and over > 0:
		Look.text(self, Vector2(X, 78), "%d too hot: that weapon loses %d" % [over, over], 13, Look.HARM)
	elif view.strain > 0:
		Look.text(self, Vector2(X, 78), "Cools %d, less %d for power" % [view.cooling, view.strain], 13, Look.HARM)
	else:
		Look.text(self, Vector2(X, 78), "Cools %d a turn" % view.cooling, 14, Look.FAINT)
	Look.stencil(self, Vector2(X, 110), "MOVES", 15, Look.FAINT)
	Look.text(self, Vector2(size.x - 18, 110), "%d of %d" % [view.moves, view.full_moves], 16, Look.BONE, 2, Look.BOLD)
	var step := minf(24.0, (size.x - 14 - X) / maxi(view.full_moves, 1))
	for i: int in maxi(view.full_moves, 1):
		var box := Rect2(X + i * step, 118, step - 4, 14)
		draw_rect(box, Look.GUARD if i < view.moves else Color("12150e"))
		draw_rect(box, Look.STEEL, false, 1)
