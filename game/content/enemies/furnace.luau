--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Furnace",
	text = "Bolted down with its door open. Don't stand in front of the door.",
	class = "fixed",
	armour = 80,
	plating = 5,
	resist = { chemical = 80, ballistic = -20 },
	drive = "legs",
	keeps = 1,
	fixed = true,
	scrap = 4,
	drops = { "nozzle", "cooling", "feed", "layer" },
	shape = "cone",
	kind = "chemical",
	damage = 35,
	reach = 4,
	falloff = 5,
	fire = 3,
})
