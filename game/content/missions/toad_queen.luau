--!strict
local rules = require("../rules")

return rules.mission({
	name = "Toad Queen",
	text = "Beat the Toad Queen, and everything she lets out.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Gasbag", "any gun" },
		{ "any heavy", "any light", "any gun", "any fixed" },
		{ "Toad Queen", "any fixed", "any gun", "any helper" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Bog Toad", "Gasbag" },
	pay = 0,
})
