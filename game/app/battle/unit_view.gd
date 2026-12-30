class_name UnitView
extends Node2D
## One machine on the field. It only shows what it's told: `show_as` puts it where the
## rules say, and the battle screen moves it there a tile at a time.
##
## It's painted if all of its parts are (see `Painted`), and made of blocks if not.

## How far it goes in one round of its walk, in tiles.
const STRIDE := 2.0
const WRECKED := Color(0.36, 0.33, 0.33)
## A chassis at least this wide hides the ground next to it.
const BROAD := 48.0
## Pictures of smoke a second.
const PUFFS := 8.0

var id := 0
var cell := Vector2i.ZERO
var facing := 0
## The rules' own view of it, kept up to date as hits land.
var unit := {}
## Where it's drawn, in tiles and pixels up. It differs from `cell` while it moves.
var place := Vector2.ZERO:
	set(value):
		_gone += place.distance_to(value)
		place = value
		_put()
var up := 0.0:
	set(value):
		up = value
		_put()
var flash := 0.0:
	set(value):
		flash = value
		_tint()
## A see-through one shows where the mech would end up.
var ghost := false
## One that's only on show has no shadow, and nothing on the ground to say where it faces.
var posed := false
## What a shield dome will still take. There's a bubble round it while there's any.
var dome := 0:
	set(value):
		dome = value
		_bubble.visible = dome > 0
		_bubble.queue_redraw()
## Pushes an arm back, as it fires: "left" or "right" to pixels on screen.
var kick := {}:
	set(value):
		kick = value
		_picture.queue_redraw()

var _drawn: Array = []
## Arms that point another way than the rest.
var _ways := {}
var _pieces: Array[Painted.Piece] = []
## What's painted is drawn by itself, so that a flash leaves its shadow alone.
var _picture := Node2D.new()
## A pointer on the ground, because which way it faces decides what gets hit.
var _pointer := Node2D.new()
## Wrecked parts smoke.
var _smoke := Node2D.new()
var _bubble := Node2D.new()
var _puffs := randf() * 8.0
var _gone := 0.0
var _walking := false
var _bob := randf() * TAU


func _init() -> void:
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://app/battle/tint.gdshader")
	_picture.material = paint
	_picture.draw.connect(_draw_picture)
	_pointer.draw.connect(_draw_pointer)
	add_child(_pointer)
	add_child(_picture)
	_smoke.draw.connect(_draw_smoke)
	add_child(_smoke)
	_bubble.draw.connect(_draw_bubble)
	_bubble.hide()
	add_child(_bubble)


func show_as(from: Dictionary, height: float) -> void:
	unit = from.duplicate(true)
	id = unit.id
	cell = unit.cell
	facing = unit.facing
	_ways.clear()
	place = Vector2(cell) + Vector2(0.5, 0.5)
	up = height
	_gone = 0.0
	stand_at(cell)
	rebuild()


func turn(way: int) -> void:
	if facing != way:
		facing = way
		rebuild()


## Points one arm somewhere else, to fire to its own side, until `level_arms`.
func turn_arm(slot: String, way: int) -> void:
	if way != facing:
		_ways[slot] = way
		rebuild()


func level_arms() -> void:
	kick = {}
	if not _ways.is_empty():
		_ways.clear()
		rebuild()


## Whether it's in the middle of a walk. It stands still otherwise, even when pushed.
func walk(on: bool) -> void:
	if on and not _walking:
		_gone = 0.0
	_walking = on
	_picture.queue_redraw()


## The parts are put together once here, not every time it's drawn.
func rebuild() -> void:
	_pieces = Painted.of(unit, facing, _ways)
	_drawn = [] if painted() else Blocks.sorted(Models.of(unit).map(func(b: Models.Block) -> Models.Block: return b.turned(facing)))
	modulate.a = 0.5 if ghost and not painted() else 1.0
	if ghost and _picture.get_parent() == self:
		# All its parts fade as one, so that they don't show through each other.
		var together := CanvasGroup.new()
		together.self_modulate.a = 0.55
		add_child(together)
		_picture.reparent(together, false)
	_tint()


func painted() -> bool:
	return not _pieces.is_empty()


## The space it takes up, from the middle of its tile.
func bounds() -> Rect2:
	if painted():
		return Painted.bounds(_pieces)
	return Rect2(-20, -_height() - 8, 40, _height() + 16)


## Where a shot leaves an arm, on the field.
func muzzle(slot := "body") -> Vector2:
	var at := Painted.muzzle(_pieces, slot)
	return position + (at if at != Vector2.INF else Vector2(0, -24))


## Draws it over everything on tiles that are no nearer than this one.
func stand_at(where: Vector2i) -> void:
	z_index = Iso.depth(where) * Field.LAYERS + Field.STANDING


## The top of its head, for whatever is written over it.
func top() -> Vector2:
	return position - Vector2(0, 14 + _height())


func _height() -> float:
	if painted():
		return -Painted.bounds(_pieces).position.y - 8
	return _drawn.reduce(func(most: float, b: Models.Block) -> float: return maxf(most, b.hi.z), 0.0)


func _put() -> void:
	position = Iso.at(place, up).round()
	if _walking:
		_picture.queue_redraw()


func _process(delta: float) -> void:
	if not Motion.idles() or ghost or unit.is_empty() or not unit.awake:
		return
	if _smoke.visible:
		var puff := int(_puffs)
		_puffs += delta * PUFFS
		if int(_puffs) != puff:
			_smoke.queue_redraw()
	var before := roundf(sin(_bob))
	_bob += delta * 3.0
	if roundf(sin(_bob)) != before:
		_tint()


