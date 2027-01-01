--!strict
local rules = require("../rules")

return rules.mission({
	name = "Excavator",
	text = "Beat the Excavator, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "Cave Moth", "Geode" },
		{ "Geode", "Crystal Gun" },
		{ "The Excavator", "Crystal Gun" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 0,
	tough = 10,
})
