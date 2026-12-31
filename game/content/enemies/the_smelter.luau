--!strict
local rules = require("../rules")

return rules.enemy({
	name = "The Smelter",
	text = "It climbed up here for the heat. It breathes fire on what's near, and throws it at what isn't.",
	armour = 290,
	plating = 5,
	resist = { chemical = 80, energy = -20 },
	drive = "legs",
	speed = 2,
	keeps = 2,
	scrap = 16,
	shape = "cone",
	kind = "chemical",
	damage = 40,
	reach = 4,
	fire = 3,
	second = { shape = "lob", kind = "chemical", damage = 35, near = 2, reach = 8, splash = 20, fire = 2 },
})
