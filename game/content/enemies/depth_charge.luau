--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Depth Charge",
	text = "Drifts up beside you and goes off. Goes off anyway if you shoot it, so do that from far away.",
	class = "light",
	armour = 30,
	resist = { ballistic = 30, explosive = -50 },
	drive = "hover",
	speed = 4,
	keeps = 1,
	bursts = true,
	scrap = 1,
	drops = { "load", "belly", "back", "calibre" },
	shape = "burst",
	kind = "explosive",
	damage = 45,
})
