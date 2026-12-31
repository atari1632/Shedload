--!strict
local rules = require("../rules")

return rules.mission({
	name = "Conductor",
	text = "Beat the Conductor, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Leaper", "any gun" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "The Conductor", "any fixed", "any gun", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Storm Kite", "any light" },
	pay = 0,
	tough = 10,
})
