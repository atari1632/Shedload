--!strict
local rules = require("../rules")

return rules.mission({
	name = "Spare Parts",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "Flat Pack" },
		{ "any fixed", "Prototype", "Safety Officer" },
		{ "any heavy", "any gun", "Prototype" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Arc Welder", "any light" },
	pay = 8,
	picks = 2,
	tough = 10,
})
