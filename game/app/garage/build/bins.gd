class_name Bins
extends Control
## Everything you own that isn't fitted to the mech, all in sight at once, place by place. What's
## new comes first, whatever part it's for. Underneath is what the one being pointed at does.
## Drop a component from the drawing here to take it off.
##
## The cells are as large as they can be with all of them still in sight.

signal looked(id: String)
signal chosen(id: String)
signal second(id: String)
signal taken(place: String)

const ABOUT := 134.0
const LARGEST := 76
const SMALLEST := 40
const CAPTION := 17.0
## Between two places on the same line.
const GAP := 12.0

## What's shown underneath when nothing is pointed at.
var hint := "Click something to fit it, or drag it to the drawing. Click a place on the drawing to see only what goes there. What's greyed out won't go on this part as it is."
## What the first group is called.
var fresh_words := "New"
## Whether things can be sold here, by a right click or by dropping them on the till.
var sells := false:
	set(value):
		sells = value
		_till.visible = value
var cells: Array[PieceCell] = []
var place := ""            ## Only what goes in this place, or "" for all of them.
var everything := false    ## What's for other parts of the mech as well.

var _bins := {}
var _fresh := {}
var _fits := {}
var _no_use := []
var _kind := "weapon"
var _pointed := ""
var _which := HBoxContainer.new()
var _scroll := ScrollContainer.new()
var _shelf := Control.new()
var _drawn := Control.new()
var _till := Till.new()
## The captions: {at, words, colour, wide}.
var _captions: Array[Dictionary] = []
## Each group: {title, fresh, cells}.
var _groups: Array[Dictionary] = []


func _ready() -> void:
	_which.add_theme_constant_override("separation", 5)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_shelf.mouse_filter = Control.MOUSE_FILTER_PASS
	_shelf.draw.connect(_draw_captions)
	_scroll.add_child(_shelf)
	_drawn.draw.connect(_draw_about)
	_drawn.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_till.sold.connect(second.emit)
	_till.visible = sells
	for each: Control in [_which, _scroll, _drawn, _till]:
		add_child(each)
	resized.connect(_arrange)
	_arrange()


func _arrange() -> void:
	_which.position = Vector2.ZERO
	_which.size = Vector2(size.x, 28)
	_scroll.position = Vector2(0, 34)
	_scroll.size = Vector2(size.x, maxf(size.y - ABOUT - 42, 10))
	_drawn.position = Vector2(0, size.y - ABOUT)
	_drawn.size = Vector2(size.x - (Till.WIDE + 8 if sells else 0.0), ABOUT)
	_till.position = Vector2(size.x - Till.WIDE, size.y - ABOUT)
	_till.size = Vector2(Till.WIDE, ABOUT)
	_lay_out()


## `bins` is id to how many, `fresh` how many of those are new, and `fits` is id to why it won't
## go on the part, or "". `no_use` are the plain ones to leave out, because nothing here takes them.
func show_bins(bins: Dictionary, fresh: Dictionary, fits: Dictionary, no_use: Array, kind: String) -> void:
	_bins = bins
	_fresh = fresh
	_fits = fits
	_no_use = no_use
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
	TinkerBench.empty(_which)
	var kinds := {"weapon": "weapons", "body": "the body", "chassis": "the chassis"}
	if place != "":
		var named := ""
		for id in Kit.order:
			if Kit.one(id).place == place:
				named = Kit.one(id).place_name
		_chip("Only: %s  x" % named, true, only.bind(""), "Show the rest again.")
	_chip("For %s" % kinds[_kind], place == "" and not everything, func() -> void:
		everything = false
		only(""))
	_chip("Everything", place == "" and everything, func() -> void:
		everything = true
		only(""), "What's for the other parts of the mech as well.")

	TinkerBench.empty(_shelf)
	cells.clear()
	_groups.clear()
	var new_here := {}
	for id in Kit.order:
		var n := mini(_fresh.get(id, 0), _bins.get(id, 0))
		if n > 0 and (place == "" or Kit.one(id).place == place):
			new_here[id] = n
	if not new_here.is_empty():
		var group := {"title": fresh_words, "fresh": true, "cells": [] as Array[PieceCell]}
		for id: String in new_here:
			_add(group, id, new_here[id])
		_groups.append(group)
	var by_place := {}
	# Whatever's for the picked part comes first.
	var kinds_shown := [_kind] + (["weapon", "body", "chassis"].filter(func(k: String) -> bool: return k != _kind) if everything and place == "" else [])
	for kind: String in kinds_shown:
		for id in Kit.order:
			var part := Kit.one(id)
			var left: int = _bins.get(id, 0) - new_here.get(id, 0)
			if part.kind != kind or left <= 0 and (not part.plain or _no_use.has(id)) or place != "" and part.place != place:
				continue
			if not by_place.has(part.place):
				by_place[part.place] = {"title": part.place_name, "fresh": false, "good": [], "rest": []}
			(by_place[part.place].good if _fits.get(id, "no") == "" else by_place[part.place].rest).append(id)
	for each: Dictionary in by_place.values():
		var group := {"title": each.title, "fresh": false, "cells": [] as Array[PieceCell]}
		for id: String in each.good + each.rest:
			_add(group, id, _bins.get(id, 0) - new_here.get(id, 0) if _bins.has(id) else -1)
		_groups.append(group)
	_lay_out()
	_drawn.queue_redraw()


