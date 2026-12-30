class_name Ink
extends RefCounted
## A pen that gathers shapes into one mesh, so a whole drawing costs one draw call.
##
## Edges are softened by a thin fringe, because the compatibility renderer doesn't
## smooth polygons itself. Fill a pen inside `_draw`, then call `flush(self)`:
##
##     var pen := Ink.new()
##     pen.dot(Vector2(20, 20), 12, Look.HAZARD)
##     pen.line(Vector2.ZERO, Vector2(40, 0), 3, Look.BONE)
##     pen.flush(self)
##
## Painted pictures can go in between the shapes, with `picture`, and are drawn in the
## same order. `form` is the one that gives the code-drawn parts their look: an ink outline, a flat colour,
## a hard shadow on one side and a thin lit edge on the other.

const BLACK := Color("07090a")

var points := PackedVector2Array()
var colours := PackedColorArray()
var indices := PackedInt32Array()
## Where the light comes from, for `form`.
var light := Vector2(0.62, -0.78)
## How wide the soft edge is. Use 1 / scale when the drawing is scaled.
var soft := 0.8
## Everything is drawn through these.
var offset := Vector2.ZERO
var scale := 1.0
## Fades everything drawn from now on.
var alpha := 1.0

## Finished meshes, and pictures, that go under the shapes being gathered now.
var _under: Array[Array] = []


func at(new_offset: Vector2, new_scale := 1.0) -> Ink:
	offset = new_offset
	scale = new_scale
	return self


func is_empty() -> bool:
	return indices.is_empty() and _under.is_empty()


## Sends the drawing to a canvas item. Call it from `_draw`.
func flush(item: CanvasItem) -> void:
	flush_to(item.get_canvas_item())


func flush_to(rid: RID) -> void:
	for each in _under:
		if each[0] is Texture2D:
			RenderingServer.canvas_item_add_texture_rect_region(rid, each[1], (each[0] as Texture2D).get_rid(), each[2], each[3])
		else:
			RenderingServer.canvas_item_add_triangle_array(rid, each[0], each[1], each[2])
	_under.clear()
	if not indices.is_empty():
		RenderingServer.canvas_item_add_triangle_array(rid, indices, points, colours)
	points.clear()
	colours.clear()
	indices.clear()


## Adds a picture, or the part of it in `region`, filling `area`. `flip` mirrors it.
## The canvas item's texture filter decides how it's scaled.
func picture(found: Texture2D, area: Rect2, region := Rect2(), tint := Color.WHITE, flip := false) -> void:
	if not indices.is_empty():
		_under.append([indices, points, colours])
		indices = PackedInt32Array()
		points = PackedVector2Array()
		colours = PackedColorArray()
	var to := Rect2(area.position * scale + offset, area.size * scale)
	if flip:
		to.size.x = -to.size.x
	_under.append([found, to, region if region.has_area() else Rect2(Vector2.ZERO, found.get_size()), Color(tint, tint.a * alpha)])


# ---- Basic shapes ----

## A filled polygon. Give a second colour to fade from top to bottom.
func poly(shape: PackedVector2Array, colour: Color, lower := Color(0, 0, 0, -1)) -> void:
	if shape.size() < 3:
		return
	var tris := Geometry2D.triangulate_polygon(shape)
	if tris.is_empty():
		return
	var n := shape.size()
	var fade := lower.a >= 0.0
	var top := INF
	var bottom := -INF
	if fade:
		for p in shape:
			top = minf(top, p.y)
			bottom = maxf(bottom, p.y)
	var first := points.size()
	var normals := _normals(shape)
	var reach := soft / scale
	for i in n:
		var c := colour.lerp(lower, (shape[i].y - top) / maxf(bottom - top, 0.01)) if fade else colour
		c.a *= alpha
		points.append(shape[i] * scale + offset)
		colours.append(c)
		points.append((shape[i] + normals[i] * reach) * scale + offset)
		colours.append(Color(c, 0.0))
	for t in tris:
		indices.append(first + t * 2)
	for i in n:
		var j := (i + 1) % n
		_quad(first + i * 2, first + i * 2 + 1, first + j * 2 + 1, first + j * 2)


