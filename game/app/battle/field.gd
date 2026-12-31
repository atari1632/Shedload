class_name Field
extends SubViewportContainer
## The map and everything on it, drawn in small pixels and shown at double size.
##
##     field.build(game.map_size(), game.tiles())
##     field.sync(game.view().units)
##     field.reach = {Vector2i(3, 4): 2}      ## then field.mark()
##
## Ground, marks and machines are drawn tile row by tile row, from far to near, so that a
## ledge hides what's behind it. The battle screen decides what is marked.

## Each row of tiles has this many layers, in this order.
enum { GROUND, MARKS, STANDING, LAYERS }

const GRASS := Color("66793c")
const GRASS_HIGH := Color("7d8f49")
const ROAD := Color("7b7769")
const MUD := Color("5d4934")
const WATER := Color("3a6d78")
const EARTH := Color("6b5338")
const WET := -5.0
const EDGE := -30.0
const THREAT := Color("f0402a")

## What's marked. Call `mark` after changing any of them.
var reach := {}           ## Tile to moves. Where the mech can go.
var danger := {}          ## Tile to damage.
var picked_out := {}      ## The same, for the enemy being looked at.
var aims := {}            ## Tiles a weapon could cover.
var covered := {}         ## Tiles the current aim covers.
var path: Array = []
## Caches still to be opened.
var caches := {}
## Components that were dropped: tile to a list of their ids.
var drops := {}
## What's lying on the ground: tile to a list of "fire", "acid", "smoke" and "mine".
var hazards := {}
var hover := Vector2i(-1, -1)
var far_edge := false     ## Whether the far edge is the goal.
## The kind of country, as in `Biome`. Set it before `build`.
var biome := Biome.PLAIN:
	set(value):
		biome = Biome.look(value)
		_weather.kind = Biome.of(biome).air

var units := {}           ## Id to UnitView.
var ghost: UnitView
var size_in_tiles := Vector2i.ZERO
## The point of the map in the middle of the view.
var looking_at := Vector2.ZERO
var goal := Vector2.ZERO

var _tiles := PackedInt32Array()
var _thin := {}
var _view := SubViewport.new()
var _world := Node2D.new()
var _ground: Array[Node2D] = []
var _marks: Array[Node2D] = []
var _effects := Node2D.new()
var _weather := Weather.new()
var _playing: Array[Dictionary] = []


func _init() -> void:
	stretch = true
	stretch_shrink = 2
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view.transparent_bg = false
	_view.handle_input_locally = false
	_view.gui_disable_input = true
	_view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(_view)
	_view.add_child(_world)
	_weather.z_index = RenderingServer.CANVAS_ITEM_Z_MAX
	_view.add_child(_weather)
	_effects.z_index = RenderingServer.CANVAS_ITEM_Z_MAX
	_effects.draw.connect(_draw_effects)


# ---- The map ----

func build(map_size: Vector2i, tiles: PackedInt32Array) -> void:
	size_in_tiles = map_size
	_tiles = tiles
	for child in _world.get_children():
		_world.remove_child(child)
		if child != _effects:
			child.queue_free()
	units.clear()
	_ground.clear()
	_marks.clear()
	_playing.clear()
	var rows := {}
	for i in tiles.size():
		var cell := Vector2i(i % map_size.x, i / map_size.x)
		var depth := Iso.depth(cell)
		if not rows.has(depth):
			rows[depth] = []
		rows[depth].append(cell)
	for depth: int in rows:
		_ground.append(_row(rows[depth], depth * LAYERS + GROUND, _draw_ground))
		_ground.append(_row(rows[depth], depth * LAYERS + STANDING, _draw_trees))
		_marks.append(_row(rows[depth], depth * LAYERS + MARKS, _draw_marks))
	ghost = UnitView.new()
	ghost.ghost = true
	ghost.visible = false
	_world.add_child(ghost)
	_world.add_child(_effects)


