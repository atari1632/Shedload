--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Minelayer",
	text = "Lobs a mine where you're going, or under where you are.",
	class = "gun",
	tier = 2,
	armour = 50,
	resist = { explosive = 25, energy = -25 },
	drive = "tracks",
	speed = 3,
	keeps = 4,
	scrap = 3,
	drops = { "load", "calibre", "belly", "back", "type" },
	shape = "lob",
	kind = "explosive",
	damage = 30,
	near = 1,
	reach = 5,
	splash = 10,
	mines = true,
})
