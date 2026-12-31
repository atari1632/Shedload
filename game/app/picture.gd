class_name Picture
extends Node
## How much work goes into the picture. Automatic starts in the middle, and gives up a little
## at a time whenever the computer can't keep up. What's written on the screen always stays sharp.
##
## Whatever has something to give up listens to `suited`, and reads `Picture.what("grass")`.

signal suited

const CHOICES := {"auto": "Automatic", "high": "High", "medium": "Medium", "low": "Low"}
## From the finest to the fastest. `scale` is how sharp the land is, and `grass` how much of it grows.
const STEPS: Array[Dictionary] = [
	{"msaa": Viewport.MSAA_4X, "smooth": false, "shadow": 4096, "soft": 2, "glow": true, "grass": 1.0, "scale": 1.0},
	{"msaa": Viewport.MSAA_2X, "smooth": false, "shadow": 2048, "soft": 1, "glow": true, "grass": 0.8, "scale": 1.0},
	{"msaa": Viewport.MSAA_DISABLED, "smooth": true, "shadow": 2048, "soft": 1, "glow": true, "grass": 0.7, "scale": 1.0},
	{"msaa": Viewport.MSAA_DISABLED, "smooth": true, "shadow": 2048, "soft": 1, "glow": false, "grass": 0.5, "scale": 0.8},
	{"msaa": Viewport.MSAA_DISABLED, "smooth": true, "shadow": 1024, "soft": 0, "glow": false, "grass": 0.35, "scale": 0.62},
]
const FIXED := {"high": 0, "medium": 1, "low": 3}
## Frames that are timed before anything is decided, and those left out after a change.
const TIMED := 40
const LEFT_OUT := 25
## Slower than this many seconds a frame is too slow, if the graphics are what takes the time.
const SLOW := 1.0 / 52.0

static var now: Picture

var choice := "auto":
	set(value):
		choice = value if CHOICES.has(value) else "auto"
		_go_to(FIXED.get(choice, step))
var step := 1
## How many frames there were in the last second.
var speed := 0.0

var _too_fine := -1       ## The last step that was too slow.
var _frames := -LEFT_OUT
var _took := 0.0
var _drew := 0.0


## Something from the step it's on, or as it would be at its finest.
static func what(which: String) -> Variant:
	return STEPS[now.step if now != null else 0][which]


func _enter_tree() -> void:
	now = self


func _exit_tree() -> void:
	if now == self:
		now = null


func _ready() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	_go_to(FIXED.get(choice, step))


func _go_to(which: int) -> void:
	step = clampi(which, 0, STEPS.size() - 1)
	_start_again()
	if not is_inside_tree():
		return
	var root := get_viewport()
	root.msaa_3d = what("msaa")
	root.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if what("smooth") else Viewport.SCREEN_SPACE_AA_DISABLED
	root.scaling_3d_scale = what("scale")
	RenderingServer.directional_shadow_atlas_set_size(what("shadow"), true)
	RenderingServer.directional_soft_shadow_filter_set_quality(what("soft"))
	suited.emit()


func _start_again() -> void:
	_frames = -LEFT_OUT
	_took = 0.0
	_drew = 0.0


func _process(delta: float) -> void:
	speed = Engine.get_frames_per_second()
	# Only a battle has land in it.
	if choice != "auto" or get_viewport().get_camera_3d() == null:
		_frames = -LEFT_OUT
		return
	_frames += 1
	if _frames <= 0:
		return
	# One long frame says nothing about the rest.
	_took += minf(delta, 0.1)
	_drew += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	if _frames < TIMED:
		return
	var took := _took / _frames
	var drew := _drew / _frames
	_start_again()
	if took > SLOW and drew > 9.0 and step < STEPS.size() - 1:
		_too_fine = step
		_go_to(step + (2 if drew > 27.0 else 1))
	elif step > 0 and drew < (4.5 if step - 1 <= _too_fine else 6.5) and took < SLOW:
		_go_to(step - 1)
