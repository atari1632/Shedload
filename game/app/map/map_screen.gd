class_name MapScreen
extends Screen
## The world map. Pick an area and the lorry drives there, if there's an open road. Then set
## out on its run, or go back to the garage, which comes along.

const PANEL := 384.0
const EDGE := 16.0
## How fast the lorry goes, in tiles a second.
const PACE := 3.4
## How far off the viewer can be, in tiles.
const NEAREST := 8.0
const FURTHEST := 20.0
const STEEP := 0.92

var land := Country.new()
var picked := ""          ## The id of the area being looked at, or "" for none.
var busy := false         ## While the lorry is on the road.

var _areas := {}          ## Id to what the catalogue says.
var _roads := {}          ## Id to {cleared, open, left}, from the garage.
var _daylight := Daylight.new()
var _camera := Camera3D.new()
var _looking_at := Vector3.ZERO
var _goal := Vector3.ZERO
var _far := 15.0
var _far_goal := 15.0
var _held := false
var _panel := PanelContainer.new()
var _column := VBoxContainer.new()
## Under the rest, and always in view: the button that starts a run, or why there isn't one.
var _foot := VBoxContainer.new()
var _title := Control.new()
var _back := Button.new()
var _names := Control.new()
var _plates := {}         ## Id to the button with its name on.


func _ready() -> void:
	for area: Dictionary in game.catalogue().areas:
		_areas[area.id] = area
	_roads = game.garage().areas
	var here: String = game.garage().here
	add_child(_daylight)
	_daylight.be({"sun": Color("ffe8c4"), "energy": 1.7, "turned": Vector3(-48, -52, 0), "ambient": 0.85})
	add_child(land)
	land.show_roads(_areas, _roads)
	land.lorry = Vector2(_areas[here].at)
	_camera.fov = 34.0
	_camera.near = 0.5
	_camera.far = 120.0
	add_child(_camera)
	_camera.make_current()
	_names.set_anchors_preset(Control.PRESET_FULL_RECT)
	_names.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_names)
	for id: String in _areas:
		_plates[id] = _plate(id)
		_names.add_child(_plates[id])

	_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_title.draw.connect(func() -> void: Look.text_edged(_title, Vector2(22, 52), "WHERE TO?", Look.TITLE, Look.HAZARD, 0, Look.STENCIL, 9))
	add_child(_title)
	_back.text = "Back to the garage"
	_back.pressed.connect(func() -> void: app.go(GarageScreen.new()))
	add_child(_back)
	_column.add_theme_constant_override("separation", 7)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	# Clear of the scroll bar.
	var inside := MarginContainer.new()
	inside.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inside.add_theme_constant_override("margin_right", 8)
	inside.add_child(_column)
	scroll.add_child(inside)
	var whole := VBoxContainer.new()
	whole.add_theme_constant_override("separation", 7)
	whole.add_child(scroll)
	whole.add_child(_foot)
	_panel.add_child(whole)
	add_child(_panel)
	resized.connect(_arrange)
	_arrange()
	pick(here, true)


func _arrange() -> void:
	_panel.position = Vector2(size.x - PANEL - EDGE, EDGE)
	_panel.size = Vector2(PANEL, size.y - EDGE * 2)
	_back.reset_size()
	_back.position = Vector2(20, size.y - EDGE - _back.size.y)
	_put_camera()


# ---- The view ----

func _process(delta: float) -> void:
	var ease_by := 1.0 if Motion.off() else 1.0 - exp(-delta * 5.0)
	_looking_at = _looking_at.lerp(_goal, ease_by)
	_far = lerpf(_far, _far_goal, ease_by)
	_put_camera()


func _put_camera() -> void:
	var out := Vector3(0.12, sin(STEEP), cos(STEEP)).normalized()
	_camera.position = _looking_at + out * _far
	_camera.basis = Basis.looking_at(-out, Vector3.UP)
	# The middle of the view is the middle of what the panel leaves.
	_camera.h_offset = (PANEL + EDGE) / 2 / maxf(size.y, 1.0) * 2.0 * _far * tan(deg_to_rad(_camera.fov / 2))
	_daylight.seen_from(_far)
	if not _camera.is_inside_tree():
		return
	for id: String in _plates:
		var plate: Button = _plates[id]
		plate.position = (_camera.unproject_position(land.spot(Vector2(_areas[id].at))) + Vector2(-plate.size.x / 2, 12)).round()


