--!strict
local rules = require("../rules")

return rules.mission({
	name = "Pylon Line",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Leaper" },
		{ "any fixed", "any light", "any gun", "any light" },
		{ "any gun", "any light", "any helper" },
		{ "any heavy", "any fixed", "any gun", "any gun" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Storm Kite", "any light" },
	pay = 8,
	tough = 10,
})
