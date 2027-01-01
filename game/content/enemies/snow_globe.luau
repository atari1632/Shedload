--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Snow Globe",
	text = "The glass takes one whole shot, then it blows another. Two weapons are better than one big one.",
	class = "gun",
	armour = 40,
	resist = { energy = 30, explosive = -30 },
	drive = "legs",
	speed = 3,
	keeps = 4,
	bubble = 2,
	scrap = 3,
	drops = { "lens", "cooling", "power", "type" },
	shape = "lob",
	kind = "energy",
	damage = 20,
	near = 2,
	reach = 6,
	splash = 10,
	slow = true,
})
