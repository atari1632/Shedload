class_name SalvageScreen
extends Screen
## After a map: take a thing or two from what's lying about.

var route := RouteStrip.new()
var facts := FactsTable.new()
var cards: Array[Card] = []

var _side := "left"
var _title := Label.new()
var _purse := Label.new()
var _picks := Label.new()
var _found := Label.new()
var _offers := HFlowContainer.new()
var _sides := HBoxContainer.new()
var _note := Label.new()
var _bench := {}
## Each part to what would go on it.
var _fits := {}


func _ready() -> void:
	_title.theme_type_variation = "TitleLabel"
	_title.text = "Salvage"
	_title.position = Vector2(20, 8)
	_purse.theme_type_variation = "HeadingLabel"
	_purse.add_theme_color_override("font_color", Look.HAZARD)
	_purse.position = Vector2(264, 22)
	var coin := Thumb.new(Thumb.icon("scrap"))
	coin.position = Vector2(226, 18)
	route.position = Vector2(440, 14)
	route.size = Vector2(440, 50)
	_picks.theme_type_variation = "HeadingLabel"
	_picks.position = Vector2(20, 92)
	_found.theme_type_variation = "SmallLabel"
	_found.position = Vector2(20, 662)
	_found.size = Vector2(860, 60)
	_found.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_offers.position = Vector2(16, 142)
	_offers.size = Vector2(868, 500)
	for way: String in ["h_separation", "v_separation"]:
		_offers.add_theme_constant_override(way, 12)
	facts.position = Vector2(896, 74)
	facts.size = Vector2(368, 548)
	_sides.position = Vector2(896, 630)
	_note.position = Vector2(20, 740)
	_note.add_theme_color_override("font_color", Look.HARM)
	var home := Button.new()
	home.text = "Back to the garage"
	home.tooltip_text = "The run waits here for you."
	home.theme_type_variation = "TagButton"
	home.pressed.connect(func() -> void: app.go(GarageScreen.new()))
	home.position = Vector2(1090, 18)
	var loud := Button.new()
	loud.text = "Sound"
	loud.tooltip_text = "How loud it is. M turns it off and on."
	loud.theme_type_variation = "TagButton"
	loud.pressed.connect(ask_sound)
	loud.position = Vector2(1008, 18)
	var leave := Button.new()
	leave.text = "Leave the rest"
	leave.theme_type_variation = "PrimaryButton"
	leave.pressed.connect(func() -> void: _then(game.go_on()))
	leave.position = Vector2(896, 722)
	leave.size = Vector2(368, 62)
	for each: Control in [_title, coin, _purse, route, _picks, _found, _offers, facts, _sides, _note, loud, home, leave]:
		add_child(each)
	refresh()


func refresh() -> void:
	var run := game.run()
	_bench = game.bench(false)
	for part: String in ["left", "right", "roof", "body", "chassis"]:
		_fits[part] = game.fits(false, part)
	facts.parts.assign([_side])
	_purse.text = "%d scrap" % run.scrap
	_picks.text = "Take %s" % ("one thing" if run.picks == 1 else "%d things" % run.picks)
	_found.text = "Already in the van, from the last map: %s." % ", ".join(run.found.map(Kit.title)) if not run.found.is_empty() else ""
	route.show_run(run)
	facts.show_facts(_bench.facts)
	TinkerBench.empty(_offers)
	cards.clear()
	for i: int in run.offers.size():
		var card := _card(run.offers[i])
		cards.append(card)
		_offers.add_child(card)
		card.pressed.connect(func() -> void: _then(game.take(i), "picked_up"))
	TinkerBench.empty(_sides)
	var words := Label.new()
	words.theme_type_variation = "SmallLabel"
	words.text = "Compare on the"
	_sides.add_child(words)
	for side: String in ["left", "right", "roof"]:
		if _bench.parts[side].is_empty() and side == "roof":
			continue
		var button := Button.new()
		button.text = side.capitalize()
		button.theme_type_variation = "TagButton"
		button.toggle_mode = true
		button.set_pressed_no_signal(side == _side)
		button.pressed.connect(func() -> void:
			_side = side
			refresh())
		_sides.add_child(button)


func _card(offer: Dictionary) -> Card:
	# With more than two rows of them there's no room for large pictures.
	var tall: bool = game.run().offers.size() <= 6
	var area := Vector2(281, 238 if tall else 164)
	var card := _offer_card(offer, area)
	card.tall = tall
	card.times = 3 if tall else 2
	return card


func _offer_card(offer: Dictionary, area: Vector2) -> Card:
	if offer.type == "scrap":
		return Card.make(area, {"title": "%d scrap" % offer.scrap, "words": "For repairs and components.", "picture": Thumb.icon("scrap")})
	var part := Kit.one(offer.piece)
	var place: String = _side if part.kind == "weapon" else part.kind
	var why: String = _fits.get(place, {}).get(offer.piece, "")
	var on := {"left": "left weapon", "right": "right weapon", "roof": "roof gun", "body": "body", "chassis": "chassis"}[place] as String
	var card := Card.make(area, {
		"title": part.name, "corner": "%s, %s" % [part.place_name, Kit.sizes(offer.piece).to_lower()] if part.kind == "weapon" else part.place_name,
		"words": Kit.about(offer.piece), "foot": "Fits your %s now" % on if why == "" else "Won't go on your %s as it is" % on,
		"foot_colour": Look.MEND if why == "" else Look.FAINT, "picture": Kit.icon(offer.piece)})
	card.tooltip_text = part.text + ("" if why == "" else "\n" + why)
	if why == "":
		for enter: Signal in [card.mouse_entered, card.focus_entered]:
			enter.connect(func() -> void: facts.show_facts(_bench.facts, game.try_out(false, {"do": "fit", "part": place, "piece": offer.piece})))
		for leave: Signal in [card.mouse_exited, card.focus_exited]:
			leave.connect(func() -> void: facts.show_facts(_bench.facts))
	return card


func _then(worked: bool, sound := "") -> void:
	if not worked:
		_note.text = game.last_problem()
		SoundBox.cue("refused")
		return
	if sound != "":
		SoundBox.cue(sound)
	app.save()
	if game.run().stage == "salvage":
		refresh()
	else:
		app.follow()
