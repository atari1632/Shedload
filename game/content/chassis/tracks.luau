--!strict
local rules = require("../rules")

return rules.chassis({
	name = "Tracks",
	text = "Slow and strong. Ignores mud and crushes scrub, but turning costs a move.",
	drive = "tracks",
	speed = 3,
	capacity = 15,
	armour = 12,
})
