--!strict
local rules = require("../rules")

return rules.mission({
	name = "Pylon Line",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Storm Kite" },
		{ "any fixed", "Cable Spider", "any gun", "any light" },
		{ "any gun", "Storm Kite", "Insulator" },
		{ "any heavy", "any fixed", "any gun", "Cable Spider" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Storm Kite", "any light" },
	pay = 8,
	tough = 5,
})
