class_name Piano
extends Node3D
## An upright piano, made of boxes, that comes down out of the sky and doesn't survive it.
## Its keys are towards +z, and it stands on the middle of wherever it's put.
##
##     var piano := Piano.new()
##     piano.stage(0.3)      ## how it looks this many seconds after being let go

## Seconds from being let go to landing, and from being let go to the last of it going.
const FALLS := 0.65
const LASTS := 2.3
## How high up it's let go.
const HIGH := 3.8
## What brings the bits down again.
const PULL := 9.0
## Seconds the bits take to shrink away at the end.
const GOES := 0.4
## A bit bigger than a real one would be beside a machine this size. It's the star.
const SIZE := 1.2

const WHITE_KEYS := 14
const KEY_STEP := 0.047

var _all := Node3D.new()      ## The whole of it, while it's still whole.
var _bits: Array[Dictionary] = []
var _shadow := MeshInstance3D.new()
var _shade := StandardMaterial3D.new()
var _luck := RandomNumberGenerator.new()


func _init() -> void:
	_luck.randomize()
	scale = Vector3.ONE * SIZE
	add_child(_all)
	_build()
	var disc := CylinderMesh.new()
	disc.top_radius = 0.4
	disc.bottom_radius = 0.4
	disc.height = 0.002
	_shade.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_shade.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_shadow.mesh = disc
	_shadow.material_override = _shade
	_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_shadow.position.y = 0.02
	add_child(_shadow)


func stage(seconds: float) -> void:
	var down := clampf(seconds / FALLS, 0.0, 1.0)
	# The shadow is how anybody underneath would know.
	_shadow.visible = seconds < FALLS
	_shadow.scale = Vector3.ONE * lerpf(0.3, 1.0, down)
	_shade.albedo_color = Color(0, 0, 0, lerpf(0.15, 0.55, down))
	if seconds < FALLS:
		# Upright, until it lands.
		_all.position.y = HIGH * (1.0 - down * down)
		_all.rotation.z = sin(seconds * 14.0) * 0.06 * (1.0 - down)
		return
	_all.position.y = 0.0
	_all.rotation.z = 0.0
	var left := clampf((LASTS - seconds) / GOES, 0.0, 1.0)
	for bit in _bits:
		var since := minf(seconds - FALLS, bit.lands)
		var node: Node3D = bit.node
		node.position = bit.home + bit.throw * since + Vector3(0, -0.5 * PULL * since * since, 0)
		node.rotation = bit.lies * (since / bit.lands)
		node.scale = Vector3.ONE * maxf(left, 0.001)


func _build() -> void:
	# The case, in planks, so that there's something to fly apart.
	for i in 4:
		_bit(Vector3(0.186, 0.62, 0.16), Vector3(-0.279 + i * 0.186, 0.37, -0.05), "wood_dark")
	for side: float in [-1.0, 1.0]:
		_bit(Vector3(0.33, 0.19, 0.02), Vector3(side * 0.167, 0.55, 0.04), "wood")
		_bit(Vector3(0.4, 0.045, 0.24), Vector3(side * 0.2, 0.70, -0.04), "wood")
		_bit(Vector3(0.035, 0.1, 0.17), Vector3(side * 0.355, 0.39, 0.105), "wood")
		_bit(Vector3(0.06, 0.3, 0.06), Vector3(side * 0.33, 0.18, 0.15), "wood")
		_bit(Vector3(0.37, 0.1, 0.18), Vector3(side * 0.186, 0.06, -0.04), "wood_dark")
		_bit(Vector3(0.045, 0.02, 0.06), Vector3(side * 0.045, 0.03, 0.07), "brass")
	for i in 3:
		_bit(Vector3(0.247, 0.06, 0.16), Vector3(-0.247 + i * 0.247, 0.35, 0.1), "wood_dark")
	# The music that was on it.
	_bit(Vector3(0.17, 0.12, 0.008), Vector3(0, 0.54, 0.056), "cream", true)
	var first := -KEY_STEP * (WHITE_KEYS - 1) / 2.0
	for i in WHITE_KEYS:
		var x := first + i * KEY_STEP
		_bit(Vector3(0.043, 0.022, 0.11), Vector3(x, 0.39, 0.13), "white", true)
		# Black ones go in twos and threes.
		if i % 7 in [0, 1, 3, 4, 5] and i < WHITE_KEYS - 1:
			_bit(Vector3(0.027, 0.024, 0.068), Vector3(x + KEY_STEP / 2, 0.41, 0.108), "black", true)


## One piece of it, and where it'll end up. Light ones go further.
func _bit(size: Vector3, home: Vector3, paint: String, light := false) -> void:
	var node := _block(size, paint)
	node.position = home
	_all.add_child(node)
	var throw := Vector3(home.x * 3.2 + _luck.randf_range(-0.4, 0.4), _luck.randf_range(0.6, 1.8), home.z * 2.5 + _luck.randf_range(-0.5, 0.8))
	if light:
		throw = Vector3(throw.x * 1.4, _luck.randf_range(1.8, 3.4), throw.z + _luck.randf_range(-0.4, 0.8))
	# It comes to rest on its flattest side.
	var lies := Vector3(0, _luck.randf_range(-1.2, 1.2), 0)
	var thin := minf(size.x, minf(size.y, size.z))
	var over := PI / 2 * (1.0 if _luck.randf() < 0.5 else -1.0)
	if thin == size.z:
		lies.x = over
	elif thin == size.x:
		lies.z = over
	if light:
		lies.x += TAU
	var rest := thin / 2
	var lands := (throw.y + sqrt(throw.y * throw.y + 2.0 * PULL * maxf(home.y - rest, 0.0))) / PULL
	_bits.append({"node": node, "home": home, "throw": throw, "lies": lies, "lands": maxf(lands, 0.05)})


## A box that the models' own paints will go on: see `machine.gdshader`.
static func _block(size: Vector3, paint: String) -> MeshInstance3D:
	var box := BoxMesh.new()
	box.size = size
	var arrays := box.get_mesh_arrays()
	var shades := PackedColorArray()
	shades.resize(arrays[Mesh.ARRAY_VERTEX].size())
	shades.fill(Color(1, 0, 0.5))
	arrays[Mesh.ARRAY_COLOR] = shades
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var made := MeshInstance3D.new()
	made.mesh = mesh
	made.material_override = Paints.of(paint)
	return made
