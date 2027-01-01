--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Slimelet",
	text = "Half a Slime. There are halves of these as well.",
	armour = 20,
	resist = { ballistic = 50, energy = -30, explosive = -30, chemical = 60 },
	drive = "legs",
	speed = 3,
	keeps = 1,
	splits = "Drip",
	into = 2,
	scrap = 0,
	shape = "next",
	kind = "chemical",
	damage = 10,
	acid = 5,
})
