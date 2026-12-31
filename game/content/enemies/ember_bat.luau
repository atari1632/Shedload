--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Ember Bat",
	text = "Comes out of the smoke, breathes on you, and goes back into it.",
	class = "light",
	armour = 40,
	resist = { chemical = 70, energy = -30 },
	drive = "air",
	speed = 5,
	keeps = 2,
	scrap = 3,
	drops = { "nozzle", "springs", "load", "cooling" },
	shape = "cone",
	kind = "chemical",
	damage = 20,
	reach = 2,
	fire = 2,
})
