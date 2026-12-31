class_name BattleScreen
extends Screen
## One battle. It shows how things stand, offers what the rules allow, and plays out
## what they say happened. It never works out a result for itself.

const HELP := "Red stripes show what will be hit when you end the turn. Step off them, and enemies may hit each other.\nA dashed line is a gun that follows you. Get out of its sight, or turn something thick towards it.\nClick a lit tile to move there. Hold and drag, or press Q and E, to choose which way to face.\n1, 2 and 3 aim a weapon, and 4, 5 and 6 a gadget. Click to fire, right-click to stop aiming.\nSpace ends the turn. Z takes back a move.\nThe wheel zooms. Drag with the right button, or use the arrow keys, to look around. C goes back to your mech.\nV flips the view, and M turns the sound off and on."

## Whatever is aimed has a number: the weapons first, and then the gadgets.
const GADGETS := 3

var field := Field.new()
var tags := Tags.new()
var hud := Hud.new()
var view := {}
## True while something is playing out.
var busy := false
## The weapon being aimed, from 0, or the gadget, from 3. -1 while moving.
var arm := -1
## Anything the screen got wrong while playing events. Tests look at it.
var mistakes: Array[String] = []

var _places := {}         ## Tile to {facing, cost}, for everywhere the mech can go.
var _aims: Array = []
var _aim := {}            ## The aim being looked at.
var _hover := Vector2i(-1, -1)
var _wanted := -1         ## The facing asked for, or -1 for whatever is cheapest.
var _going := -1          ## The facing a click would give.
var _held := Vector2i(-1, -1)
var _panning := false
var _guard := PressGuard.new()
var _volley := 0          ## Counts the shots, so that the rounds of each can be told apart.
var _round := 0           ## Which round of the last shot it was, from 0.
var _colour := Look.LAMP  ## The colour of what it fired.
var _moans := 0           ## So that the lads don't repeat themselves.
var _sent: Array = []     ## Allies who are about to come out of a weapon.
var _drowned := -1        ## The last machine lost to deep water.
var _over: Control
var _alarmed := false     ## Whether the alarm has been heard.
## The run this battle is part of, as it stood at the start. Empty for practice.
var _run := {}


func _ready() -> void:
	field.set_anchors_preset(Control.PRESET_FULL_RECT)
	tags.set_anchors_preset(Control.PRESET_FULL_RECT)
	tags.field = field
	add_child(field)
	add_child(tags)
	add_child(hud)
	hud.weapon_picked.connect(aim)
	hud.end_turn_pressed.connect(end_turn)
	hud.undo_pressed.connect(undo)
	hud.flip_pressed.connect(flip)
	hud.help_pressed.connect(help)
	hud.sound_pressed.connect(sound)
	hud.leave_pressed.connect(_leave)
	if not _begin():
		mistakes.append(game.last_problem())
		push_error(game.last_problem())
		return
	_build()
	_alarmed = view.turn >= view.alarm


## With no details, it's the battle the run has got to.
func _begin() -> bool:
	if details.is_empty():
		_run = game.run()
		hud.place = "%s, map %d of %d" % [_run.area, _run.finished + 1, _run.maps.size()]
		return true
	if details.has("range"):
		hud.place = "Test range"
		return game.test_fire(details.home)
	hud.place = "Practice"
	if details.has("drive"):
		return game.test_drive(details.mission, details.seed)
	return game.start(details.mission, details.chassis, details.body, details.left, details.right, details.seed)


## Back to wherever this was started from.
func _leave() -> void:
	if details.has("range") and not details.home:
		app.follow()
	else:
		app.go(GarageScreen.new())


func _build() -> void:
	var area := _area()
	field.biome = area.get("biome", Biome.PLAIN)
	hud.weather_colour = Biome.tint(area) if not area.is_empty() else Look.GUARD
	hud.weather = "\n".join(Biome.words(area)) if not area.is_empty() else ""
	field.build(game.map_size(), game.tiles())
	refresh()
	field.far_edge = view.goal != "clear"
	if view.ended == "":
		field.look(_mech().cell, true)
	else:
		_finish.call_deferred()      # It was closed after the last shot.


## The area it's in, or nothing on the test range.
func _area() -> Dictionary:
	var name: String = game.view().area
	for area: Dictionary in game.catalogue().areas:
		if area.name == name and not details.has("range"):
			return area
	return {}


func _mech() -> Dictionary:
	return view.units[0] if not view.units.is_empty() and view.units[0].id == 0 else {}


# ---- Showing how things stand ----

func refresh() -> void:
	view = game.view()
	field.change_tiles(game.tiles())
	field.sync(view.units)
	if field.units.has(0):
		field.units[0].dome = view.dome
	field.show_caches(view.caches)
	field.show_hazards(view.hazards)
	field.show_drops(view.drops)
	field.danger = {}
	for unit: Dictionary in view.units:
		for each: Dictionary in unit.danger:
			field.danger[each.cell] = field.danger.get(each.cell, 0) + each.damage
	_places = {}
	if view.ended == "":
		for place: Dictionary in game.reach():
			_places[place.cell] = place
	hud.lock(false)
	hud.show_view(view, game.forecast() if view.ended == "" else {})
	stop_aiming()


## Works out everything that depends on where the pointer is.
func _look() -> void:
	field.path = []
	field.picked_out = {}
	field.covered = {}
	field.ghost.hide()
	tags.clear()
	tags.watching = []
	_aim = {}
	_going = -1
	field.hover = _hover
	field.thin_out(field.units.values().map(func(u: UnitView) -> Vector2i: return u.cell) + [_hover])
	if busy or view.is_empty() or view.ended != "":
		hud.about("", "")
		field.mark()
		return
	hud.show_losses(view, game.forecast())
	hud.mech.adding = 0
	_watch(_mech().cell)
	_describe(_hover)
	if arm >= 0:
		_look_at_shot()
	elif _places.has(_hover):
		_look_at_move()
	field.mark()


