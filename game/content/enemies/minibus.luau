--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Minibus",
	text = "Quick enough to jump a gap in the road, and it will. Break it open and everybody gets off.",
	class = "heavy",
	armour = 70,
	plating = 2,
	resist = { explosive = -30 },
	drive = "wheels",
	speed = 5,
	keeps = 1,
	splits = "Commuter",
	into = 3,
	scrap = 4,
	drops = { "engine", "body", "tread", "springs" },
	shape = "next",
	damage = 30,
	push = 2,
})
