class_name Kit
extends RefCounted
## Every component there is, by its id, as `game.catalogue()` gives them, and the words
## for what one does.
##
##     Kit.one("drum").name                ## "Drum"
##     for line in Kit.lines("drum"): ...  ## {words, good}: "+6 holds", 1

const SIZES := {"light": "Light", "medium": "Medium", "heavy": "Heavy"}
const DAMAGE := {"ballistic": "Ballistic", "explosive": "Explosive", "energy": "Energy", "chemical": "Acid and fire"}
## The lights that go with them.
const COLOURS := {"ballistic": Color("d9b56a"), "explosive": Color("f28a3c"), "energy": Color("6fd3ee"), "chemical": Color("8ddb4e")}
const SHAPES := {
	"next": "Hits the next tile", "sweep": "Sweeps three tiles in front", "cone": "Sprays a cone", "line": "Fires straight", "beam": "Goes through everything in line",
	"cross": "Fires four ways", "lob": "Lobs over anything", "burst": "Hits every tile around", "track": "Follows its target", "corner": "Fires round one corner",
}
const ARCS := {"ahead": "", "side": "Can also turn to its own side", "wide": "Turns to three sides", "every": "Points any way"}

const DRIVES := {
	"wheels": "Fast on a road. Turning is cheap, but scrub and ledges stop it", "tracks": "Ignores mud and crushes scrub, but every turn costs a move",
	"legs": "Turns for nothing and climbs ledges", "hover": "Goes over water and mud alike. Ledges stop it",
}
## What each gadget does. `power` and `reach` are its own numbers.
const TRICKS := {
	"turbo": "{power} more moves, but nothing fires", "jump": "Up to {reach} tiles over anything. Shoves whoever's beside it, {power} damage",
	"smoke": "Smoke up to {reach} tiles off, for {power} turns", "mine": "A mine on the next tile, {power} damage",
	"mend": "Mends {power} armour on the worst part", "winch": "Drags in the first thing within {reach} tiles, or you to it",
	"oil": "Oil all round you, for {power} turns", "decoy": "Stands up a decoy within {reach} tiles",
	"dome": "Takes the next {power} damage this turn", "pulse": "Whoever's next to you can't shoot or move, {power} damage",
	"overdrive": "Loads every weapon to fire again", "flush": "Loses all its heat", "anchor": "No moves, no shoves, and 30% less damage this turn",
	"ram": "Charges up to {reach} tiles ahead. {power} damage, and 10 more a tile",
}

static var all := {}
## Their ids in order: by place, then as the scripts have them.
static var order: Array[String] = []


static func fill(catalogue: Dictionary) -> void:
	all.clear()
	order.clear()
	for each: Dictionary in catalogue.components:
		all[each.id] = each
		order.append(each.id)


static func one(id: String) -> Dictionary:
	return all.get(id, {})


static func title(id: String) -> String:
	return one(id).get("name", id)


static func icon(id: String) -> Texture2D:
	return Thumb.icon(id)


## "Light or medium", or "Any size".
static func sizes(id: String) -> String:
	var each: Array = one(id).sizes
	if each.size() == SIZES.size() or each.is_empty():
		return "Any size"
	return SIZES[each[0]] if each.size() == 1 else "%s or %s" % [SIZES[each[0]], SIZES[each[1]].to_lower()]


## What it does, a line at a time: {words, good}. `good` is above 0 if that's welcome.
static func lines(id: String) -> Array[Dictionary]:
	var part := one(id)
	var made: Array[Dictionary] = []
	if part.drive != "":
		made.append({"words": DRIVES[part.drive], "good": 0})
	if part.does != "":
		var own := {}
		for add: Dictionary in part.adds:
			own[add.id] = add.value
		made.append({"words": TRICKS[part.does].format({"power": own.get("damage", 0), "reach": own.get("reach", 0)}), "good": 1})
		made.append({"words": "Ready again in %s" % Words.count(own.get("reload", 0) + 1, "turn"), "good": 0})
		if own.has("heat"):
			made.append({"words": "Heat %+d" % own.heat, "good": -1})
	if part.shape != "":
		made.append({"words": SHAPES[part.shape], "good": 0})
	if part.damage != "":
		made.append({"words": "%s damage" % DAMAGE[part.damage], "good": 0})
	if part.arc != "" and ARCS[part.arc] != "":
		made.append({"words": ARCS[part.arc], "good": 1})
	for add: Dictionary in part.adds:
		if part.does != "" and add.id in ["damage", "reach", "reload", "heat"]:
			continue
		match add.unit:
			"!": made.append({"words": add.name if add.value > 0 else "Not: " + add.name.to_lower(), "good": add.good})
			_: made.append({"words": "%s %+d%s" % [add.name, add.value, add.unit], "good": add.good})
	return made


## What a gadget does, from the battle's own view of it.
static func trick(gadget: Dictionary) -> String:
	return TRICKS[gadget.trick].format(gadget)


## The same in one line, as much of it as goes on a card.
static func about(id: String) -> String:
	var all: Array = lines(id).map(func(l: Dictionary) -> String: return l.words)
	return ", ".join(all) if all.size() <= 6 else ", ".join(all.slice(0, 5)) + " and more"


## A little box, for somebody who has a component on them.
static func crate(on: CanvasItem, middle: Vector2) -> void:
	var area := Rect2(middle - Vector2(8, 7), Vector2(16, 14))
	on.draw_rect(area.grow(2), Look.OUTLINE)
	on.draw_rect(area, Color("a9824f"))
	on.draw_rect(Rect2(area.position, Vector2(16, 4)), Color("d2a868"))
	on.draw_rect(Rect2(middle - Vector2(2, 4), Vector2(4, 6)), Look.HAZARD)


## What marks something rare.
static func star(on: CanvasItem, middle: Vector2, big: float) -> void:
	for grown: Array in [[big + 3.0, Look.OUTLINE], [big, Look.HAZARD]]:
		var points := PackedVector2Array()
		for i in 10:
			points.append(middle + Vector2.from_angle(-PI / 2 + i * PI / 5) * (grown[0] if i % 2 == 0 else grown[0] * 0.48))
		on.draw_colored_polygon(points, grown[1])
