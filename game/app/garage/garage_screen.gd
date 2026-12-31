class_name GarageScreen
extends BenchScreen
## Home: build the mech out of whatever you've collected, build upgrades, keep blueprints,
## and set out.

var name_box := LineEdit.new()

var _home := {}
var _run := {}


func _ready() -> void:
	tinker.home = true
	bins.fresh_words = "New from the last run"
	bins.second.connect(func(_id: String) -> void: note("Only a workshop buys things."))
	_title.text = "Garage"
	_coin.show_picture(Thumb.icon("core"))
	name_box.placeholder_text = "Name for a blueprint"
	name_box.max_length = 24
	name_box.custom_minimum_size = Vector2(260, 0)
	name_box.text_submitted.connect(func(_words: String) -> void: _keep())
	super()


func _exit_tree() -> void:
	if name_box.get_parent() == null:
		name_box.queue_free()


func _pages() -> Array:
	var pages := [["upgrades", "Upgrades"], ["blueprints", "Blueprints"], ["paint", "Paint"]]
	if _has_lathe():
		pages.insert(1, ["lathe", "Lathe"])
	return pages


func _fresh() -> Dictionary:
	return _home.fresh


func _has_lathe() -> bool:
	return _home.upgrades.any(func(u: Dictionary) -> bool: return u.id == "lathe" and u.level > 0)


func refresh() -> void:
	_home = game.garage()
	_run = game.run()
	Coats.on = _home.paint
	_purse.text = Words.count(_home.cores, "core")
	tinker.refresh()
	if name_box.get_parent() != null:
		name_box.get_parent().remove_child(name_box)
	super()
	TinkerBench.empty(_top)
	var record := Label.new()
	record.theme_type_variation = "FaintLabel"
	var cleared: int = _home.areas.values().filter(func(a: Dictionary) -> bool: return a.cleared > 0).size()
	record.text = "%s. %d of %d areas cleared" % [_area().name, cleared, _home.areas.size()]
	record.tooltip_text = "%s, %d won" % [Words.count(_home.runs, "run"), _home.won] if _home.runs > 0 else "No runs yet"
	record.mouse_filter = Control.MOUSE_FILTER_PASS
	_top.add_child(record)
	if OS.is_debug_build() or app.saves.everything:
		_top.add_child(_switch())
	_tool(_top, "Settings", "The sound and the picture.", ask_settings)
	_tool(_top, "Menu", "Back to the front door. Everything's saved.", func() -> void: app.go(MenuScreen.new()))
	TinkerBench.empty(_corner)
	var row := HBoxContainer.new()
	if _run.is_empty():
		_tool(_corner, "Build it" if _is_new() else "Set out", "Off to the map, to pick somewhere.", ready_to_go, "PrimaryButton")
	else:
		_tool(_corner, "Back to the run", "The run is at map %d of %d. The mech out there isn't this one." % [mini(_run.finished + 1, _run.maps.size()), _run.maps.size()], app.follow, "PrimaryButton")
	_tool(row, "Test fire", "Shoot what you've built at some targets. They don't shoot back.", test_fire)
	_tool(row, "Test drive", "Try this mech on one map. Nothing is won or lost.", _choose_drive)
	_corner.add_child(row)
	if not _run.is_empty():
		var fighting: bool = _run.stage == "battle"
		_tool(_corner, "Give up the run" if fighting else "Drive home", "The mech is lost, but what you've found gets home." if fighting else "Ends the run here, with everything you have.", ask_home)


## Only in a debug build: the way to the garage with everything in it, and back.
func _switch() -> Button:
	var on := app.saves.everything
	var switch := Button.new()
	switch.text = "Everything unlocked" if on else "Unlock everything"
	switch.tooltip_text = "Goes back to your own garage, just as you left it." if on else "For trying things out. Opens another garage, with some of everything, plenty of cores and every road open. Your own garage and run are left alone."
	switch.theme_type_variation = "TagButton"
	switch.toggle_mode = true
	switch.set_pressed_no_signal(on)
	switch.focus_mode = Control.FOCUS_NONE
	if on:
		switch.add_theme_color_override("font_pressed_color", Look.HAZARD)
	switch.toggled.connect(app.unlock)
	return switch


## Where the lorry is.
func _area() -> Dictionary:
	return game.catalogue().areas.filter(func(a: Dictionary) -> bool: return a.id == _home.here)[0]


func _fill() -> void:
	match tab:
		"lathe": _fill_lathe()
		"upgrades": _fill_upgrades()
		"blueprints": _fill_blueprints()
		"paint": _fill_paint()


