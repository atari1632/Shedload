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
})
