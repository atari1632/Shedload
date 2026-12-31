--!strict
local rules = require("../rules")

return rules.enemy({
	name = "The Excavator",
	text = "The wheel is in front, so don't be. It drags in whatever is out of reach.",
	armour = 280,
	plating = 5,
	resist = { ballistic = 20, energy = -20 },
	drive = "tracks",
	speed = 2,
	keeps = 1,
	shield = true,
	scrap = 16,
	shape = "sweep",
	damage = 50,
	push = 1,
	second = { shape = "line", damage = 25, reach = 6, pull = 4 },
})
