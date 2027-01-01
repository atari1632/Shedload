--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Phoenix",
	text = "Leaves Ashes when it's beaten, and comes back out of them two turns later.",
	class = "light",
	armour = 40,
	resist = { chemical = 80, energy = -30 },
	drive = "air",
	speed = 5,
	keeps = 1,
	splits = "Ashes",
	into = 1,
	scrap = 3,
	drops = { "nozzle", "load", "belly", "engine" },
	shape = "next",
	kind = "chemical",
	damage = 25,
	fire = 1,
})
