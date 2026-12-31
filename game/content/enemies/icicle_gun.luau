--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Icicle Gun",
	text = "Bolted to the ice. One long icicle, through trees and plate alike.",
	class = "fixed",
	armour = 50,
	plating = 4,
	resist = { energy = -40, explosive = 20 },
	drive = "legs",
	keeps = 1,
	fixed = true,
	scrap = 3,
	drops = { "barrel", "calibre", "extra", "cooling", "type" },
	shape = "line",
	damage = 35,
	through = 2,
	pierce = 10,
	reach = 8,
})
