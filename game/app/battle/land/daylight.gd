class_name Daylight
extends Node3D
## The sun and the sky: late on a warm afternoon with a sea of mist far below, unless a biome says
## otherwise. The slab of land hangs in it. `Stand` has lamps of its own.
##
## In dark country there's a lamp as well, which shines from over the viewer's shoulder and falls on
## nothing but machines. So a black one can still be made out on black ground.
##
##     daylight.be(Biome.of("ash").get("sky", {}))

const USUAL := {
	"sun": Color("ffe2b0"), "energy": 1.75, "turned": Vector3(-44, -40, 0),
	"top": Color("6f94a8"), "horizon": Color("d9d2b0"), "below": Color("3f5a5c"), "ambient": 0.9, "exposure": 1.0, "saturation": 1.04, "lamp": 0.0,
}

var sun := DirectionalLight3D.new()
var lamp := DirectionalLight3D.new()
var air := WorldEnvironment.new()

var _paint := ProceduralSkyMaterial.new()


func _init() -> void:
	sun.shadow_enabled = true
	sun.shadow_blur = 1.2
	sun.shadow_opacity = 0.92
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 34.0
	sun.light_angular_distance = 0.6
	add_child(sun)
	lamp.light_cull_mask = Machine.LAMPLIT
	lamp.light_specular = 0.6
	lamp.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(lamp)
	var e := Environment.new()
	var sky := Sky.new()
	_paint.ground_curve = 0.12
	_paint.sun_angle_max = 20.0
	sky.sky_material = _paint
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_white = 5.0
	e.glow_enabled = true
	e.glow_intensity = 0.55
	e.glow_bloom = 0.02
	e.glow_hdr_threshold = 1.15
	e.adjustment_enabled = true
	e.adjustment_contrast = 1.02
	air.environment = e
	add_child(air)
	be({})


## Anything that's left out of `sky` is as usual.
func be(sky: Dictionary) -> void:
	var how := USUAL.merged(sky, true)
	sun.light_color = how.sun
	sun.light_energy = how.energy
	sun.rotation_degrees = how.turned
	lamp.light_color = (how.sun as Color).lerp(Color.WHITE, 0.6)
	lamp.light_energy = how.lamp
	lamp.visible = how.lamp > 0.0
	_paint.sky_top_color = how.top
	_paint.sky_horizon_color = how.horizon
	_paint.ground_horizon_color = how.horizon
	_paint.ground_bottom_color = how.below
	var e := air.environment
	e.ambient_light_energy = how.ambient
	e.tonemap_exposure = how.exposure
	e.adjustment_saturation = how.saturation


func _ready() -> void:
	_suit()
	if Picture.now != null:
		Picture.now.suited.connect(_suit)


func _suit() -> void:
	air.environment.glow_enabled = Picture.what("glow")


## Shadows only have to reach a little past whatever the viewer is looking at, `far` off and
## `round_by` round the compass.
func seen_from(far: float, round_by := 0.0) -> void:
	lamp.rotation = Vector3(-0.7, round_by + 0.7, 0)
	sun.directional_shadow_max_distance = far + 15.0
