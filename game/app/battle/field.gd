class_name Field
extends Control
## The map and everything on it, in 3D.
##
##     field.build(game.map_size(), game.tiles())
##     field.sync(game.view().units)
##     field.reach = {Vector2i(3, 4): 2}      ## then field.mark()
##
## `Land` is the ground, `Upheaval` the sea and the wires, `Growth` the trees, `Litter` what lies on the tiles, `Trail` the way the
## mech would go, `Effects` the shots and `UnitView` a machine. The battle screen decides what is marked.

const THREAT := Color("f0402a")
## How far off the viewer can be, in tiles, and how steeply they can look down.
const NEAREST := 6.0
const FURTHEST := 27.0
const USUAL := 12.5
const STEEP := [0.24, 1.35]
## How far down the screen the middle of the view is, because the panels are at the bottom.
const DROP := 0.055

# What's marked. Call `mark` after changing any of them.
var reach := {}           ## Tile to moves. Where the mech can go.
var danger := {}          ## Tile to damage.
var picked_out := {}      ## The same, for the enemy being looked at.
var aims := {}            ## Tiles a weapon could cover.
var covered := {}         ## Tiles the current aim covers.
var path: Array = []
var hover := Vector2i(-1, -1)
var safe := {}            ## Tiles where whatever the area does next won't touch the mech.
var far_edge := false     ## Whether the far edge is the goal.
## The kind of country, as in `Biome`. Set it before `build`.
var biome := Biome.PLAIN

## Caches still to be opened.
var caches := {}
## Components that were dropped: tile to a list of their ids.
var drops := {}
## What's lying on the ground: tile to a list of "fire", "acid", "oil", "smoke", "mine" and "web".
var hazards := {}

var units := {}           ## Id to UnitView.
var ghost: UnitView
var size_in_tiles := Vector2i.ZERO

## The place on the map in the middle of the view, how far off the viewer is, which way round
## they've gone, and how steeply they look down. Each eases towards its goal.
var looking_at := Vector3.ZERO
var goal := Vector3.ZERO
var far := USUAL
var far_goal := USUAL
var round_by := Compass.QUARTER
var round_goal := Compass.QUARTER
var steep := 0.76
var steep_goal := 0.76

var camera := Camera3D.new()

var _tiles := PackedInt32Array()
var _in_view: Array = []
var _seen_from := INF
var _jolt := 0.0
var _daylight := Daylight.new()
var _land := Land.new()
var _litter := Litter.new()
var _trail := Trail.new()
var _effects := Effects.new()
var _weather := Weather.new()
## What drifts about when nothing is due.
var _usual_air := ""
## The sea and the wires.
var upheaval := Upheaval.new()
## The storm coming up the strip, and how many columns it has now and will have next turn.
var wall := CloudWall.new()
var clouded := 0
var clouding := 0
var _machines := Node3D.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	camera.fov = 34.0
	camera.near = 0.4
	camera.far = 140.0
	for each: Node3D in [_daylight, _land, upheaval, _litter, _trail, _machines, _effects, _weather, wall, camera]:
		add_child(each)


func _ready() -> void:
	camera.make_current()
	_put_camera()


# ---- The map ----

func build(map_size: Vector2i, tiles: PackedInt32Array) -> void:
	size_in_tiles = map_size
	_tiles = tiles
	for child in _machines.get_children():
		_machines.remove_child(child)
		child.queue_free()
	units.clear()
	_litter.empty()
	_trail.clear()
	_effects.clear()
	caches.clear()
	drops.clear()
	hazards.clear()
	var look := Biome.of(biome)
	_daylight.be(look.get("sky", {}))
	_usual_air = look.air
	_weather.kind = _usual_air
	_land.build(self)
	upheaval.build(self, _land.water_paint())
	clouded = 0
	clouding = 0
	wall.build(self)
	safe = {}
	ghost = UnitView.new()
	ghost.ghost = true
	ghost.visible = false
	_machines.add_child(ghost)


func tiles_now() -> PackedInt32Array:
	return _tiles


## A number for anything that's left to chance on this map. It stays the same when a tree is
## felled, so a battle looks the same when it's opened again.
func salt() -> int:
	var lie := PackedInt32Array()
	for tile in _tiles:
		lie.append(tile & ~(3 << 2))
	return hash(lie)


## New tiles, once something has been felled or crushed.
func change_tiles(tiles: PackedInt32Array) -> void:
	if tiles != _tiles:
		_tiles = tiles
		_land.growth.change(self)
		_seen_from = INF


func mark() -> void:
	_land.mark(self)


