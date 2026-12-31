class_name Montage
extends Control
## The mech being built, as it would be on television: parts slam on one after another,
## sparks fly, and there it stands. Any key or click skips it.
##
##     var show := Montage.new()
##     show.pieces = ["drum", "long_barrel"]
##     show.bench = bench
##     show.finished.connect(next)
##     add_child(show)

signal finished

const MOST := 9
const BEAT := 0.36
## How long the finished mech is shown.
const LAST := 1.9
const DOOR := 0.3
const TOOLS: Array[String] = ["ui_weld", "repair_arm", "toolbox"]
## What each of those sounds like.
const NOISES: Array[String] = ["welder", "spanner", "hammer"]
## How far into a beat the part lands.
const HIT := 0.34
const SHOUTS: Array[String] = ["Measure once", "Cut twice", "Hold this", "Bit more", "That'll do", "Mind your fingers", "Hit it", "Hit it again", "Close enough"]
const BACKS: Array[Color] = [Color("16302b"), Color("33270f"), Color("2f1a14"), Color("1c2a35")]

var pieces: Array[String] = []
var bench := {}
## Seconds into it, at normal speed.
var at := 0.0

var _model := MechModel.new()
var _struck := -1         ## The last part to have been heard landing.
var _started := false
var _done := false


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	z_index = 60
	focus_mode = Control.FOCUS_ALL
	grab_focus()
	_model.stretch_shrink = 6
	_model.size = Vector2(size.x, 520)
	_model.position = Vector2(0, 90)
	_model.hide()
	add_child(_model)
	_model.show_bench(bench)
	if Motion.off() or Motion.reduced:
		at = _building()      # Only the finished mech.
	if Motion.off():
		end.call_deferred()
	elif at < _building():
		SoundBox.cue("door")


func _building() -> float:
	return DOOR + pieces.size() * BEAT


func _process(delta: float) -> void:
	at += delta * Motion.speed
	_model.visible = at >= _building()
	_model.modulate = Color.WHITE.lerp(Color(4, 4, 4), clampf(1.0 - (at - _building()) / 0.35, 0, 1))
	queue_redraw()
	_be_heard()
	if at >= _building() + LAST:
		end()


func _be_heard() -> void:
	var landed := mini(floori((at - DOOR) / BEAT + 1.0 - HIT), pieces.size()) - 1
	if landed > _struck and at < _building():
		_struck = landed
		SoundBox.cue("plate" if landed % 2 == 0 else "fit_heavy")
		SoundBox.cue(NOISES[landed % NOISES.size()])
	if at >= _building() and not _started and not _done:
		_started = true
		SoundBox.cue("engine_start")


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed or event is InputEventKey and event.pressed:
		accept_event()
		end()


func end() -> void:
	if _done:
		return
	_done = true
	hide()
	queue_free()
	finished.emit()


## The same small random number every time.
static func _luck(a: int, b: int) -> float:
	return float(posmod(hash(Vector2i(a, b)), 1000)) / 1000.0


func _draw() -> void:
	if at < _building():
		_draw_beat(clampi(int((at - DOOR) / BEAT), 0, maxi(pieces.size() - 1, 0)))
	else:
		_draw_finished(at - _building())
	# The door comes up at the start, and the picture stays between two bars.
	var shut := 1.0 - clampf(at / DOOR, 0, 1)
	var bar := 66.0 + (size.y / 2 - 66) * shut
	for top: bool in [true, false]:
		var area := Rect2(0, 0 if top else size.y - bar, size.x, bar)
		draw_rect(area, Look.ABYSS)
		_stripes(Rect2(0, bar - 14 if top else size.y - bar, size.x, 14))
	Look.text(self, Vector2(size.x - 24, size.y - 24), "Click to skip", 14, Look.FAINT, 2)


func _stripes(area: Rect2) -> void:
	draw_rect(area, Look.OUTLINE)
	var slide := fmod(at * 60, 40)
	for i in range(-1, int(area.size.x / 40) + 2):
		var x := area.position.x + i * 40 + slide
		draw_colored_polygon(PackedVector2Array([Vector2(x, area.end.y), Vector2(x + 14, area.position.y), Vector2(x + 34, area.position.y), Vector2(x + 20, area.end.y)]), Look.HAZARD)


