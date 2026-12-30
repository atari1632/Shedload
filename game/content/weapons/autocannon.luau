--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Autocannon",
	text = "Hits the first thing in a long line.",
	shape = "line",
	damage = 3,
	reach = 8,
	reload = 0,
	heat = 2,
	weight = 4,
	armour = 7,
	dials = {
		firepower = { step = 1, price = 3 },
		reload = { step = 1, price = 4 },
		range = { step = 1, price = 1 },
		heat = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 2,
	price = 22,
})
