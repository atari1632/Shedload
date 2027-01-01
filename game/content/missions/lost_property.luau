--!strict
local rules = require("../rules")

return rules.mission({
	name = "Lost Property",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "Tow Truck" },
		{ "any fixed", "any gun", "Courier" },
		{ "Minibus", "any gun", "Courier" },
	},
	caches = 3,
	tier = 2,
	alarm = 12,
	hunters = { "Courier", "Street Sweeper" },
	pay = 8,
	picks = 2,
	tough = 5,
})
