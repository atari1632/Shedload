--!strict
local rules = require("../rules")

return rules.mission({
	name = "Conductor",
	text = "Beat the Conductor, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Storm Kite", "Cable Spider" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "The Conductor", "any fixed", "Storm Kite", "Insulator" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Storm Kite", "any light" },
	pay = 0,
	tough = 5,
})
