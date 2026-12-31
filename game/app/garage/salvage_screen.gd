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
## What was picked up on the map, which is in the bins already.
var _haul := HFlowContainer.new()
var _offers := HFlowContainer.new()
var _sides := HBoxContainer.new()
var _note := Label.new()
var _top := HBoxContainer.new()
var leave := Button.new()
var _bench := {}
## Each part to what would go on it.
var _fits := {}


func _ready() -> void:
	_title.theme_type_variation = "TitleLabel"
	_title.text = "Salvage"
	_title.position = Vector2(20, 2)
	_purse.theme_type_variation = "HeadingLabel"
	_purse.add_theme_color_override("font_color", Look.HAZARD)
	_purse.position = Vector2(290, 14)
	var coin := Thumb.new(Thumb.icon("scrap"))
	coin.position = Vector2(252, 10)
	route.position = Vector2(450, 6)
	route.size = Vector2(390, 50)
	_picks.theme_type_variation = "HeadingLabel"
	_picks.position = Vector2(20, 72)
	_found.theme_type_variation = "HeadingLabel"
	for way: String in ["h_separation", "v_separation"]:
		_offers.add_theme_constant_override(way, 12)
	_note.add_theme_color_override("font_color", Look.HARM)
	var home := Button.new()
	home.text = "Back to the garage"
	home.tooltip_text = "The run waits here for you."
	home.theme_type_variation = "TagButton"
	home.pressed.connect(func() -> void: app.go(GarageScreen.new()))
	var loud := Button.new()
	loud.text = "Settings"
	loud.tooltip_text = "The sound and the picture."
	loud.theme_type_variation = "TagButton"
	loud.pressed.connect(ask_settings)
	leave.text = "Leave the rest"
	leave.theme_type_variation = "PrimaryButton"
	leave.pressed.connect(func() -> void: _then(game.go_on()))
	_top.alignment = BoxContainer.ALIGNMENT_END
	_top.add_child(loud)
	_top.add_child(home)
	for each: Control in [_title, coin, _purse, route, _picks, _found, _haul, _offers, facts, _sides, _note, _top, leave]:
		add_child(each)
	resized.connect(func() -> void:
		_arrange()
		refresh())
	_arrange()
	refresh()


func _arrange() -> void:
	var right := size.x - 16
	var low := size.y - 16
	_top.position = Vector2(right - 420, 10)
	_top.size = Vector2(420, 36)
	facts.position = Vector2(right - 368, 74)
	facts.size = Vector2(368, low - 74 - 158)
	_sides.position = Vector2(right - 368, low - 150)
	leave.position = Vector2(right - 368, low - 62)
	leave.size = Vector2(368, 62)
	var wide := right - 368 - 28
	_offers.position = Vector2(16, 116)
	_offers.size = Vector2(wide, low - 116 - 130)
	_note.position = Vector2(20, low - 30)


func refresh() -> void:
	var run := game.run()
	_bench = game.bench(false)
	for part: String in ["left", "right", "roof", "body", "chassis"]:
		_fits[part] = game.fits(false, part)
	facts.parts.assign([_side])
	_purse.text = "%d scrap" % run.scrap
	_picks.text = "Take %s" % ("one thing" if run.picks == 1 else "%d things" % run.picks)
	route.show_run(run)
	facts.show_facts(_bench.facts)
	TinkerBench.empty(_offers)
	cards.clear()
	for i: int in run.offers.size():
		var card := _card(run.offers[i])
		cards.append(card)
		_offers.add_child(card)
		card.pressed.connect(func() -> void: _then(game.take(i), "picked_up"))
	_show_haul(run.found)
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


## Right under what there is to choose from.
func _show_haul(found: Array) -> void:
	TinkerBench.empty(_haul)
	var rows := _rows()
	var y := 116.0 + rows * ((238.0 if rows <= 2 else 164.0) + 12.0) + 14.0
	_found.text = "Already in your bins, from that map" if not found.is_empty() else ""
	_found.position = Vector2(20, y)
	_haul.position = Vector2(18, y + 36)
	_haul.size = Vector2(_offers.size.x, 80)
	var counts := {}
	for id: String in found:
		counts[id] = counts.get(id, 0) + 1
	# As large as they can be on the lines there's room for.
	var side := 76.0
	while side > 40.0 and ceilf(counts.size() * (side + 4) / _haul.size.x) * (side + 4) > size.y - y - 60:
		side -= 4.0
	for id: String in counts:
		var cell := PieceCell.make(id, counts[id], "", true)
		cell.custom_minimum_size = Vector2(side, side)
		cell.tooltip_text = "%s\n%s" % [Kit.title(id), Kit.one(id).text]
		_haul.add_child(cell)


func _across() -> int:
	return 3 if _offers.size.x < 1100 else 4


func _rows() -> int:
	return ceili(game.run().offers.size() / float(_across()))


func _card(offer: Dictionary) -> Card:
	# With more than two rows of them there's no room for large pictures.
	var across := _across()
	var tall := _rows() <= 2
	var card := _offer_card(offer, Vector2((_offers.size.x - 12 * (across - 1)) / across - 0.5, 238 if tall else 164))
	card.tall = tall
	card.times = 3 if tall else 2
	return card


func _offer_card(offer: Dictionary, area: Vector2) -> Card:
	if offer.type == "scrap":
		return Card.make(area, {"title": "%d scrap" % offer.scrap, "words": "For repairs and components.", "picture": Thumb.icon("scrap"), "times": 2})
	var part := Kit.one(offer.piece)
	var place: String = _side if part.kind == "weapon" else part.kind
	var why: String = _fits.get(place, {}).get(offer.piece, "")
	var have: int = _bench.bins.get(offer.piece, 0) + int(_bench.parts.values().any(func(p: Dictionary) -> bool: return p.get("places", []).any(func(q: Dictionary) -> bool: return q.piece == offer.piece)))
	var on := {"left": "left weapon", "right": "right weapon", "roof": "roof gun", "body": "body", "chassis": "chassis"}[place] as String
	var card := Card.make(area, {
		"title": part.name, "corner": "%s, %s" % [part.place_name, Kit.sizes(offer.piece).to_lower()] if part.kind == "weapon" else part.place_name,
		"words": Kit.about(offer.piece), "foot": ("Fits your %s now" % on if why == "" else "Won't go on your %s as it is" % on) + (". You have one" if have > 0 else ""),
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
