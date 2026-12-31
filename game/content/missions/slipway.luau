--!strict
local rules = require("../rules")

return rules.mission({
	name = "Slipway",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "any light", "Depth Charge" },
		{ "any gun", "any heavy", "any helper", "any light", "any light" },
		{ "any fixed", "Rival", "any gun", "any light" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Gull", "Depth Charge" },
	pay = 8,
	tough = 15,
})
