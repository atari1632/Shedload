--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Rocket Truck",
	text = "Two rockets down one lane, and a bang at the end of it.",
	class = "gun",
	tier = 2,
	armour = 50,
	resist = { chemical = -30 },
	drive = "wheels",
	speed = 4,
	keeps = 5,
	scrap = 4,
	drops = { "tread", "engine", "load", "feed", "type" },
	shape = "line",
	kind = "explosive",
	damage = 20,
	rounds = 2,
	reach = 8,
	splash = 10,
})
