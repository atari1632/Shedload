--!strict
local rules = require("../rules")

return rules.mission({
	name = "Clear",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "Husk Walker", "Gun Hound", "Mine Crab", "Mine Crab" },
		{ "Mortar Cart", "Shield Hauler", "Gun Hound", "Husk Walker" },
		{ "Sentry Gun", "Gun Hound", "Mortar Cart", "Husk Walker" },
	},
	alarm = 18,
	hunters = { "Mine Crab", "Husk Walker" },
	pay = 8,
})
