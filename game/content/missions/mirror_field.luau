--!strict
local rules = require("../rules")

return rules.mission({
	name = "Mirror Field",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "any light", "Sand Shark" },
		{ "any gun", "any heavy", "any helper", "any light", "any light" },
		{ "any fixed", "Rival", "any gun", "any light" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Sand Shark", "any light" },
	pay = 8,
	tough = 10,
})
