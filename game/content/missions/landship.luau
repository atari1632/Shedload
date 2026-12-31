--!strict
local rules = require("../rules")

return rules.mission({
	name = "Landship",
	text = "Sink the Landship, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Sand Shark", "any gun" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "Landship", "any fixed", "any gun", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Sand Shark", "any light" },
	pay = 0,
	tough = 10,
})
