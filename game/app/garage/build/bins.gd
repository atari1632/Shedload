class_name Bins
extends Control
## Every component that's lying about, with ways to find the one you want, and what the one
## being pointed at does. Drop a component from the drawing here to take it off.

signal looked(id: String)
signal chosen(id: String)
signal second(id: String)
signal taken(place: String)

const ABOUT := 250.0

## What's shown beside the cells when nothing is pointed at.
var hint := "Drag something to the drawing, or click it. Click a place on the drawing to see what goes there."
## What a right click does, for the line under a component. "" if nothing.
var second_words := Callable()
var cells: Array[PieceCell] = []
var place := ""            ## Only what goes in this place, or "" for all of them.
var fitting := true        ## Only what would fit.
var size_wanted := ""
var damage := ""

var _bins := {}
var _fits := {}
var _kind := "weapon"
var _pointed := ""
var _places := HFlowContainer.new()
var _more := HBoxContainer.new()
var _scroll := ScrollContainer.new()
var _grid := HFlowContainer.new()
var _drawn := Control.new()


func _ready() -> void:
	for flow: HFlowContainer in [_places, _grid]:
		for way: String in ["h_separation", "v_separation"]:
			flow.add_theme_constant_override(way, 5 if flow == _places else 4)
	_more.add_theme_constant_override("separation", 5)
	_places.position = Vector2(0, 0)
	_more.position = Vector2(0, 37)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(_grid)
	_drawn.draw.connect(_draw_about)
	_drawn.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_drawn.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	for each: Control in [_places, _more, _scroll, _drawn]:
		add_child(each)
	resized.connect(_arrange)
	_arrange()


func _arrange() -> void:
	var wide := size.x - ABOUT - 12
	_places.size = Vector2(wide, 30)
	_more.size = Vector2(wide, 30)
	_scroll.position = Vector2(0, 78)
	_scroll.size = Vector2(wide, size.y - 78)
	_drawn.position = Vector2(size.x - ABOUT, 0)
	_drawn.size = Vector2(ABOUT, size.y)


## `bins` is id to how many, and `fits` is id to why it won't go on the part, or "".
func show_bins(bins: Dictionary, fits: Dictionary, kind: String) -> void:
	_bins = bins
	_fits = fits
	if kind != _kind:
		_kind = kind
		place = ""
	_fill()


func only(which: String) -> void:
	place = "" if place == which else which
	_fill()


func point_at(id: String) -> void:
	_pointed = id
	_drawn.queue_redraw()


func _fill() -> void:
	var places: Array[Array] = []
	var here: Array[String] = []
	for id in Kit.order:
		var part := Kit.one(id)
		if part.kind != _kind or not _bins.has(id) and not part.plain:
			continue
		if fitting and _fits.get(id, "no") != "":
			continue
		if not places.any(func(p: Array) -> bool: return p[0] == part.place):
			places.append([part.place, part.place_name])
		if place != "" and part.place != place or size_wanted != "" and not part.sizes.has(size_wanted) or damage != "" and part.damage != damage:
			continue
		here.append(id)
	TinkerBench.empty(_places)
	_chip(_places, "All", place == "", func() -> void: only(""))
	for each in places:
		_chip(_places, each[1], place == each[0], only.bind(each[0]))
	TinkerBench.empty(_more)
	# Only a weapon has sizes and kinds of damage. The rest have more places instead.
	_chip(_more if _kind == "weapon" else _places as Container, "Fits this", fitting, func() -> void:
		fitting = not fitting
		_fill(), "Only what would go on the part you've picked, as it is now.")
	if _kind == "weapon":
		for id: String in Kit.SIZES:
			_chip(_more, Kit.SIZES[id], size_wanted == id, func() -> void:
				size_wanted = "" if size_wanted == id else id
				_fill())
		for id: String in Kit.DAMAGE:
			var chip := _chip(_more, "", damage == id, func() -> void:
				damage = "" if damage == id else id
				_fill(), "Types and loads that do %s damage." % Kit.DAMAGE[id].to_lower())
			chip.icon = Thumb.icon("kind_" + id)
	var at := _scroll.scroll_vertical
	TinkerBench.empty(_grid)
	cells.clear()
	for id in here:
		var cell := PieceCell.make(id, _bins.get(id, -1), _fits.get(id, ""))
		cell.looked.connect(func(what: String) -> void:
			point_at(what)
			looked.emit(what))
		cell.chosen.connect(chosen.emit)
		cell.second.connect(second.emit)
		cells.append(cell)
		_grid.add_child(cell)
	if here.is_empty():
		var words := Label.new()
		words.theme_type_variation = "FaintLabel"
		words.text = "Nothing like that in the bins."
		_grid.add_child(words)
	_scroll.set_deferred("scroll_vertical", at)
	_drawn.queue_redraw()


