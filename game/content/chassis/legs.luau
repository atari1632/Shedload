--!strict
local rules = require("../rules")

return rules.chassis({
	name = "Legs",
	text = "Turns freely, steps over scrub and climbs ledges.",
	drive = "legs",
	speed = 4,
	capacity = 11,
	armour = 8,
})
