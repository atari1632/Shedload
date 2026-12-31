--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Sun Mirror",
	text = "Bolted down where it can see for miles. Its beam goes through everything on the way to you.",
	class = "fixed",
	armour = 50,
	plating = 3,
	resist = { energy = 60, ballistic = -30 },
	drive = "legs",
	keeps = 1,
	fixed = true,
	scrap = 3,
	drops = { "lens", "power", "load", "cooling" },
	shape = "beam",
	kind = "energy",
	damage = 25,
	reach = 9,
})
