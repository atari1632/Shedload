--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Snow Cannon",
	text = "Built to make snow for skiers. Nobody has skied here for forty years, but it has kept up the work.",
	class = "gun",
	armour = 50,
	resist = { chemical = -40 },
	drive = "tracks",
	speed = 2,
	keeps = 6,
	scrap = 3,
	drops = { "cooling", "feed", "barrel", "load", "type" },
	shape = "lob",
	damage = 20,
	near = 2,
	reach = 8,
	splash = 10,
	slow = true,
})
