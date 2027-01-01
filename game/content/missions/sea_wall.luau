--!strict
local rules = require("../rules")

return rules.mission({
	name = "Sea Wall",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Jellyfish" },
		{ "any fixed", "Anchor Crab", "any gun", "any light" },
		{ "any gun", "Jellyfish", "any helper" },
		{ "Starfish", "any fixed", "any gun", "Anchor Crab" },
	},
	tier = 1,
	alarm = 12,
	hunters = { "Gull", "Depth Charge" },
	pay = 8,
	tough = 5,
})