func _fill_lathe() -> void:
	for each: Dictionary in game.copies():
		var enough: bool = each.cost <= _home.cores
		var card := _component(each.piece, {"corner": Kit.one(each.piece).place_name, "foot": "Copy for %s" % Words.count(each.cost, "core"), "foot_colour": Look.MEND if enough else Look.HARM})
		card.disabled = not enough
		card.pressed.connect(func() -> void:
			if game.copy(each.piece):
				SoundBox.cue("repair")
				done()
				note("Another %s for the bins." % Kit.title(each.piece), Look.MEND)
			else:
				note(game.last_problem()))
		_put(card)
	_hint("It copies anything you own, except rare finds. Nobody knows how those were made.")


func _component(id: String, facts: Dictionary) -> Card:
	facts.merge({"title": Kit.title(id), "words": Kit.about(id), "picture": Kit.icon(id), "times": 2})
	var card := Card.make(Vector2(286, 112), facts)
	card.tooltip_text = Kit.one(id).text
	return card


func _fill_upgrades() -> void:
	for each: Dictionary in _home.upgrades:
		var full: bool = each.cost < 0
		var card := Card.make(Vector2(286, 112), {
			"title": each.name, "corner": "%d of %d" % [each.level, each.most], "words": each.text,
			"foot": "As good as it gets" if full else "Next: %s" % Words.count(each.cost, "core"),
			"foot_colour": Look.FAINT if full else (Look.MEND if each.cost <= _home.cores else Look.HARM),
			"picture": Thumb.icon("scrap" if each.id == "stores" else each.id), "times": 2,
		})
		card.disabled = full or each.cost > _home.cores
		card.pressed.connect(func() -> void:
			AskBox.put(self, "Build %s?" % each.name, "It takes %d of your %s, for good.\n\n%s" % [each.cost, Words.count(_home.cores, "core"), each.text], [
				["Build", func() -> void: attempt(game.build(each.id), "hammer")],
				["Not yet", func() -> void: pass]]))
		_put(card)
	_hint("Cores come from finished maps, whether or not you win the run.")


func _fill_blueprints() -> void:
	var row := HBoxContainer.new()
	row.custom_minimum_size.x = _panel.size.x - 36
	row.add_child(name_box)
	_tool(row, "Keep this mech", "Saves every component on it. The same name again replaces the old one.", _keep)
	_cards.add_child(row)
	for i: int in _home.blueprints.size():
		var plan: Dictionary = _home.blueprints[i]
		var card := Card.make(Vector2(286, 94), {"title": plan.name, "words": plan.parts, "picture": Thumb.icon("blueprint"), "times": 2})
		card.pressed.connect(func() -> void:
			AskBox.put(self, "Rebuild as %s?" % plan.name, "The mech is put together from this blueprint, with something plain wherever you no longer have the component. How it is now is lost, unless you've kept it too.", [
				["Rebuild", func() -> void: attempt(game.follow(i), "fit_heavy")],
				["Not yet", func() -> void: pass]]))
		_put(card, "Throw away", func() -> void:
			AskBox.put(self, "Throw away %s?" % plan.name, "It can't be brought back.", [
				["Throw it away", func() -> void: attempt(game.discard(i))],
				["Keep it", func() -> void: pass]]))


func _fill_paint() -> void:
	var body: String = Kit.one(tinker.bench.parts.body.id).look
	for id: String in Coats.ALL:
		var card := Card.make(Vector2(196, 94), {"title": Coats.ALL[id].name, "words": "On it now" if id == _home.paint else "", "model": "body_" + body, "coat": id})
		card.disabled = id == _home.paint
		card.pressed.connect(func() -> void:
			attempt(game.repaint(id), "paint")
			note("%s it is." % Coats.ALL[id].name, Look.MEND))
		_put(card)
	_hint("It costs nothing, and does nothing. It does look good, though.")


func _keep() -> void:
	if game.keep(name_box.text):
		name_box.text = ""
		done()
		note("Kept.", Look.MEND)
	else:
		note(game.last_problem())


# ---- Leaving ----

## Builds it if there's anything new to build, and asks what next. Otherwise sets out.
func ready_to_go() -> void:
	if not _is_new():
		set_out()
		return
	build_then(func() -> void:
		refresh()
		var arms: Array[String] = []
		for part: String in ["left", "right", "roof"]:
			if not tinker.bench.parts[part].is_empty():
				arms.append(Words.a(tinker.bench.parts[part].name))
		AskBox.put(self, "Ready to roll", "%s on %s%s." % [tinker.bench.parts.body.name, tinker.bench.parts.chassis.name, ", with " + " and ".join(arms) if not arms.is_empty() else ""], [
			["Set out", set_out],
			["Test fire", test_fire],
			["Keep tinkering", func() -> void: pass]]))


func set_out() -> void:
	app.go(MapScreen.new())


func _choose_drive() -> void:
	var choices := []
	for mission: Dictionary in _area().maps:
		choices.append([mission.name, app.test_drive.bind(mission.id)])
	choices.append(["Not now", func() -> void: pass])
	AskBox.put(self, "Test drive", "Which map of %s? Nothing is won or lost on it. The lorry has to be somewhere before you can try your luck there." % _area().name, choices)
