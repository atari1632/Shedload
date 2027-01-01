class_name BenchScreen
extends Screen
## What the garage and a workshop share. On the left is the mech with its parts, and what to do
## next. In the middle is the part that's picked, in pieces, with the numbers underneath. On the
## right is everything you own that isn't fitted, or whatever else its tabs are for.

const BINS := "bins"

## How each mech was when it was last built, so that the montage plays only when there's
## something new to see.
static var _built := {}

var tinker := TinkerBench.new()
var bins := Bins.new()
var tab := BINS

## How far from the edges everything is, and how high the line at the top is.
const EDGE := 16.0
const TOP := 58.0

var _title := Label.new()
var _purse := Label.new()
## What's in the purse, cores or scrap.
var _coin := Thumb.new()
var _top := HBoxContainer.new()
var _tabs := HBoxContainer.new()
var _panel := PanelContainer.new()
var _cards := HFlowContainer.new()
var _room := ScrollContainer.new()
var _note := Label.new()
var _corner := VBoxContainer.new()


func _ready() -> void:
	_title.theme_type_variation = "TitleLabel"
	_title.position = Vector2(20, 2)
	_purse.theme_type_variation = "HeadingLabel"
	_purse.add_theme_color_override("font_color", Look.HAZARD)
	_purse.position = Vector2(290, 14)
	_coin.position = Vector2(252, 10)
	_top.alignment = BoxContainer.ALIGNMENT_END
	tinker.game = game
	tinker.changed.connect(done)
	tinker.refused.connect(note)
	tinker.pointed.connect(bins.point_at)
	tinker.place_picked.connect(func(place: String) -> void:
		tab = BINS
		bins.place = "" if bins.place == place else place
		SoundBox.cue("tab")
		refresh())

	_tabs.add_theme_constant_override("separation", 6)
	_panel.add_theme_stylebox_override("panel", Look.plate({"fill": Color(Look.HULL, 0.96), "lower": Color(Look.HULL_LOW, 0.98), "border": Color("4d553f"), "wear": 14, "margin": 10}))
	_room.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_cards.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for way: String in ["h_separation", "v_separation"]:
		_cards.add_theme_constant_override(way, 8)
	_room.add_child(_cards)
	bins.looked.connect(tinker.look_at_piece)
	bins.chosen.connect(tinker.fit)
	bins.taken.connect(tinker.take_off)
	_panel.add_child(_room)
	_panel.add_child(bins)

	_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_note.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_note.add_theme_font_size_override("font_size", Look.SMALL)
	_corner.alignment = BoxContainer.ALIGNMENT_END
	_corner.add_theme_constant_override("separation", 6)
	for each: Control in [_title, _coin, _purse, _top, tinker, _tabs, _panel, _note, _corner]:
		add_child(each)
	resized.connect(_arrange)
	_arrange()
	refresh()


## Everything on the left has a fixed width, and the bins get the rest of the window.
func _arrange() -> void:
	var low := size.y - EDGE
	_top.position = Vector2(size.x - EDGE - 640, 10)
	_top.size = Vector2(640, 36)
	tinker.position = Vector2(EDGE, TOP)
	tinker.size = Vector2(TinkerBench.WIDE + 12 + 560, low - TOP)
	var from := tinker.position.x + tinker.size.x + 12
	_tabs.position = Vector2(from, TOP)
	_tabs.size = Vector2(size.x - EDGE - from, 34)
	_panel.position = Vector2(from, TOP + 38)
	_panel.size = Vector2(size.x - EDGE - from, low - TOP - 38)
	var under := TOP + TinkerBench.MECH + TinkerBench.EACH * 5
	_corner.position = Vector2(EDGE, low - 156)
	_corner.size = Vector2(TinkerBench.WIDE, 156)
	_note.position = Vector2(EDGE, under)
	_note.size = Vector2(TinkerBench.WIDE, low - 160 - under)


## What's new in the bins, and how many of each.
func _fresh() -> Dictionary:
	return {}


## Each of the tabs after the bins, as [id, words].
func _pages() -> Array:
	return []


