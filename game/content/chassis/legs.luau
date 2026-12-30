--!strict
local rules = require("../rules")

return rules.chassis({
	name = "Legs",
	text = "Turns freely, steps over scrub and climbs ledges.",
	drive = "legs",
	speed = 4,
	capacity = 11,
	armour = 8,
	dials = {
		speed = { step = 1, price = 3 },
		capacity = { step = 1, price = 1 },
		grip = { step = 1, price = 2, up = 1, down = 1 },
		armour = { step = 2, price = 2 },
	},
	slots = 1,
	price = 26,
})
