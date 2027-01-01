--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Bog Toad",
	text = "Jumps over whatever is in its way and lands beside you. What it's covered in is worse than the bite.",
	class = "light",
	armour = 45,
	resist = { ballistic = 30, energy = -20, explosive = -30, chemical = 70 },
	drive = "air",
	speed = 4,
	keeps = 1,
	scrap = 2,
	drops = { "springs", "belly", "load", "tread" },
	shape = "next",
	kind = "chemical",
	damage = 20,
	acid = 15,
})
