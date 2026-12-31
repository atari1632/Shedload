--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Dust Buggy",
	text = "Never stops moving, and never stops shooting. Lead it into a corner.",
	class = "gun",
	armour = 40,
	resist = { explosive = -30 },
	drive = "wheels",
	speed = 5,
	keeps = 3,
	scrap = 3,
	drops = { "engine", "tread", "feed", "barrel", "type" },
	shape = "line",
	damage = 10,
	rounds = 2,
	reach = 5,
})
