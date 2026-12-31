--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Kraken",
	text = "Eight arms and a bad temper. One turn it grabs you from across the water, the next it hits everything in front of it.",
	armour = 220,
	plating = 2,
	resist = { chemical = 30, energy = -30 },
	drive = "hover",
	speed = 3,
	keeps = 2,
	scrap = 12,
	shape = "line",
	damage = 20,
	reach = 7,
	pull = 5,
	second = { shape = "cone", damage = 45, reach = 2, push = 2 },
})
