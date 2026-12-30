class_name BenchScreen
extends Screen
## What the garage and a workshop share: a title and what there is to spend, the mech in
## pieces, a strip of cards underneath with tabs, and a corner for what to do next.

var tinker := TinkerBench.new()
var tab := ""

var _title := Label.new()
var _purse := Label.new()
## What's in the purse, cores or scrap.
var _coin := Thumb.new()
var _top := HBoxContainer.new()
var _tabs := HBoxContainer.new()
var _cards := HFlowContainer.new()
var _note := Label.new()
var _corner := VBoxContainer.new()


func _ready() -> void:
	_title.theme_type_variation = "TitleLabel"
	_title.position = Vector2(20, 8)
	_purse.theme_type_variation = "HeadingLabel"
	_purse.add_theme_color_override("font_color", Look.HAZARD)
	_purse.position = Vector2(264, 22)
	_coin.position = Vector2(226, 18)
	_top.alignment = BoxContainer.ALIGNMENT_END
	_top.position = Vector2(864, 18)
	_top.size = Vector2(400, 36)
	tinker.game = game
	tinker.position = Vector2(16, 74)
	tinker.size = Vector2(1248, 548)
	tinker.changed.connect(done)
	tinker.refused.connect(note)

	var strip := PanelContainer.new()
	strip.position = Vector2(16, 502)
	strip.size = Vector2(868, 284)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	var room := ScrollContainer.new()
	room.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	room.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_cards.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for way: String in ["h_separation", "v_separation"]:
		_cards.add_theme_constant_override(way, 8)
	room.add_child(_cards)
	column.add_child(_tabs)
	column.add_child(room)
	strip.add_child(column)

	_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_note.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_note.position = Vector2(900, 626)
	_note.size = Vector2(360, 44)
	_corner.position = Vector2(896, 676)
	_corner.size = Vector2(368, 110)
	_corner.alignment = BoxContainer.ALIGNMENT_END
	for each: Control in [_title, _coin, _purse, _top, tinker, strip, _note, _corner]:
		add_child(each)
	if tab == "":
		tab = _pages()[0][0]
	refresh()


## Each of the strip's tabs, as [id, words].
func _pages() -> Array:
	return []


func _fill() -> void:
	pass


func refresh() -> void:
	TinkerBench._empty(_tabs)
	for page: Array in _pages():
		var button := Button.new()
		button.text = page[1]
		button.toggle_mode = true
		button.theme_type_variation = "TagButton"
		button.set_pressed_no_signal(page[0] == tab)
		button.pressed.connect(turn_to.bind(page[0]))
		_tabs.add_child(button)
	TinkerBench._empty(_cards)
	_fill()


func turn_to(page: String) -> void:
	tab = page
	refresh()


## Something was changed: saves it, and shows how things stand.
func done() -> void:
	note("")
	app.save()
	refresh()


## Does something with the rules, and says so if it can't be done.
func attempt(worked: bool) -> void:
	if worked:
		done()
	else:
		note(game.last_problem())


func note(words: String, colour := Look.HARM) -> void:
	_note.text = words
	_note.add_theme_color_override("font_color", colour)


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
