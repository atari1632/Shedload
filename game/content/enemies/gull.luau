--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Gull",
	text = "Steals chips, drops bombs. Both on your head.",
	class = "light",
	armour = 30,
	resist = { ballistic = -30 },
	drive = "air",
	speed = 5,
	keeps = 2,
	scrap = 2,
	drops = { "load", "springs", "belly", "nose" },
	shape = "lob",
	kind = "chemical",
	damage = 10,
	near = 1,
	reach = 3,
	acid = 15,
	above = true,
})
