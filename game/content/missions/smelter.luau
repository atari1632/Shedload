--!strict
local rules = require("../rules")

return rules.mission({
	name = "Smelter",
	text = "Beat the Smelter, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Ember Bat", "any gun" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "The Smelter", "any fixed", "any gun", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Ember Bat", "any light" },
	pay = 0,
	tough = 10,
})
