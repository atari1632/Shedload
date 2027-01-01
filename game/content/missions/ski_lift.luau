--!strict
local rules = require("../rules")

return rules.mission({
	name = "Ski Lift",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "Snow Globe" },
		{ "any fixed", "Snow Golem" },
		{ "Snow Globe", "Igloo" },
		{ "Snow Golem", "Snow Golem" },
	},
	tier = 2,
	alarm = 12,
	hunters = { "Frost Hound", "any light" },
	pay = 8,
	tough = 5,
})
