--!strict
local rules = require("../rules")

return rules.mission({
	name = "Safety Lamps",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "Crystal Gun", "Geode" },
		{ "any fixed", "Crystal Gun", "Cave Moth" },
		{ "Geode", "Crystal Gun", "Cave Moth" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 8,
	picks = 2,
	tough = 10,
})
