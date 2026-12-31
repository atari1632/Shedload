class_name Puffs
extends RefCounted
## Clouds of soft puffs, sparks and grit, for whatever smokes, burns or bursts.
##
##     Puffs.burst(parent, at, Puffs.DUST)           ## once, and then it's gone
##     Puffs.steady(parent, Vector3.ZERO, Puffs.SMOKE)     ## until it's freed

## How each kind goes. `size` and `speed` are from and to, in tiles, and `fade` runs through
## colours over a puff's life.
const DUST := {"count": 14, "life": 0.75, "size": [0.14, 0.34], "speed": [0.5, 1.5], "up": 0.35, "fall": -0.5, "grow": 1.7, "fade": [Color(0.62, 0.55, 0.42, 0.75), Color(0.5, 0.46, 0.38, 0.0)]}
const SOOT := {"count": 12, "life": 1.3, "size": [0.22, 0.45], "speed": [0.25, 0.9], "up": 0.75, "fall": 0.5, "grow": 1.8, "fade": [Color(0.12, 0.1, 0.09, 0.8), Color(0.2, 0.19, 0.18, 0.45), Color(0.3, 0.3, 0.3, 0.0)]}
const SPARKS := {"count": 16, "life": 0.42, "size": [0.025, 0.06], "speed": [1.4, 3.8], "up": 0.4, "fall": -7.0, "grow": 0.4, "boost": 3.0, "fade": [Color(1, 0.85, 0.5), Color(1, 0.45, 0.1), Color(0.8, 0.15, 0.02, 0.0)]}
const EMBERS := {"count": 22, "life": 0.9, "size": [0.03, 0.08], "speed": [1.0, 3.6], "up": 0.65, "fall": -4.0, "grow": 0.3, "boost": 2.8, "fade": [Color(1, 0.7, 0.3), Color(1, 0.4, 0.06), Color(0.5, 0.06, 0.0, 0.0)]}
const DROPS := {"count": 34, "life": 0.75, "size": [0.04, 0.12], "speed": [1.0, 2.9], "up": 0.85, "fall": -6.5, "grow": 0.7, "boost": 1.4, "fade": [Color(0.85, 0.95, 0.95, 0.95), Color(0.6, 0.8, 0.82, 0.0)]}
const STARS := {"count": 18, "life": 0.7, "size": [0.04, 0.1], "speed": [0.7, 2.0], "up": 0.7, "fall": -1.5, "grow": 0.2, "boost": 3.0, "fade": [Color.WHITE, Color(1, 1, 1, 0.0)]}
const WISP := {"count": 5, "life": 0.5, "size": [0.08, 0.18], "speed": [0.1, 0.4], "up": 0.5, "fall": 0.3, "grow": 1.8, "fade": [Color(0.75, 0.72, 0.66, 0.5), Color(0.6, 0.6, 0.6, 0.0)]}
const TRAIL := {"count": 2, "life": 0.6, "size": [0.08, 0.14], "speed": [0.0, 0.1], "up": 0.2, "fall": 0.1, "grow": 1.9, "fade": [Color(0.8, 0.76, 0.68, 0.55), Color(0.55, 0.55, 0.55, 0.0)]}
## These go on.
const SMOKE := {"count": 9, "life": 1.5, "size": [0.1, 0.2], "speed": [0.25, 0.5], "up": 1.0, "fall": 0.25, "grow": 2.0, "fade": [Color(0.08, 0.07, 0.07, 0.0), Color(0.1, 0.09, 0.09, 0.75), Color(0.25, 0.24, 0.24, 0.35), Color(0.35, 0.35, 0.35, 0.0)]}
const FLAMES := {"count": 40, "life": 0.75, "size": [0.2, 0.42], "speed": [0.5, 1.05], "up": 1.0, "fall": 0.7, "grow": 0.25, "wide": 0.3, "boost": 1.35, "tall": 1.7, "fade": [Color(1, 0.62, 0.16, 0.0), Color(1, 0.46, 0.08, 0.8), Color(1, 0.17, 0.02, 0.75), Color(0.35, 0.04, 0.01, 0.0)]}
const BLACK := {"count": 8, "life": 1.6, "size": [0.2, 0.34], "speed": [0.45, 0.7], "up": 1.0, "fall": 0.2, "grow": 1.8, "wide": 0.25, "fade": [Color(0.05, 0.04, 0.04, 0.0), Color(0.07, 0.06, 0.06, 0.4), Color(0.2, 0.2, 0.2, 0.0)]}
const SCREEN := {"count": 20, "life": 3.6, "size": [0.45, 0.72], "speed": [0.03, 0.12], "up": 0.7, "fall": 0.05, "grow": 1.3, "wide": 0.42, "fade": [Color(0.42, 0.43, 0.40, 0.0), Color(0.46, 0.47, 0.44, 0.62), Color(0.40, 0.41, 0.39, 0.5), Color(0.35, 0.36, 0.34, 0.0)]}
const FUMES := {"count": 7, "life": 1.4, "size": [0.06, 0.14], "speed": [0.15, 0.35], "up": 1.0, "fall": 0.2, "grow": 1.7, "wide": 0.36, "boost": 1.3, "fade": [Color(0.6, 0.85, 0.2, 0.0), Color(0.6, 0.85, 0.2, 0.4), Color(0.5, 0.7, 0.2, 0.0)]}

