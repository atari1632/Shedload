--!strict
local rules = require("../rules")

return rules.mission({
	name = "Assembly Line",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "Prototype", "Flat Pack" },
		{ "any gun", "Safety Officer", "Prototype" },
		{ "Rival", "Flat Pack" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Arc Welder", "any light" },
	pay = 8,
	tough = 10,
})
