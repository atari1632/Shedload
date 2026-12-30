--!strict
local rules = require("../rules")

return rules.body({
	name = "Bulwark",
	text = "Thick plate that holds its heat.",
	armour = 20,
	cooling = 2,
	heat_limit = 8,
	weight = 5,
	dials = {
		armour = { step = 2, price = 2 },
		cooling = { step = 1, price = 2 },
		heat_limit = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 1,
	price = 30,
	unlock = 6,
})
