--!strict
local rules = require("../rules")

return rules.mission({
	name = "Market Square",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "any light", "Mine Crab" },
		{ "any gun", "any heavy", "any helper", "any light", "any light" },
		{ "any fixed", "Rival", "any gun", "any light" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Street Sweeper", "any light" },
	pay = 8,
	tough = 10,
})
