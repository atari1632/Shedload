--!strict
local rules = require("../rules")

return rules.helper({
	name = "Magpie",
	text = "Makes off with whatever has been dropped. Knock it down, and it drops the lot.",
	class = "helper",
	armour = 30,
	resist = { energy = -25 },
	drive = "air",
	speed = 4,
	keeps = 5,
	steals = true,
	scrap = 2,
})
