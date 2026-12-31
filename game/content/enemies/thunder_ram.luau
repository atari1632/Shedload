--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Thunder Ram",
	text = "Puts its head down and doesn't lift it again. Get round behind.",
	class = "heavy",
	armour = 100,
	plating = 4,
	resist = { energy = 50, explosive = -20 },
	drive = "legs",
	speed = 4,
	keeps = 1,
	shield = true,
	scrap = 5,
	drops = { "plating", "power", "chassis", "layer", "head" },
	shape = "sweep",
	kind = "energy",
	damage = 30,
	push = 2,
})
