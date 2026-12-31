--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Number Nine",
	text = "The last tram. It rams its way down one line, then opens fire down every street at once.",
	armour = 240,
	plating = 4,
	resist = { ballistic = 20, energy = -25 },
	drive = "tracks",
	speed = 3,
	keeps = 3,
	scrap = 14,
	shape = "beam",
	damage = 35,
	push = 2,
	reach = 6,
	second = { shape = "cross", damage = 15, rounds = 2, reach = 8 },
})
