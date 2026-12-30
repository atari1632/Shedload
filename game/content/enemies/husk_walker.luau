--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Husk Walker",
	text = "Walks up and swings at the three tiles in front of it.",
	class = "light",
	armour = 50,
	resist = { chemical = -50 },
	drive = "legs",
	speed = 3,
	keeps = 1,
	scrap = 2,
	drops = { "chassis", "tread", "engine", "springs", "head" },
	shape = "sweep",
	damage = 40,
})