static var _paints := {}
static var _quad: QuadMesh


static func paint(boost := 1.0, lumpy := 0.6, tall := 1.0) -> ShaderMaterial:
	var key := [boost, lumpy, tall]
	if not _paints.has(key):
		var made := ShaderMaterial.new()
		made.shader = preload("res://app/battle/show/sprite.gdshader")
		made.set_shader_parameter("grain", preload("res://land/grain.png"))
		made.set_shader_parameter("boost", boost)
		made.set_shader_parameter("lumpy", lumpy)
		made.set_shader_parameter("tall", tall)
		_paints[key] = made
	return _paints[key]


static func forget() -> void:
	_paints.clear()
	_quad = null


static func _make(how: Dictionary, colour: Color) -> CPUParticles3D:
	if _quad == null:
		_quad = QuadMesh.new()
	var made := CPUParticles3D.new()
	made.amount = how.count
	made.lifetime = how.life
	made.mesh = _quad
	var small: bool = how.size[1] < 0.13
	made.material_override = paint(how.get("boost", 1.0), 0.0 if small else 0.75, how.get("tall", 1.0))
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	made.direction = Vector3.UP
	made.spread = lerpf(100.0, 4.0, how.up)
	made.initial_velocity_min = how.speed[0]
	made.initial_velocity_max = how.speed[1]
	made.gravity = Vector3(0, how.fall, 0)
	made.scale_amount_min = how.size[0]
	made.scale_amount_max = how.size[1]
	made.angle_max = 360.0 if not how.has("tall") else 12.0
	made.particle_flag_align_y = false
	var curve := Curve.new()
	curve.max_value = 3.0
	curve.add_point(Vector2(0, 1.0 if how.grow < 1.0 else 0.6))
	curve.add_point(Vector2(1, how.grow))
	made.scale_amount_curve = curve
	var fade := Gradient.new()
	var steps: Array = how.fade
	fade.offsets = PackedFloat32Array(range(steps.size()).map(func(i: int) -> float: return i / float(steps.size() - 1)))
	fade.colors = PackedColorArray(steps)
	made.color_ramp = fade
	made.color = colour
	if how.has("wide"):
		made.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		made.emission_box_extents = Vector3(how.wide, 0.02, how.wide)
	return made


## Bursts once. `more` makes it bigger and wider.
static func burst(on: Node3D, at: Vector3, how: Dictionary, colour := Color.WHITE, more := 1.0) -> void:
	if Motion.off() or not on.is_inside_tree():
		return
	var made := _make(how, colour)
	made.one_shot = true
	made.explosiveness = 0.92
	made.position = at
	made.scale_amount_min *= more
	made.scale_amount_max *= more
	made.initial_velocity_min *= more
	made.initial_velocity_max *= more
	made.speed_scale = clampf(1.0 / maxf(Motion.time(1.0), 0.1), 0.5, 6.0)
	made.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	made.emission_sphere_radius = 0.05 * more
	made.emitting = true
	on.add_child(made)
	made.finished.connect(made.queue_free)


## Goes on until it's freed.
static func steady(on: Node3D, at: Vector3, how: Dictionary, colour := Color.WHITE) -> CPUParticles3D:
	var made := _make(how, colour)
	made.position = at
	made.preprocess = how.life
	made.lifetime_randomness = 0.3
	on.add_child(made)
	return made
