class_name App
extends Control
## The whole game: loads the scripts, and shows one screen at a time.
##
## After `--` on the command line, `mission=cross chassis=legs body=hauler left=shotgun
## right=laser seed=3` goes straight to a battle.

var game := Game.new()
var screen: Screen
## The last mech and mission picked, so that nobody has to pick them twice.
var picked := {"mission": "cross", "chassis": "legs", "body": "hauler", "left": "shotgun", "right": "laser", "seed": 0}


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
	var straight := false
	for word in OS.get_cmdline_user_args():
		var half := word.split("=")
		if half.size() == 2 and picked.has(half[0]):
			picked[half[0]] = int(half[1]) if half[0] == "seed" else half[1]
			straight = true
	if straight:
		fight()
	else:
		go(BenchScreen.new())


func go(next: Screen, details := {}) -> void:
	if screen != null:
		screen.queue_free()
		remove_child(screen)
	screen = next
	screen.app = self
	screen.game = game
	screen.details = details
	add_child(screen)


## A battle with the mech that was last picked. A new map unless `again`.
func fight(again := false) -> void:
	if not again and picked.seed == 0 or not again and screen is BattleScreen:
		picked.seed = randi_range(1, 999_999)
	go(BattleScreen.new(), picked)
