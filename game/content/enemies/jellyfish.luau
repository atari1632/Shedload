--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Jellyfish",
	text = "Drifts up in a bubble that takes one whole shot, however big. Its sting makes your legs forget what they were doing.",
	class = "light",
	armour = 30,
	resist = { energy = 40, explosive = -30 },
	drive = "air",
	speed = 3,
	keeps = 1,
	bubble = 3,
	scrap = 3,
	drops = { "power", "load", "springs", "nozzle" },
	shape = "next",
	kind = "energy",
	damage = 20,
	slow = true,
})
