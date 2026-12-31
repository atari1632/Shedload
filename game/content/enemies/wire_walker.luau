--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Wire Walker",
	text = "Tall enough to step over a hedge. Its beam goes through the next one.",
	class = "gun",
	armour = 50,
	resist = { energy = 50, explosive = -30 },
	drive = "legs",
	speed = 3,
	keeps = 5,
	scrap = 4,
	drops = { "lens", "feed", "power", "extra", "type" },
	shape = "beam",
	kind = "energy",
	damage = 25,
	reach = 7,
})
