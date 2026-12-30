class_name BenchScreen
extends Screen
## Picks a mech and a mission. It's only here for the first playtest: the garage takes
## its place.

const PARTS := {"chassis": "Chassis", "body": "Body", "left": "Left weapon", "right": "Right weapon", "mission": "Mission"}

var _catalogue := {}
var _buttons := {}
var _sums := Label.new()
var _warning := Label.new()
var _about := Label.new()
var _model := SubViewportContainer.new()
var _mech := UnitView.new()


func _ready() -> void:
	_catalogue = game.catalogue()
	var title := Label.new()
	title.theme_type_variation = "TitleLabel"
	title.text = "Test bench"
	title.position = Vector2(48, 28)
	add_child(title)
	var kinds := {"chassis": "chassis", "body": "bodies", "left": "weapons", "right": "weapons", "mission": "missions"}
	var x := 48.0
	for slot: String in PARTS:
		var column := VBoxContainer.new()
		column.position = Vector2(x, 108)
		column.custom_minimum_size.x = 164
		x += 176
		var heading := Label.new()
		heading.theme_type_variation = "StencilLabel"
		heading.text = PARTS[slot].to_upper()
		column.add_child(heading)
		var choices: Array = _catalogue[kinds[slot]].duplicate()
		if slot in ["left", "right"]:
			choices.append({"id": "", "name": "Nothing", "text": "The side is left bare. It can still ram."})
		_buttons[slot] = {}
		for choice: Dictionary in choices:
			var button := Button.new()
			button.text = choice.name
			button.toggle_mode = true
			button.custom_minimum_size = Vector2(164, 44)
			button.pressed.connect(_pick.bind(slot, choice.id))
			button.mouse_entered.connect(_describe.bind(choice))
			button.focus_entered.connect(_describe.bind(choice))
			column.add_child(button)
			_buttons[slot][choice.id] = button
		add_child(column)
	_model.stretch = true
	_model.stretch_shrink = 4
	_model.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_model.position = Vector2(930, 84)
	_model.size = Vector2(330, 350)
	var inside := SubViewport.new()
	inside.transparent_bg = true
	_model.add_child(inside)
	var middle := Node2D.new()
	middle.position = Vector2(38, 66)
	middle.add_child(_mech)
	inside.add_child(middle)
	add_child(_model)
	var column := VBoxContainer.new()
	column.position = Vector2(940, 440)
	column.custom_minimum_size.x = 300
	column.add_child(_sums)
	_warning.add_theme_color_override("font_color", Look.HARM)
	_warning.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(_warning)
	add_child(column)
	_about.position = Vector2(48, 552)
	_about.size = Vector2(840, 80)
	_about.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(_about)
	var help := Label.new()
	help.theme_type_variation = "FaintLabel"
	help.text = BattleScreen.HELP
	help.position = Vector2(48, 632)
	add_child(help)
	var go := Button.new()
	go.text = "Start"
	go.theme_type_variation = "PrimaryButton"
	go.position = Vector2(1040, 706)
	go.size = Vector2(192, 64)
	go.pressed.connect(func() -> void:
		app.picked.seed = 0
		app.fight())
	add_child(go)
	go.grab_focus()
	_show()


func _pick(slot: String, id: String) -> void:
	app.picked[slot] = id
	_show()


func _show() -> void:
	for slot: String in _buttons:
		for id: String in _buttons[slot]:
			(_buttons[slot][id] as Button).set_pressed_no_signal(app.picked[slot] == id)
	var sums := game.sums(app.picked.chassis, app.picked.body, app.picked.left, app.picked.right)
	var armour := {"body": sums.body.armour, "chassis": sums.chassis.armour, "left": sums.left.get("armour", 0), "right": sums.right.get("armour", 0)}
	_mech.show_as({"id": 0, "kind": "mech", "cell": Vector2i.ZERO, "facing": 0, "awake": true, "rig": sums, "armour": armour, "full": armour}, 0)
	_mech.position = Vector2.ZERO
	_sums.text = "Moves %d\nWeight %d of %d\nArmour %d body, %d chassis\nHeat limit %d, cools %d a turn" % [sums.speed, sums.weight, sums.capacity, sums.body.armour, sums.chassis.armour, sums.body.heat_limit, sums.body.cooling]
	var over: int = sums.weight - sums.capacity
	_warning.text = "" if over <= 0 else "Too heavy by %d, which costs %s." % [over, Words.count(sums.chassis.speed - sums.speed, "move")]


func _describe(choice: Dictionary) -> void:
	var words: Array[String] = ["%s. %s" % [choice.name, choice.text]]
	if choice.has("attack"):
		words.append("%s. Reload %s, %d heat, weight %d, armour %d." % [Words.attack(choice.attack), "every turn" if choice.reload == 0 else Words.count(choice.reload, "turn"), choice.heat, choice.weight, choice.armour])
	elif choice.has("cooling"):
		words.append("Armour %d, heat limit %d, cools %d a turn, weight %d." % [choice.armour, choice.heat_limit, choice.cooling, choice.weight])
	elif choice.has("capacity"):
		words.append("%s, carries %d, armour %d." % [Words.count(choice.speed, "move"), choice.capacity, choice.armour])
	_about.text = "\n".join(words)
