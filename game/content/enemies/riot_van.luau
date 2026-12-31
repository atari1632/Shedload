--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Riot Van",
	text = "A shield in front and an engine behind it. It doesn't slow down for people.",
	class = "heavy",
	armour = 80,
	plating = 4,
	resist = { explosive = 25, chemical = -40 },
	drive = "wheels",
	speed = 4,
	keeps = 1,
	shield = true,
	scrap = 4,
	drops = { "plating", "layer", "body", "engine", "nose" },
	shape = "next",
	damage = 30,
	push = 3,
})
