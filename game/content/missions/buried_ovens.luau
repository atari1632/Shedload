--!strict
local rules = require("../rules")

return rules.mission({
	name = "Buried Ovens",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "Obsidian Guard" },
		{ "any fixed", "any gun", "Phoenix" },
		{ "Obsidian Guard", "any gun", "Phoenix" },
	},
	caches = 3,
	tier = 3,
	alarm = 16,
	hunters = { "Ember Bat", "any light" },
	pay = 8,
	picks = 2,
	tough = 10,
})
