--!strict
local rules = require("../rules")

return rules.mission({
	name = "Pump House",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "Leech", "Slime" },
		{ "Slime", "Frogspawn", "Leech" },
		{ "Rival", "Slime" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Bog Toad", "Gasbag" },
	pay = 8,
})
