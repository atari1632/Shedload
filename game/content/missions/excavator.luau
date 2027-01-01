--!strict
local rules = require("../rules")

return rules.mission({
	name = "Excavator",
	text = "Beat the Excavator, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Cave Moth", "Geode", "Crystal Gun" },
		{ "Geode", "any light", "Crystal Gun", "any fixed" },
		{ "The Excavator", "Crystal Gun", "Cave Moth", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 0,
	tough = 10,
})
