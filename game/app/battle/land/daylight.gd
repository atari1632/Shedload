class_name Daylight
extends Node3D
## The sun and the sky of chapter 1: late on a warm afternoon, with a sea of mist far below. The
## slab of land hangs in it, and `Studio` has lamps of its own.

var sun := DirectionalLight3D.new()
var air := WorldEnvironment.new()


func _init() -> void:
	sun.light_color = Color("ffe2b0")
	sun.light_energy = 1.75
	sun.rotation_degrees = Vector3(-44, -40, 0)
	sun.shadow_enabled = true
	sun.shadow_blur = 1.2
	sun.shadow_opacity = 0.92
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 34.0
	sun.light_angular_distance = 0.6
	add_child(sun)
	var e := Environment.new()
	var sky := Sky.new()
	var paint := ProceduralSkyMaterial.new()
	paint.sky_top_color = Color("6f94a8")
	paint.sky_horizon_color = Color("d9d2b0")
	paint.ground_horizon_color = Color("d9d2b0")
	paint.ground_bottom_color = Color("3f5a5c")
	paint.ground_curve = 0.12
	paint.sun_angle_max = 20.0
	sky.sky_material = paint
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.9
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_exposure = 1.0
	e.tonemap_white = 5.0
	e.glow_enabled = true
	e.glow_intensity = 0.55
	e.glow_bloom = 0.02
	e.glow_hdr_threshold = 1.15
	e.adjustment_enabled = true
	e.adjustment_saturation = 1.04
	e.adjustment_contrast = 1.02
	air.environment = e
	add_child(air)


func _ready() -> void:
	_suit()
	if Picture.now != null:
		Picture.now.suited.connect(_suit)


func _suit() -> void:
	air.environment.glow_enabled = Picture.what("glow")


## Shadows only have to reach a little past whatever the viewer is looking at, `far` off.
func seen_from(far: float) -> void:
	sun.directional_shadow_max_distance = far + 15.0
