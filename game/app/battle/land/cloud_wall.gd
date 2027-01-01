class_name CloudWall
extends Node3D
## The storm coming up the strip: a bank of soft cloud whose front is where the rules have it,
## with whatever it carries flying about inside. Each biome has its own: see `Biome`.
##
##     wall.build(field)            ## a new map
##     wall.come_to(view.cloud)     ## as the rules have it now

## How many puffs, and how far back from the front they go, in tiles.
const PUFFS := 360
const DEEPEST := 12.0
## Where it hangs, just off the strip, on the turn before it arrives.
const GATHERING := -0.4
## Where it is when there's none.
const NOWHERE := -100.0

## Where its front is, in tiles from the near end of the strip.
var edge := NOWHERE:
	set(value):
		edge = value
		_place()

var _field: Field
var _puffs := MultiMeshInstance3D.new()
var _specks := Weather.new()
var _paint := ShaderMaterial.new()
var _going: Tween
var _flashes := false
var _flash := 0.0
var _until := 3.0


func _init() -> void:
	_paint.shader = preload("res://app/battle/land/cloud_wall.gdshader")
	_paint.set_shader_parameter("grain", preload("res://land/grain.png"))
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = QuadMesh.new()
	many.instance_count = PUFFS
	var luck := RandomNumberGenerator.new()
	luck.seed = 23
	for i in PUFFS:
		many.set_instance_transform(i, Transform3D.IDENTITY)
		many.set_instance_custom_data(i, Color(luck.randf(), luck.randf(), luck.randf(), luck.randf()))
	_puffs.multimesh = many
	_puffs.material_override = _paint
	_puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# The puffs are never where the mesh says they are.
	_puffs.custom_aabb = AABB(Vector3(-200, -50, -200), Vector3(400, 100, 400))
	add_child(_puffs)
	add_child(_specks)
	visible = false


func build(field: Field) -> void:
	_field = field
	var look: Dictionary = Biome.of(field.biome).cloud
	_paint.set_shader_parameter("first", look.first)
	_paint.set_shader_parameter("other", look.other)
	_paint.set_shader_parameter("deep", float(field.size_in_tiles.y))
	_specks.kind = look.specks
	_specks.share = 0.45
	_flashes = look.get("flashes", false)
	_stop()
	edge = NOWHERE


## Goes to where the rules have it. It rolls forward, and anything else happens at once.
func come_to(cloud: Dictionary) -> void:
	var to: float = cloud.front if cloud.front > 0 else (GATHERING if cloud.next > 0 else NOWHERE)
	if is_equal_approx(to, edge):
		return
	_stop()
	if Motion.off() or edge <= NOWHERE or to < edge or not is_inside_tree():
		edge = to
		return
	_going = create_tween().set_trans(Tween.TRANS_SINE)
	_going.tween_property(self, "edge", to, Motion.time(0.9))


func _stop() -> void:
	if _going != null:
		_going.kill()
		_going = null


func _place() -> void:
	visible = edge > NOWHERE and _field != null
	if not visible:
		return
	var span := clampf(edge + 2.5, 2.5, DEEPEST)
	var deep := float(_field.size_in_tiles.y)
	_paint.set_shader_parameter("front", edge)
	_paint.set_shader_parameter("span", span)
	_specks.box = Vector3(span, 3.0, deep + 2.0)
	_specks.middle = Vector3(edge - span / 2.0, 0.36, deep / 2.0)


func _process(delta: float) -> void:
	if not visible:
		return
	_paint.set_shader_parameter("lively", 1.0 if Motion.idles() else 0.0)
	# Whatever's inside, the mech can still be seen.
	var mech: Node3D = _field.units.get(0)
	_paint.set_shader_parameter("clear_at", mech.position if is_instance_valid(mech) else Vector3(-100, 0, -100))
	if _flashes and Motion.idles():
		_until -= delta
		if _until <= 0.0:
			_flash = 1.0
			_until = randf_range(2.0, 6.0)
	_flash = maxf(_flash - delta * 4.0, 0.0)
	_paint.set_shader_parameter("flash", _flash)
	# The smallest pictures have fewer, but there's no leaving it out: it has to be seen.
	_puffs.multimesh.visible_instance_count = ceili(PUFFS * clampf(float(Picture.what("grass")), 0.5, 1.0))
