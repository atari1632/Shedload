--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Commuter",
	text = "Late, and it's your fault.",
	armour = 10,
	drive = "legs",
	speed = 4,
	keeps = 1,
	scrap = 0,
	shape = "next",
	damage = 15,
})
