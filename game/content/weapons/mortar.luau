--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Mortar",
	text = "Drops a shell over any cover, and catches the tiles beside it. Not up close.",
	shape = "lob",
	damage = 4,
	splash = 2,
	near = 2,
	reach = 6,
	reload = 1,
	heat = 3,
	weight = 5,
	armour = 5,
	dials = {
		firepower = { step = 1, price = 2 },
		reload = { step = 1, price = 4, up = 1 },
		range = { step = 1, price = 1 },
		heat = { step = 1, price = 1 },
		weight = { step = 1, price = 1 },
	},
	slots = 1,
	price = 24,
	unlock = 6,
})
