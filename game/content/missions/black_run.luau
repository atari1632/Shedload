--!strict
local rules = require("../rules")

return rules.mission({
	name = "Black Run",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "Snow Globe", "Snow Golem" },
		{ "any gun", "Snow Golem", "Igloo", "Snow Globe", "any light" },
		{ "any fixed", "Rival", "any gun", "Snow Golem" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Frost Hound", "any light" },
	pay = 8,
	tough = 5,
})
