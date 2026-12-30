--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Shotgun",
	text = "Hits everything in a short cone, and shoves back whatever is closest.",
	shape = "cone",
	damage = 5,
	falloff = 1,
	reach = 3,
	push = 1,
	reload = 1,
	heat = 2,
	weight = 3,
	armour = 7,
	dials = {
		firepower = { step = 1, price = 2 },
		reload = { step = 1, price = 4, up = 1 },
		range = { step = 1, price = 2, up = 1, down = 1 },
		heat = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 2,
	price = 20,
})
