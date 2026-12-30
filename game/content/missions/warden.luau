--!strict
local rules = require("../rules")

return rules.mission({
	name = "Warden",
	text = "Beat the Warden, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "Husk Walker", "Mine Crab", "Gun Hound", "Mortar Cart" },
		{ "Shield Hauler", "Husk Walker", "Gun Hound", "Sentry Gun" },
		{ "Warden", "Sentry Gun", "Gun Hound", "Mortar Cart", "Husk Walker" },
	},
	alarm = 18,
	hunters = { "Mine Crab", "Husk Walker" },
	pay = 0,
	tough = 4,
})
