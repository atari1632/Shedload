--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Mortar Cart",
	text = "Keeps its distance and drops shells on you.",
	class = "gun",
	armour = 40,
	resist = { ballistic = -25 },
	drive = "wheels",
	speed = 3,
	keeps = 5,
	scrap = 3,
	drops = { "barrel", "calibre", "feed", "load", "extra", "tread", "type" },
	shape = "lob",
	kind = "explosive",
	damage = 30,
	near = 2,
	reach = 7,
	splash = 20,
})
