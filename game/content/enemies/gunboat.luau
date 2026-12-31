--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Gunboat",
	text = "Rides on its skirt over water and land. Two shots down one lane, from a long way off.",
	class = "gun",
	armour = 50,
	resist = { energy = -30 },
	drive = "hover",
	speed = 4,
	keeps = 5,
	scrap = 3,
	drops = { "barrel", "calibre", "feed", "engine", "type" },
	shape = "line",
	damage = 15,
	rounds = 2,
	reach = 7,
})
