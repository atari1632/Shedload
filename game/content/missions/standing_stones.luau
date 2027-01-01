--!strict
local rules = require("../rules")

return rules.mission({
	name = "Standing Stones",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "Storm Kite", "Cable Spider" },
		{ "any gun", "Insulator", "Storm Kite" },
		{ "Rival", "Cable Spider" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Storm Kite", "any light" },
	pay = 8,
	tough = 5,
})
