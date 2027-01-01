--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Cable Spider",
	text = "Spins webs out of old cable, and you'd better not be in one when the power comes on.",
	class = "gun",
	armour = 50,
	resist = { energy = 50, explosive = -30 },
	drive = "legs",
	speed = 4,
	keeps = 4,
	scrap = 4,
	drops = { "load", "power", "springs", "type" },
	shape = "lob",
	damage = 15,
	near = 1,
	reach = 6,
	splash = 5,
	web = 3,
	above = true,
})
