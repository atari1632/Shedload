class_name Look
extends RefCounted
## Colours, lettering, plates and the shared Theme.
##
## The look is army kit left out in the rain: dark olive plate, bone-coloured stencil
## paint, one amber colour for whatever the player can act on, and red for harm.
##
## `Look.theme()` is put on the root window by `App`, so ordinary
## controls are already styled. Give a control one of these `theme_type_variation`s:
##
## | Button | `PrimaryButton`, `DangerButton`, `QuietButton`, `TagButton`, `PlateButton` (large, with its own drawing on it) |
## | Label | `TitleLabel`, `HeadingLabel`, `StencilLabel`, `FaintLabel`, `SmallLabel` |
## | PanelContainer, Panel | `InsetPanel`, `HazardPanel`, `BarePanel` |

# ---- Colours ----

const ABYSS := Color("10140e")      ## Behind everything.
const HULL := Color("272c20")       ## Panels.
const HULL_LOW := Color("1b1f17")   ## The bottom of a panel, and wells.
const PLATE := Color("3d4433")      ## Raised parts, buttons.
const STEEL := Color("6a7258")      ## Edges and frames.
const BONE := Color("ede5d0")       ## Main lettering.
const FAINT := Color("b3b59d")      ## Quieter lettering. Still easy to read.
const HAZARD := Color("eda41f")     ## What you can act on.
const HARM := Color("ff6f4e")       ## Damage, danger, bad news.
const HEAT := Color("f07d2c")
const MEND := Color("a5c96f")       ## Good news.
const GUARD := Color("8fc4cf")      ## Where you can go.
const LAMP := Color("ffd894")       ## Warm light.
const PRINT := Color("1d1a14")      ## Ink on amber.
const OUTLINE := Color("0a0c08")

# ---- Sizes of lettering, for a 1280 by 800 window ----

const TINY := 13      ## Stencilled captions only, never sentences.
const SMALL := 14
const BODY := 16
const LEAD := 19
const HEAD := 26
const TITLE := 42
const HUGE := 84

static var STENCIL: Font = StencilFont.build()
## The same lettering without its bridges, for small sizes.
static var BLOCK: Font = StencilFont.build(0.0, 0.6)
static var PLAIN: Font = ThemeDB.fallback_font
static var BOLD: Font = _bold()
static var _theme: Theme


static func _bold() -> Font:
	var font := FontVariation.new()
	font.base_font = ThemeDB.fallback_font
	font.variation_embolden = 0.55
	return font


# ---- Plates ----

## Options are the fields of PlateStyle, plus `margin` (one number or a Vector2).
static func plate(options := {}) -> PlateStyle:
	var style := PlateStyle.new()
	var margin: Variant = options.get("margin", 12.0)
	var gap: Vector2 = margin if margin is Vector2 else Vector2(margin, margin)
	style.content_margin_left = gap.x
	style.content_margin_right = gap.x
	style.content_margin_top = gap.y
	style.content_margin_bottom = gap.y
	for name: String in options:
		if name != "margin":
			style.set(name, options[name])
	return style


static func theme() -> Theme:
	if _theme == null:
		_theme = _make_theme()
	return _theme


