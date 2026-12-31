--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Half-Made",
	text = "No head, no arms to speak of, and already at work.",
	armour = 20,
	drive = "legs",
	speed = 4,
	keeps = 1,
	scrap = 0,
	shape = "next",
	damage = 20,
})
