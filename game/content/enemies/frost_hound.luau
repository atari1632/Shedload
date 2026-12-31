--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Frost Hound",
	text = "Runs you down and bites. The cold gets into your legs, and the next turn you go half as far.",
	class = "light",
	armour = 40,
	resist = { chemical = -50, energy = 20 },
	drive = "legs",
	speed = 5,
	keeps = 1,
	scrap = 2,
	drops = { "tread", "springs", "cooling", "engine" },
	shape = "next",
	damage = 25,
	slow = true,
})
