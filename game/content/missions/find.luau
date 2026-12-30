--!strict
local rules = require("../rules")

return rules.mission({
	name = "Find",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "Husk Walker", "Gun Hound", "Mine Crab", "Mortar Cart" },
		{ "Sentry Gun", "Mortar Cart", "Husk Walker", "Mine Crab", "Gun Hound" },
		{ "Shield Hauler", "Gun Hound", "Sentry Gun", "Mine Crab", "Husk Walker" },
	},
	caches = 3,
	alarm = 16,
	hunters = { "Mine Crab", "Husk Walker" },
	pay = 8,
	picks = 2,
	tough = 10,
})
