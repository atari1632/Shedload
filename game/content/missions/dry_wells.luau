--!strict
local rules = require("../rules")

return rules.mission({
	name = "Dry Wells",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Trapdoor Spider", "any gun" },
		{ "any fixed", "any gun", "Tumbleweed", "any helper", "any light" },
		{ "any heavy", "any gun", "any fixed", "Tumbleweed", "any light" },
	},
	caches = 3,
	tier = 2,
	alarm = 16,
	hunters = { "Sand Shark", "any light" },
	pay = 8,
	picks = 2,
	tough = 5,
})
