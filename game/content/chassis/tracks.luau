--!strict
local rules = require("../rules")

return rules.chassis({
	name = "Tracks",
	text = "Slow and strong. Ignores mud and crushes scrub, but turning costs a move.",
	drive = "tracks",
	speed = 3,
	capacity = 15,
	armour = 12,
	dials = {
		speed = { step = 1, price = 3 },
		capacity = { step = 1, price = 1 },
		armour = { step = 2, price = 2 },
	},
	slots = 1,
	price = 28,
})