func _look_at(pixel: Vector2, now := false) -> void:
	_aim(Compass.at(Country.on_slab(pixel)))
	if now:
		_looking_at = _goal
		_put_camera()


func _aim(at: Vector3) -> void:
	_goal = Vector3(clampf(at.x, 1.5, Country.SIZE.x - 1.5), 0, clampf(at.z, 1.5, Country.SIZE.y - 1.5))


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		app.go(GarageScreen.new())
	elif event is InputEventMouseButton:
		match event.button_index:
			MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE: _held = event.pressed
			MOUSE_BUTTON_WHEEL_UP: _far_goal = clampf(_far_goal * 0.9, NEAREST, FURTHEST)
			MOUSE_BUTTON_WHEEL_DOWN: _far_goal = clampf(_far_goal / 0.9, NEAREST, FURTHEST)
	elif event is InputEventMouseMotion and _held:
		var each := 2.0 * _far * tan(deg_to_rad(_camera.fov / 2)) / size.y
		_aim(_goal - Vector3(event.relative.x, 0, event.relative.y / sin(STEEP)) * each)
		_looking_at = _goal


# ---- Getting about ----

## Looks at an area, and drives there if there's a way.
func pick(id: String, now := false) -> void:
	if busy and not now:
		land.arrive()      # A second click hurries it along.
	picked = id
	_fill()
	for each: String in _plates:
		(_plates[each] as Button).set_pressed_no_signal(each == id)
	_look_at(Vector2(_areas[id].at), now)
	var from: String = game.garage().here
	if _roads[id].open and id != from:
		if not game.travel(id):
			AskBox.put(self, "No way through", game.last_problem(), [["Carry on", func() -> void: pass]])
			return
		app.save()
		busy = true
		SoundBox.cue("engine_start")
		await land.drive(_route(from, id), PACE)
		busy = false


## The way there along roads that are open, as area ids. Straight there if there's none.
func _route(from: String, to: String) -> Array[String]:
	var came := {from: ""}
	var next: Array[String] = [from]
	while not next.is_empty() and not came.has(to):
		var at: String = next.pop_front()
		for id: String in _areas:
			if not came.has(id) and _roads[id].open and (_areas[id].from.has(at) or _areas[at].from.has(id)):
				came[id] = at
				next.append(id)
	if not came.has(to):
		return [from, to]
	var way: Array[String] = [to]
	while way[0] != from:
		way.push_front(came[way[0]])
	return way


func set_out() -> void:
	if game.set_out(picked, randi_range(1, 2_000_000_000)):
		# The run's mech starts as the one in the garage.
		BenchScreen.same_mech()
		app.save()
		app.follow()
	else:
		AskBox.put(self, "Not yet", game.last_problem(), [["Carry on", func() -> void: pass]])


# ---- What's shown ----

func _plate(id: String) -> Button:
	var plate := Button.new()
	plate.text = _areas[id].name
	plate.theme_type_variation = "TagButton"
	plate.toggle_mode = true
	plate.modulate.a = 1.0 if _roads[id].open else 0.78
	plate.pressed.connect(pick.bind(id))
	return plate


