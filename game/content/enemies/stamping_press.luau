--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Stamping Press",
	text = "Lifts its weight over your head and lets go. It has to be close, but it doesn't have to be quick.",
	class = "heavy",
	armour = 120,
	plating = 6,
	resist = { ballistic = 25, chemical = -30 },
	drive = "legs",
	speed = 2,
	keeps = 2,
	scrap = 5,
	drops = { "plating", "layer", "chassis", "springs", "head" },
	shape = "lob",
	damage = 55,
	near = 1,
	reach = 2,
	above = true,
})
