--!strict
local rules = require("../rules")

return rules.mission({
	name = "Cross",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Mine Crab" },
		{ "any fixed", "any light", "any gun", "any light" },
		{ "any gun", "any light", "any helper" },
		{ "any heavy", "any fixed", "any gun", "any gun" },
	},
	tier = 1,
	alarm = 12,
	hunters = { "Mine Crab", "any light" },
	pay = 8,
})
