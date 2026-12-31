--!strict
local rules = require("../rules")

return rules.mission({
	name = "Ski Lift",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Frost Hound" },
		{ "any fixed", "any light", "any gun", "any light" },
		{ "any gun", "any light", "any helper" },
		{ "any heavy", "any fixed", "any gun", "any gun" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Frost Hound", "any light" },
	pay = 8,
	tough = 5,
})
