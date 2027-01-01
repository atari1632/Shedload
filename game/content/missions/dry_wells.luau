--!strict
local rules = require("../rules")

return rules.mission({
	name = "Dry Wells",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "Trapdoor Spider" },
		{ "any fixed", "any gun", "Tumbleweed" },
		{ "any heavy", "any gun", "Tumbleweed" },
	},
	caches = 3,
	tier = 2,
	alarm = 16,
	hunters = { "Sand Shark", "any light" },
	pay = 8,
	picks = 2,
	tough = 5,
})
