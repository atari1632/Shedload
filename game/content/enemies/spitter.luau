--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Spitter",
	text = "Spits acid that lies where it lands, and eats through whatever stands in it.",
	class = "gun",
	armour = 40,
	resist = { chemical = 60, explosive = -30 },
	drive = "legs",
	speed = 3,
	keeps = 4,
	scrap = 3,
	drops = { "nozzle", "feed", "load", "layer", "type" },
	shape = "lob",
	kind = "chemical",
	damage = 10,
	near = 2,
	reach = 6,
	acid = 15,
	pool = 3,
})
