--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Anchor Crab",
	text = "Throws its anchor and hauls you in. Mind what lies between you.",
	class = "heavy",
	armour = 80,
	plating = 4,
	resist = { ballistic = 20, energy = -40 },
	drive = "legs",
	speed = 2,
	keeps = 3,
	scrap = 4,
	drops = { "plating", "layer", "head", "chassis", "type" },
	shape = "line",
	damage = 25,
	reach = 4,
	pull = 3,
})
