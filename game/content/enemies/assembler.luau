--!strict
local rules = require("../rules")

return rules.helper({
	name = "Assembler",
	text = "Puts together a new one every other turn. It never quite finishes.",
	class = "helper",
	armour = 100,
	plating = 2,
	resist = { explosive = -25 },
	drive = "tracks",
	speed = 2,
	keeps = 6,
	hatches = "Half-Made",
	scrap = 5,
	drops = { "body", "chassis", "system", "back" },
})
