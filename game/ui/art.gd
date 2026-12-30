class_name Art
extends RefCounted
## The painted pictures in `res://art`, found by name and kept once loaded.
##
##     var found := Art.picture("icons/scrap")      ## null if nobody has painted it
##     Art.plate(pen, "steel_queue", area, 16)      ## a panel, stretched between its corners
##
## Anything without a picture is drawn in code instead, so new content works before
## it has any art. Until step 7 of the plan, that's everything.

static var _found := {}


## Lets go of everything, when the game closes.
static func forget() -> void:
	_found.clear()


static func picture(path: String) -> Texture2D:
	if not _found.has(path):
		_found[path] = load(_file(path)) if has(path) else null
	return _found[path]


## Whether somebody has painted it, without loading it.
static func has(path: String) -> bool:
	return ResourceLoader.exists(_file(path))


static func _file(path: String) -> String:
	return "res://art/%s.png" % path


## A panel: its corners keep their size, and what's between them repeats, stretched a
## little so that it fits. `margin` is how much of each edge is corner, in screen pixels.
## Says whether there is one by that name.
static func plate(pen: Ink, name: String, area: Rect2, margin := Vector2(16, 16), tint := Color.WHITE) -> bool:
	var found := picture("panels/" + name)
	if found == null:
		return false
	var whole := found.get_size() / 2
	var columns := _slices(area.position.x, area.size.x, whole.x, margin.x)
	for row in _slices(area.position.y, area.size.y, whole.y, margin.y):
		for col in columns:
			pen.picture(found, Rect2(col[0], row[0], col[1], row[1]), Rect2(col[2] * 2, row[2] * 2, col[3] * 2, row[3] * 2), tint)
	return true


## Each slice along one side of a panel: where it goes, how long, and what it's cut from.
static func _slices(at: float, long: float, whole: float, margin: float) -> Array[Array]:
	var corner := minf(margin, long / 2)
	var between := long - corner * 2
	var made: Array[Array] = [[at, corner, 0.0, margin]]
	var piece := whole - margin * 2
	var count := maxi(roundi(between / piece), 1) if between > 0.0 else 0
	for i in count:
		made.append([at + corner + between * i / count, between / count, margin, piece])
	made.append([at + long - corner, corner, whole - margin, margin])
	return made
