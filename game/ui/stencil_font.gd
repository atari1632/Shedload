class_name StencilFont
extends RefCounted
## The painted stencil lettering, built in code when the game starts.
##
## Each letter is a few cut shapes with the bridges a real stencil needs. They're
## painted into one picture, which becomes an ordinary Font. Capitals and small
## letters look the same, and anything missing comes from Godot's own font.
## Use `Look.STENCIL`, or `Look.BLOCK` for small sizes, rather than building another.

const UNIT := 4          ## Pixels for each unit of the drawing below.
const FINE := 3          ## Drawn this much larger, then shrunk to smooth it.
const TALL := 14.0       ## Height of a capital.
const THICK := 3.0
const CORNER := 2.6      ## How much is cut off an outside corner.
const SIZE := 76         ## The font size this is drawn at.
const PAD := 3


## `bridge` is half the gap a bridge leaves. With 0 the letters are solid, which
## reads better when they're small. `extra` is more space between letters.
static func build(bridge := 0.55, extra := 0.0) -> Font:
	var glyphs := _glyphs(bridge)
	var atlas := Image.create_empty(1024, 512, false, Image.FORMAT_LA8)
	atlas.fill(Color(1, 1, 1, 0))
	var font := FontFile.new()
	font.fixed_size = SIZE
	font.fixed_size_scale_mode = TextServer.FIXED_SIZE_SCALE_ENABLED
	font.generate_mipmaps = true
	font.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
	var at := Vector2i(PAD, PAD)
	var key := Vector2i(SIZE, 0)
	var spots := {}
	for letter: String in glyphs:
		var wide: float = glyphs[letter][0]
		var picture := _paint(glyphs[letter][1], wide)
		if at.x + picture.get_width() + PAD > atlas.get_width():
			at = Vector2i(PAD, at.y + int(TALL * UNIT) + UNIT * 4 + PAD * 2)
		atlas.blit_rect(picture, Rect2i(Vector2i.ZERO, picture.get_size()), at)
		spots[letter] = Rect2(at, picture.get_size())
		at.x += picture.get_width() + PAD * 2
	font.set_texture_image(0, key, 0, atlas)
	for letter: String in glyphs:
		for code: int in [letter.unicode_at(0), letter.to_lower().unicode_at(0)]:
			font.set_glyph_advance(0, SIZE, code, Vector2((glyphs[letter][0] + 1.7 + extra) * UNIT, 0))
			font.set_glyph_offset(0, key, code, Vector2(-UNIT, -(TALL + 1) * UNIT))
			font.set_glyph_size(0, key, code, spots[letter].size)
			font.set_glyph_uv_rect(0, key, code, spots[letter])
			font.set_glyph_texture_idx(0, key, code, 0)
	font.set_glyph_advance(0, SIZE, 32, Vector2(5.4 * UNIT, 0))
	font.set_glyph_size(0, key, 32, Vector2.ZERO)
	font.set_glyph_texture_idx(0, key, 32, -1)
	font.set_cache_ascent(0, SIZE, 16.6 * UNIT)
	font.set_cache_descent(0, SIZE, 3.6 * UNIT)
	font.fallbacks = [ThemeDB.fallback_font]
	return font


## Paints shapes given in units, with one unit of space all round.
static func _paint(shapes: Array, wide: float) -> Image:
	var fine := UNIT * FINE
	var big := Image.create_empty(int(ceilf(wide + 2) * fine), int((TALL + 4) * fine), false, Image.FORMAT_LA8)
	big.fill(Color(1, 1, 1, 0))
	for shape: PackedVector2Array in shapes:
		var scaled := PackedVector2Array()
		var top := INF
		var bottom := -INF
		for p in shape:
			var q := (p + Vector2.ONE) * fine
			scaled.append(q)
			top = minf(top, q.y)
			bottom = maxf(bottom, q.y)
		for y in range(maxi(int(top), 0), mini(int(ceilf(bottom)), big.get_height())):
			var row := y + 0.5
			var hits: Array[float] = []
			for i in scaled.size():
				var a := scaled[i]
				var b := scaled[(i + 1) % scaled.size()]
				if (a.y <= row) != (b.y <= row):
					hits.append(a.x + (b.x - a.x) * (row - a.y) / (b.y - a.y))
			hits.sort()
			for i in range(0, hits.size() - 1, 2):
				var x := roundi(hits[i])
				big.fill_rect(Rect2i(x, y, roundi(hits[i + 1]) - x, 1), Color.WHITE)
	big.resize(big.get_width() / FINE, big.get_height() / FINE, Image.INTERPOLATE_BILINEAR)
	return big


