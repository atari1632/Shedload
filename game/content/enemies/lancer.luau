--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Lancer",
	text = "Its beam goes through trees, friends and you, and out of the other side.",
	class = "heavy",
	tier = 2,
	armour = 70,
	plating = 3,
	resist = { energy = 40, ballistic = -20 },
	drive = "legs",
	speed = 2,
	keeps = 5,
	scrap = 4,
	drops = { "lens", "feed", "load", "power", "type" },
	shape = "beam",
	kind = "energy",
	damage = 30,
	reach = 9,
})
