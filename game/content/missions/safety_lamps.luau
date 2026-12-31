--!strict
local rules = require("../rules")

return rules.mission({
	name = "Safety Lamps",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Mine Cart", "any gun" },
		{ "any fixed", "any gun", "any light", "any helper", "any light" },
		{ "any heavy", "any gun", "any fixed", "Mine Cart", "any light" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 8,
	picks = 2,
	tough = 20,
})
