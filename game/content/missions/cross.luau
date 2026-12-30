--!strict
local rules = require("../rules")

return rules.mission({
	name = "Cross",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "Husk Walker", "Gun Hound", "Mine Crab" },
		{ "Sentry Gun", "Mine Crab", "Gun Hound", "Husk Walker" },
		{ "Mortar Cart", "Husk Walker", "Gun Hound", "Shield Hauler" },
		{ "Shield Hauler", "Sentry Gun", "Gun Hound", "Mortar Cart" },
	},
	alarm = 12,
	hunters = { "Mine Crab", "Husk Walker" },
	pay = 8,
})
