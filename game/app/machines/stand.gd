class_name Stand
extends Control
## Something in 3D on a screen that's otherwise flat: the mech in the garage, a weapon in
## pieces, or a component for an icon. It has lamps of its own, and a clear background.
##
##     var stand := Stand.new()
##     stand.put(machine)
##     stand.frame(machine.box)              ## fits it in
##     stand.spot(machine.muzzle("left"))    ## where that is, in this control's pixels

## The viewer looks from the front right, and a little above.
const FROM := Vector3(1.0, 0.78, 1.0)

var camera := Camera3D.new()
## What's shown goes on here, and turns with it.
var table := Node3D.new()
## Whether dragging across it turns the table.
var turns := false
## Whether nothing in it moves, so that it's drawn only a few times and then kept. Set it before
## it's shown.
var still := false

var _inside := SubViewport.new()
var _glass := TextureRect.new()
var _box := AABB(Vector3(-0.5, 0, -0.5), Vector3.ONE)
var _margin := 1.08
var _to_draw := 0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_inside.own_world_3d = true
	_inside.transparent_bg = true
	_inside.msaa_3d = Viewport.MSAA_4X
	_inside.handle_input_locally = false
	_inside.gui_disable_input = true
	_inside.size = Vector2i(64, 64)
	add_child(_inside)
	light(_inside)
	_inside.add_child(table)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.near = 0.05
	camera.far = 40.0
	_inside.add_child(camera)
	_glass.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_glass.set_anchors_preset(Control.PRESET_FULL_RECT)
	_glass.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_glass.stretch_mode = TextureRect.STRETCH_SCALE
	add_child(_glass)
	resized.connect(_fit)


func _ready() -> void:
	_glass.texture = _inside.get_texture()
	get_tree().root.size_changed.connect(_fit)
	_fit()


## A warm lamp from the front, a cold one from behind, and a soft sky.
static func light(world: Node) -> void:
	var air := WorldEnvironment.new()
	var e := Environment.new()
	var sky := Sky.new()
	var paint := ProceduralSkyMaterial.new()
	paint.sky_top_color = Color("aeb7b4")
	paint.sky_horizon_color = Color("8b8d80")
	paint.ground_horizon_color = Color("5c5a4c")
	paint.ground_bottom_color = Color("35342c")
	sky.sky_material = paint
	sky.radiance_size = Sky.RADIANCE_SIZE_64
	e.background_mode = Environment.BG_CLEAR_COLOR
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.85
	if Picture.plain():
		Daylight.soften(e, paint, 0.85)
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_exposure = 1.05
	e.tonemap_white = 5.0
	air.environment = e
	world.add_child(air)
	for each: Array in [[Vector3(-42, 12, 0), Color("ffe9c8"), 2.3], [Vector3(-24, -168, 0), Color("a9cfe0"), 1.5]]:
		var lamp := DirectionalLight3D.new()
		lamp.rotation_degrees = each[0]
		lamp.light_color = each[1]
		lamp.shadow_enabled = each[2] > 2.0
		lamp.light_energy = each[2] * (Daylight.shine(paint.sky_top_color) if lamp.shadow_enabled else 1.0)
		lamp.directional_shadow_max_distance = 12.0
		lamp.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		lamp.shadow_blur = 1.5
		world.add_child(lamp)


func put(what: Node3D) -> void:
	table.add_child(what)


func clear() -> void:
	for child in table.get_children():
		table.remove_child(child)
		child.queue_free()


## Turns the view so that all of a box shows, whichever way the table is turned if it `turns`.
func frame(box: AABB, margin := 1.08) -> void:
	_box = box
	_margin = margin
	_fit()


func _fit() -> void:
	if size.x < 1 or size.y < 1:
		return
	# As many real pixels as it covers, however large the window is.
	var scaled := get_viewport_transform().get_scale().x if is_inside_tree() else 1.0
	_inside.size = Vector2i((size * clampf(scaled, 0.5, 4.0)).ceil())
	_to_draw = 3      # The camera takes a frame to get where it's put.
	var out := FROM.normalized()
	camera.basis = Basis.looking_at(-out, Vector3.UP)
	var middle := _box.get_center()
	var lo := Vector2(INF, INF)
	var hi := -lo
	for i in 8:
		var corner := _box.get_endpoint(i) - middle
		for turned: float in ([0.0, 0.8, 1.6, 2.4] if turns else [0.0]):
			var seen := camera.basis.inverse() * corner.rotated(Vector3.UP, turned)
			lo = lo.min(Vector2(seen.x, seen.y))
			hi = hi.max(Vector2(seen.x, seen.y))
	var shown := hi - lo
	camera.size = maxf(maxf(shown.y, shown.x * size.y / size.x) * _margin, 0.01)
	var shift := (lo + hi) / 2
	camera.position = middle + out * 12.0 + camera.basis.x * shift.x + camera.basis.y * shift.y


func _process(_delta: float) -> void:
	if still and _to_draw > 0:
		_to_draw -= 1
		_inside.render_target_update_mode = SubViewport.UPDATE_ONCE


## Where a place in the world of the stand is, in this control's pixels. It works before
## anything has been drawn.
func spot(point: Vector3) -> Vector2:
	var seen := camera.transform.affine_inverse() * point
	var per := size.y / camera.size
	return size / 2 + Vector2(seen.x, -seen.y) * per


## The area on screen that a box covers.
func area_of(box: AABB) -> Rect2:
	var made := Rect2(spot(box.position), Vector2.ZERO)
	for i in 8:
		made = made.expand(spot(box.get_endpoint(i)))
	return made


func _gui_input(event: InputEvent) -> void:
	if turns and event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		table.rotate_y(event.relative.x * 0.012)
		accept_event()
