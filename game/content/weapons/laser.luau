--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Laser",
	text = "Burns through everything in a line. Very hot.",
	shape = "beam",
	damage = 4,
	reach = 7,
	reload = 0,
	heat = 5,
	weight = 2,
	armour = 4,
	dials = {
		firepower = { step = 1, price = 3 },
		reload = { step = 1, price = 4 },
		range = { step = 1, price = 1 },
		heat = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 1,
	price = 20,
})
