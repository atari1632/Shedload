--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Arc Welder",
	text = "Trained to join things together. It works just as well the other way.",
	class = "light",
	armour = 60,
	resist = { energy = 50, explosive = -25 },
	drive = "legs",
	speed = 4,
	keeps = 1,
	scrap = 3,
	drops = { "power", "lens", "load", "head" },
	shape = "next",
	kind = "energy",
	damage = 40,
})