func _look_at_move() -> void:
	var there := {}
	if _wanted >= 0:
		there = game.look_at_move(_hover, _wanted)
	_going = _wanted
	if there.is_empty():
		_going = _places[_hover].facing
		there = game.look_at_move(_hover, _going)
	var mech := _mech()
	if there.is_empty() or _hover == mech.cell and _going == mech.facing:
		return
	field.path = there.path
	var unit := mech.duplicate()
	unit.cell = _hover
	unit.facing = _going
	field.ghost.show_as(unit, field.height(_hover))
	field.ghost.show()
	hud.show_losses(view, there.losses, true)
	_watch(_hover)
	for e: Dictionary in there.happens:
		_preview(e)
	tags.previews.append({"at": _hover, "words": Words.count(there.cost, "move"), "colour": Look.GUARD})


## Draws a line from each gun that would follow the mech to a tile.
func _watch(cell: Vector2i) -> void:
	tags.watching = []
	for unit: Dictionary in view.units:
		if unit.watched.any(func(each: Dictionary) -> bool: return each.cell == cell):
			tags.watching.append({"unit": unit.id, "cell": cell})


func _look_at_shot() -> void:
	hud.mech.adding = _gadget(arm).get("heat", 0) if arm >= GADGETS else view.arms[arm].weapon.get("heat", 0)
	hud.mech.queue_redraw()
	_aim = _aim_at(_hover)
	if _aim.is_empty():
		return
	for cell: Vector2i in _aim.cells:
		field.covered[cell] = true
	for e: Dictionary in _added_up(game.look_at_shot(arm, _aim.way, _aim.spot)):
		_preview(e)


## The gadget with a number from 3, or {}.
func _gadget(which: int) -> Dictionary:
	return view.gadgets[which - GADGETS] if which >= GADGETS else {}


## The same events, with every round that hits one part made into a single hit.
static func _added_up(events: Array) -> Array:
	var made: Array = []
	var hits := {}
	for e: Dictionary in events:
		if e.type == "hit":
			var key := [e.unit, e.part]
			if hits.has(key):
				hits[key].amount += e.amount
				continue
			e = e.duplicate()
			hits[key] = e
		made.append(e)
	return made


## The aim that covers a tile, or that points its way.
func _aim_at(cell: Vector2i) -> Dictionary:
	if not field.has(cell):
		return {}
	if arm >= GADGETS and not _gadget(arm).pointed:
		return _aims[0]
	var way := Iso.way(Vector2(cell - _mech().cell))
	var nearest := {}
	for each: Dictionary in _aims:
		if each.way < 0:
			if each.spot == cell:
				return each
		elif cell != _mech().cell and each.way == way:
			nearest = each
	return nearest


## Writes on the field what one event of a shot would do.
func _preview(e: Dictionary) -> void:
	match e.type:
		"hit":
			var part: String = "" if field.units[e.unit].unit.rig.is_empty() else " " + Words.PARTS[e.part].to_lower()
			tags.previews.append({"at": e.cell, "words": "-%d%s" % [e.amount, part], "colour": Look.HARM if _ours(e.unit) else Look.LAMP})
		"blocked": tags.previews.append({"at": e.cell, "words": "Blocked", "colour": Look.FAINT})
		"destroyed": tags.previews.append({"at": e.cell, "words": "Gone home" if _ours(e.unit) else "Destroyed", "colour": Look.HARM if _ours(e.unit) else Look.MEND})
		"dropped": tags.previews.append({"at": e.cell, "words": "Drops %s" % Kit.one(e.piece).name, "colour": Look.HAZARD})
		"drowned": tags.previews.append({"at": e.cell, "words": "Drowned", "colour": Look.MEND})
		"wrecked": tags.previews.append({"at": field.units[e.unit].cell, "words": "%s wrecked" % Words.PARTS[e.part], "colour": Look.MEND if e.unit != 0 else Look.HARM})
		"felled": tags.previews.append({"at": e.cell, "words": "Tree falls", "colour": Look.FAINT})
		"opened": tags.previews.append({"at": e.cell, "words": "+%d scrap" % e.scrap, "colour": Look.MEND})
		"used":
			if e.trick == "turbo":
				tags.previews.append({"at": e.cell, "words": "+%s, no shooting" % Words.count(_gadget(arm).power, "move"), "colour": Look.GUARD})
			elif e.trick in ["dome", "overdrive", "flush", "anchor"]:
				tags.previews.append({"at": e.cell, "words": {"dome": "Takes the next %d" % _gadget(arm).power, "overdrive": "All loaded", "flush": "No heat", "anchor": "Dug in"}[e.trick], "colour": Look.MEND})
		"flew": tags.arrows.append({"from": e.from, "to": e.to, "colour": Look.GUARD})
		"mended": tags.previews.append({"at": e.cell, "words": "+%d %s" % [e.amount, Words.PARTS[e.part].to_lower()], "colour": Look.MEND})
		"shoved": tags.arrows.append({"from": e.from, "to": e.to, "colour": Look.LAMP})
		"suffers": tags.previews.append({"at": e.cell, "words": _suffering(e), "colour": Look.HARM if _ours(e.unit) else Look.LAMP})


## Whether it's the mech, or on its side.
func _ours(id: int) -> bool:
	return field.units.has(id) and field.units[id].unit.ours


static func _suffering(e: Dictionary) -> String:
	return {"acid": "%d acid" % e.amount, "stuck": "Stuck", "slow": "Slowed", "mark": "Marked, +%d%%" % e.amount}[e.what]