func _fill() -> void:
	TinkerBench.empty(_column)
	TinkerBench.empty(_foot)
	var area: Dictionary = _areas[picked]
	var road: Dictionary = _roads[picked]
	_label(area.name, "HeadingLabel")
	var danger := HBoxContainer.new()
	var word := _label("Danger", "FaintLabel", danger)
	word.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	danger.add_child(Pips.new(area.danger, 5))
	if road.cleared > 0:
		var done := _label("Cleared" if road.cleared == 1 else "Cleared %d times" % road.cleared, "FaintLabel", danger)
		done.add_theme_color_override("font_color", Look.MEND)
	_column.add_child(danger)
	_label(area.text)
	for words in Biome.words(area):
		_label(words).add_theme_color_override("font_color", Biome.tint(area))

	_label("THE RUN", "StencilLabel")
	var maps := GridContainer.new()
	maps.columns = 2
	maps.add_theme_constant_override("h_separation", 12)
	maps.add_theme_constant_override("v_separation", 2)
	for i: int in area.maps.size():
		var name := _label("%d  %s" % [i + 1, area.maps[i].name], "", maps)
		name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		name.tooltip_text = area.maps[i].text
		name.mouse_filter = Control.MOUSE_FILTER_PASS
		_label(Words.count(area.maps[i].cores, "core"), "FaintLabel", maps)
	_column.add_child(maps)

	_label("WHO'S THERE", "StencilLabel")
	var crowd := HFlowContainer.new()
	crowd.add_theme_constant_override("h_separation", 6)
	crowd.add_theme_constant_override("v_separation", 6)
	for foe: Dictionary in _locals(area):
		crowd.add_child(Face.new(foe, 72))
	_column.add_child(crowd)
	if not area.boss.is_empty():
		_label("AND AT THE END", "StencilLabel")
		var last := HBoxContainer.new()
		last.add_child(Face.new(area.boss, 124 if road.open else 96))
		var words := _label("%s. %s" % [area.boss.name, area.boss.text], "", last)
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_column.add_child(last)

	if road.open:
		var go := Button.new()
		go.text = "Start the run"
		go.theme_type_variation = "PrimaryButton"
		go.pressed.connect(set_out)
		_foot.add_child(go)
		go.grab_focus()
	else:
		_label(_why_closed(area, road), "", _foot).add_theme_color_override("font_color", Look.HARM)


func _why_closed(area: Dictionary, road: Dictionary) -> String:
	var from: Array = area.from.map(func(id: String) -> String: return _areas[id].name)
	var names: String = from[0] if from.size() == 1 else ", ".join(from.slice(0, -1)) + " or " + str(from[-1])
	if road.left > 0:
		var first := "Clear %s first" % Words.count(road.left, "more area")
		var reached: bool = area.from.any(func(id: String) -> bool: return _roads[id].cleared > 0)
		return "The road's closed. %s." % (first if reached else "%s, with %s among them" % [first, names])
	return "The road's closed. Clear %s to open it." % names


## Who lives here: those met nowhere else first, and no more than there's room for.
func _locals(area: Dictionary) -> Array:
	var elsewhere := {}
	for id: String in _areas:
		if id != area.id:
			for foe: Dictionary in _areas[id].enemies:
				elsewhere[foe.id] = true
	var own: Array = area.enemies.filter(func(f: Dictionary) -> bool: return not elsewhere.has(f.id))
	return (own + area.enemies.filter(func(f: Dictionary) -> bool: return elsewhere.has(f.id))).slice(0, 8)


func _label(words: String, kind := "", into: Control = _column) -> Label:
	var label := Label.new()
	label.text = words
	label.theme_type_variation = kind
	if kind == "" and into in [_column, _foot]:
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		label.custom_minimum_size.x = PANEL - 64
	elif into is HBoxContainer and kind == "":
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	into.add_child(label)
	return label


## So many out of so many, as little plates.
class Pips:
	extends Control

	var _on := 0
	var _of := 0

	func _init(on: int, of: int) -> void:
		_on = on
		_of = of
		custom_minimum_size = Vector2(of * 18, 22)

	func _draw() -> void:
		for i in _of:
			var at := Vector2(i * 18, 5)
			draw_rect(Rect2(at, Vector2(14, 14)), Look.OUTLINE)
			draw_rect(Rect2(at + Vector2(2, 2), Vector2(10, 10)), (Look.HARM if _on > 3 else Look.HAZARD) if i < _on else Look.PLATE)


## A small picture of an enemy, from its model. It's drawn once, and then kept.
class Face:
	extends PanelContainer

	func _init(foe: Dictionary, side: float) -> void:
		add_theme_stylebox_override("panel", Look.plate({"fill": Color("2b3122"), "lower": Color("1a1e14"), "border": Color("3a4130"), "corner": 6.0, "margin": 2}))
		custom_minimum_size = Vector2(side, side)
		tooltip_text = "%s\n%s" % [foe.name, foe.text]
		var stand := Stand.new()
		stand.still = true
		var machine := Machine.new()
		machine.build({"kind": foe.id, "rig": foe.rig}, Paints.ENEMY)
		stand.put(machine)
		stand.frame(machine.box, 1.02)
		add_child(stand)
