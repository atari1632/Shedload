class_name Land
extends Control
## The painted country, with its roads, its flags and the van. It can be dragged about,
## and slides so that whatever is being looked at isn't under the panel.

const SIZE := Vector2(688, 384)
const SEA := Color("1b323d")
## The way each road winds, in the picture's own pixels, where it isn't straight. They
## follow the roads that are painted on it.
const WAYS := {
	"overgrown_war>the_long_dry": [Vector2(170, 300), Vector2(222, 320)],
	"overgrown_war>low_tide": [Vector2(101, 262), Vector2(104, 226)],
	"low_tide>whiteout": [Vector2(124, 152), Vector2(118, 112)],
	"the_long_dry>rush_hour": [Vector2(306, 306), Vector2(311, 276), Vector2(300, 228)],
	"low_tide>rush_hour": [Vector2(178, 185), Vector2(216, 196), Vector2(252, 196)],
	"the_long_dry>bad_water": [Vector2(328, 324), Vector2(388, 324)],
	"whiteout>high_wires": [Vector2(180, 82), Vector2(222, 62), Vector2(268, 60)],
	"rush_hour>high_wires": [Vector2(338, 164), Vector2(372, 132), Vector2(368, 100), Vector2(344, 84)],
	"rush_hour>lights_out": [Vector2(350, 190), Vector2(408, 184)],
	"bad_water>lights_out": [Vector2(428, 290), Vector2(410, 250), Vector2(416, 206)],
	"bad_water>cinder_peak": [Vector2(472, 268), Vector2(524, 236)],
	"high_wires>the_works": [Vector2(362, 92), Vector2(384, 110), Vector2(420, 96), Vector2(466, 96)],
	"lights_out>the_works": [Vector2(452, 132), Vector2(462, 104)],
	"cinder_peak>the_works": [Vector2(532, 152), Vector2(508, 118)],
}

## Where the van is, in the picture's own pixels.
var van := Vector2.ZERO:
	set(value):
		van = value
		_top.queue_redraw()

var _areas := {}
var _roads := {}
var _goal := 0.0          ## How far left the map should be.
var _heading := Vector2(1, 1)
var _road := PackedVector2Array()
var _gone := 0.0          ## Pixels along the road.
var _pace := 0.0
var _held := false
var _top := Control.new()
var _age := 0.0


func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_STOP
	_top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_top.set_anchors_preset(Control.PRESET_FULL_RECT)
	_top.z_index = 1
	_top.draw.connect(_draw_top)
	add_child(_top)
	size = SIZE * times()


## How much bigger it's shown than it was painted. It fills the height of the screen.
static func times() -> float:
	return 800.0 / SIZE.y


func show_roads(areas: Dictionary, roads: Dictionary) -> void:
	_areas = areas
	_roads = roads
	queue_redraw()


## Slides the map until an area is well inside the first `wide` pixels of the screen.
func look_at_area(id: String, wide: float, now := false) -> void:
	_slide_to(wide * 0.52 - _areas[id].at.x * times())
	if now:
		position.x = _goal


func _slide_to(x: float) -> void:
	_goal = clampf(roundf(x), 1280.0 - 400.0 - size.x, 0.0)


## Takes the van along the roads between these areas, and comes back when it's there.
func drive(route: Array[String], pace: float) -> void:
	_road = PackedVector2Array([van])
	for i in range(1, route.size()):
		_road.append_array(way(route[i - 1], route[i]).slice(1))
	_gone = 0.0
	_pace = pace
	if Motion.off():
		arrive()
	while not _road.is_empty():
		await get_tree().process_frame
		if not is_inside_tree():
			return


## Puts it straight at the end of its road.
func arrive() -> void:
	if not _road.is_empty():
		van = _road[-1]
		_road = PackedVector2Array()


## The road from one area to the next, whichever way round.
func way(from: String, to: String) -> PackedVector2Array:
	var there := PackedVector2Array([Vector2(_areas[from].at)])
	var between: Array = WAYS.get("%s>%s" % [from, to], [])
	if between.is_empty():
		between = WAYS.get("%s>%s" % [to, from], []).duplicate()
		between.reverse()
	there.append_array(PackedVector2Array(between))
	there.append(Vector2(_areas[to].at))
	return there