## Says what's on a tile, and marks what it threatens.
func _describe(cell: Vector2i) -> void:
	if not field.has(cell):
		hud.about("", "")
		return
	for unit: Dictionary in view.units:
		if unit.cell == cell and unit.id != 0:
			for each: Dictionary in unit.danger + unit.watched:
				field.picked_out[each.cell] = each.damage
			hud.about(unit.name, _about(unit))
			return
	var words: Array[String] = []
	if field.high(cell):
		words.append("A ledge. %s, and a ramp takes anything." % ("You can climb it" if _mech().rig.chassis.climbs else "You can't climb it"))
	elif field.ramp(cell):
		words.append("A ramp, up to the ledge beside it.")
	var goes: Dictionary = _mech().rig.chassis
	match field.ground(cell):
		1: words.append("Start a turn here, and you get %s." % Words.count(goes.road, "more move") if goes.road > 0 else "Only wheels go faster from a road.")
		2: words.append("Your %s doesn't mind it." % goes.name if goes.drive in ["tracks", "hover"] or goes.grip >= 2 else "It slows you down.")
		3: words.append(["You'd sink", "You float, slowly", "You float"][goes.floats] + ". Enemies shoved in are lost, unless they float too.")
	match field.feature(cell):
		1: words.append("Your %s can't get through it." % goes.name if goes.drive == "wheels" and not goes.scrub else "Tracks crush it, and wheels need to be big ones.")
		2: words.append("It stops a shot, and falls to it.")
		3: words.append("It stops everything, for good.")
	for each: Dictionary in view.hazards:
		if each.cell == cell:
			words.append(Words.hazard(each))
	if field.caches.has(cell):
		words.append("Pass over it to open it. There's scrap inside.")
	var drops: Array = field.drops.get(cell, [])
	for id: String in drops:
		words.push_front("%s. Pass within %s to pick it up." % [Kit.title(id), Words.count(1 + _mech().rig.body.magnet, "tile")])
	if field.danger.has(cell):
		words.append("%d damage is aimed here." % field.danger[cell])
	var called := Biome.of(field.biome)
	var title: String = called.ground[field.ground(cell)] if field.feature(cell) == 0 else called.things[field.feature(cell) - 1]
	if field.caches.has(cell):
		title = "Cache"
	if not drops.is_empty():
		title = "Dropped"
	hud.about(title if not words.is_empty() else "", "\n".join(words))


func _about(unit: Dictionary) -> String:
	var words: Array[String] = [unit.text]
	if unit.tame and not unit.ours:
		words.append("There's nobody left to bite but you.")
	if not unit.carries.is_empty():
		var names := ", ".join(unit.carries.map(Kit.title))
		words.append(("Beat it and you get what still works: %s." if not unit.rig.is_empty() else "Carrying: %s.") % names)
	if not unit.attack.is_empty():
		words.append(Words.attack(unit.attack) + ".")
	if not unit.second.is_empty():
		words.append("Or, every other turn: %s." % Words.attack(unit.second))
	if unit.hatches != "" and not unit.text.contains(unit.hatches):
		words.append("Lets out %s." % Words.a(unit.hatches))
	if unit.rig.is_empty():
		words.append("%d of %d armour." % [unit.armour.body, unit.full.body])
	else:
		for part: String in Words.PARTS:
			if unit.full[part] > 0:
				words.append("%s %d of %d" % [Words.PARTS[part], unit.armour[part], unit.full[part]])
	if unit.plating > 0:
		words.append("Its plating takes %d off every round." % unit.plating)
	var weak: Array[String] = []
	var tough: Array[String] = []
	for kind: String in unit.resist:
		if unit.resist[kind] != 0:
			(tough if unit.resist[kind] > 0 else weak).append("%s, %+d%%" % [Kit.DAMAGE[kind].to_lower(), -unit.resist[kind]])
	if not tough.is_empty():
		words.append("Shrugs off %s." % ", ".join(tough))
	if not weak.is_empty():
		words.append("Weak to %s." % ", ".join(weak))
	if unit.acid.values().max() > 0:
		words.append("Acid will take %d more." % unit.acid.values().reduce(func(a: int, b: int) -> int: return a + b, 0))
	if unit.stuck:
		words.append("Can't move this turn.")
	if unit.slow:
		words.append("Moves half as far this turn.")
	if unit.hidden:
		words.append("Underground, so nothing can hit it now.")
	if unit.mark > 0:
		words.append("Marked: hits do %d%% more this turn." % unit.mark)
	if not unit.awake:
		words.append("Asleep. It wakes when you come within %d tiles, or hit it." % view.sight)
	return "\n".join(words)


# ---- Choosing ----

func aim(side: int) -> void:
	if busy or view.ended != "":
		return
	if side >= GADGETS:
		_aim_gadget(side)
		return
	if arm == side or not view.arms[side].ready:
		if arm != side:
			_refuse("There's nothing on the roof." if side == 2 and view.arms[side].fitted == "" else view.arms[side].why)
		stop_aiming()
		return
	arm = side
	_aims = game.aims(side)
	field.reach = {}
	field.aims = {}
	for each: Dictionary in _aims:
		for cell: Vector2i in each.cells:
			field.aims[cell] = true
	hud.show_arm(side)
	hud.note("Pick a target. Right-click to stop aiming.")
	SoundBox.cue("aim")
	_look()


