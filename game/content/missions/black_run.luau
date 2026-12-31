--!strict
local rules = require("../rules")

return rules.mission({
	name = "Black Run",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "any light", "Frost Hound" },
		{ "any gun", "any heavy", "any helper", "any light", "any light" },
		{ "any fixed", "Rival", "any gun", "any light" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Frost Hound", "any light" },
	pay = 8,
	tough = 10,
})
