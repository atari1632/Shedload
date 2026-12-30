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
var _offers := HFlowContainer.new()
var _sides := HBoxContainer.new()
var _note := Label.new()
var _bench := {}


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
	var leave := Button.new()
	leave.text = "Leave the rest"
	leave.theme_type_variation = "PrimaryButton"
	leave.pressed.connect(func() -> void: _then(game.go_on()))
	leave.position = Vector2(896, 722)
	leave.size = Vector2(368, 62)
	for each: Control in [_title, coin, _purse, route, _picks, _offers, facts, _sides, _note, home, leave]:
		add_child(each)
	refresh()


func refresh() -> void:
	var run := game.run()
	_bench = game.bench(false)
	_purse.text = "%d scrap" % run.scrap
	_picks.text = "Take %s" % ("one thing" if run.picks == 1 else "%d things" % run.picks)
	route.show_run(run)
	facts.show_facts(_bench.facts)
	TinkerBench._empty(_offers)
	cards.clear()
	for i: int in run.offers.size():
		var card := _card(run.offers[i], i)
		cards.append(card)
		_offers.add_child(card)
		card.pressed.connect(func() -> void: _then(game.take(i)))
	TinkerBench._empty(_sides)
	var words := Label.new()
	words.theme_type_variation = "SmallLabel"
	words.text = "Compare weapons on the"
	_sides.add_child(words)
	for side: String in ["left", "right"]:
		var button := Button.new()
		button.text = side.capitalize()
		button.theme_type_variation = "TagButton"
		button.toggle_mode = true
		button.set_pressed_no_signal(side == _side)
		button.pressed.connect(func() -> void:
			_side = side
			refresh())
		_sides.add_child(button)


func _card(offer: Dictionary, at: int) -> Card:
	# With more than two rows of them there's no room for large pictures.
	var tall: bool = game.run().offers.size() <= 6
	var area := Vector2(281, 238 if tall else 164)
	var card := _offer_card(offer, at, area)
	card.tall = tall
	card.times = 2 if tall else 1
	return card


func _offer_card(offer: Dictionary, at: int, area: Vector2) -> Card:
	match offer.type:
		"part":
			var item: Dictionary = offer.item
			var hurt: bool = item.repair > 0
			var card := Card.make(area, {
				"title": item.name, "corner": Words.KINDS[item.kind], "words": "%s\n%s" % [item.text, Words.facts(item)],
				"foot": "%d scrap to repair" % item.repair if hurt else "In good order", "foot_colour": Look.HARM if hurt else Look.MEND,
				"picture": Thumb.part(item.kind, item.id), "tint": UnitView.WRECKED if item.wrecked else Color.WHITE})
			var place: String = _side if item.kind == "weapon" else item.kind
			for enter: Signal in [card.mouse_entered, card.focus_entered]:
				enter.connect(func() -> void: facts.show_facts(_bench.facts, game.try_out(false, {"do": "fit", "part": place, "offer": at})))
			for leave: Signal in [card.mouse_exited, card.focus_exited]:
				leave.connect(func() -> void: facts.show_facts(_bench.facts))
			return card
		"mod":
			return Card.make(area, {"title": offer.mod.name, "corner": "Mod", "words": offer.mod.text, "foot": "Goes on a %s" % Words.KINDS[offer.mod.fits].to_lower(), "picture": Thumb.icon(offer.mod.id)})
	return Card.make(area, {"title": "%d scrap" % offer.scrap, "words": "For repairs, parts and points.", "picture": Thumb.icon("scrap")})


func _then(worked: bool) -> void:
	if not worked:
		_note.text = game.last_problem()
		return
	app.save()
	if game.run().stage == "salvage":
		refresh()
	else:
		app.follow()