func _draw_beat(n: int) -> void:
	var t := clampf((at - DOOR - n * BEAT) / BEAT, 0, 1)
	draw_rect(Rect2(Vector2.ZERO, size), BACKS[n % BACKS.size()])
	var middle := size / 2 + Vector2(_luck(n, 1) - 0.5, _luck(n, 2) - 0.5) * Vector2(360, 90)
	# Rays from where it lands.
	for i in 14:
		var turn := TAU * i / 14 + n * 0.7 + at * 0.25
		draw_colored_polygon(PackedVector2Array([middle, middle + Vector2.from_angle(turn) * 1600, middle + Vector2.from_angle(turn + 0.2) * 1600]), Color(1, 1, 1, 0.035))
	if pieces.is_empty():
		return
	var side := -1.0 if n % 2 == 0 else 1.0
	var hit := HIT
	var icon := Kit.icon(pieces[n])
	var from := middle + Vector2(900 * side, -260 + 520 * _luck(n, 3))
	var land := minf(t / hit, 1.0)
	var where := from.lerp(middle, land * land)
	var shake := Vector2.ZERO
	if t >= hit:
		var after := (t - hit) / (1 - hit)
		shake = Vector2(sin(at * 90), cos(at * 77)) * 12 * pow(1 - after, 2)
	var wide := 288.0 * (1.35 - 0.35 * land)
	if icon != null:
		var area := Rect2((where + shake - Vector2(wide, wide) / 2).round(), Vector2(wide, wide))
		draw_texture_rect(icon, Rect2(area.position + Vector2(14, 18), area.size), false, Color(0, 0, 0, 0.45))
		draw_texture_rect(icon, area, false)
	if t >= hit:
		var after := (t - hit) / (1 - hit)
		_sparks(n, middle + shake + Vector2(-side * 90, 70), after)
		var tool := Thumb.icon(TOOLS[n % TOOLS.size()])
		if tool != null:
			var turn := sin(at * 40) * 0.25 * (1 - after)
			draw_set_transform(middle + shake + Vector2(-side * 190, 110), turn, Vector2(5 * -side, 5))
			draw_texture(tool, Vector2(-16, -16))
			draw_set_transform(Vector2.ZERO)
		draw_rect(Rect2(Vector2.ZERO, size), Color(1, 0.95, 0.8, 0.5 * pow(1 - after, 6)))
		var title := Kit.title(pieces[n]).to_upper()
		var low := Vector2(size.x / 2, size.y - 104)
		var wide_as := Look.width(title, 46, Look.STENCIL) + 60
		draw_colored_polygon(PackedVector2Array([low + Vector2(-wide_as / 2, 14), low + Vector2(-wide_as / 2 + 16, -46), low + Vector2(wide_as / 2, -46), low + Vector2(wide_as / 2 - 16, 14)]), Color(Look.OUTLINE, 0.8))
		Look.stencil(self, low, title, 46, Look.HAZARD, 1)
		Look.stencil(self, Vector2(60 if side > 0 else size.x - 60, 130), SHOUTS[(n + pieces.size()) % SHOUTS.size()].to_upper(), 26, Color(Look.BONE, 0.85), 0 if side > 0 else 2)


func _sparks(n: int, from: Vector2, t: float) -> void:
	for i in 26:
		var turn := -PI / 2 + (_luck(n, 10 + i) - 0.5) * 2.6
		var fast := 180 + 420 * _luck(n, 50 + i)
		var place := from + Vector2.from_angle(turn) * fast * t + Vector2(0, 520 * t * t)
		var wide := roundf(8 * (1 - t)) + 2
		draw_rect(Rect2((place / 2).round() * 2, Vector2(wide, wide)), Color.WHITE.lerp(Look.HEAT, t))


func _draw_finished(t: float) -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("1b2016"))
	var middle := Vector2(size.x / 2, 380)
	for i in 18:
		var turn := TAU * i / 18 + at * 0.12
		draw_colored_polygon(PackedVector2Array([middle, middle + Vector2.from_angle(turn) * 1600, middle + Vector2.from_angle(turn + 0.17) * 1600]), Color(Look.HAZARD, 0.1))
	var names: Array[String] = []
	for part: String in ["left", "right", "roof"]:
		if not bench.parts[part].is_empty():
			names.append(bench.parts[part].name)
	var y := size.y - 128
	var words := "  +  ".join(names).to_upper()
	Look.stencil(self, Vector2(size.x / 2, y), words, Look.fit(words, size.x - 80, 30, 14, Look.STENCIL), Look.HAZARD, 1)
	Look.stencil(self, Vector2(size.x / 2, y + 34), ("%s on %s" % [bench.parts.body.name, bench.parts.chassis.name]).to_upper(), 19, Look.BONE, 1)
	draw_rect(Rect2(Vector2.ZERO, size), Color(1, 0.97, 0.85, pow(clampf(1 - t / 0.4, 0, 1), 2)))
