--!strict
local rules = require("../rules")

return rules.mission({
	name = "Mammoth",
	text = "Beat the Mammoth, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Frost Hound", "any gun" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "Mammoth", "any fixed", "any gun", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Frost Hound", "any light" },
	pay = 0,
	tough = 5,
})
