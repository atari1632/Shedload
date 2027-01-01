--!strict
local rules = require("../rules")

return rules.helper({
	name = "Safety Officer",
	text = "Nothing that's fired can hurt its friends within two tiles. Nobody checks who is keeping it safe.",
	class = "helper",
	armour = 60,
	plating = 3,
	resist = { energy = 30, ballistic = -20 },
	drive = "tracks",
	speed = 3,
	keeps = 5,
	covers = 2,
	scrap = 5,
	drops = { "system", "plating", "back", "body" },
})
