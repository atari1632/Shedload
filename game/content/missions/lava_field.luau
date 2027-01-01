--!strict
local rules = require("../rules")

return rules.mission({
	name = "Lava Field",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "Phoenix" },
		{ "any fixed", "Obsidian Guard" },
		{ "any gun", "Phoenix" },
		{ "Obsidian Guard", "Obsidian Guard" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Ember Bat", "any light" },
	pay = 8,
	tough = 5,
})
