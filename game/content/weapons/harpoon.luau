--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Harpoon",
	text = "Hits the first thing in a line and drags it towards you.",
	shape = "line",
	damage = 3,
	reach = 5,
	pull = 3,
	reload = 0,
	heat = 1,
	weight = 3,
	armour = 6,
	dials = {
		firepower = { step = 1, price = 2 },
		reload = { step = 1, price = 3 },
		range = { step = 1, price = 1 },
		heat = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 2,
	price = 18,
	unlock = 4,
})
