--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Crystal Gun",
	text = "Whatever they were digging for down here, it makes a good lens.",
	class = "gun",
	armour = 60,
	plating = 2,
	resist = { energy = 60, ballistic = -20 },
	drive = "legs",
	speed = 2,
	keeps = 6,
	scrap = 4,
	drops = { "lens", "power", "extra", "load", "type" },
	shape = "beam",
	kind = "energy",
	damage = 30,
	reach = 8,
})
