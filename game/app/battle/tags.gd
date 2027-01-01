class_name Tags
extends Control
## Everything written over the field, at full size so that it's easy to read: each
## enemy's armour, what a shot would do, and numbers that float up as things are hit.

var field: Field
## What the choice being looked at would do: {at (a tile), words, colour, and maybe up, in pixels}.
var previews: Array[Dictionary] = []
## Arrows from one tile to another, for shoves. A `loose` one only might happen, and is short, so
## that several from one tile don't make a cross.
var arrows: Array[Dictionary] = []
## Guns that will follow the mech to a tile: {unit, cell}.
var watching: Array[Dictionary] = []

var _floats: Array[Dictionary] = []


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(delta: float) -> void:
	for each in _floats:
		each.age += delta
	_floats = _floats.filter(func(f: Dictionary) -> bool: return f.age < f.life)
	queue_redraw()


func clear() -> void:
	previews.clear()
	arrows.clear()


## Words that rise from a tile and fade.
func rise(cell: Vector2i, words: String, colour: Color, size := 24) -> void:
	# Later ones at the same place start lower, so that none hides another.
	var together := _floats.filter(func(f: Dictionary) -> bool: return f.cell == cell and f.age < f.life * 0.8).size()
	_floats.append({"cell": cell, "words": words, "colour": colour, "size": size, "age": 0.0, "life": maxf(Motion.time(1.3), 0.7), "down": together * 30})


## Damage that adds to what's already rising from the same shot.
func tally(key: Array, cell: Vector2i, amount: int, part: String, colour: Color) -> void:
	for each in _floats:
		if each.get("key", []) == key and each.age < each.life * 0.8:
			each.amount += amount
			each.words = "-%d%s" % [each.amount, part]
			each.size = clampi(18 + int(each.amount) / 6, 18, 36)
			each.age = 0.0
			return
	rise(cell, "-%d%s" % [amount, part], colour, clampi(18 + amount / 6, 18, 36))
	_floats[-1].merge({"key": key, "amount": amount})


func _draw() -> void:
	if field == null:
		return
	for each in watching:
		if field.units.has(each.unit):
			var from := field.to_screen((field.units[each.unit] as UnitView).middle())
			draw_dashed_line(from, _over(each.cell, 40), Color(Look.OUTLINE, 0.7), 6, 14)
			draw_dashed_line(from, _over(each.cell, 40), Look.HARM, 3, 14)
	_draw_lines()
	_point_to_cache()
	for id: int in field.units:
		_badge(field.units[id])
	for arrow in arrows:
		var a := _over(arrow.from, 6)
		var b := _over(arrow.to, 6)
		if arrow.get("loose", false):
			a = a.lerp(b, 0.55)
		draw_line(a, b, Look.OUTLINE, 8)
		draw_line(a, b, arrow.colour, 4)
		var back := (a - b).normalized() * 14
		for turn: float in [-0.5, 0.5]:
			draw_line(b, b + back.rotated(turn), arrow.colour, 4)
	var rows := {}
	for each in previews:
		var row: int = rows.get(each.at, 0)
		rows[each.at] = row + 1
		Look.text_edged(self, _over(each.at, each.get("up", 62)) - Vector2(0, row * 22), each.words, 20, each.colour, 1, Look.BOLD, 7)
	for each in _floats:
		var t: float = each.age / each.life
		var at := _over(each.cell, 44) + Vector2(0, each.down - 46 * (1 - pow(1 - t, 3)))
		Look.text_edged(self, at, each.words, each.size, Color(each.colour, 1 - pow(t, 4)), 1, Look.BOLD, 7)


## A chain from whoever has hold of the mech.
func _draw_lines() -> void:
	for shown: UnitView in field.units.values():
		var holder: UnitView = field.units.get(shown.unit.get("held_by", -1))
		if holder == null or shown.ghost:
			continue
		var from := field.to_screen(holder.middle())
		var to := field.to_screen(shown.middle())
		draw_line(from, to, Look.OUTLINE, 9)
		draw_dashed_line(from, to, Color("c9ced4"), 5, 9)


