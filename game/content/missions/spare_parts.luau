--!strict
local rules = require("../rules")

return rules.mission({
	name = "Spare Parts",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Arc Welder", "any gun" },
		{ "any fixed", "any gun", "any light", "any helper", "any light" },
		{ "any heavy", "any gun", "any fixed", "Arc Welder", "any light" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Arc Welder", "any light" },
	pay = 8,
	picks = 2,
	tough = 25,
})