## Fills `_cards` for the tab that's open, unless it's the bins.
func _fill() -> void:
	pass


func refresh() -> void:
	TinkerBench.empty(_tabs)
	for page: Array in [[BINS, "Your bins"]] + _pages():
		var button := Button.new()
		button.text = page[1]
		button.toggle_mode = true
		button.theme_type_variation = "TagButton"
		button.set_pressed_no_signal(page[0] == tab)
		button.pressed.connect(turn_to.bind(page[0]))
		_tabs.add_child(button)
	TinkerBench.empty(_cards)
	bins.visible = tab == BINS
	_room.visible = tab != BINS
	var item: Dictionary = tinker.bench.parts[tinker.part]
	bins.show_bins(tinker.bench.bins, _fresh(), tinker.fits, tinker.bench.no_use, item.get("kind", "weapon"))
	for place: String in tinker.drawing.sockets:
		tinker.drawing.sockets[place].open = tab == BINS and bins.place == place
	tinker.drawing.queue_redraw()
	if tab != BINS:
		_fill()


func turn_to(page: String) -> void:
	tab = page
	refresh()


## Something was changed: saves it, and shows how things stand.
func done() -> void:
	note("")
	app.save()
	refresh()


## Does something with the rules, and says so if it can't be done. `sound` is for when it is.
func attempt(worked: bool, sound := "") -> void:
	if worked:
		if sound != "":
			SoundBox.cue(sound)
		done()
	else:
		note(game.last_problem())


func note(words: String, colour := Look.HARM) -> void:
	_note.text = words
	_note.add_theme_color_override("font_color", colour)
	if words != "" and colour == Look.HARM:
		SoundBox.cue("refused")


# ---- Building ----

## Everything the mech is made of. Two mechs with the same are the same mech.
func _made_of() -> Array[String]:
	var all: Array[String] = []
	for part: String in tinker.parts():
		for place: Dictionary in tinker.bench.parts[part].get("places", []):
			all.append("%s %s %s" % [part, place.place, place.piece])
	return all


## For when another save is opened.
static func forget() -> void:
	_built.clear()


## The run's mech starts as the one at home, so there's nothing new to see in the workshop.
static func same_mech() -> void:
	_built[false] = _built.get(true, [])


func _is_new() -> bool:
	return _built.get(tinker.home, []) != _made_of()


## Plays the montage if anything has changed since the last one, and then does something.
func build_then(does: Callable) -> void:
	var before: Array = _built.get(tinker.home, [])
	if not _is_new():
		does.call()
		return
	_built[tinker.home] = _made_of()
	var fresh: Array[String] = []
	var rest: Array[String] = []
	for part: String in tinker.parts():
		for place: Dictionary in tinker.bench.parts[part].get("places", []):
			if place.piece != "":
				(fresh if not before.has("%s %s %s" % [part, place.place, place.piece]) else rest).append(place.piece)
	var show := Montage.new()
	show.pieces.assign((fresh + rest).slice(0, Montage.MOST))
	show.bench = tinker.bench
	show.finished.connect(does)
	add_child(show)


func test_fire() -> void:
	app.go(BattleScreen.new(), {"range": true, "home": tinker.home})


func _tool(to: Container, words: String, tip: String, does: Callable, kind := "TagButton") -> Button:
	var button := Button.new()
	button.text = words
	button.tooltip_text = tip
	button.theme_type_variation = kind
	button.pressed.connect(does)
	to.add_child(button)
	return button


## A card, with a smaller button underneath if `words` says so.
func _put(card: Card, words := "", does := Callable()) -> Card:
	if words == "":
		_cards.add_child(card)
		return card
	var pair := VBoxContainer.new()
	pair.add_theme_constant_override("separation", 3)
	pair.add_child(card)
	_tool(pair, words, "", does).add_theme_font_size_override("font_size", 14)
	_cards.add_child(pair)
	return card


func _hint(words: String) -> void:
	var label := Label.new()
	label.theme_type_variation = "FaintLabel"
	label.text = words
	label.custom_minimum_size.x = _panel.size.x - 36
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_cards.add_child(label)
