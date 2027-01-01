--!strict
local rules = require("../rules")

return rules.mission({
	name = "Sunken Barrels",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Slime", "any gun" },
		{ "any fixed", "any gun", "Leech", "Frogspawn", "any light" },
		{ "Slime", "any gun", "any fixed", "Leech", "any light" },
	},
	caches = 3,
	tier = 2,
	alarm = 16,
	hunters = { "Bog Toad", "Gasbag" },
	pay = 8,
	picks = 2,
})
