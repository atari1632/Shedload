--!strict
local rules = require("../rules")

return rules.helper({
	name = "Frogspawn",
	text = "Does nothing at all. Leave it alone, and it's a Bog Toad.",
	class = "helper",
	armour = 30,
	resist = { ballistic = 50, energy = -40, explosive = -50, chemical = 70 },
	drive = "legs",
	keeps = 1,
	fixed = true,
	grows = "Bog Toad",
	grown = 3,
	scrap = 2,
	drops = { "nozzle", "load", "layer" },
})
