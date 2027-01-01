--!strict
local rules = require("../rules")

return rules.helper({
	name = "Flat Pack",
	text = "Puts itself together into a Bulldozer if it's left to it. There's always one screw left over.",
	class = "helper",
	armour = 50,
	plating = 2,
	resist = { chemical = -40 },
	drive = "legs",
	keeps = 1,
	fixed = true,
	grows = "Bulldozer",
	grown = 3,
	scrap = 4,
	drops = { "chassis", "body", "tread", "engine" },
})
