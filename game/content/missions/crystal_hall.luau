--!strict
local rules = require("../rules")

return rules.mission({
	name = "Crystal Hall",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "Crystal Gun", "Cave Moth" },
		{ "Crystal Gun", "Geode", "Cave Moth" },
		{ "Rival", "Crystal Gun", "Crystal Gun" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 8,
	tough = 10,
})
