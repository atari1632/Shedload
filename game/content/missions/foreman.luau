--!strict
local rules = require("../rules")

return rules.mission({
	name = "Foreman",
	text = "Beat the Foreman. That should be the end of it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Arc Welder", "any gun" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "The Foreman", "any fixed", "any gun", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Arc Welder", "any light" },
	pay = 0,
	tough = 20,
})
