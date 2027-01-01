class_name Weather
extends MultiMeshInstance3D
## What drifts about over a map: snow, sand, embers, rain. It's only for show, and there's none
## when nothing else on the screen is allowed to idle.
##
##     weather.kind = "snow"
##     weather.middle = field.looking_at

## How many specks, how they move in tiles a second, how far they sway, how wide and long they
## are, and their two colours. `boost` makes them glow.
const KINDS := {
	"snow": {"count": 420, "goes": Vector3(-0.35, -0.8, 0.2), "sways": 0.25, "size": Vector2(0.05, 0.05), "first": Color(1, 1, 1, 0.95), "other": Color(0.86, 0.93, 1, 0.75)},
	"sand": {"count": 260, "goes": Vector3(3.4, -0.12, 0.5), "sways": 0.12, "size": Vector2(0.018, 0.34), "first": Color(0.98, 0.86, 0.6, 0.34), "other": Color(0.9, 0.72, 0.46, 0.28)},
	"sandstorm": {"count": 1100, "goes": Vector3(-9.5, -0.2, 0.9), "sways": 0.2, "size": Vector2(0.03, 0.75), "first": Color(0.98, 0.84, 0.56, 0.55), "other": Color(0.86, 0.66, 0.4, 0.45)},
	"acid_rain": {"count": 760, "goes": Vector3(-0.8, -8.0, 0.3), "sways": 0.0, "size": Vector2(0.016, 0.34), "first": Color(0.74, 1, 0.24, 0.6), "other": Color(0.6, 0.86, 0.2, 0.42), "boost": 1.3},
	"cinders": {"count": 420, "goes": Vector3(0.3, -2.4, 0.2), "sways": 0.35, "size": Vector2(0.05, 0.07), "first": Color(1, 0.55, 0.16, 0.95), "other": Color(1, 0.28, 0.08, 0.9), "boost": 2.8},
	"embers": {"count": 170, "goes": Vector3(0.22, 0.55, 0.1), "sways": 0.3, "size": Vector2(0.035, 0.035), "first": Color(1, 0.6, 0.2, 0.95), "other": Color(1, 0.32, 0.1, 0.85), "boost": 2.4},
	"rain": {"count": 460, "goes": Vector3(-1.5, -9.0, 0.5), "sways": 0.0, "size": Vector2(0.012, 0.3), "first": Color(0.78, 0.84, 1, 0.4), "other": Color(0.7, 0.76, 0.95, 0.28)},
	"spores": {"count": 150, "goes": Vector3(0.12, 0.16, 0.05), "sways": 0.4, "size": Vector2(0.04, 0.04), "first": Color(0.76, 1, 0.42, 0.8), "other": Color(0.8, 0.56, 1, 0.7), "boost": 1.5},
	"dust": {"count": 130, "goes": Vector3(0.08, 0.06, 0.05), "sways": 0.3, "size": Vector2(0.025, 0.025), "first": Color(0.6, 0.98, 0.95, 0.75), "other": Color(0.75, 0.7, 1, 0.5), "boost": 1.4},
	"sparks": {"count": 90, "goes": Vector3(0.3, -1.5, 0.1), "sways": 0.1, "size": Vector2(0.016, 0.1), "first": Color(1, 0.86, 0.5, 0.95), "other": Color(1, 0.55, 0.2, 0.9), "boost": 2.6},
	# What flies about inside the storm that comes up the strip: see `CloudWall`. All of it is going the mech's way.
	"wall_pollen": {"count": 500, "goes": Vector3(1.6, 0.06, 0.4), "sways": 0.4, "size": Vector2(0.06, 0.06), "first": Color(1, 0.95, 0.45, 0.95), "other": Color(0.82, 1, 0.45, 0.85)},
	"wall_sand": {"count": 900, "goes": Vector3(6.0, -0.2, 0.8), "sways": 0.2, "size": Vector2(0.03, 0.6), "first": Color(1, 0.85, 0.55, 0.7), "other": Color(0.9, 0.66, 0.38, 0.6)},
	"wall_rain": {"count": 900, "goes": Vector3(3.0, -7.0, 0.3), "sways": 0.0, "size": Vector2(0.016, 0.36), "first": Color(0.86, 0.92, 1, 0.65), "other": Color(0.7, 0.8, 0.95, 0.5)},
	"wall_snow": {"count": 900, "goes": Vector3(3.6, -0.8, 0.6), "sways": 0.25, "size": Vector2(0.065, 0.065), "first": Color(1, 1, 1, 0.95), "other": Color(0.8, 0.9, 1, 0.85)},
	"wall_smog": {"count": 400, "goes": Vector3(1.0, 0.16, 0.3), "sways": 0.3, "size": Vector2(0.08, 0.08), "first": Color(0.18, 0.16, 0.1, 0.75), "other": Color(0.4, 0.33, 0.18, 0.65)},
	"wall_acid": {"count": 900, "goes": Vector3(1.5, -7.0, 0.3), "sways": 0.0, "size": Vector2(0.018, 0.36), "first": Color(0.8, 1, 0.25, 0.85), "other": Color(0.6, 0.86, 0.2, 0.7), "boost": 1.4},
	"wall_grit": {"count": 700, "goes": Vector3(3.0, -1.4, 0.5), "sways": 0.1, "size": Vector2(0.065, 0.065), "first": Color(0.56, 0.47, 0.38, 0.95), "other": Color(0.24, 0.22, 0.26, 0.95)},
	"wall_cinders": {"count": 500, "goes": Vector3(2.2, -1.2, 0.4), "sways": 0.35, "size": Vector2(0.055, 0.075), "first": Color(1, 0.55, 0.16, 0.95), "other": Color(1, 0.28, 0.08, 0.9), "boost": 2.8},
	"wall_sparks": {"count": 350, "goes": Vector3(2.0, -1.5, 0.3), "sways": 0.1, "size": Vector2(0.018, 0.14), "first": Color(1, 0.86, 0.5, 0.95), "other": Color(1, 0.55, 0.2, 0.9), "boost": 2.6},
}

