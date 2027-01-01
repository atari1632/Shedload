--!strict
local rules = require("../rules")

return rules.mission({
	name = "Foreman",
	text = "Beat the Foreman. That should be the end of it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "Prototype", "Flat Pack" },
		{ "any heavy", "any light" },
		{ "The Foreman", "Prototype" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Arc Welder", "any light" },
	pay = 0,
	tough = 10,
})
