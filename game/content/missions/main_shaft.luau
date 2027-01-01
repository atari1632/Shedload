--!strict
local rules = require("../rules")

return rules.mission({
	name = "Main Shaft",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "Crystal Gun", "Cave Moth" },
		{ "any fixed", "Geode", "Crystal Gun", "any light" },
		{ "Crystal Gun", "Cave Moth", "any helper" },
		{ "Geode", "any fixed", "Crystal Gun", "Geode" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 8,
	tough = 10,
})
