--!strict
local rules = require("../rules")

return rules.helper({
	name = "Ashes",
	text = "Still warm. Sweep them up within two turns, or it's a Phoenix again.",
	armour = 15,
	drive = "legs",
	keeps = 1,
	fixed = true,
	grows = "Phoenix",
	grown = 2,
	scrap = 0,
})
