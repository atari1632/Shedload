--!strict
local rules = require("../rules")

return rules.mission({
	name = "Excavator",
	text = "Beat the Excavator, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Mine Cart", "any gun" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "The Excavator", "any fixed", "any gun", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Mine Cart", "Drill Mole" },
	pay = 0,
	tough = 15,
})
