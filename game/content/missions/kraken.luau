--!strict
local rules = require("../rules")

return rules.mission({
	name = "Kraken",
	text = "Beat the Kraken, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Jellyfish", "Anchor Crab" },
		{ "Starfish", "any light", "any gun", "any fixed" },
		{ "Kraken", "any fixed", "Jellyfish", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Gull", "Depth Charge" },
	pay = 0,
	tough = 10,
})
