--!strict
local rules = require("../rules")

return rules.body({
	name = "Scout",
	text = "Light and cool, with little between you and them.",
	armour = 10,
	cooling = 4,
	heat_limit = 8,
	weight = 2,
	dials = {
		armour = { step = 2, price = 2 },
		cooling = { step = 1, price = 2 },
		heat_limit = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 2,
	price = 24,
})
