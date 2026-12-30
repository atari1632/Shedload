class_name Models
extends RefCounted
## What every machine looks like until it has a picture: boxes, measured from the middle
## of its tile. In a block, x is forwards and y is to its right, both in tiles. z is up,
## in pixels.

const PAINT := Color("e0a53a")
const METAL := Color("868d86")
const DARK := Color("3b403c")
const GLASS := Color("8fe6e6")
const RUST := Color("a8502f")
const RUST_DARK := Color("6d3a2a")
const EYE := Color("ff5a3c")
const STONE := Color("8c8a7c")
const SHIELD := Color("7d99a6")
const DEAD := Color("2c2d2a")


class Block:
	var lo: Vector3
	var hi: Vector3
	var colour: Color

	func _init(a: Vector3, b: Vector3, c: Color) -> void:
		lo = Vector3(minf(a.x, b.x), minf(a.y, b.y), minf(a.z, b.z))
		hi = Vector3(maxf(a.x, b.x), maxf(a.y, b.y), maxf(a.z, b.z))
		colour = c

	## The same block on a machine that faces this way.
	func turned(way: int) -> Block:
		return Block.new(_turn(lo, way), _turn(hi, way), colour)

	static func _turn(p: Vector3, way: int) -> Vector3:
		match posmod(way, 4):
			1: return Vector3(-p.y, p.x, p.z)
			2: return Vector3(-p.x, -p.y, p.z)
			3: return Vector3(p.y, -p.x, p.z)
		return p


## front and back, left and right, bottom and top.
static func _add(to: Array[Block], f: Vector2, r: Vector2, z: Vector2, colour: Color) -> void:
	to.append(Block.new(Vector3(f.x, r.x, z.x), Vector3(f.y, r.y, z.y), colour))


## The same on both sides.
static func _pair(to: Array[Block], f: Vector2, r: Vector2, z: Vector2, colour: Color) -> void:
	_add(to, f, r, z, colour)
	_add(to, f, -r, z, colour)


## A unit from the rules' view of it.
static func of(unit: Dictionary) -> Array[Block]:
	if unit.get("hidden", false):
		return mound()
	return foe(unit.kind) if unit.rig.is_empty() else mech(unit.rig, unit.armour, PAINT if unit.id == 0 else RUST)


## Where somebody has dug themselves in.
static func mound() -> Array[Block]:
	var all: Array[Block] = []
	_add(all, Vector2(-0.3, 0.3), Vector2(-0.3, 0.3), Vector2(0, 3), Color("5b4630"))
	_add(all, Vector2(-0.2, 0.2), Vector2(-0.2, 0.2), Vector2(3, 7), Color("6d5539"))
	_add(all, Vector2(-0.08, 0.1), Vector2(-0.1, 0.08), Vector2(7, 10), Color("7c6242"))
	return all


static func mech(rig: Dictionary, armour: Dictionary, paint: Color) -> Array[Block]:
	var all: Array[Block] = []
	var base := _chassis(all, rig.chassis.drive, paint if armour.chassis > 0 else DEAD)
	var half := _body(all, rig.body.id, base, paint)
	for side in 2:
		var part: String = ["left", "right"][side]
		var weapon: Dictionary = rig[part]
		_arm(all, "" if weapon.is_empty() else weapon.id, -1.0 if side == 0 else 1.0, half, base, paint, armour[part] > 0)
	return all


## Gives the height of what sits on it.
static func _chassis(to: Array[Block], drive: String, paint: Color) -> float:
	match drive:
		"wheels":
			for f: float in [-0.27, 0.0, 0.27]:
				_pair(to, Vector2(f - 0.1, f + 0.1), Vector2(0.2, 0.34), Vector2(0, 11), DARK)
			_add(to, Vector2(-0.38, 0.38), Vector2(-0.2, 0.2), Vector2(5, 14), paint.darkened(0.25))
			return 14
		"tracks":
			_pair(to, Vector2(-0.42, 0.42), Vector2(0.18, 0.38), Vector2(0, 12), DARK)
			_pair(to, Vector2(-0.36, 0.36), Vector2(0.18, 0.38), Vector2(12, 15), paint.darkened(0.25))
			_add(to, Vector2(-0.36, 0.36), Vector2(-0.18, 0.18), Vector2(4, 16), METAL.darkened(0.3))
			return 16
	_pair(to, Vector2(-0.12, 0.2), Vector2(0.1, 0.27), Vector2(0, 4), DARK)
	_pair(to, Vector2(-0.07, 0.04), Vector2(0.13, 0.24), Vector2(4, 14), METAL)
	_pair(to, Vector2(-0.09, 0.12), Vector2(0.12, 0.25), Vector2(14, 21), paint.darkened(0.25))
	_add(to, Vector2(-0.12, 0.12), Vector2(-0.12, 0.12), Vector2(17, 25), METAL.darkened(0.3))
	return 25


