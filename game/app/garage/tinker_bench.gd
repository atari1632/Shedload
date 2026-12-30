class_name TinkerBench
extends Control
## The mech in pieces: its four parts, the dials and mods of the one that's picked, and
## what any change would do to the whole. The garage and the workshops both use it.
##
## Anything else can show what it would do here as well, with `offer(button, change)`.

## The mech is different now.
signal changed
signal refused(words: String)

const PARTS: Array[String] = ["body", "chassis", "left", "right"]

var game: Game
## The mech at home, or the one in the run.
var home := true
var part := "left"
var bench := {}
var facts := FactsTable.new()
var dials := {}            ## Each dial's row, by the dial's id.

var _tabs := {}
var _model := MechModel.new()
var _name := Label.new()
var _points := Label.new()
var _text := Label.new()
var _rows := VBoxContainer.new()
var _slots := HBoxContainer.new()
var _loose := HFlowContainer.new()
var _jobs := HFlowContainer.new()
var _shown := ""           ## The part the rows were made for.
var _looking := {}


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_model.position = Vector2(0, -12)
	_model.size = Vector2(300, 186)
	add_child(_model)
	for i in PARTS.size():
		var tab := Card.make(Vector2(300, 56), {"toggle_mode": true})
		tab.position = Vector2(0, 176 + i * 61)
		tab.size = Vector2(300, 56)
		tab.pressed.connect(pick.bind(PARTS[i]))
		_tabs[PARTS[i]] = tab
		add_child(tab)
	var panel := PanelContainer.new()
	panel.position = Vector2(312, 0)
	panel.size = Vector2(556, 415)
	add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 5)
	panel.add_child(column)
	var top := HBoxContainer.new()
	_name.theme_type_variation = "HeadingLabel"
	_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(_name)
	top.add_child(_points)
	_text.theme_type_variation = "SmallLabel"
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	for way: String in ["h_separation", "v_separation"]:
		_jobs.add_theme_constant_override(way, 8)
		_loose.add_theme_constant_override(way, 6)
	_rows.add_theme_constant_override("separation", 1)
	var gap := Control.new()
	gap.size_flags_vertical = Control.SIZE_EXPAND_FILL
	for each: Control in [top, _text, _rows, _slots, _loose, gap, _jobs]:
		column.add_child(each)
	facts.position = Vector2(880, 0)
	facts.size = Vector2(368, 548)
	add_child(facts)


func pick(which: String) -> void:
	part = which
	changed.emit()


## Shows how things stand. `run` is the run's own view of itself, in a workshop.
func refresh(run := {}) -> void:
	bench = game.bench(home)
	_model.show_bench(bench)
	for each: String in PARTS:
		var item: Dictionary = bench.parts[each]
		var tab: Card = _tabs[each]
		tab.set_pressed_no_signal(each == part)
		tab.title = item.get("name", "Nothing")
		tab.corner = Words.PARTS[each]
		tab.foot = _state(item)
		tab.foot_colour = Look.HARM if item.get("wrecked", false) else (Look.HAZARD if item.get("spare", 0) > 0 else Look.FAINT)
		tab.picture = null if item.is_empty() else Thumb.part(item.kind, item.id)
		tab.tint = UnitView.WRECKED if item.get("wrecked", false) else Color.WHITE
		tab.refresh()
	_show_part(bench.parts[part], run)
	look({})


static func _state(item: Dictionary) -> String:
	if item.is_empty():
		return "This side can only ram."
	var words := "%d armour" % item.full if item.armour == item.full else "%d of %d armour" % [item.armour, item.full]
	if item.wrecked:
		words = "Wrecked"
	return words + (", %s to spend" % Words.count(item.spare, "point") if item.spare > 0 else "")


func _show_part(item: Dictionary, run: Dictionary) -> void:
	_name.text = item.get("name", "Nothing fitted")
	_text.text = item.get("text", "Pick a weapon below. With nothing there, the mech can only ram on this side.")
	_points.visible = not item.is_empty()
	if not item.is_empty():
		_points.text = "%s to spend" % Words.count(item.spare, "point") if item.spare > 0 else "No points to spend"
		_points.add_theme_color_override("font_color", Look.HAZARD if item.spare > 0 else Look.FAINT)
	var id: String = "%s %s" % [part, item.get("id", "")]
	if id != _shown:
		_shown = id
		_empty(_rows)
		dials.clear()
		for dial: Dictionary in item.get("dials", []):
			var row := DialRow.new()
			row.turned.connect(func(which: String, by: int) -> void: alter({"do": "turn", "part": part, "dial": which, "by": by}))
			row.looked.connect(func(which: String, by: int) -> void: look({"do": "turn", "part": part, "dial": which, "by": by} if by != 0 else {}))
			dials[dial.id] = row
			_rows.add_child(row)
	for dial: Dictionary in item.get("dials", []):
		(dials[dial.id] as DialRow).show_dial(dial)
	_show_mods(item)
	_show_jobs(item, run)