static func _make_theme() -> Theme:
	var t := Theme.new()
	t.default_font = PLAIN
	t.default_font_size = BODY

	t.set_color("font_color", "Label", BONE)
	_label(t, "TitleLabel", STENCIL, TITLE, BONE)
	_label(t, "HeadingLabel", STENCIL, HEAD, BONE)
	_label(t, "StencilLabel", BLOCK, LEAD, FAINT)
	_label(t, "FaintLabel", PLAIN, BODY, FAINT)
	_label(t, "SmallLabel", PLAIN, SMALL, FAINT)

	var key := {"fill": Color("454d39"), "lower": Color("333a2a"), "border": STEEL, "margin": Vector2(18, 9), "lip": Color(1, 1, 1, 0.12)}
	key["picture_edge"] = Vector2(16, 14)
	_button(t, "Button", key.merged({"picture": "steel_button"}), BONE, BLOCK, 19)
	_button(t, "PrimaryButton", key.merged({"fill": Color("f2ad2a"), "lower": Color("cf8a13"), "border": Color("ffd071"), "lip": Color(1, 1, 1, 0.4), "picture": "amber_button"}, true), PRINT, STENCIL, 22)
	_button(t, "DangerButton", key.merged({"fill": Color("8f3a22"), "lower": Color("692815"), "border": HARM, "picture": "hazard_button"}, true), BONE, BLOCK, 19)
	_button(t, "PlateButton", key.merged({"picture": "queue_next", "picture_edge": Vector2(20, 20)}), BONE, BLOCK, 19)
	_button(t, "QuietButton", key.merged({"fill": Color(0, 0, 0, 0), "lower": Color(0, 0, 0, 0), "border": Color(STEEL, 0.55), "lip": Color(1, 1, 1, 0), "margin": Vector2(12, 6)}, true), FAINT, PLAIN, BODY)
	_button(t, "TagButton", key.merged({"margin": Vector2(12, 6)}, true), BONE, PLAIN, BODY)

	var panel := plate({"fill": Color(HULL, 0.96), "lower": Color(HULL_LOW, 0.98), "border": Color("4d553f"), "bolts": true, "wear": 14, "margin": 18})
	t.set_stylebox("panel", "PanelContainer", panel)
	t.set_stylebox("panel", "Panel", panel)
	for kind: String in ["PanelContainer", "Panel"]:
		_variant(t, "InsetPanel" if kind == "PanelContainer" else "InsetBox", kind, plate({"fill": Color("12150e"), "lower": Color("181c13"), "border": Color("3a4130"), "corner": 6.0, "lip": Color(0, 0, 0, 0.5)}))
		_variant(t, "HazardPanel" if kind == "PanelContainer" else "HazardBox", kind, plate({"fill": Color(HULL, 0.98), "lower": Color(HULL_LOW, 0.99), "border": HAZARD, "hazard": "top", "margin": Vector2(24, 24), "shadow": 14.0, "picture": "queue_next", "picture_edge": Vector2(20, 20)}))
		_variant(t, "BarePanel" if kind == "PanelContainer" else "BareBox", kind, StyleBoxEmpty.new())

	var tip := plate({"fill": Color("14170f"), "lower": Color("10130c"), "border": Color(HAZARD, 0.75), "corner": 6.0, "margin": Vector2(12, 9), "shadow": 6.0})
	t.set_stylebox("panel", "TooltipPanel", tip)
	t.set_color("font_color", "TooltipLabel", BONE)
	t.set_font_size("font_size", "TooltipLabel", BODY)

	for way: String in ["VScrollBar", "HScrollBar"]:
		var thin := Vector2(5, 0) if way == "VScrollBar" else Vector2(0, 5)
		t.set_stylebox("scroll", way, plate({"fill": Color("12150e"), "lower": Color("12150e"), "border": Color("333a2a"), "corner": 3.0, "border_width": 1.0, "lip": Color(0, 0, 0, 0), "margin": thin}))
		t.set_stylebox("grabber", way, plate({"fill": Color("5b644b"), "lower": Color("5b644b"), "border": STEEL, "corner": 3.0, "margin": thin}))
		t.set_stylebox("grabber_highlight", way, plate({"fill": HAZARD, "lower": HAZARD, "border": LAMP, "corner": 3.0, "margin": thin}))
		t.set_stylebox("grabber_pressed", way, plate({"fill": LAMP, "lower": LAMP, "border": LAMP, "corner": 3.0, "margin": thin}))

	t.set_stylebox("slider", "HSlider", plate({"fill": Color("12150e"), "lower": Color("12150e"), "border": Color("454d39"), "corner": 3.0, "margin": Vector2(4, 4)}))
	t.set_stylebox("grabber_area", "HSlider", plate({"fill": Color("b77d16"), "lower": Color("8e5f0d"), "border": Color(0, 0, 0, 0), "corner": 3.0, "margin": Vector2(4, 4)}))
	t.set_stylebox("grabber_area_highlight", "HSlider", plate({"fill": HAZARD, "lower": Color("b77d16"), "border": Color(0, 0, 0, 0), "corner": 3.0, "margin": Vector2(4, 4)}))
	t.set_icon("grabber", "HSlider", _knob(BONE))
	t.set_icon("grabber_highlight", "HSlider", _knob(LAMP))
	t.set_icon("grabber_disabled", "HSlider", _knob(STEEL))

	t.set_icon("checked", "CheckBox", _tick(true, false))
	t.set_icon("unchecked", "CheckBox", _tick(false, false))
	t.set_icon("checked_disabled", "CheckBox", _tick(true, true))
	t.set_icon("unchecked_disabled", "CheckBox", _tick(false, true))
	t.set_constant("h_separation", "CheckBox", 10)
	for state: String in ["normal", "pressed", "hover", "hover_pressed", "disabled"]:
		var bare := StyleBoxEmpty.new()
		bare.set_content_margin_all(4)
		t.set_stylebox(state, "CheckBox", bare)
	t.set_stylebox("focus", "CheckBox", _focus())
	t.set_font("font", "CheckBox", PLAIN)
	t.set_font_size("font_size", "CheckBox", BODY)
	for state: String in ["font_color", "font_pressed_color"]:
		t.set_color(state, "CheckBox", BONE)
	for state: String in ["font_hover_color", "font_hover_pressed_color"]:
		t.set_color(state, "CheckBox", LAMP)
	t.set_color("font_disabled_color", "CheckBox", Color("7f8370"))

	var well := plate({"fill": Color("12150e"), "lower": Color("181c13"), "border": Color("454d39"), "corner": 5.0, "margin": Vector2(10, 7)})
	t.set_stylebox("normal", "LineEdit", well)
	t.set_stylebox("focus", "LineEdit", _focus())
	t.set_color("font_color", "LineEdit", BONE)
	t.set_color("caret_color", "LineEdit", HAZARD)
	t.set_stylebox("background", "ProgressBar", well)
	t.set_stylebox("fill", "ProgressBar", plate({"fill": HAZARD, "lower": Color("b77d16"), "border": Color(0, 0, 0, 0), "corner": 5.0}))
	t.set_color("font_color", "ProgressBar", BONE)
	t.set_color("default_color", "RichTextLabel", BONE)
	t.set_font("bold_font", "RichTextLabel", BOLD)
	t.set_font("normal_font", "RichTextLabel", PLAIN)
	t.set_constant("separation", "HBoxContainer", 10)
	t.set_constant("separation", "VBoxContainer", 10)
	var rule := StyleBoxLine.new()
	rule.color = Color("4d553f")
	rule.thickness = 2
	t.set_stylebox("separator", "HSeparator", rule)
	return t


