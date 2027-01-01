--!strict
local rules = require("../rules")

return rules.mission({
	name = "Pump House",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "Leech", "Slime" },
		{ "any gun", "Slime", "Frogspawn", "Leech", "any light" },
		{ "any fixed", "Rival", "any gun", "Slime" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Bog Toad", "Gasbag" },
	pay = 8,
})
