--!strict
local rules = require("../rules")

return rules.mission({
	name = "Slipway",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "Jellyfish", "Anchor Crab" },
		{ "any gun", "Starfish", "Jellyfish" },
		{ "Rival", "Anchor Crab" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Gull", "Depth Charge" },
	pay = 8,
	tough = 5,
})
