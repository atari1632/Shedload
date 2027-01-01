--!strict
local rules = require("../rules")

return rules.mission({
	name = "Smelter",
	text = "Beat the Smelter, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "Phoenix", "Obsidian Guard" },
		{ "Obsidian Guard", "any light" },
		{ "The Smelter", "Phoenix" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Ember Bat", "any light" },
	pay = 0,
	tough = 10,
})
