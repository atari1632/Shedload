--!strict
local rules = require("../rules")

return rules.mission({
	name = "Lost Property",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Tow Truck", "any gun" },
		{ "any fixed", "any gun", "Courier", "any helper", "any light" },
		{ "Minibus", "any gun", "any fixed", "Courier", "any light" },
	},
	caches = 3,
	tier = 2,
	alarm = 12,
	hunters = { "Courier", "Street Sweeper" },
	pay = 8,
	picks = 2,
	tough = 5,
})
