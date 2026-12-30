--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Mite",
	text = "Small, quick, and never the only one.",
	armour = 10,
	drive = "legs",
	speed = 4,
	keeps = 1,
	scrap = 0,
	shape = "next",
	damage = 10,
})
