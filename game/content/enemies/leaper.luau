--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Leaper",
	text = "Goes over water and ledges as if they weren't there. Lands beside you.",
	class = "light",
	tier = 2,
	armour = 30,
	resist = { explosive = -30 },
	drive = "air",
	speed = 5,
	keeps = 1,
	scrap = 3,
	drops = { "springs", "tread", "belly", "engine" },
	shape = "next",
	damage = 30,
	push = 1,
})
