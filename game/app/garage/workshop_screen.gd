class_name WorkshopScreen
extends BenchScreen
## Between two maps: repair, buy, sell, and rebuild the mech from whatever's been found.

var route := RouteStrip.new()

var _run := {}


func _ready() -> void:
	tinker.home = false
	_title.text = "Workshop"
	_coin.show_picture(Thumb.icon("scrap"))
	route.position = Vector2(440, 14)
	route.size = Vector2(440, 50)
	add_child(route)
	super()


func _pages() -> Array:
	var kind: String = {"left": "weapons", "right": "weapons", "body": "bodies", "chassis": "chassis"}[tinker.part]
	return [["sale", "For sale"], ["stash", "Your spare %s, %d" % [kind, game.shelf(false, tinker.part).size()]]]


func refresh() -> void:
	_run = game.run()
	_purse.text = "%d scrap" % _run.scrap
	route.show_run(_run)
	tinker.refresh(_run)
	super()
	TinkerBench._empty(_top)
	_tool(_top, "Back to the garage", "The run waits here for you.", func() -> void: app.go(GarageScreen.new()))
	TinkerBench._empty(_corner)
	var next: Dictionary = _run.maps[_run.finished]
	var about := Label.new()
	about.theme_type_variation = "SmallLabel"
	about.text = "%s: %s" % [next.name, next.text]
	_corner.add_child(about)
	_tool(_corner, "On to the next map", "Closes the workshop. What's left on the shelves stays here.", _ask_leave, "PrimaryButton")


func _fill() -> void:
	if tab == "sale":
		for i: int in _run.stock.size():
			var ware: Dictionary = _run.stock[i]
			var item: Dictionary = ware.item
			var enough: bool = ware.price <= _run.scrap
			var card := Card.make(Vector2(264, 132), {
				"title": item.name, "corner": Words.KINDS[item.kind], "words": item.text,
				"foot": "Buy for %d scrap" % ware.price, "foot_colour": Look.MEND if enough else Look.HARM,
				"picture": Thumb.part(item.kind, item.id)})
			card.tooltip_text = Words.facts(item)
			card.disabled = not enough
			card.pressed.connect(func() -> void:
				if game.buy(i):
					tab = "stash"
					_show_kind(item.kind)
					done()
				else:
					note(game.last_problem()))
			_put(card)
			tinker.offer(card, {"do": "fit", "part": _place_for(item.kind), "ware": i}, false)
		_hint("Everything's been sold." if _run.stock.is_empty() else "What you buy goes with your spares, and you fit it from there. Point at something to see it on the mech.")
		return
	var all := game.shelf(false, tinker.part)
	for item: Dictionary in all:
		var card := Card.make(Vector2(195, 108), {
			"title": item.name, "words": item.text, "corner": Words.count(item.spare, "point") if item.spare > 0 else "",
			"foot": "Wrecked" if item.wrecked else ("%d of %d armour" % [item.armour, item.full]),
			"foot_colour": Look.HARM if item.wrecked or item.armour < item.full else Look.FAINT,
			"picture": Thumb.part(item.kind, item.id), "tint": UnitView.WRECKED if item.wrecked else Color.WHITE})
		card.tooltip_text = Words.facts(item) + "\nClick to fit it."
		_put(card, "Sell for %d scrap" % item.worth, func() -> void: attempt(game.sell(item.from)))
		tinker.offer(card, item.change)
	if all.is_empty():
		_hint("Nothing spare that fits here. Parts you take off, salvage or buy end up here.")


## The place a kind of part would go, which is the picked side for a weapon.
func _place_for(kind: String) -> String:
	if kind == "weapon":
		return tinker.part if tinker.part in ["left", "right"] else "left"
	return kind


func _show_kind(kind: String) -> void:
	tinker.part = _place_for(kind)


func _ask_leave() -> void:
	var broken: Array[String] = []
	for part: String in TinkerBench.PARTS:
		var item: Dictionary = tinker.bench.parts[part]
		if item.get("wrecked", false):
			broken.append(item.name)
	if broken.is_empty():
		leave()
		return
	AskBox.put(self, "Go on as you are?", "Still wrecked: %s." % ", ".join(broken), [
		["Stay", func() -> void: pass],
		["Go on", leave]])


func leave() -> void:
	if game.go_on():
		app.save()
		app.follow()
	else:
		note(game.last_problem())
