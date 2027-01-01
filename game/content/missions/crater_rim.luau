--!strict
local rules = require("../rules")

return rules.mission({
	name = "Crater Rim",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "Phoenix", "Obsidian Guard" },
		{ "any gun", "Obsidian Guard", "any helper", "Phoenix", "any light" },
		{ "any fixed", "Rival", "any gun", "Obsidian Guard" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Ember Bat", "any light" },
	pay = 8,
	tough = 10,
})
