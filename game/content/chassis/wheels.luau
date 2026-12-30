--!strict
local rules = require("../rules")

return rules.chassis({
	name = "Wheels",
	text = "Fast, and faster on road. Bogs down in mud, and can't climb.",
	drive = "wheels",
	speed = 5,
	capacity = 8,
	armour = 6,
	dials = {
		speed = { step = 1, price = 3 },
		capacity = { step = 1, price = 1 },
		grip = { step = 1, price = 1, up = 2, down = 0 },
		armour = { step = 2, price = 2 },
	},
	slots = 1,
	price = 26,
	unlock = 4,
})
