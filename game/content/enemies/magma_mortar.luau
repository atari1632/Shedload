--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Magma Mortar",
	text = "A bucket of the mountain, thrown a long way. The ground burns for three turns after.",
	class = "gun",
	armour = 60,
	plating = 2,
	resist = { chemical = 60, ballistic = -20 },
	drive = "tracks",
	speed = 3,
	keeps = 6,
	scrap = 4,
	drops = { "nozzle", "load", "feed", "calibre", "type" },
	shape = "lob",
	kind = "chemical",
	damage = 25,
	near = 2,
	reach = 8,
	splash = 10,
	fire = 3,
})
