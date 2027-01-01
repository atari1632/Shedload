--!strict
local rules = require("../rules")

return rules.mission({
	name = "Causeway",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "Leech" },
		{ "any fixed", "Slime" },
		{ "Leech", "Frogspawn" },
		{ "Slime", "Slime" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Bog Toad", "Gasbag" },
	pay = 8,
})
