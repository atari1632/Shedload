class_name Painted
extends RefCounted
## Machines put together from the pictures in `res://art/machines`.
##
##     var pieces := Painted.of(unit, facing)      ## far to near, or none if a part isn't painted
##     Painted.draw(item, pieces)
##
## Each part is painted from two views: `front`, coming towards you, and `back`, going
## away. The other two directions are those, mirrored. Enemy mechs have the same parts in
## another paint. `joints.json` says where the parts meet, in each picture's own pixels.
## `art/pack.py` makes all of it.
##
## An arm is up to three pictures: the gun, its barrel, nozzle, lens or head, and what
## feeds it.

const JOINTS := "res://art/machines/joints.json"
## The picture used for each type of weapon that hasn't got one with its own name.
const LIKE := {
	"rotary_gun": "autocannon", "long_rifle": "autocannon", "rail_driver": "autocannon", "grenade_thrower": "autocannon",
	"acid_sprayer": "acid", "acid_lobber": "acid", "foam_gun": "foam", "flamethrower": "fire", "napalm_lobber": "fire",
	"drill": "chainsaw", "pile_driver": "harpoon", "wrecking_ball": "harpoon", "grabber": "harpoon",
	"pulse_gun": "laser", "arc_coil": "laser", "microwave_dish": "laser", "plasma_caster": "laser",
	"rocket_rack": "mortar", "howitzer": "mortar", "mine_layer": "mortar",
}

## The same for a frame, by what it goes on, or by what it looks most like.
const FRAME_LIKE := {
	"backjoint": "legs", "four_legs": "legs", "spider": "legs", "six_wheeler": "wheels", "big_wheels": "wheels", "trike": "wheels",
	"quad_tracks": "tracks", "half_track": "tracks", "hover_skirt": "wheels",
	"gunship": "hauler", "van": "hauler", "dome": "scout", "skeleton": "scout", "bunker": "bulwark",
}

static var _joints := {}


class Piece:
	var sheet: Texture2D
	## "chassis", "body", "left" or "right", as in the rules. A whole machine is "body".
	var slot := "body"
	## "" for a part's main picture, or "barrel" or "feed" for what's joined onto a gun.
	var extra := ""
	var frames := 1
	var flip := false
	## Where it's joined on, from the middle of the machine's tile, on screen.
	var at := Vector2.ZERO
	## How far it's held away from there, as in the exploded drawing.
	var nudge := Vector2.ZERO
	## Where the picture goes, from that joint, before mirroring.
	var area := Rect2()
	## The part of `area` that isn't empty.
	var filled := Rect2()
	## Its joints, from its own, before mirroring.
	var joints := {}
	## How far a chassis carries the body in each frame of its walk.
	var rises: Array = []

	## Where one of its joints is on screen, or INF if it has none by that name.
	func joint(name: String) -> Vector2:
		return at + _turned(joints[name]) if joints.has(name) else Vector2.INF

	func shown() -> Rect2:
		return Rect2(at + (Vector2(-filled.end.x, filled.position.y) if flip else filled.position), filled.size)

	func _turned(point: Vector2) -> Vector2:
		return Vector2(-point.x, point.y) if flip else point


## Whether a machine that faces this way is seen from behind, and whether it's mirrored.
static func from_behind(facing: int) -> bool:
	return Iso.at(Vector2(Iso.ahead(facing))).y < 0


static func mirrored(facing: int) -> bool:
	return Iso.at(Vector2(Iso.ahead(facing))).x < 0


## `ways` turns an arm away from the rest: "left" or "right" to a direction.
static func of(unit: Dictionary, facing: int, ways := {}) -> Array[Piece]:
	var none: Array[Piece] = []
	var made: Array[Piece] = []
	if unit.rig.is_empty():
		var whole := _piece("foe_mound" if unit.get("hidden", false) else "foe_" + unit.kind, facing, "body", "foot", Vector2.ZERO)
		if whole == null:
			return none
		made.append(whole)
		return made
	var rig: Dictionary = unit.rig
	var paint := "" if unit.get("id", 0) == 0 else "_enemy"
	var base := _piece(frame("chassis", rig.chassis.look), facing, "chassis", "foot", Vector2.ZERO, paint)
	if base == null:
		return none
	var body := _piece(frame("body", rig.body.id), facing, "body", "base", base.joint("top"), paint)
	if body == null:
		return none
	made.append(base)
	# The arm on the far side goes behind the body.
	var right_is_near := Iso.at(Vector2(Iso.ahead(facing + 1))).y > 0
	for near: bool in [false, true]:
		var slot := "right" if near == right_is_near else "left"
		if not rig[slot].is_empty():
			var arm := _arm(rig[slot], from_behind(ways.get(slot, facing)), mirrored(ways.get(slot, facing)), slot, body.joint("near" if near else "far"), paint)
			if arm.is_empty():
				return none
			made.append_array(arm)
		if not near:
			made.append(body)
			if not rig.get("roof", {}).is_empty():
				var turned: int = ways.get("roof", facing)
				var spot := body.joint("roof")
				if spot == Vector2.INF:
					spot = Vector2(body.shown().get_center().x, body.shown().position.y + 6)
				made.append_array(_arm(rig.roof, from_behind(turned), mirrored(turned), "roof", spot, paint))
	return made


## The picture of a chassis or a body: "chassis_legs".
static func frame(kind: String, id: String) -> String:
	var name := "%s_%s" % [kind, id]
	return name if not _facts(name, "front").is_empty() else "%s_%s" % [kind, FRAME_LIKE.get(id, id)]


