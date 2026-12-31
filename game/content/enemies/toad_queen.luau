--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Toad Queen",
	text = "She lets out a Tadpole every other turn. In between she spits, or lands on whoever is near enough.",
	armour = 250,
	plating = 3,
	resist = { chemical = 80, explosive = -20 },
	drive = "legs",
	speed = 2,
	keeps = 3,
	hatches = "Tadpole",
	scrap = 14,
	shape = "lob",
	kind = "chemical",
	damage = 20,
	near = 2,
	reach = 7,
	splash = 10,
	acid = 15,
	pool = 2,
	second = { shape = "sweep", damage = 40, push = 2 },
})
