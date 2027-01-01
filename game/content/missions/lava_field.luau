--!strict
local rules = require("../rules")

return rules.mission({
	name = "Lava Field",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Phoenix" },
		{ "any fixed", "Obsidian Guard", "any gun", "any light" },
		{ "any gun", "Phoenix", "any helper" },
		{ "Obsidian Guard", "any fixed", "any gun", "Obsidian Guard" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Ember Bat", "any light" },
	pay = 8,
	tough = 5,
})
