class_name Motion
extends RefCounted
## How fast things move, everywhere. Options screens set these two.
##
##     Motion.speed = 2.0      ## 0 is off, 0.5 slow, 1 normal, 2 fast, 4 very fast
##     Motion.reduced = true   ## No shaking, drifting, flicker or sliding screens
##     await Motion.wait(self, 0.3)
##
## Reduced motion keeps short fades and floating numbers, because they carry
## information, and drops everything that is only decoration.

static var speed := 1.0
static var reduced := false


static func off() -> bool:
	return speed <= 0.0


## Real seconds for something that lasts this long at normal speed.
static func time(seconds: float) -> float:
	return 0.0 if off() else seconds / speed


## Whether idle movement should run.
static func idles() -> bool:
	return not reduced and not off()


static func wait(node: Node, seconds: float) -> void:
	if not off() and node.is_inside_tree():
		await node.get_tree().create_timer(time(seconds)).timeout
