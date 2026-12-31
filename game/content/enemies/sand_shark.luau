--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Sand Shark",
	text = "Nobody knows who thought it needed legs. It swims under the sand, and surfaces beside you.",
	class = "light",
	armour = 40,
	resist = { ballistic = 20, explosive = -50 },
	drive = "legs",
	speed = 4,
	keeps = 1,
	digs = true,
	scrap = 3,
	drops = { "head", "type", "engine", "springs" },
	shape = "next",
	damage = 35,
	push = 2,
})
