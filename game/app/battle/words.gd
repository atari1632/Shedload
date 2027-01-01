class_name Words
extends RefCounted
## What the rules' short names are called on screen.

const PARTS := {"body": "Body", "chassis": "Chassis", "left": "Left weapon", "right": "Right weapon", "roof": "Roof gun"}
const DAMAGE := {"ballistic": "ballistic", "explosive": "explosive", "energy": "energy", "chemical": "chemical"}
## What's happened to a machine, and its icon.
const AILMENTS := {"acid": "ground_acid", "stuck": "fx_shock", "slow": "fx_foam", "mark": "fx_mark"}


## What the lads have to say when they're hit.
const MOANS: Array[String] = ["Oi!", "My back!", "Mind the paintwork!", "I'm on my break!", "To me! To me!", "That's my good leg!", "Not paid enough for this"]
const CARDBOARD: Array[String] = ["Ta-da!", "Over here!", "Psst!", "Look at me!"]
const HUNGRY: Array[String] = ["Still hungry", "You'll do", "No hard feelings"]
## And what a magpie says when it has helped itself.
const STOLEN: Array[String] = ["Mine!", "Finders keepers!", "Ooh, shiny!"]
const ROARS: Array[String] = ["RAAAR!", "Mrow!", "GRRR!", "Raaaaaaaa!"]


## What an attack does, in a few words: "30 ballistic damage, first thing within 7".
static func attack(a: Dictionary) -> String:
	if a.is_empty():
		return ""
	var much := "%d %s damage" % [a.damage, DAMAGE[a.kind]] if a.rounds == 1 else "%d rounds of %d %s damage" % [a.rounds, a.damage, DAMAGE[a.kind]]
	var where: String = {
		"next": "next tile",
		"sweep": "three tiles in front",
		"cone": "cone, %d deep" % a.reach,
		"line": "first thing within %d" % a.reach,
		"beam": "everything within %d" % a.reach,
		"cross": "all four lanes, %d long" % a.reach,
		"lob": "any tile %d to %d away" % [a.near, a.reach],
		"burst": "every tile around it",
		"track": "wherever you are, within %d and in sight" % a.reach,
		"corner": "first thing within %d, round one corner" % a.reach,
	}.get(a.shape, "")
	if a.mines:
		return "Lays a mine on any tile %d to %d away: %d %s damage to the first enemy to move within a tile of it" % [a.near, a.reach, a.damage * a.rounds, DAMAGE[a.kind]]
	var each: Array[String] = [much, where]
	if a.split: each.append("and to both sides")
	if a.falloff > 0: each.append("less further out")
	if a.splash > 0: each.append("%d beside it" % a.splash)
	if a.push > 0: each.append("shoves %d" % a.push)
	if a.pull > 0: each.append("drags %d" % a.pull)
	if a.through > 0: each.append("goes through %d" % a.through)
	if a.chain > 0: each.append("jumps to %d more" % a.chain)
	if a.pierce > 0: each.append("ignores %d plating" % a.pierce)
	if a.above: each.append("from above")
	if a.acid > 0: each.append("%d acid" % a.acid)
	if a.fire > 0: each.append("flames for %s" % count(a.fire, "turn"))
	if a.pool > 0: each.append("an acid pool for %s" % count(a.pool, "turn"))
	if a.smoke > 0: each.append("smoke for %s" % count(a.smoke, "turn"))
	if a.shock: each.append("stops it moving")
	if a.slow: each.append("halves its moves")
	if a.mark > 0: each.append("next hits do %d%% more" % a.mark)
	if a.web > 0: each.append("a web for %s" % count(a.web, "turn"))
	if a.tether > 0: each.append("holds you within %s" % count(a.tether, "tile"))
	if a.calls: each.append("and what gets out fights for you")
	if a.bayonet > 0: each.append("%d more next to you" % a.bayonet)
	return ", ".join(each)


## The same, short enough for a button: "3 x 14, 7 tiles".
static func attack_short(a: Dictionary) -> String:
	if a.is_empty():
		return ""
	var much := str(a.damage) if a.rounds == 1 else "%d x %d" % [a.rounds, a.damage]
	var where: String = {
		"next": "next tile", "sweep": "sweep", "cone": "cone of %d" % a.reach, "line": "%d tiles" % a.reach, "beam": "beam of %d" % a.reach,
		"cross": "four ways, %d" % a.reach, "lob": "lob %d to %d" % [a.near, a.reach], "burst": "all round", "corner": "corner, %d" % a.reach,
	}.get(a.shape, "%d tiles" % a.reach)
	return "%s damage, %s" % [much, where] if not a.mines else "%d mine, %d to %d" % [a.damage * a.rounds, a.near, a.reach]


## What a hazard on the ground does.
static func hazard(h: Dictionary) -> String:
	var turns := count(h.turns, "more turn")
	match h.what:
		"fire": return "Burning for %s. It hurts whatever stands in it, and heats up a mech." % turns
		"acid": return "Acid for %s. It eats into whatever stands in it." % turns
		"smoke": return "Smoke for %s. Nothing can see or shoot straight through it." % turns
		"oil": return "Oil for %s. Whoever follows you slides to a stop on it, and it burns, all of it at once." % turns
		"web": return "A web for %s. It's as far as you get this turn, and getting out takes all your moves. Fire burns it off." % turns
		"mine": return "Your mine. It hops at the first enemy to move within a tile of it. Don't tread on it." if h.ours else "One of their mines."
	return ""


## How a machine's tricks stand now. What they are is in its own description.
static func nature(unit: Dictionary) -> Array[String]:
	var all: Array[String] = []
	if unit.bubble > 0 and not unit.bubbled:
		all.append("No bubble now. It has another in %s." % count(unit.bubble_in, "turn"))
	if unit.covered:
		all.append("Covered: nothing that's fired hurts it. Deal with whatever is covering it, or shove one of them away.")
	if unit.dodged:
		all.append("It has dodged once this turn, and can't again.")
	if unit.grows != "":
		all.append("It's %s in %s." % [a(unit.grows), count(unit.grown, "more turn")])
	return all


## "a laser" or "an acid lobber".
static func a(name: String) -> String:
	return ("an " if name.left(1).to_lower() in ["a", "e", "i", "o", "u"] else "a ") + name


static func count(n: int, one: String) -> String:
	return "%d %s%s" % [n, one, "" if n == 1 else "s"]


## What would be lost, such as "3 body, 2 left weapon". Empty if nothing would be.
static func losses(lost: Dictionary) -> String:
	var each: Array[String] = []
	for part: String in PARTS:
		if lost.get(part, 0) > 0:
			each.append("%d %s" % [lost[part], PARTS[part].to_lower()])
	return ", ".join(each)
