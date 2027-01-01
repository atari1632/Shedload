--!strict
local rules = require("../rules")

return rules.mission({
	name = "Black Boxes",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Cable Spider", "any gun" },
		{ "any fixed", "any gun", "Storm Kite", "Insulator", "any light" },
		{ "any heavy", "any gun", "any fixed", "Storm Kite", "any light" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Storm Kite", "any light" },
	pay = 8,
	picks = 2,
	tough = 5,
})
