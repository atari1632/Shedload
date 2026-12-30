--!strict
local rules = require("../rules")

return rules.chassis({
	name = "Wheels",
	text = "Fast, and faster on road. Bogs down in mud, and can't climb.",
	drive = "wheels",
	speed = 5,
	capacity = 9,
	armour = 6,
	dials = {
		speed = { step = 1, price = 5 },
		capacity = { step = 1, price = 1 },
		grip = { step = 1, price = 1, up = 2, down = 0 },
		armour = { step = 3, price = 1, down = 2 },
	},
	slots = 1,
	price = 26,
	unlock = 4,
})
