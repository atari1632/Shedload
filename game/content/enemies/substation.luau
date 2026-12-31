--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Substation",
	text = "Bolted down and humming. Lightning lands wherever it likes, and you won't move after it.",
	class = "fixed",
	armour = 70,
	plating = 4,
	resist = { energy = 80, chemical = -40 },
	drive = "legs",
	keeps = 1,
	fixed = true,
	scrap = 4,
	drops = { "power", "load", "feed", "system" },
	shape = "lob",
	kind = "energy",
	damage = 25,
	near = 2,
	reach = 7,
	above = true,
	shock = true,
})
