--!strict
local rules = require("../rules")

return rules.mission({
	name = "Clear",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "Husk Walker", "Husk Walker", "Mine Crab", "Mine Crab" },
		{ "Mortar Cart", "Shield Hauler", "Husk Walker", "Husk Walker" },
		{ "Sentry Gun", "Mine Crab", "Mortar Cart", "Husk Walker" },
	},
	alarm = 18,
	hunters = { "Mine Crab", "Husk Walker" },
})