static func _label(t: Theme, name: String, font: Font, size: int, colour: Color) -> void:
	t.set_type_variation(name, "Label")
	t.set_font("font", name, font)
	t.set_font_size("font_size", name, size)
	t.set_color("font_color", name, colour)


static func _variant(t: Theme, name: String, base: String, style: StyleBox) -> void:
	t.set_type_variation(name, base)
	t.set_stylebox("panel", name, style)


static func _focus() -> PlateStyle:
	return plate({"fill": Color(0, 0, 0, 0), "lower": Color(0, 0, 0, 0), "border": BONE, "border_width": 2.0, "lip": Color(0, 0, 0, 0)})


static func _button(t: Theme, name: String, key: Dictionary, ink: Color, font: Font, size: int) -> void:
	if name != "Button":
		t.set_type_variation(name, "Button")
	var fill: Color = key.fill
	var low: Color = key.lower
	var solid := fill.a > 0.0
	t.set_stylebox("normal", name, plate(key))
	var painted: String = key.get("picture", "")
	var each := painted if painted.begins_with("steel") or painted.begins_with("amber") else ""
	t.set_stylebox("hover", name, plate(key.merged({
		"picture": each + "_hover" if each != "" else painted, "picture_tint": Color.WHITE if each != "" else Color(1.25, 1.2, 1.1),
		"fill": fill.lightened(0.14) if solid else Color(HAZARD, 0.13),
		"lower": low.lightened(0.14) if solid else Color(HAZARD, 0.13), "border": HAZARD if ink != PRINT else BONE, "border_width": 2.0}, true)))
	t.set_stylebox("pressed", name, plate(key.merged({
		"picture": each + "_pressed" if each != "" else painted, "picture_tint": Color.WHITE if each != "" else Color(0.75, 0.75, 0.75),
		"fill": low.darkened(0.12) if solid else Color(HAZARD, 0.25), "lower": fill.darkened(0.05) if solid else Color(HAZARD, 0.25),
		"border": HAZARD, "lip": Color(0, 0, 0, 0.35)}, true)))
	t.set_stylebox("hover_pressed", name, t.get_stylebox("pressed", name))
	t.set_stylebox("disabled", name, plate(key.merged({
		"picture": each + "_disabled" if each != "" else {"hazard_button": "steel_button_disabled", "queue_next": "queue_gap"}.get(painted, ""),
		"fill": Color(HULL, 0.8), "lower": Color(HULL, 0.8), "border": Color(STEEL, 0.45), "lip": Color(0, 0, 0, 0)}, true)))
	t.set_stylebox("focus", name, _focus())
	t.set_font("font", name, font)
	t.set_font_size("font_size", name, size)
	t.set_color("font_color", name, ink)
	t.set_color("font_focus_color", name, ink)
	t.set_color("font_pressed_color", name, ink)
	t.set_color("font_hover_color", name, ink if ink == PRINT else LAMP)
	t.set_color("font_hover_pressed_color", name, ink if ink == PRINT else LAMP)
	t.set_color("font_disabled_color", name, Color("8b907a"))


