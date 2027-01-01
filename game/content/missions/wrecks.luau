--!strict
local rules = require("../rules")

return rules.mission({
	name = "Wrecks",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "Anchor Crab" },
		{ "any fixed", "any gun", "Jellyfish" },
		{ "Starfish", "any gun", "Jellyfish" },
	},
	caches = 3,
	tier = 2,
	alarm = 16,
	hunters = { "Gull", "Depth Charge" },
	pay = 8,
	picks = 2,
	tough = 5,
})
