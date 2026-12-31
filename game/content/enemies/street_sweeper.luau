--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Street Sweeper",
	text = "Sweeps everything in front of it, and the street has been clean for years.",
	class = "light",
	armour = 50,
	resist = { chemical = 30, explosive = -30 },
	drive = "wheels",
	speed = 4,
	keeps = 1,
	scrap = 2,
	drops = { "tread", "engine", "chassis", "head" },
	shape = "sweep",
	damage = 30,
})