## A gadget that isn't pointed at anything goes off on the second press, or on a click anywhere.
func _aim_gadget(which: int) -> void:
	var gadget := _gadget(which)
	if gadget.is_empty() or not gadget.ready:
		_refuse("There's no gadget there." if gadget.is_empty() else gadget.why)
		stop_aiming()
		return
	if arm == which:
		if gadget.pointed:
			stop_aiming()
		else:
			press()
		return
	_aims = game.aims(which)
	if _aims.is_empty():
		_refuse("There's nowhere for that from here.")
		stop_aiming()
		return
	arm = which
	field.reach = {}
	field.aims = {}
	for each: Dictionary in _aims:
		if each.way < 0:
			field.aims[each.spot] = true
		else:
			for cell: Vector2i in each.cells:
				field.aims[cell] = true
	hud.show_arm(which)
	hud.note("Pick a place for it. Right-click to stop." if gadget.pointed else "Click to use it. Right-click to stop.")
	SoundBox.cue("aim")
	_look()


## Says why something can't be done.
func _refuse(words: String) -> void:
	hud.note(words, Look.HARM)
	SoundBox.cue("refused")


## Back to moving.
func stop_aiming() -> void:
	arm = -1
	_aims = []
	field.aims = {}
	field.reach = _places
	hud.show_arm(-1)
	hud.note("")
	_look()


func point_at(cell: Vector2i) -> void:
	if cell != _hover:
		_hover = cell
		_wanted = -1
		_look()


## Faces another way at the tile being looked at, if there are moves enough.
func turn(by: int) -> void:
	if busy or arm >= 0 or not _places.has(_hover):
		return
	var from := _going if _going >= 0 else int(_places[_hover].facing)
	for i in range(1, 4):
		var way := posmod(from + by * i, 4)
		if not game.look_at_move(_hover, way).is_empty():
			_wanted = way
			_look()
			return


## Does what a click on the tile being looked at means.
func press() -> void:
	if busy:
		return
	if arm >= 0:
		if not _aim.is_empty():
			var a := _aim
			await _perform(game.fire(arm, a.way, a.spot))
	elif not field.path.is_empty():
		await _perform(game.move_to(_hover, _going))


func end_turn() -> void:
	if not busy and view.ended == "" and _guard.lets():
		SoundBox.cue("end_turn")
		await _perform(game.end_turn())
		_guard.hold(250)


func undo() -> void:
	if not busy and game.undo():
		SoundBox.cue("undo")
		_save()
		refresh()
		field.look(_mech().cell)


func flip() -> void:
	if busy:
		return
	Iso.down = not Iso.down
	_build()


func help() -> void:
	if _over != null:
		return
	_ask("Controls", HELP, [["Carry on", func() -> void: pass]])


func sound() -> void:
	if _over == null:
		_ask("Sound", VolumeRow.WORDS, [["Done", func() -> void: pass]], VolumeRow.new(app.sound))


# ---- Input ----

func _unhandled_input(event: InputEvent) -> void:
	if _over != null:
		return
	if event is InputEventMouseMotion:
		if _panning:
			field.goal -= event.relative / field.stretch_shrink
			field.looking_at = field.goal
		elif _held.x >= 0:
			_face(event.position)
		else:
			point_at(field.tile_at(event.position))
	elif event is InputEventMouseButton:
		_button(event)
	elif event is InputEventKey and event.pressed:
		_key(event)


func _button(event: InputEventMouseButton) -> void:
	match event.button_index:
		MOUSE_BUTTON_LEFT:
			if busy:
				if event.pressed:
					Motion.speed = 4.0      # Hurry it along. `_perform` puts it back.
			elif event.pressed:
				point_at(field.tile_at(event.position))
				if arm >= 0:
					press()
				elif _places.has(_hover):
					_held = _hover
			elif _held.x >= 0:
				_held = Vector2i(-1, -1)
				press()
		MOUSE_BUTTON_RIGHT:
			_panning = event.pressed
			if event.pressed and (arm >= 0 or _held.x >= 0):
				_held = Vector2i(-1, -1)
				stop_aiming()
		MOUSE_BUTTON_MIDDLE: _panning = event.pressed
		MOUSE_BUTTON_WHEEL_UP: if event.pressed: field.zoom(1)
		MOUSE_BUTTON_WHEEL_DOWN: if event.pressed: field.zoom(-1)


## Dragging from a tile chooses the way to face there.
func _face(at: Vector2) -> void:
	var way := Iso.back(field.from_screen(at)) - Vector2(_held) - Vector2(0.5, 0.5)
	var wanted := Iso.way(way) if way.length() > 0.7 else -1
	if wanted != _wanted:
		_wanted = wanted
		_look()


func _key(event: InputEventKey) -> void:
	var step := 48.0
	match event.keycode:
		KEY_LEFT, KEY_A: field.aim_at(field.goal + Vector2(-step, 0))
		KEY_RIGHT, KEY_D: field.aim_at(field.goal + Vector2(step, 0))
		KEY_UP, KEY_W: field.aim_at(field.goal + Vector2(0, -step))
		KEY_DOWN, KEY_S: field.aim_at(field.goal + Vector2(0, step))
	if event.echo:
		return
	match event.keycode:
		KEY_1: aim(0)
		KEY_2: aim(1)
		KEY_3: aim(2)
		KEY_4: aim(3)
		KEY_5: aim(4)
		KEY_6: aim(5)
		KEY_Q: turn(-1)
		KEY_E: turn(1)
		KEY_Z: undo()
		KEY_V: flip()
		KEY_H, KEY_F1: help()
		KEY_C: if not _mech().is_empty(): field.look(_mech().cell)
		KEY_ESCAPE: stop_aiming()
		KEY_SPACE, KEY_ENTER: end_turn()


# ---- Playing out what happened ----

