--!strict
local rules = require("../rules")

return rules.mission({
	name = "Landship",
	text = "Sink the Landship, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "Tumbleweed", "Trapdoor Spider" },
		{ "any heavy", "any light" },
		{ "Landship", "Tumbleweed" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Sand Shark", "any light" },
	pay = 0,
	tough = 10,
})