## The storm, as the rules have it now: see the view's `cloud`.
func brew(cloud: Dictionary) -> void:
	clouded = cloud.front
	clouding = cloud.next
	wall.come_to(cloud)
	mark()


## Shows the way over these tiles, starting from where the mech stands. None clears it.
func show_way(cells: Array, harmful := false) -> void:
	_trail.lay(cells, _land.lie, harmful)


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


## Whether there's nothing there but a long way down.
func gap(cell: Vector2i) -> bool:
	return has(cell) and _tiles[cell.y * size_in_tiles.x + cell.x] >> 6 & 1 == 1


## Whether there's a wire over it.
func wire(cell: Vector2i) -> bool:
	return has(cell) and _tiles[cell.y * size_in_tiles.x + cell.x] >> 7 & 1 == 1


## Gets ready for whatever the area does next, as the rules' view has it.
func expect(twist: Dictionary) -> void:
	upheaval.expect(twist)
	var air: String = {"storm": "sandstorm", "rain": "acid_rain", "eruption": "cinders"}.get(twist.kind, _usual_air) if twist.in == 0 else _usual_air
	if _weather.kind != air:
		_weather.kind = air
	safe = {}
	if twist.in >= 0 and twist.in <= 1:
		for cell: Vector2i in twist.safe:
			safe[cell] = true


## How far up the ground is, where something stands.
func height(cell: Vector2i) -> float:
	if not has(cell):
		return 0.0
	if high(cell):
		return Compass.LEDGE
	if ramp(cell):
		return Compass.LEDGE / 2
	return Compass.WET if ground(cell) == 3 else 0.0


## The middle of a tile, `up` above whatever stands or floats there.
func over(cell: Vector2i, up := 0.0) -> Vector3:
	return Compass.middle(cell, height(cell) + up)


## The same, leaning as a ramp does.
func lying(cell: Vector2i) -> Transform3D:
	var made := Transform3D(Basis.IDENTITY, over(cell))
	if ramp(cell):
		for way in 4:
			if high(cell + Compass.ahead(way)):
				var along := (Compass.forwards(way) + Vector3(0, Compass.LEDGE, 0)).normalized()
				var side := Vector3.UP.cross(Compass.forwards(way))
				var rise := along.cross(side).normalized()
				made.basis = Basis(Quaternion(Vector3.UP, rise)) * Basis.from_scale(Vector3.ONE * 1.04)
	return made


## Caches still to be opened, by tile.
func show_caches(cells: Array) -> void:
	for cell: Vector2i in caches.keys():
		if not cells.has(cell):
			caches.erase(cell)
			_litter.clear(cell, "cache")
	for cell: Vector2i in cells:
		if not caches.has(cell):
			caches[cell] = true
			_litter.put_cache(cell, lying(cell))


## `list` is as the rules give it: {cell, piece}.
func show_drops(list: Array) -> void:
	var now := {}
	for each: Dictionary in list:
		now.get_or_add(each.cell, []).append(each.piece)
	for cell: Vector2i in drops.keys() + now.keys():
		if drops.get(cell, []) != now.get(cell, []):
			_litter.put_drops(cell, now.get(cell, []), lying(cell))
	drops = now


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
	_litter.put_drops(cell, here, lying(cell))


## `list` is as the rules give it: {cell, what, turns, ours}.
func show_hazards(list: Array) -> void:
	var now := {}
	for each: Dictionary in list:
		now.get_or_add(each.cell, []).append(each.what)
	for cell: Vector2i in hazards:
		for what: String in hazards[cell]:
			if not now.get(cell, []).has(what):
				_litter.clear(cell, what)
	hazards = now
	for each: Dictionary in list:
		_litter.lay(each.cell, each.what, lying(each.cell), each.ours)


## Puts one thing on the ground, or clears it.
func lay(cell: Vector2i, what: String, there: bool, ours := false) -> void:
	var here: Array = hazards.get_or_add(cell, [])
	if there and not here.has(what):
		here.append(what)
		_litter.lay(cell, what, lying(cell), ours)
	elif not there:
		here.erase(what)
		_litter.clear(cell, what)


# ---- The view ----

func _process(delta: float) -> void:
	var ease_by := 1.0 if Motion.off() else 1.0 - exp(-delta * 7.0)
	looking_at = looking_at.lerp(goal, ease_by)
	far = lerpf(far, far_goal, ease_by)
	round_by = lerp_angle(round_by, round_goal, ease_by)
	steep = lerpf(steep, steep_goal, ease_by)
	_jolt = _jolt * exp(-delta * 9.0) if _jolt > 0.001 else 0.0
	_litter.seen_from = round_by
	_put_camera()
	if _seen_from != round_by:
		_seen_from = round_by
		_land.growth.clear_view(_in_view, _towards_viewer())


