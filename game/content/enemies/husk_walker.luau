--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Husk Walker",
	text = "Walks up and swings at the three tiles in front of it.",
	armour = 5,
	drive = "legs",
	speed = 3,
	keeps = 1,
	scrap = 3,
	shape = "sweep",
	damage = 4,
})