static func _knob(colour: Color) -> Texture2D:
	return picture(Vector2i(16, 26), func(p: Vector2) -> Color:
		var inside := p.x > 2 and p.x < 14 and p.y > 1 and p.y < 25
		if not inside:
			return Color(0, 0, 0, 0)
		if p.x < 3.5 or p.x > 12.5 or p.y < 2.5 or p.y > 23.5:
			return OUTLINE
		return OUTLINE if absf(p.x - 8) < 1 and p.y > 7 and p.y < 19 else colour)


static func _tick(on: bool, dim: bool) -> Texture2D:
	var ink := STEEL if dim else HAZARD
	return picture(Vector2i(24, 24), func(p: Vector2) -> Color:
		var edge := minf(minf(p.x, p.y), minf(24 - p.x, 24 - p.y))
		if edge < 1.5:
			return Color(0, 0, 0, 0)
		if edge < 3.5:
			return STEEL if not on else ink
		if on:
			var a := Geometry2D.get_closest_point_to_segment(p, Vector2(7, 12.5), Vector2(10.6, 16.4)).distance_to(p)
			var b := Geometry2D.get_closest_point_to_segment(p, Vector2(10.6, 16.4), Vector2(17.4, 7.6)).distance_to(p)
			var near := minf(a, b)
			if near < 2.4:
				return Color("12150e").lerp(ink, clampf(2.4 - near, 0, 1))
		return Color("12150e"))


## A small picture made pixel by pixel. Keep them small.
static func picture(size: Vector2i, colour_at: Callable) -> ImageTexture:
	var image := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	for y in size.y:
		for x in size.x:
			image.set_pixel(x, y, colour_at.call(Vector2(x + 0.5, y + 0.5)))
	return ImageTexture.create_from_image(image)


# ---- Lettering drawn by hand ----

static func width(words: String, size: int, font: Font = PLAIN) -> float:
	return font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x


## Draws one line. `at` is the left (or middle, or right) end of the baseline.
static func text(item: CanvasItem, at: Vector2, words: String, size: int, colour: Color, align := 0, font: Font = PLAIN) -> void:
	if align != 0:
		at.x -= width(words, size, font) * (0.5 if align == 1 else 1.0)
	item.draw_string(font, at.round() if font == PLAIN else at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size, colour)


static func stencil(item: CanvasItem, at: Vector2, words: String, size: int, colour: Color, align := 0) -> void:
	text(item, at, words, size, colour, align, letters(size))


## The stencil face to use at this size.
static func letters(size: int) -> Font:
	return STENCIL if size > 20 else BLOCK


