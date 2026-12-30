--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Arc Pylon",
	text = "Bolted to the ground. Lightning down all four lanes, and you won't move after it.",
	class = "fixed",
	tier = 2,
	armour = 60,
	plating = 4,
	resist = { energy = 60, chemical = -30 },
	drive = "legs",
	keeps = 1,
	fixed = true,
	scrap = 4,
	drops = { "power", "lens", "load", "feed", "layer" },
	shape = "cross",
	kind = "energy",
	damage = 20,
	reach = 5,
	shock = true,
})
