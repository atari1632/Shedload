--!strict
local rules = require("../rules")

return rules.mission({
	name = "Crystal Hall",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "Crystal Gun", "Cave Moth", "Geode" },
		{ "Crystal Gun", "Geode", "any helper", "Cave Moth", "any light" },
		{ "any fixed", "Rival", "Crystal Gun", "Crystal Gun", "Geode" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 8,
	tough = 10,
})
