--!strict
local rules = require("../rules")

return rules.helper({
	name = "Insulator",
	text = "Nothing that's fired can hurt its friends within two tiles. Deal with it first, or knock them out from under it.",
	class = "helper",
	armour = 50,
	plating = 3,
	resist = { energy = 70, explosive = -30 },
	drive = "legs",
	speed = 3,
	keeps = 5,
	covers = 2,
	scrap = 4,
	drops = { "layer", "plating", "system", "back" },
})
