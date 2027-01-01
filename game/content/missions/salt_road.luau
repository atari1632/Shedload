--!strict
local rules = require("../rules")

return rules.mission({
	name = "Salt Road",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Tumbleweed" },
		{ "any fixed", "Trapdoor Spider", "any gun", "any light" },
		{ "any gun", "Tumbleweed", "any helper" },
		{ "any heavy", "any fixed", "any gun", "Trapdoor Spider" },
	},
	tier = 1,
	alarm = 12,
	hunters = { "Sand Shark", "any light" },
	pay = 8,
})
