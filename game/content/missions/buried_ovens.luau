--!strict
local rules = require("../rules")

return rules.mission({
	name = "Buried Ovens",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Obsidian Guard", "any gun" },
		{ "any fixed", "any gun", "Phoenix", "any helper", "any light" },
		{ "Obsidian Guard", "any gun", "any fixed", "Phoenix", "any light" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Ember Bat", "any light" },
	pay = 8,
	picks = 2,
	tough = 10,
})