## A weapon by itself, coming towards you, with its shoulder in the middle.
static func gun(weapon: Dictionary) -> Array[Piece]:
	return _arm(weapon, false, false, "left", Vector2.ZERO, "")


## A weapon's pictures, far to near. None if its type isn't painted.
static func _arm(weapon: Dictionary, behind: bool, flip: bool, slot: String, place: Vector2, paint: String) -> Array[Piece]:
	var made: Array[Piece] = []
	var main_name: String = "arm_" + LIKE.get(weapon.id, weapon.id)
	var main := _picture(main_name, behind, flip, slot, "at", place, paint)
	if main == null:
		return made
	made.append(main)
	for id: String in weapon.get("pieces", []):
		if main.joints.has("feed") and _facts("feed_" + id, "front") != {}:
			var feed := _picture("feed_" + id, behind, flip, slot, "at", main.joint("feed"), paint)
			feed.extra = "feed"
			made.append(feed)
	for id: String in weapon.get("pieces", []):
		if main.joints.has("socket") and barrel_of(weapon.id, id) != "":
			var barrel := _picture(barrel_of(weapon.id, id), behind, flip, slot, "at", main.joint("socket"), paint)
			barrel.extra = "barrel"
			if behind or _facts(main_name, "front").get("under", false):
				made.push_front(barrel)
			else:
				made.append(barrel)
	return made


## The picture of a barrel, nozzle, lens or head on one type of weapon, or "" if it has
## none. A few look different on one type: a chainsaw has blades where a drill has bits.
static func barrel_of(type: String, id: String) -> String:
	for name: String in ["barrel_%s_%s" % [type, id], "barrel_" + id]:
		if not _facts(name, "front").is_empty():
			return name
	return ""


## `frame` is the chassis's, or a whole machine's: 0 stands still, and the rest walk.
## `lift` raises everything but the chassis, which also carries it along as it walks.
## `kick` moves an arm. All are in pixels on screen.
static func draw(item: CanvasItem, pieces: Array[Piece], paint := {}, frame := 0, lift := 0.0, kick := {}) -> void:
	var carried := Vector2(0, -lift)
	if not pieces[0].rises.is_empty():
		var rise: Array = pieces[0].rises[frame % pieces[0].frames]
		carried += Vector2(-rise[0] if pieces[0].flip else rise[0], rise[1])
	for piece in pieces:
		var walks := piece.slot == "chassis" or pieces.size() == 1
		var at: Vector2 = piece.at + piece.nudge + kick.get(piece.slot, Vector2.ZERO)
		if not walks:
			at += carried
		item.draw_set_transform(at.round(), 0, Vector2(-1 if piece.flip else 1, 1))
		var from := Vector2(frame % piece.frames * piece.area.size.x if walks else 0.0, 0)
		item.draw_texture_rect_region(piece.sheet, piece.area, Rect2(from, piece.area.size), paint.get(piece.slot, Color.WHITE))
	item.draw_set_transform(Vector2.ZERO)


## The smallest box round all of it, from the middle of its tile.
static func bounds(pieces: Array[Piece]) -> Rect2:
	var all := pieces[0].shown()
	for piece in pieces:
		all = all.merge(piece.shown())
	return all


## Where a shot leaves from, or INF if nothing says.
static func muzzle(pieces: Array[Piece], slot: String) -> Vector2:
	var found := Vector2.INF
	for piece in pieces:
		if piece.slot == slot and piece.joints.has("muzzle") and (found == Vector2.INF or piece.extra == "barrel"):
			found = piece.joint("muzzle")
	return found


## One part by itself, standing still and coming towards you, without the empty space round it.
static func portrait(name: String) -> Texture2D:
	var facts: Dictionary = _facts(name, "front")
	var sheet := Art.picture("machines/%s_front" % name)
	if facts.is_empty() or sheet == null:
		return null
	var cut := AtlasTexture.new()
	cut.atlas = sheet
	cut.region = Rect2(facts.box[0], facts.box[1], facts.box[2], facts.box[3])
	return cut


static func _facts(name: String, view: String) -> Dictionary:
	if _joints.is_empty():
		_joints = JSON.parse_string(FileAccess.get_file_as_string(JOINTS)) if FileAccess.file_exists(JOINTS) else {"none": {}}
	return _joints.get(name, {}).get(view, {})


## A part that faces some way, with one of its joints at a place on screen.
static func _piece(name: String, facing: int, slot: String, joint: String, place: Vector2, paint := "") -> Piece:
	return _picture(name, from_behind(facing), mirrored(facing), slot, joint, place, paint)


static func _picture(name: String, behind: bool, flip: bool, slot: String, joint: String, place: Vector2, paint := "") -> Piece:
	var view := "back" if behind else "front"
	var facts := _facts(name, view)
	var sheet := Art.picture("machines/%s_%s%s" % [name, view, paint])
	if facts.is_empty() or sheet == null:
		return null
	var made := Piece.new()
	made.sheet = sheet
	made.slot = slot
	made.flip = flip
	made.frames = facts.frames
	made.rises = facts.get("rises", [])
	made.at = place
	var own := Vector2(facts[joint][0], facts[joint][1])
	made.area = Rect2(-own, Vector2(facts.wide, sheet.get_height()))
	made.filled = Rect2(Vector2(facts.box[0], facts.box[1]) - own, Vector2(facts.box[2], facts.box[3]))
	for key: String in facts:
		if key in ["foot", "top", "base", "near", "far", "roof", "at", "muzzle", "socket", "feed"]:
			made.joints[key] = Vector2(facts[key][0], facts[key][1]) - own
	return made
