--!strict
local rules = require("../rules")

return rules.mission({
	name = "Warden",
	text = "Beat the Warden, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "Husk Walker", "Mine Crab", "Husk Walker" },
		{ "Warden", "Sentry Gun", "Mine Crab" },
	},
	alarm = 18,
	hunters = { "Mine Crab", "Husk Walker" },
})
