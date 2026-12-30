extends SceneTree
## Puts every painted part with every other, in all four directions and with each arm
## turned to its own side, and checks that they meet:
##
##     <godot> --headless --path game --script res://tests/fit_parts.gd
##
## Every type of weapon is tried with every barrel or nozzle and every feed that has a
## picture, and every component has to have an icon.
##
## Two parts meet if both have paint within a pixel of the place they're joined at, and if
## they still overlap once either is moved a pixel. That way no gap can ever show.

const NEAR := 1
## Enemies that are mechs, put together from the same parts as yours.
const MECHS := ["rival", "warden"]

var _pictures := {}
var _measured := {}
var _wrong: Array[String] = []
var _tried := 0


func _initialize() -> void:
	var painted := {"chassis": [], "body": [], "arm": [], "foe": [], "barrel": [], "feed": []}
	var joints: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Painted.JOINTS))
	for name: String in joints:
		var kind := name.get_slice("_", 0)
		painted[kind].append(name.trim_prefix(kind + "_"))
		if joints[name].size() != 2:
			_wrong.append("%s needs a front and a back" % name)
	for file in DirAccess.get_files_at("res://content/enemies"):
		if not file.get_basename() in painted.foe + MECHS:
			_wrong.append("the enemy %s isn't painted" % file)
	for foe: String in painted.foe:
		for facing in 4:
			if Painted.of({"kind": foe, "rig": {}}, facing).is_empty():
				_wrong.append("%s can't be drawn facing %d" % [foe, facing])
	# Where two parts meet has nothing to do with the rest of the mech. So every chassis with
	# every body, and every body with every weapon on either side, is every joint there is.
	for down: bool in [true, false]:
		Iso.down = down
		for body: String in painted.body:
			for facing in 4:
				for drive: String in painted.chassis:
					_fit(drive, body, painted.arm[0], painted.arm[-1], facing)
				for i: int in painted.arm.size():
					_fit(painted.chassis[0], body, painted.arm[i], painted.arm[-1 - i], facing)
					_fit_roof(body, painted.arm[i], facing)
	Iso.down = true
	_fit_pieces()
	print("Fitted %d mechs, with %d different joints, from %d chassis, %d bodies and %d weapons" % [_tried, _measured.size(), painted.chassis.size(), painted.body.size(), painted.arm.size()])
	for each in _wrong.slice(0, 20 if not OS.get_cmdline_user_args().has("all") else _wrong.size()):
		print("WRONG  ", each)
	quit(0 if _wrong.is_empty() and _tried > 0 else 1)


func _fit(drive: String, body: String, left: String, right: String, facing: int) -> void:
	_tried += 1
	var name := "%s, %s, %s and %s facing %d" % [drive, body, left, right, facing]
	var rig := {"chassis": {"look": drive}, "body": {"id": body}, "left": {"id": left}, "right": {"id": right}}
	# Each arm by itself as well, turned to fire to its own side.
	for ways: Dictionary in [{}, {"left": posmod(facing - 1, 4)}, {"right": posmod(facing + 1, 4)}]:
		var pieces := Painted.of({"kind": "mech", "rig": rig}, facing, ways)
		var by := {}
		for piece in pieces:
			by[piece.slot] = piece
		if pieces.size() != 4 or by.size() != 4:
			_wrong.append("%s: %d of 4 parts" % [name, pieces.size()])
			return
		_meet(name, by.chassis, by.body, by.chassis.joint("top"))
		_meet(name, by.body, by.left, by.left.at)
		_meet(name, by.body, by.right, by.right.at)
		# The arm that's drawn last has to be the nearer one.
		if by[pieces[3].slot].at.y <= by[pieces[1].slot].at.y:
			_wrong.append("%s: the far arm is drawn over the near one" % name)


## A gun on the roof, on the bodies that have somewhere for it.
func _fit_roof(body: String, arm: String, facing: int) -> void:
	var gun := {"id": arm}
	var pieces := Painted.of({"kind": "mech", "rig": {"chassis": {"look": "legs"}, "body": {"id": body}, "left": {}, "right": {}, "roof": gun}}, facing)
	if pieces.size() == 3 and pieces[1].joints.has("roof"):
		_tried += 1
		_meet("%s on a %s's roof facing %d" % [arm, body, facing], pieces[1], pieces[2], pieces[2].at)