func _perform(events: Array) -> void:
	if events.is_empty():
		_refuse(game.last_problem())
		return
	busy = true
	_save()      # Before it's shown, in case the game is closed while it is.
	hud.lock(true)
	hud.note("")
	field.reach = {}
	field.aims = {}
	_look()
	var pace := Motion.speed
	await _play(events)
	Motion.speed = pace
	if not is_inside_tree():
		return
	busy = false
	mistakes.append_array(field.drift(game.view().units))
	refresh()
	if view.ended != "":
		_finish()
	elif not _alarmed and view.turn >= view.alarm:
		_alarmed = true
		SoundBox.cue("alarm")


func _save() -> void:
	if not _run.is_empty():
		app.save()


func _play(events: Array) -> void:
	# These only matter once everything has settled.
	var left := events.filter(func(e: Dictionary) -> bool: return e.type != "threatened")
	_sent = events.filter(func(e: Dictionary) -> bool: return e.type == "called")
	var i := 0
	while i < left.size():
		var together: Array = []
		while i < left.size() and left[i].type == "moved":
			together.append(left[i])
			i += 1
		if not together.is_empty():
			await _play_moves(together)
		else:
			await _play_one(left[i])
			i += 1
		if not is_inside_tree():
			return


## Everyone who moves one after another sets off together, a moment apart.
func _play_moves(moves: Array) -> void:
	var longest := 0.0
	for i in moves.size():
		var e: Dictionary = moves[i]
		var shown: UnitView = field.units[e.unit]
		var each := 0.17 if e.unit == 0 else 0.12
		var late := i * 0.05
		longest = maxf(longest, late + each * (e.path.size() - 1))
		if e.unit == 0:
			field.look(e.path[-1])
		var noise := Noises.going(shown.unit)
		var how := {"pitch": Noises.pitch(shown.unit), "loud": 1.0 if e.unit == 0 else 0.6}
		var strides := Noises.STEPS.has(noise)
		if Motion.off() or e.path.size() < 2:
			if e.unit == 0:
				how.long = 0.2      # It only turned round.
				SoundBox.cue(noise, how)
			continue
		if not strides:
			how.long = Motion.time(each * (e.path.size() - 1))
		var walk := shown.create_tween()
		walk.tween_interval(Motion.time(late) + 0.001)
		walk.tween_callback(shown.walk.bind(true))
		if not strides:
			walk.tween_callback(SoundBox.cue.bind(noise, how))
		for n in range(1, e.path.size()):
			var from: Vector2i = e.path[n - 1]
			var to: Vector2i = e.path[n]
			walk.tween_callback(func() -> void:
				if strides:
					SoundBox.cue(noise, how)
				shown.stand_at(from if Iso.depth(from) > Iso.depth(to) else to)
				# Legs can step sideways, so they face where they'll end up.
				var sideways: bool = not shown.unit.rig.is_empty() and shown.unit.rig.chassis.drive == "legs"
				shown.turn(e.facing if sideways else Iso.way(Vector2(to - from))))
			walk.tween_property(shown, "place", Vector2(to) + Vector2(0.5, 0.5), Motion.time(each))
			walk.parallel().tween_property(shown, "up", field.height(to), Motion.time(each))
		walk.tween_callback(shown.walk.bind(false))
		shown.set_meta("walk", walk)
	await Motion.wait(self, longest + 0.03)
	for e: Dictionary in moves:
		if field.units.has(e.unit):
			_settle(field.units[e.unit], e.path[-1], e.facing)


func _settle(shown: UnitView, cell: Vector2i, facing: int) -> void:
	if shown.has_meta("walk"):
		(shown.get_meta("walk") as Tween).kill()
		shown.remove_meta("walk")
		shown.walk(false)
	shown.level_arms()
	shown.cell = cell
	shown.unit.cell = cell
	shown.place = Vector2(cell) + Vector2(0.5, 0.5)
	shown.up = field.height(cell)
	shown.stand_at(cell)
	shown.turn(facing)


