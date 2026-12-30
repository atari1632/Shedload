--!strict
local rules = require("../rules")

return rules.helper({
	name = "Carrier",
	text = "Lets out a Mite every other turn. Deal with it first.",
	class = "helper",
	tier = 2,
	armour = 80,
	resist = { explosive = -25 },
	drive = "tracks",
	speed = 2,
	keeps = 6,
	hatches = "Mite",
	scrap = 5,
	drops = { "body", "chassis", "system", "back" },
})
