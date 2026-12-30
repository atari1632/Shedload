extends RefCounted
## A pointer and keys for tests, going in through the window as a player's would.

var root: Window
var at := Vector2.ZERO
var _held := 0


func _init(window: Window) -> void:
	root = window


func move(to: Vector2) -> void:
	var event := InputEventMouseMotion.new()
	event.position = to
	event.global_position = to
	event.relative = to - at
	event.button_mask = _held
	at = to
	root.push_input(event, true)


func click(button: MouseButton, down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.position = at
	event.global_position = at
	event.button_index = button
	event.pressed = down
	if button == MOUSE_BUTTON_LEFT:
		_held = MOUSE_BUTTON_MASK_LEFT if down else 0
	event.button_mask = _held
	root.push_input(event, true)


## Picks something up at one place and lets go of it at another.
func drag(from: Vector2, to: Vector2) -> void:
	move(from)
	click(MOUSE_BUTTON_LEFT, true)
	for step in [0.2, 0.5, 0.8, 1.0]:
		move(from.lerp(to, step))
	click(MOUSE_BUTTON_LEFT, false)


func press(what: Control) -> void:
	move(what.get_global_rect().get_center())
	click(MOUSE_BUTTON_LEFT, true)
	click(MOUSE_BUTTON_LEFT, false)


func type(key: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.pressed = down
		root.push_input(event, true)


## The first button on show with these words, or null.
static func button(inside: Node, words: String) -> Button:
	for each in inside.find_children("*", "Button", true, false):
		var found := each as Button
		var says: String = (found as Card).title if found is Card else found.text
		if says.begins_with(words) and found.is_visible_in_tree():
			return found
	return null
