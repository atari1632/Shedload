--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Chainsaw",
	text = "Tears into the next tile, every turn.",
	shape = "next",
	damage = 5,
	reload = 0,
	heat = 1,
	weight = 3,
	armour = 8,
	dials = {
		firepower = { step = 1, price = 2 },
		heat = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 2,
	price = 18,
})
