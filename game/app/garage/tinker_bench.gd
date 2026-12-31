class_name TinkerBench
extends Control
## The mech, its parts to pick from, the drawing of the one that's picked, and what any
## change would do to the whole. The garage and the workshops both use it.
##
## Everything a player does to a mech goes through `alter`, and `look` shows what the same
## change would do.

## The mech is different now, or another part of it is being shown.
signal changed
signal refused(words: String)
## A place on the drawing was clicked.
signal place_picked(place: String)
## The component the pointer is on, or "".
signal pointed(id: String)

## Mixed into the picture of a part that no longer works.
const WRECKED := Color(0.42, 0.38, 0.38)
const WIDE := 252.0
const HIGH := 414.0
## How much of the left is for the mech, and how high each part's card is under it.
const MECH := 168.0
const EACH := 64.0
## What lands with more of a thump than the rest.
const BIG: Array[String] = ["type", "chassis", "body", "engine", "plating"]

var game: Game
## The mech at home, or the one in the run.
var home := true
var part := "left"
var bench := {}
## Component to why it won't go on the picked part, or "".
var fits := {}
var facts := FactsTable.new()
var drawing := Drawing.new()

var _tabs := {}
var _model := MechModel.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_model.position = Vector2(0, -10)
	_model.size = Vector2(WIDE, MECH + 14)
	add_child(_model)
	for each: String in ["left", "right", "roof", "body", "chassis"]:
		var tab := Card.make(Vector2(WIDE, 0), {"toggle_mode": true})
		tab.pressed.connect(pick.bind(each))
		_tabs[each] = tab
		add_child(tab)
	drawing.position = Vector2(WIDE + 12, 0)
	drawing.size = Vector2(560, HIGH)
	drawing.placed.connect(func(id: String) -> void: alter({"do": "fit", "part": part, "piece": id}))
	drawing.taken.connect(take_off)
	drawing.named.connect(func(words: String) -> void: alter({"do": "name", "part": part, "name": words}))
	drawing.refused.connect(refused.emit)
	drawing.place_picked.connect(place_picked.emit)
	drawing.looked.connect(func(what: Dictionary) -> void:
		if what.has("about"):
			pointed.emit(what.about)
		else:
			look({"do": "fit", "part": part, "piece": what.piece} if what.has("piece") else {})
			pointed.emit(what.get("piece", "")))
	add_child(drawing)
	facts.position = Vector2(WIDE + 12, HIGH + 10)
	add_child(facts)
	resized.connect(_arrange)
	_arrange()


func _arrange() -> void:
	facts.size = Vector2(560, maxf(size.y - HIGH - 10, 10))


func pick(which: String) -> void:
	part = which
	changed.emit()


func parts() -> Array[String]:
	var all: Array[String] = ["left", "right"]
	if bench.rig.body.roof:
		all.append("roof")
	all.append_array(["body", "chassis"])
	return all


## Shows how things stand. `run` is the run's own view of itself, in a workshop.
func refresh(run := {}) -> void:
	bench = game.bench(home)
	if not parts().has(part):
		part = "body"
	fits = game.fits(home, part)
	_model.show_bench(bench)
	var shown := parts()
	for each: String in _tabs:
		var tab: Card = _tabs[each]
		tab.visible = shown.has(each)
		if not tab.visible:
			continue
		tab.position = Vector2(0, MECH + shown.find(each) * EACH)
		tab.size = Vector2(WIDE, EACH - 4)
		var item: Dictionary = bench.parts[each]
		tab.set_pressed_no_signal(each == part)
		tab.title = item.get("name", "Nothing")
		tab.foot = "%s: %s" % [{"left": "Left", "right": "Right", "roof": "Roof", "body": "Body", "chassis": "Base"}[each], _state(item) if each != "roof" or not item.is_empty() else "room for a light gun"]
		tab.foot_colour = Look.HARM if item.get("wrecked", false) else Look.FAINT
		tab.picture = null if item.is_empty() else Kit.icon(item.id)
		tab.tint = WRECKED if item.get("wrecked", false) else Color.WHITE
		tab.minis = item.get("places", []).slice(1).map(func(p: Dictionary) -> String: return p.piece)
		tab.refresh()
	var item: Dictionary = bench.parts[part]
	drawing.show_item(part, item, bench.rig.get(part, {}) if item.get("kind", "") == "weapon" else {}, fits)
	_show_jobs(item, run)
	facts.parts.assign([part])
	look({})