func _row(cells: Array, layer: int, how: Callable) -> Node2D:
	var row := Node2D.new()
	row.z_index = layer
	row.draw.connect(how.bind(row, cells))
	_world.add_child(row)
	return row


## New tiles, once something has been felled or crushed.
func change_tiles(tiles: PackedInt32Array) -> void:
	if tiles != _tiles:
		_tiles = tiles
		for row in _ground:
			row.queue_redraw()


func mark() -> void:
	for row in _marks:
		row.queue_redraw()


func has(cell: Vector2i) -> bool:
	return Rect2i(Vector2i.ZERO, size_in_tiles).has_point(cell)


## 0 grass, 1 road, 2 mud, 3 water, or -1 off the map.
func ground(cell: Vector2i) -> int:
	return _tiles[cell.y * size_in_tiles.x + cell.x] & 3 if has(cell) else -1


## 0 clear, 1 scrub, 2 tree, 3 rock.
func feature(cell: Vector2i) -> int:
	return _tiles[cell.y * size_in_tiles.x + cell.x] >> 2 & 3 if has(cell) else 0


func high(cell: Vector2i) -> bool:
	return has(cell) and _tiles[cell.y * size_in_tiles.x + cell.x] >> 4 & 1 == 1


func ramp(cell: Vector2i) -> bool:
	return has(cell) and _tiles[cell.y * size_in_tiles.x + cell.x] >> 5 & 1 == 1


## How far up the ground is, where something stands.
func height(cell: Vector2i) -> float:
	if not has(cell):
		return 0.0
	if high(cell):
		return Iso.LEDGE
	if ramp(cell):
		return Iso.LEDGE / 2
	return WET if ground(cell) == 3 else 0.0


## Caches still to be opened, by tile.
func show_caches(cells: Array) -> void:
	caches.clear()
	for cell: Vector2i in cells:
		caches[cell] = true
	for row in _ground:
		row.queue_redraw()


## `list` is as the rules give it: {cell, piece}.
func show_drops(list: Array) -> void:
	drops.clear()
	for each: Dictionary in list:
		drop(each.cell, each.piece, true)
	for row in _ground:
		row.queue_redraw()


## Puts one component on the ground, or takes it away.
func drop(cell: Vector2i, piece: String, there: bool) -> void:
	var here: Array = drops.get(cell, [])
	if there:
		here.append(piece)
	else:
		here.erase(piece)
	drops[cell] = here
	if here.is_empty():
		drops.erase(cell)
	for row in _ground:
		row.queue_redraw()


## `list` is as the rules give it: {cell, what, turns, ours}.
func show_hazards(list: Array) -> void:
	hazards.clear()
	for each: Dictionary in list:
		lay(each.cell, each.what, true)
	for row in _ground:
		row.queue_redraw()


## Puts one thing on the ground, or clears it.
func lay(cell: Vector2i, what: String, there: bool) -> void:
	var here: Array = hazards.get(cell, [])
	if there and not here.has(what):
		here.append(what)
	elif not there:
		here.erase(what)
	hazards[cell] = here
	for row in _ground:
		row.queue_redraw()


# ---- The view ----

func _process(delta: float) -> void:
	looking_at = goal if Motion.off() else looking_at.lerp(goal, 1.0 - exp(-delta * 7.0))
	_world.position = (Vector2(_view.size) / 2 - looking_at).round()
	_weather.area = Vector2(_view.size)
	if not _playing.is_empty():
		for effect in _playing:
			effect.age += delta
		_playing = _playing.filter(func(e: Dictionary) -> bool: return e.age < e.life)
		_effects.queue_redraw()


## Turns the view to a tile. Straight there if `now`.
func look(cell: Vector2i, now := false) -> void:
	aim_at(Iso.middle(cell) + Vector2(0, 34))
	if now:
		looking_at = goal


## The view never leaves the map altogether.
func aim_at(point: Vector2) -> void:
	var place := Iso.back(point)
	goal = Iso.at(place.clamp(Vector2.ZERO, Vector2(size_in_tiles)))


