class_name MapScreen
extends Screen
## The world map. Pick an area and the van drives there, if there's an open road. Then
## set out on its run, or go back to the garage, which comes along.

const PANEL := 384.0
## How big the van and the flags are drawn, and how fast the van goes, in the map's own
## pixels a second.
const PACE := 190.0

var land := Land.new()
var picked := ""          ## The id of the area being looked at, or "" for none.
var busy := false         ## While the van is on the road.

var _areas := {}          ## Id to what the catalogue says.
var _roads := {}          ## Id to {cleared, open, left}, from the garage.
var _panel := PanelContainer.new()
var _column := VBoxContainer.new()
var _plates := {}         ## Id to the button with its name on.


func _ready() -> void:
	for area: Dictionary in game.catalogue().areas:
		_areas[area.id] = area
	_roads = game.garage().areas
	var here: String = game.garage().here
	land.show_roads(_areas, _roads)
	land.van = Vector2(_areas[here].at)
	add_child(land)
	for id: String in _areas:
		_plates[id] = _plate(id)
		land.add_child(_plates[id])

	var title := Control.new()
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	title.draw.connect(func() -> void: Look.text_edged(title, Vector2(22, 52), "WHERE TO?", Look.TITLE, Look.HAZARD, 0, Look.STENCIL, 9))
	add_child(title)
	var back := Button.new()
	back.text = "Back to the garage"
	back.position = Vector2(20, 742)
	back.pressed.connect(func() -> void: app.go(GarageScreen.new()))
	add_child(back)

	_panel.position = Vector2(1280 - PANEL - 16, 16)
	_panel.size = Vector2(PANEL, 768)
	# Over the flags, which are over the names.
	for each: Control in [title, back, _panel]:
		each.z_index = 2
	_column.add_theme_constant_override("separation", 9)
	_panel.add_child(_column)
	add_child(_panel)
	pick(here, true)


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		app.go(GarageScreen.new())


# ---- Getting about ----

## Looks at an area, and drives there if there's a way.
func pick(id: String, now := false) -> void:
	if busy and not now:
		land.arrive()      # A second click hurries it along.
	picked = id
	_fill()
	for each: String in _plates:
		(_plates[each] as Button).set_pressed_no_signal(each == id)
	land.look_at_area(id, 1280 - PANEL - 16, now)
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
	plate.modulate.a = 1.0 if _roads[id].open else 0.72
	plate.pressed.connect(pick.bind(id))
	return plate


func _fill() -> void:
	TinkerBench.empty(_column)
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
	for foe: Dictionary in _locals(area):
		crowd.add_child(_face(foe))
	_column.add_child(crowd)
	if not area.boss.is_empty():
		_label("AND AT THE END", "StencilLabel")
		var last := HBoxContainer.new()
		last.add_child(_face(area.boss, 104))
		var words := _label("%s. %s" % [area.boss.name, area.boss.text], "", last)
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_column.add_child(last)

	var gap := Control.new()
	gap.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_column.add_child(gap)
	if road.open:
		var go := Button.new()
		go.text = "Start the run"
		go.theme_type_variation = "PrimaryButton"
		go.pressed.connect(set_out)
		_column.add_child(go)
		go.grab_focus()
	else:
		_label(_why_closed(area, road)).add_theme_color_override("font_color", Look.HARM)


func _why_closed(area: Dictionary, road: Dictionary) -> String:
	var from: Array = area.from.map(func(id: String) -> String: return _areas[id].name)
	var names: String = from[0] if from.size() == 1 else ", ".join(from.slice(0, -1)) + " or " + str(from[-1])
	if road.left > 0:
		var first := "Clear %s first" % Words.count(road.left, "more area")
		var reached: bool = area.from.any(func(id: String) -> bool: return app.game.garage().areas[id].cleared > 0)
		return "The road's closed. %s." % (first if reached else "%s, with %s among them" % [first, names])
	return "The road's closed. Clear %s to open it." % names


## Who lives here: those met nowhere else first, and no more than there's room for.
func _locals(area: Dictionary) -> Array:
	var elsewhere := {}
	for id: String in _areas:
		if id != area.id:
			for foe: Dictionary in _areas[id].enemies:
				elsewhere[foe.id] = true
	var seen: Array = area.enemies.filter(func(f: Dictionary) -> bool: return Painted.foe(f.id) != null)
	var own := seen.filter(func(f: Dictionary) -> bool: return not elsewhere.has(f.id))
	return (own + seen.filter(func(f: Dictionary) -> bool: return elsewhere.has(f.id))).slice(0, 8)


func _face(foe: Dictionary, side := 78) -> Control:
	var frame := PanelContainer.new()
	frame.theme_type_variation = "InsetPanel"
	frame.add_theme_stylebox_override("panel", Look.plate({"fill": Color("12150e"), "lower": Color("181c13"), "border": Color("3a4130"), "corner": 6.0, "margin": 2}))
	frame.custom_minimum_size = Vector2(side, side)
	frame.tooltip_text = "%s\n%s" % [foe.name, foe.text]
	var picture := Painted.foe(foe.id)
	var thumb := Thumb.new(picture, 2 if picture != null and picture.get_height() < 48 else 1)
	thumb.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	thumb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	frame.add_child(thumb)
	return frame


func _label(words: String, kind := "", into: Control = _column) -> Label:
	var label := Label.new()
	label.text = words
	label.theme_type_variation = kind
	if kind == "" and into == _column:
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		label.custom_minimum_size.x = PANEL - 40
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
