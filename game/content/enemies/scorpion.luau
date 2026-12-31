--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Scorpion",
	text = "Its tail comes down on you from above, over anything in the way. Get in close, under it.",
	class = "heavy",
	armour = 70,
	plating = 2,
	resist = { chemical = 50, explosive = -25 },
	drive = "legs",
	speed = 3,
	keeps = 3,
	scrap = 4,
	drops = { "nozzle", "load", "layer", "chassis", "type" },
	shape = "lob",
	kind = "chemical",
	damage = 25,
	near = 2,
	reach = 4,
	acid = 15,
	above = true,
})
