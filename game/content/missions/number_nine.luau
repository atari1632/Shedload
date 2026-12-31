--!strict
local rules = require("../rules")

return rules.mission({
	name = "Number Nine",
	text = "Stop the tram, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Mine Crab", "any gun" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "Number Nine", "any fixed", "any gun", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Street Sweeper", "any light" },
	pay = 0,
	tough = 5,
})
