--!strict
local rules = require("../rules")

return rules.mission({
	name = "Sea Wall",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "Jellyfish" },
		{ "any fixed", "Anchor Crab" },
		{ "any gun", "Jellyfish" },
		{ "Starfish", "Anchor Crab" },
	},
	tier = 1,
	alarm = 12,
	hunters = { "Gull", "Depth Charge" },
	pay = 8,
	tough = 5,
})
