--!strict
local rules = require("../rules")

return rules.mission({
	name = "Lost Convoy",
	text = "Open every cache, then reach the far edge.",
	goal = "find",
	length = 32,
	groups = {
		{ "any light", "any gun", "Snow Golem", "any gun" },
		{ "any fixed", "any gun", "Snow Globe", "Igloo", "any light" },
		{ "Snow Golem", "any gun", "any fixed", "Snow Globe", "any light" },
	},
	caches = 3,
	tier = 2,
	alarm = 16,
	hunters = { "Frost Hound", "any light" },
	pay = 8,
	picks = 2,
	tough = 5,
})
