--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Mine Crab",
	text = "Runs up and blows up. Also blows up when it's destroyed.",
	class = "light",
	armour = 20,
	resist = { explosive = -50 },
	drive = "legs",
	speed = 4,
	keeps = 1,
	bursts = true,
	scrap = 1,
	drops = { "load", "belly", "back", "calibre" },
	shape = "burst",
	kind = "explosive",
	damage = 40,
})