func _play_one(e: Dictionary) -> void:
	_sound_of(e)
	match e.type:
		"fired": await _play_shot(e)
		"hit":
			var shown: UnitView = field.units[e.unit]
			shown.unit.armour[e.part] = e.left
			var mech: bool = e.unit == 0
			var part: String = "" if shown.unit.rig.is_empty() else " " + Words.PARTS[e.part].to_lower()
			var colour: Color = {"acid": Kit.COLOURS.chemical, "burnt": Look.HEAT, "overheated": Look.HEAT}.get(e.how, Look.HARM if mech else Look.LAMP)
			# The rounds of one shot add up to one number.
			tags.tally([_volley, e.unit, e.part, e.how], e.cell, e.amount, part, colour)
			_flash(shown)
			if e.amount > 0:
				field.effect("glow" if e.how == "energy" else "spark", 0.2, [shown.position + shown.bounds().get_center()])
			if mech:
				view.units[0].armour[e.part] = e.left
				hud.mech.show_view(view, {})
				_shake(2.0 + e.amount / 10.0)
				if e.part == "chassis" and shown.unit.rig.chassis.look == "lads" and e.how != "overheated":
					_moans += 1
					tags.rise(e.cell, Words.MOANS[_moans % Words.MOANS.size()], Look.BONE, 18)
					SoundBox.cue("lads_grunt")
			await Motion.wait(self, 0.16 if _round == 0 else 0.07)
		"blocked":
			tags.rise(e.cell, "Blocked", Look.FAINT)
			await Motion.wait(self, 0.16)
		"wrecked":
			var shown: UnitView = field.units[e.unit]
			tags.rise(shown.cell, "%s wrecked" % Words.PARTS[e.part], Look.HARM if e.unit == 0 else Look.MEND)
			field.effect("blast", 0.5, [shown.position + shown.bounds().get_center()], Look.HEAT)
			shown.rebuild()
			await Motion.wait(self, 0.35)
		"overheated":
			tags.rise(_mech().cell, "Too hot", Look.HEAT)
			await Motion.wait(self, 0.2)
		"used": await _play_trick(e)
		"flew":
			var shown: UnitView = field.units[e.unit]
			field.look(e.to)
			if not Motion.off():
				var from := shown.position
				_settle(shown, e.to, e.facing)
				var to := shown.position
				shown.z_index = RenderingServer.CANVAS_ITEM_Z_MAX - 4 * Field.LAYERS
				var flight := shown.create_tween()
				flight.tween_method(func(t: float) -> void: shown.position = (from.lerp(to, t) - Vector2(0, 4 * t * (1 - t) * 90)).round(), 0.0, 1.0, Motion.time(0.55))
				shown.set_meta("walk", flight)
				await Motion.wait(self, 0.57)
				field.effect("burst", 0.45, [Iso.middle(e.to, field.height(e.to))], Look.BONE)
				SoundBox.cue("anchor")
				_shake(6.0)
			_settle(shown, e.to, e.facing)
		"mended":
			var shown: UnitView = field.units[e.unit]
			shown.unit.armour[e.part] = e.left
			if e.unit == 0:
				view.units[0].armour[e.part] = e.left
				hud.mech.show_view(view, {})
			field.effect("spark", 0.3, [shown.position + shown.bounds().get_center()])
			tags.rise(e.cell, "+%d" % e.amount, Look.MEND, 20)
			await Motion.wait(self, 0.2)
		"survived":
			tags.rise(e.cell, "Not today!", Look.HAZARD, 28)
			field.effect("burst", 0.6, [Iso.middle(e.cell, field.height(e.cell) + 20)], Look.HAZARD)
			await Motion.wait(self, 0.5)
		"crushed", "felled": field.change_tiles(game.tiles())
		"jumped":
			field.effect("beam", 0.24, [Iso.middle(e.from, field.height(e.from) + 16), Iso.middle(e.to, field.height(e.to) + 16)], _colour)
			await Motion.wait(self, 0.12)
		"suffers":
			var shown: UnitView = field.units[e.unit]
			if e.what == "acid":
				shown.unit.acid.body = maxi(shown.unit.acid.body, e.amount)
			else:
				shown.unit[e.what] = e.amount
			tags.rise(e.cell, _suffering(e), Kit.COLOURS.chemical if e.what == "acid" else Look.LAMP, 18)
			await Motion.wait(self, 0.08)
		"laid", "cleared":
			field.lay(e.cell, e.what, e.type == "laid")
			await Motion.wait(self, 0.03)
		"shoved":
			var shown: UnitView = field.units[e.unit]
			if not Motion.off():
				shown.stand_at(e.from if Iso.depth(e.from) > Iso.depth(e.to) else e.to)
				var slide := shown.create_tween().set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
				slide.tween_property(shown, "place", Vector2(e.to) + Vector2(0.5, 0.5), Motion.time(0.13))
				slide.parallel().tween_property(shown, "up", field.height(e.to), Motion.time(0.13))
				shown.set_meta("walk", slide)
				await Motion.wait(self, 0.15)
			_settle(shown, e.to, shown.facing)
		"collided":
			field.effect("burst", 0.3, [Iso.middle(e.cell, 14)], Look.BONE)
			_shake(3.0)
		"drowned":
			field.effect("splash", 0.7, [Iso.middle(e.cell, field.height(e.cell))], Color("a9d8df"))
			_drowned = e.unit
		"destroyed":
			# Water puts out the fire. An ally only runs off home.
			if _ours(e.unit):
				field.effect("burst", 0.4, [Iso.middle(e.cell, field.height(e.cell) + 8)], Look.BONE)
				tags.rise(e.cell, "Flat" if field.units[e.unit].unit.kind == "decoy" else "Gone home in a huff", Look.BONE, 20)
			elif e.unit != _drowned:
				field.effect("blast", 0.6, [Iso.middle(e.cell, field.height(e.cell) + 18)], Look.HEAT)
			if e.scrap > 0:
				tags.rise(e.cell, "+%d scrap" % e.scrap, Look.MEND, 20)
			field.remove_unit(e.unit)
			await Motion.wait(self, 0.25)
		"burst":
			field.effect("tiles", 0.5, e.cells, Look.HEAT)
			field.effect("blast", 0.6, [Iso.middle(e.cell, field.height(e.cell) + 12)], Look.LAMP)
			_shake(5.0)
			await Motion.wait(self, 0.25)
		"opened":
			field.effect("burst", 0.5, [Iso.middle(e.cell, field.height(e.cell) + 8)], Look.MEND)
			tags.rise(e.cell, "+%d scrap" % e.scrap, Look.MEND, 22)
			field.show_caches(field.caches.keys().filter(func(cell: Vector2i) -> bool: return cell != e.cell))
			await Motion.wait(self, 0.2)
		"woke":
			var shown: UnitView = field.units[e.unit]
			shown.unit.awake = true
			shown.queue_redraw()
			tags.rise(shown.cell, "!", Look.HARM, 34)
			await Motion.wait(self, 0.08)
		"arrived", "hatched":
			for unit: Dictionary in game.view().units:
				if unit.id == e.unit:
					var shown := field.add_unit(unit)
					_settle(shown, e.cell, unit.facing)
					tags.rise(e.cell, unit.name, Look.HARM, 20)
			await Motion.wait(self, 0.3)
		"called":
			for unit: Dictionary in game.view().units:
				if unit.id == e.unit:
					var shown: UnitView = field.units[e.unit] if field.units.has(e.unit) else field.add_unit(unit)
					_settle(shown, e.cell, unit.facing)
			field.effect("burst", 0.4, [Iso.middle(e.cell, field.height(e.cell) + 4)], Look.BONE)
			var calls := Words.CARDBOARD if field.units[e.unit].unit.kind == "decoy" else Words.ROARS
			tags.rise(e.cell, calls[e.unit % calls.size()], Look.HAZARD, 24)
			await Motion.wait(self, 0.3)
		"left":
			tags.rise(e.cell, "Fell over" if field.units[e.unit].unit.kind == "decoy" else "Had enough", Look.BONE, 20)
			field.remove_unit(e.unit)
			await Motion.wait(self, 0.15)
		"turned":
			tags.rise(e.cell, Words.HUNGRY[e.unit % Words.HUNGRY.size()], Look.HARM, 22)
			await Motion.wait(self, 0.35)
		"dropped":
			field.effect("burst", 0.6, [Iso.middle(e.cell, field.height(e.cell) + 10)], Look.HAZARD)
			tags.rise(e.cell, "%s%s" % [Kit.title(e.piece), "!" if Kit.one(e.piece).rare else ""], Look.HAZARD, 26 if Kit.one(e.piece).rare else 20)
			field.drop(e.cell, e.piece, true)
			await Motion.wait(self, 0.35)
		"took":
			field.drop(e.cell, e.piece, false)
			field.effect("burst", 0.4, [Iso.middle(e.cell, field.height(e.cell) + 8)], Look.MEND)
			tags.rise(e.cell, "+ %s" % Kit.title(e.piece), Look.MEND, 20)
			await Motion.wait(self, 0.2)
		"stole":
			field.drop(e.cell, e.piece, false)
			tags.rise(e.cell, Words.STOLEN[e.unit % Words.STOLEN.size()], Look.HARM, 22)
			await Motion.wait(self, 0.35)
		"turn_started": await Motion.wait(self, 0.05)