## Shows the map at 1, 2 or 3 times its size.
func zoom(step: int) -> void:
	stretch_shrink = clampi(stretch_shrink + step, 1, 3)


## From the map's own pixels to this control's, and the other way.
func to_screen(point: Vector2) -> Vector2:
	return (point + _world.position) * stretch_shrink


func from_screen(point: Vector2) -> Vector2:
	return point / stretch_shrink - _world.position


## The tile under a point on screen, or (-1, -1).
func tile_at(point: Vector2) -> Vector2i:
	var p := from_screen(point)
	for up: float in [Iso.LEDGE, Iso.LEDGE / 2, 0.0]:
		var cell := Vector2i(Iso.back(p + Vector2(0, up)).floor())
		if has(cell) and maxf(height(cell), 0.0) == up:
			return cell
	return Vector2i(-1, -1)


# ---- Machines ----

## Makes the machines match the rules' list of them.
func sync(list: Array) -> void:
	var here := {}
	for unit: Dictionary in list:
		here[unit.id] = true
		if not units.has(unit.id):
			add_unit(unit)
		(units[unit.id] as UnitView).show_as(unit, height(unit.cell))
	for id: int in units.keys():
		if not here.has(id):
			remove_unit(id)
	thin_out(units.values().map(func(u: UnitView) -> Vector2i: return u.cell))


## Trees and walls just in front of these tiles turn see-through.
func thin_out(cells: Array) -> void:
	var near := 1 if Iso.down else -1
	var thin := {}
	for cell: Vector2i in cells:
		for step: Vector2i in [Vector2i(near, 0), Vector2i(0, 1), Vector2i(near, 1)]:
			thin[cell + step] = true
	if thin != _thin:
		_thin = thin
		for row in _ground:
			row.queue_redraw()


func add_unit(unit: Dictionary) -> UnitView:
	var made := UnitView.new()
	_world.add_child(made)
	made.show_as(unit, height(unit.cell))
	units[unit.id] = made
	return made


func remove_unit(id: int) -> void:
	if units.has(id):
		units[id].queue_free()
		units.erase(id)


## Where what's shown and what's true differ. Tests call it, once the moves have been
## played and before `sync` puts everything right.
func drift(list: Array) -> Array[String]:
	var wrong: Array[String] = []
	var seen := {}
	for unit: Dictionary in list:
		seen[unit.id] = true
		if not units.has(unit.id):
			wrong.append("%s isn't shown" % unit.name)
			continue
		var shown: UnitView = units[unit.id]
		if shown.cell != unit.cell or shown.facing != unit.facing or shown.place != Vector2(unit.cell) + Vector2(0.5, 0.5):
			wrong.append("%s is shown at %s facing %d, but is at %s facing %d" % [unit.name, shown.cell, shown.facing, unit.cell, unit.facing])
		if shown.unit.armour != unit.armour:
			wrong.append("%s is shown with %s, but has %s" % [unit.name, shown.unit.armour, unit.armour])
	for id: int in units:
		if not seen.has(id):
			wrong.append("%s is still shown" % units[id].unit.name)
	return wrong


# ---- Drawing the ground ----

## The same small random number every time for one tile.
static func _luck(cell: Vector2i, which: int) -> float:
	return float(posmod(hash(Vector3i(cell.x, cell.y, which)), 1000)) / 1000.0


func _draw_ground(row: Node2D, cells: Array) -> void:
	var pen := Blocks.new()
	if Ground.painted():
		for cell: Vector2i in cells:
			Ground.draw(row, self, cell)
			_draw_grid(pen, cell)
		pen.flush(row)
		return
	for cell: Vector2i in cells:
		_draw_tile(pen, cell)
	pen.flush(row)


