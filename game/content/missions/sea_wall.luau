--!strict
local rules = require("../rules")

return rules.mission({
	name = "Sea Wall",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Depth Charge" },
		{ "any fixed", "any light", "any gun", "any light" },
		{ "any gun", "any light", "any helper" },
		{ "any heavy", "any fixed", "any gun", "any gun" },
	},
	tier = 1,
	alarm = 12,
	hunters = { "Gull", "Depth Charge" },
	pay = 8,
	tough = 10,
})
