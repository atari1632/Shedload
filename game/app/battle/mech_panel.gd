class_name MechPanel
extends Control
## The player's mech from above, facing up: what's left of each part, and what the next
## enemy turn would take. Beside it, heat and moves.

const PLACES := {
	"chassis": Rect2(44, 118, 92, 40),
	"body": Rect2(56, 36, 68, 78),
	"left": Rect2(12, 28, 40, 86),
	"right": Rect2(128, 28, 40, 86),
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
		var name_of: String = {"left": "L", "right": "R", "body": "BODY", "chassis": "BASE"}[part]
		if mech.full[part] == 0:
			Look.stencil(self, middle + Vector2(0, 5), "NONE", 13, Look.FAINT, 1)
			continue
		if part != "chassis":
			Look.stencil(self, Vector2(middle.x, PLACES[part].position.y + 18), name_of, 13, Look.FAINT, 1)
		if mech.armour[part] == 0:
			Look.stencil(self, middle + Vector2(0, 8), "OUT", 16, Look.HARM, 1)
			continue
		Look.text(self, middle + Vector2(0, 9), str(mech.armour[part]), 26, Look.BONE, 1, Look.BOLD)
		if lost > 0:
			var at := middle + (Vector2(30, 9) if part == "chassis" else Vector2(0, 30))
			Look.text_edged(self, at, "-%d" % lost, 19, Look.HARM, 1, Look.BOLD)
	_draw_gauges()


func _draw_gauges() -> void:
	const X := 190.0
	Look.stencil(self, Vector2(X, 34), "HEAT", 15, Look.FAINT)
	Look.text(self, Vector2(size.x - 18, 34), "%d of %d" % [view.heat, view.heat_limit], 16, Look.BONE, 2, Look.BOLD)
	var wide: float = (size.x - 18 - X) / view.heat_limit
	for i: int in view.heat_limit:
		var box := Rect2(X + i * wide, 42, wide - 2, 16)
		var colour := Color("12150e")
		if i < view.heat:
			colour = Look.HEAT
		elif i < view.heat + adding:
			colour = Look.LAMP
		draw_rect(box, colour)
		draw_rect(box, Look.STEEL, false, 1)
	var over: int = view.heat + adding - view.heat_limit
	if adding > 0 and over > 0:
		Look.text(self, Vector2(X, 76), "%d too hot: that weapon loses %d" % [over, over], 14, Look.HARM)
	else:
		Look.text(self, Vector2(X, 76), "Cools %d a turn" % view.cooling, 14, Look.FAINT)
	Look.stencil(self, Vector2(X, 110), "MOVES", 15, Look.FAINT)
	Look.text(self, Vector2(size.x - 18, 110), "%d of %d" % [view.moves, view.full_moves], 16, Look.BONE, 2, Look.BOLD)
	for i: int in maxi(view.full_moves, 1):
		var box := Rect2(X + i * 24, 118, 20, 14)
		draw_rect(box, Look.GUARD if i < view.moves else Color("12150e"))
		draw_rect(box, Look.STEEL, false, 1)
