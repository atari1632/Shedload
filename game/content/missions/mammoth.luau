--!strict
local rules = require("../rules")

return rules.mission({
	name = "Mammoth",
	text = "Beat the Mammoth, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Snow Globe", "Snow Golem" },
		{ "Snow Golem", "any light", "any gun", "any fixed" },
		{ "Mammoth", "any fixed", "Snow Globe", "Igloo" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Frost Hound", "any light" },
	pay = 0,
	tough = 5,
})
