--!strict
local rules = require("../rules")

return rules.chassis({
	name = "Tracks",
	text = "Slow and strong. Ignores mud and crushes scrub, but turning costs a move.",
	drive = "tracks",
	speed = 4,
	capacity = 16,
	armour = 12,
	dials = {
		speed = { step = 1, price = 6, up = 1 },
		capacity = { step = 1, price = 1 },
		armour = { step = 3, price = 1, down = 2 },
	},
	slots = 1,
	price = 28,
})