func _process(delta: float) -> void:
	position.x = _goal if Motion.off() else lerpf(position.x, _goal, 1.0 - exp(-delta * 6.0))
	if not _road.is_empty():
		var before := int(_gone / 26.0)
		_gone += delta * _pace * maxf(Motion.speed, 0.01)
		if int(_gone / 26.0) != before:
			SoundBox.cue("step_wheels", {"loud": 0.6, "long": 0.5})
		var left := _gone
		for i in range(1, _road.size()):
			var long := _road[i - 1].distance_to(_road[i])
			if left <= long:
				_heading = _road[i] - _road[i - 1]
				van = _road[i - 1].lerp(_road[i], left / maxf(long, 0.001))
				return
			left -= long
		arrive()
	elif Motion.idles():
		_age += delta
		_top.queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
		_held = event.pressed
	elif event is InputEventMouseMotion and _held:
		_slide_to(position.x + event.relative.x)
		position.x = _goal


func _draw() -> void:
	var sheet := Art.picture("map/world")
	if sheet != null:
		# More sea, for when the map is slid as far as it goes.
		draw_rect(Rect2(size.x - 2, 0, 1280, size.y), SEA)
		draw_texture_rect(sheet, Rect2(Vector2.ZERO, SIZE * times()), false)
	for to: String in _areas:
		for from: String in _areas[to].from:
			var open: bool = _roads[to].open and _roads[from].open
			_dashes(way(from, to), Look.LAMP if open else Color(0.1, 0.1, 0.08, 0.7), open)


func _dashes(points: PackedVector2Array, colour: Color, solid: bool) -> void:
	var scaled := PackedVector2Array()
	for point in points:
		scaled.append(point * times())
	var along := 0.0
	for i in range(1, scaled.size()):
		var long := scaled[i - 1].distance_to(scaled[i])
		var step := (scaled[i] - scaled[i - 1]) / long
		var at := -fposmod(along, 16.0)
		while at < long:
			var a := scaled[i - 1] + step * maxf(at, 0.0)
			var b := scaled[i - 1] + step * minf(at + 9.0, long)
			if at + 9.0 > 0.0:
				draw_line(a, b, Color(Look.OUTLINE, 0.75), 7.0 if solid else 5.0)
				draw_line(a, b, colour, 3.0 if solid else 2.0)
			at += 16.0
		along += long


## The flags and the van, over the roads. The names hang underneath.
func _draw_top() -> void:
	for id: String in _areas:
		var at := (Vector2(_areas[id].at) * times()).round()
		var road: Dictionary = _roads[id]
		var name: String = "map/barrier" if not road.open else ("map/flag_cleared" if road.cleared > 0 else "map/flag_boss")
		var bob := 0.0 if road.cleared > 0 or not road.open else roundf(sin(_age * 3.0) * 1.5)
		_stand(name, at + Vector2(24, -4 + bob), false)
	var behind := _heading.y < 0
	_stand("map/van_back" if behind else "map/van_front", (van * times()).round() + Vector2(-22, 5), _heading.x < 0)


func _stand(name: String, foot: Vector2, flip: bool) -> void:
	var sheet := Art.picture(name)
	if sheet == null:
		return
	_top.draw_set_transform(foot, 0, Vector2(-1 if flip else 1, 1))
	_top.draw_texture(sheet, -Vector2(sheet.get_width() / 2.0, sheet.get_height() - 8))
	_top.draw_set_transform(Vector2.ZERO)


## Puts each name under its place. The names are this one's other children.
func _notification(what: int) -> void:
	if what == NOTIFICATION_CHILD_ORDER_CHANGED and not _areas.is_empty():
		_hang.call_deferred()


func _hang() -> void:
	for child in get_children():
		if child is Button:
			for id: String in _areas:
				if _areas[id].name == child.text:
					child.reset_size()
					child.position = (Vector2(_areas[id].at) * times() + Vector2(-child.size.x / 2, 12)).round()
