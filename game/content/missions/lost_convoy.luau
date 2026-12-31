--!strict
local rules = require("../rules")

return rules.mission({
	name = "Lost Convoy",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Frost Hound", "any gun" },
		{ "any fixed", "any gun", "any light", "any helper", "any light" },
		{ "any heavy", "any gun", "any fixed", "Frost Hound", "any light" },
	},
	caches = 3,
	tier = 2,
	alarm = 16,
	hunters = { "Frost Hound", "any light" },
	pay = 8,
	picks = 2,
	tough = 10,
})
