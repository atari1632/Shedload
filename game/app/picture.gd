class_name Picture
extends Node
## How much work goes into the picture. Automatic starts in the middle, and gives up a little
## at a time whenever the computer can't keep up. What's written on the screen always stays sharp.
##
## A browser doesn't say how long the graphics took, only how often there was a new picture. So
## there it only ever gives things up, and takes them back if that made no difference.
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
var _late := 0            ## How many of the frames took too long.
var _first := -1          ## In a browser, the step it was on when it was first too slow.
var _first_took := 0.0
var _settled := false     ## In a browser, whether giving more up is no use.


## Whether it's drawn by the renderer that browsers have. It has no way to smooth a finished
## picture, and its light comes out brighter.
static func plain() -> bool:
	return RenderingServer.get_current_rendering_method() == "gl_compatibility"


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
	root.msaa_3d = Viewport.MSAA_2X if plain() and what("smooth") else what("msaa")
	root.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if what("smooth") and not plain() else Viewport.SCREEN_SPACE_AA_DISABLED
	root.scaling_3d_scale = what("scale")
	RenderingServer.directional_shadow_atlas_set_size(what("shadow"), true)
	RenderingServer.directional_soft_shadow_filter_set_quality(what("soft"))
	suited.emit()


func _start_again() -> void:
	_frames = -LEFT_OUT
	_took = 0.0
	_drew = 0.0
	_late = 0


func _process(delta: float) -> void:
	speed = Engine.get_frames_per_second()
	# Only a battle has land in it.
	if choice != "auto" or get_viewport().get_camera_3d() == null or Model.warming():
		_frames = -LEFT_OUT
		return
	_frames += 1
	if _frames <= 0:
		return
	# One long frame says nothing about the rest.
	_took += minf(delta, 0.1)
	_late += 1 if delta > SLOW else 0
	_drew += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	if _frames < TIMED:
		return
	var took := _took / _frames
	var drew := _drew / _frames
	var late := _late * 2 > _frames
	_start_again()
	if OS.has_feature("web"):
		_give_up_a_little(took, late)
		return
	if took > SLOW and drew > 9.0 and step < STEPS.size() - 1:
		_too_fine = step
		_go_to(step + (2 if drew > 27.0 else 1))
	elif step > 0 and drew < (4.5 if step - 1 <= _too_fine else 6.5) and took < SLOW:
		_go_to(step - 1)


## The same for a browser, from how long frames took and whether most of them were late.
func _give_up_a_little(took: float, late: bool) -> void:
	if not late or _settled:
		return
	if _first < 0:
		_first = step
		_first_took = took
	if step < STEPS.size() - 1:
		_go_to(step + 1)
		return
	_settled = true
	# It isn't the graphics, so there's no sense in looking worse for nothing.
	if took > _first_took * 0.85:
		_go_to(_first)
