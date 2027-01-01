--!strict
local rules = require("../rules")

return rules.mission({
	name = "Black Boxes",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "Cable Spider" },
		{ "any fixed", "Storm Kite", "Insulator" },
		{ "any heavy", "any gun", "Storm Kite" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Storm Kite", "any light" },
	pay = 8,
	picks = 2,
	tough = 5,
})
