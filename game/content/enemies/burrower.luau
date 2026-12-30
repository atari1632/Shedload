--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Burrower",
	text = "Underground, where nothing can touch it, until it comes up to bite. That's your chance.",
	class = "light",
	tier = 2,
	armour = 50,
	resist = { ballistic = 20, explosive = -50 },
	drive = "legs",
	speed = 4,
	keeps = 1,
	digs = true,
	scrap = 4,
	drops = { "head", "type", "engine", "tread" },
	shape = "sweep",
	damage = 30,
})