var kind := "":
	set(value):
		kind = value if KINDS.has(value) else ""
		_fill()
## The place that the specks are round.
var middle := Vector3.ZERO:
	set(value):
		middle = value
		_paint.set_shader_parameter("middle", value)

## How big that place is.
var box := Vector3(22, 7, 18):
	set(value):
		box = value
		_paint.set_shader_parameter("box", value)
## How much of the usual number to show.
var share := 1.0:
	set(value):
		share = value
		_thin_out()

var _paint := ShaderMaterial.new()


func _init() -> void:
	_paint.shader = preload("res://app/battle/land/weather.gdshader")
	material_override = _paint
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# They're never where the mesh says they are.
	custom_aabb = AABB(Vector3(-200, -50, -200), Vector3(400, 100, 400))


func _ready() -> void:
	if Picture.now != null:
		Picture.now.suited.connect(_thin_out)


func _process(_delta: float) -> void:
	visible = kind != "" and Motion.idles()


func _fill() -> void:
	multimesh = null
	if kind == "":
		return
	var how: Dictionary = KINDS[kind]
	for name: String in ["goes", "sways", "size", "first", "other"]:
		_paint.set_shader_parameter(name, how[name])
	_paint.set_shader_parameter("boost", how.get("boost", 1.0))
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = QuadMesh.new()
	many.instance_count = how.count
	var luck := RandomNumberGenerator.new()
	luck.seed = 11
	for i: int in how.count:
		many.set_instance_transform(i, Transform3D.IDENTITY)
		many.set_instance_custom_data(i, Color(luck.randf(), luck.randf(), luck.randf(), luck.randf()))
	multimesh = many
	_thin_out()


func _thin_out() -> void:
	if multimesh != null:
		multimesh.visible_instance_count = ceili(multimesh.instance_count * float(Picture.what("grass")) * share)
