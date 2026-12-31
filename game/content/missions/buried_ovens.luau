--!strict
local rules = require("../rules")

return rules.mission({
	name = "Buried Ovens",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Ember Bat", "any gun" },
		{ "any fixed", "any gun", "any light", "any helper", "any light" },
		{ "any heavy", "any gun", "any fixed", "Ember Bat", "any light" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Ember Bat", "any light" },
	pay = 8,
	picks = 2,
	tough = 15,
})
