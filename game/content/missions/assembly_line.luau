--!strict
local rules = require("../rules")

return rules.mission({
	name = "Assembly Line",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "Prototype", "Flat Pack" },
		{ "any gun", "any heavy", "Safety Officer", "Prototype", "any light" },
		{ "any fixed", "Rival", "any gun", "Flat Pack" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Arc Welder", "any light" },
	pay = 8,
	tough = 10,
})