## Most things are heard as they start.
func _sound_of(e: Dictionary) -> void:
	var shown: UnitView = field.units.get(e.get("unit", -1))
	match e.type:
		"fired":
			# Theirs are a little deeper than yours, and later rounds a little quieter.
			SoundBox.cue(Noises.event(e), {"pitch": 1.0 if e.unit == 0 else 0.88, "loud": 1.0 if e.round == 0 else 0.8})
		"destroyed":
			if _ours(e.unit):
				SoundBox.cue("decoy" if shown.unit.kind == "decoy" else "lion_leaves")
			elif e.unit != _drowned:
				SoundBox.cue("destroyed", {"pitch": Noises.pitch(shown.unit)})
		"left": SoundBox.cue("decoy" if shown.unit.kind == "decoy" else "lion_leaves")
		"called":
			var found: Array = game.view().units.filter(func(u: Dictionary) -> bool: return u.id == e.unit)
			SoundBox.cue("decoy" if not found.is_empty() and found[0].kind == "decoy" else "roar")
		_:
			var noise := Noises.event(e)
			if noise != "":
				SoundBox.cue(noise)


func _play_trick(e: Dictionary) -> void:
	var gadget: Dictionary = view.gadgets[e.slot]
	var shown: UnitView = field.units[0]
	var middle := shown.position + shown.bounds().get_center()
	tags.rise(e.cell, gadget.name, Look.HAZARD, 22)
	match e.trick:
		"smoke", "mine", "decoy":
			var to: Vector2i = e.cells[0]
			field.effect("lob", 0.4, [middle, Iso.middle(to, field.height(to))], Look.BONE)
			await Motion.wait(self, 0.4)
		"winch":
			var end: Vector2i = e.cells[-1]
			field.effect("line", 0.35, [middle, Iso.middle(end, field.height(end) + 14)], Look.BONE)
			await Motion.wait(self, 0.3)
		"pulse":
			field.effect("tiles", 0.5, e.cells + [e.cell], Kit.COLOURS.energy)
			for cell: Vector2i in e.cells:
				field.effect("beam", 0.3, [middle, Iso.middle(cell, field.height(cell) + 10)], Kit.COLOURS.energy)
			await Motion.wait(self, 0.3)
		"oil": field.effect("tiles", 0.5, e.cells, Color("2b2530"))
		"dome":
			shown.dome = gadget.power
			field.effect("tiles", 0.5, e.cells, Look.GUARD)
			await Motion.wait(self, 0.3)
		"flush":
			field.effect("splash", 0.7, [middle], Color("dff3f5"))
			await Motion.wait(self, 0.3)
		"turbo", "jump":
			field.effect("blast", 0.5, [Iso.middle(e.cell, field.height(e.cell) + 6)], Look.HEAT)
			await Motion.wait(self, 0.2)
		"anchor", "ram":
			field.effect("burst", 0.4, [Iso.middle(e.cell, field.height(e.cell))], Look.BONE)
			_shake(4.0)
			await Motion.wait(self, 0.15)
		_:
			field.effect("burst", 0.5, [middle], Look.LAMP)
			await Motion.wait(self, 0.2)