# ---- The letters. Each is [width, [shapes]], from the top left. ----

static func _r(x: float, y: float, w: float, h: float) -> PackedVector2Array:
	return PackedVector2Array([Vector2(x, y), Vector2(x + w, y), Vector2(x + w, y + h), Vector2(x, y + h)])


static func _p(numbers: Array) -> PackedVector2Array:
	var shape := PackedVector2Array()
	for i in range(0, numbers.size(), 2):
		shape.append(Vector2(numbers[i], numbers[i + 1]))
	return shape


## A bent corner filling a box. `kind` is the corner of the box it goes round.
static func _c(kind: String, x0: float, y0: float, x1: float, y1: float) -> PackedVector2Array:
	var w := x1 - x0
	var h := y1 - y0
	var t := THICK
	var c := CORNER
	var k := 1.0
	var shape := _p([0, h, 0, c, c, 0, w, 0, w, t, t + k, t, t, t + k, t, h])
	var fixed := PackedVector2Array()
	for p in shape:
		if kind[1] == "R":
			p.x = w - p.x
		if kind[0] == "B":
			p.y = h - p.y
		fixed.append(p + Vector2(x0, y0))
	return fixed


static func _turned(shapes: Array, w: float) -> Array:
	return shapes.map(func(s: PackedVector2Array) -> PackedVector2Array:
		var other := PackedVector2Array()
		for p in s:
			other.append(Vector2(w - p.x, TALL - p.y))
		return other)


static func _mirror(s: PackedVector2Array, w: float) -> PackedVector2Array:
	var other := PackedVector2Array()
	for p in s:
		other.append(Vector2(w - p.x, p.y))
	return other


