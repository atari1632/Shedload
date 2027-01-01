--!strict
local rules = require("../rules")

return rules.mission({
	name = "Spare Parts",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Flat Pack", "any gun" },
		{ "any fixed", "any gun", "Prototype", "Safety Officer", "any light" },
		{ "any heavy", "any gun", "any fixed", "Prototype", "any light" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Arc Welder", "any light" },
	pay = 8,
	picks = 2,
	tough = 10,
})
