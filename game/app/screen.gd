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
