--!strict
local rules = require("../rules")

return rules.mission({
	name = "Loading Bay",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Prototype" },
		{ "any fixed", "Flat Pack", "any gun", "any light" },
		{ "any gun", "Prototype", "Safety Officer" },
		{ "any heavy", "any fixed", "any gun", "Flat Pack" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Arc Welder", "any light" },
	pay = 8,
	tough = 10,
})
