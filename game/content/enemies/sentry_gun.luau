--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Sentry Gun",
	text = "Bolted to the ground. Covers all four lanes at once, so come at it from a corner.",
	class = "fixed",
	armour = 50,
	plating = 6,
	resist = { explosive = -30, energy = 20 },
	drive = "legs",
	keeps = 1,
	fixed = true,
	scrap = 3,
	drops = { "barrel", "calibre", "feed", "load", "extra", "type", "system" },
	shape = "cross",
	damage = 30,
	reach = 7,
})
