class_name App
extends Control
## The whole game: loads the scripts and the saves, and shows one screen at a time.
##
## After `--` on the command line, `mission=cross chassis=strider body=hauler
## left=autocannon,twin_barrel,belt right=laser seed=3` goes straight to a practice battle.
## Each part is a list of components, with something plain wherever none is named.
##
## `stocked` opens another garage instead, with two of every component, for trying things out.

var game := Game.new()
var saves := Saves.new()
var screen: Screen
## A practice battle asked for on the command line, or by a test.
var picked := {"mission": "cross", "chassis": "strider", "body": "hauler", "left": "scattergun", "right": "laser", "seed": 0}


func _ready() -> void:
	get_window().theme = Look.theme()
	RenderingServer.set_default_clear_color(Look.ABYSS)
	if not game.load("res://content"):
		var words := Label.new()
		words.text = "The game's scripts can't be read.\n\n" + game.last_problem()
		words.position = Vector2(40, 40)
		add_child(words)
		push_error(game.last_problem())
		return
	Kit.fill(game.catalogue())
	var straight := false
	for word in OS.get_cmdline_user_args():
		if word == "stocked":
			saves.folder = "user://stocked"
		var half := word.split("=")
		if half.size() == 2 and picked.has(half[0]):
			picked[half[0]] = int(half[1]) if half[0] == "seed" else half[1]
			straight = true
	saves.open(game)
	if saves.folder == "user://stocked":
		game.stock_up()
	if straight:
		fight()
	else:
		go(GarageScreen.new())
	for words: String in saves.notices:
		AskBox.put(screen, "About your save", words, [["Carry on", func() -> void: pass]])


func go(next: Screen, details := {}) -> void:
	if not next is BattleScreen:
		game.stop_practice()
	if screen != null:
		screen.queue_free()
		remove_child(screen)
	screen = next
	screen.app = self
	screen.game = game
	screen.details = details
	add_child(screen)


## Shows whatever the run needs now, or the garage if there's no run.
func follow() -> void:
	game.stop_practice()
	match game.run().get("stage", ""):
		"battle": go(BattleScreen.new())
		"salvage": go(SalvageScreen.new())
		"workshop": go(WorkshopScreen.new())
		"over": go(ResultScreen.new())
		_: go(GarageScreen.new())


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