func _fit_pieces() -> void:
	var game := Game.new()
	game.load("res://content")
	game.stock_up()
	for part: Dictionary in game.catalogue().components:
		if Thumb.icon(part.id) == null:
			_wrong.append("%s has no icon" % part.name)
		if part.place in ["chassis", "body"] and Painted.portrait(Painted.frame(part.place, part.look)) == null:
			_wrong.append("%s isn't painted" % part.name)
		if part.place != "type":
			continue
		# Whatever goes on it, by itself or with an adapter.
		var goes := {"": true}
		game.tinker(true, {"do": "fit", "part": "left", "piece": part.id})
		for adapter: String in ["", "sleeve_adapter", "collar_adapter"]:
			if adapter != "":
				game.tinker(true, {"do": "fit", "part": "left", "piece": adapter})
			var fits := game.fits(true, "left")
			for id: String in fits:
				if fits[id] == "" and (Painted.barrel_of(part.id, id) != "" or not Painted._facts("feed_" + id, "front").is_empty()):
					goes[id] = true
		for facing in 4:
			for extra: String in goes:
				var gun := {"id": part.id, "pieces": [part.id, extra]}
				var name := "%s with %s facing %d" % [part.id, extra, facing]
				var pieces := Painted.of({"kind": "mech", "rig": {"chassis": {"look": "legs"}, "body": {"id": "hauler"}, "left": gun, "right": {}}}, facing)
				var by := {}
				for piece in pieces:
					by[piece.slot + piece.extra] = piece
				if not by.has("left"):
					_wrong.append("%s isn't painted" % name)
					continue
				_tried += 1
				for joined: String in ["leftbarrel", "leftfeed"]:
					if by.has(joined):
						_meet(name, by.left, by[joined], by[joined].at, 8)


## The same two pictures joined in the same way always meet alike, so they're measured once.
func _meet(name: String, a: Painted.Piece, b: Painted.Piece, at: Vector2, least := 24) -> void:
	var how := [a.sheet.resource_path, a.flip, at - a.at, b.sheet.resource_path, b.flip, at - b.at]
	if _measured.has(how):
		return
	_measured[how] = true
	for piece: Painted.Piece in [a, b]:
		if not _paint_near(piece, at):
			_wrong.append("%s: nothing is painted where the %s joins on" % [name, piece.slot])
	for by: Vector2 in [Vector2.ZERO, Vector2.LEFT * NEAR, Vector2.RIGHT * NEAR, Vector2.UP * NEAR, Vector2.DOWN * NEAR]:
		var shared := _shared(a, b, at.round(), by, least)
		if shared < least:
			_wrong.append("%s: the %s and the %s share only %d pixels" % [name, a.slot, b.slot, shared])


## How many pixels near a joint both have paint on, once one is moved. Stops at `enough`.
func _shared(a: Painted.Piece, b: Painted.Piece, at: Vector2, by: Vector2, enough: int) -> int:
	var shared := 0
	for x in range(-8, 9):
		for y in range(-8, 9):
			var point := at + Vector2(x, y)
			if _solid(a, point) and _solid(b, point - by):
				shared += 1
				if shared == enough:
					return shared
	return shared


func _paint_near(piece: Painted.Piece, at: Vector2) -> bool:
	for x in range(-NEAR, NEAR + 1):
		for y in range(-NEAR, NEAR + 1):
			if _solid(piece, at.round() + Vector2(x, y)):
				return true
	return false


## Whether a piece has paint at a point on screen, as it stands still.
func _solid(piece: Painted.Piece, point: Vector2) -> bool:
	var own := point - piece.at.round()
	if piece.flip:
		own.x = -own.x - 1
	var spot := Vector2i(own - piece.area.position)
	var path := piece.sheet.resource_path
	if not _pictures.has(path):
		_pictures[path] = Image.load_from_file(ProjectSettings.globalize_path(path))
	return Rect2i(Vector2i.ZERO, Vector2i(piece.area.size)).has_point(spot) and (_pictures[path] as Image).get_pixelv(spot).a > 0.5
