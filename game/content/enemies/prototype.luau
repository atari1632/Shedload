--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Prototype",
	text = "Its bubble takes one whole shot, and is back two turns later. Somebody has to test these.",
	class = "gun",
	armour = 50,
	plating = 2,
	resist = { explosive = -30 },
	drive = "legs",
	speed = 3,
	keeps = 4,
	bubble = 2,
	scrap = 5,
	drops = { "power", "system", "lens", "calibre", "type" },
	shape = "line",
	kind = "energy",
	damage = 15,
	rounds = 2,
	reach = 6,
})
