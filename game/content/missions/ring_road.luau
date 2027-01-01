--!strict
local rules = require("../rules")

return rules.mission({
	name = "Ring Road",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "any gun", "Courier" },
		{ "any fixed", "Tow Truck", "any gun", "any light" },
		{ "any gun", "Courier", "any helper" },
		{ "Minibus", "any fixed", "any gun", "Tow Truck" },
	},
	tier = 2,
	alarm = 9,
	hunters = { "Courier", "Street Sweeper" },
	pay = 8,
	tough = 5,
})
