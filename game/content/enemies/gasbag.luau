--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Gasbag",
	text = "Drifts up to you and bursts. Bursts anyway if you hit it, and what was inside stays where it was.",
	class = "light",
	armour = 20,
	resist = { chemical = 60, ballistic = -50 },
	drive = "air",
	speed = 3,
	keeps = 1,
	bursts = true,
	scrap = 1,
	drops = { "nozzle", "load", "back", "belly" },
	shape = "burst",
	kind = "chemical",
	damage = 15,
	acid = 20,
	pool = 3,
})
