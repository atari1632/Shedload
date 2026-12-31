--!strict
local rules = require("../rules")

return rules.mission({
	name = "Crystal Hall",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "any light", "Mine Cart" },
		{ "any gun", "any heavy", "any helper", "any light", "any light" },
		{ "any fixed", "Rival", "any gun", "any light" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 8,
	tough = 20,
})
