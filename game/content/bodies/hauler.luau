--!strict
local rules = require("../rules")

return rules.body({
	name = "Hauler",
	text = "A bit of everything.",
	armour = 14,
	cooling = 3,
	heat_limit = 9,
	weight = 4,
	dials = {
		armour = { step = 2, price = 2 },
		cooling = { step = 1, price = 2 },
		heat_limit = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 2,
	price = 26,
})
