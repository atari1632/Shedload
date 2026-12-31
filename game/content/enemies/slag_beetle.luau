--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Slag Beetle",
	text = "A shell of rock with something hot under it. Small rounds don't get as far as the rock.",
	class = "heavy",
	armour = 100,
	plating = 7,
	resist = { chemical = 60, explosive = -30 },
	drive = "legs",
	speed = 2,
	keeps = 1,
	scrap = 5,
	drops = { "plating", "layer", "chassis", "cooling" },
	shape = "cone",
	kind = "chemical",
	damage = 30,
	reach = 2,
	fire = 2,
})