func box(area: Rect2, colour: Color, lower := Color(0, 0, 0, -1)) -> void:
	poly(rect(area), colour, lower)


## A box with no soft edge, for filling exact areas side by side.
func flat(area: Rect2, colour: Color, lower := Color(0, 0, 0, -1)) -> void:
	var first := points.size()
	var low := lower if lower.a >= 0.0 else colour
	for p: Vector2 in [area.position, Vector2(area.end.x, area.position.y), area.end, Vector2(area.position.x, area.end.y)]:
		points.append(p * scale + offset)
	for c: Color in [colour, colour, low, low]:
		colours.append(Color(c, c.a * alpha))
	_quad(first, first + 1, first + 2, first + 3)


func dot(centre: Vector2, radius: float, colour: Color) -> void:
	poly(circle(centre, radius), colour)


## A soft round glow, brightest in the middle.
func glow(centre: Vector2, radius: float, colour: Color) -> void:
	var first := points.size()
	points.append(centre * scale + offset)
	colours.append(Color(colour, colour.a * alpha))
	var steps := 28
	for ring_at: Vector2 in [Vector2(0.35, 0.42), Vector2(0.65, 0.12), Vector2(1, 0)]:
		for i in steps:
			points.append((centre + Vector2.from_angle(TAU * i / steps) * radius * ring_at.x) * scale + offset)
			colours.append(Color(colour, colour.a * alpha * ring_at.y))
	for i in steps:
		var j := (i + 1) % steps
		indices.append_array([first, first + 1 + i, first + 1 + j])
		for r in 2:
			_quad(first + 1 + r * steps + i, first + 1 + (r + 1) * steps + i, first + 1 + (r + 1) * steps + j, first + 1 + r * steps + j)


## A beam of light from a point, fading as it goes.
func beam(from: Vector2, to: Vector2, near: float, far: float, colour: Color) -> void:
	var side := (to - from).normalized().orthogonal()
	var first := points.size()
	for row: Array in [[from, near, 1.0], [from.lerp(to, 0.45), lerpf(near, far, 0.45), 0.45], [to, far, 0.0]]:
		for x: Vector2 in [Vector2(-1, 0), Vector2(-0.55, 0.8), Vector2(0, 1), Vector2(0.55, 0.8), Vector2(1, 0)]:
			points.append((row[0] + side * row[1] * x.x) * scale + offset)
			colours.append(Color(colour, colour.a * alpha * row[2] * x.y))
	for r in 2:
		for i in 4:
			var a: int = first + r * 5 + i
			_quad(a, a + 1, a + 6, a + 5)


func line(from: Vector2, to: Vector2, width: float, colour: Color) -> void:
	stroke([from, to], width, colour)


## A line through several points.
func stroke(path: PackedVector2Array, width: float, colour: Color, closed := false) -> void:
	var n := path.size()
	if n < 2:
		return
	var first := points.size()
	var half := width / 2
	var reach := soft / scale
	var solid := Color(colour, colour.a * alpha)
	var clear := Color(solid, 0.0)
	for i in n:
		var before := path[i] - path[i - 1] if i > 0 else (path[0] - path[n - 1] if closed else path[1] - path[0])
		var after := path[i + 1] - path[i] if i < n - 1 else (path[0] - path[n - 1] if closed else path[n - 1] - path[n - 2])
		var a := before.normalized().orthogonal()
		var b := after.normalized().orthogonal()
		var side := (a + b).normalized()
		if side == Vector2.ZERO:
			side = a
		side *= 1.0 / maxf(side.dot(b), 0.5)
		var end := Vector2.ZERO
		if not closed and i == 0:
			end = -after.normalized() * reach * 0.5
		elif not closed and i == n - 1:
			end = before.normalized() * reach * 0.5
		for row: Array in [[-half - reach, clear], [-half, solid], [half, solid], [half + reach, clear]]:
			points.append((path[i] + side * row[0] + end) * scale + offset)
			colours.append(row[1])
	for i in (n if closed else n - 1):
		var j := (i + 1) % n
		for k in 3:
			_quad(first + i * 4 + k, first + i * 4 + k + 1, first + j * 4 + k + 1, first + j * 4 + k)