static func _glyphs(bridge: float) -> Dictionary:
	var w := 9.0
	var m := w / 2
	var l := m - bridge
	var r := m + bridge
	var t := THICK
	var s := t + bridge * 2
	var lo := 4.3 - bridge
	var hi := 4.3 + bridge
	var gap := bridge * 1.8
	var stem := _r(0, 0, t, TALL)
	var right := _r(w - t, 0, t, TALL)
	var bowl := [stem, _c("TR", s, 0, w, 4.3), _c("BR", s, 4.3, w, 8.6)]
	var six := [_c("TL", 0, 0, l, 7), _c("BL", 0, 7, l, TALL), _r(r, 0, w - r - 1.2, THICK), _r(THICK - 0.1, 5.7, l - THICK + 0.1, THICK), _c("TR", r, 5.7, w, 9.7), _c("BR", r, 9.7, w, TALL)]
	var arm := _p([0, 0, 3.3, 0, l, 9.4, l, TALL, 2.9, TALL])
	return {
		"A": [w, [_c("TL", 0, 0, l, 7), _r(0, 7, t, 7), _c("TR", r, 0, w, 7), _r(w - t, 7, t, 7), _r(s, 7.4, w - s - t + 0.2, 2.7)]],
		"B": [w, [stem, _c("TR", s, 0, w - 0.4, 4.2), _c("BR", s, 4.2, w - 0.4, 8.2), _c("TR", s, 5.4, w, 9.6), _c("BR", s, 9.6, w, TALL)]],
		"C": [w, [_c("TL", 0, 0, l, 7), _c("BL", 0, 7, l, TALL), _c("TR", r, 0, w, 4.6), _c("BR", r, 9.4, w, TALL)]],
		"D": [w, [stem, _c("TR", s, 0, w, 7), _c("BR", s, 7, w, TALL)]],
		"E": [8.2, [stem, _r(s, 0, 8.2 - s, t), _r(s, 5.6, 6.9 - s, 2.8), _r(s, TALL - t, 8.2 - s, t)]],
		"F": [8.0, [stem, _r(s, 0, 8 - s, t), _r(s, 5.8, 6.7 - s, 2.8)]],
		"G": [w, [_c("TL", 0, 0, l, 7), _c("BL", 0, 7, l, TALL), _c("TR", r, 0, w, 4.2), _c("BR", r, 7, w, TALL), _r(r, 6.6, w - r, 2.6)]],
		"H": [w, [stem, right, _r(s, 5.6, w - s - t + 0.2, 2.8)]],
		"I": [t, [stem]],
		"J": [8.4, [_r(5.4, 0, t, 7), _c("BR", (4.2 + bridge), 7, 8.4, TALL), _c("BL", 0, 9.2, (4.2 - bridge), TALL)]],
		"K": [w, [stem, _p([s, 5.4, w - 3.6, 0, w, 0, s + 2.7, 7, w, TALL, w - 3.6, TALL, s, 8.6])]],
		"L": [7.8, [stem, _r(s, TALL - t, 7.8 - s, t)]],
		"M": [12.4, [stem, _r(9.4, 0, t, TALL), _p([t - 0.4 + gap, 0, 6.2, 5.6, 9.8 - gap, 0, 9.8 - gap, 4.2, 6.2, 9.8, t - 0.4 + gap, 4.2])]],
		"N": [10.4, [stem, _r(7.4, 0, t, TALL), _p([t - 0.6 + gap, 0, 8 - gap, 9.6, 8 - gap, TALL, t - 0.6 + gap, 4.4])]],
		"O": [w, [_c("TL", 0, 0, l, 7), _c("BL", 0, 7, l, TALL), _c("TR", r, 0, w, 7), _c("BR", r, 7, w, TALL)]],
		"P": [w, bowl],
		"Q": [w, [_c("TL", 0, 0, l, 7), _c("BL", 0, 7, l, TALL), _c("TR", r, 0, w, 7), _c("BR", r, 7, w, TALL), _p([r, 9, r + 2, 9, w + 0.6, 15.4, w - 2.4, 15.4])]],
		"R": [w, bowl + [_p([s + 0.4, 8.6 + gap, s + 3.6, 8.6 + gap, w, TALL, w - 3.5, TALL])]],
		"S": [w, [_c("TL", 0, 0, l, 4.3), _c("BL", 0, 4.3, l, 8.5), _c("TR", r, 0, w, 3.8), _c("TR", r, 5.5, w, 9.7), _c("BR", r, 9.7, w, TALL), _c("BL", 0, 10.2, l, TALL)]],
		"T": [8.6, [_r(0, 0, 8.6, t), _r(2.8, t + gap, t, TALL - t - gap)]],
		"U": [w, [_r(0, 0, t, 7), _c("BL", 0, 7, l, TALL), _r(w - t, 0, t, 7), _c("BR", r, 7, w, TALL)]],
		"V": [w, [arm, _mirror(arm, w)]],
		"W": [12.4, [_p([0, 0, 3.1, 0, 4.1, 8.6, 5.65, 4, 5.65, 9.4, 4.7, TALL, 2, TALL]), _mirror(_p([0, 0, 3.1, 0, 4.1, 8.6, 5.65, 4, 5.65, 9.4, 4.7, TALL, 2, TALL]), 12.4)]],
		"X": [w, [_p([0, 0, 3.4, 0, w, TALL, w - 3.4, TALL]), _p([5.6, 0, w, 0, 6.8, 5.6, 5.1, 1.7]), _p([3.4, TALL, 0, TALL, 2.2, 8.4, 3.9, 12.3])]],
		"Y": [w, [_p([0, 0, 3.4, 0, l, 4.6, l, 8]), _mirror(_p([0, 0, 3.4, 0, l, 4.6, l, 8]), w), _r(3, 8.2 + gap, t, 5.8 - gap)]],
		"Z": [8.6, [_r(0, 0, 8.6, t), _r(0, TALL - t, 8.6, t), _p([5, t + gap, 8.6, t + gap, 3.6, TALL - t - gap, 0, TALL - t - gap])]],
		"0": [w, [_c("TL", 0, 0, l, 7), _c("BL", 0, 7, l, TALL), _c("TR", r, 0, w, 7), _c("BR", r, 7, w, TALL)]],
		"1": [5.4, [_p([0, 3.4, 2.4, 0, 5.4, 0, 5.4, TALL, 2.4, TALL, 2.4, 4.4, 0, 4.4])]],
		"2": [8.6, [_c("TL", 0, 0, lo, 4.4), _c("TR", hi, 0, 8.6, 4.3), _c("BR", hi, 4.3, 8.6, 8.5), _c("TL", 0, 5.6, lo, 10.2), _r(0, TALL - t, 8.6, t)]],
		"3": [8.6, [_c("TL", 0, 0, lo, 4), _c("TR", hi, 0, 8.6, 4.2), _c("BR", 3.6, 4.2, 8.6, 8.2), _c("TR", 3.6, 5.6, 8.6, 9.8), _c("BR", hi, 9.8, 8.6, TALL), _c("BL", 0, 10, lo, TALL)]],
		"4": [w, [_p([0, 0, t, 0, t, 6.4, w - t - gap, 6.4, w - t - gap, 9.2, 0, 9.2]), right]],
		"5": [8.6, [_r(0, 0, 8.6, t), _r(0, t, t, 2.4), _r(0, 5.4, lo, 2.9), _c("TR", hi, 5.4, 8.6, 9.7), _c("BR", hi, 9.7, 8.6, TALL), _c("BL", 0, 10, lo, TALL)]],
		"6": [w, six],
		"7": [8.6, [_r(0, 0, 8.6, t), _p([5.2, t + gap, 8.6, t + gap, 5, TALL, 1.6, TALL])]],
		"8": [w, [_c("TL", 0, 0, l, 4.2), _c("BL", 0, 4.2, l, 8.2), _c("TL", 0, 5.6, l, 9.8), _c("BL", 0, 9.8, l, TALL), _c("TR", r, 0, w, 4.2), _c("BR", r, 4.2, w, 8.2), _c("TR", r, 5.6, w, 9.8), _c("BR", r, 9.8, w, TALL)]],
		"9": [w, _turned(six, w)],
		".": [t, [_r(0, TALL - t, t, t)]],
		",": [t, [_p([0, TALL - t, t, TALL - t, t, TALL, 1.2, TALL + 2.6, 0, TALL + 2.6])]],
		":": [t, [_r(0, 3.4, t, t), _r(0, TALL - t, t, t)]],
		"!": [t, [_r(0, 0, t, 9), _r(0, TALL - t, t, t)]],
		"?": [8.2, [_c("TL", 0, 0, (4.1 - bridge), 4), _c("TR", (4.1 + bridge), 0, 8.2, 4.3), _c("BR", 2.6, 4.3, 8.2, 8.6), _r(2.6, 7.4, t, 2.4), _r(2.6, TALL - t, t, t)]],
		"'": [2.4, [_r(0, 0, 2.4, 4.4)]],
		"-": [5.6, [_r(0, 5.7, 5.6, 2.7)]],
		"–": [8, [_r(0, 5.7, 8, 2.7)]],
		"+": [8, [_r(0, 5.7, 8, 2.7), _r(2.65, 3, 2.7, 8.1)]],
		"/": [7, [_p([4.2, 0, 7, 0, 2.8, TALL, 0, TALL])]],
		"×": [7.4, [_p([0.2, 4.6, 2.2, 2.9, 7.2, 8.6, 5.2, 10.3]), _p([5.2, 2.9, 7.2, 4.6, 5.0, 7.0, 3.1, 5.2]), _p([2.2, 10.3, 0.2, 8.6, 2.4, 6.1, 4.3, 8.0])]],
		"·": [2.6, [_r(0, 5.7, 2.6, 2.6)]],
		"(": [4.4, [_c("TL", 0, 0, 4.4, 7), _c("BL", 0, 7, 4.4, TALL)]],
		")": [4.4, [_c("TR", 0, 0, 4.4, 7), _c("BR", 0, 7, 4.4, TALL)]],
	}
