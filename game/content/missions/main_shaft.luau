--!strict
local rules = require("../rules")

return rules.mission({
	name = "Main Shaft",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Mine Cart" },
		{ "any fixed", "any light", "any gun", "any light" },
		{ "any gun", "any light", "any helper" },
		{ "any heavy", "any fixed", "any gun", "any gun" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 8,
	tough = 15,
})
