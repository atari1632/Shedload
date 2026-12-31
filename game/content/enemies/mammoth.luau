--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Mammoth",
	text = "It was never extinct, only switched off. Tusks one turn, a blizzard the next.",
	armour = 240,
	plating = 5,
	resist = { ballistic = 20, chemical = -30 },
	drive = "legs",
	speed = 3,
	keeps = 2,
	scrap = 12,
	shape = "sweep",
	damage = 45,
	push = 3,
	second = { shape = "cone", kind = "energy", damage = 25, reach = 4, slow = true },
})
