--!strict
local rules = require("../rules")

return rules.mission({
	name = "Warden",
	text = "Beat the Warden, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Mine Crab", "any gun", "any gun" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "Warden", "any fixed", "any gun", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "any light", "Mine Crab" },
	pay = 0,
	tough = 20,
})
