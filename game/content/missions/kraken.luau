--!strict
local rules = require("../rules")

return rules.mission({
	name = "Kraken",
	text = "Beat the Kraken, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "Jellyfish", "Anchor Crab" },
		{ "Starfish", "any light" },
		{ "Kraken", "Jellyfish" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Gull", "Depth Charge" },
	pay = 0,
	tough = 10,
})
