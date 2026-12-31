class_name Biome
extends RefCounted
## What one kind of country looks like, and what the things in it are called. The rules
## know four kinds of ground and three things that stand on it, wherever a map is. This is
## what they turn out to be. Its pictures are in `ground/<biome>` and `props/<biome>`, and
## `BIOMES` in `art/pack.py` says which tiles they're made from.

const PLAIN := "grass"

## `ground` is what grass, road, mud and water are called, and `things` is scrub, trees and
## walls. `reach` is where the mech can go, where the usual colour wouldn't show. `air` is what drifts across the screen, if anything does: see `Weather`.
const ALL := {
	"grass": {"ground": ["Grass", "Road", "Mud", "Water"], "things": ["Scrub", "Tree", "Ruin"], "air": ""},
	"dunes": {"ground": ["Sand", "Old road", "Soft sand", "Tar"], "things": ["Thorns", "Tree or cactus", "Rock"], "air": "sand"},
	"coast": {"ground": ["Beach", "Boardwalk", "Wet silt", "Sea"], "things": ["Dune grass", "Palm", "Rock"], "air": "", "reach": Color("1c7391")},
	"snow": {"ground": ["Snow", "Cleared road", "Slush", "Icy water"], "things": ["Frozen scrub", "Fir", "Rock and ice"], "air": "snow", "reach": Color("1c7391")},
	"city": {"ground": ["Pavement", "Road", "Rubble", "Canal"], "things": ["Hedge and litter", "Tree or post", "Ruin"], "air": ""},
	"bog": {"ground": ["Moss", "Boards", "Black mud", "Acid"], "things": ["Reeds", "Giant toadstool", "Ruin"], "air": "spores"},
	"moor": {"ground": ["Heather", "Track", "Peat", "Black water"], "things": ["Gorse", "Tree or pole", "Standing stone"], "air": "rain"},
	"mine": {"ground": ["Bare rock", "Haul road", "Spoil", "Deep water"], "things": ["Rubble", "Crystal or pillar", "Boulder"], "air": "dust"},
	"ash": {"ground": ["Ash", "Old road", "Hot cinders", "Lava"], "things": ["Burnt scrub", "Burnt tree", "Black rock"], "air": "embers"},
	"works": {"ground": ["Steel plate", "Works road", "Oily floor", "Coolant"], "things": ["Scrap", "Tall machinery", "Machine"], "air": "sparks"},
}


static func of(id: String) -> Dictionary:
	return ALL.get(id, ALL[PLAIN])


## Whichever of its pictures there are: this one's own, or the plain one's.
static func look(id: String) -> String:
	return id if Art.has("ground/%s/grass" % id) else PLAIN


## The colour to say it in.
static func tint(area: Dictionary) -> Color:
	return Look.HEAT if area.cooling < 0 else Look.GUARD


## What's unusual about an area: "Hot. You lose 4 less heat every turn." Often nothing.
static func words(area: Dictionary) -> Array[String]:
	var all: Array[String] = []
	if area.cooling > 0:
		all.append("Cold. You lose %d more heat every turn." % area.cooling)
	elif area.cooling < 0:
		all.append("Hot. You lose %d less heat every turn." % -area.cooling)
	if area.sight < area.usual_sight:
		all.append("Dark. They only notice you within %d tiles, not %d." % [area.sight, area.usual_sight])
	elif area.sight > area.usual_sight:
		all.append("Open. They notice you from %d tiles away, not %d." % [area.sight, area.usual_sight])
	return all