func _colour(cell: Vector2i) -> Color:
	match ground(cell):
		1: return ROAD.lightened(_luck(cell, 1) * 0.06)
		2: return MUD.lightened(_luck(cell, 1) * 0.07)
		3: return WATER
	return (GRASS_HIGH if high(cell) else GRASS).lightened(_luck(cell, 1) * 0.09)


func _draw_tile(pen: Blocks, cell: Vector2i) -> void:
	var a := Vector2(cell)
	var b := a + Vector2.ONE
	var up := 0.0 if ramp(cell) else height(cell)
	var colour := _colour(cell)
	# What shows of its two near sides.
	for side: Vector2i in [Vector2i(1 if Iso.down else -1, 0), Vector2i(0, 1)]:
		var next := cell + side
		var low := EDGE if not has(next) else (0.0 if ramp(next) else height(next))
		if low < up:
			var lo := Vector3(a.x, a.y, low)
			var hi := Vector3(b.x, b.y, up)
			if side.x != 0:
				pen.wall_x(lo, hi, EARTH)
				pen.wall_x(Vector3(a.x, a.y, up - 3), hi, colour)
			else:
				pen.wall_y(lo, hi, EARTH)
				pen.wall_y(Vector3(a.x, a.y, up - 3), hi, colour)
	pen.floor_piece(a, b, up, colour)
	_draw_grid(pen, cell)
	if ramp(cell):
		_draw_ramp(pen, cell, colour)
	_draw_details(pen, cell, up, colour)


## The edge between tiles.
func _draw_grid(pen: Blocks, cell: Vector2i) -> void:
	if ramp(cell):
		return
	var a := Vector2(cell)
	var line := Color(0, 0, 0, 0.13)
	pen.floor_piece(a, Vector2(a.x + 1, a.y + 0.035), height(cell), line)
	pen.floor_piece(a, Vector2(a.x + 0.035, a.y + 1), height(cell), line)


func _draw_ramp(pen: Blocks, cell: Vector2i, colour: Color) -> void:
	var to := 0
	for way in 4:
		if high(cell + Iso.ahead(way)):
			to = way
	var steps: Array = []
	for i in 4:
		# From the far end of the step to the ledge, so that each stands on the last.
		var block := Models.Block.new(Vector3(-0.5 + i * 0.25, -0.5, i * 4), Vector3(0.5, 0.5, i * 4 + 4), EARTH.lerp(colour, 0.6))
		steps.append(block.turned(to))
	var middle := Vector3(cell.x + 0.5, cell.y + 0.5, 0)
	for block: Models.Block in steps:
		pen.box(block.lo + middle, block.hi + middle, block.colour)


func _draw_details(pen: Blocks, cell: Vector2i, up: float, colour: Color) -> void:
	if feature(cell) == 3 or ramp(cell):
		return
	for i in 7:
		var at := Iso.at(Vector2(cell) + Vector2(0.12 + _luck(cell, 10 + i) * 0.76, 0.12 + _luck(cell, 20 + i) * 0.76), up)
		var pick := _luck(cell, 30 + i)
		match ground(cell):
			0:
				if pick < 0.6:
					pen.speck(at, Vector2(1, 3), colour.darkened(0.2))
					pen.speck(at + Vector2(2, 1), Vector2(1, 2), colour.lightened(0.16))
				elif pick > 0.97:
					pen.speck(at, Vector2(2, 2), Color("e8d9a0"))
			1:
				if pick < 0.4:
					pen.speck(at, Vector2(5, 1), colour.darkened(0.24))
				elif pick < 0.6:
					pen.speck(at, Vector2(2, 2), GRASS)
			2: pen.speck(at, Vector2(6, 2) if pick < 0.5 else Vector2(3, 1), colour.darkened(0.2) if pick < 0.7 else colour.lightened(0.14))
			3:
				if pick < 0.45:
					pen.speck(at, Vector2(8, 1), colour.lightened(0.22))
	if feature(cell) == 1:
		for i in 6:
			var at := Vector2(cell) + Vector2(0.18 + _luck(cell, 40 + i) * 0.64, 0.18 + _luck(cell, 50 + i) * 0.64)
			_bush(pen, Iso.at(at, up), 4.0 + _luck(cell, 60 + i) * 3.0, Color("49602f"))


