--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Rock Crusher",
	text = "Eats rock. Not fussy.",
	class = "heavy",
	armour = 120,
	plating = 6,
	resist = { ballistic = 30, explosive = -20, chemical = -20 },
	drive = "tracks",
	speed = 2,
	keeps = 1,
	scrap = 5,
	drops = { "plating", "layer", "body", "engine", "head" },
	shape = "sweep",
	damage = 45,
})
