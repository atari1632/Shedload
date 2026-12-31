--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Tadpole",
	text = "It'll be a Bog Toad one day, if you let it.",
	armour = 15,
	drive = "hover",
	speed = 4,
	keeps = 1,
	scrap = 0,
	shape = "next",
	kind = "chemical",
	damage = 10,
	acid = 5,
})