## A round tuft of leaves, lit from the top left.
func _bush(pen: Blocks, at: Vector2, radius: float, colour: Color) -> void:
	for ring: Array in [[Vector2.ZERO, 1.0, colour.darkened(0.3)], [Vector2(-0.12, -0.2), 0.82, colour], [Vector2(-0.3, -0.42), 0.42, colour.lightened(0.2)]]:
		var middle: Vector2 = at + Vector2(0, -radius * 0.6) + ring[0] * radius
		var r: float = ring[1] * radius
		var y := -roundf(r * 0.8)
		while y < r * 0.8:
			var half := roundf(sqrt(maxf(1.0 - pow(y / (r * 0.8), 2), 0.0)) * r)
			pen.speck(middle + Vector2(-half, y), Vector2(half * 2, 2), ring[2])
			y += 2


## What stands taller than the ground, and hides what's behind it.
func _draw_trees(row: Node2D, cells: Array) -> void:
	var pen := Blocks.new()
	for cell: Vector2i in cells:
		var a := Vector2(cell)
		var up := height(cell)
		pen.fade = 0.4 if _thin.has(cell) else 1.0
		if Ground.painted():
			var thing: String = ["", "scrub", "tree", "rock"][feature(cell)]
			if thing != "":
				Ground.prop(row, self, thing, cell, up, pen.fade)
			if caches.has(cell):
				Ground.prop(row, self, "cache", cell, up, pen.fade)
			_draw_hazards(row, cell)
			_draw_drops(row, cell)
			continue
		if feature(cell) == 2:
			pen.floor_piece(a + Vector2(0.14, 0.14), a + Vector2(0.86, 0.86), up, Color(0, 0, 0, 0.25))
			pen.box(Vector3(a.x + 0.43, a.y + 0.43, up), Vector3(a.x + 0.57, a.y + 0.57, up + 20), Color("5a4330"))
			var top := Iso.middle(cell, up + 22)
			var leaf := Color("4c6a30").lerp(Color("5f7a34"), _luck(cell, 2))
			_bush(pen, top + Vector2(-7, 5), 10, leaf.darkened(0.12))
			_bush(pen, top + Vector2(8, 4), 10, leaf.darkened(0.12))
			_bush(pen, top + Vector2(0, -4), 13, leaf)
		elif feature(cell) == 3:
			# What's left of a wall.
			pen.box(Vector3(a.x + 0.08, a.y + 0.08, up), Vector3(a.x + 0.92, a.y + 0.92, up + 13), Models.STONE)
			pen.box(Vector3(a.x + 0.12, a.y + 0.12, up + 13), Vector3(a.x + 0.6, a.y + 0.7, up + 24 + _luck(cell, 3) * 7), Models.STONE.lightened(0.05))
			_bush(pen, Iso.at(a + Vector2(0.75, 0.8), up + 11), 5, Color("5a7433"))
		if caches.has(cell):
			pen.floor_piece(a + Vector2(0.2, 0.24), a + Vector2(0.84, 0.8), up, Color(0, 0, 0, 0.25))
			pen.box(Vector3(a.x + 0.24, a.y + 0.28, up), Vector3(a.x + 0.76, a.y + 0.72, up + 9), Color("7c6a3c"))
			pen.box(Vector3(a.x + 0.22, a.y + 0.26, up + 9), Vector3(a.x + 0.78, a.y + 0.74, up + 13), Look.HAZARD)
		_draw_hazards(row, cell)
		_draw_drops(row, cell)
	pen.flush(row)


