class_name Coats
extends RefCounted
## The colours your mech can be painted. Each is made from the yellow in the palette.
##
##     Coats.on = "midnight"      ## what your mech wears from now on

## The hue it turns into, and what the colour and brightness are multiplied by.
const ALL := {
	"": {"name": "Site Yellow"},
	"army_green": {"name": "Army Green", "hue": 0.22, "colour": 0.68, "light": 0.60},
	"midnight": {"name": "Midnight", "hue": 0.63, "colour": 0.55, "light": 0.34},
	"arctic": {"name": "Arctic", "hue": 0.55, "colour": 0.09, "light": 1.05},
	"harbour_blue": {"name": "Harbour Blue", "hue": 0.58, "colour": 0.85, "light": 0.78},
	"desert": {"name": "Desert", "hue": 0.095, "colour": 0.46, "light": 0.90},
	"bubblegum": {"name": "Bubblegum", "hue": 0.93, "colour": 0.56, "light": 1.05},
	"grape": {"name": "Grape", "hue": 0.76, "colour": 0.72, "light": 0.70},
}

static var on := ""


## The yellow, or a darker shade of it, in one of these colours.
static func colour(was: Color, coat: String) -> Color:
	var how: Dictionary = ALL.get(coat, {})
	if not how.has("hue"):
		return was
	return Color.from_hsv(how.hue, minf(was.s * how.colour, 1.0), minf(was.v * how.light, 1.0))
