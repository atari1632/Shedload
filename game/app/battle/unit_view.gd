class_name UnitView
extends Node2D
## One machine on the field. It only shows what it's told: `show_as` puts it where the
## rules say, and the battle screen moves it there a tile at a time.

var id := 0
var cell := Vector2i.ZERO
var facing := 0
## The rules' own view of it, kept up to date as hits land.
var unit := {}
## Where it's drawn, in tiles and pixels up. It differs from `cell` while it moves.
var place := Vector2.ZERO:
	set(value):
		place = value
		_put()
var up := 0.0:
	set(value):
		up = value
		_put()
var flash := 0.0:
	set(value):
		flash = value
		queue_redraw()
## A see-through one shows where the mech would end up.
var ghost := false
## One that's only on show has no shadow, and nothing on the ground to say where it faces.
var posed := false

var _drawn: Array = []
var _bob := randf() * TAU


func show_as(from: Dictionary, height: float) -> void:
	unit = from.duplicate(true)
	id = unit.id
	cell = unit.cell
	facing = unit.facing
	place = Vector2(cell) + Vector2(0.5, 0.5)
	up = height
	modulate.a = 0.5 if ghost else 1.0
	stand_at(cell)
	rebuild()


func turn(way: int) -> void:
	if facing != way:
		facing = way
		rebuild()


## The parts are sorted once here, not every time it's drawn.
func rebuild() -> void:
	_drawn = Blocks.sorted(Models.of(unit).map(func(b: Models.Block) -> Models.Block: return b.turned(facing)))
	queue_redraw()


## Draws it over everything on tiles that are no nearer than this one.
func stand_at(where: Vector2i) -> void:
	z_index = Iso.depth(where) * Field.LAYERS + Field.STANDING


## The top of its head, for whatever is written over it.
func top() -> Vector2:
	return position - Vector2(0, 14 + _height())


func _height() -> float:
	return _drawn.reduce(func(most: float, b: Models.Block) -> float: return maxf(most, b.hi.z), 0.0)


func _put() -> void:
	position = Iso.at(place, up).round()


func _process(delta: float) -> void:
	if not Motion.idles() or ghost or unit.is_empty() or not unit.awake:
		return
	var before := roundf(sin(_bob))
	_bob += delta * 3.0
	if roundf(sin(_bob)) != before:
		queue_redraw()


func _draw() -> void:
	var pen := Blocks.new()
	if not ghost and not posed:
		pen.floor_piece(Vector2(-0.36, -0.36), Vector2(0.36, 0.36), 0, Color(0, 0, 0, 0.28))
	# A pointer on the ground, because which way it faces decides what gets hit.
	var step := Vector2(Iso.ahead(facing)) * (0.0 if posed else 1.0)
	var side := step.orthogonal()
	var ink := Look.HAZARD if id == 0 else Look.HARM
	pen.quad(Iso.at(step * 0.66), Iso.at(step * 0.44 + side * 0.24), Iso.at(step * 0.52), Iso.at(step * 0.44 - side * 0.24), ink)
	pen.tint = Color(1, 1, 1, flash)
	if not unit.awake:
		pen.tint = Color(0.12, 0.15, 0.1, 0.45)
	# Everything off the ground sways by a pixel.
	var sway := Vector3(0, 0, maxf(roundf(sin(_bob)), 0.0)) if Motion.idles() else Vector3.ZERO
	for b: Models.Block in _drawn:
		var lift := sway if b.lo.z >= 12 else Vector3.ZERO
		pen.box(b.lo + lift, b.hi + lift, b.colour)
	pen.flush(self)