## Each component where it fell, in a ring so that it stands out from the grass.
func _draw_drops(row: Node2D, cell: Vector2i) -> void:
	var here: Array = drops.get(cell, [])
	var at := Iso.middle(cell, maxf(height(cell), 0.0))
	for i in here.size():
		var icon := Kit.icon(here[i])
		var by := Vector2((i - (here.size() - 1) / 2.0) * 13, 0)
		if i == 0:
			var ring := PackedVector2Array()
			for n in 25:
				ring.append(at + Vector2.from_angle(TAU * n / 24) * Vector2(22, 11))
			row.draw_colored_polygon(ring.slice(0, -1), Color(Look.HAZARD, 0.22))
			row.draw_polyline(ring, Look.HAZARD, 1)
		if icon != null:
			row.draw_texture(icon, (at + by - Vector2(16, 24)).round())


func _draw_hazards(row: Node2D, cell: Vector2i) -> void:
	for what: String in hazards.get(cell, []):
		var icon := Thumb.icon("ground_" + what)
		if icon == null:
			continue
		var at := Iso.middle(cell, maxf(height(cell), 0.0))
		if what in ["fire", "smoke"]:
			# These stand up, one behind and one in front.
			for spot: Vector2 in [Vector2(9, -5), Vector2(-9, 1)]:
				row.draw_texture(icon, (at + spot - Vector2(16, 27)).round(), Color(1, 1, 1, 0.85))
		else:
			row.draw_texture(icon, (at - Vector2(16, 18)).round())


# ---- Drawing the marks ----

func _draw_marks(row: Node2D, cells: Array) -> void:
	var pen := Blocks.new()
	var ways: Color = Biome.of(biome).get("reach", Look.GUARD)
	for cell: Vector2i in cells:
		if feature(cell) == 3:
			continue
		if far_edge and cell.x == size_in_tiles.x - 1:
			_tint(pen, cell, Color(Look.MEND, 0.42), 0.0)
		if danger.has(cell):
			_hatch(pen, cell, Color(THREAT, 0.9 if picked_out.has(cell) else 0.62))
		if picked_out.has(cell):
			_outline(pen, cell, Look.HARM, 0.04)
		if reach.has(cell):
			_tint(pen, cell, Color(ways, 0.3), 0.07)
			_outline(pen, cell, Color(ways, 0.85), 0.07)
		if aims.has(cell):
			_tint(pen, cell, Color(Look.HAZARD, 0.26), 0.07)
		if covered.has(cell):
			_tint(pen, cell, Color(Look.HAZARD, 0.5), 0.04)
			_outline(pen, cell, Look.LAMP, 0.04)
		if path.has(cell):
			_tint(pen, cell, Color(Look.BONE, 0.9), 0.38)
		if cell == hover:
			_outline(pen, cell, Look.BONE, 0.0)
	pen.flush(row)


func _tint(pen: Blocks, cell: Vector2i, colour: Color, inset: float) -> void:
	pen.floor_piece(Vector2(cell) + Vector2(inset, inset), Vector2(cell) + Vector2(1 - inset, 1 - inset), maxf(height(cell), 0.0), colour)


func _outline(pen: Blocks, cell: Vector2i, colour: Color, inset: float) -> void:
	const WIDE := 0.06
	var up := maxf(height(cell), 0.0)
	var a := Vector2(cell) + Vector2(inset, inset)
	var b := Vector2(cell) + Vector2(1 - inset, 1 - inset)
	pen.floor_piece(a, Vector2(b.x, a.y + WIDE), up, colour)
	pen.floor_piece(Vector2(a.x, b.y - WIDE), b, up, colour)
	pen.floor_piece(a, Vector2(a.x + WIDE, b.y), up, colour)
	pen.floor_piece(Vector2(b.x - WIDE, a.y), b, up, colour)


## Stripes, so that danger can still be told from the rest without seeing red.
func _hatch(pen: Blocks, cell: Vector2i, colour: Color) -> void:
	var up := maxf(height(cell), 0.0)
	var a := Vector2(cell)
	for i in 4:
		var x := 0.06 + i * 0.24
		pen.floor_piece(a + Vector2(x, 0.06), a + Vector2(x + 0.12, 0.94), up, colour)


