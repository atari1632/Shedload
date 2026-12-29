class_name PressGuard
extends RefCounted
## Tells a press that was meant from one left over from hurrying something along.
##
##     guard.hold(300)                ## Something hurried has just ended.
##     if not guard.lets():           ## In whatever a stray press would set off.
##         return
##
## Each press while it holds starts the wait again, so mashing never gets through.

var _until := 0
var _long := 0


func hold(milliseconds: int) -> void:
	_long = milliseconds
	_until = maxi(_until, Time.get_ticks_msec() + milliseconds)


func holding() -> bool:
	return Time.get_ticks_msec() < _until


## Whether a press counts. If not, the wait starts again.
func lets() -> bool:
	if holding():
		_until = Time.get_ticks_msec() + _long
		return false
	return true