func ring(centre: Vector2, radius: float, width: float, colour: Color, from := 0.0, to := TAU) -> void:
	var whole := absf(to - from) >= TAU - 0.001
	stroke(arc(centre, radius, from, to), width, colour, whole)


func dashes(path: PackedVector2Array, width: float, colour: Color, dash := 9.0, gap := 7.0) -> void:
	var left := dash
	var drawing := true
	for i in path.size() - 1:
		var from := path[i]
		var way := (path[i + 1] - from).normalized()
		var far := from.distance_to(path[i + 1])
		var done := 0.0
		while done < far - 0.01:
			var step := minf(left, far - done)
			if drawing:
				line(from + way * done, from + way * (done + step), width, colour)
			done += step
			left -= step
			if left <= 0.01:
				drawing = not drawing
				left = dash if drawing else gap


# ---- Shaded shapes ----

## The house style: outline, flat colour, hard shadow and a lit edge.
## Options: line (outline width), shade (shadow depth), rim (lit edge width),
## dark and bright (their colours), ink (outline colour).
func form(shape: PackedVector2Array, colour: Color, options := {}) -> void:
	var outline: float = options.get("line", 2.4)
	var depth: float = options.get("shade", 7.0)
	var rim: float = options.get("rim", 1.6)
	if outline > 0.0:
		stroke(shape, outline * 2.0, options.get("ink", BLACK), true)
	poly(shape, colour)
	if depth > 0.0:
		var dark: Color = options.get("dark", Color(colour.darkened(0.52).lerp(Color("0b1418"), 0.25), colour.a))
		for part in edge(shape, light * depth):
			poly(part, dark)
	if rim > 0.0:
		var bright: Color = options.get("bright", Color(colour.lightened(0.34), colour.a))
		for part in edge(shape, -light * rim):
			poly(part, bright)


## The crescents of a shape left uncovered when a copy of it slides by `slide`.
static func edge(shape: PackedVector2Array, slide: Vector2) -> Array[PackedVector2Array]:
	var moved := PackedVector2Array()
	for p in shape:
		moved.append(p + slide)
	var found: Array[PackedVector2Array] = []
	for part in Geometry2D.clip_polygons(shape, moved):
		if part.size() >= 3 and not Geometry2D.is_polygon_clockwise(part) and _area(part) > 0.4:
			found.append(part)
	return found


## Hazard stripes cut to fit a shape.
func stripes(shape: PackedVector2Array, colour: Color, width := 7.0, slant := 1.0) -> void:
	var area := bounds(shape)
	var x := area.position.x - area.size.y - width
	while x < area.end.x + area.size.y:
		var lean := area.size.y * slant
		var band := PackedVector2Array([
			Vector2(x, area.end.y), Vector2(x + lean, area.position.y),
			Vector2(x + lean + width, area.position.y), Vector2(x + width, area.end.y)])
		for part in Geometry2D.intersect_polygons(shape, band):
			poly(part, colour)
		x += width * 2


