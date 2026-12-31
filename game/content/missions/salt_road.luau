--!strict
local rules = require("../rules")

return rules.mission({
	name = "Salt Road",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Sand Shark" },
		{ "any fixed", "any light", "any gun", "any light" },
		{ "any gun", "any light", "any helper" },
		{ "any heavy", "any fixed", "any gun", "any gun" },
	},
	tier = 1,
	alarm = 12,
	hunters = { "Sand Shark", "any light" },
	pay = 8,
	tough = 5,
})
