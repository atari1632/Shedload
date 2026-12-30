--!strict
local rules = require("../rules")

return rules.mission({
	name = "Warden",
	text = "Beat the Warden, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "Husk Walker", "Mine Crab", "Gun Hound" },
		{ "Warden", "Sentry Gun", "Gun Hound" },
	},
	alarm = 18,
	hunters = { "Mine Crab", "Husk Walker" },
	pay = 0,
})
