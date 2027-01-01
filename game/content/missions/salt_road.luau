--!strict
local rules = require("../rules")

return rules.mission({
	name = "Salt Road",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "Tumbleweed" },
		{ "any fixed", "Trapdoor Spider" },
		{ "any gun", "Tumbleweed" },
		{ "any heavy", "Trapdoor Spider" },
	},
	tier = 1,
	alarm = 12,
	hunters = { "Sand Shark", "any light" },
	pay = 8,
})
