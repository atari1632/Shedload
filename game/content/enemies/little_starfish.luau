--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Little Starfish",
	text = "A third of a starfish, and just as annoyed.",
	armour = 15,
	drive = "legs",
	speed = 3,
	keeps = 1,
	scrap = 0,
	shape = "next",
	damage = 15,
})
