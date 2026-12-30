class_name Coats
extends RefCounted
## The colours your mech can be painted. Each is made from the yellow in the pictures, so
## none of them needs painting.
##
##     Coats.on = "midnight"      ## what your mech wears from now on
##     var sheet := Coats.picture("machines/body_hauler_front", Coats.on)

## The hue it turns into, and what the colour and brightness are multiplied by.
const ALL := {
	"": {"name": "Site Yellow"},
	"army_green": {"name": "Army Green", "hue": 0.22, "colour": 0.68, "light": 0.66},
	"midnight": {"name": "Midnight", "hue": 0.63, "colour": 0.42, "light": 0.42},
	"arctic": {"name": "Arctic", "hue": 0.55, "colour": 0.09, "light": 1.12},
	"harbour_blue": {"name": "Harbour Blue", "hue": 0.58, "colour": 0.85, "light": 0.82},
	"desert": {"name": "Desert", "hue": 0.095, "colour": 0.46, "light": 0.92},
	"bubblegum": {"name": "Bubblegum", "hue": 0.93, "colour": 0.56, "light": 1.08},
	"grape": {"name": "Grape", "hue": 0.76, "colour": 0.66, "light": 0.78},
}

static var on := ""
static var _made := {}


## A picture in one of these colours, or null if there's no such picture.
static func picture(path: String, coat: String) -> Texture2D:
	var sheet := Art.picture(path)
	if sheet == null or not ALL.get(coat, {}).has("hue"):
		return sheet
	var key := [path, coat]
	if not _made.has(key):
		_made[key] = _painted(sheet, ALL[coat])
	return _made[key]


static func forget() -> void:
	_made.clear()


static func _painted(sheet: Texture2D, coat: Dictionary) -> Texture2D:
	var image := sheet.get_image()
	if image.is_compressed():
		image.decompress()
	image.convert(Image.FORMAT_RGBA8)
	var pixels := image.get_data().to_int32_array()
	var turned := {}      # Pixel art has few colours, so each is worked out once.
	for i in pixels.size():
		var was := pixels[i]
		if not turned.has(was):
			turned[was] = _turn(was, coat)
		pixels[i] = turned[was]
	return ImageTexture.create_from_image(Image.create_from_data(image.get_width(), image.get_height(), false, Image.FORMAT_RGBA8, pixels.to_byte_array()))


## One pixel, as red, green, blue and alpha from its lowest byte up.
static func _turn(pixel: int, coat: Dictionary) -> int:
	var was := Color8(pixel & 255, pixel >> 8 & 255, pixel >> 16 & 255)
	if pixel >> 24 & 255 == 0 or was.h < 0.06 or was.h > 0.17 or was.s < 0.42:
		return pixel
	var now := Color.from_hsv(fposmod(coat.hue + (was.h - 0.1) * 0.25, 1.0), minf(was.s * coat.colour, 1.0), minf(was.v * coat.light, 1.0))
	return now.r8 | now.g8 << 8 | now.b8 << 16 | (pixel & ~0xffffff)