## Gives half its width, where the arms go.
static func _body(to: Array[Block], id: String, z: float, paint: Color) -> float:
	match id:
		"scout":
			_add(to, Vector2(-0.18, 0.18), Vector2(-0.16, 0.16), Vector2(z, z + 15), paint)
			_add(to, Vector2(0.18, 0.2), Vector2(-0.11, 0.11), Vector2(z + 6, z + 12), GLASS)
			_add(to, Vector2(-0.15, -0.11), Vector2(0.08, 0.12), Vector2(z + 15, z + 27), METAL)
			return 0.16
		"bulwark":
			_add(to, Vector2(-0.26, 0.24), Vector2(-0.23, 0.23), Vector2(z, z + 20), paint)
			_add(to, Vector2(0.24, 0.31), Vector2(-0.25, 0.25), Vector2(z + 1, z + 17), METAL)
			_add(to, Vector2(0.31, 0.32), Vector2(-0.13, 0.13), Vector2(z + 10, z + 14), GLASS)
			_add(to, Vector2(-0.16, 0.04), Vector2(-0.1, 0.1), Vector2(z + 20, z + 24), METAL)
			return 0.23
	_add(to, Vector2(-0.22, 0.18), Vector2(-0.19, 0.19), Vector2(z, z + 16), paint)
	_add(to, Vector2(0.18, 0.26), Vector2(-0.14, 0.14), Vector2(z + 1, z + 11), paint.darkened(0.12))
	_add(to, Vector2(0.26, 0.27), Vector2(-0.1, 0.1), Vector2(z + 5, z + 9), GLASS)
	_add(to, Vector2(-0.32, -0.22), Vector2(-0.16, 0.16), Vector2(z + 3, z + 20), METAL)
	return 0.19


static func _arm(to: Array[Block], id: String, side: float, half: float, base: float, paint: Color, works: bool) -> void:
	var z := base + 5
	var from := half * side
	var inner := (half + 0.05) * side
	var outer := (half + 0.17) * side
	var mid := (half + 0.11) * side
	_add(to, Vector2(-0.06, 0.06), Vector2(from, inner), Vector2(z + 2, z + 8), METAL if works else DEAD)
	if id == "" or not works:
		_add(to, Vector2(-0.07, 0.09), Vector2(inner, outer), Vector2(z, z + 8), DEAD if id != "" else METAL)
		return
	var thin := Vector2(mid - 0.025, mid + 0.025)
	var wide := Vector2(inner, outer)
	match id:
		"chainsaw":
			_add(to, Vector2(-0.1, 0.14), wide, Vector2(z, z + 9), Color("c4482d"))
			_add(to, Vector2(0.14, 0.5), thin, Vector2(z + 1, z + 7), Color("d8dcd4"))
		"scattergun":
			_add(to, Vector2(-0.12, 0.08), wide, Vector2(z, z + 10), Color("70543a"))
			_add(to, Vector2(0.08, 0.36), Vector2(mid - 0.045, mid + 0.045), Vector2(z + 1, z + 9), METAL)
		"laser":
			_add(to, Vector2(-0.14, 0.18), wide, Vector2(z, z + 9), Color("dfe3da"))
			_add(to, Vector2(0.18, 0.42), thin, Vector2(z + 3, z + 7), METAL)
			_add(to, Vector2(0.42, 0.46), Vector2(mid - 0.04, mid + 0.04), Vector2(z + 2, z + 8), EYE)
		"autocannon":
			_add(to, Vector2(-0.14, 0.12), wide, Vector2(z, z + 8), METAL)
			_add(to, Vector2(-0.12, 0.02), wide, Vector2(z + 8, z + 14), paint.darkened(0.3))
			_add(to, Vector2(0.12, 0.5), thin, Vector2(z + 3, z + 7), DARK)
		"mortar":
			_add(to, Vector2(-0.1, 0.12), wide, Vector2(z - 2, z + 6), METAL)
			_add(to, Vector2(-0.05, 0.09), Vector2(mid - 0.06, mid + 0.06), Vector2(z + 6, z + 24), Color("5d6b4c"))
		"harpoon":
			_add(to, Vector2(-0.12, 0.22), wide, Vector2(z, z + 8), Color("4f7180"))
			_add(to, Vector2(0.22, 0.48), thin, Vector2(z + 3, z + 6), Color("e6e8e0"))
		_:
			_add(to, Vector2(-0.1, 0.3), wide, Vector2(z, z + 8), METAL)


