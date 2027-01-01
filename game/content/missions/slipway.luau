--!strict
local rules = require("../rules")

return rules.mission({
	name = "Slipway",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "Jellyfish", "Anchor Crab" },
		{ "any gun", "Starfish", "any helper", "Jellyfish", "any light" },
		{ "any fixed", "Rival", "any gun", "Anchor Crab" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Gull", "Depth Charge" },
	pay = 8,
	tough = 5,
})
