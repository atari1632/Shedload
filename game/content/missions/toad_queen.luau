--!strict
local rules = require("../rules")

return rules.mission({
	name = "Toad Queen",
	text = "Beat the Toad Queen, and everything she lets out.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Leech", "Slime" },
		{ "Slime", "any light", "any gun", "any fixed" },
		{ "Toad Queen", "any fixed", "Leech", "Frogspawn" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Bog Toad", "Gasbag" },
	pay = 0,
})
