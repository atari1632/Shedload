--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Drill Mole",
	text = "You hear it before you see it. Then you don't hear it, and that's worse.",
	class = "light",
	armour = 60,
	resist = { ballistic = 20, explosive = -50 },
	drive = "legs",
	speed = 4,
	keeps = 1,
	digs = true,
	scrap = 4,
	drops = { "head", "type", "engine", "calibre" },
	shape = "next",
	damage = 40,
	pierce = 5,
})
