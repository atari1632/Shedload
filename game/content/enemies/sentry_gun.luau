--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Sentry Gun",
	text = "Bolted to the ground. Covers all four lanes at once, so come at it from a corner.",
	armour = 5,
	drive = "legs",
	keeps = 1,
	fixed = true,
	scrap = 4,
	shape = "cross",
	damage = 3,
	reach = 7,
})
