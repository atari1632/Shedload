class_name Words
extends RefCounted
## What the rules' short names are called on screen.

const PARTS := {"body": "Body", "chassis": "Chassis", "left": "Left weapon", "right": "Right weapon"}

const KINDS := {"body": "Body", "chassis": "Chassis", "weapon": "Weapon"}
const DIALS := {
	"firepower": "Firepower", "reload": "Reload", "range": "Range", "heat": "Heat", "speed": "Speed", "capacity": "Capacity",
	"grip": "Grip", "armour": "Armour", "cooling": "Cooling", "heat_limit": "Heat limit", "weight": "Weight",
}


## What a dial comes to: "3 damage".
static func dial(d: Dictionary) -> String:
	match d.id:
		"firepower": return "%d damage" % d.value
		"reload": return "Every turn" if d.value == 0 else "Waits %s" % count(d.value, "turn")
		"range": return count(d.value, "tile")
		"heat": return "%d a shot" % d.value
		"speed": return count(d.value, "move")
		"capacity": return "Carries %d" % d.value
		"grip": return "Normal" if d.value == 0 else "%+d" % d.value
		"cooling": return "%d a turn" % d.value
	return str(d.value)


## A part's own numbers in one line.
static func facts(item: Dictionary) -> String:
	var each: Array[String] = []
	for fact: Dictionary in item.facts:
		if fact.id in ["each_turn", "heat_each_turn"]:
			continue
		if fact.id == "reload":
			each.append("Fires every turn" if fact.value == 0 else "Reload %s" % fact.words)
		else:
			each.append("%s %s" % [fact.name, fact.words])
	return ", ".join(each)


## What an attack does, in a few words: "3 damage, first thing in a line of 7".
static func attack(a: Dictionary) -> String:
	if a.is_empty():
		return ""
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
	}.get(a.shape, "")
	var extra := ""
	if a.falloff > 0:
		extra += ", less further out"
	if a.splash > 0:
		extra += ", %d beside it" % a.splash
	if a.push > 0:
		extra += ", shoves %d" % a.push
	if a.pull > 0:
		extra += ", drags %d" % a.pull
	if a.through > 0:
		extra += ", and %d more behind it" % a.through
	return "%d damage, %s%s" % [a.damage, where, extra]


static func count(n: int, one: String) -> String:
	return "%d %s%s" % [n, one, "" if n == 1 else "s"]


## What would be lost, such as "3 body, 2 left weapon". Empty if nothing would be.
static func losses(lost: Dictionary) -> String:
	var each: Array[String] = []
	for part: String in PARTS:
		if lost.get(part, 0) > 0:
			each.append("%d %s" % [lost[part], PARTS[part].to_lower()])
	return ", ".join(each)
