--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Traffic Light",
	text = "Red all four ways. Every lane from it is covered, so cross at a corner.",
	class = "fixed",
	armour = 60,
	plating = 4,
	resist = { energy = 40, ballistic = -20 },
	drive = "legs",
	keeps = 1,
	fixed = true,
	scrap = 3,
	drops = { "lens", "power", "load", "system" },
	shape = "cross",
	kind = "energy",
	damage = 25,
	reach = 8,
})
