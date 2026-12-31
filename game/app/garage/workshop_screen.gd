class_name WorkshopScreen
extends BenchScreen
## Between two maps: repair, buy, sell, and rebuild the mech out of whatever's been found.

var route := RouteStrip.new()

var _run := {}


func _ready() -> void:
	tinker.home = false
	_title.text = "Workshop"
	_coin.show_picture(Thumb.icon("scrap"))
	route.position = Vector2(440, 10)
	route.size = Vector2(440, 50)
	add_child(route)
	bins.second_words = func(id: String) -> String:
		return "Right-click to sell for %d." % Kit.one(id).worth if tinker.bench.bins.has(id) else ""
	bins.second.connect(func(id: String) -> void:
		if tinker.bench.bins.has(id):
			attempt(game.sell(id), "till")
		else:
			note("There's no end of those, so nobody will buy one."))
	super()


func _pages() -> Array:
	return [["sale", "For sale, %d" % _run.stock.size()]]


## Out here, the bins are whatever's in the van.
func _bins_words() -> String:
	return "In the van, %d of %d" % [_run.van, _run.van_holds]


func refresh() -> void:
	_run = game.run()
	_purse.text = "%d scrap" % _run.scrap
	route.show_run(_run)
	tinker.refresh(_run)
	super()
	TinkerBench.empty(_top)
	_tool(_top, "Sound", "How loud it is. M turns it off and on.", ask_sound)
	_tool(_top, "Drive home", "Ends the run here, with everything you have.", ask_home)
	_tool(_top, "Back to the garage", "The run waits here for you.", func() -> void: app.go(GarageScreen.new()))
	TinkerBench.empty(_corner)
	var next: Dictionary = _run.maps[_run.finished]
	var about := Label.new()
	about.theme_type_variation = "SmallLabel"
	about.text = "%s: %s" % [next.name, next.text]
	_corner.add_child(about)
	_tool(_corner, "On to the next map", "Closes the workshop. What's left on the shelves stays here.", _ask_leave, "PrimaryButton")
	_tool(_corner, "Test fire", "Shoot what you've built at some targets. They don't shoot back.", test_fire)


func _fill() -> void:
	for i: int in _run.stock.size():
		var ware: Dictionary = _run.stock[i]
		var part := Kit.one(ware.piece)
		var enough: bool = ware.price <= _run.scrap
		var card := Card.make(Vector2(264, 112), {
			"title": part.name, "corner": part.place_name, "words": Kit.about(ware.piece),
			"foot": "Buy for %d scrap" % ware.price, "foot_colour": Look.MEND if enough else Look.HARM,
			"picture": Kit.icon(ware.piece), "times": 2})
		card.disabled = not enough
		card.tooltip_text = "%s %s." % [part.text, Kit.sizes(ware.piece)] if part.kind == "weapon" else part.text
		card.pressed.connect(func() -> void: attempt(game.buy(i), "till"))
		for enter: Signal in [card.mouse_entered, card.focus_entered]:
			enter.connect(tinker.look_at_piece.bind(ware.piece))
		for leave: Signal in [card.mouse_exited, card.focus_exited]:
			leave.connect(tinker.look_at_piece.bind(""))
		_put(card)
	_hint("Everything's been sold." if _run.stock.is_empty() else "What you buy goes in your bins. Point at something to see what it would do to the part you've picked, if it fits.")


func _ask_leave() -> void:
	if _run.van > _run.van_holds:
		note("The van only holds %d. Fit or sell %d more." % [_run.van_holds, _run.van - _run.van_holds])
		return
	var broken: Array[String] = []
	for part: String in tinker.parts():
		var item: Dictionary = tinker.bench.parts[part]
		if item.get("wrecked", false):
			broken.append(item.name)
	if broken.is_empty():
		build_then(leave)
		return
	AskBox.put(self, "Go on as you are?", "Still wrecked: %s." % ", ".join(broken), [
		["Stay", func() -> void: pass],
		["Go on", build_then.bind(leave)]])


func leave() -> void:
	if game.go_on():
		app.save()
		app.follow()
	else:
		note(game.last_problem())