static func foe(kind: String) -> Array[Block]:
	var all: Array[Block] = []
	match kind:
		"decoy":
			# Cardboard, and the paint hasn't dried.
			_pair(all, Vector2(-0.05, 0.05), Vector2(0.08, 0.2), Vector2(0, 16), Color("a9824f"))
			_add(all, Vector2(-0.06, 0.06), Vector2(-0.24, 0.24), Vector2(16, 36), Color("c49a5f"))
			_add(all, Vector2(0.06, 0.08), Vector2(-0.14, 0.14), Vector2(26, 31), PAINT)
			_pair(all, Vector2(-0.05, 0.26), Vector2(0.24, 0.32), Vector2(20, 26), Color("8f6d40"))
			_add(all, Vector2(-0.03, 0.03), Vector2(-0.04, 0.04), Vector2(36, 42), GLASS)
		"sentry_gun":
			_add(all, Vector2(-0.27, 0.27), Vector2(-0.27, 0.27), Vector2(0, 8), STONE)
			_add(all, Vector2(-0.1, 0.1), Vector2(-0.1, 0.1), Vector2(8, 14), DARK)
			_add(all, Vector2(-0.18, 0.18), Vector2(-0.18, 0.18), Vector2(14, 25), RUST)
			_add(all, Vector2(-0.07, 0.07), Vector2(-0.07, 0.07), Vector2(25, 28), EYE)
			_add(all, Vector2(0.18, 0.44), Vector2(-0.04, 0.04), Vector2(17, 21), DARK)
			_add(all, Vector2(-0.44, -0.18), Vector2(-0.04, 0.04), Vector2(17, 21), DARK)
			_pair(all, Vector2(-0.04, 0.04), Vector2(0.18, 0.44), Vector2(17, 21), DARK)
		"mine_crab":
			for f: float in [-0.25, 0.25]:
				_pair(all, Vector2(f - 0.05, f + 0.05), Vector2(0.2, 0.32), Vector2(0, 8), DARK)
			_add(all, Vector2(-0.2, 0.2), Vector2(-0.2, 0.2), Vector2(4, 12), RUST_DARK)
			_add(all, Vector2(-0.08, 0.08), Vector2(-0.08, 0.08), Vector2(12, 17), EYE)
		"husk_walker":
			_pair(all, Vector2(-0.08, 0.1), Vector2(0.06, 0.18), Vector2(0, 14), DARK)
			_add(all, Vector2(-0.18, 0.12), Vector2(-0.19, 0.19), Vector2(14, 30), RUST)
			_add(all, Vector2(0.12, 0.2), Vector2(-0.08, 0.08), Vector2(22, 29), RUST_DARK)
			_add(all, Vector2(0.2, 0.21), Vector2(-0.05, 0.05), Vector2(24, 27), EYE)
			_pair(all, Vector2(-0.05, 0.34), Vector2(0.19, 0.28), Vector2(15, 20), METAL)
		"gun_hound":
			for f: float in [-0.24, 0.18]:
				_pair(all, Vector2(f - 0.05, f + 0.05), Vector2(0.1, 0.2), Vector2(0, 13), DARK)
			_add(all, Vector2(-0.34, 0.26), Vector2(-0.12, 0.12), Vector2(11, 21), RUST)
			_add(all, Vector2(0.26, 0.4), Vector2(-0.08, 0.08), Vector2(16, 24), RUST_DARK)
			_add(all, Vector2(0.4, 0.42), Vector2(-0.05, 0.05), Vector2(19, 22), EYE)
			_add(all, Vector2(-0.16, 0.06), Vector2(-0.07, 0.07), Vector2(21, 26), METAL)
			_add(all, Vector2(0.06, 0.34), Vector2(-0.035, 0.035), Vector2(25, 28), DARK)
		"mortar_cart":
			for f: float in [-0.2, 0.2]:
				_pair(all, Vector2(f - 0.1, f + 0.1), Vector2(0.18, 0.3), Vector2(0, 10), DARK)
			_add(all, Vector2(-0.32, 0.32), Vector2(-0.18, 0.18), Vector2(5, 13), RUST_DARK)
			_add(all, Vector2(-0.1, 0.12), Vector2(-0.11, 0.11), Vector2(13, 34), RUST)
			_add(all, Vector2(-0.05, 0.07), Vector2(-0.06, 0.06), Vector2(34, 35), DEAD)
			_add(all, Vector2(0.24, 0.3), Vector2(-0.05, 0.05), Vector2(13, 17), EYE)
		"shield_hauler":
			_pair(all, Vector2(-0.38, 0.24), Vector2(0.16, 0.32), Vector2(0, 11), DARK)
			_add(all, Vector2(-0.32, 0.2), Vector2(-0.16, 0.16), Vector2(5, 24), RUST)
			_add(all, Vector2(0.28, 0.35), Vector2(-0.38, 0.38), Vector2(2, 30), SHIELD)
			_add(all, Vector2(-0.24, 0.0), Vector2(-0.1, 0.1), Vector2(24, 29), RUST_DARK)
		_:
			_add(all, Vector2(-0.25, 0.25), Vector2(-0.25, 0.25), Vector2(0, 26), RUST)
			_add(all, Vector2(0.25, 0.27), Vector2(-0.1, 0.1), Vector2(15, 20), EYE)
	return all
