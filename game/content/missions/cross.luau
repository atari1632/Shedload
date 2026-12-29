--!strict
local rules = require("../rules")

return rules.mission({
	name = "Cross",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "Husk Walker", "Husk Walker", "Mine Crab" },
		{ "Sentry Gun", "Mine Crab", "Mine Crab", "Husk Walker" },
		{ "Mortar Cart", "Husk Walker", "Husk Walker", "Shield Hauler" },
		{ "Shield Hauler", "Sentry Gun", "Mine Crab", "Mortar Cart" },
	},
	alarm = 12,
	hunters = { "Mine Crab", "Husk Walker" },
})