func _show_mods(item: Dictionary) -> void:
	_empty(_slots)
	_empty(_loose)
	if item.is_empty():
		return
	for i: int in item.slots:
		var filled: bool = i < item.mods.size()
		var slot := _button(_slots, item.mods[i].name if filled else "Empty slot", item.mods[i].text + "\nClick to take it off." if filled else "Mods go here. You find them in salvage.")
		slot.disabled = not filled
		if filled:
			slot.theme_type_variation = "Button"
			slot.icon = Thumb.icon(item.mods[i].id)
			offer(slot, {"do": "take_mod", "part": part, "at": i})
	var any := false
	var many: bool = bench.mods.filter(func(m: Dictionary) -> bool: return m.fits == item.kind).size() > 3
	for i: int in bench.mods.size():
		var each: Dictionary = bench.mods[i]
		if each.fits != item.kind:
			continue
		if not any:
			any = true
			var words := Label.new()
			words.theme_type_variation = "SmallLabel"
			words.text = "Loose:"
			_loose.add_child(words)
		var why: String = each[part]
		var button := _button(_loose, each.name, each.text + ("\n" + why if why != "" else ""))
		button.icon = Thumb.icon(each.id)
		if many and button.icon != null:
			# There's only room for their names while there are few.
			button.text = ""
			button.tooltip_text = "%s\n%s" % [each.name, button.tooltip_text]
		button.disabled = why != ""
		offer(button, {"do": "add_mod", "part": part, "from": i})


func _show_jobs(item: Dictionary, run: Dictionary) -> void:
	_empty(_jobs)
	if not item.is_empty():
		var straight := _button(_jobs, "Reset", "Puts every dial back in the middle.")
		straight.disabled = item.dials.all(func(d: Dictionary) -> bool: return d.at == 0)
		offer(straight, {"do": "reset", "part": part})
	if part in ["left", "right"]:
		offer(_button(_jobs, "Swap", "The left weapon goes on the right, and the right one on the left."), {"do": "swap"})
		if not item.is_empty():
			offer(_button(_jobs, "Take off", "Leaves this side bare. Lighter, and it can still ram."), {"do": "fit", "part": part, "id": ""} if home else {"do": "strip", "part": part})
	if run.is_empty() or item.is_empty():
		return
	if item.repair > 0:
		var mend := _button(_jobs, "Repair for %d" % item.repair, "Makes it as good as new, or as good as your scrap goes.")
		mend.disabled = run.scrap <= 0
		mend.pressed.connect(func() -> void: _tell(game.repair(part)))
	var cost: int = run.hone[part]
	if cost >= 0:
		var hone := _button(_jobs, "Add a point for %d" % cost, "One more point for this part's dials, for the rest of the run.")
		hone.disabled = run.scrap < cost
		hone.pressed.connect(func() -> void: _tell(game.hone(part)))


func _button(to: Container, words: String, tip: String) -> Button:
	var button := Button.new()
	button.text = words
	button.tooltip_text = tip
	button.theme_type_variation = "TagButton"
	button.add_theme_font_size_override("font_size", 15)
	to.add_child(button)
	return button


static func _empty(what: Node) -> void:
	for child in what.get_children():
		what.remove_child(child)
		child.queue_free()


# ---- Changing things ----

## Pointing at a button shows what a change would do. Pressing it makes the change.
func offer(button: BaseButton, change: Dictionary, press := true) -> void:
	for enter: Signal in [button.mouse_entered, button.focus_entered]:
		enter.connect(look.bind(change))
	for leave: Signal in [button.mouse_exited, button.focus_exited]:
		leave.connect(look.bind({}))
	if press:
		button.pressed.connect(alter.bind(change))


func look(change: Dictionary) -> void:
	_looking = change
	facts.show_facts(bench.get("facts", {}), game.try_out(home, change) if not change.is_empty() else {})


func alter(change: Dictionary) -> void:
	var looking := _looking if change.do == "turn" else {}
	_tell(game.tinker(home, change))
	# The pointer is still on the dial, so show what another step would do.
	look(looking)


func _tell(done: bool) -> void:
	if done:
		changed.emit()
	else:
		refused.emit(game.last_problem())