func _add(group: Dictionary, id: String, count: int) -> void:
	var cell := PieceCell.make(id, count, _fits.get(id, "That goes on another part."), group.fresh)
	var kind: String = Kit.one(id).kind
	if kind != _kind:
		cell.elsewhere = kind.capitalize()
	cell.looked.connect(func(what: String) -> void:
		point_at(what)
		looked.emit(what))
	cell.chosen.connect(chosen.emit)
	cell.second.connect(second.emit)
	cells.append(cell)
	(group.cells as Array).append(cell)
	_shelf.add_child(cell)


## Finds the largest cells that leave nothing out of sight, and puts them there.
func _lay_out() -> void:
	if _groups.is_empty() or size.x < SMALLEST * 2:
		_shelf.custom_minimum_size = Vector2.ZERO
		return
	var wide := _scroll.size.x
	var side := LARGEST
	while side > SMALLEST and _put(side, wide, false) > _scroll.size.y:
		side -= 2
	var high := _put(side, wide, false)
	if high > _scroll.size.y:
		wide -= 12      # For the scroll bar.
		high = _put(side, wide, false)
	_put(side, wide, true)
	_shelf.custom_minimum_size = Vector2(wide, high)
	_shelf.queue_redraw()


## Lays every group out with cells of this size, and gives how high they come out. A short group
## shares a line with the one before it.
func _put(side: int, wide: float, really: bool) -> float:
	var at := Vector2.ZERO
	var row := 0.0      ## How high the line is, with its captions.
	if really:
		_captions.clear()
	for group in _groups:
		var shown: Array = group.cells
		var need: float = minf(shown.size() * side, wide)
		if at.x > 0.0 and at.x + maxf(need, Look.width(group.title, 13, Look.BLOCK)) > wide:
			at = Vector2(0, at.y + row)
		var from := at.x
		var y := at.y
		var x := from
		for i in shown.size():
			if x + side > wide + 0.5:
				x = 0.0
				from = 0.0
				y += side
			if really:
				var cell: PieceCell = shown[i]
				cell.position = Vector2(x, y + CAPTION)
				cell.size = Vector2(side - 3, side - 3)
			x += side
		if really:
			_captions.append({"at": Vector2(at.x, at.y), "words": group.title, "fresh": group.fresh})
		row = CAPTION + (y - at.y) + side + 3
		if y > at.y or group.fresh:
			# A long one leaves no room beside it.
			at = Vector2(0, at.y + row)
			row = 0.0
		else:
			at.x = maxf(x, at.x + Look.width(group.title, 13, Look.BLOCK)) + GAP
	return at.y + row


func _chip(words: String, on: bool, does: Callable, tip := "") -> void:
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
	chip.custom_minimum_size.y = 28
	_which.add_child(chip)


func _draw_captions() -> void:
	for each in _captions:
		Look.text(_shelf, each.at + Vector2(1, 12), each.words.to_upper(), 13, Look.HAZARD if each.fresh else Look.FAINT, 0, Look.BLOCK)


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
		_drawn.draw_texture_rect(icon, Rect2(8, 6, 60, 60), false)
	var name: String = part.name.to_upper()
	var half := area.size.x * 0.5
	Look.stencil(_drawn, Vector2(76, 26), name, Look.fit(name, half - 84, 18, 11, Look.BLOCK), Look.HAZARD)
	var kind: String = part.place_name + (", a rare find" if part.rare else "") + (". " + Kit.sizes(_pointed) if part.kind == "weapon" else "")
	Look.text(_drawn, Vector2(76, 44), kind, Look.fit(kind, half - 84, 13, 10), Look.HAZARD if part.rare else Look.FAINT)
	var owned: int = _bins.get(_pointed, 0)
	Look.text(_drawn, Vector2(76, 61), "No end of these" if part.plain else ("You have %d spare" % owned if owned > 0 else "None spare"), 13, Look.FAINT)
	var why: String = _fits.get(_pointed, "")
	if part.kind != _kind:
		Look.draw_flow(_drawn, Vector2(12, 72), Look.flow_in("%s Click it to go to your %s." % [part.text, part.kind], Vector2(half - 20, area.size.y - 78), 14), Look.BONE)
	elif why != "":
		Look.draw_flow(_drawn, Vector2(12, 72), Look.flow_in(why, Vector2(half - 20, area.size.y - 78), 13), Look.HARM)
	else:
		Look.draw_flow(_drawn, Vector2(12, 72), Look.flow_in(part.text, Vector2(half - 20, area.size.y - 78), 14), Look.BONE)
	var lines := Kit.lines(_pointed)
	if lines.is_empty():
		Look.text(_drawn, Vector2(half + 8, 26), "Plain and simple.", 14, Look.FAINT)
		return
	# A long list goes in two columns.
	var columns := 1 if lines.size() <= 8 else 2
	var down := ceili(lines.size() / float(columns))
	var wide: float = (half - 20 - 10 * (columns - 1)) / columns
	var step: float = minf(19.0, (area.size.y - 16) / maxf(down, 1))
	for i in lines.size():
		var line: Dictionary = lines[i]
		var spot := Vector2(half + 8 + (wide + 10) * (i / down), 21 + step * (i % down))
		Look.text(_drawn, spot, line.words, Look.fit(line.words, wide, mini(14, int(step) - 1), 9, Look.BOLD), Look.MEND if line.good > 0 else (Look.HARM if line.good < 0 else Look.LAMP), 0, Look.BOLD)


func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	return data is Dictionary and data.get("from", "") != ""


func _drop_data(_at: Vector2, data: Variant) -> void:
	taken.emit(data.from)
