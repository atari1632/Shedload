--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Storm Kite",
	text = "Flies in, lets off one bolt down the lane, and is gone again.",
	class = "light",
	armour = 35,
	resist = { energy = 60, ballistic = -30 },
	drive = "air",
	speed = 5,
	keeps = 3,
	scrap = 3,
	drops = { "power", "load", "springs", "back" },
	shape = "line",
	kind = "energy",
	damage = 25,
	reach = 4,
})
