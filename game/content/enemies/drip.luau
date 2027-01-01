--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Drip",
	text = "The last of it.",
	armour = 5,
	resist = { chemical = 60 },
	drive = "legs",
	speed = 4,
	keeps = 1,
	scrap = 0,
	shape = "next",
	kind = "chemical",
	damage = 5,
	acid = 5,
})
