class_name GarageScreen
extends BenchScreen
## Home: tinker with the mech, unlock parts, build, keep blueprints, and set out.

const CARD := Vector2(264, 94)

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
	return [["parts", "%s to fit" % ("Weapons" if tinker.part in ["left", "right"] else ("Bodies" if tinker.part == "body" else "Chassis"))], ["upgrades", "Upgrades"], ["blueprints", "Blueprints"]]


func refresh() -> void:
	_home = game.garage()
	_run = game.run()
	_purse.text = Words.count(_home.cores, "core")
	tinker.refresh()
	if name_box.get_parent() != null:
		name_box.get_parent().remove_child(name_box)
	super()
	TinkerBench._empty(_top)
	var record := Label.new()
	record.theme_type_variation = "FaintLabel"
	record.text = "%s, %d won" % [Words.count(_home.runs, "run"), _home.won] if _home.runs > 0 else "No runs yet"
	_top.add_child(record)
	TinkerBench._empty(_corner)
	if _run.is_empty():
		_tool(_corner, "Set out", _chapter().text, set_out, "PrimaryButton")
		_tool(_corner, "Test drive", "Try this mech on one map. Nothing is won or lost.", _choose_drive)
	else:
		_tool(_corner, "Carry on with the run", "Map %d of %d. The mech out there isn't this one." % [mini(_run.finished + 1, _run.maps.size()), _run.maps.size()], app.follow, "PrimaryButton")
		var row := HBoxContainer.new()
		_tool(row, "Test drive", "Try this mech on one map. Nothing is won or lost.", _choose_drive)
		_tool(row, "Give up the run", "Ends it here. You keep the cores from the maps you've finished.", _ask_give_up)
		_corner.add_child(row)


func _chapter() -> Dictionary:
	return game.catalogue().chapters[0]


func _fill() -> void:
	match tab:
		"parts": _fill_parts()
		"upgrades": _fill_upgrades()
		"blueprints": _fill_blueprints()


func _fill_parts() -> void:
	for item: Dictionary in game.shelf(true, tinker.part):
		var locked: bool = item.cost > 0
		var card := Card.make(CARD, {"title": item.name, "words": item.text, "corner": "Fitted" if item.fitted else (Words.count(item.cost, "core") if locked else ""),
			"picture": Thumb.part(item.kind, item.id), "tint": Color(0.4, 0.42, 0.4) if locked else Color.WHITE})
		card.tooltip_text = Words.facts(item) + ("\nLocked. You can also take one from an enemy mech, on a run you win." if locked and item.kind == "weapon" else "")
		card.toggle_mode = true
		card.set_pressed_no_signal(item.fitted)
		_put(card)
		tinker.offer(card, item.change, not locked and not item.fitted)
		if locked:
			card.pressed.connect(func() -> void:
				card.set_pressed_no_signal(false)
				_ask_unlock(item))
		elif item.fitted:
			card.pressed.connect(func() -> void: card.set_pressed_no_signal(true))


func _ask_unlock(item: Dictionary) -> void:
	if _home.cores < item.cost:
		note("%s takes %s, and you have %d." % [item.name, Words.count(item.cost, "core"), _home.cores])
		return
	AskBox.put(self, "Unlock %s?" % item.name, "It takes %d of your %s, for good.\n\n%s" % [item.cost, Words.count(_home.cores, "core"), Words.facts(item)], [
		["Unlock", func() -> void:
			if game.unlock(item.kind, item.id):
				game.tinker(true, item.change)
				done()
			else:
				note(game.last_problem())],
		["Not yet", func() -> void: pass],
	])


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
	_hint("Cores come from finished maps, whether or not you win the run. %s" % (
		"The rack holds %s, and %d on the mech now." % [Words.count(_home.rack, "mod"), _home.fitted] if _home.rack > 0 else "Mods you hold when a run ends are known here from then on, but it takes a Mod Rack to set out with one."))


func _fill_blueprints() -> void:
	var row := HBoxContainer.new()
	row.custom_minimum_size.x = 800
	row.add_child(name_box)
	_tool(row, "Keep this mech", "Saves its parts, dials and mods. The same name again replaces the old one.", _keep)
	_cards.add_child(row)
	for i: int in _home.blueprints.size():
		var plan: Dictionary = _home.blueprints[i]
		var card := Card.make(CARD, {"title": plan.name, "words": plan.parts, "picture": Thumb.icon("blueprint")})
		card.pressed.connect(func() -> void:
			AskBox.put(self, "Rebuild as %s?" % plan.name, "The mech changes to this blueprint. How it's tuned now is lost, unless you've kept it as one too.", [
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

func set_out() -> void:
	if game.set_out(_chapter().id, randi_range(1, 2_000_000_000)):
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
	AskBox.put(self, "Give up the run?", "You keep %s from the maps you've finished, and any mods you hold are known here from now on. The rest is gone." % Words.count(_run.cores, "core"), [
		["Give up", func() -> void:
			if game.give_up():
				app.save()
				app.follow()],
		["Carry on", func() -> void: pass],
	])
