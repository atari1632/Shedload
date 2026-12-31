class_name Screen
extends Control
## One full screen. `app`, `game` and `details` are ready before `_ready` runs.
##
## A screen changes the rules only through `game`, and never shows another screen
## itself: it calls `app.go`.

var app: App
var game: Game
var details := {}      ## Whatever `app.go(screen, details)` was given.


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func ask_sound() -> void:
	AskBox.put(self, "Sound", VolumeRow.WORDS, [["Done", func() -> void: pass]], VolumeRow.new(app.sound))


## Asks whether to end the run. From a battle, the mech doesn't come home.
func ask_home() -> void:
	var run := game.run()
	var fighting: bool = run.stage == "battle"
	var cores := Words.count(run.cores, "core")
	AskBox.put(self, "Give up the run?" if fighting else "Drive home?",
		"The mech stays out there, with everything that's fitted to it. The van gets home, with %s from the maps you've finished. The scrap is gone." % cores if fighting
		else "The run ends here. The mech, the van and %s all get home. The scrap is gone." % cores, [
		["Give up" if fighting else "Drive home", func() -> void:
			if game.give_up():
				app.save()
				if fighting:
					SoundBox.cue("mech_lost")
				app.follow()],
		["Carry on", func() -> void: pass],
	])
