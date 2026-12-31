--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Stinger",
	text = "A needle as long as your leg. Goes straight through plate, and leaves something behind.",
	class = "gun",
	armour = 40,
	resist = { chemical = 40, explosive = -40 },
	drive = "legs",
	speed = 3,
	keeps = 4,
	scrap = 3,
	drops = { "nozzle", "calibre", "barrel", "load", "type" },
	shape = "line",
	kind = "chemical",
	damage = 15,
	pierce = 5,
	acid = 20,
	reach = 6,
})
