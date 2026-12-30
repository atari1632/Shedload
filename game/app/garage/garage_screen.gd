class_name GarageScreen
extends BenchScreen
## Home: build the mech out of whatever you've collected, build upgrades, keep blueprints,
## and set out.

var name_box := LineEdit.new()

var _home := {}
var _run := {}


func _ready() -> void:
	tinker.home = true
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
	return [["upgrades", "Upgrades"], ["blueprints", "Blueprints"]]


func refresh() -> void:
	_home = game.garage()
	_run = game.run()
	_purse.text = Words.count(_home.cores, "core")
	tinker.refresh()
	if name_box.get_parent() != null:
		name_box.get_parent().remove_child(name_box)
	super()
	TinkerBench.empty(_top)
	var record := Label.new()
	record.theme_type_variation = "FaintLabel"
	record.text = "%s, %d won" % [Words.count(_home.runs, "run"), _home.won] if _home.runs > 0 else "No runs yet"
	_top.add_child(record)
	TinkerBench.empty(_corner)
	var row := HBoxContainer.new()
	if _run.is_empty():
		_tool(_corner, "Build it" if _is_new() else "Set out", _chapter().text, ready_to_go, "PrimaryButton")
	else:
		_tool(_corner, "Carry on with the run", "Map %d of %d. The mech out there isn't this one." % [mini(_run.finished + 1, _run.maps.size()), _run.maps.size()], app.follow, "PrimaryButton")
	_tool(row, "Test fire", "Shoot what you've built at some targets. They don't shoot back.", test_fire)
	_tool(row, "Test drive", "Try this mech on one map. Nothing is won or lost.", _choose_drive)
	if not _run.is_empty():
		_tool(row, "Give up the run", "Ends it here. You keep the cores and components you've found.", _ask_give_up)
	_corner.add_child(row)


func _chapter() -> Dictionary:
	return game.catalogue().chapters[0]


func _fill() -> void:
	match tab:
		"upgrades": _fill_upgrades()
		"blueprints": _fill_blueprints()


func _fill_upgrades() -> void:
	for each: Dictionary in _home.upgrades:
		var full: bool = each.cost < 0
		var card := Card.make(Vector2(264, 112), {
			"title": each.name, "corner": "%d of %d" % [each.level, each.most], "words": each.text,
			"foot": "As good as it gets" if full else "Next: %s" % Words.count(each.cost, "core"),
			"foot_colour": Look.FAINT if full else (Look.MEND if each.cost <= _home.cores else Look.HARM),
			"picture": Thumb.icon(each.id),
		})
		card.disabled = full or each.cost > _home.cores
		card.pressed.connect(func() -> void:
			AskBox.put(self, "Build %s?" % each.name, "It takes %d of your %s, for good.\n\n%s" % [each.cost, Words.count(_home.cores, "core"), each.text], [
				["Build", func() -> void: attempt(game.build(each.id))],
				["Not yet", func() -> void: pass]]))
		_put(card)
	_hint("Cores come from finished maps, whether or not you win the run.")


func _fill_blueprints() -> void:
	var row := HBoxContainer.new()
	row.custom_minimum_size.x = 800
	row.add_child(name_box)
	_tool(row, "Keep this mech", "Saves every component on it. The same name again replaces the old one.", _keep)
	_cards.add_child(row)
	for i: int in _home.blueprints.size():
		var plan: Dictionary = _home.blueprints[i]
		var card := Card.make(Vector2(264, 94), {"title": plan.name, "words": plan.parts, "picture": Thumb.icon("blueprint")})
		card.pressed.connect(func() -> void:
			AskBox.put(self, "Rebuild as %s?" % plan.name, "The mech is put together from this blueprint, with something plain wherever you no longer have the component. How it is now is lost, unless you've kept it too.", [
				["Rebuild", func() -> void: attempt(game.follow(i))],
				["Not yet", func() -> void: pass]]))
		_put(card, "Throw away", func() -> void:
			AskBox.put(self, "Throw away %s?" % plan.name, "It can't be brought back.", [
				["Throw it away", func() -> void: attempt(game.discard(i))],
				["Keep it", func() -> void: pass]]))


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
	if game.set_out(_chapter().id, randi_range(1, 2_000_000_000)):
		# The run's mech starts as this one.
		_built[false] = _made_of()
		app.save()
		app.follow()
	else:
		note(game.last_problem())


func _choose_drive() -> void:
	var choices := []
	for mission: Dictionary in game.catalogue().missions:
		choices.append([mission.name, app.test_drive.bind(mission.id)])
	choices.append(["Not now", func() -> void: pass])
	AskBox.put(self, "Test drive", "Which map? Nothing is won or lost on it.", choices)


func _ask_give_up() -> void:
	AskBox.put(self, "Give up the run?", "You keep %s from the maps you've finished, and every component you've found. The scrap is gone." % Words.count(_run.cores, "core"), [
		["Give up", func() -> void:
			if game.give_up():
				app.save()
				app.follow()],
		["Carry on", func() -> void: pass],
	])
