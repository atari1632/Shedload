--!strict
local rules = require("../rules")

return rules.enemy({
	name = "The Conductor",
	text = "All the lines on the moor lead here. None of your gadgets work near it, and nothing stands still in its lanes for long.",
	armour = 260,
	plating = 4,
	resist = { energy = 80, chemical = -30 },
	drive = "legs",
	speed = 2,
	keeps = 4,
	jams = 4,
	scrap = 15,
	shape = "cross",
	kind = "energy",
	damage = 35,
	reach = 9,
	shock = true,
	second = { shape = "lob", kind = "energy", damage = 35, near = 2, reach = 8, splash = 20, above = true },
})