func _chip(to: Container, words: String, on: bool, does: Callable, tip := "") -> Button:
	var chip := Button.new()
	chip.text = words
	chip.toggle_mode = true
	chip.tooltip_text = tip
	chip.theme_type_variation = "TagButton"
	chip.focus_mode = Control.FOCUS_NONE
	chip.add_theme_font_size_override("font_size", 14)
	chip.set_pressed_no_signal(on)
	if on:
		chip.add_theme_color_override("font_pressed_color", Look.HAZARD)
	chip.pressed.connect(does)
	chip.custom_minimum_size.y = 30
	to.add_child(chip)
	return chip


## What the component being pointed at does.
func _draw_about() -> void:
	var area := Rect2(Vector2.ZERO, _drawn.size)
	_drawn.draw_style_box(get_theme_stylebox("panel", "InsetPanel"), area)
	if _pointed == "":
		Look.draw_flow(_drawn, Vector2(14, 12), Look.flow(hint, area.size.x - 28, 14), Look.FAINT)
		return
	var part := Kit.one(_pointed)
	var icon := Kit.icon(_pointed)
	if icon != null:
		_drawn.draw_texture_rect(icon, Rect2(10, 8, 64, 64), false)
	var name: String = part.name.to_upper()
	Look.stencil(_drawn, Vector2(82, 30), name, Look.fit(name, area.size.x - 94, 18, 11, Look.BLOCK), Look.HAZARD)
	Look.text(_drawn, Vector2(82, 49), part.place_name + (", and a rare find" if part.rare else ""), 13, Look.HAZARD if part.rare else Look.FAINT)
	if part.kind == "weapon":
		Look.text(_drawn, Vector2(82, 66), Kit.sizes(_pointed), 13, Look.FAINT)
	var y := 80.0
	var words := Look.flow(part.text, area.size.x - 28, 14)
	Look.draw_flow(_drawn, Vector2(14, y), words, Look.BONE)
	y += words.height + 6
	var lines := Kit.lines(_pointed)
	var why: String = _fits.get(_pointed, "")
	var foot: String = why
	if foot == "" and second_words.is_valid():
		foot = second_words.call(_pointed)
	var low := Look.flow(foot, area.size.x - 28, 13)
	var room: float = area.size.y - y - (low.height + 14 if foot != "" else 8.0)
	# A long list goes in two columns.
	var columns := 1 if room >= lines.size() * 16.0 else 2
	var down := ceili(lines.size() / float(columns))
	var wide: float = (area.size.x - 28 - 10 * (columns - 1)) / columns
	var step: float = minf(18.0, room / maxf(down, 1))
	if lines.is_empty():
		Look.text(_drawn, Vector2(14, y + 13), "Plain and simple.", 14, Look.FAINT)
	var big := 14
	for line in lines:
		big = mini(big, Look.fit(line.words, wide, mini(14, int(step) - 1), 9, Look.BOLD))
	for i in lines.size():
		var line: Dictionary = lines[i]
		var at := Vector2(14 + (wide + 10) * (i / down), y + 13 + step * (i % down))
		Look.text(_drawn, at, line.words, big, Look.MEND if line.good > 0 else (Look.HARM if line.good < 0 else Look.LAMP), 0, Look.BOLD)
	if foot != "":
		Look.draw_flow(_drawn, Vector2(14, area.size.y - low.height - 10), low, Look.HARM if why != "" else Look.FAINT)


func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	return data is Dictionary and data.get("from", "") != ""


func _drop_data(_at: Vector2, data: Variant) -> void:
	taken.emit(data.from)