# ---- Effects ----

## Shows something for a moment. `what` is "line", "beam", "lob", "tiles", "flash", "spark", "glow",
## "burst", "blast" or "splash". A blast is a burst with a fireball in it, a spark is metal being
## hit, and a glow is where a laser lands.
func effect(what: String, seconds: float, points: Array, colour := Look.LAMP) -> void:
	if not Motion.off():
		_playing.append({"what": what, "age": 0.0, "life": Motion.time(seconds), "points": points, "colour": colour})


func _draw_effects() -> void:
	var pen := Blocks.new()
	for e in _playing:
		var t: float = clampf(e.age / e.life, 0.0, 1.0)
		var colour: Color = e.colour
		var points: Array = e.points
		match e.what:
			"line":
				var way: Vector2 = points[1] - points[0]
				var head: Vector2 = points[0] + way * minf(t * 1.6, 1.0)
				var tail: Vector2 = points[0] + way * maxf(t * 1.6 - 0.45, 0.0)
				_effects.draw_line(tail.round(), head.round(), colour, 3)
			"beam":
				_effects.draw_line(points[0], points[1], Color(colour, 1 - t), roundf(7 * (1 - t)) + 1)
				_effects.draw_line(points[0], points[1], Color(1, 1, 1, 1 - t), roundf(3 * (1 - t)) + 1)
			"lob":
				var at: Vector2 = points[0].lerp(points[1], t) - Vector2(0, sin(t * PI) * 70)
				pen.speck(at - Vector2(3, 3), Vector2(6, 6), Look.OUTLINE)
				pen.speck(at - Vector2(2, 2), Vector2(4, 4), colour)
			"flash" when _film("flash", points[0], t): pass
			"spark": _film("spark", points[0], t)
			"glow": _film("glow", points[0], t)
			"splash" when _film("splash", points[0], t, Vector2(0, -15)): pass
			"flash":
				for i in 8:
					var out := Vector2.from_angle(TAU * i / 8.0) * Vector2(1, 0.8) * (5.0 if i % 2 == 0 else 3.0) * (1.0 - t * 0.5)
					pen.speck(points[0] + out - Vector2(1, 1), Vector2(2, 2), colour)
				pen.speck(points[0] - Vector2(3, 3), Vector2(6, 6), Color.WHITE)
			"tiles":
				for cell: Vector2i in points:
					_tint(pen, cell, Color(colour, 0.8 * (1 - t)), 0.03)
			"burst", "splash", "blast":
				if e.what == "blast":
					_film("burst", points[0], t)
				for i in 14:
					var turn := TAU * i / 14.0 + _luck(Vector2i(points[0]), i)
					var far := (10.0 + 26.0 * _luck(Vector2i(points[0]), 50 + i)) * sqrt(t)
					var at: Vector2 = points[0] + Vector2(cos(turn) * far, sin(turn) * far * 0.6 - 26 * t * (1 - t) * 2)
					var wide := roundf(5 * (1 - t)) + 1
					pen.speck(at, Vector2(wide, wide), colour.lerp(Look.OUTLINE if e.what != "splash" else Color.WHITE, t * 0.7))
	pen.flush(_effects)


## One picture of a painted effect, `t` of the way through, or false if there isn't one.
func _film(name: String, at: Vector2, t: float, shift := Vector2.ZERO) -> bool:
	var sheet := Art.picture("effects/" + name)
	if sheet == null:
		return false
	var side := float(sheet.get_height())
	var frames := int(sheet.get_width() / side)
	var frame := mini(int(t * frames), frames - 1)
	_effects.draw_texture_rect_region(sheet, Rect2((at + shift - Vector2(side, side) / 2).round(), Vector2(side, side)), Rect2(frame * side, 0, side, side))
	return true
