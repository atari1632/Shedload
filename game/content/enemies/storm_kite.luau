--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Storm Kite",
	text = "Lets off one bolt down the lane. The wind takes it out of the way of the first straight shot each turn.",
	class = "light",
	armour = 35,
	resist = { energy = 60, ballistic = -30 },
	drive = "air",
	speed = 5,
	keeps = 3,
	dodges = true,
	scrap = 3,
	drops = { "power", "load", "springs", "back" },
	shape = "line",
	kind = "energy",
	damage = 25,
	reach = 4,
})
