--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Mortar Cart",
	text = "Keeps its distance and drops shells on you.",
	armour = 40,
	resist = { ballistic = -25 },
	drive = "wheels",
	speed = 3,
	keeps = 5,
	scrap = 3,
	shape = "lob",
	kind = "explosive",
	damage = 30,
	splash = 20,
	near = 2,
	reach = 7,
})