## What's mixed into all of it: white when it's hit, and dark while it's asleep.
func _mixed_in() -> Color:
	return Color(1, 1, 1, flash) if unit.get("awake", true) else Color(0.12, 0.15, 0.1, 0.45)


func _tint() -> void:
	(_picture.material as ShaderMaterial).set_shader_parameter("tint", _mixed_in())
	_picture.queue_redraw()
	_smoke.visible = painted() and not ghost and not _broken().is_empty()
	_smoke.queue_redraw()
	_pointer.visible = not posed and not _is_target()
	# It lies on the next tile. If that one is nearer, its ground is drawn after this machine.
	_pointer.z_index = Field.LAYERS - 1 if not Painted.from_behind(facing) else 0
	_pointer.queue_redraw()
	queue_redraw()


func _draw() -> void:
	var pen := Blocks.new()
	if not ghost and not posed:
		if painted():
			_shadow(pen)
		else:
			pen.floor_piece(Vector2(-0.36, -0.36), Vector2(0.36, 0.36), 0, Color(0, 0, 0, 0.28))
	pen.tint = _mixed_in()
	# Everything off the ground sways by a pixel.
	var sway := Vector3(0, 0, _sway())
	for b: Models.Block in _drawn:
		var lift := sway if b.lo.z >= 12 else Vector3.ZERO
		pen.box(b.lo + lift, b.hi + lift, b.colour)
	pen.flush(self)


func _draw_pointer() -> void:
	var pen := Blocks.new()
	var step := Vector2(Iso.ahead(facing))
	var side := step.orthogonal()
	var out := Vector2.ZERO
	if painted():
		out = step * (0.46 if _pieces[0].filled.size.x >= BROAD else 0.2)
	var ink := Look.HAZARD if unit.get("ours", id == 0) else Look.HARM
	pen.quad(Iso.at(out + step * 0.66), Iso.at(out + step * 0.44 + side * 0.24), Iso.at(out + step * 0.52), Iso.at(out + step * 0.44 - side * 0.24), ink)
	pen.flush(_pointer)


func _sway() -> float:
	return maxf(roundf(sin(_bob)), 0.0) if Motion.idles() and not _is_target() else 0.0


## Something on the test range, which neither faces anywhere nor breathes.
func _is_target() -> bool:
	return id != 0 and unit.get("attack", {}).is_empty()


## A round one, as wide as it stands.
func _shadow(pen: Blocks) -> void:
	var wide := clampf(bounds().size.x * 0.36, 14.0, 21.0)
	var y := -roundf(wide / 2)
	while y < wide / 2:
		var half := roundf(sqrt(maxf(1.0 - pow(y / (wide / 2), 2), 0.0)) * wide)
		pen.speck(Vector2(-half, y), Vector2(half * 2, 1), Color(0.04, 0.05, 0.02, 0.34))
		y += 1


func _draw_picture() -> void:
	if not painted():
		return
	var paint := {}
	for slot in _broken():
		paint[slot] = WRECKED
	var frames := _pieces[0].frames
	var frame := 0
	var lift := _sway()
	if _walking and frames > 1:
		frame = 1 + int(fposmod(_gone / STRIDE, 1.0) * (frames - 1))
		lift = 0.0
	Painted.draw(_picture, _pieces, paint, frame, lift, kick)


## The parts that no longer work. A machine that's all one part is gone by then.
func _broken() -> Array[String]:
	var all: Array[String] = []
	for slot: String in unit.get("armour", {}):
		if unit.armour[slot] <= 0 and not unit.rig.is_empty():
			all.append(slot)
	return all


func _draw_bubble() -> void:
	var area := bounds().grow(7)
	var middle := area.get_center()
	for ring: Array in [[1.0, Color(Look.GUARD, 0.2)], [0.8, Color(Look.GUARD, 0.1)]]:
		var points := PackedVector2Array()
		for i in 28:
			points.append(middle + Vector2.from_angle(TAU * i / 28) * area.size / 2 * ring[0])
		_bubble.draw_colored_polygon(points, ring[1])
		points.append(points[0])
		_bubble.draw_polyline(points, Color(Look.GUARD, 0.85 if ring[0] == 1.0 else 0.25), 1)
	_bubble.draw_rect(Rect2(middle + area.size * Vector2(-0.24, -0.34), Vector2(6, 3)), Color(1, 1, 1, 0.8))


func _draw_smoke() -> void:
	var sheet := Art.picture("effects/smoke")
	if sheet == null:
		return
	var side := float(sheet.get_height())
	var frames := int(sheet.get_width() / side)
	var broken := _broken()
	for piece in _pieces:
		if not broken.has(piece.slot) or piece.extra != "":
			continue
		# An arm smokes at its shoulder, and a chassis from its rear end.
		var from := piece.at
		if piece.slot == "chassis":
			from = piece.shown().get_center() + Vector2(piece.filled.size.x * (0.28 if piece.flip else -0.28), 0)
		var frame := (int(_puffs) + broken.find(piece.slot) * 3) % frames
		_smoke.draw_texture_rect_region(sheet, Rect2((from - Vector2(side / 2 - 3, side - 4)).round(), Vector2(side, side)), Rect2(frame * side, 0, side, side))
