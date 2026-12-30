--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Flame Dog",
	text = "Runs in and breathes fire over everything in front of it. The grass burns for a while.",
	class = "light",
	armour = 40,
	resist = { chemical = 50, energy = -25 },
	drive = "legs",
	speed = 4,
	keeps = 2,
	scrap = 2,
	drops = { "nozzle", "feed", "load", "cooling", "type" },
	shape = "cone",
	kind = "chemical",
	damage = 20,
	reach = 3,
	falloff = 5,
	fire = 2,
})
