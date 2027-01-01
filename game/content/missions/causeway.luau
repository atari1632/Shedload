--!strict
local rules = require("../rules")

return rules.mission({
	name = "Causeway",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Leech" },
		{ "any fixed", "Slime", "any gun", "any light" },
		{ "any gun", "Leech", "Frogspawn" },
		{ "Slime", "any fixed", "any gun", "Slime" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Bog Toad", "Gasbag" },
	pay = 8,
})
