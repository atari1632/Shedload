--!strict
local rules = require("../rules")

return rules.helper({
	name = "Igloo",
	text = "Nothing that's fired can hurt its friends within two tiles. It has no such luck itself.",
	class = "helper",
	armour = 60,
	plating = 3,
	resist = { ballistic = 40, chemical = -50 },
	drive = "legs",
	speed = 2,
	keeps = 4,
	covers = 2,
	scrap = 4,
	drops = { "layer", "plating", "cooling", "body" },
})
