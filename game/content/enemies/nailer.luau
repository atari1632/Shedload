--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Nailer",
	text = "Four nails at a time, and it never has to stop for more. Thick plate shrugs them off.",
	class = "gun",
	armour = 60,
	plating = 2,
	resist = { energy = -25 },
	drive = "legs",
	speed = 3,
	keeps = 5,
	scrap = 4,
	drops = { "feed", "barrel", "calibre", "mount", "type" },
	shape = "line",
	damage = 10,
	rounds = 4,
	reach = 7,
})
