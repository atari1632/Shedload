class_name Words
extends RefCounted
## What the rules' short names are called on screen.

const PARTS := {"body": "Body", "chassis": "Chassis", "left": "Left weapon", "right": "Right weapon"}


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
