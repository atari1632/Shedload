--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Mortar Cart",
	text = "Keeps its distance and drops shells on you.",
	armour = 4,
	drive = "wheels",
	speed = 3,
	keeps = 5,
	scrap = 3,
	shape = "lob",
	damage = 3,
	splash = 2,
	near = 2,
	reach = 7,
})
