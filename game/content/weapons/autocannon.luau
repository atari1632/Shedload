--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Autocannon",
	text = "Hits the first thing in a long line.",
	shape = "line",
	damage = 3,
	reach = 8,
	reload = 0,
	heat = 2,
	weight = 5,
	armour = 7,
})
