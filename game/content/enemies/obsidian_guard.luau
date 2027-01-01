--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Obsidian Guard",
	text = "Polished in front. Anything straight that hits it there comes back to you. Go round, or drop something on it.",
	class = "heavy",
	armour = 70,
	plating = 3,
	resist = { energy = 40, explosive = -40 },
	drive = "legs",
	speed = 2,
	keeps = 1,
	mirror = true,
	scrap = 5,
	drops = { "lens", "plating", "layer", "body" },
	shape = "sweep",
	damage = 40,
})
