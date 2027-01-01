--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Courier",
	text = "Jumps gaps, and weaves out of the way of the first straight shot each turn. It has nine more stops to make.",
	class = "light",
	armour = 30,
	resist = { chemical = -30 },
	drive = "wheels",
	speed = 6,
	keeps = 3,
	dodges = true,
	scrap = 3,
	drops = { "engine", "tread", "back", "feed" },
	shape = "line",
	damage = 15,
	rounds = 2,
	reach = 4,
})
