--!strict
local rules = require("../rules")

return rules.mission({
	name = "Standing Stones",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "any light", "Leaper" },
		{ "any gun", "any heavy", "any helper", "any light", "any light" },
		{ "any fixed", "Rival", "any gun", "any light" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Storm Kite", "any light" },
	pay = 8,
	tough = 10,
})
