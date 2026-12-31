--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Mine Cart",
	text = "No brakes, no driver, full load. It only knows one way to stop.",
	class = "light",
	armour = 50,
	resist = { energy = -30 },
	drive = "wheels",
	speed = 6,
	keeps = 1,
	scrap = 3,
	drops = { "tread", "chassis", "engine", "body" },
	shape = "next",
	damage = 40,
	push = 3,
})
