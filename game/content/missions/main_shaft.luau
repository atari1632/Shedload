--!strict
local rules = require("../rules")

return rules.mission({
	name = "Main Shaft",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "Crystal Gun", "Cave Moth" },
		{ "Geode", "Crystal Gun" },
		{ "Crystal Gun", "Cave Moth" },
		{ "Geode", "Crystal Gun" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 8,
	tough = 10,
})
