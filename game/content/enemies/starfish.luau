--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Starfish",
	text = "Cut one up and you have three.",
	class = "heavy",
	armour = 60,
	plating = 2,
	resist = { ballistic = 40, chemical = -40, energy = -20 },
	drive = "legs",
	speed = 2,
	keeps = 1,
	splits = "Little Starfish",
	into = 3,
	scrap = 3,
	drops = { "plating", "layer", "tread", "head" },
	shape = "sweep",
	damage = 30,
})
