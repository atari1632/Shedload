--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Geode",
	text = "Plain rock outside. Crack it and three shards get up, and straight shots bounce off the front of those.",
	class = "heavy",
	armour = 70,
	plating = 4,
	resist = { ballistic = 20, explosive = -40 },
	drive = "legs",
	speed = 2,
	keeps = 1,
	splits = "Crystal Shard",
	into = 3,
	scrap = 5,
	drops = { "lens", "plating", "power", "layer" },
	shape = "sweep",
	damage = 35,
	push = 1,
})