## Small scratches and chips inside a box, always the same for one seed.
func wear(area: Rect2, colour: Color, amount: int, from_seed: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = from_seed
	for i in amount:
		var p := area.position + Vector2(rng.randf(), rng.randf()) * area.size
		var long := rng.randf_range(2.0, 11.0)
		var way := Vector2.from_angle(rng.randf_range(-0.5, 0.35))
		var q := p + way * long
		if area.has_point(q):
			line(p, q, rng.randf_range(0.5, 1.3), Color(colour, colour.a * rng.randf_range(0.3, 1.0)))


# ---- Making shapes ----

static func rect(area: Rect2) -> PackedVector2Array:
	return PackedVector2Array([area.position, Vector2(area.end.x, area.position.y), area.end, Vector2(area.position.x, area.end.y)])


## A box with its corners cut off.
static func cut(area: Rect2, corner: float) -> PackedVector2Array:
	return cuts(area, corner, corner, corner, corner)


static func cuts(area: Rect2, a: float, b: float, c: float, d: float) -> PackedVector2Array:
	var p := area.position
	var e := area.end
	var shape := PackedVector2Array()
	for corner: Array in [
			[a, Vector2(p.x, p.y + a), Vector2(p.x + a, p.y)], [b, Vector2(e.x - b, p.y), Vector2(e.x, p.y + b)],
			[c, Vector2(e.x, e.y - c), Vector2(e.x - c, e.y)], [d, Vector2(p.x + d, e.y), Vector2(p.x, e.y - d)]]:
		shape.append(corner[1])
		if corner[0] > 0.0:
			shape.append(corner[2])
	return shape


static func rounded(area: Rect2, radius: float) -> PackedVector2Array:
	var r := minf(radius, minf(area.size.x, area.size.y) / 2)
	var shape := PackedVector2Array()
	var steps := 5
	for k in 4:
		var middle: Vector2 = [area.position + Vector2(r, r), Vector2(area.end.x - r, area.position.y + r), area.end - Vector2(r, r), Vector2(area.position.x + r, area.end.y - r)][k]
		for i in steps + 1:
			shape.append(middle + Vector2.from_angle(PI + k * PI / 2 + PI / 2 * i / steps) * r)
	return shape


static func circle(centre: Vector2, radius: float) -> PackedVector2Array:
	return oval(centre, Vector2(radius, radius))


static func oval(centre: Vector2, radii: Vector2, turn := 0.0) -> PackedVector2Array:
	var steps := clampi(int(maxf(radii.x, radii.y) * 1.3) + 10, 12, 56)
	var shape := PackedVector2Array()
	for i in steps:
		shape.append(centre + (Vector2.from_angle(TAU * i / steps) * radii).rotated(turn))
	return shape


static func arc(centre: Vector2, radius: float, from: float, to: float) -> PackedVector2Array:
	var steps := clampi(int(radius * absf(to - from) * 0.35) + 4, 5, 72)
	var whole := absf(to - from) >= TAU - 0.001
	var path := PackedVector2Array()
	for i in (steps if whole else steps + 1):
		path.append(centre + Vector2.from_angle(lerpf(from, to, float(i) / steps)) * radius)
	return path


## A limb: wide at one end, narrower at the other, round at both.
static func limb(from: Vector2, to: Vector2, from_radius: float, to_radius: float) -> PackedVector2Array:
	var way := (to - from).angle()
	var shape := PackedVector2Array()
	for i in 8:
		shape.append(to + Vector2.from_angle(way - PI / 2 + PI * i / 7) * to_radius)
	for i in 8:
		shape.append(from + Vector2.from_angle(way + PI / 2 + PI * i / 7) * from_radius)
	return shape


## A smooth closed outline through some points.
static func smooth(through: PackedVector2Array, steps := 6) -> PackedVector2Array:
	var n := through.size()
	var shape := PackedVector2Array()
	for i in n:
		for s in steps:
			shape.append(through[i].cubic_interpolate(through[(i + 1) % n], through[(i - 1 + n) % n], through[(i + 2) % n], float(s) / steps))
	return shape


## A smooth open line through some points.
static func curve(through: PackedVector2Array, steps := 7) -> PackedVector2Array:
	var n := through.size()
	var path := PackedVector2Array()
	for i in n - 1:
		for s in steps:
			path.append(through[i].cubic_interpolate(through[i + 1], through[maxi(i - 1, 0)], through[mini(i + 2, n - 1)], float(s) / steps))
	path.append(through[n - 1])
	return path


## A ribbon along a path, tapering from one width to another.
static func taper(path: PackedVector2Array, from_width: float, to_width: float) -> PackedVector2Array:
	var n := path.size()
	var left := PackedVector2Array()
	var right := PackedVector2Array()
	for i in n:
		var way := (path[mini(i + 1, n - 1)] - path[maxi(i - 1, 0)]).normalized().orthogonal()
		var half := lerpf(from_width, to_width, float(i) / (n - 1)) / 2
		left.append(path[i] + way * half)
		right.append(path[i] - way * half)
	right.reverse()
	left.append_array(right)
	return left


static func star(centre: Vector2, spikes: int, outer: float, inner: float, turn := -PI / 2) -> PackedVector2Array:
	var shape := PackedVector2Array()
	for i in spikes * 2:
		shape.append(centre + Vector2.from_angle(turn + PI * i / spikes) * (outer if i % 2 == 0 else inner))
	return shape


static func regular(centre: Vector2, sides: int, radius: float, turn := -PI / 2) -> PackedVector2Array:
	var shape := PackedVector2Array()
	for i in sides:
		shape.append(centre + Vector2.from_angle(turn + TAU * i / sides) * radius)
	return shape


static func gear(centre: Vector2, teeth: int, outer: float, inner: float, turn := 0.0) -> PackedVector2Array:
	var shape := PackedVector2Array()
	for i in teeth:
		for part: Vector2 in [Vector2(0.0, inner), Vector2(0.18, outer), Vector2(0.5, outer), Vector2(0.68, inner)]:
			shape.append(centre + Vector2.from_angle(turn + TAU * (i + part.x) / teeth) * part.y)
	return shape


static func moved(shape: PackedVector2Array, by: Vector2, turn := 0.0, size := Vector2.ONE) -> PackedVector2Array:
	return Transform2D(turn, size, 0.0, by) * shape


## The mirror image across an upright line.
static func mirrored(shape: PackedVector2Array, across: float) -> PackedVector2Array:
	var other := PackedVector2Array()
	for p in shape:
		other.append(Vector2(2 * across - p.x, p.y))
	other.reverse()
	return other


static func bounds(shape: PackedVector2Array) -> Rect2:
	var area := Rect2(shape[0], Vector2.ZERO)
	for p in shape:
		area = area.expand(p)
	return area


# ---- Workings ----

func _quad(a: int, b: int, c: int, d: int) -> void:
	indices.append(a)
	indices.append(b)
	indices.append(c)
	indices.append(a)
	indices.append(c)
	indices.append(d)


static func _area(shape: PackedVector2Array) -> float:
	var total := 0.0
	for i in shape.size():
		total += shape[i].cross(shape[(i + 1) % shape.size()])
	return absf(total) / 2


## Which way is out, at each corner.
static func _normals(shape: PackedVector2Array) -> PackedVector2Array:
	var n := shape.size()
	var turn := 0.0
	for i in n:
		turn += shape[i].cross(shape[(i + 1) % n])
	var way := 1.0 if turn >= 0.0 else -1.0
	var found := PackedVector2Array()
	for i in n:
		var a := (shape[i] - shape[i - 1]).normalized()
		var b := (shape[(i + 1) % n] - shape[i]).normalized()
		var out := Vector2(a.y + b.y, -a.x - b.x).normalized() * way
		var fit := out.dot(Vector2(b.y, -b.x) * way)
		found.append(out / maxf(fit, 0.5))
	return found


## Where two shapes overlap, or nothing.
static func intersect(a: PackedVector2Array, b: PackedVector2Array) -> PackedVector2Array:
	var found := Geometry2D.intersect_polygons(a, b)
	return found[0] if not found.is_empty() else PackedVector2Array()