func _put_camera() -> void:
	var out := Vector3(sin(round_by) * cos(steep), sin(steep), cos(round_by) * cos(steep))
	var shaken := Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * _jolt
	camera.position = looking_at + out * far + shaken
	camera.basis = Basis.looking_at(-out, Vector3.UP)
	camera.v_offset = -DROP * far
	_daylight.seen_from(far, round_by)
	_weather.middle = looking_at
	_land.cut.seen_from(camera.position)


func _towards_viewer() -> Vector2:
	return Vector2(sin(round_by), cos(round_by))


## Turns the view to a tile. Straight there if `now`.
func look(cell: Vector2i, now := false) -> void:
	aim_at(Compass.middle(cell))
	if now:
		looking_at = goal
		_put_camera()


## The view never leaves the map altogether.
func aim_at(point: Vector3) -> void:
	goal = Vector3(clampf(point.x, 0, size_in_tiles.x), 0, clampf(point.z, 0, size_in_tiles.y))


## Moves the view so that what was under one point on screen is under another.
func drag(from: Vector2, to: Vector2) -> void:
	aim_at(goal + spot_under(from) - spot_under(to))
	looking_at = goal


## Moves it by so many tiles across the screen, and up it.
func pan(right: float, ahead: float) -> void:
	var up := -_towards_viewer()
	var side := -up.orthogonal()
	var by := side * right + up * ahead
	aim_at(goal + Vector3(by.x, 0, by.y))


## Closer for 1, and further off for -1.
func zoom(step: int) -> void:
	far_goal = clampf(far_goal * pow(0.82, step), NEAREST, FURTHEST)


## Swings the view round, and up or down, as the pointer is dragged.
func orbit(by: Vector2) -> void:
	round_goal -= by.x * 0.006
	steep_goal = clampf(steep_goal + by.y * 0.005, STEEP[0], STEEP[1])


## Turns the view by a quarter, to see round things.
func swing() -> void:
	round_goal = snappedf(round_goal - PI / 2 - Compass.QUARTER, PI / 2) + Compass.QUARTER


func shake(by: float) -> void:
	_jolt = minf(_jolt + by, 0.16)


## From a place in the world to this control's pixels. Something behind the viewer comes out
## far off the edge it's nearest to, and not mirrored, which is what the camera would say.
func to_screen(point: Vector3) -> Vector2:
	var seen := camera.global_transform.affine_inverse() * point
	seen.z = minf(seen.z, -0.5)
	return camera.unproject_position(camera.global_transform * seen)


## The place under a point on screen, on ground that's `up` high.
func spot_under(point: Vector2, up := 0.0) -> Vector3:
	var from := camera.project_ray_origin(point)
	var way := camera.project_ray_normal(point)
	if way.y > -0.02:
		way.y = -0.02      # Over the hills and far away.
	return from + way * ((up - from.y) / way.y)


## The tile under a point on screen, or (-1, -1).
func tile_at(point: Vector2) -> Vector2i:
	for up: float in [Compass.LEDGE, Compass.LEDGE / 2, 0.0]:
		var there := spot_under(point, up)
		var cell := Vector2i(floori(there.x), floori(there.z))
		if has(cell) and maxf(height(cell), 0.0) == up:
			return cell
	# The side of a ledge belongs to the tile on top of it.
	var behind := spot_under(point)
	var cell := Vector2i(floori(behind.x), floori(behind.z))
	return cell if high(cell) or ramp(cell) else Vector2i(-1, -1)


# ---- Machines ----

## Makes the machines match the rules' list of them.
func sync(list: Array) -> void:
	var here := {}
	for unit: Dictionary in list:
		here[unit.id] = true
		if not units.has(unit.id):
			add_unit(unit)
		else:
			(units[unit.id] as UnitView).show_as(unit, height(unit.cell))
	for id: int in units.keys():
		if not here.has(id):
			remove_unit(id)
	thin_out(units.values().map(func(u: UnitView) -> Vector2i: return u.cell))


## Trees and walls just in front of these tiles turn see-through.
func thin_out(cells: Array) -> void:
	if cells != _in_view:
		_in_view = cells
		_land.growth.clear_view(cells, _towards_viewer())


func add_unit(unit: Dictionary) -> UnitView:
	var made := UnitView.new()
	_machines.add_child(made)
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


## Shows something for a moment. `Effects` has the names. Points are places in the world, or
## tiles for "tiles".
func effect(what: String, seconds: float, points: Array, colour := Look.LAMP) -> void:
	_effects.play(what, seconds, points, colour, lying)
