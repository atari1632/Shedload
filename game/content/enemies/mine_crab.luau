--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Mine Crab",
	text = "Runs up and blows up. Also blows up when it's destroyed.",
	armour = 2,
	drive = "legs",
	speed = 4,
	keeps = 1,
	bursts = true,
	scrap = 2,
	shape = "burst",
	damage = 4,
})
