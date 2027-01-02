class_name App
extends Control
## The whole game: loads the scripts, opens a save, and shows one screen at a time. It
## starts at the menu.
##
## After `--` on the command line, `mission=cross chassis=strider body=hauler
## left=autocannon,twin_barrel,belt right=laser seed=3` goes straight to a practice battle.
## Each part is a list of components, with something plain wherever none is named.
##
## `unlocked` goes straight to the other garage, with some of every component and every road
## open, for trying things out. In a debug build there's a switch for it in the garage as well.

var game := Game.new()
var saves := Saves.new()
var sound := SoundBox.new()
var music := MusicBox.new()
var picture := Picture.new()
var screen: Screen
## A practice battle asked for on the command line, or by a test.
var picked := {"mission": "cross", "chassis": "strider", "body": "hauler", "left": "scattergun", "right": "laser", "seed": 0}

var _said := Label.new()
var _saying: Tween


func _ready() -> void:
	get_window().theme = Look.theme()
	RenderingServer.set_default_clear_color(Look.ABYSS)
	add_child(sound)
	add_child(music)
	if not game.load("res://content"):
		var words := Label.new()
		words.text = "The game's scripts can't be read.\n\n" + game.last_problem()
		words.position = Vector2(40, 40)
		add_child(words)
		push_error(game.last_problem())
		return
	Kit.fill(game.catalogue())
	var straight := false
	var unlocked := false
	for word: String in _words():
		if word == "unlocked":
			unlocked = true
		var half := word.split("=")
		if half.size() == 2 and picked.has(half[0]):
			picked[half[0]] = int(half[1]) if half[0] == "seed" else half[1]
			straight = true
	saves.everything = unlocked or OS.is_debug_build() and saves.setting("debug", "everything", false)
	var kept := saves.sound_settings()
	sound.volume = kept.volume
	sound.muted = kept.muted
	sound.changed.connect(func() -> void: saves.keep_sound(sound.volume, sound.muted))
	music.volume = saves.setting("sound", "music", 0.5)
	music.changed.connect(func() -> void: saves.keep("sound", {"music": music.volume}))
	picture.step = saves.setting("picture", "step", 1)
	picture.choice = saves.setting("picture", "choice", "auto")
	add_child(picture)
	picture.suited.connect(keep_picture)
	_said.theme_type_variation = "HeadingLabel"
	_said.add_theme_color_override("font_outline_color", Look.OUTLINE)
	_said.add_theme_constant_override("outline_size", 10)
	_said.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_said.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_said.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_said.position.y = 64
	_said.z_index = 100
	_said.modulate.a = 0.0
	add_child(_said)
	if DisplayServer.get_name() != "headless":
		Model.warm()
	if straight:
		_open(maxi(saves.last(), 1))
		fight()
	elif unlocked:
		play(maxi(saves.last(), 1))
	else:
		go(MenuScreen.new())


## What the game was told as it was started. In a browser that's the end of the address, such as
## `?mission=cross&seed=3`.
func _words() -> PackedStringArray:
	if not OS.has_feature("web"):
		return OS.get_cmdline_user_args()
	return str(JavaScriptBridge.eval("location.search.slice(1)")).uri_decode().split("&", false)


func _process(_delta: float) -> void:
	set_process(Model.warm_one())


## Opens a save, and goes on from wherever it was left.
func play(slot: int) -> void:
	_open(slot)
	follow()
	for words: String in saves.notices:
		AskBox.put(screen, "About your save", words, [["Carry on", func() -> void: pass]])


func _open(slot: int) -> void:
	game.new_game()
	BenchScreen.forget()
	saves.open(game, slot)
	if saves.everything:
		game.stock_up()
	Coats.on = game.garage().paint


## M turns the sound off and on, on every screen.
func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_M:
		get_viewport().set_input_as_handled()
		sound.muted = not sound.muted
		SoundBox.cue("aim")
		_said.text = "Sound off" if sound.muted else "Sound on"
		if _saying != null:
			_saying.kill()
		_said.modulate.a = 1.0
		_saying = create_tween()
		_saying.tween_interval(0.9)
		_saying.tween_property(_said, "modulate:a", 0.0, 0.4)


func go(next: Screen, details := {}) -> void:
	if not next is BattleScreen:
		game.stop_practice()
	if next is GarageScreen and saves.everything:
		game.stock_up()
	if screen != null:
		screen.queue_free()
		remove_child(screen)
	screen = next
	screen.app = self
	screen.game = game
	screen.details = details
	# Before the screen is added, because the one for the end of a run counts it as finished.
	music.play(_song(next, details))
	add_child(screen)


## The front door, the garage and the map have the theme, and so does anything tried out from
## there. Everything out on a run has that run's song, including its test range.
func _song(next: Screen, details: Dictionary) -> String:
	var fighting: bool = next is BattleScreen and (details.is_empty() or details.has("range") and not details.home)
	if fighting or next is SalvageScreen or next is WorkshopScreen or next is ResultScreen:
		return MusicBox.song(game.garage().runs)
	return MusicBox.THEME


## Shows whatever the run needs now, or the garage if there's no run.
func follow() -> void:
	game.stop_practice()
	match game.run().get("stage", ""):
		"battle": go(BattleScreen.new())
		"salvage": go(SalvageScreen.new())
		"workshop": go(WorkshopScreen.new())
		"over": go(ResultScreen.new())
		_: go(GarageScreen.new())


## Automatic starts from where it got to the last time.
func keep_picture() -> void:
	saves.keep("picture", {"choice": picture.choice, "step": picture.step})


## Lets go of what's kept once loaded, so that nothing is left over when the game closes.
func _exit_tree() -> void:
	for kept: Variant in [Art, Paints, Model, Puffs, UnitView]:
		kept.forget()


## Opens the garage with everything in it, or goes back to the real one. Each is just as it was left.
func unlock(on: bool) -> void:
	save()
	open_everything(on)
	_open(saves.slot)
	go(GarageScreen.new())


## Which of a save's two garages to open next.
func open_everything(on: bool) -> void:
	saves.everything = on
	saves.keep("debug", {"everything": on})


func save() -> void:
	var why := saves.write(game)
	if why != "":
		push_warning(why)
		if screen != null:
			AskBox.put(screen, "Not saved", why, [["Carry on", func() -> void: pass]])


## A practice battle with the parts that were picked. A new map unless `again`.
func fight(again := false) -> void:
	if not again and picked.seed == 0 or not again and screen is BattleScreen:
		picked.seed = randi_range(1, 999_999)
	go(BattleScreen.new(), picked)


## The same with the mech in the garage.
func test_drive(mission: String) -> void:
	go(BattleScreen.new(), {"drive": true, "mission": mission, "seed": randi_range(1, 999_999)})
