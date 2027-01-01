--!strict
local rules = require("../rules")

return rules.mission({
	name = "Sunken Barrels",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "Slime" },
		{ "any fixed", "Leech", "Frogspawn" },
		{ "Slime", "any gun", "Leech" },
	},
	caches = 3,
	tier = 2,
	alarm = 16,
	hunters = { "Bog Toad", "Gasbag" },
	pay = 8,
	picks = 2,
})
