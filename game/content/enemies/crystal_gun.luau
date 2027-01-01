--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Crystal Gun",
	text = "Whatever they were digging for down here, it makes a good lens. The dark is no trouble to it.",
	class = "gun",
	armour = 60,
	plating = 2,
	resist = { ballistic = 20, energy = 60, explosive = -30 },
	drive = "legs",
	speed = 2,
	keeps = 6,
	scrap = 4,
	drops = { "lens", "power", "extra", "load", "type" },
	shape = "beam",
	kind = "energy",
	sees = true,
	damage = 30,
	reach = 8,
})
