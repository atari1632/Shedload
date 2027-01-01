class_name Noises
extends RefCounted
## Which sound goes with what in a battle. A shot sounds like its shape and its kind of
## damage, so a new weapon needs no sound of its own.
##
##     Noises.shot("line", "energy")      ## "shot_zap"
##     Noises.event(e)                    ## What an event sounds like, or ""

## Swung or slammed, whatever it's loaded with.
const BY_HAND := {"sweep": "shot_swing", "next": "shot_slam"}
## By kind of damage, then by shape. `""` is every other shape.
const SHOTS := {
	"ballistic": {"": "shot_gun", "cone": "shot_scatter", "beam": "shot_rail", "lob": "shot_cannon"},
	"explosive": {"": "shot_rocket", "lob": "shot_mortar", "burst": "blast"},
	"energy": {"": "shot_zap", "beam": "shot_laser", "cone": "shot_hum"},
	"chemical": {"": "shot_spray", "lob": "shot_gloop"},
}
## By what did it.
const HITS := {
	"ballistic": "hit_metal", "explosive": "blast", "energy": "hit_energy", "chemical": "hit_acid",
	"acid": "hit_acid", "burnt": "hit_acid", "bumped": "hit_bump", "overheated": "too_hot", "soaked": "splash",
}
const LAID := {"fire": "lay_fire", "acid": "lay_acid", "smoke": "lay_smoke", "oil": "lay_oil", "mine": "lay_mine", "web": "shot_gloop"}
## Oil has no sound here, because laying it makes one.
const TRICKS := {
	"smoke": "shot_mortar", "mine": "shot_mortar", "decoy": "shot_mortar", "winch": "winch", "pulse": "shot_zap", "oil": "", "dome": "dome",
	"flush": "flush", "turbo": "jets", "jump": "jets", "anchor": "anchor", "ram": "jets", "overdrive": "overdrive", "mend": "repair",
}
## What an area does, when it comes round.
const ROUND := {"tide": "splash", "storm": "jets", "rain": "shot_spray", "eruption": "blast", "wires": "shot_zap"}
const DRIVES := {"legs": "step_legs", "wheels": "step_wheels", "tracks": "step_tracks", "hover": "step_hover", "air": "step_air"}
## Those that are heard once a tile. The others run until the machine stops.
const STEPS: Array[String] = ["step_legs", "step_lads"]
## Everything that always sounds the same.
const EVENTS := {
	"blocked": "hit_blocked", "wrecked": "wrecked", "overheated": "too_hot", "crushed": "tree_falls", "felled": "tree_falls", "jumped": "shot_zap", "swept": "jets",
	"collided": "hit_bump", "drowned": "splash", "burst": "blast", "opened": "cache", "woke": "wakes", "arrived": "arrives", "hatched": "wakes",
	"fell": "wrecked", "grew": "wakes", "popped": "hit_energy", "bubbled": "dome", "dodged": "step_air", "slid": "step_air", "returned": "shot_zap", "freed": "hit_metal", "learnt": "wakes",
	"turned": "hungry", "took": "picked_up", "stole": "stolen", "mended": "repair", "survived": "dome",
}


static func shot(shape: String, kind: String) -> String:
	var each: Dictionary = SHOTS.get(kind, SHOTS.ballistic)
	return BY_HAND.get(shape, each.get(shape, each[""]))


static func event(e: Dictionary) -> String:
	match e.type:
		"fired": return shot(e.shape, e.kind)
		"hit": return HITS.get(e.how, "hit_metal") if e.amount > 0 else "hit_blocked"
		"laid": return LAID.get(e.what, "")
		"came_round": return ROUND.get(e.what, "")
		"used": return TRICKS.get(e.trick, "")
		"dropped": return "drop_rare" if Kit.one(e.piece).get("rare", false) else "drop"
	return EVENTS.get(e.type, "")


## What a machine sounds like on the move.
static func going(unit: Dictionary) -> String:
	if not unit.rig.is_empty() and unit.rig.chassis.look == "lads":
		return "step_lads"
	return DRIVES.get(unit.drive, "")


## How high a machine sounds. Big ones are deeper.
static func pitch(unit: Dictionary) -> float:
	var armour: int = unit.full.values().reduce(func(a: int, b: int) -> int: return a + b, 0)
	return clampf(1.25 - armour / 700.0, 0.8, 1.25)
