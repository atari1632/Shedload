--!strict
local rules = require("../rules")

return rules.mission({
	name = "Standing Stones",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "Storm Kite", "Cable Spider" },
		{ "any gun", "any heavy", "Insulator", "Storm Kite", "any light" },
		{ "any fixed", "Rival", "any gun", "Cable Spider" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Storm Kite", "any light" },
	pay = 8,
	tough = 5,
})
