--!strict
local rules = require("../rules")

return rules.mission({
	name = "Black Run",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "Snow Globe", "Snow Golem" },
		{ "Snow Golem", "Igloo", "Snow Globe" },
		{ "Rival", "Snow Golem" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Frost Hound", "any light" },
	pay = 8,
	tough = 5,
})
