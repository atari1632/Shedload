class_name BenchScreen
extends Screen
## What the garage and a workshop share: a title and what there is to spend, the mech in
## pieces, a strip underneath with tabs, and a corner for what to do next. The first tab is
## the bins.

const BINS := "bins"

## How each mech was when it was last built, so that the montage plays only when there's
## something new to see.
static var _built := {}

var tinker := TinkerBench.new()
var bins := Bins.new()
var tab := BINS

var _title := Label.new()
var _purse := Label.new()
## What's in the purse, cores or scrap.
var _coin := Thumb.new()
var _top := HBoxContainer.new()
var _tabs := HBoxContainer.new()
var _cards := HFlowContainer.new()
var _room := ScrollContainer.new()
var _note := Label.new()
var _corner := VBoxContainer.new()


func _ready() -> void:
	_title.theme_type_variation = "TitleLabel"
	_title.position = Vector2(20, 6)
	_purse.theme_type_variation = "HeadingLabel"
	_purse.add_theme_color_override("font_color", Look.HAZARD)
	_purse.position = Vector2(290, 20)
	_coin.position = Vector2(252, 16)
	_top.alignment = BoxContainer.ALIGNMENT_END
	_top.position = Vector2(664, 16)
	_top.size = Vector2(600, 36)
	tinker.game = game
	tinker.position = Vector2(16, 66)
	tinker.size = Vector2(1248, 548)
	tinker.changed.connect(done)
	tinker.refused.connect(note)
	tinker.pointed.connect(bins.point_at)
	tinker.place_picked.connect(func(place: String) -> void:
		tab = BINS
		bins.fitting = true
		bins.place = "" if bins.place == place else place
		SoundBox.cue("tab")
		refresh())

	_tabs.position = Vector2(16, 486)
	_tabs.size = Vector2(856, 34)
	var strip := PanelContainer.new()
	strip.position = Vector2(16, 520)
	strip.size = Vector2(856, 268)
	strip.add_theme_stylebox_override("panel", Look.plate({"fill": Color(Look.HULL, 0.96), "lower": Color(Look.HULL_LOW, 0.98), "border": Color("4d553f"), "wear": 14, "margin": 12}))
	_room.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_cards.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for way: String in ["h_separation", "v_separation"]:
		_cards.add_theme_constant_override(way, 8)
	_room.add_child(_cards)
	bins.looked.connect(tinker.look_at_piece)
	bins.chosen.connect(tinker.fit)
	bins.taken.connect(tinker.take_off)
	strip.add_child(_room)
	strip.add_child(bins)

	_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_note.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_note.position = Vector2(888, 618)
	_note.size = Vector2(376, 44)
	_corner.position = Vector2(884, 668)
	_corner.size = Vector2(380, 120)
	_corner.alignment = BoxContainer.ALIGNMENT_END
	for each: Control in [_title, _coin, _purse, _top, tinker, _tabs, strip, _note, _corner]:
		add_child(each)
	refresh()


## Each of the strip's tabs after the bins, as [id, words].
func _pages() -> Array:
	return []


func _bins_words() -> String:
	return "Your bins"


## Fills `_cards` for the tab that's open, unless it's the bins.
func _fill() -> void:
	pass


func refresh() -> void:
	TinkerBench.empty(_tabs)
	for page: Array in [[BINS, _bins_words()]] + _pages():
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
	bins.show_bins(tinker.bench.bins, tinker.fits, item.get("kind", "weapon"))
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
	label.custom_minimum_size.x = 800
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_cards.add_child(label)