## An arrow at the edge of the view, towards the nearest cache if none is in sight.
func _point_to_cache() -> void:
	var there := Vector2.INF
	for cell: Vector2i in field.caches:
		var at := _over(cell, 10)
		if Rect2(0, 0, size.x, size.y - 200).has_point(at):      # The rest is under the panels.
			return
		if at.distance_to(size / 2) < there.distance_to(size / 2):
			there = at
	if there == Vector2.INF:
		return
	# Clear of the panels.
	var at := there.clamp(Vector2(30, 160), Vector2(size.x - 30, size.y - 230))
	var way := (there - at).normalized()
	var side := way.orthogonal() * 11
	for grown: Array in [[5.0, Look.OUTLINE], [0.0, Look.HAZARD]]:
		var by: float = grown[0]
		draw_colored_polygon(PackedVector2Array([at + way * (14 + by), at - way * (8 + by) + side * (1 + by / 11), at - way * (8 + by) - side * (1 + by / 11)]), grown[1])


## A point above a tile, in this control's pixels.
func _over(cell: Vector2i, up: float) -> Vector2:
	return field.to_screen(Compass.middle(cell, maxf(field.height(cell), 0.0))) - Vector2(0, up)


## On whoever can't be hurt while a friend is covering them.
func _shield(at: Vector2) -> void:
	for layer: Array in [[12.0, Look.OUTLINE], [9.0, Look.GUARD]]:
		var r: float = layer[0]
		draw_colored_polygon(PackedVector2Array([at + Vector2(-r * 0.85, -r), at + Vector2(r * 0.85, -r), at + Vector2(r * 0.85, r * 0.15), at + Vector2(0, r * 1.15), at + Vector2(-r * 0.85, r * 0.15)]), layer[1])


## What's left of an enemy's body. Your own mech has a panel instead.
func _badge(shown: UnitView) -> void:
	if shown.id == 0 or shown.ghost:
		return
	var at := field.to_screen(shown.top())
	if not Rect2(Vector2.ZERO, size).grow(80).has_point(at):
		return
	var words := str(shown.unit.armour.body)
	var wide := 34.0 if shown.unit.full.body > 99 else 28.0
	var area := Rect2(at - Vector2(wide / 2, 20), Vector2(wide, 21))
	draw_rect(area.grow(1), Look.OUTLINE)
	draw_rect(area, Color("3c5b2c") if shown.unit.ours else Color("7d2f1e") if shown.unit.awake else Color("4a4d40"))
	var full: float = shown.unit.full.body
	draw_rect(Rect2(area.position + Vector2(0, 17), Vector2(wide * shown.unit.armour.body / maxf(full, 1), 4)), Look.MEND if shown.unit.ours else Look.HARM if shown.unit.awake else Look.FAINT)
	if shown.unit.carries.any(func(id: String) -> bool: return Kit.one(id).rare):
		Kit.star(self, area.position + Vector2(-10, 10), 10)
	elif not shown.unit.carries.is_empty() and shown.unit.rig.is_empty():
		Kit.crate(self, area.position + Vector2(-11, 10))
	Look.text(self, at - Vector2(0, 6), words, 16, Look.BONE, 1, Look.BOLD)
	if not shown.unit.awake:
		Look.text_edged(self, at - Vector2(-18, 14), "z", 16, Look.FAINT, 0, Look.BOLD)
	var x := area.end.x + 2
	if shown.unit.covered:
		_shield(Vector2(x + 12, area.position.y + 10))
		x += 26
	for what: String in Words.AILMENTS:
		var much: int = shown.unit.acid.body if what == "acid" else int(shown.unit[what])
		var icon := Thumb.icon(Words.AILMENTS[what])
		if much > 0 and icon != null:
			draw_texture_rect(icon, Rect2(x, area.position.y - 4, 28, 28), false)
			x += 26
