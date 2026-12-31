class_name RouteStrip
extends Control
## The run's maps in a line: those done, the one ahead, and the rest.

var _maps: Array = []
var _next := 0


func show_run(run: Dictionary) -> void:
	_maps = run.maps
	_next = run.finished
	queue_redraw()


func _draw() -> void:
	if _maps.is_empty():
		return
	var step := size.x / _maps.size()
	for i in _maps.size():
		var at := Vector2(step * (i + 0.5), 14)
		if i > 0:
			draw_line(at - Vector2(step - 14, 0), at - Vector2(14, 0), Look.MEND if i <= _next else Look.STEEL, 3)
		var colour := Look.MEND if i < _next else (Look.HAZARD if i == _next else Look.STEEL)
		draw_circle(at, 10, Look.OUTLINE)
		draw_circle(at, 8, colour)
		Look.text(self, at + Vector2(0, 32), _maps[i].name, Look.fit(_maps[i].name, step - 12, 14, 10, Look.BOLD), Look.BONE if i == _next else Look.FAINT, 1, Look.BOLD if i == _next else Look.PLAIN)