func _play_shot(e: Dictionary) -> void:
	_round = e.round
	if e.round == 0:
		_volley += 1
	_colour = Kit.COLOURS[e.kind]
	var from := Iso.middle(e.from, field.height(e.from) + 24)
	# Later rounds follow quickly, so that a gun with many of them rattles.
	var pace := 1.0 if e.round == 0 else 0.45
	var shown: UnitView = field.units.get(e.unit)
	var slot: String = "body" if e.side < 0 else ["left", "right", "roof"][e.side]
	if shown != null and shown.painted() and e.shape != "cross":
		if e.way >= 0:
			shown.turn_arm(slot, e.way)
		from = shown.muzzle(slot)
		if e.shape in ["line", "cone", "beam", "lob"]:
			field.effect("flash", 0.14, [from], Look.LAMP)
	if shown != null and e.way >= 0 and e.shape != "cross" and not Motion.off():
		# It kicks back.
		var back := Vector2(Iso.ahead(e.way)) * -0.12
		var kick := shown.create_tween()
		kick.tween_property(shown, "place", Vector2(shown.cell) + Vector2(0.5, 0.5) + back, Motion.time(0.04))
		kick.tween_property(shown, "place", Vector2(shown.cell) + Vector2(0.5, 0.5), Motion.time(0.1))
		if e.side >= 0:
			var push := Iso.at(Vector2(Iso.ahead(e.way))) * -0.16
			kick.parallel().tween_method(func(t: float) -> void: shown.kick = {slot: push * t}, 1.0, 0.0, Motion.time(0.14))
		shown.set_meta("walk", kick)
	match e.shape:
		"line", "beam", "cross":
			for way: Vector2i in _ends(e.from, e.cells):
				field.effect("beam" if e.shape == "beam" or e.kind == "energy" else "line", 0.24 * pace, [from, Iso.middle(way, field.height(way) + 16)], _colour)
			await Motion.wait(self, 0.2 * pace)
		"corner":
			# Along one side of the corner, and then the other.
			var last := from
			for i in e.cells.size():
				var here: Vector2i = e.cells[i]
				if i == e.cells.size() - 1 or here - (e.cells[i - 1] if i > 0 else e.from) != e.cells[i + 1] - here:
					var to := Iso.middle(here, field.height(here) + 16)
					field.effect("line", 0.16 * pace, [last, to], _colour)
					await Motion.wait(self, 0.12 * pace)
					last = to
		"lob" when e.unit == 0 and not _sent.is_empty():
			await _send(_sent.pop_front(), from)
		"lob":
			field.effect("lob", 0.5 * pace, [from + Vector2(0, -10), Iso.middle(e.spot, field.height(e.spot))], _colour)
			await Motion.wait(self, 0.5 * pace)
			field.effect("tiles", 0.35, e.cells, _colour)
			if e.kind == "explosive":
				SoundBox.cue("blast")
				field.effect("blast", 0.45, [Iso.middle(e.spot, field.height(e.spot) + 4)], Look.HEAT)
		"burst": pass
		_:
			field.effect("tiles", 0.3 * pace, e.cells, _colour)
			await Motion.wait(self, 0.14 * pace)
	# A round that shoves can have finished it off.
	if shown != null and field.units.has(e.unit):
		_settle(shown, shown.cell, shown.facing)


## An ally goes through the air, running all the way.
func _send(e: Dictionary, from: Vector2) -> void:
	var found: Array = game.view().units.filter(func(u: Dictionary) -> bool: return u.id == e.unit)
	if found.is_empty() or Motion.off():
		return
	SoundBox.cue("roar")
	var shown := field.add_unit(found[0])
	var to := shown.position
	shown.z_index = RenderingServer.CANVAS_ITEM_Z_MAX - 4 * Field.LAYERS
	shown.walk(true)
	var flight := shown.create_tween()
	flight.tween_method(func(t: float) -> void:
		shown.position = (from.lerp(to, t) - Vector2(0, 4 * t * (1 - t) * 110)).round()
		shown.walk(true), 0.0, 1.0, Motion.time(0.7))
	shown.set_meta("walk", flight)
	await Motion.wait(self, 0.72)


## The last tile a shot reaches in each direction.
func _ends(from: Vector2i, cells: Array) -> Array:
	var ends := {}
	for cell: Vector2i in cells:
		ends[(cell - from).sign()] = cell
	return ends.values()


func _flash(shown: UnitView) -> void:
	if Motion.off():
		return
	shown.flash = 0.9
	shown.create_tween().tween_property(shown, "flash", 0.0, 0.25)


func _shake(by: float) -> void:
	if Motion.idles():
		field.looking_at += Vector2(randf_range(-1, 1), randf_range(-1, 1)).normalized() * by


# ---- The end ----

func _finish() -> void:
	hud.lock(true)
	var won: bool = view.ended == "won"
	SoundBox.cue("mission_done" if won else "mech_lost")
	var reached: String = {"cross": "Reached the far edge", "find": "Every cache opened"}.get(view.goal, "Nothing left standing")
	if details.has("range"):
		_ask("All down", "Every target's in pieces, in %s." % Words.count(view.turn, "turn"), [
			["Back to the bench", _leave],
			["Set them up again", func() -> void: app.go(BattleScreen.new(), details)]])
		return
	var words := "%s, in %s. %d scrap picked up." % [reached, Words.count(view.turn, "turn"), view.scrap] if won else "The body gave out on turn %d." % view.turn
	if not view.found.is_empty():
		words += "\n\n%s: %s." % ["In the van" if not _run.is_empty() else "Picked up", ", ".join(view.found.map(Kit.title))]
	if not won and not _run.is_empty():
		words += "\n\nWhatever was fitted to it is gone. What's in the van gets home."
	var title := "Mission done" if won else "Mech lost"
	if not _run.is_empty():
		_ask(title, words, [["Carry on", func() -> void:
			game.finish()
			app.save()
			app.follow()]])
		return
	_ask(title, words, [
		["New map", func() -> void:
			if details.has("drive"):
				app.test_drive(details.mission)
			else:
				app.fight()],
		["Same map again", func() -> void: app.go(BattleScreen.new(), details)],
		["Back to the garage", func() -> void: app.go(GarageScreen.new())],
	])


func _ask(title: String, words: String, choices: Array, extra: Control = null) -> void:
	var mine := []
	for choice: Array in choices:
		mine.append([choice[0], func() -> void:
			_over = null
			(choice[1] as Callable).call()])
	_over = AskBox.put(self, title, words, mine, extra)