## The same line with a dark edge, for writing over a picture.
static func text_edged(item: CanvasItem, at: Vector2, words: String, size: int, colour: Color, align := 0, font: Font = PLAIN, edge := 5) -> void:
	if align != 0:
		at.x -= width(words, size, font) * (0.5 if align == 1 else 1.0)
	if font != PLAIN and font != BOLD:
		for way: Vector2 in [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1), Vector2(-0.7, -0.7), Vector2(0.7, -0.7), Vector2(-0.7, 0.7), Vector2(0.7, 0.7)]:
			item.draw_string(font, at + way * edge * 0.5, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(OUTLINE, colour.a * 0.85))
	else:
		item.draw_string_outline(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size, edge, Color(OUTLINE, colour.a))
	item.draw_string(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size, colour)


## The largest size, up to `size`, at which one line fits a width.
static func fit(words: String, wide: float, size: int, smallest := 11, font: Font = PLAIN) -> int:
	while size > smallest and width(words, size, font) > wide:
		size -= 1
	return size


## Draws a title in stencil, on two lines if one would make it too small to read. `at` is
## the left end of the first baseline. Gives how much lower than usual the title ends.
static func title(item: CanvasItem, at: Vector2, words: String, wide: float, size: int, colour: Color) -> float:
	var one := fit(words, wide, size, 9, letters(size))
	if one >= mini(size, 14) or not words.contains(" "):
		stencil(item, at, words, one, colour)
		return 0.0
	# Broken at the space that leaves the two lines most alike.
	var best := -1
	for i in words.length():
		if words[i] == " " and (best < 0 or absi(2 * i - words.length()) < absi(2 * best - words.length())):
			best = i
	var lines := [words.left(best), words.substr(best + 1)]
	var each := mini(fit(lines[0], wide, 14, 9, BLOCK), fit(lines[1], wide, 14, 9, BLOCK))
	stencil(item, at - Vector2(0, 3), lines[0], each, colour)
	stencil(item, at + Vector2(0, each - 1), lines[1], each, colour)
	return each - 1.0


## Lays out a paragraph with numbers in bold.
## Gives {runs, height, lines, wide}. Draw it with `draw_flow`.
static func flow(words: String, wide: float, size: int, centred := false) -> Dictionary:
	var rows: Array = []
	var space := width(" ", size)
	for paragraph in words.split("\n"):
		var row: Array = []
		var x := 0.0
		for word in paragraph.split(" ", false):
			var strong := is_strong(word)
			var long := width(word, size, BOLD if strong else PLAIN)
			if x > 0.0 and x + long > wide:
				rows.append([row, x - space])
				row = []
				x = 0.0
			if not row.is_empty() and row.back().strong == strong:
				row.back().words += " " + word
			else:
				row.append({"x": x, "words": word, "strong": strong})
			# Measured whole, because words in a run are drawn closer than one by one.
			x = row.back().x + width(row.back().words, size, BOLD if strong else PLAIN) + space
		rows.append([row, maxf(x - space, 0.0)])
	var step := size * 1.22
	var runs: Array = []
	var widest := 0.0
	for i in rows.size():
		widest = maxf(widest, rows[i][1])
		for run: Dictionary in rows[i][0]:
			var left: float = (wide - rows[i][1]) / 2 if centred else 0.0
			runs.append({"at": Vector2(run.x + left, i * step + size * 1.0), "words": run.words, "strong": run.strong})
	return {"runs": runs, "height": rows.size() * step, "lines": rows.size(), "wide": widest, "size": size}


## The same, in letters small enough to keep it within a height.
static func flow_in(words: String, area: Vector2, size: int, smallest := 11) -> Dictionary:
	var laid := flow(words, area.x, size)
	while size > smallest and laid.height > area.y:
		size -= 1
		laid = flow(words, area.x, size)
	return laid


static func is_strong(word: String) -> bool:
	var bare := word.lstrip("(+-")
	return bare != "" and bare[0].is_valid_int()


static func draw_flow(item: CanvasItem, at: Vector2, laid: Dictionary, colour: Color, strong := Color(0, 0, 0, 0)) -> void:
	for run: Dictionary in laid.runs:
		var ink := strong if run.strong and strong.a > 0 else colour
		item.draw_string(BOLD if run.strong else PLAIN, (at + run.at).round(), run.words, HORIZONTAL_ALIGNMENT_LEFT, -1, laid.size, ink)
