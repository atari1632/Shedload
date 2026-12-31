class_name Weather
extends Node2D
## What drifts across a map: snow, sand, embers, rain. It's only for show, and it stops
## when nothing else on the screen is allowed to idle.
##
##     weather.kind = "snow"

## How many specks, how they move in pixels a second, how big they are, and their colours.
const KINDS := {
	"snow": {"count": 90, "goes": Vector2(-14, 34), "sways": 9.0, "size": Vector2(2, 2), "colours": [Color(1, 1, 1, 0.85), Color(0.86, 0.93, 1, 0.6)]},
	"sand": {"count": 60, "goes": Vector2(150, 12), "sways": 5.0, "size": Vector2(6, 1), "colours": [Color(0.98, 0.86, 0.6, 0.45), Color(0.8, 0.62, 0.38, 0.4)]},
	"embers": {"count": 46, "goes": Vector2(9, -24), "sways": 12.0, "size": Vector2(2, 2), "colours": [Color(1, 0.6, 0.2, 0.85), Color(0.9, 0.3, 0.12, 0.7), Color(0.5, 0.48, 0.48, 0.5)]},
	"rain": {"count": 80, "goes": Vector2(-60, 330), "sways": 0.0, "size": Vector2(1, 7), "colours": [Color(0.72, 0.78, 0.95, 0.34)]},
	"spores": {"count": 34, "goes": Vector2(5, -8), "sways": 14.0, "size": Vector2(2, 2), "colours": [Color(0.76, 1, 0.42, 0.55), Color(0.72, 0.5, 0.9, 0.5)]},
	"dust": {"count": 28, "goes": Vector2(4, 5), "sways": 10.0, "size": Vector2(1, 1), "colours": [Color(0.6, 0.95, 0.92, 0.5)]},
	"sparks": {"count": 14, "goes": Vector2(16, 70), "sways": 4.0, "size": Vector2(1, 3), "colours": [Color(1, 0.86, 0.5, 0.8), Color(1, 0.6, 0.25, 0.7)]},
}

var kind := "":
	set(value):
		kind = value if KINDS.has(value) else ""
		queue_redraw()
## How much of the screen there is to fill.
var area := Vector2.ZERO

var _age := 0.0


func _process(delta: float) -> void:
	if kind != "" and Motion.idles():
		_age += delta
		queue_redraw()


func _draw() -> void:
	if kind == "" or not Motion.idles() or area.x <= 0.0:
		return
	var about: Dictionary = KINDS[kind]
	for i: int in about.count:
		var luck := Vector2(_luck(i, 1), _luck(i, 2))
		var pace := 0.7 + _luck(i, 3) * 0.6
		var at: Vector2 = luck * area + about.goes * pace * _age + Vector2(sin(_age * pace + luck.x * TAU) * about.sways, 0)
		draw_rect(Rect2(at.posmodv(area).round(), about.size), about.colours[i % about.colours.size()])


static func _luck(i: int, which: int) -> float:
	return float(posmod(hash(Vector2i(i, which)), 1000)) / 1000.0