static func _state(item: Dictionary) -> String:
	if item.is_empty():
		return "bare, so it can only ram"
	if item.wrecked:
		return "wrecked"
	return "%d armour" % item.full if item.armour == item.full else "%d of %d armour" % [item.armour, item.full]


func _show_jobs(item: Dictionary, run: Dictionary) -> void:
	empty(drawing.jobs)
	if not run.is_empty() and item.get("repair", 0) > 0:
		var mend := _job("Repair for %d" % item.repair, "Makes it as good as new, or as good as your scrap goes.")
		mend.disabled = run.scrap <= 0
		mend.pressed.connect(func() -> void: _tell(game.repair(part), "repair"))
	if part in ["left", "right", "roof"]:
		if part != "roof":
			_offer(_job("Swap", "The left weapon goes on the right, and the right one on the left."), {"do": "swap"})
		if not item.is_empty():
			_offer(_job("Strip", "Takes this weapon to pieces and leaves the side bare. Lighter, and it can still ram."), {"do": "strip", "part": part})


func _job(words: String, tip: String) -> Button:
	var button := Button.new()
	button.text = words
	button.tooltip_text = tip
	button.theme_type_variation = "TagButton"
	button.add_theme_font_size_override("font_size", 14)
	drawing.jobs.add_child(button)
	return button


static func empty(what: Node) -> void:
	for child in what.get_children():
		what.remove_child(child)
		child.queue_free()


# ---- Changing things ----

## Pointing at a button shows what a change would do. Pressing it makes the change.
func _offer(button: BaseButton, change: Dictionary) -> void:
	for enter: Signal in [button.mouse_entered, button.focus_entered]:
		enter.connect(look.bind(change))
	for leave: Signal in [button.mouse_exited, button.focus_exited]:
		leave.connect(look.bind({}))
	button.pressed.connect(alter.bind(change))


## What fitting a component would do, if it fits.
func look_at_piece(id: String) -> void:
	look({"do": "fit", "part": part, "piece": id} if id != "" and fits.get(id, "no") == "" else {})


func look(change: Dictionary) -> void:
	facts.show_facts(bench.get("facts", {}), game.try_out(home, change) if not change.is_empty() else {})


## Fits a component to the picked part. If it's for another part, it only shows that one.
func fit(id: String) -> void:
	var kind: String = Kit.one(id).get("kind", "")
	if kind != "" and kind != ("weapon" if part in ["left", "right", "roof"] else part):
		SoundBox.cue("tab")
		pick("left" if kind == "weapon" else kind)
		return
	var why: String = fits.get(id, "That goes on another part.")
	if why == "":
		alter({"do": "fit", "part": part, "piece": id})
	else:
		refused.emit(why)


func take_off(place: String) -> void:
	alter({"do": "drop", "part": part, "place": place})


func alter(change: Dictionary) -> void:
	_tell(game.tinker(home, change), sound_of(change))


static func sound_of(change: Dictionary) -> String:
	if change.do == "fit":
		return "fit_heavy" if BIG.has(Kit.one(change.piece).get("place", "")) else "fit_small"
	return {"drop": "take_off", "strip": "strip", "swap": "swap", "name": "paint"}.get(change.do, "")


func _tell(done: bool, sound: String) -> void:
	if done:
		SoundBox.cue(sound)
		changed.emit()
	else:
		refused.emit(game.last_problem())
