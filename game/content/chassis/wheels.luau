--!strict
local rules = require("../rules")

return rules.chassis({
	name = "Wheels",
	text = "Fast, and faster on road. Bogs down in mud, and can't climb.",
	drive = "wheels",
	speed = 5,
	capacity = 8,
	armour = 6,
})
