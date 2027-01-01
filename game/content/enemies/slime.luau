--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Slime",
	text = "Bullets go straight through it. Comes apart into two when it's beaten, and each of those into two more. A big enough blast does for the lot.",
	class = "heavy",
	armour = 55,
	resist = { ballistic = 60, energy = -30, explosive = -30, chemical = 60 },
	drive = "legs",
	speed = 2,
	keeps = 1,
	splits = "Slimelet",
	into = 2,
	scrap = 4,
	drops = { "nozzle", "load", "cooling", "layer" },
	shape = "next",
	kind = "chemical",
	damage = 20,
	acid = 10,
	pool = 1,
})
