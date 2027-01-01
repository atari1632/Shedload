--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Crystal Shard",
	text = "Anything straight that hits its front comes back to you.",
	armour = 15,
	resist = { explosive = -50 },
	drive = "legs",
	speed = 3,
	keeps = 1,
	mirror = true,
	scrap = 0,
	shape = "next",
	kind = "energy",
	damage = 15,
})
