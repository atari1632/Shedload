--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Cave Moth",
	text = "Flits aside from the first straight shot each turn, then lands on whatever is lit up. That's you.",
	class = "light",
	armour = 30,
	resist = { chemical = -40 },
	drive = "air",
	speed = 5,
	keeps = 1,
	dodges = true,
	scrap = 3,
	drops = { "springs", "back", "system", "lens" },
	shape = "next",
	damage = 25,
	slow = true,
})
